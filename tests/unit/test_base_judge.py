"""A change never judges itself (item M-R15): ``tools/base_judge.py`` and the refusal in ``tools/items.py pass``.

Each test builds a scratch git repository (its own identity: the runner has none, B34) whose base commit holds the
checker files a test item then changes, and judges the item's pass on records made as each judge would make them.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load():
    spec = importlib.util.spec_from_file_location("items_tool", ROOT / "tools" / "items.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["items_tool"] = module
    spec.loader.exec_module(module)
    return module


items = _load()
bj = items.base_judge

# The SPEC's list (docs/specs/phase-2-5.md, M-R15's Behaviour, Mr. Hamilton's H6 and B5), word for word as paths.
SPEC_LIST = (
    ".claude/agents/",
    ".claude/workflows/",
    ".claude/skills/item-done/",
    ".claude/settings.json",
    "tools/hooks/",
    "tools/item_check.py",
    "tools/items.py",
    "tools/gate*.py",
    "tools/gate_smoke.txt",
    "tools/mutate_lines.py",
    "tools/nightly.py",
    "tools/verify_report.py",
    "tools/static_checks.py",
    "tools/static_baseline.json",
    "tools/fault_hunt.py",
    "tools/line_hits.py",
    "tests/conftest.py",
    "pyproject.toml [tool.ruff*]",
    "pyproject.toml [tool.importlinter*]",
    "pyproject.toml [tool.pyright]",
    "pyproject.toml [tool.pytest.ini_options]",
)
# Item M-R20 (decision 554 (a) and (b)): the modules the gate's processes load besides tools/gate*.py, joined to the list.
M_R20_LIST = ("tools/idle_input.py", "tools/memory_ceiling.py", "tools/spikes/canvas_grab/trace_diag.py")
# Item M-R28 (decisions 566 (e), 576 and 577): the public-repo guard's files, judged as tools/verify_report.py is.
M_R28_GUARD = ("tools/public_guard.py", "tools/public_baseline.json", "tools/githooks/", "tools/workflow_rules.py")
PYPROJECT = """[project]
name = "scratch"
dependencies = ["a==1"]

[tool.ruff]
line-length = 100

[tool.ruff.lint]
select = ["E"]

[tool.pyright]
typeCheckingMode = "basic"

[tool.pytest.ini_options]
addopts = "-q"

[[tool.importlinter.contracts]]
name = "layers"
"""
FAKE_GATE = """import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
WHO = "{who}"
def main(argv):
    with tempfile.TemporaryDirectory() as tmp:
        index = Path(tmp) / "index"
        shutil.copyfile(REPO / ".git" / "index", index)
        env = dict(os.environ, GIT_INDEX_FILE=str(index))
        subprocess.run(["git", "add", "-A"], cwd=REPO, env=env, check=True)
        tree = subprocess.run(["git", "write-tree"], cwd=REPO, env=env, capture_output=True, text=True, check=True).stdout.strip()
    path = REPO / ".gate" / "records" / (tree + ".json")
    path.parent.mkdir(parents=True, exist_ok=True)
    record = json.loads(path.read_text()) if path.exists() else {{"tree": tree, "levels": {{}}}}
    record["levels"][argv[0]] = {{"level": argv[0], "head": "h", "tree": tree, "base": argv[2] if len(argv) > 2 else None, "count": 3,
        "seconds": 1.5, "date": "2026-12-03T12:00:00", "who": WHO, "smoke": (REPO / "tools" / "gate_smoke.txt").read_text()}}
    path.write_text(json.dumps(record))
    return 0
"""
FAKE_TOOL = """from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
def main(argv, repo=REPO):
    (repo / "ran.txt").write_text("{who} " + " ".join(argv) + " " + str(repo))
    return 0
"""
FAKE_ITEM_CHECK = """import json, sys
from pathlib import Path
def main(argv, repo=None):
    item = argv[1]
    path = repo / ".gate" / "review" / (item + "-check.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"item": item, "run": argv[3], "lenses": {"reviewer": {"state": "returned"}, "hamilton": {"state": "returned"}}, "rows": []}))
    return 0
"""


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


def write(repo: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))


def commit(repo: Path, message: str) -> str:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def make_repo(tmp_path: Path, extra: dict[str, str] | None = None) -> Path:
    repo = tmp_path / "scratch"
    repo.mkdir()
    git(repo, "init", "-q")
    for key, value in (("user.name", "Scratch"), ("user.email", "scratch@example.invalid"), ("core.autocrlf", "false")):
        git(repo, "config", key, value)
    data = {"schema": 1, "items": [{"id": "I1", "chunk": "c", "title": "a test item", "spec": "s", "status": "todo"}], "findings": []}
    write(
        repo,
        {
            ".gitignore": ".gate/\nran.txt\n",
            ".claude/agents/hamilton.md": "---\nname: hamilton\n---\nRead only.\n",
            ".claude/settings.json": "{}\n",
            "tools/gate_smoke.txt": "tests/unit/test_a.py\n",
            "pyproject.toml": PYPROJECT,
            "docs/progress/items.json": json.dumps(data, indent=1) + "\n",
            **(extra or {}),
        },
    )
    commit(repo, "base")
    return repo


def started(repo: Path) -> str:
    """I1 started (its base recorded) and the start committed, as a session's docs commit carries it."""
    items.cmd_start(repo, "I1", "S1")
    commit(repo, "I1 started")
    return item_of(repo)["base"]


def item_of(repo: Path) -> dict:
    return next(i for i in json.loads((repo / items.ITEMS).read_text(encoding="utf-8"))["items"] if i["id"] == "I1")


def runner_in(repo: Path):
    def runner(command):
        proc = subprocess.run(command, cwd=repo, capture_output=True, text=True)
        return proc.returncode, proc.stdout

    return runner


def gate_record(repo: Path, tree: str, level: str = "full", base: str | None = None, judge: dict | None = None) -> None:
    path = repo / ".gate" / "records" / f"{tree}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    record = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"tree": tree, "levels": {}}
    entry = {"level": level, "head": git(repo, "rev-parse", "HEAD"), "tree": tree, "base": base, "count": 7, "seconds": 2.0, "date": "2026-12-03T12:00:00"}
    if judge:
        entry["judge"] = judge
    record["levels"][level] = entry
    path.write_text(json.dumps(record), encoding="utf-8")


def check_record(repo: Path, judge: dict | None = None) -> None:
    record = {"item": "I1", "run": "wf_test", "lenses": {"reviewer": {"state": "returned"}, "hamilton": {"state": "returned"}}, "rows": []}
    if judge is not None:
        record["judge"] = judge
    path = repo / ".gate" / "review" / "I1-check.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record), encoding="utf-8")


def pass_item(repo: Path) -> list[str]:
    return items.cmd_pass(repo, "I1", [git(repo, "rev-parse", "HEAD")[:7]], "no findings", None, runner=runner_in(repo))


def blob(repo: Path, rev: str, path: str) -> str:
    return git(repo, "rev-parse", f"{rev}:{path}")


def iso(when: datetime) -> str:
    return when.astimezone(timezone.utc).isoformat(timespec="seconds")


def test_each_path_the_spec_lists_is_held_by_the_check():
    samples = []
    for entry in (*SPEC_LIST, *M_R20_LIST, *M_R28_GUARD):
        if entry.endswith("/"):
            samples += [entry + "x.md", entry + "deep/y.py"]
        elif entry == "tools/gate*.py":
            samples += ["tools/gate.py", "tools/gate_map.py", "tools/gate_reach.py", "tools/gate_counts.py", "tools/gate_durations.py", "tools/gate_new.py"]
        else:
            samples.append(entry)
    missed = [s for s in samples if not bj.is_checker(s)]
    assert not missed, f"the SPEC's checker paths the check does not hold: {missed}"
    for other in ("tools/kb_gen.py", "tools/handson/gate.py", "docs/kb/INDEX.md", ".claude/rules/sketch.md", "tests/unit/conftest.py", "jjcad/core/x.py"):
        assert not bj.is_checker(other), other
    # each of pyproject.toml's four tables is read from the file, its sub-tables with it; [project] is not a checker
    assert sorted(bj.table_ids(PYPROJECT)) == sorted(e for e in SPEC_LIST if e.startswith("pyproject.toml "))
    # item M-R20: the per-test hold, the memory ceiling and the trace plugin are read by every level, from the base copy
    for path in M_R20_LIST:
        assert all(bj.gate_reads(path, level) for level in ("full", "screen", "quick")) and bj.gate_loaded(path), path
    # item M-R28: no gate and no item-check takes its verdict from the guard's files, as none does from verify_report.py
    rules = (bj.is_checker, bj.gate_holds, bj.check_reads, bj.gate_loaded, *(lambda path, level=level: bj.gate_reads(path, level) for level in ("full", "quick")))
    for path in (p for p in samples if p.startswith(M_R28_GUARD)):
        assert [rule(path) for rule in rules] == [rule("tools/verify_report.py") for rule in rules], path


def test_the_list_of_tests_that_read_the_test_tree_is_judged_as_the_smoke_set_and_the_tier_as_the_gate():
    """Item M-R24 (decision 562 (b)): ``tools/gate_tree_readers.txt`` is a checker file the gate holds and quick alone reads,
    as ``tools/gate_smoke.txt`` is; ``tools/gate_tier.py``, which ``gate.py`` runs in its own process, is judged by the
    copy's version, as ``tools/gate_map.py`` is, never by a marker no process writes."""
    readers, smoke = "tools/gate_tree_readers.txt", "tools/gate_smoke.txt"
    assert (ROOT / readers).is_file() and (ROOT / "tools" / "gate_tier.py").is_file()
    for rule in (bj.is_checker, bj.gate_holds, *(lambda path, level=level: bj.gate_reads(path, level) for level in ("full", "screen", "quick"))):
        assert rule(readers) == rule(smoke)
    assert bj.is_checker(readers) and bj.gate_holds(readers) and bj.gate_reads(readers, "quick")
    for path in ("tools/gate_tier.py", "tools/gate_map.py"):
        assert bj.is_checker(path) and path in bj.GATE_COPY and not bj.gate_loaded(path), path


READERS_AT_BASE = (
    "# the list\ntests/unit/test_a.py docs/clocks.md  # reads every test file\nonly tests/unit/test_c.py tests/ui/conftest.py  # reads its text\n"
    "not tests/unit/test_d.py  # made repositories\n"
)


@pytest.mark.parametrize(
    ("what", "text", "gone", "judges"),
    [
        ("a new walking test and its line", READERS_AT_BASE + "tests/unit/test_new.py  # walks tests/\n", (), False),
        ("a not line and a reason", READERS_AT_BASE.replace("# made", "# only made") + "not tests/unit/test_b.py  # made\n", (), False),
        ("a not line that has no use any more", READERS_AT_BASE.replace("not tests/unit/test_d.py  # made repositories\n", ""), (), False),
        ("an only line widened", READERS_AT_BASE.replace("only tests", "tests"), (), False),
        ("a listed test file removed with its line", "only tests/unit/test_c.py tests/ui/conftest.py  # reads its text\n", ("tests/unit/test_a.py",), False),
        ("a reader taken off the list", READERS_AT_BASE.replace("tests/unit/test_a.py docs/clocks.md  # reads every test file\n", ""), (), True),
        ("a reader turned into a not line", READERS_AT_BASE.replace("tests/unit/test_a.py docs", "not tests/unit/test_a.py docs"), (), True),
        ("a reader narrowed to its table", READERS_AT_BASE.replace("tests/unit/test_a.py docs", "only tests/unit/test_a.py docs"), (), True),
        ("a table taken off", READERS_AT_BASE.replace(" docs/clocks.md", ""), (), True),
        ("a line that cannot be read", READERS_AT_BASE + "tests/unit/test_new.py\n", (), True),
    ],
)
def test_a_line_added_to_the_tree_readers_runs_with_the_item_and_a_reader_taken_off_is_held(tmp_path, what, text, gone, judges):
    """Item M-R24's item-check round 1, rows 1 and 2 (Mr. Hamilton's FAIL): the item's own test asks the list for each
    test that walks ``tests/``, so with the base's list held in every case an item that added one could never pass its
    judged gate. A change that takes no test off quick runs in the item's version, named as an ordinary addition; one that
    does is held at the base, and the judged tree holds the base's list."""
    path = "tools/gate_tree_readers.txt"
    files = {f"tests/unit/test_{name}.py": "def test_x():\n    pass\n" for name in "abcd"}
    repo = make_repo(tmp_path, {path: READERS_AT_BASE, "docs/clocks.md": "# Clocks\n", "tests/ui/conftest.py": "", **files})
    base = started(repo)
    for rel in gone:
        (repo / rel).unlink()
    write(repo, {path: text, "tests/unit/test_new.py": "def test_x():\n    pass\n"})
    commit(repo, what)
    judged = bj.judgement(repo, "I1", item_of(repo))
    assert judged is not None and (path in judged.changed) is judges, what
    in_tree = git(repo, "show", f"{judged.gate_tree}:{path}")
    assert in_tree == (READERS_AT_BASE if judges else text).strip(), "the judged gate's list"
    assert (path in bj.ordinary_additions(repo, base)) is not judges


def test_the_items_own_parser_never_decides_whether_its_change_of_the_tree_readers_judges(tmp_path, monkeypatch):
    """Item-check round 2, rows 2 and 3 (Mr. Hamilton's FAIL): the judge read both lists with ``tools/gate_tier.py``, which no
    pass requires at the base, so an item that changed that parser could take a reader off as ordinary content. A parser
    that knows no line of either list changes nothing: the list is held, in what ``status`` names and in the judged tree."""
    import types

    path = "tools/gate_tree_readers.txt"
    blind = types.ModuleType("gate_tier")
    blind.parse_list, blind.TierError = (lambda text: []), ValueError
    monkeypatch.setitem(sys.modules, "gate_tier", blind)
    files = {f"tests/unit/test_{name}.py": "" for name in "acd"}
    repo = make_repo(tmp_path, {path: READERS_AT_BASE, "docs/clocks.md": "", "tests/ui/conftest.py": "", "tools/gate_tier.py": "# the base's\n", **files})
    base = started(repo)
    taken_off = READERS_AT_BASE.replace("tests/unit/test_a.py docs/clocks.md  # reads every test file\n", "")
    write(repo, {path: taken_off, "tools/gate_tier.py": "def parse_list(text):\n    return []\n"})
    commit(repo, "a parser that reads nothing, and a reader off the list")
    judged = bj.judgement(repo, "I1", item_of(repo))
    assert judged is not None and path in judged.changed and path not in bj.ordinary_additions(repo, base)
    assert git(repo, "show", f"{judged.gate_tree}:{path}") == READERS_AT_BASE.strip()
    for odd in ("onlyx tests/unit/test_a.py x  # y", "only  # y", "tests/unit/test_a.py  # y\ntests/unit/test_a.py  # z", "docs/x.py  # y"):
        assert bj.reader_lines(odd) is None, odd


def test_the_judges_and_the_gates_readings_of_the_tree_readers_agree_and_name_every_file_this_test_edits():
    """The two readings of the list stay one format; and this file edits the real text of each ``JUDGING_FILES`` entry under
    ``tests/``, so each is on its ``only`` line (round 2, row 5): an item that adds one there widens the line."""
    spec = importlib.util.spec_from_file_location("gate_tier_read", ROOT / "tools" / "gate_tier.py")
    assert spec is not None and spec.loader is not None
    gate_tier = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate_tier)
    text = (ROOT / "tools" / "gate_tree_readers.txt").read_text(encoding="utf-8")
    lines = bj.reader_lines(text)
    assert lines == {r.path: (r.kind, frozenset(r.tables)) for r in gate_tier.parse_list(text)} and lines
    kind, named = lines["tests/unit/test_base_judge.py"]
    missing = {path for path in (*bj.JUDGING_FILES, "tests/unit/test_kb_gen.py") if path.startswith("tests/")} - named  # M-R28: that test is run in a scratch
    assert kind == "reads" or not missing, f"tools/gate_tree_readers.txt's line for this test lacks {sorted(missing)}"


