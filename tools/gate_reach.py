"""What each test file really runs, and which of them a change can touch (chunk 6b item N2, decisions 113 and 172).

``tools/gate_map.py`` follows imports, and every UI test builds the whole window, so a change to almost any module
reaches every UI test: about 7 minutes a code commit. This module measures instead of reading imports:

- As a pytest plugin (``-p tools.gate_reach``, on for every ``gate.py full``), it notes which functions of ``jjcad`` each
  test file runs, and writes them to ``.gate/reach.json``. It uses ``sys.monitoring``'s function-start event, switched
  off for a function once seen and back on at the next test file, so a test pays for a function once a file: no line
  tracing, the cost that turned a timing test red under pytest-testmon (KB B31).
- ``narrowed`` takes the import map's test files for a change and keeps those that ran what changed, read function by
  function from the two versions' syntax trees: a comment, a docstring or an import changes no function.

What a change reaches, read from everything changed since the record's commit, not only since the last push: a function, every
test file that ran it; a new method, whatever ran its class's own ``__init__``, as it can override an old one; a new function,
nothing of its own (its callers changed, or a new test calls it). No test that ran the changed code is dropped: a sample of
the widely run functions read 1.1 minutes a commit, but let two of five planted regressions through.

The cut fails closed: what it cannot place goes to the import map, for that file. A statement outside a function or a class's
own statement (a constant or a field default is read without running anything), a removed or rebound import, a module
docstring (tests read them), any change in a file holding a memoised function (a cache runs it once, so the record shows
only the first files to miss), a function the record has no entry for or only an import ran, a class with no ``__init__`` on
record (a dataclass's is generated, and an override's users are recorded under its base), a file the record never saw; a file
that is gone keeps, beside the map's list, every test file the record holds for it.
Kept whatever the record says: a test file edited since the record, and one that starts a child process, by its text or by
the record's measure of who did, out of the record's sight. With no record, or a stale one, the import map's list stands.
Nothing here is the last word: the whole suite still runs at every item's end (``gate.py full``, whose green run renews the
record) and the headless suite on every push.
"""

from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import NamedTuple

import pytest

ENV_VAR = "JJCAD_GATE_REACH"  # the file the plugin writes; unset, the plugin does nothing
RECORD = Path(".gate") / "reach.json"
TOOL_ID = 3  # a sys.monitoring slot no debugger, coverage tool or profiler claims (those are 0, 1 and 2, the optimizer 5)
SESSION = "<session>"  # what ran before the first test, or in a session-wide fixture: shared by every test
MODULE = "<module>"
CLASS_BODY = ".<class>"
_MEMOISED = re.compile(r"\blru_cache\b|\bfunctools\.cache\b|^\s*@cache\b", re.MULTILINE)
_CHILD_PROCESS = re.compile(r"\bsys\.executable\b|\bsubprocess\.(?:run|Popen|check_output|check_call)\b")


# ---------------------------------------------------------------------------- the recorder (a pytest plugin)
def unit_of(qualname: str) -> str:
    """The function a code object belongs to, as the syntax tree names it: an inner function or a lambda is its outer one."""
    return qualname.split(".<locals>", 1)[0]


