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
    assert gate_reach.change_in(BEFORE, BEFORE.replace("LIMIT = 3", "LIMIT = 4")).module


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
    },
}


def test_a_change_reaches_the_test_files_that_ran_it_and_what_the_record_cannot_place_is_the_import_map_s():
    def reach(path="jjcad/x.py", functions=(), classes=(), module=False):
        return gate_reach.reach_of(path, gate_reach.Change(frozenset(functions), frozenset(classes), module), RECORD)

    assert reach(functions=["plain"]) == {"tests/test_a.py"}
    assert reach(classes=["Shape"]) == {"tests/test_b.py", "tests/test_c.py"}  # a new method: whatever ran its class
    assert reach(functions=["everywhere"]) == {"tests/test_a.py"}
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
