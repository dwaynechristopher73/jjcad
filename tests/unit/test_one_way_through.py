"""One way through (Phase 2.5 item E1b; the SPEC's guard 1): every edit of a design is to be made inside a command's
``execute``. Until items E5a to E5f have moved each tool, dialog and panel there, the edits still made outside one
are counted here, file by file, and the count may only fall: a new call that pushes an undo step, commits a sketch
or marks the design changed from outside a registered operation fails this test, and an item that moves edits onto
``execute`` lowers the figures it names (E5f asserts none is left).

What is counted, by an ``ast`` walk over ``jjcad/``:

* ``push``: a call of ``push`` on a session or on an undo stack (``session.push(...)``, ``self.session.push(...)``,
  ``self.undo.push(...)``): an undo step made directly;
* ``commit``: a call, on a sketch editor, of ``commit`` or of one of the ``SketchEditor`` methods that end in it (the
  set is read from ``jjcad/core/sketch/editor.py`` itself, so a new mutator is counted from the day it is written);
* ``dirty``: a call of ``mark_dirty`` or ``outside_undo`` (not one with ``design=False``, which marks nothing), or on
  a sketch editor of a method that ends in one (``set_option``): the design marked changed with no undo step.

What is not counted: a call inside a function that is a registered command's ``execute`` (read from the registry
with the built-in plugins loaded), and the mechanism itself (``MECHANISM``: the session, the undo stack and the
sketch editor are what an ``execute`` calls).

What the walk cannot see, since it reads names and not types (the item's review, note 6): a push on an undo stack
kept under another name (``self._undo``, ``history``), a call through a getter (``get_session().push(...)``,
``self._editor().commit(...)``), a tool method that commits under a name other than ``commit``, and a new method
of the session or the sketch editor that pushes by itself (the mechanism's four files are read by their reviewer,
not by this count). The record of commands is the second guard: a step pushed outside ``execute`` is a line marked
untyped, which the replay-parity check of every UI test counts (item E3b)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from jjcad.core.plugins import PluginManager
from jjcad.core.registry import Registry

REPO = Path(__file__).resolve().parents[2]
EDITOR = "jjcad/core/sketch/editor.py"
# The mechanism: what an operation's ``execute`` itself calls. Nothing in these files is counted.
MECHANISM = {
    "jjcad/core/session.py": "Session.push, withdraw and the transaction: the one place an undo step is taken",
    "jjcad/core/commands.py": "the undo stack and its commands",
    "jjcad/core/journal.py": "the record of commands and its replay",
    EDITOR: "the sketch editor: its mutators commit, and commit pushes; their callers are what is counted",
}
EDITOR_NAMES = ("editor", "active_sketch", "ed")  # what a sketch editor is called where it is used
# What marks the design changed with no undo step: ``mark_dirty``, and since item E5a ``outside_undo``, which marks it
# and leaves an open transaction the way back (a palette option set through ``SketchEditor.set_option`` is one)
MARKS = ("mark_dirty", "_mark_dirty", "outside_undo")

# Today's counts, by file: (push, commit, dirty). A figure may only fall; the item that lowers one writes its new
# figure here. Items E5a to E5f lower them family by family; E5f leaves this empty. Item E1b (2026-11-16): 21 push, 48
# commit, 3 mark-changed in 24 files. Item E5a (2026-11-16): 9, 48 and 1 in 22 files (Change Active Units, the
# Parameters dialog's ten edits, Create Sketch and Show Dimensions moved onto ``execute``). Item E5b (2026-11-16): 9, 33
# and 1 in 19 files (the create tools: each canvas tool hands its entity to its command's operation, ``create_ops``). Item
# E5c (2026-11-17): 8, 27 and 1 in 16 files (the constraints, the Dimension tool, the value box, Toggle Driven and the
# dimension text's drag: each hands its values to its command's operation, ``constraint_ops``). Item E5d (2026-11-17): 8, 5
# and 1 in 6 files (the modify tools, Delete, the construction toggle, the spline's and the text's edits: each tool,
# dialog and right-click entry hands its picks to its command's operation, ``modify_ops``; ``SketchTool.commit`` went).
# Item E5e (2026-11-17): 8, 2 and 0 in 3 files (a drag's release and a drag cut short hand their path to ``sketch.drag``,
# the palette's Linetype and check boxes to ``sketch.linetype`` and ``sketch.option``, ``edit_ops``; a preference goes
# through ``app.preferences.set``). Item E5f (2026-11-18): none (Insert DXF and SVG hand their values to ``file_ops``'
# operations and hold their preview's sketch back through ``Session.hold``; the solid plugin's API 1.0 callbacks run the
# commands' own ``execute``): the list is empty and stays so, a new edit outside an operation failing here.
COUNTS: dict[str, tuple[int, int, int]] = {}


def editor_methods() -> tuple[set[str], set[str]]:
    """The ``SketchEditor`` methods that end in a commit (``commit`` itself and every method that calls one of them
    on ``self``, to any depth), and those that mark the design changed with no undo step (a method that calls
    ``mark_dirty``, and every method that calls one of those), a committing method left out of the second set."""
    tree = ast.parse((REPO / EDITOR).read_text(encoding="utf-8"))
    editor = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "SketchEditor")
    calls: dict[str, set[str]] = {}
    marks: set[str] = set()
    for method in editor.body:
        if isinstance(method, ast.FunctionDef):
            called = [node.func for node in ast.walk(method) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)]
            calls[method.name] = {func.attr for func in called if isinstance(func.value, ast.Name) and func.value.id == "self"}
            if any(func.attr in MARKS for func in called):
                marks.add(method.name)

    def closure(found: set[str]) -> set[str]:
        while True:
            more = {name for name, called in calls.items() if name not in found and called & found}
            if not more:
                return found
            found = found | more

    committing = closure({"commit"})
    return committing, closure(marks) - committing


def receiver(node: ast.expr) -> str:
    """The last name of what a method is called on: ``self.session.push`` -> ``session``; '' when it is no name."""
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Name):
        return node.id
    return ""


def _marks_nothing(call: ast.Call) -> bool:
    """``outside_undo(..., design=False)``: a way back kept for what is not the design (the open sketch, a
    preference), which marks nothing changed (item E5a's review)."""
    return any(kw.arg == "design" and isinstance(kw.value, ast.Constant) and kw.value.value is False for kw in call.keywords)


def kind_of(call: ast.Call, committing: set[str], marking: set[str] = frozenset()) -> str:
    """Which of the three a call is, or '' for any other call."""
    func = call.func
    if not isinstance(func, ast.Attribute):
        return ""
    on = receiver(func.value)
    if func.attr == "push" and (on.endswith("session") or on in ("undo", "undo_stack", "stack")):
        return "push"
    if func.attr in MARKS and not _marks_nothing(call):
        return "dirty"
    if func.attr in committing and (on in EDITOR_NAMES or on.endswith("editor")):
        return "commit"
    if func.attr == "commit" and on == "self":  # a canvas tool's own commit (``SketchTool.commit``), which ends in the editor's
        return "commit"
    if func.attr in marking and (on in EDITOR_NAMES or on.endswith("editor")):
        return "dirty"
    return ""


def operations(registry: Registry) -> dict[str, set[int]]:
    """Where each registered command's ``execute`` is written: file -> the first lines of those functions."""
    found: dict[str, set[int]] = {}
    for spec in registry.commands():
        code = getattr(spec.execute, "__code__", None)
        if code is not None:
            try:
                file = Path(code.co_filename).resolve().relative_to(REPO).as_posix()
            except ValueError:
                continue
            found.setdefault(file, set()).add(code.co_firstlineno)
    return found


def count_file(source: str, committing: set[str], operation_lines: set[int] = frozenset(), marking: set[str] = frozenset()) -> tuple[int, int, int]:
    """(push, commit, dirty) calls in ``source`` outside the functions that start on ``operation_lines``."""
    tree = ast.parse(source)
    inside: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.Lambda)) and (
            node.lineno in operation_lines or any(d.lineno in operation_lines for d in getattr(node, "decorator_list", []))
        ):
            inside |= {id(child) for child in ast.walk(node)}
    kinds = [kind_of(node, committing, marking) for node in ast.walk(tree) if isinstance(node, ast.Call) and id(node) not in inside]
    return kinds.count("push"), kinds.count("commit"), kinds.count("dirty")


