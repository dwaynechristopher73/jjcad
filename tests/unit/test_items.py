"""The item list, the progress log and the decision queue (chunk 6 item B8): ``tools/items.py``."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import stat
import sys
from datetime import datetime, timezone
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
SEQUENTIAL = ("PASS, no findings", "PASS")  # decision 535 (item M-R13): a pass names its check; these tests use the sequential trial's
TREE = "ab" * 20
HEAD = "cd" * 20


def make_repo(tmp_path: Path, ids=("I1", "I2", "I3", "I4", "I5", "I6", "I7")) -> Path:
    data = {"schema": 1, "items": [{"id": i, "chunk": "c6", "title": f"item {i}", "spec": "docs/specs/c6.md", "status": "todo"} for i in ids], "findings": []}
    (tmp_path / "docs" / "progress").mkdir(parents=True)
    (tmp_path / "docs" / "progress" / "items.json").write_text(json.dumps(data), encoding="utf-8")
    return tmp_path


def fake_git(commits=("1111111aaaa", "2222222bbbb", "3333333cccc"), runs=None):
    """A runner answering git rev-parse for the given commits and HEAD's tree, and gh run list from ``runs``."""
    def runner(command):
        if command[:2] == ["git", "rev-parse"]:
            target = command[-1]
            if target == "HEAD^{tree}":
                return 0, TREE + "\n"
            sha = target.split("^")[0]
            for c in commits:
                if c.startswith(sha) or sha.startswith(c[:7]):
                    return 0, (c + "0" * 40)[:40] + "\n"
            return 1, ""
        if command[:3] == ["gh", "run", "list"]:
            return 0, json.dumps((runs or {}).get(command[4][:7], []))
        raise AssertionError(command)
    return runner


def full_record(repo: Path, count=100, seconds=12.5, counts=None) -> None:
    path = repo / ".gate" / "records" / f"{TREE}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    entry = {"level": "full", "head": HEAD, "tree": TREE, "count": count, "seconds": seconds, "date": "2026-10-29T12:00:00"}
    if counts is not None:
        entry["counts"] = counts  # what the full level measured (tools/gate_counts.py, item M-R11)
    path.write_text(json.dumps({"tree": TREE, "levels": {"full": entry}}), encoding="utf-8")


def status_of(repo: Path, item_id: str) -> dict:
    return next(i for i in json.loads((repo / items.ITEMS).read_text(encoding="utf-8"))["items"] if i["id"] == item_id)


def set_status(repo: Path, item_id: str, status: str) -> None:
    path = repo / items.ITEMS
    data = json.loads(path.read_text(encoding="utf-8"))
    for item in data["items"]:
        if item["id"] == item_id:
            item["status"] = status
    path.write_text(json.dumps(data), encoding="utf-8")


def test_start_refuses_a_sixth_item_in_one_session_but_not_a_fix_or_the_next_session(tmp_path):
    repo = make_repo(tmp_path)
    for n in range(1, 6):
        items.cmd_start(repo, f"I{n}", "B")
        set_status(repo, f"I{n}", "passed")
    with pytest.raises(items.ItemsError, match="a sixth waits for the next session"):
        items.cmd_start(repo, "I6", "B")
    assert status_of(repo, "I6")["status"] == "todo"
    items.cmd_start(repo, "I3", "B")  # a fix of an item this session started is not a sixth item
    set_status(repo, "I3", "passed")
    assert "in session C" in items.cmd_start(repo, "I6", "C")[0]