def test_items_start_records_the_base_and_the_checker_paths_an_item_changed_are_named(tmp_path):
    repo = make_repo(tmp_path)
    head = git(repo, "rev-parse", "HEAD")
    base = started(repo)
    assert base == head
    write(repo, {"pyproject.toml": PYPROJECT.replace('"a==1"', '"a==2"'), "tools/session_note.py": "x = 1\n"})
    commit(repo, "a dependency and a tool that judges nothing")
    assert bj.changed(repo, base) == []
    write(repo, {"pyproject.toml": PYPROJECT.replace('select = ["E"]', 'select = ["E", "F"]'), ".claude/agents/hamilton.md": "changed\n"})
    commit(repo, "a ruff sub-table and an agent file")
    assert bj.changed(repo, base) == [".claude/agents/hamilton.md", "pyproject.toml [tool.ruff*]"]


def test_pass_refuses_a_check_run_with_the_changed_agent_file_and_passes_one_run_with_the_base_file(tmp_path):
    repo = make_repo(tmp_path)
    base = started(repo)
    write(repo, {".claude/agents/hamilton.md": "---\nname: hamilton\n---\nRead only. A new line.\n"})
    commit(repo, "the agent file changed")
    gate_record(repo, git(repo, "rev-parse", "HEAD^{tree}"))  # the gate reads no agent file: HEAD's own record
    started_at = datetime.now(timezone.utc)
    held = {"base": base, "held_at": iso(started_at - timedelta(minutes=5)), "run_started": iso(started_at), "session": "S1"}
    held["session_started"] = iso(started_at - timedelta(hours=1))
    held["copy"] = {"tools/item_check.py": None, "tools/base_judge.py": None}
    check_record(repo)  # item-check run as it stands: the lenses read the item's own file
    with pytest.raises(items.ItemsError, match="item-check record has no stamp of a run at the base"):
        pass_item(repo)
    check_record(repo, {**held, "held": {".claude/agents/hamilton.md": blob(repo, "HEAD", ".claude/agents/hamilton.md")}})
    with pytest.raises(items.ItemsError, match=r"its item-check ran with the item's own version of it"):
        pass_item(repo)
    assert item_of(repo)["status"] == "in-progress"
    check_record(repo, {**held, "held": {".claude/agents/hamilton.md": blob(repo, base, ".claude/agents/hamilton.md")}})
    out = pass_item(repo)
    assert out[0].startswith("I1 passed")
    assert item_of(repo)["judged"]["changed"] == [".claude/agents/hamilton.md"]
    # round 3 (rows 5 and 7): the pass names the items.py that ran it, a trace of a pass run outside the base copy
    assert item_of(repo)["judged"]["pass_by"] == items._blob((ROOT / "tools" / "items.py").read_bytes())


def test_a_check_run_in_a_later_session_with_the_changed_file_is_refused(tmp_path):
    repo = make_repo(tmp_path)
    base = started(repo)
    write(repo, {".claude/settings.json": '{"hooks": {}}\n'})
    commit(repo, "the settings changed")
    changed_at = bj.first_change(repo, base, ".claude/settings.json")
    gate_record(repo, git(repo, "rev-parse", "HEAD^{tree}"))
    stamp = {
        "base": base,
        "held": {".claude/settings.json": blob(repo, base, ".claude/settings.json")},  # held at the base for the run
        "copy": {"tools/item_check.py": None, "tools/base_judge.py": None},
        "held_at": iso(changed_at + timedelta(hours=2)),
        "run_started": iso(changed_at + timedelta(hours=2, minutes=1)),
        "session": "S2",
        "session_started": iso(changed_at + timedelta(hours=1)),  # a later session: it read the changed settings at its start
    }
    check_record(repo, stamp)
    with pytest.raises(items.ItemsError, match="which a session reads at its start, and its item-check ran in session S2"):
        pass_item(repo)
    check_record(repo, {**stamp, "session": "S1", "session_started": iso(changed_at - timedelta(hours=1))})
    out = pass_item(repo)
    assert "act from a session's start" in out[-1]
    assert item_of(repo)["start_only"] == [".claude/settings.json"]
    with pytest.raises(items.ItemsError, match="not by session S1, which worked on it"):
        items.cmd_shown(repo, "I1", "S1", "the hook ran")
    items.cmd_shown(repo, "I1", "S2", "the hook ran at the first tool call")
    assert item_of(repo)["shown"]["session"] == "S2"


def test_a_held_gate_file_is_judged_on_the_judged_tree_and_a_copied_one_by_its_stamp(tmp_path):
    repo = make_repo(tmp_path, {"tools/gate.py": "# the base gate\n", "tools/gate_reach.py": "# reach\n"})
    base = started(repo)
    write(repo, {"tools/gate_smoke.txt": "tests/unit/test_b.py\n", "tools/gate.py": "# the item's gate\n"})
    head = commit(repo, "the smoke list and the gate changed")
    check_record(repo)
    j = bj.judgement(repo, "I1", item_of(repo))
    assert j.changed == ("tools/gate.py", "tools/gate_smoke.txt") and j.gate_tree != git(repo, "rev-parse", "HEAD^{tree}")
    gate_record(repo, git(repo, "rev-parse", "HEAD^{tree}"))
    gate_record(repo, git(repo, "rev-parse", "HEAD^{tree}"), "quick", base)
    with pytest.raises(items.ItemsError, match=r"judged tree .* has no `full` record"):
        pass_item(repo)
    gate_record(repo, j.gate_tree)  # the judged tree's record, run by the item's own gate.py (no stamp)
    with pytest.raises(items.ItemsError, match=r"changes tools/gate.py, and its full gate ran with the item's own version"):
        pass_item(repo)
    copy = {"tools/gate.py": blob(repo, base, "tools/gate.py"), "tools/base_judge.py": None, "tools/gate_counts.py": None, "tools/gate_map.py": None}
    gate_record(repo, j.gate_tree, judge={"base": base, "copy": copy})
    with pytest.raises(items.ItemsError, match=r"has no `quick` record"):
        pass_item(repo)  # the smoke list is quick's: its quick record of the judged tree, from the item's base
    gate_record(repo, j.gate_tree, "quick", head)
    with pytest.raises(items.ItemsError, match="not the item's base"):
        pass_item(repo)
    gate_record(repo, j.gate_tree, "quick", base, judge={"base": base, "copy": copy})
    assert pass_item(repo)[0].startswith("I1 passed")


@pytest.mark.parametrize("path", ["tools/gate_reach.py", "tools/idle_input.py"])
def test_a_module_the_gates_processes_load_passes_only_on_a_record_of_the_base_copys_loading_it(tmp_path, path):
    # item M-R20 (decision 554 (a)): the reach plugin and the per-test hold are loaded from the base copy by the start-up
    # hook in each process the copy's gate starts; the stamp's `loaded` is what those processes' markers named
    repo = make_repo(tmp_path, {path: "# the base's\n"})
    base = started(repo)
    write(repo, {path: "# the item's\n"})
    commit(repo, f"{path} changed")
    check_record(repo)
    tree = git(repo, "rev-parse", "HEAD^{tree}")
    gate_record(repo, tree)  # a plain gate run: its processes loaded the working tree's
    with pytest.raises(items.ItemsError, match="record names no version of it loaded at the base"):
        pass_item(repo)
    copy = {p: bj.checker_ids(repo, base).get(p) for p in bj.GATE_COPY}
    gate_record(repo, tree, judge={"base": base, "copy": {**copy, path: blob(repo, base, path)}})  # a claim in `copy` is not a load
    with pytest.raises(items.ItemsError, match="record names no version of it loaded at the base"):
        pass_item(repo)
    gate_record(repo, tree, judge={"base": base, "copy": copy, "loaded": {path: blob(repo, "HEAD", path)}})
    with pytest.raises(items.ItemsError, match="ran with the item's own version of it"):
        pass_item(repo)
    gate_record(repo, tree, judge={"base": base, "copy": copy, "loaded": {path: blob(repo, base, path)}})
    assert pass_item(repo)[0].startswith("I1 passed")


def test_the_gate_runs_at_the_base_from_the_copy_with_its_plain_files_held_and_given_back(tmp_path):
    repo = make_repo(tmp_path, {"tools/gate.py": FAKE_GATE.format(who="base")})
    base = started(repo)
    head_pyproject = PYPROJECT.replace('addopts = "-q"', 'addopts = "-q -x"')
    write(repo, {"tools/gate.py": FAKE_GATE.format(who="head"), "tools/gate_smoke.txt": "tests/unit/test_b.py\n", "pyproject.toml": head_pyproject})
    commit(repo, "the gate, its smoke list and pytest's table changed")
    j = bj.judgement(repo, "I1", item_of(repo))
    assert bj.run_gate(repo, "I1", "full") == 0
    assert bj.run_gate(repo, "I1", "quick") == 0
    levels = json.loads((repo / ".gate" / "records" / f"{j.gate_tree}.json").read_text())["levels"]
    assert levels["full"]["who"] == "base" and levels["full"]["smoke"] == "tests/unit/test_a.py\n"  # the base's gate, the base's list
    assert levels["quick"]["base"] == base and levels["full"]["judge"]["copy"]["tools/gate.py"] == blob(repo, base, "tools/gate.py")
    assert (repo / "tools" / "gate_smoke.txt").read_text() == "tests/unit/test_b.py\n" and (repo / "pyproject.toml").read_text() == head_pyproject
    assert not (repo / bj.HOLD).exists() and git(repo, "status", "--porcelain") == ""
    check_record(repo)
    assert pass_item(repo)[0].startswith("I1 passed")


