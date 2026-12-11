"""``tools/gate_reach.py`` (chunk 6b item N2, decisions 113 and 172): what a change touches read function by function, what
each test file really ran recorded under pytest, the import map's list cut by the two, and everything the record cannot
see left to the import map. A planted regression is still caught by the tests the cut keeps."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("gate_reach", REPO / "tools" / "gate_reach.py")
gate_reach = importlib.util.module_from_spec(spec)
sys.modules["gate_reach"] = gate_reach
spec.loader.exec_module(gate_reach)

BEFORE = '''"""A module."""
import os

LIMIT = 3


def plain(a):
    """Doc."""
    return a + 1  # a note


class Shape:
    sides = 4

    def area(self):
        return 1

    @property
    def name(self):
        return "shape"

    @name.setter
    def name(self, value):
        self.value = value
'''


def test_a_comment_a_function_s_docstring_or_an_added_import_changes_nothing():
    after = BEFORE.replace("import os", "import os\nimport sys").replace('"""Doc."""', '"""Other."""').replace("# a note", "# another")
    assert gate_reach.change_in(BEFORE, after) == gate_reach.Change(frozenset(), frozenset(), False)


def test_what_other_modules_read_goes_to_the_import_map():
    """N2's review: a removed or rebound import and a module docstring change no function; a memoised function runs once."""
    assert gate_reach.change_in(BEFORE, BEFORE.replace("import os", "import sys")).module  # os is gone
    assert gate_reach.change_in("from a import f\n", "from b import f\n").module  # the same name, bound elsewhere
    assert gate_reach.change_in(BEFORE, BEFORE.replace('"""A module."""', '"""Another."""')).module
    memoised = "from functools import lru_cache\n\n\n@lru_cache\ndef icon():\n    return 1\n"
    assert gate_reach.change_in(memoised, memoised.replace("return 1", "return 2")).module
    assert not gate_reach.change_in(memoised, memoised + "# a note\n").module


def test_a_function_a_method_a_class_statement_and_a_module_statement_are_told_apart():
    change = gate_reach.change_in(BEFORE, BEFORE.replace("return a + 1", "return a + 2").replace("return 1\n", "return 2\n"))
    assert change == gate_reach.Change(frozenset({"plain", "Shape.area"}), frozenset(), False)
    assert gate_reach.change_in(BEFORE, BEFORE.replace('return "shape"', 'return "form"')).functions == {"Shape.name"}  # a property's two halves are one name
    assert gate_reach.change_in(BEFORE, BEFORE.replace("sides = 4", "sides = 5")).module  # a field default is read without running a method
    # item M-R23: a module-level name's own statement is a name of its own, followed to its readers (narrowed); any other
    # module-level statement, a dunder, an alias or a name beside a memoised function stays with the import map
    assert gate_reach.change_in(BEFORE, BEFORE.replace("LIMIT = 3", "LIMIT = 4")) == gate_reach.Change(frozenset(), frozenset(), False, frozenset({"LIMIT"}))
    assert gate_reach.change_in(BEFORE, BEFORE.replace("LIMIT = 3", "LIMIT = 3\nprint(LIMIT)")).module
    assert gate_reach.change_in(BEFORE, BEFORE.replace("LIMIT = 3", "LIMIT = 3\n__all__ = ['plain']")).module
    assert gate_reach.change_in(BEFORE, BEFORE.replace("LIMIT = 3", "LIMIT = os.sep")).module  # an alias: read as an object, by no name
    memo = "\n\n@lru_cache\ndef icon():\n    return LIMIT\n"
    assert gate_reach.change_in(BEFORE + memo, BEFORE.replace("LIMIT = 3", "LIMIT = 4") + memo).module


def test_a_new_function_has_no_reach_of_its_own_a_new_method_reaches_its_class_and_a_gone_function_counts():
    grown = BEFORE + "\n\ndef helper():\n    return 0\n"
    assert gate_reach.change_in(BEFORE, grown) == gate_reach.Change(frozenset(), frozenset(), False)
    method = BEFORE.replace("    def area(self):", "    def perimeter(self):\n        return 4\n\n    def area(self):")
    assert gate_reach.change_in(BEFORE, method) == gate_reach.Change(frozenset(), frozenset({"Shape"}), False)
    assert gate_reach.change_in(grown, BEFORE).functions == {"helper"}
    assert gate_reach.change_in(None, BEFORE) == gate_reach.Change(frozenset(), frozenset(), False)  # a new file: nothing older leans on it


def test_an_inner_function_or_a_lambda_belongs_to_the_function_it_is_written_in():
    assert gate_reach.unit_of("Shape.area.<locals>.inner.<locals>.<lambda>") == "Shape.area" and gate_reach.unit_of("plain") == "plain"


RECORD = {
    "head": "abc1234",
    "files": ["tests/test_a.py", "tests/test_b.py", "tests/test_c.py"],
    "seconds": {"tests/test_a.py": 60.0, "tests/test_b.py": 60.0, "tests/test_c.py": 60.0},
    "functions": {
        "jjcad/x.py::plain": ["tests/test_a.py"],
        "jjcad/x.py::Shape.__init__": ["tests/test_b.py", "tests/test_c.py"],
        "jjcad/x.py::Shape.area": ["tests/test_b.py"],
        "jjcad/x.py::Options.to_dict": ["tests/test_a.py"],
        "jjcad/x.py::Shape.name": ["tests/test_c.py"],
        "jjcad/x.py::everywhere": ["<session>", "tests/test_a.py"],
        "jjcad/x.py::only_at_import": ["<session>"],
        # item M-R29 (S297 (b), item-check round 1's row 3): a class whose __init__ an import or a session fixture ran
        "jjcad/x.py::Built.__init__": ["<import>", "tests/test_a.py"],
        "jjcad/x.py::Window.__init__": ["<session>", "tests/test_b.py"],
    },
}


def test_a_change_reaches_the_test_files_that_ran_it_and_what_the_record_cannot_place_is_the_import_map_s():
    def reach(path="jjcad/x.py", functions=(), classes=(), module=False):
        return gate_reach.reach_of(path, gate_reach.Change(frozenset(functions), frozenset(classes), module), RECORD)

    assert reach(functions=["plain"]) == {"tests/test_a.py"}
    assert reach(classes=["Shape"]) == {"tests/test_b.py", "tests/test_c.py"}  # a new method: whatever ran its class
    assert reach(functions=["everywhere"]) is None  # item M-R29 (S297 (b)): a session fixture or an import ran it too
    assert reach(classes=["Built"]) is None and reach(classes=["Window"]) is None  # a new method of a class an import or a session made
    assert reach(module=True) is None  # outside any function
    assert reach(functions=["only_at_import"]) is None and reach(functions=["never_run"]) is None
    assert reach(classes=["Options"]) is None  # no __init__ on record: a dataclass's is generated, and its users left no trace
    assert reach(path="jjcad/never_seen.py", functions=["plain"]) is None  # the file the record never saw, a change inside a function


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture
def project(tmp_path):
    """A small repository with a package, two test files and a session-wide fixture, its own git identity (KB B34)."""
    root = tmp_path / "project"
    (root / "jjcad").mkdir(parents=True)
    (root / "tests").mkdir()
    (root / "jjcad" / "__init__.py").write_text("", encoding="utf-8")
    (root / ".gitignore").write_text("__pycache__/\n.gate/\n", encoding="utf-8")
    (root / "jjcad" / "x.py").write_text("def one():\n    return 1\n\n\ndef two():\n    return 2\n\n\ndef shared():\n    return 3\n", encoding="utf-8")
    (root / "tests" / "conftest.py").write_text(
        "import pytest\nfrom jjcad.x import shared\n\n\n@pytest.fixture(scope='session', autouse=True)\ndef wide():\n    return shared()\n", encoding="utf-8"
    )
    (root / "tests" / "test_one.py").write_text("from jjcad.x import one\n\n\ndef test_one():\n    assert one() == 1\n", encoding="utf-8")
    (root / "tests" / "test_two.py").write_text("from jjcad.x import two\n\n\ndef test_two():\n    assert two() == 2\n", encoding="utf-8")
    git(root, "init", "-q")
    git(root, "config", "user.email", "t@example.com")
    git(root, "config", "user.name", "T")
    git(root, "config", "core.autocrlf", "false")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "start")
    return root


def run_pytest(root: Path, *args: str, record: Path | None = None) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONPATH": str(REPO)}
    env.pop(gate_reach.ENV_VAR, None)
    plugin = []
    if record is not None:
        env[gate_reach.ENV_VAR] = str(record)
        plugin = ["-p", "tools.gate_reach"]
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--rootdir", str(root), *plugin, *args],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def test_the_recorder_notes_what_each_test_file_ran_and_what_a_session_fixture_ran_belongs_to_every_test(project):
    record = project / ".gate" / "reach.json"
    proc = run_pytest(project, "tests", record=record)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    data = json.loads(record.read_text(encoding="utf-8"))
    assert data["functions"]["jjcad/x.py::one"] == ["tests/test_one.py"] and data["functions"]["jjcad/x.py::two"] == ["tests/test_two.py"]
    assert data["functions"]["jjcad/x.py::shared"] == [gate_reach.SESSION]
    assert (
        data["files"] == ["tests/test_one.py", "tests/test_two.py"]
        and data["head"] == git(project, "rev-parse", "HEAD")
        and set(data["seconds"]) == set(data["files"])
    )


