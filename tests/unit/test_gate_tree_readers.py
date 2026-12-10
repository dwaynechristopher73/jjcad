"""The tests that read the test tree, each on ``tools/gate_tree_readers.txt`` (Phase 2.5 item M-R24, decision 562 (b), S298).

A test that reads other test files' text depends on every one of them, which neither the import map nor the reach record
sees: run 1264 failed on ``test_timing_marker.py``, which the commit's quick gate had not run after a new test read a
clock. So a change under ``tests/`` reaches every test on the list, and this file holds the list whole: it reads every test
file, the helpers under ``tests/`` and the ``tools`` modules each imports, for a walk of ``tests`` (``rglob``, ``glob``,
``iterdir``, ``os.walk``, ``os.scandir``, ``os.listdir``), and fails on a reader the list does not name.

The reading follows a walk's folder through the module's own assignments, loops and calls. It fails closed: a folder it
cannot follow in a ``tools`` module is read as one that can be ``tests``; a test's own fixtures (``tmp_path`` and what
is made from it) are folders of their own. A test that walks the tree only in made repositories has a ``not`` line on the
list with its reason."""

from __future__ import annotations

import ast
import importlib.util
import re
import sys
from functools import lru_cache
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
WALKS = {"rglob", "glob", "iterdir", "walk", "scandir", "listdir"}
OUTSIDE = ("<outside>",)  # a folder of the test's own: a fixture's, a temporary one
UNKNOWN = "<unknown>"
KEEPS = {"resolve", "absolute", "expanduser"}  # a path's methods that name the same folder


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


gate_tier = load("gate_tier")