def test_start_on_an_item_in_progress_records_the_session_that_continues_it(tmp_path):
    # M16 (session PP19, the planner chat's note): a session that only continued an item left no name in items.json, so
    # tools/make_prompt.py named the next session after the last one that started an item (PP18's prompt named PP18)
    repo = make_repo(tmp_path)
    items.cmd_start(repo, "I1", "PP17")
    out = items.cmd_start(repo, "I1", "PP18")
    assert "I1 continued in session PP18" in out[0], out
    item = status_of(repo, "I1")
    assert item["status"] == "in-progress" and item["sessions"] == ["PP17", "PP18"]
    assert "start I1: continued in session PP18" in (repo / items.LOG).read_text(encoding="utf-8")
    items.cmd_start(repo, "I1", "PP18")  # the same session again: its name once
    assert status_of(repo, "I1")["sessions"] == ["PP17", "PP18"]
    spec = importlib.util.spec_from_file_location("make_prompt_for_items", ROOT / "tools" / "make_prompt.py")
    make_prompt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make_prompt)
    data = json.loads((repo / items.ITEMS).read_text(encoding="utf-8"))
    assert make_prompt.next_session(data["items"]) == "PP19"


def test_start_refuses_a_second_item_in_progress(tmp_path):
    repo = make_repo(tmp_path)
    items.cmd_start(repo, "I1", "B")
    with pytest.raises(items.ItemsError, match="I1 is in progress: one item at a time"):
        items.cmd_start(repo, "I2", "B")


def test_pass_records_the_commits_the_full_gate_and_the_reviewer_and_logs_it(tmp_path):
    repo = make_repo(tmp_path)
    full_record(repo, 1576, 423.44)
    items.cmd_start(repo, "I1", "B")
    out = items.cmd_pass(repo, "I1", ["1111111", "2222222"], "no findings", None, sequential=SEQUENTIAL, runner=fake_git())
    item = status_of(repo, "I1")
    assert item["status"] == "passed" and item["commits"] == ["1111111", "2222222"]
    assert item["gate"]["full"] == {"count": 1576, "seconds": 423.44, "head": HEAD[:7], "date": "2026-10-29T12:00:00"}
    assert item["reviewer"] == "no findings" and item["sessions"] == ["B"]
    log = (repo / items.LOG).read_text(encoding="utf-8")
    assert "start I1: started in session B" in log
    assert "pass I1: 1111111, 2222222; full 1576 passed in 423.44 s" in log and "reviewer: no findings" in log
    assert out == ["I1 passed: 1111111, 2222222; full 1576 passed in 423.44 s", items.pass_words("I1")]
    assert "'item pass I1' in its subject" in out[1]  # decision 572 (item M-R31): the words that run the ui job


def test_pass_writes_the_full_gates_counts_into_the_rising_counts_where_they_rose_and_never_lowers_one(tmp_path):
    # item M-R11: a rise is written by the tool at the item's pass, never by hand
    repo = make_repo(tmp_path)
    full_record(repo, 30, 9.5, counts={"unit": 12, "golden": 3, "regen": 2, "ui": 7, "test_goldens": 4, "handson_goldens": 5})
    counts = repo / "tests" / "rising_counts.txt"
    counts.parent.mkdir(parents=True)
    counts.write_bytes(b"# the counts\r\nunit 10\r\ngolden 3\r\nregen 2\r\nui 9\r\ntest_goldens 4\r\nhandson_goldens 5\r\n\r\n# Lowerings\r\n")
    items.cmd_start(repo, "I1", "B")
    out = items.cmd_pass(repo, "I1", ["1111111"], "no findings", None, sequential=SEQUENTIAL, runner=fake_git())
    assert out[1:] == [items.pass_words("I1"), "the counts that only rise, written in tests/rising_counts.txt: unit 10 to 12"], out
    assert counts.read_bytes() == b"# the counts\r\nunit 12\r\ngolden 3\r\nregen 2\r\nui 9\r\ntest_goldens 4\r\nhandson_goldens 5\r\n\r\n# Lowerings\r\n"
    assert "counts" not in status_of(repo, "I1")["gate"], "the counts were copied into items.json"