def test_a_planted_regression_is_still_caught_by_the_tests_the_cut_keeps(project):
    """N2's outcome: the import map keeps both files; the record keeps the one that runs the changed function, and it fails."""
    record = project / ".gate" / "reach.json"
    assert run_pytest(project, "tests", record=record).returncode == 0
    (project / "jjcad" / "x.py").write_text("def one():\n    return 99\n\n\ndef two():\n    return 2\n\n\ndef shared():\n    return 3\n", encoding="utf-8")
    base = git(project, "rev-parse", "HEAD")
    wide = ["tests/test_one.py", "tests/test_two.py"]
    kept, notes = gate_reach.narrowed(project, base, ["jjcad/x.py"], lambda _repo, _changed: list(wide), json.loads(record.read_text(encoding="utf-8")))
    assert kept == ["tests/test_one.py"], notes
    assert any("cuts the import map's 2 test file(s) to 1" in n for n in notes)
    proc = run_pytest(project, *kept)
    assert proc.returncode == 1 and "assert 99 == 1" in proc.stdout


def test_the_import_map_stands_with_no_record_a_stale_record_or_a_change_it_cannot_place(project, monkeypatch):
    base = git(project, "rev-parse", "HEAD")
    wide = ["tests/test_one.py", "tests/test_two.py"]
    select = lambda _repo, _changed: list(wide)  # noqa: E731
    assert gate_reach.narrowed(project, base, ["jjcad/x.py"], select)[0] == wide  # no record on disk
    stale = {**RECORD, "head": "0" * 40}
    kept, notes = gate_reach.narrowed(project, base, ["jjcad/x.py"], select, stale)
    assert kept == wide and "is not behind HEAD" in notes[0]
    never_seen = {"head": base, "files": wide, "seconds": {}, "functions": {}}
    (project / "jjcad" / "x.py").write_text(
        "LIMIT = 1\n\n\ndef one():\n    return 1\n\n\ndef two():\n    return 2\n\n\ndef shared():\n    return 3\n", encoding="utf-8"
    )
    assert gate_reach.narrowed(project, base, ["jjcad/x.py"], select, never_seen)[0] == wide  # a file the record never saw: the import map decides


def test_a_test_file_newer_or_edited_since_the_record_or_one_that_starts_a_child_process_keeps_its_place(project):
    base = git(project, "rev-parse", "HEAD")
    tests = project / "tests"
    (tests / "test_child.py").write_text(
        "import subprocess\nimport sys\n\n\ndef test_child():\n    subprocess.run([sys.executable, '-c', 'pass'])\n", encoding="utf-8"
    )
    (tests / "test_measured.py").write_text("def test_measured():\n    pass\n", encoding="utf-8")
    (tests / "test_three.py").write_text("def test_three():\n    pass\n", encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "more tests")
    head = git(project, "rev-parse", "HEAD")
    (tests / "test_new.py").write_text("def test_new():\n    pass\n", encoding="utf-8")
    (tests / "test_two.py").write_text(
        "from jjcad.x import two\n\n\ndef test_two():\n    assert two() == 2\n\n\ndef test_again():\n    assert two() == 2\n", encoding="utf-8"
    )
    wide = ["tests/test_child.py", "tests/test_measured.py", "tests/test_new.py", "tests/test_one.py", "tests/test_three.py", "tests/test_two.py"]
    known = ["tests/test_child.py", "tests/test_measured.py", "tests/test_one.py", "tests/test_three.py", "tests/test_two.py"]
    record = {"head": head, "files": known, "spawned": ["tests/test_measured.py"], "seconds": {}, "functions": {"jjcad/x.py::one": ["tests/test_one.py"]}}
    (project / "jjcad" / "x.py").write_text("def one():\n    return 99\n\n\ndef two():\n    return 2\n\n\ndef shared():\n    return 3\n", encoding="utf-8")

    def select(_repo, changed):
        return list(wide) if "jjcad/x.py" in changed else [t for t in wide if t in changed]

    kept, _notes = gate_reach.narrowed(project, base, ["jjcad/x.py"], select, record)
    assert kept == ["tests/test_child.py", "tests/test_measured.py", "tests/test_new.py", "tests/test_one.py", "tests/test_two.py"]  # test_three alone is cut


def test_a_failed_run_leaves_the_older_record_and_a_product_s_child_process_is_measured(project):
    """N2's review: a failing suite shows too little, so it replaces nothing; a test whose text starts no process but whose
    code does is on the record's list, and the run's own end adds nobody."""
    x = "import subprocess\nimport sys\n\n\ndef one():\n    subprocess.run([sys.executable, '-c', 'pass'])\n    return 1\n\n\ndef two():\n    return 2\n\n\ndef shared():\n    return 3\n"
    (project / "jjcad" / "x.py").write_text(x, encoding="utf-8")
    record = project / ".gate" / "reach.json"
    assert run_pytest(project, "tests", record=record).returncode == 0
    good = record.read_text(encoding="utf-8")
    assert json.loads(good)["spawned"] == ["tests/test_one.py"]
    (project / "tests" / "test_two.py").write_text("def test_two():\n    assert False\n", encoding="utf-8")
    assert run_pytest(project, "tests", record=record).returncode == 1
    assert record.read_text(encoding="utf-8") == good


def test_a_gone_file_keeps_the_test_files_the_record_holds_for_it(project):
    """N2's second review: the import map reads the disk, so it cannot see a gone file; the record alone names who ran it."""
    git(project, "mv", "jjcad/x.py", "jjcad/y.py")
    base = git(project, "rev-parse", "HEAD")
    record = {
        "head": base,
        "files": ["tests/test_one.py", "tests/test_lazy.py"],
        "seconds": {},
        "functions": {"jjcad/x.py::Shape.area": ["tests/test_lazy.py"]},
    }
    (project / "tests" / "test_lazy.py").write_text("def test_lazy():\n    pass\n", encoding="utf-8")
    git(project, "add", "tests/test_lazy.py")
    git(project, "commit", "-q", "-m", "moved")
    record["head"] = git(project, "rev-parse", "HEAD~0")
    old = "class Shape:\n    def area(self):\n        return 1\n"
    assert gate_reach.change_in(old, None).functions  # gone: its functions count
    kept, _notes = gate_reach.narrowed(project, base, ["jjcad/x.py"], lambda _repo, _changed: [], {**record, "head": base})
    assert "tests/test_lazy.py" in kept


def test_the_change_is_everything_since_the_record_so_a_call_added_before_the_last_push_counts(project):
    """N2's second review: commit A makes one() call two(), pushed; commit B changes two(). The record knows two() only by
    test_two, but one() changed since the record, so test_one stays."""
    head = git(project, "rev-parse", "HEAD")
    record = {
        "head": head,
        "files": ["tests/test_one.py", "tests/test_two.py"],
        "seconds": {},
        "functions": {"jjcad/x.py::one": ["tests/test_one.py"], "jjcad/x.py::two": ["tests/test_two.py"]},
    }
    (project / "jjcad" / "x.py").write_text(
        "def one():\n    return two() - 1\n\n\ndef two():\n    return 2\n\n\ndef shared():\n    return 3\n", encoding="utf-8"
    )
    git(project, "commit", "-q", "-am", "A")
    pushed = git(project, "rev-parse", "HEAD")
    (project / "jjcad" / "x.py").write_text(
        "def one():\n    return two() - 1\n\n\ndef two():\n    return 9\n\n\ndef shared():\n    return 3\n", encoding="utf-8"
    )
    wide = ["tests/test_one.py", "tests/test_two.py"]
    kept, _notes = gate_reach.narrowed(project, pushed, ["jjcad/x.py"], lambda _repo, _changed: list(wide), record)
    assert kept == wide


# ---------------------------------------------------------------------------- item M-R23 (Mr. Hamilton's H4)
# Each path of H4's five is shown by a planted regression the tests the cut keeps must catch, as M1's check was (chunk
# 6b's S11): a module-level name followed function by function; each way a read stays with the import map; the renewal's
# union for a file run in part; its adoption only at a commit of the tree it tested; one worker serving two test files.
SHARED = "\n\ndef shared():\n    return 3\n"


def write(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")


def commit(root: Path, files: dict[str, str]) -> None:
    write(root, files)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "made")


def record_of(root: Path) -> dict:
    """The record of a whole run of the made suite, as ``gate.py full`` writes it."""
    record = root / ".gate" / "reach.json"
    proc = run_pytest(root, "tests", record=record)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(record.read_text(encoding="utf-8"))


def cut(root: Path, changed: list[str], record: dict, wide: list[str]) -> tuple[list[str], list[str]]:
    return gate_reach.narrowed(root, git(root, "rev-parse", "HEAD"), changed, lambda _repo, _changed: list(wide), record)


def caught(root: Path, kept: list[str], *words: str, codes: tuple[int, ...] = (1,)) -> None:
    """The planted regression is caught by the tests the cut keeps: their run fails, saying these words (a module that
    no longer imports fails the collection: pytest's code 2)."""
    proc = run_pytest(root, *kept)
    assert proc.returncode in codes and all(word in proc.stdout for word in words), proc.stdout + proc.stderr


def test_a_changed_module_level_name_reaches_the_test_files_that_ran_a_function_reading_it(project):
    """Path 1: LIMIT is followed to one() in its own module and to three() in another, which imports it under a name of
    its own; test_two ran neither and names it nowhere, so it is dropped, and the planted change is still caught."""
    x = "LIMIT = 3\n\n\ndef one():\n    return LIMIT\n\n\ndef two():\n    return 2\n" + SHARED
    commit(project, {
        "jjcad/x.py": x,
        "jjcad/y.py": "from jjcad.x import LIMIT as CAP\n\n\ndef three():\n    return CAP + 1\n",
        "tests/test_one.py": "from jjcad.x import one\n\n\ndef test_one():\n    assert one() == 3\n",
        "tests/test_three.py": "from jjcad.y import three\n\n\ndef test_three():\n    assert three() == 4\n",
    })
    record = record_of(project)
    write(project, {"jjcad/x.py": x.replace("LIMIT = 3", "LIMIT = 4")})
    kept, notes = cut(project, ["jjcad/x.py"], record, ["tests/test_one.py", "tests/test_three.py", "tests/test_two.py"])
    assert kept == ["tests/test_one.py", "tests/test_three.py"], notes
    caught(project, kept, "assert 4 == 3", "assert 5 == 4")