def count_tree(root: Path, registry: Registry) -> dict[str, tuple[int, int, int]]:
    (committing, marking), where = editor_methods(), operations(registry)
    counts = {}
    for path in sorted((root / "jjcad").rglob("*.py")):
        file = path.relative_to(root).as_posix()
        if file in MECHANISM:
            continue
        found = count_file(path.read_text(encoding="utf-8"), committing, where.get(file, set()), marking)
        if any(found):
            counts[file] = found
    return counts


@pytest.fixture(scope="module")
def registry():
    registry = Registry()
    manager = PluginManager(registry)
    assert len(manager.discover_builtin()) == 7  # the MCP add-on the seventh (item E8)
    yield registry
    manager.unload_all()


def totals(counts: dict[str, tuple[int, int, int]]) -> str:
    push, commit, dirty = (sum(row[i] for row in counts.values()) for i in range(3))
    return f"{push} push, {commit} commit and {dirty} mark-changed calls outside an operation, in {len(counts)} files"


def compare(found: dict[str, tuple[int, int, int]], recorded: dict[str, tuple[int, int, int]]) -> list[str]:
    """What differs between the counts found and the counts recorded, one plain line each; empty when they agree."""
    lines = []
    for file in sorted(set(found) | set(recorded)):
        have, want = found.get(file, (0, 0, 0)), recorded.get(file, (0, 0, 0))
        for name, a, b in zip(("push", "commit", "mark-changed"), have, want, strict=True):
            if a > b:
                lines.append(f"{file}: {a} {name} call(s) outside an operation and {b} recorded: a new edit goes inside a command's execute")
            elif a < b:
                lines.append(f"{file}: {a} {name} call(s) outside an operation and {b} recorded: the figure fell, so lower it in COUNTS")
    return lines