# ---------------------------------------------------------------------------- one module's walks
class Walks:
    """The folders a module's walks start at, as repository paths: each a tuple of parts, ``()`` the repository itself."""

    def __init__(self, text: str, rel: str) -> None:
        self.rel, self.tree, self.is_tool = rel, ast.parse(text), rel.startswith("tools/")
        self.parent = {child: node for node in ast.walk(self.tree) for child in ast.iter_child_nodes(node)}
        self.bound: dict[tuple[ast.AST, str], list[tuple[str, ast.AST]]] = {}
        self.calls: dict[str, list[ast.Call]] = {}
        self.own: dict[str, list[ast.AST]] = {}  # an object's own names: self.repo = ...
        self.gives = {
            n.name: [r.value for r in ast.walk(n) if isinstance(r, ast.Return) and r.value is not None]
            for n in self.tree.body
            if isinstance(n, ast.FunctionDef)
        }  # what the module's own functions return
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    self._bind(target, "value", node.value)
                    if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id == "self":
                        self.own.setdefault(target.attr, []).append(node.value)
            elif isinstance(node, (ast.AnnAssign, ast.NamedExpr)) and node.value is not None:
                self._bind(node.target, "value", node.value)
            elif isinstance(node, (ast.For, ast.AsyncFor, ast.comprehension)):
                self._bind(node.target, "each", node.iter)
            elif isinstance(node, ast.withitem) and node.optional_vars is not None:
                self._bind(node.optional_vars, "value", node.context_expr)
            elif isinstance(node, ast.Call):
                name = node.func.id if isinstance(node.func, ast.Name) else node.func.attr if isinstance(node.func, ast.Attribute) else ""
                self.calls.setdefault(name, []).append(node)

    def _scope(self, node: ast.AST) -> ast.AST:
        node = self.parent.get(node, self.tree)
        while node is not self.tree and not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            node = self.parent[node]
        return node

    def _bind(self, target: ast.AST, how: str, value: ast.AST) -> None:
        if isinstance(target, ast.Name):
            self.bound.setdefault((self._scope(target), target.id), []).append((how, value))

    def starts(self) -> dict[int, set[tuple[str, ...]]]:
        """Each walk's line with the folders it can start at."""
        out: dict[int, set[tuple[str, ...]]] = {}
        for node in ast.walk(self.tree):
            if isinstance(node, (ast.Call, ast.List)):  # git's own walk: a file list with no pathspec under another folder
                words = [a.value for a in (node.args if isinstance(node, ast.Call) else node.elts) if isinstance(a, ast.Constant) and isinstance(a.value, str)]
                if "ls-files" in words:
                    after = [w for w in words[words.index("ls-files") + 1 :] if not w.startswith("-") and "*" not in w]
                    out.setdefault(node.lineno, set()).update({tuple(w.strip("/").split("/")) for w in after} or {()} if self.is_tool else {OUTSIDE})
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in WALKS):
                continue
            base: ast.AST | None = node.func.value
            if isinstance(base, ast.Name) and base.id in ("os", "glob"):
                base = node.args[0] if node.args else ast.Constant("")
            elif isinstance(base, ast.Name) and base.id == "ast":
                continue
            assert base is not None
            out.setdefault(node.lineno, set()).update(self.paths(base, frozenset()))
        return out

    def paths(self, node: ast.AST, seen: frozenset) -> set[tuple[str, ...]]:
        if node in seen:
            return set()
        seen = seen | {node}
        if isinstance(node, ast.Constant) and not isinstance(node.value, str):
            return set()  # None: the module's own default takes its place
        if isinstance(node, ast.Constant):
            assert isinstance(node.value, str)
            return {tuple(p for p in re.split(r"[\\/]", node.value) if p not in ("", "."))}
        if isinstance(node, ast.Name):
            return self._name(node, seen)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            return {self._join(a, b) for a in self.paths(node.left, seen) for b in self.paths(node.right, seen)}
        if isinstance(node, ast.Attribute) and node.attr == "parent":
            return {self._up(p, 1) for p in self.paths(node.value, seen)}
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute) and node.value.attr == "parents" and isinstance(node.slice, ast.Constant):
            return {self._up(p, int(node.slice.value) + 1) for p in self.paths(node.value.value, seen)}
        if isinstance(node, ast.IfExp):
            return self.paths(node.body, seen) | self.paths(node.orelse, seen)
        if isinstance(node, ast.BoolOp):
            return {p for value in node.values for p in self.paths(value, seen)}
        if isinstance(node, ast.Call):
            func = node.func
            name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""
            if name in ("Path", "str", "fspath") and node.args:
                parts = [self.paths(a, seen) for a in node.args]
                out = parts[0]
                for more in parts[1:]:
                    out = {self._join(a, b) for a in out for b in more}
                return out
            if name == "with_name" and isinstance(func, ast.Attribute) and node.args:
                return {self._join(self._up(a, 1), b) for a in self.paths(func.value, seen) for b in self.paths(node.args[0], seen)}
            if name in KEEPS and isinstance(func, ast.Attribute):
                return self.paths(func.value, seen)
            if name in ("joinpath", "join") and isinstance(func, ast.Attribute):
                heads = self.paths(func.value, seen) if name == "joinpath" else {()}
                for arg in node.args:
                    heads = {self._join(a, b) for a in heads for b in self.paths(arg, seen)}
                return heads
            if isinstance(func, ast.Name) and self.gives.get(name):
                return {p for value in self.gives[name] for p in self.paths(value, seen)}
            if name == "home":
                return {OUTSIDE}  # Path.home()
            inner = {p for arg in [*node.args, *(k.value for k in node.keywords)] for p in self.paths(arg, seen)}
            return {OUTSIDE} if OUTSIDE in inner else self._unknown()
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "self" and node.attr in self.own:
            return {p for value in self.own[node.attr] for p in self.paths(value, seen)}
        if isinstance(node, ast.Attribute):
            return self._unknown(node.attr)
        return self._unknown()

    def _unknown(self, name: str = "") -> set[tuple[str, ...]]:
        """A folder the reading cannot follow: a test's is its own; a tool's ``repo`` is the repository."""
        return {OUTSIDE} if not self.is_tool else {()} if name == "repo" else {(UNKNOWN,)}

    @staticmethod
    def _up(path: tuple[str, ...], by: int) -> tuple[str, ...]:
        return path if path in (OUTSIDE, (UNKNOWN,)) else path[: max(len(path) - by, 0)]

    @staticmethod
    def _join(a: tuple[str, ...], b: tuple[str, ...]) -> tuple[str, ...]:
        if a == OUTSIDE or b == OUTSIDE:
            return OUTSIDE
        # a folder the reading cannot follow is read as the repository, a name it cannot follow as any name there
        return a if b == (UNKNOWN,) else (*(p for p in a if p != UNKNOWN), *b)

    def _name(self, node: ast.Name, seen: frozenset) -> set[tuple[str, ...]]:
        if node.id == "__file__":
            return {tuple(self.rel.split("/"))}
        scope = self._scope(node)
        while True:
            found = self.bound.get((scope, node.id))
            if found:
                return {p for how, value in found for p in (self.paths(value, seen) if how == "value" else self._each(value, seen))}
            if isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                names = [a.arg for a in [*scope.args.posonlyargs, *scope.args.args]]
                if node.id in names or node.id in [a.arg for a in scope.args.kwonlyargs]:
                    return self._argument(scope, names, node.id, seen)
            if scope is self.tree:
                return self._imported(node.id) or self._unknown(node.id)
            scope = self._scope(scope)

    def _imported(self, name: str) -> set[tuple[str, ...]]:
        """A name imported from another module of ``tests`` or ``tools``, as that module binds it."""
        for node in self.tree.body:
            if not isinstance(node, ast.ImportFrom):
                continue
            for alias in node.names:
                if (alias.asname or alias.name) != name:
                    continue
                folder = self.rel.split("/")[: -node.level] if node.level else []
                path = "/".join([*folder, *(node.module or "").split(".")]) + ".py"
                if path.split("/")[0] in ("tests", "tools") and (REPO / path).is_file():
                    other = Walks((REPO / path).read_text(encoding="utf-8"), path)
                    return {p for how, value in other.bound.get((other.tree, alias.name), []) if how == "value" for p in other.paths(value, frozenset())}
        return set()

    def _each(self, value: ast.AST, seen: frozenset) -> set[tuple[str, ...]]:
        if isinstance(value, ast.Name):
            kept = [v for how, v in self.bound.get((self.tree, value.id), []) if how == "value"]
            scope = self._scope(value)
            while not kept and isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef)):
                kept = [v for how, v in self.bound.get((scope, value.id), []) if how == "value"] or self._defaults(scope, value.id)
                scope = self._scope(scope)
            return {p for v in kept for p in self._each(v, seen | {value})} if kept and value not in seen else self._unknown()
        if isinstance(value, (ast.Tuple, ast.List, ast.Set)):
            return {p for item in value.elts for p in self.paths(item, seen)}
        return (
            self.paths(value.func.value, seen)
            if isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute) and value.func.attr in WALKS
            else self._unknown()
        )

    @staticmethod
    def _defaults(scope: ast.FunctionDef | ast.AsyncFunctionDef, name: str) -> list[ast.AST]:
        names = [a.arg for a in [*scope.args.posonlyargs, *scope.args.args]]
        pairs = [
            *zip(names[len(names) - len(scope.args.defaults) :], scope.args.defaults),
            *((a.arg, d) for a, d in zip(scope.args.kwonlyargs, scope.args.kw_defaults)),
        ]
        return [d for n, d in pairs if n == name and d is not None]

    def _argument(self, scope: ast.AST, names: list[str], name: str, seen: frozenset) -> set[tuple[str, ...]]:
        """A parameter: its default and what the module's own calls of the function give it; with neither, a folder the
        reading cannot follow."""
        if isinstance(scope, ast.Lambda):
            return self._unknown()
        assert isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef))
        defaults = self._defaults(scope, name)
        given = {p for value in defaults for p in self.paths(value, seen)}
        for call in self.calls.get(scope.name, []):
            at = names.index(name) - (1 if names[:1] == ["self"] else 0) if name in names else -1
            if 0 <= at < len(call.args):
                given |= self.paths(call.args[at], seen)
            given |= {p for k in call.keywords if k.arg == name for p in self.paths(k.value, seen)}
        return given if given or defaults or self.calls.get(scope.name) and name != "repo" else self._unknown(name)