# Each way a name is read where no recorded function shows it: the file goes to the import map (H4: "These stay
# fail-closed"), so test_one, the only test that would catch the plant, is kept though no function it ran reads LIMIT.
# two() reads LIMIT plainly and test_two runs it, so a cut that missed the read would keep test_two alone.
READS = {
    "a default argument": {"jjcad/x.py": "def one(limit=LIMIT):\n    return limit\n"},
    "a decorator": {
        "jjcad/x.py": "def tag(value):\n    def wrap(function):\n        function.value = value\n        return function\n\n    return wrap\n\n\n"
        "@tag(LIMIT)\ndef one():\n    return one.value\n"
    },
    "a class body": {"jjcad/x.py": "class Box:\n    size = LIMIT\n\n\ndef one():\n    return Box.size\n"},
    "another module's module-level statement": {
        "jjcad/x.py": "",
        "jjcad/y.py": "from jjcad.x import LIMIT\n\nDOUBLE = LIMIT\n\n\ndef one():\n    return DOUBLE\n",
    },
    "a string": {"jjcad/x.py": "import sys\n\n\ndef one():\n    return getattr(sys.modules[__name__], 'LIMIT')\n"},
    "a reader run at import": {
        "jjcad/x.py": "def table():\n    return LIMIT\n",
        "jjcad/y.py": "from jjcad.x import table\n\nTABLE = table()\n\n\ndef one():\n    return TABLE\n",
    },
    # item-check round 1, Mr. Hamilton's row 6: each other way the docstring names
    "a star import": {"jjcad/y.py": "from jjcad.x import *\n\n\ndef one():\n    return LIMIT\n"},
    "globals() in its own module": {"jjcad/x.py": "def one():\n    return globals()['LIM' + 'IT']\n"},
    "a tool": {"tools/report.py": "import jjcad.x\n\n\ndef one():\n    return jjcad.x.LIMIT\n", "<where>": "tools.report"},
    "a test helper": {"tests/helpers.py": "import jjcad.x\n\n\ndef one():\n    return jjcad.x.LIMIT\n", "<where>": "helpers"},
    "a memoised reader": {  # the cache runs one() once: the record shows test_one alone, test_three reads it too
        "jjcad/y.py": "from functools import lru_cache\n\nfrom jjcad.x import LIMIT\n\n\n@lru_cache\ndef one():\n    return LIMIT\n",
        "tests/test_three.py": "from jjcad.y import one\n\n\ndef test_three():\n    assert one() == 3\n",
    },
}


@pytest.mark.parametrize("kind", sorted(READS))
def test_a_name_read_at_import_or_by_string_leaves_its_file_to_the_import_map(project, kind):
    """Path 2, each fail-closed kind: a default argument, a decorator, a class body, another module's module-level
    statement, a string; a function reading the name that runs at import (its answer kept in another name), which
    test_two also runs, so the record alone would credit test_two; a star import, globals(), a tool and a test helper
    reading it, and a reader whose cache hides its later callers."""
    files = dict(READS[kind])
    where = files.pop("<where>", "jjcad.y" if "jjcad/y.py" in files else "jjcad.x")
    files["jjcad/x.py"] = "LIMIT = 3\n\n\ndef two():\n    return LIMIT\n" + SHARED + "\n\n" + files.get("jjcad/x.py", "")
    also = ", table" if "def table" in files["jjcad/x.py"] else ""
    commit(project, {
        **files,
        "tests/test_one.py": f"from {where} import one\n\n\ndef test_one():\n    assert one() == 3\n",
        "tests/test_two.py": f"from jjcad.x import two{also}\n\n\ndef test_two():\n    assert two() > 0{' and table() > 0' if also else ''}\n",
    })
    record = record_of(project)
    write(project, {"jjcad/x.py": files["jjcad/x.py"].replace("LIMIT = 3", "LIMIT = 4")})
    wide = sorted(["tests/test_one.py", "tests/test_two.py", *(rel for rel in files if rel.startswith("tests/test_"))])
    kept, notes = cut(project, ["jjcad/x.py"], record, wide)
    assert kept == wide, notes
    assert any(why in n for n in notes for why in ("read at import", "read by string", "is called at import", "cannot follow", "memoised", "does not see")), notes
    caught(project, kept, "assert 4 == 3")


def test_a_reorder_of_module_level_statements_is_a_module_change(project):
    """Item-check round 1, Mr. Hamilton's row 1: SCALE and LIMIT swap places, so importing the module now fails, and no
    binding's own text changed; the order of the module's statements sends the file to the import map."""
    w = "SCALE = 2\nLIMIT = 3 * SCALE\n\n\ndef six():\n    return LIMIT\n\n\ndef seven():\n    return 7\n"
    commit(project, {
        "jjcad/w.py": w,
        "tests/test_six.py": "from jjcad.w import six\n\n\ndef test_six():\n    assert six() == 6\n",
        "tests/test_seven.py": "from jjcad.w import seven\n\n\ndef test_seven():\n    assert seven() == 7\n",
    })
    record = record_of(project)
    assert gate_reach.change_in(w, w.replace("SCALE = 2\nLIMIT = 3 * SCALE", "LIMIT = 3 * SCALE\nSCALE = 2")).module
    assert not gate_reach.change_in(w, "NEW = 1\n" + w.replace("SCALE = 2", "SCALE = 5")).module  # an added name, a changed value: no reorder
    write(project, {"jjcad/w.py": w.replace("SCALE = 2\nLIMIT = 3 * SCALE", "LIMIT = 3 * SCALE\nSCALE = 2")})
    kept, notes = cut(project, ["jjcad/w.py"], record, ["tests/test_seven.py", "tests/test_six.py"])
    assert kept == ["tests/test_seven.py", "tests/test_six.py"], notes
    caught(project, ["tests/test_seven.py"], "NameError", codes=(2,))  # test_seven ran nothing reading either name


def test_a_name_passed_on_under_a_new_name_is_followed_to_its_readers(project):
    """Item-check round 1, Mr. Hamilton's row 2 and the reviewer's row 3 (a): y re-exports LIMIT as CAP, z reads y's
    CAP and never names LIMIT; the name is followed under CAP too, so test_four, which ran z's reader, is kept."""
    x = "LIMIT = 3\n\n\ndef one():\n    return LIMIT\n\n\ndef two():\n    return 2\n" + SHARED
    commit(project, {
        "jjcad/x.py": x,
        "jjcad/y.py": "from jjcad.x import LIMIT as CAP  # noqa: F401 - passed on\n",
        "jjcad/z.py": "from jjcad.y import CAP\n\n\ndef four():\n    return CAP + 2\n",
        "tests/test_one.py": "from jjcad.x import one\n\n\ndef test_one():\n    assert one() == 3\n",
        "tests/test_four.py": "from jjcad.z import four\n\n\ndef test_four():\n    assert four() == 5\n",
    })
    record = record_of(project)
    write(project, {"jjcad/x.py": x.replace("LIMIT = 3", "LIMIT = 4")})
    kept, notes = cut(project, ["jjcad/x.py"], record, ["tests/test_four.py", "tests/test_one.py", "tests/test_two.py"])
    assert kept == ["tests/test_four.py", "tests/test_one.py"], notes
    caught(project, kept, "assert 6 == 5", "assert 4 == 3")


def test_a_removed_name_sends_its_file_to_the_import_map(project):
    """Item-check round 1, the reviewer's row 3 (b): y imports LIMIT and reads it in no function; removing LIMIT fails
    every import of y, so the file goes to the import map and test_y, which only imports y, is kept."""
    w = "LIMIT = 3\n\n\ndef six():\n    return 6\n\n\ndef seven():\n    return LIMIT\n"
    commit(project, {
        "jjcad/w.py": w,
        "jjcad/y.py": "from jjcad.w import LIMIT  # noqa: F401 - passed on\n\n\ndef why():\n    return 'y'\n",
        "tests/test_seven.py": "from jjcad.w import seven\n\n\ndef test_seven():\n    assert seven() == 3\n",
        "tests/test_y.py": "from jjcad.y import why\n\n\ndef test_y():\n    assert why() == 'y'\n",
    })
    record = record_of(project)
    assert gate_reach.change_in(w, w.replace("LIMIT = 3\n", "")).module
    write(project, {"jjcad/w.py": w.replace("LIMIT = 3\n", "")})  # seven() reads it still: its file alone by the name
    kept, notes = cut(project, ["jjcad/w.py"], record, ["tests/test_seven.py", "tests/test_y.py"])
    assert kept == ["tests/test_seven.py", "tests/test_y.py"], notes
    caught(project, ["tests/test_y.py"], "ImportError", codes=(2,))