def test_the_edits_made_outside_execute_are_counted_and_the_count_may_only_fall(registry):
    found = count_tree(REPO, registry)
    print(f"\nthe counted list: {totals(found)}")
    for file, row in found.items():
        print(f"  {file}: {row}")
    assert compare(found, COUNTS) == []
    assert found == {} and COUNTS == {}, "item E5f: no edit of a design is made outside a command's execute"


def test_a_planted_push_outside_an_operation_is_counted_and_fails_the_comparison(tmp_path):
    """The guard at work on a plant: a tool that pushes an undo step, commits a sketch and marks the design changed
    from outside an operation is counted, the same calls inside a registered ``execute`` are not, and the comparison
    with the recorded counts says so in plain words."""
    planted = tmp_path / "jjcad" / "plugins" / "planted"
    planted.mkdir(parents=True)
    source = (
        "def tool(session, editor):\n"
        "    session.push(object())\n"
        "    editor.commit('Plant')\n"
        "    session.mark_dirty()\n"
        "    session.outside_undo(lambda: None, design=False)\n"
        "\n"
        "def execute(ctx, params):\n"
        "    ctx.session.push(object())\n"
    )
    (planted / "tool.py").write_text(source, encoding="utf-8")
    committing, marking = editor_methods()
    assert "commit" in committing and "set_option" in marking and "set_option" not in committing
    assert count_file(source, committing, marking=marking) == (2, 1, 1), "with no operation known, both pushes count"
    assert count_file(source, committing, {7}, marking) == (1, 1, 1), "the push inside the registered execute (line 7) is not counted, nor a way back that marks nothing"
    assert count_tree(tmp_path, Registry()) == {"jjcad/plugins/planted/tool.py": (2, 1, 1)}, "the walk over a tree finds the planted file"
    found = {"jjcad/plugins/planted/tool.py": count_file(source, committing, {7}, marking)}
    print(f"\nthe plant: {totals(found)}")
    assert compare(found, {}) == [
        "jjcad/plugins/planted/tool.py: 1 push call(s) outside an operation and 0 recorded: a new edit goes inside a command's execute",
        "jjcad/plugins/planted/tool.py: 1 commit call(s) outside an operation and 0 recorded: a new edit goes inside a command's execute",
        "jjcad/plugins/planted/tool.py: 1 mark-changed call(s) outside an operation and 0 recorded: a new edit goes inside a command's execute",
    ]
    assert compare({}, found) == [
        "jjcad/plugins/planted/tool.py: 0 push call(s) outside an operation and 1 recorded: the figure fell, so lower it in COUNTS",
        "jjcad/plugins/planted/tool.py: 0 commit call(s) outside an operation and 1 recorded: the figure fell, so lower it in COUNTS",
        "jjcad/plugins/planted/tool.py: 0 mark-changed call(s) outside an operation and 1 recorded: the figure fell, so lower it in COUNTS",
    ]