def walks_tests(text: str, rel: str) -> list[int]:
    """The lines of a module that walk ``tests``, a folder in it or one that holds it."""
    if not re.search(r"\b(?:rglob|glob|iterdir|walk|scandir|listdir)\(|\bls-files\b", text):
        return []

    def is_tests(path: tuple[str, ...]) -> bool:
        return path == () or path[:1] == ("tests",)

    return sorted(line for line, starts in Walks(text, rel).starts().items() if any(is_tests(p) for p in starts))


# ---------------------------------------------------------------------------- what a test file imports
@lru_cache(maxsize=None)
def tool_names() -> dict[str, str]:
    """Each module of ``tools/`` by its stem."""
    return {path.stem: path.relative_to(REPO).as_posix() for path in sorted((REPO / "tools").glob("*.py"))}


@lru_cache(maxsize=None)
def imports_of(rel: str, text: str) -> frozenset[str]:
    """The ``tools`` modules and the test helpers a module imports, by any of the repository's ways: an import, a
    ``tools/<name>.py`` path, or ``<name>.py`` or ``<name>`` given to a call (a loader's argument)."""
    names = tool_names()
    out: set[str] = set()
    tree = ast.parse(text)
    loaders = {"import_module", "__import__"} | {
        n.name
        for n in ast.walk(tree)
        if isinstance(n, ast.FunctionDef) and "tools" in ast.unparse(n).lower() and re.search(r"spec_from_file_location|import_module", ast.unparse(n))
    }
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found = [a.name.split(".")[-1] for a in node.names if "." not in a.name or a.name.startswith("tools.")]
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            found = [a.name for a in node.names] if module == "tools" else [module.split(".")[-1]] if module.split(".")[0] not in ("", "jjcad", "tests") else []
            if module.split(".")[0] == "tests":
                for helper in (module, *(f"{module}.{a.name}" for a in node.names)):
                    path = helper.replace(".", "/") + ".py"
                    if (REPO / path).is_file() and not Path(path).name.startswith("test_"):
                        out.add(path)
        elif isinstance(node, ast.Call) and (getattr(node.func, "id", "") or getattr(node.func, "attr", "")) in loaders:
            found = [a.value.rsplit("/", 1)[-1].removesuffix(".py") for a in node.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
        elif isinstance(node, ast.BinOp) and isinstance(node.right, ast.Constant) and isinstance(node.right.value, str) and node.right.value.endswith(".py"):
            found = [node.right.value.rsplit("/", 1)[-1].removesuffix(".py")] if "tools" in ast.unparse(node).lower() else []
        else:
            continue
        out.update(names[name] for name in found if name in names)
    return frozenset(out - {rel})


def readers(text: str, rel: str) -> list[str]:
    """Why a test file reads the test tree: each walk of it, its own or a module's it imports, as ``file:line``."""
    found, seen, todo = [], {rel}, [(rel, text)]
    while todo:
        name, source = todo.pop()
        found += [f"{name}:{line}" for line in walks_tests(source, name)]
        for module in (imports_of(name, source) if name.startswith("tests/") else frozenset()) - seen:
            seen.add(module)
            todo.append((module, (REPO / module).read_text(encoding="utf-8")))
    return sorted(found)


@lru_cache(maxsize=None)
def tree_tests() -> dict[str, str]:
    """Every test file of the tree by its repository path, with its text."""
    return {
        path.relative_to(REPO).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted((REPO / "tests").rglob("test_*.py"))
        if "__pycache__" not in path.parts
    }


# ---------------------------------------------------------------------------- the tests
def unlisted(files: dict[str, str]) -> dict[str, list[str]]:
    named = {reader.path for reader in gate_tier.read_list(REPO)}
    return {rel: why for rel, text in files.items() if rel not in named and (why := readers(text, rel))}


def test_every_test_that_walks_the_test_tree_is_on_the_list():
    """A test file the reading finds, itself or through a helper or a tool it imports, is on the list, as a reader or on a
    ``not`` line with its reason."""
    found = unlisted(tree_tests())
    assert not found, (
        f"these test files walk tests/ and {gate_tier.TREE_READERS.as_posix()} does not name them: add each with what it reads, or a "
        f"`not` line saying why it reads no file of the test tree (item M-R24); an item that also takes a reader off the list has the base's "
        f"list in its judged gate, without this line, so it does one of the two: {found}"
    )


def test_each_line_of_the_list_names_a_headless_test_file_once_with_tables_that_are_there():
    """The quick gate runs the listed files whole at every change under ``tests/``, so each is a headless test file that is
    there, named once, with its tables; a ``not`` line stands only while the reading finds its test file."""
    lines = gate_tier.read_list(REPO)
    paths = [reader.path for reader in lines]
    assert len(paths) == len(set(paths)), "a test file is named twice"
    assert not [p for p in paths if not (REPO / p).is_file() or gate_tier.is_ui_test(p)], paths
    assert not [t for reader in lines for t in reader.tables if not (REPO / t).is_file()]
    idle = [r.path for r in lines if r.kind == "not" and not readers(tree_tests()[r.path], r.path)]
    assert not idle, f"a `not` line for a test file the reading does not find: {idle}"
    walks = [r.path for r in lines if r.kind == "only" and walks_tests(tree_tests()[r.path], r.path)]
    assert not walks, f"an `only` line for a test file that walks tests/ itself, so every change there must run it: {walks}"


def test_a_new_test_file_reaches_the_tests_run_1264_failed_on():
    """Run 1264's case on the real list: a new test file, and a change of the timing page or of the rising counts alone,
    reach the tests that read every test file; a change of ``jjcad`` alone reaches none of them."""
    for changed in (
        ["tests/unit/test_a_new_clock.py"],
        ["docs/testing/timing-tests.md"],
        ["tests/rising_counts.txt"],
        ["jjcad/core/x.py", "tests/data/new.dxf"],
    ):
        reached = gate_tier.reached_readers(REPO, changed)
        assert {"tests/unit/test_timing_marker.py", "tests/unit/test_kb_gen.py", "tests/unit/test_no_real_pointer_moves.py"} <= set(reached), changed
    assert gate_tier.reached_readers(REPO, ["jjcad/core/jobs.py", "docs/kb/INDEX.md"]) == []


def test_a_changed_helper_reaches_the_test_that_reads_its_text_and_a_changed_tool_the_lists_own():
    """Item-check round 1, rows 3, 5 and 13: ``test_base_judge.py`` edits the real text of six helpers and fails where one's
    layout moves, though nothing imports them for it: a change of one runs it, and a change of any other test does not. A
    tool that gains a walk of ``tests/`` is a test's import, so a changed tool runs the list's own test."""
    judge, own = "tests/unit/test_base_judge.py", "tests/unit/test_gate_tree_readers.py"
    for helper in ("tests/ui/sketch/conftest.py", "tests/ui/golden.py", "tests/unit/sketch/conftest.py"):
        assert judge in gate_tier.reached_readers(REPO, [helper]), helper
    assert "tests/unit/test_command_records.py" in gate_tier.reached_readers(REPO, ["tests/golden/registry.json"])
    assert judge not in gate_tier.reached_readers(REPO, ["tests/unit/test_undo.py"])
    assert gate_tier.reached_readers(REPO, ["tools/run_count.py"]) == [own]
    assert gate_tier.reached_readers(REPO, ["tools/handson/driver.py"]) == []


HEAD = "import os\nfrom pathlib import Path\n\nTESTS = Path(__file__).resolve().parents[1]\nROOT = Path(__file__).resolve().parents[2]\n\n\n"
WALKING = {
    "a constant": HEAD + "def test_x():\n    assert list(TESTS.rglob('*.py'))\n",
    "the repository": HEAD + "def test_x():\n    assert [p for p in ROOT.glob('**/*.py')]\n",
    "a join": HEAD + "def test_x():\n    folder = ROOT / 'tests' / 'ui'\n    assert [p.read_text() for p in folder.iterdir()]\n",
    "os.walk": HEAD + "def test_x():\n    assert list(os.walk(str(ROOT / 'tests')))\n",
    "os.scandir": HEAD + "def test_x():\n    assert list(os.scandir(os.path.join(ROOT, 'tests', 'unit')))\n",
    "a loop over folders": HEAD
    + "FOLDERS = ('jjcad', 'tests/unit')\n\n\ndef test_x():\n    for folder in FOLDERS:\n        assert list((ROOT / folder).rglob('*.py'))\n",
    "a helper's argument": HEAD + "def names(folder):\n    return sorted(folder.glob('*.py'))\n\n\ndef test_x():\n    assert names(ROOT / 'tests')\n",
    "a helper's return": HEAD + "def folder():\n    return Path(__file__).parent\n\n\ndef test_x():\n    assert list(folder().glob('test_*.py'))\n",
    "a folder beside it": HEAD + "CASES = Path(__file__).with_name('cases')\nFILES = sorted(CASES.glob('*.json'))\n",
    "a tool by its path": HEAD
    + "import importlib.util\n\nSPEC = importlib.util.spec_from_file_location('timing_reading', ROOT / 'tools' / 'timing_reading.py')\n",
    "a tool by a loader": HEAD
    + "import importlib.util\n\n\ndef load(name):\n    return importlib.util.spec_from_file_location(name, ROOT / 'tools' / f'{name}.py')\n\n\nkb = load('kb_gen')\n",
    "a tool by its package": "from tools import gate_map\n",
    "git's file list": "from tools.public_guard import scan_tree\n",
    "a helper under tests": "from tests import fuzzing\n",
}
STILL = {
    "its own folder": HEAD + "def test_x(tmp_path):\n    assert not list(tmp_path.rglob('*')) and not list((tmp_path / 'tests').iterdir())\n",
    "a made repository": HEAD
    + "def made(folder):\n    return folder / 'repo'\n\n\ndef test_x(tmp_path):\n    root = made(tmp_path)\n    assert list((root / 'tests').glob('*.py')) == []\n",
    "another folder": HEAD + "def test_x():\n    assert list((ROOT / 'jjcad').rglob('*.py')) and list((ROOT / '.github' / 'workflows').iterdir())\n",
    "a syntax tree": HEAD + "import ast\n\n\ndef test_x():\n    assert list(ast.walk(ast.parse('tests')))\n",
    "a tool that walks none": "from tools import desktop_lock\n",
}


@pytest.mark.parametrize("how", WALKING)
def test_the_reading_finds_each_way_a_test_walks_the_test_tree(how):
    assert unlisted({"tests/unit/test_planted.py": WALKING[how]}), f"a walk of tests/ by {how} was not found"


@pytest.mark.parametrize("how", STILL)
def test_the_reading_lets_a_walk_of_another_folder_pass(how):
    assert not unlisted({"tests/unit/test_planted.py": STILL[how]}), how
