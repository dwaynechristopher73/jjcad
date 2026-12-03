"""A change never judges itself (item M-R15): ``tools/base_judge.py`` and the refusal in ``tools/items.py pass``.

Each test builds a scratch git repository (its own identity: the runner has none, B34) whose base commit holds the
checker files a test item then changes, and judges the item's pass on records made as each judge would make them.
"""

from __future__ import annotations

import importlib.util
import json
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
    for entry in SPEC_LIST:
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


def test_items_start_records_the_base_and_the_checker_paths_an_item_changed_are_named(tmp_path):
    repo = make_repo(tmp_path)
    head = git(repo, "rev-parse", "HEAD")
    base = started(repo)
    assert base == head
    write(repo, {"pyproject.toml": PYPROJECT.replace('"a==1"', '"a==2"'), "tools/kb_gen.py": "x = 1\n"})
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


def test_a_gate_file_the_gate_reads_from_the_working_tree_cannot_be_judged_at_the_base(tmp_path):
    repo = make_repo(tmp_path, {"tools/gate_reach.py": "# reach\n"})
    base = started(repo)
    write(repo, {"tools/gate_reach.py": "# the item's reach\n"})
    commit(repo, "the reach plugin changed")
    check_record(repo)
    copy = {p: bj.checker_ids(repo, base).get(p) for p in bj.GATE_COPY}
    gate_record(repo, git(repo, "rev-parse", "HEAD^{tree}"), judge={"base": base, "copy": copy})
    with pytest.raises(items.ItemsError, match="the gate reads it from the working tree, so this tool cannot run it at the base yet"):
        pass_item(repo)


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
    repo = make_repo(tmp_path, {"tools/item_check.py": FAKE_ITEM_CHECK})
    base = started(repo)
    write(repo, {".claude/agents/hamilton.md": "the item's\n"})
    commit(repo, "the agent file changed")
    projects = tmp_path / "projects"
    run_dir = projects / "proj" / "sess-1" / "subagents" / "workflows" / "wf_abc"
    run_dir.mkdir(parents=True)
    with pytest.raises(bj.JudgeError, match="none stands"):
        bj.record_check(repo, "I1", "wf_abc", "xhigh", projects)
    bj.hold(repo, "I1", base, "check", [".claude/agents/hamilton.md"])
    later = datetime.now(timezone.utc) + timedelta(minutes=1)
    (run_dir / "agent-a1.jsonl").write_text(json.dumps({"timestamp": iso(later)}) + "\n")
    (projects / "proj" / "sess-1.jsonl").write_text(json.dumps({"timestamp": iso(later - timedelta(hours=1))}) + "\n")
    assert bj.record_check(repo, "I1", "wf_abc", "xhigh", projects) == 0
    bj.release(repo)
    stamp = json.loads((repo / ".gate" / "review" / "I1-check.json").read_text())["judge"]
    assert stamp["held"] == {".claude/agents/hamilton.md": blob(repo, base, ".claude/agents/hamilton.md")}
    assert stamp["session"] == "sess-1" and stamp["run_started"] == iso(later)
    gate_record(repo, git(repo, "rev-parse", "HEAD^{tree}"))
    assert pass_item(repo)[0].startswith("I1 passed")


def test_a_changed_items_py_or_mutation_tool_is_judged_by_the_base_copy(tmp_path):
    repo = make_repo(tmp_path, {"tools/items.py": "# the base's\n", "tools/mutate_lines.py": FAKE_TOOL.format(who="base")})
    base = started(repo)
    write(repo, {"tools/items.py": "# the item's\n", "tools/mutate_lines.py": FAKE_TOOL.format(who="head")})
    commit(repo, "items.py and the mutation tool changed")
    j = bj.judgement(repo, "I1", item_of(repo))
    assert j.base == base and j.changed == ("tools/items.py", "tools/mutate_lines.py")
    running = tmp_path / "items.py"
    running.write_text("# the item's\n")
    assert "its pass is judged by tools/items.py as it stood at the base" in bj.self_refusal(repo, "I1", j, running)
    running.write_text("# the base's\n")
    assert bj.self_refusal(repo, "I1", j, running) is None
    assert "no mutation step of the item ran it at the base" in bj.runs_refusal(repo, "I1", j)
    assert bj.run_tool(repo, "I1", "mutate_lines", ["--item", "I1"]) == 0
    assert (repo / "ran.txt").read_text().startswith("base --item I1 ")  # the base copy's tool, on this working tree
    assert bj.runs_refusal(repo, "I1", j) is None