def test_a_hold_starts_on_a_clean_tree_alone_and_is_not_given_back_over_an_edit(tmp_path):
    repo = make_repo(tmp_path)
    base = started(repo)
    write(repo, {".claude/agents/hamilton.md": "the item's\n", ".claude/agents/verifier.md": "new\n"})
    commit(repo, "two agent files")
    (repo / "stray.txt").write_text("x")
    with pytest.raises(bj.JudgeError, match="the working tree is not clean"):
        bj.hold(repo, "I1", base, "check", [".claude/agents/hamilton.md"])
    (repo / "stray.txt").unlink()
    bj.hold(repo, "I1", base, "check", [".claude/agents/hamilton.md", ".claude/agents/verifier.md"])
    assert (repo / ".claude/agents/hamilton.md").read_text() == "---\nname: hamilton\n---\nRead only.\n"
    assert not (repo / ".claude/agents/verifier.md").exists()  # not at the base
    with pytest.raises(bj.JudgeError, match="a hold stands already"):
        bj.hold(repo, "I1", base, "check", [".claude/agents/hamilton.md"])
    (repo / ".claude/agents/hamilton.md").write_text("edited during the hold\n")
    with pytest.raises(bj.JudgeError, match="changed during the hold: nothing is given back"):
        bj.release(repo)
    assert (repo / bj.HOLD).exists()
    (repo / ".claude/agents/hamilton.md").write_text("---\nname: hamilton\n---\nRead only.\n")
    bj.release(repo)
    assert (repo / ".claude/agents/hamilton.md").read_text() == "the item's\n" and (repo / ".claude/agents/verifier.md").read_text() == "new\n"
    assert git(repo, "status", "--porcelain") == ""


def test_item_check_is_recorded_by_the_base_item_check_under_the_hold_and_stamped(tmp_path):
    hook, page = "tools/hooks/push_gate.py", "docs/kb/05-scripts-and-tools.md"  # a hook's KB row is held with it (item M-R28)
    row = "<!-- kb:generated start:scripts -->\n| `tools/hooks/push_gate.py` | {} | x |\n<!-- kb:generated end:scripts -->\n"
    repo = make_repo(tmp_path, {"tools/item_check.py": FAKE_ITEM_CHECK, hook: "x = 1\n", page: row.format(1)})
    base = started(repo)
    write(repo, {".claude/agents/hamilton.md": "the item's\n", hook: "x = 1\ny = 2\n", page: row.format(2)})
    commit(repo, "the agent file and a hook changed")
    projects = tmp_path / "projects"
    run_dir = projects / "proj" / "sess-1" / "subagents" / "workflows" / "wf_abc"
    run_dir.mkdir(parents=True)
    with pytest.raises(bj.JudgeError, match="none stands"):
        bj.record_check(repo, "I1", "wf_abc", "xhigh", projects)
    bj.hold(repo, "I1", base, "check", [".claude/agents/hamilton.md", hook])
    assert (repo / page).read_text(encoding="utf-8") == row.format(1)
    later = datetime.now(timezone.utc) + timedelta(minutes=1)
    (run_dir / "agent-a1.jsonl").write_text(json.dumps({"timestamp": iso(later)}) + "\n")
    (projects / "proj" / "sess-1.jsonl").write_text(json.dumps({"timestamp": iso(later - timedelta(hours=1))}) + "\n")
    assert bj.record_check(repo, "I1", "wf_abc", "xhigh", projects) == 0
    bj.release(repo)
    stamp = json.loads((repo / ".gate" / "review" / "I1-check.json").read_text())["judge"]
    assert stamp["held"] == {path: blob(repo, base, path) for path in (".claude/agents/hamilton.md", hook)}
    assert stamp["session"] == "sess-1" and stamp["run_started"] == iso(later)
    # the scratch base's item_check.py is the fake above, so the pass itself runs from a base copy; its judge of the record:
    record = json.loads((repo / ".gate" / "review" / "I1-check.json").read_text())
    assert bj.check_refusal(repo, "I1", bj.judgement(repo, "I1", item_of(repo)), record, False) is None


def test_a_changed_items_py_or_mutation_tool_is_judged_by_the_base_copy(tmp_path):
    tools = {"tools/items.py": "# the base's\n", "tools/mutate_lines.py": FAKE_TOOL.format(who="base"), "tools/nightly.py": FAKE_TOOL.format(who="base")}
    repo = make_repo(tmp_path, {**tools, "jjcad/core/x.py": "x = 1\n", "jjcad/core/gone.py": "g = 1\n"})
    base = started(repo)
    write(repo, {"tools/items.py": "# the item's\n", "tools/mutate_lines.py": FAKE_TOOL.format(who="head")})
    commit(repo, "items.py and the mutation tool changed")
    j = bj.judgement(repo, "I1", item_of(repo))
    assert j.base == base and j.changed == ("tools/items.py", "tools/mutate_lines.py")
    running = tmp_path / "running"
    running.mkdir()
    (running / "items.py").write_text("# the item's\n")
    assert "its pass is judged by tools/items.py as it stood at the base" in items.pass_modules_refusal(repo, "I1", base, running)
    (running / "items.py").write_text("# the base's\n")
    assert items.pass_modules_refusal(repo, "I1", base, running) is None
    assert bj.runs_refusal(repo, "I1", j) is None  # no core or solver line changed: the item's mutation step runs nothing (round 2)
    write(repo, {"jjcad/core/x.py": "x = 2\n", "jjcad/core/y.py": "y = 1\n"})
    (repo / "jjcad/core/gone.py").unlink()  # at the base, deleted by the item: no line to mutate (round 3, row 13; round 4, note 12)
    commit(repo, "core lines changed")
    assert "jjcad/core/gone.py" not in bj.mutation_files(repo, base, git(repo, "rev-parse", "HEAD"))
    j = bj.judgement(repo, "I1", item_of(repo))
    assert "no mutation step of the item ran it at the base" in bj.runs_refusal(repo, "I1", j)
    assert bj.run_tool(repo, "I1", "mutate_lines", ["--help"]) == 0
    assert "no mutation step of the item ran it at the base" in bj.runs_refusal(repo, "I1", j)  # a run of the item's step, not any run
    assert bj.run_tool(repo, "I1", "mutate_lines", ["--base", "HEAD", "--item", "I1"]) == 0
    assert "no mutation step of the item ran it at the base" in bj.runs_refusal(repo, "I1", j)  # round 3 (row 3): it mutated nothing
    assert bj.run_tool(repo, "I1", "nightly", ["--only", "property", "--item", "I1"]) == 0
    assert "no mutation step of the item ran it at the base" in bj.runs_refusal(repo, "I1", j)  # round 3 (row 11): not the mutation step
    assert bj.run_tool(repo, "I1", "nightly", ["--only", "mutation", "--since", base, "--item", "I1"]) == 0
    assert "no mutation step of the item ran it at the base" in bj.runs_refusal(repo, "I1", j)  # round 4 (row 2 (a)): mutmut, not the item's lines
    assert bj.run_tool(repo, "I1", "mutate_lines", ["--base", base, "--item", "I1", "--base", "HEAD"]) == 0
    assert "no mutation step of the item ran it at the base" in bj.runs_refusal(repo, "I1", j)  # round 4 (note 15): the last --base counts
    assert bj.run_tool(repo, "I1", "mutate_lines", ["--base", base, "--item", "I1", "--files", "jjcad/core/y.py"]) == 0
    assert "no mutation step of the item ran it at the base" in bj.runs_refusal(repo, "I1", j)  # a part that left jjcad/core/x.py out
    assert bj.run_tool(repo, "I1", "mutate_lines", ["--base", base, "--item", "I1", "--files", "jjcad/core/x.py"]) == 0
    assert (repo / "ran.txt").read_text().startswith(f"base --base {base} --item I1 ")  # the base copy's tool, on this working tree
    assert bj.runs_refusal(repo, "I1", j) is None  # the parts cover every changed core file
    write(repo, {"jjcad/core/x.py": "x = 3\n"})
    commit(repo, "a later core change")
    j = bj.judgement(repo, "I1", item_of(repo))
    assert "no mutation step of the item ran it at the base" in bj.runs_refusal(repo, "I1", j)  # the runs read an earlier HEAD


FAKE_GUARD = """import sys
from pathlib import Path
def main():
    Path("ran.txt").write_text("{who} guard " + " ".join(sys.argv[1:]))
    return 0
"""


def stamp_at_base(repo: Path, base: str, **extra) -> dict:
    now = datetime.now(timezone.utc)
    stamp = {"base": base, "held": {}, "held_at": None, "run_started": iso(now), "session": "S1", "session_started": iso(now - timedelta(hours=1))}
    stamp["copy"] = {p: bj.checker_ids(repo, base).get(p) for p in bj.CHECK_COPY}
    return {**stamp, **extra}


def test_the_pass_is_judged_by_the_base_copy_of_every_module_it_runs(tmp_path):
    # item-check round 1 (row 1, Mr. Hamilton's FAIL; row 2): items.py pass imports item_check, base_judge and gate_counts
    # from its own folder, so the item's own versions of them judged its pass when run from the working tree
    repo = make_repo(tmp_path, {"tools/item_check.py": "# the base's\n"})
    base = started(repo)
    write(repo, {"tools/item_check.py": "# the item's\n"})
    commit(repo, "item_check.py changed")
    with pytest.raises(items.ItemsError, match="its pass is judged by tools/item_check.py as it stood at the base"):
        pass_item(repo)  # refused before the item's own item_check reads its record
    running = tmp_path / "copy-tools"
    running.mkdir()
    (running / "item_check.py").write_text("# the base's\n")
    assert items.pass_modules_refusal(repo, "I1", base, running) is None


def test_a_changed_base_judge_cannot_clear_its_own_check(tmp_path, monkeypatch):
    # item-check round 2 (row 2, the reviewer's blocker; row 6): the pass's own code checks the modules it runs, so a
    # changed base_judge.py whose list or refusal is broken does not pass the item
    repo = make_repo(tmp_path, {"tools/base_judge.py": "# the base's\n"})
    started(repo)
    write(repo, {"tools/base_judge.py": "# the item's\n"})
    commit(repo, "base_judge.py changed")
    monkeypatch.setattr(bj, "changed", lambda *args, **kwargs: [])  # the item's own base_judge.py sees no checker change
    with pytest.raises(items.ItemsError, match="its pass is judged by tools/base_judge.py as it stood at the base"):
        pass_item(repo)


def test_a_resolved_hamilton_row_counts_only_when_the_base_item_check_resolved_it_in_that_record(tmp_path):
    repo = make_repo(tmp_path, {"tools/item_check.py": "# the base's\n"})
    base = started(repo)
    write(repo, {"tools/item_check.py": "# the item's\n"})
    head = commit(repo, "item_check.py changed")
    j = bj.judgement(repo, "I1", item_of(repo))
    row = {"row": 1, "lens": "hamilton", "severity": "FAIL", "finding": "x", "resolution": {"fixed": head[:7]}}
    record = {"item": "I1", "run": "wf_2", "rows": [row]}
    record["judge"] = stamp_at_base(repo, base, digest=bj.record_digest(record))  # round 3 (row 4): the record as record-check wrote it
    assert "row 1's resolution was not written by the base's item_check.py" in bj.check_refusal(repo, "I1", j, record, False)
    entry = {"item": "I1", "tool": "item_check", "args": ["resolve", "I1", "1", "--fixed", head[:7]], "base": base, "exit": 0}
    entry["copy"] = {"tools/item_check.py": blob(repo, base, "tools/item_check.py")}
    entry["record_run"], entry["resolution"] = "wf_1", {"fixed": head[:7]}  # round 2 (row 1, Mr. Hamilton's FAIL): an earlier record's row 1
    (repo / bj.RUNS).parent.mkdir(parents=True, exist_ok=True)
    (repo / bj.RUNS).write_text(json.dumps(entry) + "\n", encoding="utf-8")
    assert "row 1's resolution was not written by the base's item_check.py" in bj.check_refusal(repo, "I1", j, record, False)
    entry["record_run"] = "wf_2"
    (repo / bj.RUNS).write_text(json.dumps(entry) + "\n", encoding="utf-8")
    assert bj.check_refusal(repo, "I1", j, record, False) is None


def test_a_resolve_run_from_the_copy_logs_the_record_and_the_resolution_it_wrote(tmp_path):
    fake_resolve = """import json
from pathlib import Path
def main(argv, repo=None):
    path = repo / ".gate" / "review" / (argv[1] + "-check.json")
    record = json.loads(path.read_text())
    for row in record["rows"]:
        if row["row"] == int(argv[2]):
            row["resolution"] = {"fixed": argv[4]}
    path.write_text(json.dumps(record))
    return 0
"""
    repo = make_repo(tmp_path, {"tools/item_check.py": fake_resolve})
    started(repo)
    write(repo, {".gate/review/I1-check.json": json.dumps({"item": "I1", "run": "wf_9", "rows": [{"row": 1, "lens": "hamilton"}]})})
    assert bj.run_tool(repo, "I1", "item_check", ["resolve", "I1", "1", "--fixed", "abc1234"]) == 0
    entry = bj.runs(repo)[-1]
    assert entry["record_run"] == "wf_9" and entry["resolution"] == {"fixed": "abc1234"}