def test_a_counts_file_that_cannot_be_written_leaves_the_item_in_progress(tmp_path):
    # the M-R11 review's round 2, major 3: the rise is written before the pass is saved
    repo = make_repo(tmp_path)
    full_record(repo, 30, 9.5, counts={"unit": 12})
    counts = repo / "tests" / "rising_counts.txt"
    counts.parent.mkdir(parents=True)
    counts.write_text("unit 10\n", encoding="utf-8")
    items.cmd_start(repo, "I1", "B")
    os.chmod(counts, stat.S_IREAD)
    try:
        with pytest.raises(items.ItemsError, match="could not be written"):
            items.cmd_pass(repo, "I1", ["1111111"], "no findings", None, sequential=SEQUENTIAL, runner=fake_git())
    finally:
        os.chmod(counts, stat.S_IREAD | stat.S_IWRITE)
    assert status_of(repo, "I1")["status"] == "in-progress"
    assert counts.read_text(encoding="utf-8") == "unit 10\n"


def test_pass_refuses_an_item_with_no_full_gate_record_of_heads_tree(tmp_path):
    repo = make_repo(tmp_path)
    items.cmd_start(repo, "I1", "B")
    with pytest.raises(items.ItemsError, match="has no `gate.py full` record"):
        items.cmd_pass(repo, "I1", ["1111111"], "no findings", None, sequential=SEQUENTIAL, runner=fake_git())
    assert status_of(repo, "I1")["status"] == "in-progress"


def test_a_fix_after_a_pass_counts_as_rework(tmp_path):
    repo = make_repo(tmp_path)
    full_record(repo)
    items.cmd_start(repo, "I1", "B")
    items.cmd_pass(repo, "I1", ["1111111"], "no findings", None, sequential=SEQUENTIAL, runner=fake_git())
    assert "reopened for a fix" in items.cmd_start(repo, "I1", "B")[0]
    items.cmd_pass(repo, "I1", ["2222222"], "the fix reviewed", None, sequential=SEQUENTIAL, runner=fake_git())
    item = status_of(repo, "I1")
    assert item["commits"] == ["1111111"] and item["rework"] == ["2222222"]
    metrics = items.cmd_metrics(repo, offline=True)
    assert "rework: 1 fix commit(s) for an item already passed of 2 item commits (50 %; target under 20 %)" in metrics


def test_block_queues_the_question_with_the_recommendation_first_and_refuses_a_fourth(tmp_path):
    repo = make_repo(tmp_path)
    for n in (1, 2, 3):
        items.cmd_block(repo, f"I{n}", f"which way for I{n}?", ["keep it", "drop it"])
    rows = items.queue_rows(repo)
    assert [r["id"] for r in rows] == ["Q1", "Q2", "Q3"]
    assert rows[0]["item"] == "I1" and rows[0]["options"] == "(1) keep it (recommended); (2) drop it" and rows[0]["answered"] == ""
    assert status_of(repo, "I2")["blocked_by"] == ["Q2"]
    with pytest.raises(items.ItemsError, match="three items are blocked already"):
        items.cmd_block(repo, "I4", "and this?", ["yes"])
    assert len(items.queue_rows(repo)) == 3


def test_the_queue_s_header_states_decision_139_s_threshold(tmp_path):
    """Chunk 6 item M-D: the queue's header, in the repository's file and in the one ``write_queue`` writes for a new
    repository, says only decision 101's stop list and a product-facing question reach Dwayne (decision 139); a
    reviewer leftover is the builder's S-entry, never a row."""
    repo = make_repo(tmp_path)
    items.write_queue(repo, [])
    written = (repo / "docs" / "decisions" / "queue.md").read_text(encoding="utf-8")
    committed = (ROOT / "docs" / "decisions" / "queue.md").read_text(encoding="utf-8")
    for name, text in (("the new file", written), ("docs/decisions/queue.md", committed)):
        header = text.split("| ID |")[0]
        for words in ("decision 139", "product-facing", "S-entry", "stop list"):
            assert words in header, f"{name}'s header lacks {words!r}"
        assert "reviewer leftover" in header, f"{name}'s header does not say a reviewer leftover is not a row"