class Recorder:
    def __init__(self, root: Path, out: Path) -> None:
        self.root = str(root / "jjcad") + os.sep
        self.strip = len(str(root)) + 1
        self.out = out
        self.files: dict[str, set[tuple[str, str]]] = {SESSION: set()}
        self.seconds: dict[str, float] = {}
        self.spawned: set[str] = set()
        self.current = self.files[SESSION]
        self.current_file = SESSION

    def start(self) -> None:
        monitoring = sys.monitoring
        monitoring.use_tool_id(TOOL_ID, "jjcad-gate-reach")
        monitoring.register_callback(TOOL_ID, monitoring.events.PY_START, self.seen)
        monitoring.set_events(TOOL_ID, monitoring.events.PY_START)
        sys.addaudithook(self.heard)  # stays for the process, which ends with the run; stop() leaves it idle

    def heard(self, event: str, _args) -> None:
        if event == "subprocess.Popen" and self.current_file != SESSION:
            self.spawned.add(self.current_file)

    def stop(self) -> None:
        self.current_file = SESSION  # the audit hook stays: what the run's end starts belongs to no test file
        monitoring = sys.monitoring
        monitoring.set_events(TOOL_ID, 0)
        monitoring.register_callback(TOOL_ID, monitoring.events.PY_START, None)
        monitoring.free_tool_id(TOOL_ID)

    def seen(self, code, _offset):
        name = code.co_filename
        if name.startswith(self.root):
            self.current.add((name[self.strip :].replace("\\", "/"), unit_of(code.co_qualname)))
        return sys.monitoring.DISABLE

    def switch(self, file: str) -> None:
        self.current_file = file
        self.current = self.files.setdefault(file, set())
        sys.monitoring.restart_events()

    def write(self, head: str) -> None:
        functions: dict[str, list[str]] = {}
        for file, seen in self.files.items():
            for path, unit in seen:
                functions.setdefault(f"{path}::{unit}", []).append(file)
        data = {
            "head": head,
            "date": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "seconds": self.seconds,
            "files": sorted(f for f in self.files if f != SESSION),
            "spawned": sorted(self.spawned),
            "functions": functions,
        }
        self.out.parent.mkdir(parents=True, exist_ok=True)
        temp = self.out.with_suffix(".tmp")
        temp.write_text(json.dumps(data), encoding="utf-8")
        os.replace(temp, self.out)


_RECORDER: list[Recorder] = []


def pytest_configure(config) -> None:
    path = os.environ.get(ENV_VAR)
    if path and not _RECORDER and not hasattr(config, "workerinput"):
        recorder = Recorder(Path(config.rootpath), Path(path))
        recorder.start()
        _RECORDER.append(recorder)


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_protocol(item, nextitem) -> None:
    if _RECORDER:
        file = item.nodeid.split("::", 1)[0]
        if file != _RECORDER[0].current_file:
            _RECORDER[0].switch(file)


@pytest.hookimpl(wrapper=True)
def pytest_fixture_setup(fixturedef, request):
    """What a session-wide fixture runs belongs to every test, not to the file that happened to ask for it first."""
    if not _RECORDER or fixturedef.scope not in ("session", "package"):
        return (yield)
    recorder = _RECORDER[0]
    back = recorder.current_file
    recorder.switch(SESSION)
    try:
        return (yield)
    finally:
        recorder.switch(back)


def pytest_runtest_logreport(report) -> None:
    if _RECORDER:
        file = report.nodeid.split("::", 1)[0]
        _RECORDER[0].seconds[file] = round(_RECORDER[0].seconds.get(file, 0.0) + report.duration, 3)


def pytest_sessionfinish(session, exitstatus) -> None:
    if _RECORDER:
        recorder = _RECORDER.pop()
        recorder.stop()
        if exitstatus == 0:  # a failed or stopped run shows too little: the older record stands
            proc = subprocess.run(["git", "rev-parse", "HEAD"], cwd=session.config.rootpath, capture_output=True, text=True)
            recorder.write(proc.stdout.strip())


# ---------------------------------------------------------------------------- what changed, function by function
def _without_docstring(node):
    body = node.body
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
        body = body[1:]
    return body


def _dump(nodes) -> str:
    return "\n".join(ast.dump(n) for n in nodes)


def units(source: str) -> dict[str, str]:
    """A module's code by unit: each function and method by its qualified name (decorators and signature included, its
    docstring left out), each class's own statements under ``<name>.<class>``, the rest under ``<module>``; an import
    or a docstring is in none of them, and a comment or a line's place never shows."""
    out: dict[str, str] = {}

    def add(key: str, text: str) -> None:
        out[key] = f"{out[key]}\n{text}" if key in out else text  # a property's getter and setter share a name

    def walk(body, prefix: str, rest: str) -> None:
        loose = []
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                add(prefix + node.name, _dump([*node.decorator_list, node.args, *_without_docstring(node)]))
            elif isinstance(node, ast.ClassDef):
                add(f"{prefix}{node.name}{CLASS_BODY}", _dump([*node.decorator_list, *node.bases, *node.keywords]))
                walk(_without_docstring(node), f"{prefix}{node.name}.", f"{prefix}{node.name}{CLASS_BODY}")
            elif not isinstance(node, (ast.Import, ast.ImportFrom)):
                loose.append(node)
        if loose:
            add(rest, _dump(loose))

    walk(_without_docstring(ast.parse(source)), "", MODULE)
    return out