def test_the_pass_reads_the_items_base_itself_before_base_judge(tmp_path, monkeypatch):
    # item-check round 3 (row 1, the reviewer's blocker): a changed base_judge.py whose judgement() returns None, or names
    # another base, cannot switch the pass's own module check off
    repo = make_repo(tmp_path, {"tools/base_judge.py": "# the base's\n"})
    base = started(repo)
    write(repo, {"tools/base_judge.py": "# the item's\n"})
    head = commit(repo, "base_judge.py changed")
    monkeypatch.setattr(bj, "judgement", lambda *args, **kwargs: None)
    with pytest.raises(items.ItemsError, match="its pass is judged by tools/base_judge.py as it stood at the base"):
        pass_item(repo)
    monkeypatch.setattr(bj, "judgement", lambda *args, **kwargs: bj.Judgement(head, (), git(repo, "rev-parse", "HEAD^{tree}")))
    with pytest.raises(items.ItemsError, match=f"not its base's {base[:7]}"):
        pass_item(repo)


def test_a_record_changed_after_record_check_wrote_it_is_refused_when_item_check_changed(tmp_path):
    # item-check round 3 (row 4, Mr. Hamilton's row 8): the item's own item_check.py may rewrite more than a resolution
    repo = make_repo(tmp_path, {"tools/item_check.py": "# the base's\n"})
    base = started(repo)
    write(repo, {"tools/item_check.py": "# the item's\n"})
    commit(repo, "item_check.py changed")
    j = bj.judgement(repo, "I1", item_of(repo))
    row = {"row": 1, "lens": "hamilton", "severity": "FAIL", "finding": "x"}
    record = {"item": "I1", "run": "wf_3", "lenses": {"hamilton": {"state": "returned"}}, "rows": [row]}
    record["judge"] = stamp_at_base(repo, base, digest=bj.record_digest(record))
    assert bj.check_refusal(repo, "I1", j, record, False) is None
    row["severity"] = "FLAG"  # the FAIL turned into a FLAG after the record was written
    assert "changed since record-check wrote it" in bj.check_refusal(repo, "I1", j, record, False)


@pytest.mark.parametrize("status", ["passed", "blocked"])
def test_a_reopened_or_unblocked_item_keeps_its_base(tmp_path, status):
    # item-check round 4 (row 1, Mr. Hamilton's row 4): a fix after a pass, or an item taken up again after a block, is
    # judged at the item's first base, never by the item's own earlier checker change (S269 (1): fail closed)
    repo = make_repo(tmp_path)
    base = started(repo)
    path = repo / items.ITEMS
    data = json.loads(path.read_text(encoding="utf-8"))
    data["items"][0]["status"] = status
    data["items"][0]["passed"] = "2026-12-03"
    path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    commit(repo, "I1 passed or blocked, then other work")
    items.cmd_start(repo, "I1", "S2")
    assert item_of(repo)["base"] == base


def test_a_later_session_started_while_the_settings_were_held_read_the_base(tmp_path):
    # item-check round 1 (row 5): a session started under a hold of the settings read the base's at its start
    repo = make_repo(tmp_path)
    base = started(repo)
    write(repo, {".claude/settings.json": '{"hooks": {}}\n'})
    commit(repo, "the settings changed")
    manifest = bj.hold(repo, "I1", base, "check", [".claude/settings.json"])
    inside = iso(datetime.now(timezone.utc))  # the fresh session starts while the hold stands
    bj.release(repo)
    gate_record(repo, git(repo, "rev-parse", "HEAD^{tree}"))
    held = {".claude/settings.json": blob(repo, base, ".claude/settings.json")}
    check_record(repo, stamp_at_base(repo, base, held=held, held_at=manifest["held_at"], session="S2", session_started=inside))
    assert pass_item(repo)[0].startswith("I1 passed")


def test_a_changed_commit_guard_needs_its_range_report_from_the_base_copy(tmp_path):
    # item-check round 1 (row 6): the commit guard's --range report is the reviewer's first input (item M-R10)
    repo = make_repo(tmp_path, {"tools/hooks/commit_guard.py": FAKE_GUARD.format(who="base")})
    base = started(repo)
    write(repo, {"tools/hooks/commit_guard.py": FAKE_GUARD.format(who="head")})
    commit(repo, "the commit guard changed")
    j = bj.judgement(repo, "I1", item_of(repo))
    assert "no run of the commit guard's --range report" in bj.runs_refusal(repo, "I1", j)
    assert bj.run_tool(repo, "I1", "commit_guard", ["--range", "HEAD"]) == 0
    assert "no run of the commit guard's --range report" in bj.runs_refusal(repo, "I1", j)  # round 2 (row 5): it read none of the item's commits
    assert bj.run_tool(repo, "I1", "commit_guard", ["--range", base]) == 0
    assert (repo / "ran.txt").read_text() == f"base guard --range {base}"
    assert bj.runs_refusal(repo, "I1", j) is None
    write(repo, {"notes.txt": "more\n"})
    commit(repo, "a later commit of the item's")
    j = bj.judgement(repo, "I1", item_of(repo))
    assert "no run of the commit guard's --range report" in bj.runs_refusal(repo, "I1", j)  # the report read an earlier HEAD


def test_a_changed_runner_runs_the_base_runner(tmp_path, capfd):
    # item-check round 1 (row 7): a change to base_judge.py is judged by the base's base_judge.py
    source = (ROOT / "tools" / "base_judge.py").read_text(encoding="utf-8")
    marked = source.replace("    args = parser.parse_args(argv)\n", '    print("the base runner ran")\n    args = parser.parse_args(argv)\n', 1)
    repo = make_repo(tmp_path, {"tools/base_judge.py": marked})
    started(repo)
    write(repo, {"tools/base_judge.py": marked + "# the item's change\n"})
    commit(repo, "the runner changed")
    capfd.readouterr()
    assert bj.main(["status", "I1"], repo=repo) == 0
    out = capfd.readouterr().out
    assert "the base runner ran" in out and "tools/base_judge.py" in out


def test_release_refuses_when_head_moved_during_the_hold(tmp_path):
    # item-check round 1 (row 9): a commit made while a hold stands holds the base's versions
    repo = make_repo(tmp_path)
    base = started(repo)
    write(repo, {".claude/agents/hamilton.md": "the item's\n"})
    commit(repo, "the agent file changed")
    bj.hold(repo, "I1", base, "check", [".claude/agents/hamilton.md"])
    commit(repo, "a commit made during the hold")
    with pytest.raises(bj.JudgeError, match="HEAD moved during the hold"):
        bj.release(repo)
    assert (repo / bj.HOLD).exists()


def test_the_pass_refuses_a_commit_that_is_not_after_the_items_base(tmp_path):
    # item-check round 1 (row 10): the item's commits come after its base
    repo = make_repo(tmp_path)
    base = started(repo)
    write(repo, {"notes.txt": "work\n"})
    commit(repo, "the item's work")
    gate_record(repo, git(repo, "rev-parse", "HEAD^{tree}"))
    check_record(repo)
    with pytest.raises(items.ItemsError, match=f"{base[:7]} is not after I1's base"):
        items.cmd_pass(repo, "I1", [base[:7]], "no findings", None, runner=runner_in(repo))


def test_a_quick_gate_that_runs_the_full_level_is_refused_in_words(tmp_path):
    # item-check round 1 (rows 14 and 22): the base's quick fell back to the full level and wrote no quick record
    always_full = FAKE_GATE.format(who="base").replace('record["levels"][argv[0]]', 'record["levels"]["full"]')
    repo = make_repo(tmp_path, {"tools/gate.py": always_full})
    started(repo)
    with pytest.raises(bj.JudgeError, match="wrote no `quick` record"):
        bj.run_gate(repo, "I1", "quick")


QUICK_STANDS = {"static checks": "passed (before the full level)", "kb_gen --check": "passed", "kb_gen --refs": "passed", "1024x728 rerun": "none: no changed UI test file"}


def test_a_whole_suite_change_beside_a_quick_only_file_passes_on_the_base_judged_full_record_that_stands_for_quick(tmp_path):
    """Item M-R21 (a), S266 (9): an item that changes a file only quick reads (the static checks' baseline) beside a
    change that reaches the whole suite (pyproject.toml) has no quick record at its base, since the base's quick runs the
    full level instead. The base-judged full record of the same tree stands for that quick when it holds the checks only
    quick runs, each named as passed; one without the static checks is refused in words."""
    repo = make_repo(tmp_path, {"tools/static_baseline.json": "{}\n"})
    base = started(repo)
    write(repo, {"tools/static_baseline.json": '{"ruff": ["a finding"]}\n', "pyproject.toml": PYPROJECT.replace('"a==1"', '"a==2"')})
    commit(repo, "the static baseline and a pin")
    check_record(repo)
    j = bj.judgement(repo, "I1", item_of(repo))
    assert j.changed == ("tools/static_baseline.json",) and j.gate_tree != git(repo, "rev-parse", "HEAD^{tree}")
    copy = {p: bj.checker_ids(repo, base).get(p) for p in bj.GATE_COPY}

    def full_record(checks):
        gate_record(repo, j.gate_tree, "full", base, judge={"base": base, "copy": copy, "loaded": {}})
        path = repo / ".gate" / "records" / f"{j.gate_tree}.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        record["levels"]["full"]["stands_for_quick"] = {"base": base, "checks": checks}
        path.write_text(json.dumps(record), encoding="utf-8")

    without_static = {k: v for k, v in QUICK_STANDS.items() if k != "static checks"}
    full_record(without_static)
    with pytest.raises(items.ItemsError, match=r"stands for its quick, but it names no passed `static checks`"):
        pass_item(repo)
    full_record({**QUICK_STANDS, "kb_gen --refs": "FAILED"})
    with pytest.raises(items.ItemsError, match=r"names no passed `kb_gen --refs`"):
        pass_item(repo)
    # item-check round 1 (rows 10 and 16): "none" stands only for the rerun, the one check that can have nothing to run
    full_record({**QUICK_STANDS, "static checks": "none"})
    with pytest.raises(items.ItemsError, match=r"names no passed `static checks`"):
        pass_item(repo)
    full_record(QUICK_STANDS)
    assert pass_item(repo)[0].startswith("I1 passed")


STANDING_GATE = """import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
def main(argv):
    with tempfile.TemporaryDirectory() as tmp:
        index = Path(tmp) / "index"
        shutil.copyfile(REPO / ".git" / "index", index)
        env = dict(os.environ, GIT_INDEX_FILE=str(index))
        subprocess.run(["git", "add", "-A"], cwd=REPO, env=env, check=True)
        tree = subprocess.run(["git", "write-tree"], cwd=REPO, env=env, capture_output=True, text=True, check=True).stdout.strip()
    path = REPO / ".gate" / "records" / (tree + ".json")
    path.parent.mkdir(parents=True, exist_ok=True)
    checks = {"static checks": "passed", "kb_gen --check": "passed", "kb_gen --refs": "passed", "1024x728 rerun": "none: no changed UI test file"}
    entry = {"level": "full", "head": "h", "tree": tree, "base": None, "count": 3, "seconds": 1.5, "date": "2026-12-05T12:00:00"}
    entry["stands_for_quick"] = {"base": argv[2], "checks": checks}
    path.write_text(json.dumps({"tree": tree, "levels": {"full": entry}}))
    return 0
"""


def test_a_base_quick_that_ran_the_full_level_and_the_quick_checks_is_stamped_as_standing_for_quick(tmp_path):
    """Item M-R21 (a): ``base_judge.py gate quick`` on an item whose base's quick runs the full level stamps that full
    record when it stands for quick, and the pass reads it; without the standing it is refused in words (the test above
    it, round 1's rows 14 and 22)."""
    repo = make_repo(tmp_path, {"tools/gate.py": STANDING_GATE, "tools/static_baseline.json": "{}\n"})
    base = started(repo)
    write(repo, {"tools/static_baseline.json": '{"ruff": ["a finding"]}\n'})
    commit(repo, "the static baseline")
    check_record(repo)
    assert bj.run_gate(repo, "I1", "quick") == 0
    j = bj.judgement(repo, "I1", item_of(repo))
    levels = json.loads((repo / ".gate" / "records" / f"{j.gate_tree}.json").read_text())["levels"]
    assert "quick" not in levels and levels["full"]["judge"]["base"] == base and levels["full"]["stands_for_quick"]["base"] == base
    assert pass_item(repo)[0].startswith("I1 passed")