def test_a_changed_function_called_at_import_leaves_its_file_to_the_import_map(project):
    """Path 2 too: compute() runs at import (LIMIT holds its answer) and in test_two; the record credits test_two alone
    beside the import, so only the import map keeps test_one, which reads what the import computed."""
    x = "def compute():\n    return 7\n\n\nLIMIT = compute()\n\n\ndef one():\n    return LIMIT\n" + SHARED
    commit(project, {
        "jjcad/x.py": x,
        "tests/test_one.py": "from jjcad.x import one\n\n\ndef test_one():\n    assert one() == 7\n",
        "tests/test_two.py": "from jjcad.x import compute\n\n\ndef test_two():\n    assert compute() > 0\n",
    })
    record = record_of(project)
    assert set(record["functions"]["jjcad/x.py::compute"]) == {gate_reach.SESSION, gate_reach.IMPORT, "tests/test_two.py"}, record["functions"]
    write(project, {"jjcad/x.py": x.replace("return 7", "return 8")})
    kept, notes = cut(project, ["jjcad/x.py"], record, ["tests/test_one.py", "tests/test_two.py"])
    assert kept == ["tests/test_one.py", "tests/test_two.py"] and any("cannot place" in n for n in notes), notes  # item M-R29: by its marks
    # a record without the marks (one written before item M-R29) still keeps test_one: the call at import is read
    unmarked = {**record, "functions": {k: [f for f in v if f not in gate_reach.MARKS] or v for k, v in record["functions"].items()}}
    kept, notes = cut(project, ["jjcad/x.py"], unmarked, ["tests/test_one.py", "tests/test_two.py"])
    assert kept == ["tests/test_one.py", "tests/test_two.py"] and any("called at import" in n for n in notes), notes
    caught(project, kept, "assert 8 == 7")


def test_a_renewal_adds_to_a_file_it_ran_in_part_and_replaces_one_it_ran_whole(project):
    """Path 3: the quick gate ran test_one in part (one node, as a smoke node runs) and test_two whole. test_one's
    two() is kept beside its new functions, so a change to two() still keeps test_one, the only test that catches it."""
    commit(project, {
        "tests/test_one.py": "from jjcad.x import one, two\n\n\ndef test_a():\n    assert one() == 1\n\n\ndef test_b():\n    assert two() == 2\n",
        "tests/test_two.py": "from jjcad.x import two\n\n\ndef test_two():\n    assert two() > 0\n",
    })
    record_of(project)
    renewal = gate_reach.pending_path(project, "quick")
    proc = run_pytest(project, "tests/test_one.py::test_a", "tests/test_two.py", record=renewal)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    gate_reach.keep(renewal, git(project, "rev-parse", "HEAD^{tree}"), "quick", ["tests/test_two.py"])
    notes = gate_reach.adopt(project)
    record = json.loads((project / ".gate" / "reach.json").read_text(encoding="utf-8"))
    assert any("adopted" in n for n in notes) and not renewal.exists(), notes
    assert sorted(record["functions"]["jjcad/x.py::two"]) == ["tests/test_one.py", "tests/test_two.py"], record["functions"]
    write(project, {"jjcad/x.py": "def one():\n    return 1\n\n\ndef two():\n    return 3\n" + SHARED})
    kept, notes = cut(project, ["jjcad/x.py"], record, ["tests/test_one.py", "tests/test_two.py"])
    assert "tests/test_one.py" in kept, notes
    caught(project, kept, "assert 3 == 2")
    # a file run whole is replaced: its old functions go, a file run in part keeps them, an unrun file stands
    old = {"head": "a", "files": ["w.py", "p.py", "u.py"], "seconds": {"w.py": 9.0, "p.py": 9.0, "u.py": 9.0}, "spawned": ["w.py", "p.py"],
           "functions": {"j.py::gone": ["w.py", "p.py", "u.py"], "j.py::kept": ["u.py"]}}
    new = {"files": ["w.py", "p.py"], "whole": ["w.py"], "seconds": {"w.py": 1.0, "p.py": 0.5}, "spawned": [], "functions": {"j.py::new": ["w.py", "p.py"]}}
    renewed = gate_reach.merged(old, new, "b")
    assert renewed["functions"] == {"j.py::gone": ["p.py", "u.py"], "j.py::kept": ["u.py"], "j.py::new": ["p.py", "w.py"]}, renewed
    assert renewed["seconds"] == {"w.py": 1.0, "p.py": 9.0, "u.py": 9.0} and renewed["spawned"] == ["p.py"] and renewed["head"] == "b", renewed


# Four tests of one file, each running a function of its own and noting the process it ran in.
SPLIT = """import os
from pathlib import Path

import pytest
from jjcad import y


@pytest.mark.parametrize("n", range(4))
def test_part(n):
    (Path(__file__).resolve().parents[1] / ".gate" / f"part{n}.pid").write_text(str(os.getpid()), encoding="utf-8")
    assert getattr(y, f"part{n}")() == n
"""


@pytest.fixture
def split(project):
    """The project with a test file whose tests two workers share, and how each worker's tests fell (process by test)."""
    commit(project, {"jjcad/y.py": "\n\n".join(f"def part{n}():\n    return {n}\n" for n in range(4)), "tests/test_split.py": SPLIT})
    (project / ".gate").mkdir(exist_ok=True)

    def across(record: Path) -> subprocess.CompletedProcess:
        return run_pytest(project, "tests", "-n", "2", "--dist", "load", record=record)

    return across


def test_a_recording_across_workers_holds_what_every_worker_saw_a_test_file_run(project, split):
    """Item M-R25 (Mr. Hamilton's H2: "the xdist reach record holds every function the serial record holds, shown by a test
    seen failing first with a merge that keeps one worker's set"): a file two workers shared has both workers' functions,
    so a change to any of them still keeps it, and the recording has the shape and the head a run of one process writes."""
    serial, across = project / ".gate" / "serial.json", project / ".gate" / "across.json"
    assert run_pytest(project, "tests", "-p", "no:xdist", record=serial).returncode == 0
    proc = split(across)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    pids = {(project / ".gate" / f"part{n}.pid").read_text(encoding="utf-8") for n in range(4)}
    assert len(pids) == 2, f"one worker ran the whole file: {pids}"
    one, two = (json.loads(path.read_text(encoding="utf-8")) for path in (serial, across))
    assert {key for key, files in two["functions"].items() if "tests/test_split.py" in files} == {f"jjcad/y.py::part{n}" for n in range(4)}, two["functions"]
    assert gate_reach.not_held(one, two) == {} and two["functions"]["jjcad/x.py::shared"] == [gate_reach.SESSION]
    assert two["files"] == one["files"] and two["head"] == git(project, "rev-parse", "HEAD") and two["recorder"] == gate_reach.RECORDER
    assert set(two["seconds"]) == set(one["seconds"]) and not gate_reach.parts_folder(across).exists()


def test_a_worker_that_left_no_part_leaves_the_older_record_and_says_so(project, split):
    """It fails closed: a recording short of one worker's tests would read as "no test file runs this function"."""
    write(project, {"tests/conftest.py": "import os\nfrom pathlib import Path\n\n\ndef pytest_unconfigure(config):\n    worker = getattr(config, 'workerinput', {}).get('workerid')\n"
                    "    if worker == 'gw1':\n        (Path(os.environ['JJCAD_GATE_REACH']).with_suffix('.parts') / 'gw1.json').unlink()\n"})
    # the part is gone before the main process reads it: a worker's own end (its session's finish, where the part is written)
    # is told after every plugin's, so the test takes it from a hook wrapped round that one
    write(project, {"tests/conftest.py": "import os\nfrom pathlib import Path\nimport pytest\n\n\n@pytest.hookimpl(wrapper=True)\ndef pytest_sessionfinish(session):\n    out = yield\n"
                    "    if getattr(session.config, 'workerinput', {}).get('workerid') == 'gw1':\n        (Path(os.environ['JJCAD_GATE_REACH']).with_suffix('.parts') / 'gw1.json').unlink()\n    return out\n"})
    record = project / ".gate" / "reach.json"
    record.write_text("the older record", encoding="utf-8")
    proc = split(record)
    assert proc.returncode == 0 and "reach: nothing recorded: worker gw1 left no part (item M-R25)" in proc.stdout, proc.stdout + proc.stderr
    assert record.read_text(encoding="utf-8") == "the older record" and not gate_reach.parts_folder(record).exists()


def test_a_worker_s_part_without_a_file_it_ran_leaves_nothing_recorded(tmp_path):
    """Item-check round 1, the reviewer's major: a part that reads complete but lacks a file its worker ran (a part written
    before the file's tests, a worker that wrote another's) would credit that file with nothing; nothing is recorded."""
    out = tmp_path / "full-workers-1.json"
    gatherer = gate_reach.Gatherer(out)
    for worker, file in (("gw0", "tests/a.py"), ("gw0", "tests/b.py"), ("gw1", "tests/c.py")):
        gatherer.reported(SimpleNamespace(node=SimpleNamespace(gateway=SimpleNamespace(id=worker)), nodeid=f"{file}::test_x"))
    part = {"head": "", "date": "d", "recorder": 2, "seconds": {}, "spawned": [], "functions": {"j.py::f": ["tests/a.py"]}}
    gate_reach.write_recording(gate_reach.parts_folder(out) / "gw0.json", {**part, "files": ["tests/a.py"]})
    gate_reach.write_recording(gate_reach.parts_folder(out) / "gw1.json", {**part, "files": ["tests/c.py"]})
    assert gatherer.finish("h") == "reach: nothing recorded: worker gw0 left a part without tests/b.py (item M-R25)"
    assert not out.exists() and not gate_reach.parts_folder(out).exists()