def imports_of(tree: ast.Module) -> dict[str, str]:
    """Each name the module's top-level imports bind, and what it is bound to."""
    out: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.Import):
            out.update({alias.asname or alias.name.split(".")[0]: alias.name for alias in node.names})
        elif isinstance(node, ast.ImportFrom):
            out.update({alias.asname or alias.name: f"{'.' * node.level}{node.module or ''}:{alias.name}" for alias in node.names})
    return out


def surface_changed(old: str, new: str) -> bool:
    """A removed or rebound import, or a new module docstring: what other modules and the tests read. An added name is free."""
    before, after = ast.parse(old), ast.parse(new)
    bound = imports_of(after)
    return any(bound.get(name) != target for name, target in imports_of(before).items()) or ast.get_docstring(before) != ast.get_docstring(after)


class Change(NamedTuple):
    """One file's change: the functions that differ, the classes whose every method counts, and whether something
    outside any function differs (then only the import map can say what it reaches)."""

    functions: frozenset[str]
    classes: frozenset[str]
    module: bool


def change_in(old: str | None, new: str | None) -> Change:
    """``old`` or ``new`` None: the file is new, so nothing older leans on it, or gone, so its callers changed too."""
    if old is None or new is None:
        return Change(frozenset(units(old).keys() - {MODULE}) if old else frozenset(), frozenset(), False)
    before, after = units(old), units(new)
    functions: set[str] = set()
    classes: set[str] = set()
    module = surface_changed(old, new)
    for key in before.keys() | after.keys():
        if before.get(key) == after.get(key):
            continue
        if key == MODULE:
            module = True
        elif key.endswith(CLASS_BODY):
            module = module or key in before  # a field default or a base is read without running a method
        elif key in before:
            functions.add(key)
        elif "." in key:
            classes.add(key.rsplit(".", 1)[0])  # a new method can override an inherited one
    if (functions or classes) and (_MEMOISED.search(old) or _MEMOISED.search(new)):
        module = True
    return Change(frozenset(functions), frozenset(classes), module)


# ---------------------------------------------------------------------------- narrowing the import map's list
def load(repo: Path) -> dict | None:
    try:
        return json.loads((repo / RECORD).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def starts_a_child_process(path: Path) -> bool:
    try:
        return bool(_CHILD_PROCESS.search(path.read_text(encoding="utf-8", errors="replace")))
    except OSError:
        return True


def read_at(repo: Path, base: str, rel: str) -> str | None:
    proc = subprocess.run(["git", "show", f"{base}:{rel}"], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc.stdout if proc.returncode == 0 else None


def reach_of(path: str, change: Change, record: dict) -> set[str] | None:
    """The test files that ran what changed in ``path``; None when the record cannot place it, so the import map decides."""
    in_file = {key: files for key, files in record["functions"].items() if key.startswith(f"{path}::")}
    if not in_file or change.module:
        return None
    out: set[str] = set()
    for name in change.functions:
        files = set(in_file.get(f"{path}::{name}", ())) - {SESSION}
        if not files:
            return None  # no test here ran it, or only an import did
        out |= files
    for name in change.classes:
        files = set(in_file.get(f"{path}::{name}.__init__", ())) - {SESSION}  # every user of the class ran it
        if not files:
            return None
        out |= files
    return out


def edited_since(repo: Path, head: str) -> set[str]:
    """Every file that differs from the record's commit, untracked ones included."""
    tracked = subprocess.run(["git", "diff", "--name-only", "--no-renames", head], cwd=repo, capture_output=True, text=True).stdout.split()
    untracked = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], cwd=repo, capture_output=True, text=True).stdout.split()
    return set(tracked + untracked)


def is_behind_head(repo: Path, head: str) -> bool:
    return subprocess.run(["git", "merge-base", "--is-ancestor", head, "HEAD"], cwd=repo, capture_output=True).returncode == 0