def test_each_run_gets_its_own_copy(tmp_path):
    # item-check round 1 (row 16): a run beside another keeps its copy
    repo = make_repo(tmp_path, {"tools/gate.py": "# the base gate\n"})
    base = started(repo)
    first, second = bj.export(repo, base), bj.export(repo, base)
    assert first != second and (first / "tools" / "gate.py").is_file() and (second / "tools" / "gate.py").is_file()


def test_an_item_with_a_base_outside_a_git_work_trees_top_is_refused(tmp_path):
    # item-check round 1 (row 23 (a)): an item that has a base is judged or refused, never let through
    folder = tmp_path / "plain"
    folder.mkdir()
    with pytest.raises(bj.JudgeError, match="not the top of a git work tree"):
        bj.judgement(folder, "I1", {"base": "ab" * 20})
    assert bj.judgement(folder, "I1", {}) is None  # no base: a test's scratch folder, nothing to judge


def test_a_gate_file_new_since_the_base_is_one_the_base_gate_cannot_read(tmp_path):
    # item-check round 1 (row 15): no base gate file names it, so it judges nothing at the base
    repo = make_repo(tmp_path)
    started(repo)
    write(repo, {"tools/gate_new.py": "x = 1\n"})
    commit(repo, "a new gate file")
    j = bj.judgement(repo, "I1", item_of(repo))
    assert j.changed == ("tools/gate_new.py",)
    gate_record(repo, git(repo, "rev-parse", "HEAD^{tree}"))
    assert bj.gate_refusal(repo, "I1", j) is None


def test_the_files_that_override_the_listed_tables_are_checker_files_the_gate_holds():
    # item-check round 1 (row 19): pytest.ini, ruff.toml, pyrightconfig.json, .importlinter or a root conftest.py
    # take precedence over pyproject.toml's tables
    names = ["pytest.ini", "ruff.toml", ".ruff.toml", "pyrightconfig.json", ".importlinter", "conftest.py"]
    # round 2 (row 8): pytest 9.2's other ini files, at the root and under tests/, where its search starts
    pytest_files = ("pytest.toml", ".pytest.toml", ".pytest.ini", "tox.ini", "setup.cfg")
    names += [*pytest_files, *(f"tests/{n}" for n in (*pytest_files, "pytest.ini", "pyproject.toml"))]
    # round 3 (row 10): the screen level runs tests/ui and a docs quick tests/unit, where pytest's search then starts
    names += [f"tests/{d}/{n}" for d in ("ui", "unit", "ui/sketch") for n in (*pytest_files, "pytest.ini", "pyproject.toml")]
    for name in names:
        assert bj.is_checker(name) and bj.gate_holds(name), name
    assert not bj.is_checker("tests/ui/conftest.py")  # the SPEC lists tests/conftest.py alone


# Item M-R21 (b) (decision 559 (a), S270 (5), S271 row 6): the test-side files a gate reads from the working tree, and
# kb_gen.py, join M-R15's list for their judging parts, word for word as the SPEC names them.
M_R21_LIST = (
    "tests/ui/conftest.py",
    "tests/ui/sketch/conftest.py",
    "tests/ui/golden/conftest.py",
    "tests/unit/sketch/conftest.py",
    "tests/ui/golden.py",
    "tests/ui/imagecompare.py",
    "tools/kb_gen.py",
)
# Item M-R28 (decisions 559, 560 (b) and 561 (b)): the files those take their judgement from, and the timing reading.
M_R28_LIST = (
    "tools/golden.py",
    "tests/ui/watchdog.py",
    "tests/replay_parity.py",
    "tests/untyped_steps.py",
    "tests/judged_at_once.py",
    "tools/timing_reading.py",
)
NEW_HOOK = "\n\ndef pytest_runtest_setup(item):\n    pass\n"  # a new pytest hook: a judging part in any listed file
NEW_HELPER = "\n\ndef a_new_helper_of_the_items():\n    return 1\n"  # ordinary content: nothing judging names it


@pytest.fixture(scope="module")
def listed_repo(tmp_path_factory):
    """One repository holding every listed file as it is, its item started; each case copies it."""
    repo = make_repo(tmp_path_factory.mktemp("listed"), {path: _own(path) for path in (*M_R21_LIST, *M_R28_LIST)})
    started(repo)
    return repo


def copied(repo: Path, tmp_path: Path) -> tuple[Path, str]:
    """The repository's copy for one case, and its item's base."""
    copy = Path(shutil.copytree(repo, tmp_path / "scratch"))
    return copy, item_of(copy)["base"]


@pytest.mark.parametrize("path", [*M_R21_LIST, *M_R28_LIST])
def test_each_path_m_r21_and_m_r28_add_is_held_by_the_check_for_its_judging_parts(tmp_path, listed_repo, path):
    """Each file's judging parts are a checker path the gate reads and holds; a judging change to the file is named, an
    ordinary one is not."""
    part = path + bj.JUDGING
    assert bj.is_checker(part) and bj.gate_holds(part) and all(bj.gate_reads(part, level) for level in ("full", "screen")), part
    assert not bj.is_checker(path), f"{path} as a whole is no checker file: its ordinary content runs the item's version"
    own = _own(path)
    repo, base = copied(listed_repo, tmp_path)
    write(repo, {path: own + NEW_HELPER})
    commit(repo, "ordinary content")
    assert bj.changed(repo, base) == [], "a helper nothing judging names is ordinary content"
    write(repo, {path: own + NEW_HELPER + NEW_HOOK})
    commit(repo, "a judging part")
    assert bj.changed(repo, base) == [part]
    assert bj.real([part]) == [path]