def test_holds_names_what_a_recording_across_workers_lacks(project, capsys):
    """The item's proof and its detector, as a command: each test file that the second recording falls short on."""
    one = {"head": "a", "date": "d", "recorder": 2, "files": ["t/a.py", "t/b.py"], "seconds": {}, "spawned": [],
           "functions": {"j.py::f": ["t/a.py", "t/b.py"], "j.py::g": ["t/b.py", gate_reach.SESSION]}}
    two = {**one, "functions": {"j.py::f": ["t/a.py"], "j.py::g": ["t/b.py"]}}
    for name, data in (("one", one), ("two", two)):
        (project / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")
    assert gate_reach.main(["holds", str(project / "one.json"), str(project / "two.json")]) == 1
    assert "t/b.py: 1 function(s) missing: j.py::f" in capsys.readouterr().out
    assert gate_reach.main(["holds", str(project / "two.json"), str(project / "one.json")]) == 0
    assert "0 test file(s) short" in capsys.readouterr().out
    # a test file that runs other examples in another process, and a UI test file, which runs one at a time in both, are
    # named with the reason and not counted (item-check round 1, Mr. Hamilton's FLAG 4: a UI file's leftover timer)
    varied = next(iter(gate_reach.VARIES))
    ui = "tests/ui/test_w.py"
    (project / "one.json").write_text(json.dumps({**one, "files": [varied, ui], "functions": {"j.py::f": [varied, ui]}}), encoding="utf-8")
    assert gate_reach.main(["holds", str(project / "one.json"), str(project / "two.json")]) == 0
    out = capsys.readouterr().out
    assert f"{varied}: 1 function(s) missing, not counted: Hypothesis draws" in out and f"{ui}: 1 function(s) missing, not counted: a UI test file" in out, out


def test_a_level_s_two_recordings_are_one_and_one_missing_leaves_none(project):
    """A level's two runs (across workers, then one at a time) leave a recording each: joined into the first, a file both
    ran holding both's functions; where one run left none, neither is kept."""
    part = {"head": "a", "date": "2026-01-01", "recorder": 2, "files": ["t.py"], "seconds": {"t.py": 1.5}, "spawned": [], "functions": {"j.py::f": ["t.py"]}}
    other = {**part, "date": "2026-01-02", "seconds": {"t.py": 0.25}, "spawned": ["t.py"], "functions": {"j.py::g": ["t.py"]}}
    first, second = project / ".gate" / "reach-pending" / "full-workers-1.json", project / ".gate" / "reach-pending" / "full-alone-1.json"
    gate_reach.write_recording(first, part)
    gate_reach.write_recording(second, other)
    assert gate_reach.join([first, second]) == [] and not second.exists()
    joined = json.loads(first.read_text(encoding="utf-8"))
    assert joined["functions"] == {"j.py::f": ["t.py"], "j.py::g": ["t.py"]} and joined["seconds"] == {"t.py": 1.75} and joined["spawned"] == ["t.py"]
    notes = gate_reach.join([first, second])
    assert len(notes) == 1 and "a run of this level left no recording" in notes[0] and not first.exists(), notes


def test_a_test_file_a_tier_left_unrun_is_kept_by_every_cut_until_a_level_runs_it_whole(project):
    """Item M-R24: a quick gate's tier leaves a reached UI test file to the item's full gate, and its renewal moves the
    record's commit past the change, so the file's entries are older than the code it was left for. one() calls two() since
    the commit test_one was left at; a later change of two() that only test_one catches still keeps test_one, until a
    level runs it whole."""
    commit(project, {"tests/test_two.py": "from jjcad.x import two\n\n\ndef test_two():\n    assert two() > 0\n"})
    record_of(project)
    commit(project, {"jjcad/x.py": "def one():\n    return two() - 1\n\n\ndef two():\n    return 2\n" + SHARED})
    tree = git(project, "rev-parse", "HEAD^{tree}")
    wide = ["tests/test_one.py", "tests/test_two.py"]

    def renewed(left: list[str], *ran: str) -> dict:
        renewal = gate_reach.pending_path(project, "quick")
        proc = run_pytest(project, *ran, record=renewal)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        gate_reach.keep(renewal, tree, "quick", list(ran), left)
        assert any("adopted" in note for note in gate_reach.adopt(project))
        return json.loads((project / ".gate" / "reach.json").read_text(encoding="utf-8"))

    record = renewed(["tests/test_one.py"], "tests/test_two.py")
    assert record["left"] == ["tests/test_one.py"] and record["functions"]["jjcad/x.py::two"] == ["tests/test_two.py"], record
    write(project, {"jjcad/x.py": "def one():\n    return two() - 1\n\n\ndef two():\n    return 3\n" + SHARED})
    kept, notes = cut(project, ["jjcad/x.py"], record, wide)
    assert kept == wide, (kept, notes)
    caught(project, kept, "assert 2 == 1")
    kept, _notes = cut(project, ["jjcad/x.py"], record, ["tests/test_two.py"])
    assert kept == ["tests/test_two.py"], "a file the import map does not reach was kept"

    git(project, "checkout", "-q", "--", "jjcad/x.py")
    record = renewed([], "tests/test_one.py")
    assert record["left"] == [] and record["functions"]["jjcad/x.py::two"] == wide, "a level that ran the file whole left it marked"
    assert gate_reach.merged({**record, "left": ["tests/test_one.py"]}, {"files": wide, "whole": None, "functions": {}}, "c")["left"] == []


def test_a_renewal_is_adopted_only_at_a_commit_of_the_tree_it_tested(project):
    """Path 4: a renewal of an edit later thrown away is discarded, so the record still holds that test_one runs two();
    one whose tree a commit holds is adopted, with that commit as the record's head."""
    x = "def one():\n    return two() + 1\n\n\ndef two():\n    return 2\n" + SHARED
    commit(project, {
        "jjcad/x.py": x,
        "tests/test_one.py": "from jjcad.x import one\n\n\ndef test_one():\n    assert one() == 3\n",
        "tests/test_two.py": "from jjcad.x import two\n\n\ndef test_two():\n    assert two() > 0\n",
    })
    record_of(project)
    reach = project / ".gate" / "reach.json"

    def quick_on_the_edit() -> Path:
        write(project, {"jjcad/x.py": x.replace("return two() + 1", "return 3")})  # one() no longer calls two()
        renewal = gate_reach.pending_path(project, "quick")
        proc = run_pytest(project, "tests/test_one.py", record=renewal)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        gate_reach.keep(renewal, gate_reach.working_tree(project), "quick", ["tests/test_one.py"])
        return renewal

    renewal = quick_on_the_edit()
    assert any("waits for a commit" in n for n in gate_reach.adopt(project)) and renewal.exists()
    git(project, "checkout", "--", "jjcad/x.py")  # the tested edit thrown away
    assert any("discarded" in n for n in gate_reach.adopt(project)) and not renewal.exists()
    record = json.loads(reach.read_text(encoding="utf-8"))
    assert sorted(record["functions"]["jjcad/x.py::two"]) == ["tests/test_one.py", "tests/test_two.py"], record["functions"]
    write(project, {"jjcad/x.py": x.replace("return 2", "return 5")})
    kept, notes = cut(project, ["jjcad/x.py"], record, ["tests/test_one.py", "tests/test_two.py"])
    assert "tests/test_one.py" in kept, notes
    caught(project, kept, "assert 6 == 3")
    git(project, "checkout", "--", "jjcad/x.py")
    renewal = quick_on_the_edit()
    git(project, "commit", "-q", "-am", "one() computes alone")
    assert any("adopted" in n for n in gate_reach.adopt(project)) and not renewal.exists()
    record = json.loads(reach.read_text(encoding="utf-8"))
    assert record["head"] == git(project, "rev-parse", "HEAD") and record["functions"]["jjcad/x.py::two"] == ["tests/test_two.py"], record


POOL = {
    "jjcad/__main__.py": (
        "import json\nimport os\nimport sys\n\nfrom jjcad import work\n\n\n"
        "def serve():\n"
        '    """One worker taking job after job, as one reused across test files would."""\n'
        "    work.startup()\n"
        "    for line in sys.stdin:\n"
        "        message = json.loads(line)\n"
        "        sys.audit('jjcad.job.taken', message)\n"
        "        if message['kind'] == 'die':\n"
        "            os._exit(3)\n"
        "        sys.stdout.write(json.dumps({'result': getattr(work, message['kind'])()}) + '\\n')\n"
        "        sys.stdout.flush()\n\n\n"
        "if '--job' in sys.argv:\n    serve()\n"
    ),
    "jjcad/work.py": "def startup():\n    return 0\n\n\ndef one():\n    return 1\n\n\ndef two():\n    return 2\n",
    "jjcad/client.py": (
        "import json\nimport subprocess\nimport sys\n\n\n"
        "class Pool:\n"
        "    def __init__(self):\n"
        "        self.proc = subprocess.Popen([sys.executable, '-m', 'jjcad', '--job', 'pool'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)\n\n"
        "    def run(self, job, kind):\n"
        "        message = {'type': 'start', 'job': job, 'kind': kind}\n"
        "        sys.audit('jjcad.job.sent', message)\n"
        "        self.proc.stdin.write(json.dumps(message) + '\\n')\n"
        "        self.proc.stdin.flush()\n"
        "        line = self.proc.stdout.readline()\n"
        "        return json.loads(line)['result'] if line else None\n\n"
        "    def close(self):\n"
        "        self.proc.stdin.close()\n"
        "        self.proc.wait(60)\n"
        "        self.proc.stdout.close()\n"
    ),
    "tests/conftest.py": (
        "import pytest\n\nfrom jjcad.client import Pool\n\n\n"
        "@pytest.fixture(scope='session')\ndef pool():\n    pool = Pool()\n    yield pool\n    pool.close()\n"
    ),
    "tests/test_a.py": "def test_a(pool):\n    assert pool.run('a1', 'one') == 1\n",
    "tests/test_b.py": "def test_b(pool):\n    assert pool.run('b1', 'two') == 2\n",
}


def test_one_worker_serving_two_test_files_credits_each_its_own_job(project):
    """Path 5: one worker, started by a session-wide fixture, takes test_a's job and then test_b's; the record credits
    one() to test_a and two() to test_b (what ran before its first job to that job's sender), and neither file is kept
    as a starter of a process out of sight. The planted change to two() keeps test_b alone, which catches it."""
    commit(project, POOL)
    record = record_of(project)
    functions = record["functions"]
    assert functions["jjcad/work.py::one"] == ["tests/test_a.py"] and functions["jjcad/work.py::two"] == ["tests/test_b.py"], functions
    # what ran before the first job is the state every job runs on (item-check round 1, the reviewer's row 4): each job's
    assert sorted(functions["jjcad/work.py::startup"]) == ["tests/test_a.py", "tests/test_b.py"] and record["spawned"] == [], record
    assert not list((project / ".gate").glob("*.workers")), "the worker folder is removed with the run"
    write(project, {"jjcad/work.py": POOL["jjcad/work.py"].replace("return 2", "return 3")})
    kept, notes = cut(project, ["jjcad/work.py"], record, ["tests/test_a.py", "tests/test_b.py", "tests/test_one.py", "tests/test_two.py"])
    assert kept == ["tests/test_b.py"], notes
    caught(project, kept, "assert 3 == 2")


def test_a_job_whose_worker_left_no_record_keeps_the_file_that_sent_it(project):
    """Path 5 too: the worker dies in test_c's job and writes nothing, so neither test_a's job nor test_c's is on the
    record: both files are kept whatever the record says, as a test that starts a process out of sight is."""
    files = {rel: text for rel, text in POOL.items() if rel != "tests/test_b.py"}
    commit(project, {**files, "tests/test_c.py": "def test_c(pool):\n    assert pool.run('c1', 'die') is None\n"})
    record = record_of(project)
    assert record["spawned"] == ["tests/test_a.py", "tests/test_c.py"] and "jjcad/work.py::one" not in record["functions"], record


def test_the_recorder_hears_the_job_events_by_the_names_jjcad_raises_them():
    """jjcad.core.jobs raises the two audit events the recorder and its start-up module hear, and names the thread that
    starts a worker by the job's id."""
    import inspect

    from jjcad.core import jobs

    assert (gate_reach.SENT_EVENT, gate_reach.TAKEN_EVENT) == (jobs.SENT_EVENT, jobs.TAKEN_EVENT)
    assert "sys.audit(SENT_EVENT, self._start_message)" in inspect.getsource(jobs.Job.start)
    gate_text = (REPO / "tools" / "gate.py").read_text(encoding="utf-8")  # the gate names the folder the renewals wait in
    assert f'REACH_PENDING = Path(".gate") / "{gate_reach.PENDING.name}"' in gate_text and gate_reach.PENDING.parent.name == ".gate"


def test_a_job_s_key_is_the_one_its_worker_reads_and_never_fails_the_job():
    """Item-check round 1, the reviewer's note 14: params with int and str keys failed json.dumps(sort_keys=True), and
    the hook's error escaped into Job.start. The key is the message as the worker reads it back from JSON."""
    message = {"type": "start", "job": "job1", "kind": "k", "params": {1: "one", "b": [2, 3.5]}}
    assert gate_reach.message_key(message) == gate_reach.message_key(json.loads(json.dumps(message)))
    recorder = gate_reach.Recorder(REPO, REPO / ".gate" / "unused.json")  # made, not started: its hook called by hand
    recorder.current_file = "tests/test_t.py"
    recorder.heard(gate_reach.SENT_EVENT, (message,))
    recorder.heard(gate_reach.SENT_EVENT, ({"params": {(1, 2): "a key no JSON holds"}},))  # no raise: its sender is kept instead
    assert list(recorder.sent) == [gate_reach.message_key(message)] and recorder.spawned == {"tests/test_t.py"}, (recorder.sent, recorder.spawned)


def test_jjcad_reads_a_module_s_names_by_a_computed_name_only_where_the_list_says():
    """Item-check round 1, Mr. Hamilton's row 11: a module's names read by a computed name (getattr on a module, vars,
    __dict__, getmembers, sys.modules) are out of the syntax reading's sight; each place jjcad does it is listed with
    the rule that covers it, and a new one fails here until it is read and listed."""
    found = {
        path.relative_to(REPO).as_posix()
        for path in (REPO / "jjcad").rglob("*.py")
        if gate_reach._NAMESPACE_READ.search(path.read_text(encoding="utf-8", errors="replace"))
    }
    assert found == set(gate_reach.NAMESPACE_READERS), found


def test_a_same_size_edit_with_an_old_time_is_still_edited_since_the_record(tmp_path):
    """Item-check round 1, the reviewer's note 17: the change is read from an index of its own, so an edit whose size
    and time match the index's entry is still a change (git's diff against the real index passes it over)."""
    root = tmp_path / "r"
    path = root / "jjcad" / "x.py"
    write(root, {"jjcad/x.py": "def one():\n    return 1\n", ".gitignore": ".gate/\n__pycache__/\n"})
    for args in (("init", "-q"), ("config", "core.autocrlf", "false"), ("config", "user.email", "t@example.com"), ("config", "user.name", "T"),
                 ("add", "-A"), ("commit", "-q", "-m", "start"), ("config", "core.trustctime", "false")):
        git(root, *args)
    old = path.stat().st_mtime_ns - 10 * 10**9  # an entry older than the index is trusted by its time
    os.utime(path, ns=(old, old))
    git(root, "add", "jjcad/x.py")
    head = git(root, "rev-parse", "HEAD")
    path.write_text("def one():\n    return 7\n", encoding="utf-8", newline="\n")  # the same size
    os.utime(path, ns=(old, old))
    assert gate_reach.edited_since(root, head) == {"jjcad/x.py"}


# ---------------------------------------------------------------------------- item M-R29 (Mr. Hamilton's R1, S297, N4)
# E1 to E3: a def, a class or an import moved runs the import differently though no unit's own text changed. Each module
# sits beside the fixture's jjcad/x.py, which the conftest imports, so a module that no longer imports fails its own
# test files' collection (pytest's code 2) and not the conftest's.
MOVES = {
    "E1, a def moved above the binding its default reads": (
        "LIMIT = 3\n\n\ndef six(limit=LIMIT):\n    return limit * 2\n\n\ndef seven():\n    return 7\n",
        "def six(limit=LIMIT):\n    return limit * 2\n\n\nLIMIT = 3\n\n\ndef seven():\n    return 7\n",
        ("NameError",),
        (2,),
    ),
    "E2, two registered defs swapped": (
        "TOOLS = []\n\n\ndef register(function):\n    TOOLS.append(function)\n    return function\n\n\n"
        "@register\ndef six():\n    return 6\n\n\n@register\ndef seven():\n    return 7\n\n\ndef first():\n    return TOOLS[0]()\n",
        "TOOLS = []\n\n\ndef register(function):\n    TOOLS.append(function)\n    return function\n\n\n"
        "@register\ndef seven():\n    return 7\n\n\n@register\ndef six():\n    return 6\n\n\ndef first():\n    return TOOLS[0]()\n",
        ("assert 7 == 6",),
        (1,),
    ),
    "E3, a class moved above its base": (
        "class Base:\n    size = 6\n\n\nclass Box(Base):\n    def six(self):\n        return self.size\n\n\ndef seven():\n    return 7\n",
        "class Box(Base):\n    def six(self):\n        return self.size\n\n\nclass Base:\n    size = 6\n\n\ndef seven():\n    return 7\n",
        ("NameError",),
        (2,),
    ),
    # item-check round 1, note 13: an import's move as a made repository too
    "E1b, an import moved below the binding that reads it": (
        "import os\n\nSEP = os.sep\n\n\ndef six():\n    return 6\n\n\ndef seven():\n    return 7\n",
        "SEP = os.sep\n\nimport os\n\n\ndef six():\n    return 6\n\n\ndef seven():\n    return 7\n",
        ("NameError",),
        (2,),
    ),
}
MOVE_TESTS = {
    "tests/test_six.py": "from jjcad import w\n\n\ndef test_six():\n    six = w.first() if hasattr(w, 'first') else w.Box().six() if hasattr(w, 'Box') else w.six()\n    assert six == 6\n",
    "tests/test_seven.py": "from jjcad.w import seven\n\n\ndef test_seven():\n    assert seven() == 7\n",
}


@pytest.mark.parametrize("case", sorted(MOVES))
def test_a_moved_def_class_or_import_is_a_module_change(project, case):
    """R1: the order of a module's statements holds its defs, classes and imports, so each move keeps every test file
    of the import map; test_seven ran nothing that changed and catches the plant (the import fails, or the registry
    now starts with seven)."""
    before, after, words, codes = MOVES[case]
    commit(project, {"jjcad/w.py": before, **MOVE_TESTS})
    record = record_of(project)
    write(project, {"jjcad/w.py": after})
    wide = ["tests/test_one.py", "tests/test_seven.py", "tests/test_six.py", "tests/test_two.py"]
    kept, notes = cut(project, ["jjcad/w.py"], record, wide)
    assert kept == wide, notes
    caught(project, ["tests/test_seven.py"] if codes == (2,) else ["tests/test_six.py"], *words, codes=codes)
    assert gate_reach.change_in(before, after) == gate_reach.Change(frozenset(), frozenset(), True)  # no unit's own text changed


ONE, TWO = "def one():\n    return 1\n", "def two():\n    return 2\n"
SHAPE, TYPED, DEFERRED = "class Shape:\n    pass\n", "def one(a: Shape) -> Shape:\n    return a\n", "from __future__ import annotations\n"
CALLED = "def helper():\n    return one()\n\n\nVALUE = helper()\n"
AREA, NAME = "    def area(self):\n        return 1\n", "    @property\n    def name(self):\n        return 'n'\n"
SETTER = "    @name.setter\n    def name(self, value):\n        pass\n"
GLOBAL = "def setup():\n    global one\n    one = 2\n\n\nsetup()\n"
# (before, after, whether the move is a module change), each case seen failing on its own (item-check round 1, note 16)
FREE_MOVES = {
    "two plain defs swapped": (ONE + TWO, TWO + ONE, False),
    "a plain def past a class, its annotations deferred": (DEFERRED + SHAPE + TYPED, DEFERRED + TYPED + SHAPE, False),
    "a def above the class its evaluated annotation reads": (SHAPE + TYPED, TYPED + SHAPE, True),
    "an import below its reader": ("import os\nSEP = os.sep\n", "SEP = os.sep\nimport os\n", True),
    "a def run at import through another def": (ONE + CALLED, CALLED + ONE, True),
    "a def and a later binding of its name": (ONE + "one = 5\n", "one = 5\n" + ONE, True),
    "a plain method past a property": ("class Shape:\n" + AREA + "\n" + NAME, "class Shape:\n" + NAME + "\n" + AREA, False),
    "a plain method past a property's two halves": ("class Shape:\n" + NAME + "\n" + SETTER + "\n" + AREA, "class Shape:\n" + AREA + "\n" + NAME + "\n" + SETTER, False),
    "a property's halves swapped": ("class Shape:\n" + NAME + "\n" + SETTER, "class Shape:\n" + SETTER + "\n" + NAME, True),
    # item-check round 1, rows 1 and 6: a binding of the name inside a block, a star import, a global rebinding
    "a def past a try block importing its name": (ONE + "try:\n    from fast import one\nexcept ImportError:\n    pass\n",
                                                  "try:\n    from fast import one\nexcept ImportError:\n    pass\n" + ONE, True),
    "a def past an if block defining its name": ("FAST = True\n" + ONE + "if FAST:\n    def one():\n        return 2\n",
                                                 "FAST = True\nif FAST:\n    def one():\n        return 2\n" + ONE, True),
    "a def past a star import": (ONE + "from fast import *\n", "from fast import *\n" + ONE, True),
    "a def a function rebinds by global": (ONE + GLOBAL, GLOBAL + ONE, True),
}


@pytest.mark.parametrize("case", sorted(FREE_MOVES))
def test_a_plain_def_moves_free_and_an_import_or_a_def_the_import_runs_does_not(case):
    """R1's exception: a def that runs nothing at its definition, the only binding of its name, and that nothing the
    import runs names moves free; an import moved below its reader, a def called at import (directly or through another
    def), bound twice (a later binding, an import or a def in a block, a star import, a global rebinding), or a
    decorated one does not."""
    before, after, module = FREE_MOVES[case]
    assert gate_reach.change_in(before, after).module is module


def test_a_function_a_session_fixture_ran_sends_its_file_to_the_import_map(project):
    """E4 (S297 (b)): shared() is run by the conftest's session-wide fixture, whose value test_one reads, and by
    test_two itself; the record credits test_two beside the session, so only the import map keeps test_one."""
    commit(project, {
        "tests/test_one.py": "def test_one(wide):\n    assert wide == 3\n",
        "tests/test_two.py": "from jjcad.x import shared\n\n\ndef test_two():\n    assert shared() > 0\n",
    })
    record = record_of(project)
    assert sorted(record["functions"]["jjcad/x.py::shared"]) == [gate_reach.SESSION, "tests/test_two.py"], record["functions"]
    write(project, {"jjcad/x.py": "def one():\n    return 1\n\n\ndef two():\n    return 2\n\n\ndef shared():\n    return 4\n"})
    kept, notes = cut(project, ["jjcad/x.py"], record, ["tests/test_one.py", "tests/test_two.py"])
    assert kept == ["tests/test_one.py", "tests/test_two.py"], notes
    caught(project, kept, "assert 4 == 3")


LAZY = {
    "jjcad/table.py": "class Table:\n    def __init__(self):\n        self.rows = {}\n\n    def put(self, key, value):\n        self.rows[key] = value\n\n\nTABLE = Table()\n",
    "jjcad/lazy.py": "from jjcad.table import TABLE\n\nTABLE.put('size', 3)\n",
    # the first test file puts a row itself, then imports lazy inside its test: put() is seen again in the import
    "tests/test_a_load.py": (
        "from jjcad.table import TABLE\n\n\ndef test_load():\n    TABLE.put('warm', 0)\n"
        "    import jjcad.lazy  # noqa: F401 - its import fills the table\n\n    assert TABLE.rows['warm'] == 0\n"
    ),
    "tests/test_b_read.py": "from jjcad.table import TABLE\n\n\ndef test_read():\n    assert TABLE.rows['size'] == 3\n",
}


def test_a_method_run_during_an_import_inside_a_test_file_is_marked_and_sent_to_the_import_map(project):
    """E5 (S297 (a), (b)): put() runs in test_a_load, first by the test and then in jjcad.lazy's import inside the same
    test; the row it put stays for test_b_read, which never runs put(). The record marks put() as an import's, so a
    change to it keeps test_b_read, which catches it."""
    commit(project, LAZY)
    record = record_of(project)
    write(project, {"jjcad/table.py": LAZY["jjcad/table.py"].replace("self.rows[key] = value", "self.rows[key] = value * 2")})
    wide = ["tests/test_a_load.py", "tests/test_b_read.py", "tests/test_one.py", "tests/test_two.py"]
    kept, notes = cut(project, ["jjcad/table.py"], record, wide)
    assert kept == wide, notes
    caught(project, kept, "assert 6 == 3")
    assert sorted(record["functions"]["jjcad/table.py::Table.put"]) == [gate_reach.IMPORT, "tests/test_a_load.py"], record["functions"]


CACHES = {
    "E6, a hand-filled cache": (
        "_TABLES = {}\n\n\ndef table(key):\n    if key not in _TABLES:\n        _TABLES[key] = build(key)\n    return _TABLES[key]\n\n\n"
        "def build(key):\n    return len(key)\n",
        "return len(key)",
        "return len(key) + 1",
    ),
    "E7, a global singleton": (
        "_APP = None\n\n\ndef table(key):\n    global _APP\n    if _APP is None:\n        _APP = build(key)\n    return _APP\n\n\n"
        "def build(key):\n    return len(key)\n",
        "return len(key)",
        "return len(key) + 1",
    ),
}


@pytest.mark.parametrize("case", sorted(CACHES))
def test_a_function_a_module_level_cache_keeps_sends_its_file_to_the_import_map(project, case):
    """E6 and E7 (S297 (c)): build() runs once, in test_a_first, and its answer is kept in a module-level dict filled by
    hand or a name rebound by ``global``; test_b_again reads the kept answer and never runs build(). The module counts
    as memoised, so a change to build() keeps test_b_again, which catches it."""
    text, old, new = CACHES[case]
    commit(project, {
        "jjcad/cache.py": text,
        "tests/test_a_first.py": "from jjcad.cache import table\n\n\ndef test_first():\n    assert table('abc') > 0\n",
        "tests/test_b_again.py": "from jjcad.cache import table\n\n\ndef test_again():\n    assert table('abc') == 3\n",
    })
    record = record_of(project)
    assert record["functions"]["jjcad/cache.py::build"] == ["tests/test_a_first.py"], record["functions"]
    write(project, {"jjcad/cache.py": text.replace(old, new)})
    wide = ["tests/test_a_first.py", "tests/test_b_again.py", "tests/test_one.py", "tests/test_two.py"]
    kept, notes = cut(project, ["jjcad/cache.py"], record, wide)
    assert kept == wide, notes
    caught(project, kept, "assert 4 == 3")
    assert gate_reach.memoised(text) and not gate_reach.memoised(text.replace("_TABLES[key] = build(key)", "pass").replace("    global _APP\n", ""))


def test_what_a_function_stores_as_its_own_is_no_cache():
    """S297 (c)'s reading: a store into the function's own names (a parameter, ``self``, a local) is no module-level
    cache; one into an imported module's container or a class's attribute is."""
    own = "def one(rows, key):\n    rows[key] = 1\n    table = {}\n    table.update(rows)\n    return table\n\n\nclass Box:\n    def put(self, key):\n        self.rows[key] = 1\n"
    assert not gate_reach.memoised(own)
    assert gate_reach.memoised("import sys\n\n\ndef one(paths):\n    sys.path[:] = paths\n")
    assert gate_reach.memoised("class Box:\n    count = 0\n\n\ndef one():\n    Box.count += 1\n")
    assert gate_reach.memoised("SEEN = []\n\n\nclass Box:\n    def put(self, key):\n        SEEN.append(key)\n")


# item M-R30 (decision 565): relocate.py's kept_pieces shape, a store saved first and put back from the save in a finally
KEPT = '''import threading
from contextlib import contextmanager

_KEPT = threading.local()


@contextmanager
def kept_pieces(sketch):
    before = getattr(_KEPT, "now", None)
    _KEPT.now = [sketch, None, None]
    try:
        yield
    finally:
        _KEPT.now = before


def split_of(sketch):
    kept = getattr(_KEPT, "now", None)
    if kept is None or kept[0] is not sketch:
        return [sketch]
    if kept[1] is None:
        kept[1], kept[2] = True, [sketch]
    return kept[2]
'''


def test_a_store_the_function_saves_first_and_restores_in_a_finally_is_no_cache():
    """M-R30: kept_pieces keeps its split only while the relocation runs, so the module is no cache, and a change to the
    function reaches the test files that ran it; one an import or a session-wide fixture ran still goes to the import map."""
    assert not gate_reach.memoised(KEPT)
    change = gate_reach.change_in(KEPT, KEPT.replace("[sketch, None, None]", "[sketch, None, 0]"))
    assert change == gate_reach.Change(frozenset({"kept_pieces"}), frozenset(), False), change
    record = {"functions": {"jjcad/kept.py::kept_pieces": ["tests/test_a.py"], "jjcad/kept.py::split_of": ["tests/test_b.py"]}}
    assert gate_reach.reach_of("jjcad/kept.py", change, record) == {"tests/test_a.py"}
    record["functions"]["jjcad/kept.py::kept_pieces"].append(gate_reach.SESSION)
    assert gate_reach.reach_of("jjcad/kept.py", change, record) is None


SAVED = '''    before = getattr(_KEPT, "now", None)
    _KEPT.now = [sketch, None, None]
    try:
        yield
    finally:
        _KEPT.now = before
'''
STILL_CACHES = {
    "the restore outside a finally": SAVED.replace("    finally:\n        _KEPT.now = before\n", "    except ValueError:\n        pass\n    _KEPT.now = before\n"),
    "the restore of another target": SAVED.replace("        _KEPT.now = before", "        _KEPT.then = before"),
    "the restore of another value": SAVED.replace("    _KEPT.now = [", "    fresh = [sketch]\n    _KEPT.now = [").replace("        _KEPT.now = before", "        _KEPT.now = fresh"),
    "the save after the store": SAVED.replace('    before = getattr(_KEPT, "now", None)\n', "") + "    before = _KEPT.now\n",
    "a second function storing into it": SAVED + "\n\ndef swap(sketch):\n" + SAVED.replace("yield", "pass"),
    "a global statement in the function": "    global _LAST\n    _LAST = sketch\n" + SAVED,
    "the saved value changed in place": SAVED.replace("        yield", "        before.append(sketch)\n        yield"),
    "the save bound again": SAVED.replace("        yield", "        before = None\n        yield"),
    "a statement between the store and the try": SAVED.replace("    try:", "    print(sketch)\n    try:"),
    "an inner function rebinding the save": SAVED.replace("    _KEPT.now = [", "    def forget():\n        nonlocal before\n        before = None\n\n    _KEPT.now = ["),
    # item-check round 1 (row 1, the reviewer's major; FLAG 3): what runs ahead of the restore in the finally can skip it
    "a return ahead of the restore in the finally": SAVED.replace("    finally:\n", "    finally:\n        if sketch is None:\n            return\n"),
    "a call ahead of the restore in the finally": SAVED.replace("    finally:\n", "    finally:\n        print(sketch)\n"),
    # FLAG 2 (note 9): a default the restore puts back where the attribute was unset stays past the call
    "a default other than None": SAVED.replace('getattr(_KEPT, "now", None)', 'getattr(_KEPT, "now", ())'),
    # FLAG 4 (note 8): a key the function rebinds makes the restore write another slot than the store
    "the key rebound in the try": (
        "    key = sketch\n    before = _SLOTS[key]\n    _SLOTS[key] = sketch\n    try:\n        key = None\n        yield\n    finally:\n"
        "        _SLOTS[key] = before\n\n\n_SLOTS = {}\n"
    ),
    # FLAG 6: beside an excused pair, every other store is read as before
    "a second store of the function into another target": SAVED + "    _KEPT.count = 1\n",
    "another function storing into another target": SAVED + "\n\ndef other():\n    _KEPT.other = 1\n",
}


@pytest.mark.parametrize("case", sorted(STILL_CACHES))
def test_a_store_restored_any_other_way_is_still_a_cache(case):
    """M-R30: only the exact shape is excused; each other form keeps the module a cache, so a change goes to the import map."""
    head = "import threading\n\n_KEPT = threading.local()\n\n\ndef kept_pieces(sketch):\n"
    assert not gate_reach.memoised(head + SAVED)
    assert gate_reach.memoised(head + STILL_CACHES[case]), head + STILL_CACHES[case]


def test_a_record_names_its_recorder_and_a_cut_on_another_version_says_so(project):
    """M-R30 (S304): the record names the recorder's version, a renewal in part is as old as its oldest part, and a cut on
    a record of another version prints one line naming both."""
    path = project / ".gate" / "reach.json"
    assert run_pytest(project, "tests", record=path).returncode == 0
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["recorder"] == gate_reach.RECORDER, record
    (project / "jjcad" / "x.py").write_text("def one():\n    return 99\n\n\ndef two():\n    return 2\n\n\ndef shared():\n    return 3\n", encoding="utf-8")
    base = git(project, "rev-parse", "HEAD")
    select = lambda _repo, _changed: ["tests/test_one.py", "tests/test_two.py"]  # noqa: E731
    kept, notes = gate_reach.narrowed(project, base, ["jjcad/x.py"], select, record)
    assert kept == ["tests/test_one.py"] and not any("recorder version" in n for n in notes), notes
    _kept, notes = gate_reach.narrowed(project, base, ["jjcad/x.py"], select, {**record, "recorder": 1})
    line = [n for n in notes if "recorder version" in n]
    assert len(line) == 1 and "version 1" in line[0] and f"version {gate_reach.RECORDER}" in line[0], notes
    unnamed = {k: v for k, v in record.items() if k != "recorder"}  # a record an older recorder made (note 10)
    _kept, notes = gate_reach.narrowed(project, base, ["jjcad/x.py"], select, unnamed)
    line = [n for n in notes if "recorder version" in n]
    assert len(line) == 1 and "version none named" in line[0] and f"version {gate_reach.RECORDER}" in line[0], notes
    renewal = {**record, "whole": None}
    assert gate_reach.merged({**record, "recorder": 1}, renewal, "b")["recorder"] == 1
    assert gate_reach.merged({}, renewal, "b")["recorder"] == gate_reach.RECORDER
    assert gate_reach.merged(unnamed, renewal, "b")["recorder"] is None


WORKER_IMPORT = {
    **POOL,
    # one() runs size() itself before the import runs it again (item-check round 1, row 2: the worker's restart)
    "jjcad/work.py": (
        "def startup():\n    return 0\n\n\ndef one():\n    size()\n    import jjcad.lazy  # noqa: F401 - its import computes SIZE\n\n    return 1\n\n\n"
        "def two():\n    import jjcad.lazy\n\n    return jjcad.lazy.SIZE - 1\n\n\ndef size():\n    return 3\n"
    ),
    # size() runs at the import through a function of lazy's own, which the syntax reading of a call at import cannot see
    "jjcad/lazy.py": "from jjcad import work\n\n\ndef measured():\n    return work.size()\n\n\nSIZE = measured()\n",
}


def test_what_a_job_s_worker_runs_in_an_import_is_marked_and_its_program_s_main_module_is_no_import(project):
    """E5 in a job's worker: test_a's job runs size(), then imports jjcad.lazy, whose import runs size() again; test_b's
    job, on the same worker, reads the kept SIZE and never runs size(). The worker sees size() again inside the import
    and marks it as an import's, so a change to it keeps test_b. The worker's own program (``python -m jjcad``, run as
    ``__main__``) is no import: one() is test_a's alone."""
    commit(project, WORKER_IMPORT)
    record = record_of(project)
    write(project, {"jjcad/work.py": WORKER_IMPORT["jjcad/work.py"].replace("return 3", "return 4")})
    wide = ["tests/test_a.py", "tests/test_b.py", "tests/test_one.py", "tests/test_two.py"]
    kept, notes = cut(project, ["jjcad/work.py"], record, wide)
    assert kept == wide, notes
    caught(project, kept, "assert 3 == 2")
    functions = record["functions"]
    assert sorted(functions["jjcad/work.py::size"]) == [gate_reach.IMPORT, "tests/test_a.py"], functions
    assert functions["jjcad/work.py::one"] == ["tests/test_a.py"] and functions["jjcad/work.py::two"] == ["tests/test_b.py"], functions


def test_a_project_module_s_top_level_code_is_an_import_unless_it_runs_as_the_program():
    """Item-check round 1, note 12: in the test process too, a project module's top-level code on the stack is an import
    in progress, unless it runs as the program (``__main__``); a module outside the project's own folders is none."""
    recorder = gate_reach.Recorder(REPO, REPO / ".gate" / "unused.json")  # made, not started: its reading called by hand
    text = "import sys\n\nFOUND = probe(sys._getframe())\n"
    for path, name, expected in (
        (REPO / "jjcad" / "probe_module.py", "jjcad.probe_module", True),
        (REPO / "jjcad" / "probe_module.py", "__main__", False),
        (REPO / ".venv" / "Lib" / "site-packages" / "probe_module.py", "probe_module", False),
    ):
        space = {"__name__": name, "probe": recorder.importing}
        exec(compile(text, str(path), "exec"), space)  # noqa: S102 - a module's top-level code, run as an import runs it
        assert space["FOUND"] is expected, (path, name)


def test_a_name_passed_on_inside_a_module_level_block_is_followed_to_its_readers(project):
    """N4: y passes LIMIT on as CAP inside a module-level try block; the name is followed under CAP, so test_four, which
    ran z's reader of CAP, is kept and catches the plant."""
    x = "LIMIT = 3\n\n\ndef one():\n    return LIMIT\n\n\ndef two():\n    return 2\n" + SHARED
    commit(project, {
        "jjcad/x.py": x,
        "jjcad/y.py": "try:\n    from jjcad.x import LIMIT as CAP  # noqa: F401 - passed on\nexcept ImportError:\n    CAP = 0\n",
        "jjcad/z.py": "from jjcad.y import CAP\n\n\ndef four():\n    return CAP + 2\n",
        "tests/test_one.py": "from jjcad.x import one\n\n\ndef test_one():\n    assert one() == 3\n",
        "tests/test_four.py": "from jjcad.z import four\n\n\ndef test_four():\n    assert four() == 5\n",
    })
    record = record_of(project)
    write(project, {"jjcad/x.py": x.replace("LIMIT = 3", "LIMIT = 4")})
    kept, notes = cut(project, ["jjcad/x.py"], record, ["tests/test_four.py", "tests/test_one.py", "tests/test_two.py"])
    assert kept == ["tests/test_four.py", "tests/test_one.py"], notes
    caught(project, kept, "assert 6 == 5", "assert 4 == 3")