def narrowed(repo: Path, base: str, changed: list[str], select, record: dict | None = None, read_new=None) -> tuple[list[str] | None, list[str]]:
    """The import map's test files for ``changed``, cut to those the record shows running what changed, and the notes.
    ``read_new`` gives a file's new text for a past commit (the replay), else the working tree is read, and the change is
    everything since the record's commit: a call added before the last push is what the record does not know."""
    record = load(repo) if record is None else record
    if record is None:
        return select(repo, changed), ["quick: no reach record yet (.gate/reach.json, written by a green gate.py full): the import map's list stands"]
    if not is_behind_head(repo, record.get("head", "")):
        return select(repo, changed), [f"quick: the reach record's commit {record.get('head', '?')[:7]} is not behind HEAD: the import map's list stands"]
    edited: set[str] = set()
    if read_new is None:
        edited = edited_since(repo, record["head"])
        base = record["head"]
        changed = sorted(set(changed) | edited)
    wide = select(repo, changed)
    if wide is None:
        return None, []
    known = set(record["files"])
    kept: set[str] = set()
    code = [p for p in changed if p.startswith("jjcad/") and p.endswith(".py")]
    others = [p for p in changed if p not in code]
    if others:
        kept.update(select(repo, others) or [])
    unknown: list[str] = []
    for rel in code:
        path = repo / rel
        try:
            new = read_new(rel) if read_new else (path.read_text(encoding="utf-8") if path.is_file() else None)
            change = change_in(read_at(repo, base, rel), new)
        except SyntaxError:
            change = Change(frozenset(), frozenset(), True)
        reached = reach_of(rel, change, record)
        if reached is None:
            unknown.append(rel)
            kept.update(select(repo, [rel]) or [])
            kept.update(f for key, files in record["functions"].items() if key.startswith(f"{rel}::") for f in files if f != SESSION)
        else:
            kept.update(reached)
    if code:
        wide_set = set(wide)
        spawned = set(record.get("spawned", ()))
        kept.update(t for t in wide_set if t not in known)  # newer than the record
        kept.update(t for t in wide_set if t in spawned or starts_a_child_process(repo / t))  # a child process is out of its sight
    out = sorted(t for t in kept if (repo / t).is_file())
    seconds = record.get("seconds", {})
    notes = [
        f"quick: the reach record of {record.get('head', '?')[:7]} cuts the import map's {len(wide)} test file(s) to {len(out)} "
        f"(about {sum(seconds.get(t, 0.0) for t in out) / 60:.1f} of {sum(seconds.get(t, 0.0) for t in wide) / 60:.1f} min)"
    ]
    if unknown:
        notes.append(f"quick: the import map decides for {', '.join(unknown)} (a change the record cannot place)")
    return out, notes


# ---------------------------------------------------------------------------- the measure
def replay(repo: Path, last: int) -> list[str]:
    """The last commits that changed code in ``jjcad``, each as a quick gate would have read it: the import map's files and
    minutes against the cut's, by the record's own timings (today's import graph, so an estimate; N2's before and after)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from gate_map import ImportMap, reachable

    record = load(repo)
    if record is None:
        raise SystemExit("no reach record: run gate.py full first")
    imports = ImportMap(repo)
    seconds = record["seconds"]
    shas = subprocess.run(["git", "log", f"-{last}", "--no-merges", "--format=%h", "--", "jjcad"], cwd=repo, capture_output=True, text=True).stdout.split()
    lines = ["| Commit | Changed in jjcad | Import map | The cut |", "|---|---|---|---|"]
    before = after = 0.0
    for sha in shas:
        changed = [
            p
            for p in subprocess.run(["git", "diff-tree", "--no-commit-id", "--name-only", "-r", sha], cwd=repo, capture_output=True, text=True).stdout.split()
            if p.startswith("jjcad/") and p.endswith(".py")
        ]
        if not changed:
            continue

        def read_new(rel: str, sha: str = sha) -> str | None:
            return read_at(repo, sha, rel)

        kept, _notes = narrowed(repo, f"{sha}^", changed, lambda r, c: reachable(r, c, imports), record, read_new)
        wide = reachable(repo, changed, imports) or []
        a, b = sum(seconds.get(t, 0.0) for t in wide) / 60, sum(seconds.get(t, 0.0) for t in kept or []) / 60
        before, after = before + a, after + b
        lines.append(f"| {sha} | {len(changed)} | {len(wide)} files, {a:.1f} min | {len(kept or [])} files, {b:.1f} min |")
    count = max(1, len(lines) - 2)
    lines.append(f"mean of {count}: {before / count:.1f} min by the import map, {after / count:.1f} min by the cut")
    return lines


if __name__ == "__main__":
    print("\n".join(replay(Path(__file__).resolve().parents[1], int(sys.argv[1]) if len(sys.argv) > 1 else 30)))