def test_a_second_question_on_a_blocked_item_keeps_the_first_and_the_item_keeps_every_question_it_raised(tmp_path):
    """B9's second review, finding 6: B9 was blocked on Q2, then on Q3, and its entry named Q3 alone."""
    repo = make_repo(tmp_path)
    items.cmd_block(repo, "I1", "the scope?", ["as built", "wider"])
    items.cmd_block(repo, "I1", "and the rule?", ["later", "never"])
    item = status_of(repo, "I1")
    assert item["blocked_by"] == ["Q1", "Q2"] and item["questions"] == ["Q1", "Q2"]
    items.cmd_start(repo, "I1", "B")
    items.cmd_block(repo, "I1", "a third, after the item was started again?", ["yes"])
    item = status_of(repo, "I1")
    assert item["blocked_by"] == ["Q3"] and item["questions"] == ["Q1", "Q2", "Q3"]


def test_an_answer_gives_the_dwayne_minutes(tmp_path):
    repo = make_repo(tmp_path)
    full_record(repo)
    items.cmd_block(repo, "I1", "which way?", ["keep it", "drop it"])
    rows = items.queue_rows(repo)
    rows[0]["asked"] = "2026-10-29 09:00"
    items.write_queue(repo, rows)
    items.cmd_answer(repo, "Q1", "116", "2026-10-29 09:12")
    assert items.queue_rows(repo)[0]["decision"] == "116"
    items.cmd_start(repo, "I1", "B")
    items.cmd_pass(repo, "I1", ["1111111"], "no findings", None, sequential=SEQUENTIAL, runner=fake_git())
    assert "Dwayne-minutes per item: 12.0 (1 answered question(s), 12 min from asked to answered; target under 10)" in items.cmd_metrics(repo, offline=True)


def test_every_gate_run_reaches_the_log_once_with_its_level_and_minutes(tmp_path):
    repo = make_repo(tmp_path)
    runs = repo / items.RUNS
    runs.parent.mkdir(parents=True)
    entries = [
        {"run": "20261029-100000-11", "level": "quick", "asked": "quick", "ok": True, "count": 81, "seconds": 27.38, "minutes": 1.2, "end": "2026-10-29 10:01"},
        {"run": "20261029-101000-12", "level": "full", "asked": "quick", "ok": False, "count": 0, "seconds": 0, "minutes": 7.4, "end": "2026-10-29 10:18", "note": "1 failed"},
    ]
    runs.write_text("".join(json.dumps(e) + "\n" for e in entries), encoding="utf-8")
    items.cmd_start(repo, "I1", "B")
    assert items.cmd_sync(repo) == ["0 gate run(s) appended to docs/progress/log.md"]
    log = (repo / items.LOG).read_text(encoding="utf-8").splitlines()
    assert "- 2026-10-29 10:01 gate quick: passed, 81 passed in 27.38 s, 1.2 min (run 20261029-100000-11)" in log
    assert "- 2026-10-29 10:18 gate full for quick: failed, 1 failed, 7.4 min (run 20261029-101000-12)" in log
    assert sum("gate " in line for line in log) == 2
    metrics = items.cmd_metrics(repo, offline=True)
    assert "gate full: 1 run(s), mean 7.4 min, longest 7.4 min" in metrics
    assert "gate quick: 1 run(s), mean 1.2 min, longest 1.2 min" in metrics


def test_quick_over_five_minutes_on_average_is_flagged(tmp_path):
    repo = make_repo(tmp_path)
    runs = repo / items.RUNS
    runs.parent.mkdir(parents=True)
    runs.write_text("".join(json.dumps({"run": f"r{n}", "level": "quick", "ok": True, "count": 5, "seconds": 1, "minutes": m, "end": "2026-10-29 10:00"}) + "\n" for n, m in enumerate((4.0, 6.5))), encoding="utf-8")
    line = next(x for x in items.cmd_metrics(repo, offline=True) if x.startswith("gate quick"))
    assert line == "gate quick: 2 run(s), mean 5.2 min, longest 6.5 min: over decision 113's 5 minutes on average, so the planner chat reopens test selection"