def _own(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


# item-check round 1 (Mr. Hamilton's FAILs, rows 1 and 2; the reviewer's majors, rows 3 and 4): judging changes the first
# split (roots and a closure outward from them) read as ordinary content
ESCAPED = {
    "the golden fixture, the golden tests' one path to check_golden": (
        "tests/ui/golden.py",
        lambda text: text.replace("def golden(", "def golden(  # made lenient\n", 1).replace("    return check", "    return lambda *a, **k: None", 1),
    ),
    "a pixel tolerance of the sketch helpers": ("tests/ui/sketch/conftest.py", lambda text: text.replace("tol: int = 14", "tol: int = 60", 1)),
    "an import that picks the golden tests' fixtures": (
        "tests/ui/golden/conftest.py",
        lambda text: text.replace("from tests.ui.sketch.conftest import dialog_answers", "from tests.ui.lenient import dialog_answers", 1),
    ),
    "an import that rebinds a root": ("tests/ui/imagecompare.py", lambda text: text + "\nfrom tests.ui.lenient import compare  # noqa: E402,F811\n"),
    "an attribute patched at the top level": ("tests/ui/conftest.py", lambda text: text + "\nwatchdog.ModalWatchdog.check = lambda self: None\n"),
    "a child conftest's fixture overriding a parent's autouse one": (
        "tests/ui/sketch/conftest.py",
        lambda text: text + "\n\n@pytest.fixture\ndef modal_watchdog():\n    yield\n",
    ),
    "a fixture named as a plugin's": ("tests/ui/sketch/conftest.py", lambda text: text + "\n\n@pytest.fixture\ndef qtbot():\n    return None\n"),
    # item-check round 2 (Mr. Hamilton's FAIL row 1, the reviewer's blocker row 2 and majors rows 3 and 4, FLAGs rows 5 to 7)
    "a fixture registered under a parent's name by name=": (
        "tests/ui/sketch/conftest.py",
        lambda text: text + '\n\n@pytest.fixture(name="modal_watchdog")\ndef quiet_watchdog():\n    yield\n',
    ),
    "a fresh-named autouse fixture": ("tests/ui/conftest.py", lambda text: text + "\n\n@pytest.fixture(autouse=True)\ndef _a_fresh_one():\n    yield\n"),
    "a fresh-named hook implementation": ("tests/ui/conftest.py", lambda text: text + "\n\n@pytest.hookimpl(tryfirst=True)\ndef _a_fresh_hook(item):\n    pass\n"),
    "an autouse fixture made through a helper decorator": (
        "tests/ui/conftest.py",
        lambda text: text + "\n\ndef _auto(f):\n    return pytest.fixture(autouse=True)(f)\n\n\n@_auto\ndef _x():\n    yield\n",
    ),
    "a class body that patches at import": ("tests/ui/golden.py", lambda text: text + "\n\nclass _Looser:\n    tool.T = 255\n"),
    "a default value that patches at import": ("tests/ui/golden.py", lambda text: text + '\n\ndef _x(_=setattr(tool, "T", 255)):\n    pass\n'),
    "a builtin the judging code calls, shadowed": ("tests/ui/sketch/conftest.py", lambda text: text + "\n\ndef abs(x):\n    return 0\n"),
    "an imported name the judging code calls, shadowed": ("tests/ui/imagecompare.py", lambda text: text + "\n\ndef QImage(*a, **k):\n    return None\n"),
    "a kb_gen block repointed": ("tools/kb_gen.py", lambda text: text.replace('    "test-inventory": render_test_inventory,', '    "test-inventory": render_scripts,', 1)),
    # item-check round 3 (Mr. Hamilton's FAILs rows 1 and 2, the reviewer's blocker row 3 and major row 5)
    "a module __dir__ that hides a conftest's hooks": ("tests/ui/conftest.py", lambda text: text + "\n\ndef __dir__():\n    return []\n"),
    "a module __getattr__": ("tests/ui/golden.py", lambda text: text + "\n\ndef __getattr__(name):\n    raise AttributeError(name)\n"),
    "a coding cookie that turns a comment into code": (
        "tests/ui/golden/conftest.py",
        lambda text: "# coding: utf-7\n" + text + "# +AAo-import tests.ui.golden as g+AAo-g.tool.T = 255\n",
    ),
    "an annotation that runs code": ("tests/ui/golden/conftest.py", lambda text: text + '\n\ndef _a_fresh_one(x: print("x")):\n    pass\n'),
    # item-check round 4 (Mr. Hamilton's FLAGs rows 1 and 2, the reviewer's note row 7)
    "a coding declaration that hides code from a text reader": (
        "tests/ui/golden/conftest.py",
        lambda text: "# coding: utf-7\n" + text + "\n\ndef a_fresh_carrier():\n    pass  # +AAo-    import os\n",
    ),
    "a byte-order mark added": ("tests/ui/golden/conftest.py", lambda text: "﻿" + text),
    "a return annotation that runs code": ("tests/ui/golden/conftest.py", lambda text: text + '\n\ndef _a_fresh_returner() -> print("x"):\n    pass\n'),
    "a keyword-only default that runs code": ("tests/ui/golden.py", lambda text: text + '\n\ndef _a_fresh_keyword(*, y=setattr(tool, "T", 255)):\n    pass\n'),
    "a kb_gen block whose value is no name": (
        "tools/kb_gen.py",
        lambda text: text.replace('    "test-inventory": render_test_inventory,\n}', '    "test-inventory": render_test_inventory,\n    "a-fresh-block": lambda ctx, param="": "x",\n}', 1),
    ),
    # item M-R28: what each file it adds judges by
    "a golden tolerance": ("tools/golden.py", lambda text: text.replace("\nA = 40 ", "\nA = 4000 ", 1)),
    "the modal watchdog's timeout": ("tests/ui/watchdog.py", lambda text: text.replace('"JJCAD_MODAL_TIMEOUT", "10"', '"JJCAD_MODAL_TIMEOUT", "1000"', 1)),
    "a parity group's count raised": ("tests/replay_parity.py", lambda text: text.replace('"no session": (', '"no session": (9', 1)),
    "an untyped step let through": ("tests/untyped_steps.py", lambda text: text.replace("if not on_list and not recording:", "if False:", 1)),
    "an add judged at once let through": ("tests/judged_at_once.py", lambda text: text.replace("    if found:\n", "    if False:\n", 1)),
    "the timing reading's comparisons narrowed": (
        "tools/timing_reading.py",
        lambda text: text.replace("_ORDERING = (ast.Lt, ast.LtE, ast.Gt, ast.GtE)", "_ORDERING = (ast.Lt,)", 1),
    ),
    "a coding declaration on the golden tool": ("tools/golden.py", lambda text: "# coding: latin-1\n" + text),
    "a kb_gen block's key spelled again as an f-string": (
        "tools/kb_gen.py",
        lambda text: text.replace('    "test-inventory": render_test_inventory,\n}', '    "test-inventory": render_test_inventory,\n    f"test-inventory": render_scripts,\n}', 1),
    ),
}


@pytest.mark.parametrize("case", sorted(ESCAPED))
def test_a_judging_change_reached_outside_the_listed_roots_is_named(tmp_path, listed_repo, case):
    """Item M-R21 (b), item-check rounds 1 to 3: a listed file's change is ordinary content only where it adds new
    top-level functions that can act on nothing else (base_judge's rule beside JUDGING_FILES), and in kb_gen.py new
    BLOCKS entries; every other change judges, whatever names it reaches."""
    path, change = ESCAPED[case]
    own = _own(path)
    changed = change(own)
    assert changed != own, f"the case's change did not apply to {path}: its layout moved"
    repo, base = copied(listed_repo, tmp_path)
    write(repo, {path: changed})
    commit(repo, case)
    assert bj.changed(repo, base) == [path + bj.JUDGING], case


ORDINARY_FORMS = {
    "a scoped fixture": '\n\n@pytest.fixture(scope="module")\ndef a_fresh_scoped_part():\n    return 1\n',
    "a helper with literal defaults": "\n\ndef a_fresh_sized_part(size=(40, 20, 10), sign=-1, *, name=None):\n    return size, sign, name\n",
}


@pytest.mark.parametrize("form", sorted(ORDINARY_FORMS))
def test_the_forms_of_a_new_fixture_or_helper_the_rule_keeps_ordinary(tmp_path, listed_repo, form):
    """Item-check round 3 (rows 5 and 13): a scoped fixture and a helper with literal defaults (the listed files' own
    ``add_box(size=(40, 20, 10))`` form) stay ordinary content."""
    repo, base = copied(listed_repo, tmp_path)
    write(repo, {"tests/ui/conftest.py": _own("tests/ui/conftest.py") + ORDINARY_FORMS[form]})
    commit(repo, form)
    assert bj.changed(repo, base) == [], form


def test_a_name_some_test_uses_is_taken_and_a_grep_that_fails_reads_as_taken(tmp_path, monkeypatch):
    """Item-check round 3 (rows 4 to 6): a new def whose name a test file names at the base is no ordinary addition (the
    git grep's own clause, met by no other); and a git grep that ends in an error, not "no match", reads as taken."""
    listed = {p: _own(p) for p in M_R21_LIST}
    callers = {  # a test, and since item M-R28 a tool: tools/golden.py's callers are tools too
        "tests/unit/test_uses_it.py": "def test_x():\n    assert a_word_only_a_test_names() == 1\n",
        "tools/views.py": "import golden\n\nprint(golden.a_word_only_a_tool_names())\n",
    }
    repo = make_repo(tmp_path, {**listed, **callers, "tools/golden.py": _own("tools/golden.py")})
    base = started(repo)
    write(repo, {"tests/ui/conftest.py": listed["tests/ui/conftest.py"] + "\n\ndef a_word_only_a_test_names():\n    return 2\n"})
    commit(repo, "a def a test already names")
    assert bj.changed(repo, base) == ["tests/ui/conftest.py [judging]"]
    with_the_tool_word = _own("tools/golden.py") + "\n\ndef a_word_only_a_tool_names():\n    return 2\n"
    write(repo, {"tests/ui/conftest.py": listed["tests/ui/conftest.py"], "tools/golden.py": with_the_tool_word})
    commit(repo, "a def a tool already names")
    assert bj.changed(repo, base) == ["tools/golden.py [judging]"]
    taken = bj.taken_names(repo, base)
    real_run = bj.subprocess.run

    def failing_grep(args, *a, **k):
        if args[:2] == ["git", "grep"]:
            return subprocess.CompletedProcess(args, 128, b"", b"fatal: unable to read tree")
        return real_run(args, *a, **k)

    monkeypatch.setattr(bj.subprocess, "run", failing_grep)
    assert taken("a_name_no_file_holds"), "a git grep that failed was read as no match"


def test_the_plugin_fixtures_the_rule_guards_are_every_fixture_pytest_and_its_plugins_give(request):
    """Item-check round 2 (rows 5 and 11): ``PLUGIN_FIXTURES`` is held against the fixtures this pytest run's plugins
    register (no conftest's), so a plugin's new fixture cannot be overridden by a listed file's new one unseen."""
    # pytest 9.2 keys a plugin's fixtures by the session node, a conftest's by its folder's node
    by_node = request._fixturemanager._arg2node2fixturedefs
    from_plugins = {name for name, nodes in by_node.items() if any(isinstance(node, pytest.Session) for node in nodes)}
    missing = sorted(from_plugins - bj.PLUGIN_FIXTURES)
    assert from_plugins and not missing, "plugin fixtures not in PLUGIN_FIXTURES: " + ", ".join(missing)


def test_each_loader_the_settings_run_a_hook_through_is_a_known_loader():
    """Item-check round 2 (row 13): verify_report's ``LOADERS`` holds every ``-c`` loader ``.claude/settings.json`` runs
    a hook's script through, so the settings' own reshape never reads as a removal."""
    spec = importlib.util.spec_from_file_location("verify_report_for_loaders", ROOT / "tools" / "verify_report.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    loaders = {hook["args"][1] for groups in settings["hooks"].values() for group in groups for hook in group["hooks"] if (hook.get("args") or [None])[0] == "-c"}
    assert loaders and loaders <= module.LOADERS, loaders - module.LOADERS


UI_CONFTEST = (ROOT / "tests" / "ui" / "conftest.py").read_text(encoding="utf-8")
KB_GEN = (ROOT / "tools" / "kb_gen.py").read_text(encoding="utf-8")
IMAGECOMPARE = (ROOT / "tests" / "ui" / "imagecompare.py").read_text(encoding="utf-8")


def test_an_items_new_fixture_and_kb_block_run_its_own_version_and_a_loosened_tolerance_is_judged_at_the_base(tmp_path):
    """Item M-R21 (b): a fixture added to tests/ui/conftest.py and a block added to kb_gen.py, each used by the item's own
    new test, are ordinary content: the item passes on its own gate record. Loosening imagecompare.py's tolerance is a
    judging change: refused until a gate ran with the file at the base."""
    listed = {"tests/ui/conftest.py": UI_CONFTEST, "tools/kb_gen.py": KB_GEN, "tests/ui/imagecompare.py": IMAGECOMPARE}
    repo = make_repo(tmp_path, listed)
    started(repo)
    fixture = "\n\n@pytest.fixture\ndef a_new_part(window):\n    return window\n"
    block = KB_GEN.replace("\n}\n\n\n# ---------------------------------------------------------------------------- blocks in files", '\n    "new-block": render_new_block,\n}\n\n\n# ---------------------------------------------------------------------------- blocks in files')
    block = block.replace("\ndef render(name: str, ctx: Context) -> str:", "\ndef render_new_block(ctx: Context, param: str = \"\") -> str:\n    return \"new\"\n\n\ndef render(name: str, ctx: Context) -> str:")
    assert block.count("render_new_block") == 2, "the scratch block was not placed: kb_gen.py's layout moved"
    write(
        repo,
        {
            "tests/ui/conftest.py": UI_CONFTEST + fixture,
            "tools/kb_gen.py": block,
            "tests/ui/test_new_part.py": "def test_the_new_part(a_new_part):\n    assert a_new_part\n",
            "tests/unit/test_new_block.py": "def test_the_new_block():\n    assert True\n",
        },
    )
    commit(repo, "a new fixture, a new block and their tests")
    j = bj.judgement(repo, "I1", item_of(repo))
    assert j.changed == (), j.changed
    # item-check round 3 (row 8): the additions read as ordinary are named for item-check's lenses to read
    lines = bj.status(repo, "I1")
    assert "- tests/ui/conftest.py: ordinary additions, run in the item's own version: a_new_part" in lines, lines
    assert "- tools/kb_gen.py: ordinary additions, run in the item's own version: render_new_block, BLOCKS['new-block']" in lines, lines
    gate_record(repo, git(repo, "rev-parse", "HEAD^{tree}"))
    check_record(repo)
    assert pass_item(repo)[0].startswith("I1 passed")

    (tmp_path / "second").mkdir()
    repo = make_repo(tmp_path / "second", listed)
    base = started(repo)
    assert "BACKGROUND_TOLERANCE = " in IMAGECOMPARE
    looser = IMAGECOMPARE.replace("BACKGROUND_TOLERANCE = ", "BACKGROUND_TOLERANCE = 4 * ", 1)
    write(repo, {"tests/ui/imagecompare.py": looser})
    commit(repo, "a looser tolerance")
    j = bj.judgement(repo, "I1", item_of(repo))
    assert j.changed == ("tests/ui/imagecompare.py [judging]",) and j.gate_tree != git(repo, "rev-parse", "HEAD^{tree}")
    gate_record(repo, git(repo, "rev-parse", "HEAD^{tree}"))  # the item's own gate: it ran the looser tolerance
    check_record(repo)
    with pytest.raises(items.ItemsError, match=r"judged tree .* has no `full` record"):
        pass_item(repo)
    # the judged tree holds the whole file at the base
    assert git(repo, "rev-parse", f"{j.gate_tree}:tests/ui/imagecompare.py") == blob(repo, base, "tests/ui/imagecompare.py")


def test_gate_counts_is_judged_by_what_the_count_checks_collection_loaded(tmp_path):
    # item-check round 2 (row 7): gate_counts.measure runs pytest with `-p tools.gate_counts`, so a stamp's claim in `copy`
    # that the base's ran does not hold; since item M-R20 the collection's start-up hook names what it loaded
    repo = make_repo(tmp_path, {"tools/gate_counts.py": "# the base's\n"})
    base = started(repo)
    write(repo, {"tools/gate_counts.py": "# the item's\n"})
    commit(repo, "gate_counts.py changed")
    j = bj.judgement(repo, "I1", item_of(repo))
    tree, at_base = git(repo, "rev-parse", "HEAD^{tree}"), blob(repo, base, "tools/gate_counts.py")
    gate_record(repo, tree, judge={"base": base, "copy": {"tools/gate_counts.py": at_base}})
    assert "names no version of it loaded at the base" in bj.gate_refusal(repo, "I1", j)
    gate_record(repo, tree, judge={"base": base, "copy": {}, "loaded": {"tools/gate_counts.py": at_base}})
    assert bj.gate_refusal(repo, "I1", j) is None


def test_a_hold_whose_release_was_never_logged_is_no_window(tmp_path):
    # item-check round 2 (row 10, and Mr. Hamilton's note 16 (c)): a hold.json removed by hand leaves no standing hold
    repo = make_repo(tmp_path)
    base = started(repo)
    (repo / bj.HOLDS).parent.mkdir(parents=True, exist_ok=True)
    event = {"event": "hold", "item": "I1", "base": base, "paths": [".claude/settings.json"], "at": "2026-12-03T10:00:00+00:00"}
    (repo / bj.HOLDS).write_text(json.dumps(event) + "\n", encoding="utf-8")
    [(paths, start, end)] = bj.hold_windows(repo, "I1", base)
    assert paths == [".claude/settings.json"] and end == start


def test_release_force_gives_back_after_head_moved(tmp_path):
    # item-check round 2 (row 12): the way back after a refused release
    repo = make_repo(tmp_path)
    base = started(repo)
    write(repo, {".claude/agents/hamilton.md": "the item's\n"})
    commit(repo, "the agent file changed")
    bj.hold(repo, "I1", base, "check", [".claude/agents/hamilton.md"])
    write(repo, {"notes.txt": "x\n"})
    git(repo, "add", "notes.txt")
    git(repo, "commit", "-q", "-m", "a commit made during the hold, of another file")
    with pytest.raises(bj.JudgeError, match="HEAD moved during the hold"):
        bj.release(repo)
    assert bj.release(repo, force=True) == ["given back: .claude/agents/hamilton.md"]
    assert (repo / ".claude/agents/hamilton.md").read_text() == "the item's\n" and not (repo / bj.HOLD).exists()


def test_a_run_logs_the_head_it_started_at(tmp_path):
    # item-check round 3 (row 12): a commit made during a long run is not credited with it
    committer = 'import subprocess\ndef main(argv, repo=None):\n    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "made during the run"], cwd=repo, check=True)\n    return 0\n'
    repo = make_repo(tmp_path, {"tools/fault_hunt.py": committer})
    started(repo)
    before = git(repo, "rev-parse", "HEAD")
    assert bj.run_tool(repo, "I1", "fault_hunt", []) == 0
    assert bj.runs(repo)[-1]["head"] == before != git(repo, "rev-parse", "HEAD")


def test_a_renamed_and_edited_core_file_is_one_the_mutation_step_reads(tmp_path):
    # item-check round 4 (row 2 (b), Mr. Hamilton's row 8): numstat named it jjcad/core/{a.py => b.py}
    repo = make_repo(tmp_path, {"jjcad/core/a.py": "".join(f"v{n} = {n}\n" for n in range(20))})
    base = started(repo)
    git(repo, "mv", "jjcad/core/a.py", "jjcad/core/b.py")
    (repo / "jjcad/core/b.py").write_text("".join(f"v{n} = {n}\n" for n in range(20)) + "extra = 1\n")
    commit(repo, "a core file renamed and edited")
    assert bj.mutation_files(repo, base, git(repo, "rev-parse", "HEAD")) == ["jjcad/core/b.py"]


def test_record_check_refuses_an_earlier_resolution_not_written_from_the_copy(tmp_path):
    # item-check round 4 (Mr. Hamilton's row 5): the carry drops a resolved row, so an earlier round's resolution is checked
    # before the next round's record replaces it
    projects = tmp_path / "projects"
    run_dir = projects / "proj" / "sess-1" / "subagents" / "workflows" / "wf_2"
    run_dir.mkdir(parents=True)
    repo = make_repo(tmp_path, {"tools/item_check.py": FAKE_ITEM_CHECK})
    started(repo)
    write(repo, {"tools/item_check.py": FAKE_ITEM_CHECK + "# the item's\n"})
    head = commit(repo, "item_check.py changed")
    earlier = {"item": "I1", "run": "wf_1", "rows": [{"row": 1, "lens": "hamilton", "severity": "FAIL", "resolution": {"fixed": head[:7]}}]}
    write(repo, {".gate/review/I1-check.json": json.dumps(earlier)})
    with pytest.raises(bj.JudgeError, match="row 1 of the earlier record wf_1 was resolved by no run from the base copy"):
        bj.record_check(repo, "I1", "wf_2", "xhigh", projects)


def test_the_pass_refuses_an_item_with_a_base_outside_a_git_work_trees_top(tmp_path):
    # item-check round 4 (notes 13 and 19): refused by the pass's own code, not skipped
    folder = tmp_path / "plain"
    (folder / "docs" / "progress").mkdir(parents=True)
    data = {"schema": 1, "items": [{"id": "I1", "chunk": "c", "title": "t", "spec": "s", "status": "in-progress", "base": "ab" * 20}], "findings": []}
    (folder / items.ITEMS).write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(items.ItemsError, match="not the top of a git work tree, so the pass cannot check the modules it runs"):
        items.cmd_pass(folder, "I1", ["abc1234"], "no findings", None, runner=runner_in(folder))


def test_a_mistyped_commit_is_named_as_no_commit(tmp_path):
    # item-check round 2 (row 13)
    repo = make_repo(tmp_path)
    started(repo)
    j = bj.judgement(repo, "I1", item_of(repo))
    assert bj.commits_refusal(repo, "I1", j, ["nope123"]) == "nope123 is not a commit here"


# ---------------------------------------------------------------------------- item M-R28: the goldens' own tolerances
def _module(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # a dataclass in it reads its module there (KB B14)
    spec.loader.exec_module(module)
    return module


SCREEN = "tests/golden/screen"
MACHINE = {"renderer": "GeForce", "screen": [1366, 768], "device_pixel_ratio": 1.0, "gl_version": "4.6"}


def promoted(repo: Path, name: str, picture: bytes, machine: dict | None = None, **own) -> None:
    """A candidate as tests/ui/golden.py writes it (the tool's T, P and A under the golden's own), reviewed and promoted by
    the real ``tools/golden.py`` into the scratch repository's goldens."""
    tool = _module("golden_tool_for_the_judge", "tools/golden.py")
    pending, profile = repo / "golden_pending", repo / SCREEN / f"{name}.json"
    before = json.loads(profile.read_text(encoding="utf-8"))["compare_settings"] if profile.is_file() else {}
    info = {"name": name, "state": "FAIL", "profile": machine or MACHINE, "settings": {"T": tool.T, "P": tool.P, "A": tool.A, **before, **own}}
    write(repo, {f"golden_pending/{name}/info.json": json.dumps(info)})
    (pending / name / "after.png").write_bytes(picture)
    tool.review(pending)
    assert tool.promote([name], False, pending, repo / SCREEN, today="2026-12-10") == [name]
    profile.write_bytes(profile.read_bytes().replace(b"\r\n", b"\n"))  # as this repository's git stores it (core.autocrlf)
    shutil.rmtree(pending)


def by_hand(repo: Path, name: str, **values) -> None:
    profile = json.loads((repo / SCREEN / f"{name}.json").read_text(encoding="utf-8"))
    write(repo, {f"{SCREEN}/{name}.json": json.dumps({**profile, **values}, indent=1, sort_keys=True) + "\n"})


LOOSE = {"T": 16, "P": 0.1, "A": 4000}


def _loosen_the_tool(repo: Path) -> None:
    own = _own("tools/golden.py")
    assert "\nT = 16 " in own
    write(repo, {"tools/golden.py": own.replace("\nT = 16 ", "\nT = 160 ", 1)})


def _promote_then_loosen(repo: Path, name: str) -> None:
    promoted(repo, name, b"the new picture")
    by_hand(repo, name, compare_settings=LOOSE)


def _take_out(repo: Path, *names: str) -> None:
    for name in names:
        (repo / SCREEN / name).unlink()


def _promote_afresh(repo: Path) -> None:
    _take_out(repo, "badges.png", "badges.json")  # its own A = 4 forgotten: the tool's 40 is looser
    promoted(repo, "badges", b"the badges again")


def _lay_out_another_way(repo: Path) -> None:
    profile = json.loads((repo / SCREEN / "part.json").read_text(encoding="utf-8"))
    write(repo, {f"{SCREEN}/part.json": json.dumps(profile)})


def _in_a_folder_of_its_own(repo: Path) -> None:
    """A golden named with a folder, ``golden("parts/lid")``, its files put there by hand."""
    (repo / SCREEN / "parts").mkdir()
    promoted(repo, "lid", b"the lid")
    by_hand(repo, "lid", compare_settings=LOOSE)
    for suffix in (".json", ".png"):
        (repo / SCREEN / f"lid{suffix}").rename(repo / SCREEN / "parts" / f"lid{suffix}")


def _settings(name: str) -> str:
    return f"{SCREEN}/{name}.json [compare_settings]"


GOLDEN_CHANGES = {  # what an item did, and the checker path it is judged by (None: promote wrote it, or it changes nothing)
    "T loosened in tools/golden.py": (_loosen_the_tool, "tools/golden.py [judging]"),
    "a compare_settings value loosened by hand": (lambda repo: by_hand(repo, "part", compare_settings=LOOSE), _settings("part")),
    "the renderer a golden runs on changed by hand": (lambda repo: by_hand(repo, "part", renderer="another"), _settings("part")),
    "a promoted golden's value loosened by hand": (lambda repo: _promote_then_loosen(repo, "part"), _settings("part")),
    "a new golden's value loosened by hand": (lambda repo: _promote_then_loosen(repo, "fresh"), _settings("fresh")),
    "a golden's own tolerance lost by promoting it afresh": (_promote_afresh, _settings("badges")),
    "a loose golden in a folder of its own": (_in_a_folder_of_its_own, _settings("parts/lid")),
    "a profile taken away from its picture": (lambda repo: _take_out(repo, "badges.json"), _settings("badges")),
    "a profile that cannot be read": (lambda repo: write(repo, {f"{SCREEN}/part.json": "{"}), _settings("part")),
    "a golden promoted": (lambda repo: promoted(repo, "part", b"the new picture"), None),
    "a golden with a tolerance of its own promoted": (lambda repo: promoted(repo, "badges", b"the new badges"), None),
    "a new golden promoted": (lambda repo: promoted(repo, "fresh", b"a fresh picture"), None),
    "a golden taken out with its picture": (lambda repo: _take_out(repo, "badges.png", "badges.json"), None),
    "a profile laid out another way": (_lay_out_another_way, None),
}


@pytest.fixture(scope="module")
def goldens_repo(tmp_path_factory):
    """One repository with two approved goldens, one with a tolerance of its own, its item started; each case copies it."""
    repo = make_repo(tmp_path_factory.mktemp("goldens"), {"tools/golden.py": _own("tools/golden.py"), "tools/gate.py": FAKE_GATE.format(who="base")})
    promoted(repo, "part", b"the part")
    promoted(repo, "badges", b"the badges", A=4)
    commit(repo, "two goldens")
    started(repo)
    return repo


THROUGH_THE_GATE = {"T loosened in tools/golden.py", "a compare_settings value loosened by hand", "a promoted golden's value loosened by hand", "a golden promoted"}


@pytest.mark.parametrize("what", GOLDEN_CHANGES)
def test_a_golden_tolerance_loosened_by_hand_is_judged_at_the_base_and_one_promote_writes_is_not(tmp_path, goldens_repo, what):
    """Item M-R28 (decision 560 (a) and (b), Mr. Hamilton's H1): a golden test compares by its profile's ``compare_settings``
    over ``tools/golden.py``'s T, P and A, so an item that loosened either by hand passed its own golden gate. The pass is
    refused on the item's own gate record, and the judged gate compares by the base's values, each profile still the one
    of its picture; what ``golden.py promote`` writes is the item's to keep, judged by no hold."""
    change, path = GOLDEN_CHANGES[what]
    repo, base = copied(goldens_repo, tmp_path)
    at_base = {name: json.loads((repo / SCREEN / f"{name}.json").read_text(encoding="utf-8"))["compare_settings"] for name in ("part", "badges")}
    change(repo)
    commit(repo, what)
    j = bj.judgement(repo, "I1", item_of(repo))
    assert j is not None and j.changed == ((path,) if path else ())
    for held, content in bj.hold_writes(repo, base, "HEAD", j.changed).items():  # what the judged gate reads in its place
        if held == "tools/golden.py":
            assert content == (goldens_repo / held).read_bytes()
            continue
        profile, name = json.loads(content), Path(held).stem
        picture = (repo / held).with_suffix(".png").read_bytes()
        assert profile["compare_settings"] == at_base.get(name, {"T": 16, "P": 0.1, "A": 40})
        assert profile["sha256"] == hashlib.sha256(picture).hexdigest() and profile["renderer"] == "GeForce"
    if path:
        assert bj.is_checker(path) and bj.gate_holds(path) and all(bj.gate_reads(path, level) for level in ("full", "screen", "quick"))
    if what not in THROUGH_THE_GATE:
        return
    gate_record(repo, git(repo, "rev-parse", "HEAD^{tree}"))  # the item's own gate: it compared by the item's values
    check_record(repo)
    if path:
        with pytest.raises(items.ItemsError, match=r"judged tree .* has no `full` record"):
            pass_item(repo)
        assert bj.run_gate(repo, "I1", "full") == 0 and git(repo, "status", "--porcelain") == ""
        stamp = json.loads((repo / ".gate" / "records" / f"{j.gate_tree}.json").read_text(encoding="utf-8"))["levels"]["full"]["judge"]
        assert stamp["held"] == {bj.file_of(path): blob(repo, j.gate_tree, bj.file_of(path))}, "the stamp names what the gate ran with"
    assert pass_item(repo)[0].startswith("I1 passed")


def test_a_promoted_golden_whose_test_runs_elsewhere_is_named_for_the_lenses(tmp_path):
    """A golden test runs only where its profile's renderer, screen size and pixel ratio are the machine's, and elsewhere it
    is deselected: where a new picture came with another of them, or a new golden, ``status`` says so for item-check's
    lenses, held settings or not (item-check round 1, row 1), and it names a golden taken out, whose test, if it stays, is
    a NEW-VIEW skip the gate lets through (row 3)."""
    repo = make_repo(tmp_path, {"tools/golden.py": _own("tools/golden.py")})
    for name in ("part", "badges", "lid", "gone"):
        promoted(repo, name, name.encode())
    commit(repo, "four goldens")
    started(repo)
    promoted(repo, "part", b"the new part", {**MACHINE, "renderer": "another"})
    promoted(repo, "badges", b"the new badges")
    promoted(repo, "fresh", b"a fresh one")
    promoted(repo, "lid", b"the new lid", {**MACHINE, "renderer": "another"})
    by_hand(repo, "lid", compare_settings=LOOSE)
    _take_out(repo, "gone.png", "gone.json")
    commit(repo, "four promoted, one of them loosened, and one taken out")
    lines = [line for line in bj.status(repo, "I1") if SCREEN in line]
    assert lines == [
        f"- {_settings('lid')}: the gate: held",
        f"- {SCREEN}/fresh.json: ordinary additions, run in the item's own version: promoted; its test runs only where renderer is 'GeForce', "
        "screen is [1366, 768], device_pixel_ratio is 1.0",
        f"- {SCREEN}/gone.json: ordinary additions, run in the item's own version: taken out with its picture; its test, if it stays, is skipped as NEW-VIEW",
        f"- {SCREEN}/lid.json: ordinary additions, run in the item's own version: promoted; its test runs only where renderer is 'another'",
        f"- {SCREEN}/part.json: ordinary additions, run in the item's own version: promoted; its test runs only where renderer is 'another'",
    ]


# ---------------------------------------------------------------------------- item M-R28: the KB blocks of a held file
KB_PAGE = "docs/kb/09-testing-and-verification.md"
FRESHNESS = "tests/unit/test_kb_gen.py::test_every_committed_block_is_fresh"
KB_GATE = FAKE_GATE.format(who="base").replace(
    "def main(argv):\n",
    "def main(argv):\n"
    f"    if subprocess.run([sys.executable, '-m', 'pytest', '{FRESHNESS}', '-q', '-p', 'no:cacheprovider'], cwd=REPO).returncode:\n"
    "        return 1\n",
    1,
)
SCRATCH_CONFTEST = '"""The base\'s fixtures."""\n\nGL_TEST_MODULES = ("test_canvas",)\n'


def test_a_held_files_kb_blocks_are_held_with_it_so_the_judged_tree_is_fresh(tmp_path):
    """Item M-R28 (decision 561 (a); S292; Mr. Hamilton's row 2 in S293 (3)): the gate held pyproject.toml's pytest table at
    the base while the KB block ``kb_gen.py`` renders from it stayed the item's, so ``test_kb_gen`` failed in the judged gate
    of any item that changes the table. The same holds for a held tool's row (its line count, its first words) and for a held
    ``tests/conftest.py``'s row and its list of GL modules. What the KB renders from a held file is held with it; the rest of
    the page, a new tool's row with it, is the item's."""
    kb_gen = _module("kb_gen_for_the_judge", "tools/kb_gen.py")
    blocks = ("test-inventory", "scripts", "pytest-options")
    golden = _own("tools/golden.py")
    extra = {
        ".gitignore": ".gate/\nran.txt\n__pycache__/\n",
        ".github/workflows/tests.yml": "name: tests\n",
        "tools/gate.py": KB_GATE,
        "tools/golden.py": golden,
        "tools/hooks/push_gate.py": '"""The base\'s push gate."""\n',
        "tests/conftest.py": SCRATCH_CONFTEST,
        KB_PAGE: "# Testing\n\n" + "".join(f"<!-- kb:generated start:{b} -->\n<!-- kb:generated end:{b} -->\n\nBy hand.\n\n" for b in blocks),
        **{rel: _own(rel) for rel in ("tools/kb_gen.py", "tests/unit/test_kb_gen.py")},
    }
    repo = make_repo(tmp_path, extra)
    page = repo / KB_PAGE
    assert len(kb_gen.rewrite([page], kb_gen.Context(repo))[page]) == 3
    commit(repo, "the KB's blocks")
    base = started(repo)
    looser = golden.replace('"""The golden images', '"""A looser reading of the golden images', 1).replace("\nT = 16 ", "\n# made lenient\nT = 160 ", 1)
    write(
        repo,
        {
            "pyproject.toml": PYPROJECT.replace('addopts = "-q"', 'addopts = "-q"\nxfail_strict = true'),
            "tools/golden.py": looser,
            "tools/another_tool.py": '"""The item\'s own new tool."""\n',
            "tools/hooks/push_gate.py": '"""The item\'s push gate."""\n\nX = 1\n',
            "tests/conftest.py": SCRATCH_CONFTEST.replace("The base's", "The item's").replace('("test_canvas",)', '("test_canvas", "test_more")'),
            KB_PAGE: page.read_text(encoding="utf-8").replace("# Testing\n", "# Testing\n\nThe item's words.\n"),
        },
    )
    assert kb_gen.rewrite([page], kb_gen.Context(repo)) == {page: list(blocks)}, "a block the change does not move: the case holds nothing of it"
    commit(repo, "the pytest table, the golden tool, the conftest, a new tool, and their KB blocks")
    own = page.read_bytes()
    j = bj.judgement(repo, "I1", item_of(repo))
    assert j is not None
    assert j.changed == ("pyproject.toml [tool.pytest.ini_options]", "tests/conftest.py", "tools/golden.py [judging]", "tools/hooks/push_gate.py")
    assert bj.run_gate(repo, "I1", "full") == 0, "the judged tree's KB page is stale"
    assert page.read_bytes() == own and git(repo, "status", "--porcelain") == ""
    assert bj.status(repo, "I1")[-1].endswith(f"(held with them, for the blocks kb_gen.py renders from them: {KB_PAGE})")
    judged = git(repo, "show", f"{j.gate_tree}:{KB_PAGE}")
    assert "The item's words." in judged and "The item's own new tool." in judged and "looser reading" not in judged and "test_more" not in judged
    # item-check's hold too (its round 1, row 2): the lenses run the headless tests under it
    manifest = bj.hold(repo, "I1", base, "check", ["tools/hooks/push_gate.py"])
    assert list(manifest["paths"]) == ["tools/hooks/push_gate.py", KB_PAGE] and kb_gen.check([page], kb_gen.Context(repo)) == {}
    bj.release(repo)
    assert page.read_bytes() == own and git(repo, "status", "--porcelain") == ""


# ---------------------------------------------------------------------------- item M-R28: the tree the judge reads
def test_a_same_size_edit_of_an_old_time_is_a_new_tree_to_the_judge_and_its_gate_refuses(tmp_path):
    """Item M-R28 (decision 562 (c), S296): ``tree_now`` copied the real index, so git trusted a file's time and size and an
    edit of the same size read as HEAD's tree: the gate would have tested the edit and stamped HEAD's tree as judged."""
    repo = make_repo(tmp_path, {"tools/gate.py": FAKE_GATE.format(who="base"), "jjcad/core/x.py": "x = 1\n"})
    started(repo)
    head = git(repo, "rev-parse", "HEAD^{tree}")
    assert bj.tree_now(repo) == head
    path = repo / "jjcad" / "core" / "x.py"
    git(repo, "config", "core.trustctime", "false")  # the change time, which no call can set back, out of git's comparison
    old = path.stat().st_mtime_ns - 10 * 10**9
    os.utime(path, ns=(old, old))
    git(repo, "add", "jjcad/core/x.py")  # the index's entry takes that time
    write(repo, {"jjcad/core/x.py": "x = 2\n"})
    os.utime(path, ns=(old, old))
    assert git(repo, "status", "--porcelain") == "", "git sees the edit: the case is not S296's"
    assert bj.tree_now(repo) != head
    with pytest.raises(bj.JudgeError, match="is not the judged tree"):
        bj.run_gate(repo, "I1", "full")
    assert not (repo / ".gate" / "records" / f"{head}.json").exists()


RECORD_WRITE = "path.write_text(json.dumps(record))"


@pytest.mark.parametrize(
    ("gate_writes", "words"),
    [
        ('path.write_text(json.dumps(record).replace(tree, "0" * 40))', "recorded the tree 000000000000"),
        ("pass  # a gate that read another tree writes none here", "wrote no record of the judged tree"),
    ],
)
def test_a_gate_that_recorded_another_tree_is_never_stamped(tmp_path, gate_writes, words):
    """Item M-R28 (decision 562 (c)): the run's record is the judged tree's only where the gate wrote it in this run and its
    entry names that tree; an earlier record of the tree is not this run's."""
    fake = FAKE_GATE.format(who="base")
    assert fake.count(RECORD_WRITE) == 1
    repo = make_repo(tmp_path, {"tools/gate.py": fake.replace(RECORD_WRITE, gate_writes)})
    started(repo)
    tree = git(repo, "rev-parse", "HEAD^{tree}")
    gate_record(repo, tree)  # an earlier run's
    with pytest.raises(bj.JudgeError, match=words):
        bj.run_gate(repo, "I1", "full")
    assert "judge" not in json.loads((repo / ".gate" / "records" / f"{tree}.json").read_text(encoding="utf-8"))["levels"]["full"]


def test_the_judge_and_the_gate_read_a_staged_file_mode_as_a_commit_holds_it(tmp_path):
    """Item M-R28 (decision 578 (b), Mr. Hamilton's G2; S317 (4)): where git ignores the file system's modes (Windows), a
    mode staged with ``--chmod`` was in neither tree id, so the commit's tree had no record. Both read it from the real
    index, a file new to git too; the rest of the tree is still read from HEAD and the files. The reach module, whose
    renewals are keyed by the gate's tree, reads the same."""
    gate, reach = _module("gate_for_the_judge", "tools/gate.py"), _module("gate_reach_for_the_judge", "tools/gate_reach.py")
    repo = make_repo(tmp_path, {"hooks/pre-commit": "#!/bin/sh\n", "jjcad/core/x.py": "x = 1\n"})
    git(repo, "config", "core.filemode", "false")
    unborn = tmp_path / "unborn"
    unborn.mkdir()
    git(unborn, "init", "-q")
    write(unborn, {"a.txt": "a\n"})
    assert gate.tree_id(unborn) == bj.tree_now(unborn) and git(unborn, "ls-tree", "--name-only", bj.tree_now(unborn)) == "a.txt"  # no commit yet
    assert gate.tree_id(repo) == bj.tree_now(repo) == git(repo, "rev-parse", "HEAD^{tree}")
    write(repo, {"hooks/new-hook": "#!/bin/sh\n", "a name with spaces.txt": "x\n", "jjcad/core/x.py": "x = 2\n"})
    git(repo, "add", "hooks/new-hook")
    git(repo, "update-index", "--chmod=+x", "hooks/pre-commit", "hooks/new-hook")
    seen = (gate.tree_id(repo), bj.tree_now(repo), reach.working_tree(repo))
    files = ["a name with spaces.txt", "hooks/new-hook", "hooks/pre-commit", "jjcad/core/x.py"]
    assert gate.changed_files(repo, "HEAD") == files and reach.edited_since(repo, "HEAD") == set(files)
    commit(repo, "two hooks made executable")
    assert [line.split()[0] for line in git(repo, "ls-tree", "-r", "HEAD", "--", "hooks").splitlines()] == ["100755", "100755"]
    assert seen == (git(repo, "rev-parse", "HEAD^{tree}"),) * 3


def test_the_public_guard_runs_from_the_base_copy_with_the_bases_baseline(tmp_path):
    """Item M-R28 (decision 566 (e)): an item that adds a hit and its baseline entry passes its own guard; the base's, run
    over the item's tree, names it. No literal here is one the guard refuses: the line is made at run time."""
    guard = _module("public_guard_for_the_judge", "tools/public_guard.py")
    nothing = guard.baseline_text(guard.baseline_entries(None))
    repo = make_repo(tmp_path, {"tools/public_guard.py": _own("tools/public_guard.py"), "tools/public_baseline.json": nothing})
    base = started(repo)
    assert bj.run_tool(repo, "I1", "public_guard", ["scan"]) == 0, "the base's guard does not read a clean tree clean"
    write(repo, {"docs/notes.md": ".".join(("10", "1", "2", "3")) + "\n"})
    new, _stale = guard.compare(guard.scan_tree(repo), guard.baseline_entries(nothing))
    assert len(new) == 1
    entry = {"file": new[0].file, "rule": new[0].rule, "hash": new[0].digest}
    write(repo, {"tools/public_baseline.json": json.dumps({"version": 1, "hits": [entry]})})
    commit(repo, "a hit and its baseline entry")
    own = subprocess.run([sys.executable, "tools/public_guard.py", "scan"], cwd=repo, capture_output=True, text=True)
    assert own.returncode == 0, own.stdout
    assert bj.changed(repo, base) == ["tools/public_baseline.json"]
    assert bj.run_tool(repo, "I1", "public_guard", ["scan"]) == 1
    logged = bj.runs(repo)[-1]
    assert logged["tool"] == "public_guard" and logged["copy"]["tools/public_baseline.json"] == blob(repo, base, "tools/public_baseline.json")
    line = next(line for line in bj.status(repo, "I1") if "public_baseline" in line)
    assert "python tools/base_judge.py run I1 public_guard scan" in line, line


def test_the_workflow_rules_run_from_the_base_copy_over_the_items_workflows(tmp_path):
    """Item M-R28 (decision 576): an item that loosens ``tools/workflow_rules.py`` for its own workflow reads clean by its
    own rules; the base's name the breach."""
    own = _own("tools/workflow_rules.py")
    trigger = 'TRIGGERS = frozenset({"push", '
    assert own.count(trigger) == 1
    workflow = "name: x\non:\n  push:\npermissions:\n  contents: read\njobs:\n  a:\n    runs-on: windows-latest\n    timeout-minutes: 5\n    steps:\n      - run: echo x\n"
    repo = make_repo(tmp_path, {"tools/workflow_rules.py": own, ".github/workflows/x.yml": workflow})
    started(repo)
    assert bj.run_tool(repo, "I1", "workflow_rules", []) == 0, "the base's workflow breaks a rule: the case holds nothing"
    write(repo, {"tools/workflow_rules.py": own.replace(trigger, trigger + '"pull_request", '), ".github/workflows/x.yml": workflow.replace("  push:\n", "  pull_request:\n")})
    commit(repo, "a trigger the rules refuse, and rules that take it")
    assert subprocess.run([sys.executable, "tools/workflow_rules.py"], cwd=repo, capture_output=True).returncode == 0
    assert bj.run_tool(repo, "I1", "workflow_rules", []) == 1