# The one way in: only the session opens a command's dialog or calls a command's callback. ``Session.run`` is the
# deprecated name (API major 1): nothing of JJ CAD's own calls it.
ROUND_INVOKE = {
    "open_command_dialog": "a command's dialog opened round Session.invoke",
    "run": "Session.run, the deprecated way in",
    "run_command": "a command's callback called round the session",
    "callback": "a callback called directly",
}
ROUND_ALLOWED = {
    ("jjcad/core/session.py", "open_command_dialog"): "Session.invoke itself",
    ("jjcad/core/session.py", "run_command"): "Session.run itself",
    ("jjcad/core/session.py", "callback"): "Session.invoke itself",
    ("jjcad/core/registry.py", "callback"): "Registry.run_command, which Session.run calls",
    ("jjcad/ui/main_window.py", "callback"): "the close checks (CloseCheckSpec), not commands",
    ("jjcad/plugins/shell/file_commands.py", "callback"): "a file opener (FileOpenerSpec), inside Open",
    ("jjcad/ui/app.py", "callback"): "a file opener (FileOpenerSpec), for a file named at the launch",
}


def ways_round(root: Path) -> list[str]:
    """Every call in ``jjcad/`` that starts a command round ``Session.invoke``, as ``file:line: what``."""
    found = []
    for path in sorted((root / "jjcad").rglob("*.py")):
        file = path.relative_to(root).as_posix()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ROUND_INVOKE):
                continue
            if node.func.attr == "run" and not receiver(node.func.value).endswith("session"):
                continue  # some other object's run
            if (file, node.func.attr) not in ROUND_ALLOWED:
                found.append(f"{file}:{node.lineno}: {ROUND_INVOKE[node.func.attr]}")
    return found


def test_nothing_in_jj_cad_starts_a_command_round_session_invoke(tmp_path):
    assert ways_round(REPO) == []
    planted = tmp_path / "jjcad"
    planted.mkdir()
    source = (
        "def start(self):\n"
        "    self.dialog = self.session.ui.open_command_dialog('x')\n"
        "    self.session.run('view.fit')\n"
        "    self.session.registry.command('view.fit').callback(self.session)\n"
    )
    (planted / "tool.py").write_text(source, encoding="utf-8")
    assert ways_round(tmp_path) == [
        "jjcad/tool.py:2: a command's dialog opened round Session.invoke",
        "jjcad/tool.py:3: Session.run, the deprecated way in",
        "jjcad/tool.py:4: a callback called directly",
    ]