def test_a_gate_run_s_idle_input_wait_is_logged_apart_and_left_out_of_decision_113_s_mean(tmp_path):
    """M-J's review, major 3: since decision 261 a quick gate that reaches a UI test waits for idle input first, up to 5
    minutes after the last input; its minutes count from the gate's start, so the wait alone could raise decision 113's
    flag on test selection. The log line carries the minutes waited, read back from the log, and the mean leaves them
    out."""
    repo = make_repo(tmp_path)
    runs = repo / items.RUNS
    runs.parent.mkdir(parents=True)
    entries = [
        {"run": "r1", "level": "quick", "asked": "quick", "ok": True, "count": 302, "seconds": 116.56, "minutes": 7.2, "waited": 5.0, "end": "2026-11-09 10:00"},
        {"run": "r2", "level": "quick", "asked": "quick", "ok": True, "count": 13, "seconds": 9.0, "minutes": 0.3, "end": "2026-11-09 10:05"},
    ]
    runs.write_text("".join(json.dumps(e) + "\n" for e in entries), encoding="utf-8")
    items.cmd_start(repo, "I1", "B")
    log = (repo / items.LOG).read_text(encoding="utf-8").splitlines()
    assert "- 2026-11-09 10:00 gate quick: passed, 302 passed in 116.56 s, 7.2 min (5.0 min of it the idle-input wait) (run r1)" in log
    assert "- 2026-11-09 10:05 gate quick: passed, 13 passed in 9.0 s, 0.3 min (run r2)" in log
    runs.write_text("", encoding="utf-8")  # the log alone now holds them: the wait is read back from its line
    line = next(x for x in items.cmd_metrics(repo, offline=True) if x.startswith("gate quick"))
    assert line == "gate quick: 2 run(s), mean 1.2 min, longest 2.2 min (the idle-input wait left out)", line


def test_a_gate_runs_held_minutes_are_logged_apart_and_left_out_of_decision_113_s_mean(tmp_path):
    """Item M-R27 (c), decisions 556 (c) and 559 (d): a hold is Dwayne at the PC, not the gate's work, so ``held`` is left out
    as ``waited`` is; a run logged before the log line carried it has its holds read from runs.jsonl."""
    repo = make_repo(tmp_path)
    runs = repo / items.RUNS
    runs.parent.mkdir(parents=True)
    entry = {"level": "full", "asked": "full", "ok": True, "count": 5, "seconds": 60.0}
    old = {**entry, "run": "r0", "minutes": 463.3, "waited": 0.0, "held": 424.2, "end": "2026-12-08 03:39"}
    new = [{**entry, "run": "r1", "minutes": 70.0, "waited": 5.0, "held": 25.5, "end": "2026-12-09 10:00"}, {**entry, "run": "r2", "minutes": 50.0, "held": 10.5, "end": "2026-12-09 11:00"}]
    (repo / items.LOG).write_text(items.LOG_HEAD + "- 2026-12-08 03:39 gate full: passed, 5 passed in 60.0 s, 463.3 min (run r0)\n", encoding="utf-8")
    runs.write_text("".join(json.dumps(e) + "\n" for e in (old, *new)), encoding="utf-8")
    items.cmd_start(repo, "I1", "B")
    log = (repo / items.LOG).read_text(encoding="utf-8").splitlines()
    assert "- 2026-12-09 10:00 gate full: passed, 5 passed in 60.0 s, 70.0 min (5.0 min of it the idle-input wait, 25.5 min of it its tests' holds) (run r1)" in log, log
    assert "- 2026-12-09 11:00 gate full: passed, 5 passed in 60.0 s, 50.0 min (10.5 min of it its tests' holds) (run r2)" in log, log
    runs.write_text(json.dumps(old) + "\n", encoding="utf-8")  # the log alone now holds r1 and r2: read back from their lines
    line = next(x for x in items.cmd_metrics(repo, offline=True) if x.startswith("gate full"))
    assert line == "gate full: 3 run(s), mean 39.4 min, longest 39.5 min (the idle-input wait and the tests' holds left out)", line


def test_a_pass_writes_the_items_tokens_and_allowance_into_the_log(tmp_path, monkeypatch, capsys):
    """Item M-R27 (b): the pass command writes the item's row as ``usage_report.py --by-item`` reads this session's transcript
    (named by CLAUDE_CODE_SESSION_ID) with the allowance it was given; where the tokens cannot be read it says why, and the
    pass stands; a refused pass writes no row."""
    repo = make_repo(tmp_path / "repo")
    session = "0f0f0f0f-0000-4000-8000-000000000006"
    items.cmd_start(repo, "I1", "B")
    usage = {"input_tokens": 10, "cache_read_input_tokens": 85, "cache_creation_input_tokens": 5, "output_tokens": 7}
    request = {"type": "assistant", "timestamp": datetime.now(timezone.utc).isoformat(), "requestId": "r", "effort": "xhigh", "message": {"id": "m", "model": "claude-opus-5-5", "usage": usage}}
    transcript = tmp_path / "home" / ".claude" / "projects" / "C--x-Documents-jjcad" / f"{session}.jsonl"
    transcript.parent.mkdir(parents=True)
    transcript.write_text((json.dumps(request) + "\n") * 2, encoding="utf-8")
    for name in ("USERPROFILE", "HOME"):
        monkeypatch.setenv(name, str(tmp_path / "home"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", session)
    monkeypatch.setattr(items, "cmd_pass", lambda *args, **more: ["I1 passed"])  # the pass itself: the tests above and below
    command = ["pass", "I1", "--commit", "1111111", "--reviewer", "PASS"]

    def last() -> str:
        return (repo / items.LOG).read_text(encoding="utf-8").splitlines()[-1]

    assert items.main([*command, "--allowance", "51 to 53 percent"], repo) == 0
    figures = "1 request (1 the session's, 0 its subagents'), tokens in 100 (100 the session's, 0 its subagents'), cached re-reads 85, new input 15, output 7"
    row = rf"- [-\d]+ [:\d]+ usage I1: session B \([-\d]+ [:\d]+Z to [:\d]+Z, the last request read\) {re.escape(figures)}; weekly allowance 51 to 53 percent"
    assert re.fullmatch(row, last()), last()
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID")
    assert items.main(command, repo) == 0
    assert " usage I1: not read (no CLAUDE_CODE_SESSION_ID" in last() and "; weekly allowance not given" in last(), last()

    def refused(*args, **more):
        raise items.ItemsError("not yet")

    before = last()
    monkeypatch.setattr(items, "cmd_pass", refused)
    assert items.main(command, repo) == 1 and last() == before
    capsys.readouterr()


def test_the_red_run_rate_is_read_from_each_commits_runs(tmp_path):
    repo = make_repo(tmp_path)
    full_record(repo)
    runs = {"1111111": [{"number": 370, "databaseId": 40870000001, "status": "completed", "conclusion": "success", "attempt": 1}],
            "2222222": [{"number": 371, "databaseId": 40870000002, "status": "completed", "conclusion": "failure", "attempt": 1}]}
    runner = fake_git(runs=runs)
    items.cmd_start(repo, "I1", "B")
    items.cmd_pass(repo, "I1", ["1111111", "2222222"], "no findings", None, sequential=SEQUENTIAL, runner=runner)
    line = next(x for x in items.cmd_metrics(repo, runner=runner) if x.startswith("red runs"))
    assert line == "red runs: 1 of 2 completed runs on the items' commits (50 %; target under 10 %): run 371 (40870000002)"


def test_nothing_is_written_while_a_gate_run_holds_the_run_lock(tmp_path):
    repo = make_repo(tmp_path)
    lock = repo / items.RUN_LOCK
    lock.parent.mkdir(parents=True)
    lock.write_text(json.dumps({"pid": os.getpid(), "level": "full", "start": "2026-10-29T10:00:00"}), encoding="utf-8")
    with pytest.raises(items.ItemsError, match=r"a gate run \(full, pid \d+\) is reading the worktree"):
        items.cmd_start(repo, "I1", "B")
    assert status_of(repo, "I1")["status"] == "todo"
    assert not (repo / items.LOG).exists()


def test_method_appends_an_m_entry_with_the_date_the_session_and_the_commit_and_refuses_one_missing_a_part(tmp_path):
    repo = make_repo(tmp_path)
    set_status(repo, "I1", "in-progress")
    decisions = repo / "docs" / "status" / "c6-decisions.md"
    decisions.parent.mkdir(parents=True)
    decisions.write_text("# c6 decisions\n\n#### Session-settled entries\n\n- **S1:** a point.\n\n" + items.M_HEADING + "\n\n" + items.M_PREAMBLE + "\n\n- **M1 (session C5, T4): the untracked-file check.** Before: a. After: b. Evidence: c. Risk: d. Commit `db73e28`.\n", encoding="utf-8")
    text = "the reviewer at one round. Before: three rounds per item (decision 117). After: one round, a second only on a blocker's fix. Evidence: T3's nine review passes. Risk: a missed major; the guard that still covers it: the full gate and the hands-on check."
    out = items.cmd_method(repo, text, "M1", "1111111", None, runner=fake_git())
    assert out == ["M2 appended to docs/status/c6-decisions.md (session M1, commit 1111111)"]
    lines = decisions.read_text(encoding="utf-8").splitlines()
    assert lines[-1].startswith(f"- **M2 (session M1, {items.now()[:10]}):** the reviewer at one round. Before: three rounds") and lines[-1].endswith("the full gate and the hands-on check. Commit: `1111111`.")
    assert lines.index(lines[-1]) == len(lines) - 1 and lines[-2].startswith("- **M1 ")
    (line,) = [x for x in (repo / items.LOG).read_text(encoding="utf-8").splitlines() if " method M2 " in x]
    assert "(session M1, 1111111): the reviewer at one round." in line
    with pytest.raises(items.ItemsError, match="missing Risk:"):
        items.cmd_method(repo, "Before: a. After: b. Evidence: c.", "M1", "1111111", None, runner=fake_git())
    with pytest.raises(items.ItemsError, match="is not a commit here"):
        items.cmd_method(repo, text, "M1", "9999999", None, runner=fake_git())
    # a decisions file without the heading gets it, and --chunk picks the file
    other = repo / "docs" / "status" / "c7-decisions.md"
    other.write_text("# c7 decisions\n\n- **S1:** a point.\n", encoding="utf-8")
    assert items.cmd_method(repo, text, "M2", "2222222", "c7", runner=fake_git()) == ["M1 appended to docs/status/c7-decisions.md (session M2, commit 2222222)"]
    assert other.read_text(encoding="utf-8").splitlines()[-4:-1] == [items.M_HEADING, "", items.M_PREAMBLE]
    # the entry lands at the end of the Method changes section, not of the file, when a later section follows
    decisions.write_text(decisions.read_text(encoding="utf-8") + "\n#### Session-settled entries of the next session\n\n- **S2:** later.\n", encoding="utf-8")
    items.cmd_method(repo, text, "M3", "3333333", None, runner=fake_git())
    lines = decisions.read_text(encoding="utf-8").splitlines()
    m3 = next(i for i, line in enumerate(lines) if line.startswith("- **M3 "))
    assert lines[m3 - 1].startswith("- **M2 ") and lines[m3 + 1] == "" and lines[m3 + 2] == "#### Session-settled entries of the next session" and lines[-1] == "- **S2:** later."


def test_the_committed_item_list_holds_session_as_items_as_passed():
    data = json.loads((ROOT / items.ITEMS).read_text(encoding="utf-8"))
    keys = {"id", "chunk", "title", "spec", "status"}
    assert all(keys <= set(item) and item["status"] in items.STATUSES for item in data["items"])
    by_id = {item["id"]: item for item in data["items"]}
    for item_id in ("B1", "B5", "B2", "B3", "B6"):
        assert by_id[item_id]["status"] == "passed" and by_id[item_id]["sessions"] == ["A"] and by_id[item_id]["commits"]
    assert by_id["B1"]["rework"] == ["6bdecd3"]
    assert len({item["id"] for item in data["items"]}) == len(data["items"])


def test_list_shows_each_items_route_and_a_raised_level(tmp_path):
    """Item M-R1 (decision 318): each item's route, B for an entry with none, and a route F item's raised level."""
    repo = make_repo(tmp_path, ids=("I1", "I2", "I3"))
    path = repo / items.ITEMS
    data = json.loads(path.read_text(encoding="utf-8"))
    data["items"][1]["route"] = "F"
    data["items"][2].update(route="F", effort="xhigh", effort_reason="a second blocker on the item")
    path.write_text(json.dumps(data), encoding="utf-8")
    lines = items.cmd_list(repo)
    assert [line.split()[2:4] for line in lines] == [["route", "B"], ["route", "F"], ["route", "F"]]
    assert "route F at xhigh session" in lines[2] and "route F session" in lines[1] and "route B session" in lines[0]


def test_the_committed_open_items_carry_their_route_as_their_spec_headings_do():
    """Item M-R1 (decisions 316 and 318): every open item names its route in items.json, its SPEC heading names the
    same, and a raised level is a route F item's with its reason."""
    sys.path.insert(0, str(ROOT / "tools"))
    import routes  # noqa: PLC0415 - tools/ is not a package

    assert items.ROUTE_DEFAULT == routes.DEFAULT, "items.py keeps the default route's letter of its own (S46 (a)); it is routes.py's"
    data = json.loads((ROOT / items.ITEMS).read_text(encoding="utf-8"))
    open_items = [item for item in data["items"] if item["status"] != "passed"]
    assert open_items and all(item.get("route") in routes.ROUTES for item in open_items), [i["id"] for i in open_items if i.get("route") not in routes.ROUTES]
    for item in open_items:
        spec = (ROOT / item["spec"].split("#")[0]).read_text(encoding="utf-8")
        assert routes.spec_route(spec, item["id"]) == item["route"], f"{item['id']}: route {item['route']} in items.json, {routes.spec_route(spec, item['id'])} in its SPEC heading"
        routes.item_effort(item)  # raises on a level decision 318 does not allow


def test_a_digest_run_on_an_items_commit_is_not_one_of_its_runs(tmp_path):
    """Decision 235 (item M-I): gh lists a commit's digest run beside its tests run unless asked for the tests workflow."""
    repo = make_repo(tmp_path)
    full_record(repo)
    tests_run = {"number": 370, "databaseId": 40870000001, "status": "completed", "conclusion": "success", "attempt": 1}
    digest_run = {"number": 372, "databaseId": 40870000003, "status": "completed", "conclusion": "failure", "attempt": 1}
    plain = fake_git()

    def runner(command):
        if command[:3] == ["gh", "run", "list"]:
            asked = command[command.index("--workflow") + 1] if "--workflow" in command else None
            return 0, json.dumps([tests_run] if asked == "tests.yml" else [digest_run, tests_run])
        return plain(command)

    items.cmd_start(repo, "I1", "B")
    items.cmd_pass(repo, "I1", ["1111111"], "no findings", None, sequential=SEQUENTIAL, runner=runner)
    line = next(x for x in items.cmd_metrics(repo, runner=runner) if x.startswith("red runs"))
    assert line.startswith("red runs: 0 of 1 completed runs"), line
