"""Decision 535 (item M-R13): ``item-check``'s merge (``tools/item_check.py``) and ``items.py pass``'s refusal, on run
records made here as the Workflow tool writes them (``journal.jsonl`` and each agent's ``meta.json``): a verifier never
drops a Hamilton FAIL, a lens that returns nothing is "not checked", the agent cap holds, an effort the record does not
show needs a session at xhigh, and the pass names its check."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import item_check  # noqa: E402


def _items():
    spec = importlib.util.spec_from_file_location("items_tool_check", ROOT / "tools" / "items.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["items_tool_check"] = module
    spec.loader.exec_module(module)
    return module


items = _items()
FAIL = {"severity": "FAIL", "finding": "the refusal path loads the whole sketch", "evidence": "solve.py:700", "fix": "load the piece"}
MAJOR = {"severity": "major", "finding": "a test that cannot fail", "evidence": "test_x.py:10"}


def lens(overall: str, *findings: dict) -> dict:
    return {"overall": overall, "findings": list(findings)}


def a_run(tmp_path: Path, agents: list[tuple[str, str, object]], effort: str | None = "xhigh", run_id: str = "wf_test-1", efforts=None, ran: str = "xhigh") -> Path:
    """A run record: one (type, label, result) per agent, in the journal's order; ``efforts`` a recorded effort by label;
    ``ran`` the effort the transcripts' requests show. Each agent made one request (100 tokens in, 5 out), written in two
    lines as Claude Code writes it, each with the request's usage, the output whole in the last."""
    run = tmp_path / "projects" / "proj" / "sess" / "subagents" / "workflows" / run_id
    run.mkdir(parents=True)
    lines = [{"type": "launched"}]
    for n, (kind, label, result) in enumerate(agents):
        agent_id = f"a{n:03d}"
        lines.append({"type": "started", "key": f"v2:{label}", "agentId": agent_id, "label": label, "phase": "Verify" if kind == "verifier" else "Lenses"})
        if result is not None:
            lines.append({"type": "result", "key": f"v2:{label}", "agentId": agent_id, "result": result})
        recorded_effort = (efforts or {}).get(label, effort)
        meta = {"agentType": kind, "model": "claude-opus-5-5", **({"effort": recorded_effort} if recorded_effort else {})}
        (run / f"agent-{agent_id}.meta.json").write_text(json.dumps(meta), encoding="utf-8")
        request = [
            {
                "type": "assistant",
                "requestId": f"req-{agent_id}",
                "effort": ran,
                "message": {"id": f"msg-{agent_id}", "model": "claude-opus-5-5", "usage": {"input_tokens": 10, "cache_read_input_tokens": 90, "output_tokens": out}},
            }
            for out in (2, 5)
        ]
        (run / f"agent-{agent_id}.jsonl").write_text("\n".join(json.dumps(line) for line in request) + "\n", encoding="utf-8")
    (run / "journal.jsonl").write_text("\n".join(json.dumps(line) for line in lines) + "\n", encoding="utf-8")
    return run


def recorded(tmp_path: Path, agents, session_effort: str = "xhigh", effort: str | None = "xhigh", efforts=None) -> dict:
    run = a_run(tmp_path, agents, effort, efforts=efforts)
    found = item_check.find_run("wf_test-1", tmp_path / "projects")
    assert found == run
    record = item_check.merge("T1", item_check.read_run(found), "wf_test-1", session_effort)
    item_check.write(tmp_path, record)
    return record


def a_repo_with_t1_in_progress(tmp_path: Path) -> Path:
    data = {"schema": 1, "items": [{"id": "T1", "chunk": "c6", "title": "t", "spec": "docs/specs/c6.md", "status": "in-progress"}], "findings": []}
    (tmp_path / "docs" / "progress").mkdir(parents=True)
    (tmp_path / "docs" / "progress" / "items.json").write_text(json.dumps(data), encoding="utf-8")
    (tmp_path / "docs" / "status").mkdir(parents=True)
    (tmp_path / "docs" / "status" / "c6-decisions.md").write_text("# Decisions\n\n999. A decision the tests resolve a FAIL by.\n", encoding="utf-8")
    return tmp_path


def test_a_hamilton_fail_its_verifier_disproves_still_stands_and_the_pass_is_refused(tmp_path):
    repo = a_repo_with_t1_in_progress(tmp_path)
    record = recorded(
        repo,
        [
            ("reviewer", "reviewer T1", lens("PASS")),
            ("hamilton", "hamilton T1", lens("FAIL", FAIL)),
            ("verifier", "verify hamilton 0", {"verdict": "dropped", "reason": "solve.py:700 loads only the piece"}),
        ],
    )
    (row,) = record["rows"]
    assert (row["lens"], row["severity"], row["dropped"], row["disproof"]) == ("hamilton", "FAIL", False, "solve.py:700 loads only the piece"), row
    assert "the FAIL stands" in "\n".join(item_check.table(record))
    with pytest.raises(items.ItemsError, match="Mr. Hamilton's FAIL"):
        items.cmd_pass(repo, "T1", ["1111111"], "PASS", None)
    item_check.resolve(repo, "T1", 1, decided="decision 999")
    assert item_check.check(repo, "T1") is None


def test_a_reviewer_major_or_a_hamilton_flag_may_be_dropped_and_is_listed_with_its_reason(tmp_path):
    record = recorded(
        tmp_path,
        [
            ("reviewer", "reviewer T1", lens("FLAG", MAJOR)),
            ("hamilton", "hamilton T1", lens("FLAG", {**FAIL, "severity": "FLAG"})),
            ("verifier", "verify reviewer 0", {"verdict": "dropped", "reason": "test_x.py:10 fails on the stub"}),
            ("verifier", "verify hamilton 0", {"verdict": "stands", "reason": "not shown wrong"}),
        ],
    )
    assert [(r["lens"], r["severity"], r["dropped"]) for r in record["rows"]] == [("reviewer", "major", True), ("hamilton", "FLAG", False)]
    assert any(line.startswith("- dropped, row 1 (reviewer major): test_x.py:10") for line in item_check.table(record))
    assert item_check.check(tmp_path, "T1") is None


def test_a_lens_that_returns_nothing_reads_not_checked_and_the_pass_is_refused(tmp_path):
    repo = a_repo_with_t1_in_progress(tmp_path)
    record = recorded(repo, [("reviewer", "reviewer T1", lens("PASS")), ("hamilton", "hamilton T1", None)])
    assert record["lenses"]["hamilton"]["state"].startswith("not checked"), record["lenses"]
    with pytest.raises(items.ItemsError, match="hamilton lens was not checked"):
        items.cmd_pass(repo, "T1", ["1111111"], "PASS", None)


def test_the_agent_cap_holds(tmp_path):
    many = [("verifier", f"verify reviewer {n}", {"verdict": "stands", "reason": "x"}) for n in range(4)]
    agents = [("reviewer", "reviewer T1", lens("FAIL", *([MAJOR] * 4))), ("hamilton", "hamilton T1", lens("PASS")), *many]
    with pytest.raises(item_check.CheckError, match="past item-check's cap of 5"):
        recorded(tmp_path, agents)
    untyped = [("reviewer", "reviewer T1", lens("PASS")), ("workflow-subagent", "hamilton T1", lens("PASS"))]
    with pytest.raises(item_check.CheckError, match="is not"):
        item_check.merge("T1", item_check.read_run(a_run(tmp_path / "b", untyped)), "wf", "xhigh")


def test_an_effort_the_record_does_not_show_needs_a_session_at_xhigh(tmp_path):
    agents = [("reviewer", "reviewer T1", lens("PASS")), ("hamilton", "hamilton T1", lens("PASS"))]
    with pytest.raises(item_check.CheckError, match="keep the sequential trial"):
        recorded(tmp_path, agents, session_effort="high", effort=None)
    record = recorded(tmp_path / "b", agents, session_effort="xhigh", effort=None)
    assert record["lenses"]["reviewer"]["effort"] == "the session's, xhigh"
    assert record["tokens"] == {"input": 200, "output": 10}


def test_the_item_routine_runs_item_check_in_place_of_the_two_lenses_one_after_the_other():
    body = (ROOT / ".claude" / "skills" / "item-done" / "SKILL.md").read_text(encoding="utf-8")
    places = [body.find(words) for words in ("python tools/gate.py full", 'name: "item-check"', "tools/item_check.py record", 'subagent_type: "reviewer"')]
    assert -1 not in places and places == sorted(places), places
    assert '--sequential "<the reviewer\'s verdict>" "<Mr. Hamilton\'s verdict>"' in body
    workflow = (ROOT / ".claude" / "workflows" / "item-check.js").read_text(encoding="utf-8")
    for words in ("const MAX_VERIFIERS = 3", "agentType: 'reviewer'", "agentType: 'hamilton'", "agentType: 'verifier'", "label: `verify ${q.lens} ${q.index}`"):
        assert words in workflow, words
    assert item_check.MAX_VERIFIERS == 3 and item_check.MAX_AGENTS == 5


def test_a_pass_names_its_check_the_record_or_the_sequential_trials_two_verdicts(tmp_path):
    repo = a_repo_with_t1_in_progress(tmp_path)
    with pytest.raises(items.ItemsError, match="no item-check record"):
        items.cmd_pass(repo, "T1", ["1111111"], "PASS", None)
    with pytest.raises(items.ItemsError, match="FAIL neither fixed nor decided"):
        items.cmd_pass(repo, "T1", ["1111111"], "PASS", None, sequential=("PASS", "FAIL: the refusal loads the sketch"))
    assert items.checked(repo, "T1", ("PASS", "FAIL fixed in abcdef1")).startswith("sequential: the reviewer PASS; hamilton FAIL fixed in")


# The reviewer's round 1 on M-R13 (S238): a blocker and majors 2, 3, 4 and 6, each test seen failing first.
LENSES_PASS = [("reviewer", "reviewer T1", lens("PASS")), ("hamilton", "hamilton T1", lens("PASS"))]


def test_a_later_record_carries_an_open_hamilton_fail_forward_until_it_is_resolved(tmp_path):
    repo = a_repo_with_t1_in_progress(tmp_path)
    first = item_check.merge("T1", item_check.read_run(a_run(tmp_path / "r1", [LENSES_PASS[0], ("hamilton", "hamilton T1", lens("FAIL", FAIL))], run_id="wf_1")), "wf_1", "xhigh")
    item_check.record_run(repo, first)
    second = item_check.merge("T1", item_check.read_run(a_run(tmp_path / "r2", LENSES_PASS, run_id="wf_2")), "wf_2", "xhigh")
    kept = item_check.record_run(repo, second)  # decision 323's further round, on the fix alone, sees no FAIL
    carried = [r for r in kept["rows"] if r.get("carried_from") == "wf_1"]
    assert [(r["lens"], r["severity"]) for r in carried] == [("hamilton", "FAIL")], kept["rows"]
    assert "Mr. Hamilton's FAIL" in item_check.check(repo, "T1")
    item_check.resolve(repo, "T1", carried[0]["row"], decided="decision 999")
    third = item_check.record_run(repo, item_check.merge("T1", item_check.read_run(a_run(tmp_path / "r3", LENSES_PASS, run_id="wf_3")), "wf_3", "xhigh"))
    assert item_check.check(repo, "T1") is None and not [r for r in third["rows"] if r.get("carried_from")]


def test_the_sequential_trial_still_refuses_an_open_hamilton_fail_in_the_record(tmp_path):
    repo = a_repo_with_t1_in_progress(tmp_path)
    recorded(repo, [LENSES_PASS[0], ("hamilton", "hamilton T1", lens("FAIL", FAIL))])
    with pytest.raises(items.ItemsError, match="Mr. Hamilton's FAIL"):
        items.checked(repo, "T1", ("PASS", "FLAG"))


def test_a_hamilton_overall_fail_or_a_hamilton_row_past_flag_is_never_dropped(tmp_path):
    record = recorded(tmp_path, [LENSES_PASS[0], ("hamilton", "hamilton T1", lens("FAIL"))])
    assert [(r["lens"], r["severity"]) for r in record["rows"]] == [("hamilton", "FAIL")], record["rows"]
    assert "Mr. Hamilton's FAIL" in item_check.check(tmp_path, "T1")
    stray = {**FAIL, "severity": "blocker"}
    record = recorded(
        tmp_path / "b",
        [LENSES_PASS[0], ("hamilton", "hamilton T1", lens("FLAG", stray)), ("verifier", "verify hamilton 0", {"verdict": "dropped", "reason": "x"})],
    )
    assert record["rows"][0]["dropped"] is False and record["rows"][0]["disproof"] == "x"
    assert "Mr. Hamilton's" in item_check.check(tmp_path / "b", "T1")
    workflow = (ROOT / ".claude" / "workflows" / "item-check.js").read_text(encoding="utf-8")
    assert "const HAMILTON_SEVERITIES = ['FAIL', 'FLAG', 'PASS', 'note', 'not checked']" in workflow
    assert "schema: lensSchema(HAMILTON_SEVERITIES)" in workflow


@pytest.mark.parametrize("verdict", ["Overall: FAIL", "1 FAIL, 2 FLAG", "FAIL: below Fusion (decision 290)", "FLAG; FAIL on row 2"])
def test_a_sequential_fail_anywhere_is_refused_unless_it_says_fixed_in_or_decided_by(tmp_path, verdict):
    with pytest.raises(items.ItemsError, match="FAIL neither fixed nor decided"):
        items.checked(a_repo_with_t1_in_progress(tmp_path), "T1", ("PASS", verdict))


def test_a_docs_only_items_pass_as_the_rules_name_it_takes_the_sequential_path_with_mr_hamiltons_verdict(tmp_path):
    """Item M-R34 (decisions 138, 471 and 598): a docs-only or test-only item has no reviewer round and keeps Mr.
    Hamilton's check; CLAUDE.md's reviewer line and the routine's step 3 name its pass, which the sequential path takes
    as it stands (no new pass path), and which still refuses a Hamilton verdict that names nothing."""
    words = '--sequential "no round: docs only (decision 138)" "<his verdict>"'
    # item-check round 1, row 1: an item whose diff touches a file the lenses read cannot pass by the sequential trial
    # (tools/base_judge.py refuses it, a docs-only one too), so both name the path it has, item-check held at its base
    held = "passes by `item-check` held at its base"
    for text in ((ROOT / "CLAUDE.md").read_text(encoding="utf-8"), (ROOT / ".claude" / "skills" / "item-done" / "SKILL.md").read_text(encoding="utf-8")):
        assert words in text and held in text
    repo = a_repo_with_t1_in_progress(tmp_path)
    passed = items.checked(repo, "T1", ("no round: docs only (decision 138)", "FLAG, no FAIL"))
    assert passed == "sequential: the reviewer no round: docs only (decision 138); hamilton FLAG, no FAIL", passed
    with pytest.raises(items.ItemsError, match="not checked"):
        items.checked(repo, "T1", ("no round: docs only (decision 138)", "not checked: the lens returned nothing"))


@pytest.mark.parametrize("verdict", ["FLAG, no FAIL", "PASS, 0 FAIL", "FAIL fixed in abcdef1", "FAIL decided by decision 541"])
def test_a_sequential_verdict_with_no_open_fail_goes_through(tmp_path, verdict):
    assert items.checked(a_repo_with_t1_in_progress(tmp_path), "T1", ("PASS", verdict)).startswith("sequential:")


def test_the_workflow_caps_its_verifiers_before_they_start():
    workflow = (ROOT / ".claude" / "workflows" / "item-check.js").read_text(encoding="utf-8")
    assert "const picked = asked.slice(0, MAX_VERIFIERS)" in workflow and "picked.map((q, n) =>" in workflow


def test_the_workflow_starts_a_verifier_only_when_its_args_ask_and_a_record_with_none_merges(tmp_path):
    """Item M-R34 (amends decision 535): a verifier starts only when the run's ``args`` carry ``verifyAll: true``; left
    out, none starts. Read from the workflow as the tests above read it: every finding the verifiers are asked about is
    queued behind ``args.verifyAll``, and the args line says so. A run record with no verifier merges with no refusal,
    its rows unverified, and the pass reads it."""
    workflow = (ROOT / ".claude" / "workflows" / "item-check.js").read_text(encoding="utf-8")
    queued = [line for line in workflow.splitlines() if "asked.push(" in line]
    assert queued and all("args.verifyAll &&" in line for line in queued), queued
    assert "verifyAll: <true to start the verifiers; left out, none starts>" in workflow
    record = recorded(tmp_path, [("reviewer", "reviewer T1", lens("FLAG", MAJOR)), ("hamilton", "hamilton T1", lens("FLAG", {**FAIL, "severity": "FLAG"}))])
    assert [(r["lens"], r["severity"], r["verifier"], r["dropped"]) for r in record["rows"]] == [("reviewer", "major", None, False), ("hamilton", "FLAG", None, False)]
    assert record["unverified"] == [1, 2] and record["agents"] == 2
    assert item_check.check(tmp_path, "T1") is None


def test_a_recorded_effort_below_the_lens_files_needs_a_session_at_xhigh(tmp_path):
    with pytest.raises(item_check.CheckError, match="keep the sequential trial"):
        recorded(tmp_path, LENSES_PASS, session_effort="high", effort="high")  # the reviewer's file says xhigh
    # since item M-R19 hamilton's file says xhigh too: a hamilton at the session's high is below its file
    with pytest.raises(item_check.CheckError, match="hamilton T1 at high"):
        recorded(tmp_path / "b", LENSES_PASS, session_effort="high", effort="high", efforts={"reviewer T1": "xhigh"})
    ok = recorded(tmp_path / "c", LENSES_PASS, session_effort="high", effort="high", efforts={"reviewer T1": "xhigh", "hamilton T1": "xhigh"})
    assert ok["lenses"]["reviewer"]["effort"] == "xhigh" and ok["lenses"]["hamilton"]["effort"] == "xhigh"


def test_hamilton_and_a_verifier_at_xhigh_from_a_session_at_medium_are_merged_not_refused(tmp_path):
    """Item M-R19's fourth test: the hamilton and verifier files run at xhigh (``FILE_EFFORT``), so a run record that
    shows them, and the reviewer, at xhigh from a session at medium is merged, where it was refused while their effort
    was the session's."""
    agents = [
        ("reviewer", "reviewer T1", lens("PASS")),
        ("hamilton", "hamilton T1", lens("FLAG", {**FAIL, "severity": "FLAG"})),
        ("verifier", "verify hamilton 0", {"verdict": "stands", "reason": "not shown wrong"}),
    ]
    record = recorded(tmp_path, agents, session_effort="medium", effort="xhigh")
    assert record["lenses"]["hamilton"]["effort"] == "xhigh" and record["lenses"]["reviewer"]["effort"] == "xhigh", record["lenses"]
    (row,) = record["rows"]
    assert row["verifier"]["effort"] == "xhigh", row
    assert item_check.FILE_EFFORT == {"reviewer": "xhigh", "hamilton": "xhigh", "verifier": "xhigh"}


def test_the_record_command_carries_an_open_fail_once_and_names_the_unverified_rows_as_written(tmp_path, capsys):
    """The round 2 notes on M-R13 (S239): the command itself goes through record_run; recording the same run twice carries
    nothing; ``unverified`` names rows as the written table numbers them."""
    repo = a_repo_with_t1_in_progress(tmp_path)
    a_run(tmp_path, [("reviewer", "reviewer T1", lens("FLAG", MAJOR)), ("hamilton", "hamilton T1", lens("FAIL", FAIL))], run_id="wf_1")
    args = ["record", "T1", "--run", "wf_1", "--session-effort", "xhigh", "--projects", str(tmp_path / "projects")]
    assert item_check.main(args, repo=repo) == 0
    assert item_check.main(args, repo=repo) == 0  # the same run again
    rows = item_check.load(repo, "T1")["rows"]
    assert [(r["lens"], r["severity"]) for r in rows] == [("hamilton", "FAIL"), ("reviewer", "major")], rows
    a_run(tmp_path / "b", [("reviewer", "reviewer T1", lens("FLAG", MAJOR)), ("hamilton", "hamilton T1", lens("PASS"))], run_id="wf_2")
    args = ["record", "T1", "--run", "wf_2", "--session-effort", "xhigh", "--projects", str(tmp_path / "b" / "projects")]
    assert item_check.main(args, repo=repo) == 0
    record = item_check.load(repo, "T1")
    by_row = {r["row"]: r for r in record["rows"]}
    assert [by_row[n]["severity"] for n in record["unverified"]] == ["major"], record
    assert "Mr. Hamilton's FAIL" in capsys.readouterr().out


@pytest.mark.parametrize("verdict", ["Overall: fail", "Fail: the refusal loads the sketch"])
def test_a_sequential_fail_in_any_case_is_refused(tmp_path, verdict):
    with pytest.raises(items.ItemsError, match="FAIL neither fixed nor decided"):
        items.checked(a_repo_with_t1_in_progress(tmp_path), "T1", ("PASS", verdict))


# Mr. Hamilton's check of M-R13 (S240): rows 1, 2, 3 and 6, each test seen failing first.
@pytest.mark.parametrize("verdict", ["not checked: the lens returned nothing", "x", "2 FAILs, 1 FLAG", "FAILED on row 3"])
def test_a_sequential_hamilton_verdict_with_no_overall_word_or_a_fail_by_another_ending_is_refused(tmp_path, verdict):
    with pytest.raises(items.ItemsError, match="decision 428's guardrail 4|FAIL neither fixed nor decided"):
        items.checked(a_repo_with_t1_in_progress(tmp_path), "T1", ("PASS", verdict))


def test_a_cut_record_refuses_the_pass_and_a_new_record_rather_than_reading_as_none(tmp_path):
    repo = a_repo_with_t1_in_progress(tmp_path)
    recorded(repo, [LENSES_PASS[0], ("hamilton", "hamilton T1", lens("FAIL", FAIL))])
    path = item_check.check_path(repo, "T1")
    path.write_text(path.read_text(encoding="utf-8")[:200], encoding="utf-8")  # cut off, as an interrupted write leaves it
    assert "cannot be read" in item_check.check(repo, "T1")
    with pytest.raises(items.ItemsError, match="cannot be read"):
        items.checked(repo, "T1", ("PASS", "PASS"))
    later = item_check.merge("T1", item_check.read_run(a_run(tmp_path / "r2", LENSES_PASS, run_id="wf_2")), "wf_2", "xhigh")
    with pytest.raises(item_check.CheckError, match="cannot be read"):
        item_check.record_run(repo, later)


def test_the_table_prints_a_findings_own_characters_through_a_cp1252_pipe(tmp_path, monkeypatch):
    import io

    repo = a_repo_with_t1_in_progress(tmp_path)
    recorded(repo, [("reviewer", "reviewer T1", lens("FLAG", {**MAJOR, "finding": "the cap ≤ 3 → four agents"})), LENSES_PASS[1]])
    raw = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(raw, encoding="cp1252"))
    assert item_check.main(["show", "T1"], repo=repo) == 0
    sys.stdout.flush()
    assert b"the cap ? 3 ? four agents" in raw.getvalue()


@pytest.mark.parametrize("decided, why", [("the planner chat said so", "names its decision"), ("decision 12345", "no decision 12345")])
def test_a_fail_is_decided_only_by_a_numbered_decision_on_record(tmp_path, decided, why):
    repo = a_repo_with_t1_in_progress(tmp_path)
    recorded(repo, [LENSES_PASS[0], ("hamilton", "hamilton T1", lens("FAIL", FAIL))])
    with pytest.raises(item_check.CheckError, match=why):
        item_check.resolve(repo, "T1", 1, decided=decided)
    assert item_check.check(repo, "T1") is not None


def test_a_restarted_agent_of_a_resumed_run_counts_once_and_a_cut_journal_line_is_a_sentence(tmp_path):
    run = a_run(tmp_path, LENSES_PASS)
    journal = run / "journal.jsonl"
    restarted = {"type": "started", "key": "v2:hamilton T1", "agentId": "a009", "label": "hamilton T1", "phase": "Lenses"}
    (run / "agent-a009.meta.json").write_text(json.dumps({"agentType": "hamilton", "model": "claude-opus-5-5", "effort": "xhigh"}), encoding="utf-8")
    journal.write_text(journal.read_text(encoding="utf-8") + json.dumps(restarted) + "\n" + json.dumps({"type": "result", "key": "v2:hamilton T1", "agentId": "a009", "result": lens("PASS")}) + "\n", encoding="utf-8")
    assert [a["label"] for a in item_check.read_run(run)] == ["reviewer T1", "hamilton T1"]
    journal.write_text(journal.read_text(encoding="utf-8") + '{"type": "res', encoding="utf-8")
    with pytest.raises(item_check.CheckError, match="cannot be read"):
        item_check.read_run(run)


def test_each_verifier_is_given_its_own_temp_folder_by_the_workflow_and_its_file():
    """Decision 542 (a): the verifiers run at once and pytest clears its base temp folder at its start, so the workflow
    numbers each verifier it starts (1 to 3) and tells it its folder; the verifier's own file and the item routine's
    sequential trial say the same form; the checker guard (tests/unit/test_checker_guard.py) refuses any other."""
    workflow = (ROOT / ".claude" / "workflows" / "item-check.js").read_text(encoding="utf-8")
    assert "picked.map((q, n) => () =>" in workflow
    assert "--basetemp=.pytest_tmp/verify-${n + 1}" in workflow
    verifier = (ROOT / ".claude" / "agents" / "verifier.md").read_text(encoding="utf-8")
    assert "--basetemp=.pytest_tmp/verify-<n>" in verifier and "decision 542" in verifier
    routine = (ROOT / ".claude" / "skills" / "item-done" / "SKILL.md").read_text(encoding="utf-8")
    assert "--basetemp=.pytest_tmp/verify-<n>" in routine


# ---------------------------------------------------------------------------- item M-R27
def _record(repo: Path, projects: Path, run_id: str) -> int:
    return item_check.main(["record", "T1", "--run", run_id, "--session-effort", "xhigh", "--projects", str(projects / "projects")], repo=repo)


def test_the_records_tokens_are_the_transcripts_requests_each_counted_once(tmp_path):
    """Item M-R27 (a), decision 555 (b): the record's count is ``usage_report.py --workflow``'s, not a count of every
    transcript line, which read about twice it (a request is written in several lines)."""
    import usage_report

    run = a_run(tmp_path, LENSES_PASS)
    record = item_check.merge("T1", item_check.read_run(run), "wf_test-1", "xhigh")
    rows = usage_report.workflow_agents(tmp_path / "projects", "wf_test-1")
    assert record["tokens"] == {"input": sum(r["in"] for r in rows), "output": sum(r["output"] for r in rows)} == {"input": 200, "output": 10}, record["tokens"]


@pytest.mark.parametrize(
    "as_run, ran, in_file, note",
    [
        ("high", "xhigh", "", "hamilton T1 ran at high, below its file's xhigh (the as-run record)"),  # no level in the file: the one it is known to set
        ("xhigh", "an unstated effort", '"max"', "hamilton T1 ran at xhigh, below its file's max (the as-run record)"),  # the level in quotes
        ("high", "xhigh", "xhigh", "hamilton T1 ran at high, below its file's xhigh (the as-run record)"),
        (None, "medium", "xhigh", "hamilton T1 ran at medium, below its file's xhigh (its transcript)"),  # the hook wrote no line
        (None, "an unstated effort", "xhigh", "hamilton T1: no record shows the effort it ran at (its file's is xhigh)"),
        ("xhigh", "xhigh", "xhigh", None),
        ("medium", "medium", "medium", None),  # the file's own level, whatever the session's
    ],
)
def test_an_agent_run_below_its_files_effort_is_named_in_the_record_and_never_refused(tmp_path, capsys, as_run, ran, in_file, note):
    """Item M-R27 (d), S283 rows 10 and 14: a session at xhigh merged such an agent without a word."""
    repo = a_repo_with_t1_in_progress(tmp_path)
    (repo / ".claude" / "agents").mkdir(parents=True)
    # a byte-order mark before the front matter, as PowerShell writes one, hides no level
    (repo / ".claude" / "agents" / "hamilton.md").write_text(f"---\nname: hamilton\neffort: {in_file}\n---\n\neffort: low\n", encoding="utf-8-sig")
    run = a_run(tmp_path, LENSES_PASS, effort=None)
    transcript = run / "agent-a001.jsonl"  # hamilton's
    transcript.write_text(transcript.read_text(encoding="utf-8").replace('"effort": "xhigh"', f'"effort": "{ran}"'), encoding="utf-8")
    lines = [{"event": "SessionStart", "effort": None}, {"event": "SubagentStop", "agent_id": "another", "effort": "low"}]
    lines += [{"event": "SubagentStop", "agent_id": "a001", "agent_type": "hamilton", "effort": as_run}] if as_run else []
    (repo / ".gate").mkdir()
    (repo / ".gate" / "as-run.jsonl").write_text("\n".join(json.dumps(line) for line in lines) + '\n{"event": "Sub', encoding="utf-8")
    assert _record(repo, tmp_path, "wf_test-1") == 0
    out = capsys.readouterr().out
    assert item_check.load(repo, "T1")["effort_notes"] == ([note] if note else []), out
    assert (f"- effort, for the report (a note, not a refusal, decision 535): {note}" in out) == bool(note), out
    assert item_check.check(repo, "T1") is None, "a note never refuses the pass"


def test_each_rounds_tokens_stay_beside_its_rows_when_a_later_round_is_recorded(tmp_path, capsys):
    """Item M-R27 (e), decision 560 (e): a later round replaced the record, and with it the earlier round's figure."""
    repo = a_repo_with_t1_in_progress(tmp_path)
    three = [("reviewer", "reviewer T1", lens("FLAG", MAJOR)), LENSES_PASS[1], ("verifier", "verify reviewer 0", {"verdict": "stands", "reason": "x"})]
    a_run(tmp_path / "r1", three, run_id="wf_1")
    a_run(tmp_path / "r2", LENSES_PASS, run_id="wf_2")
    for folder, run_id in (("r1", "wf_1"), ("r2", "wf_2"), ("r2", "wf_2")):  # round 2 recorded again is no third round
        assert _record(repo, tmp_path / folder, run_id) == 0
    record = item_check.load(repo, "T1")
    assert (record["run"], record["tokens"]) == ("wf_2", {"input": 200, "output": 10})
    assert [(r["run"], r["tokens"], [row["severity"] for row in r["rows"]]) for r in record["rounds"]] == [("wf_1", {"input": 300, "output": 15}, ["major"])], record
    shown = capsys.readouterr().out
    assert "- round 1 (run wf_1): 3 agents, tokens in 300, out 15\n- round 2 (run wf_2): 2 agents, tokens in 200, out 10\n" in shown, shown


def test_the_item_routines_brief_carries_the_ordinary_additions_base_judge_names():
    """Item M-R27 (f), decision 560 (d): an ordinary addition to a file a gate reads runs the item's own version, so each
    item-check brief and the report's item row name it, in the words ``base_judge.py status`` prints."""
    import inspect

    import base_judge

    body = (ROOT / ".claude" / "skills" / "item-done" / "SKILL.md").read_text(encoding="utf-8")
    step = body[body.index("2b. **`item-check`") : body.index("2c. **")]
    for words in ("`JUDGING_FILES`", "`python tools/base_judge.py status <id>`", '"ordinary additions"', "each of the three prompts", "the report's row for the item"):
        assert words in step, words
    assert ": ordinary additions, " in inspect.getsource(base_judge.status), "base_judge.py status words its lines another way than the routine names them"


def test_the_effort_the_run_record_itself_gives_is_read_too(tmp_path):
    """Item M-R27 (d), item-check round 1's row 5: with the as-run record and the transcript silent, meta.json's effort is
    the one that shows the agent below its file's; a session at xhigh merges it."""
    agents = item_check.read_run(a_run(tmp_path, LENSES_PASS, efforts={"hamilton T1": "high"}, ran="an unstated effort"))
    item_check.note_efforts(tmp_path, agents)
    assert [a.get("effort_note") for a in agents] == [None, "hamilton T1 ran at high, below its file's xhigh (the run record)"]


def test_a_figure_that_cannot_be_read_never_stops_the_record(tmp_path, capsys):
    """Item M-R27, item-check round 1's row 4: the tokens and the efforts only inform, so an agent file that is not UTF-8, a
    transcript line whose message is no object and an earlier record with no tokens leave the record written and read."""
    repo = a_repo_with_t1_in_progress(tmp_path)
    (repo / ".claude" / "agents").mkdir(parents=True)
    (repo / ".claude" / "agents" / "hamilton.md").write_bytes("---\neffort: xhigh\n---\nd\u00e9j\u00e0\n".encode("cp1252"))
    run = a_run(tmp_path / "r1", LENSES_PASS, run_id="wf_1")
    transcript = run / "agent-a001.jsonl"
    transcript.write_text('{"type": "assistant", "message": "cut"}\n' + transcript.read_text(encoding="utf-8"), encoding="utf-8")
    assert _record(repo, tmp_path / "r1", "wf_1") == 0
    record = item_check.load(repo, "T1")
    assert record["tokens"] == {"input": 200, "output": 10}
    item_check.write(repo, {key: value for key, value in record.items() if key != "tokens"})  # as a record repaired by hand
    a_run(tmp_path / "r2", LENSES_PASS, run_id="wf_2")
    assert _record(repo, tmp_path / "r2", "wf_2") == 0
    assert item_check.main(["show", "T1"], repo=repo) == 0
    assert "- round 1 (run wf_1): 2 agents, tokens not recorded" in capsys.readouterr().out


BLOCKER = {"severity": "blocker", "finding": "the check's own test was never seen failing", "evidence": "test_licensing.py:40", "fix": "stub the check"}


def test_a_pass_is_refused_while_the_newest_round_holds_a_reviewer_blocker(tmp_path):
    """Decision 629 (a), item M-R35 (E16 passed with its blocker's fix never reviewed): the newest round's reviewer blocker
    refuses the pass, on the sequential path too; a fix commit alone does not end it; a further round on the fix replaces
    the round's rows, and the planner chat's numbered decision is the only other way past."""
    repo = a_repo_with_t1_in_progress(tmp_path)
    first = item_check.merge("T1", item_check.read_run(a_run(tmp_path / "r1", [("reviewer", "reviewer T1", lens("FAIL", BLOCKER)), LENSES_PASS[1]], run_id="wf_1")), "wf_1", "xhigh")
    kept = item_check.record_run(repo, first)
    (row,) = [r for r in kept["rows"] if r["severity"] == "blocker"]
    assert "the reviewer's blocker" in (item_check.check(repo, "T1") or ""), "a pass went through on a round that holds a reviewer blocker"
    with pytest.raises(items.ItemsError, match="the reviewer's blocker"):
        items.cmd_pass(repo, "T1", ["1111111"], "PASS", None)
    with pytest.raises(items.ItemsError, match="the reviewer's blocker"):
        items.checked(repo, "T1", ("PASS", "PASS"))  # a later sequential trial never passes it either
    with pytest.raises(item_check.CheckError, match="a fix commit alone does not end it"):
        item_check.resolve(repo, "T1", row["row"], fixed="2222222")
    second = item_check.record_run(repo, item_check.merge("T1", item_check.read_run(a_run(tmp_path / "r2", LENSES_PASS, run_id="wf_2")), "wf_2", "xhigh"))
    assert not [r for r in second["rows"] if r["severity"] == "blocker"] and item_check.check(repo, "T1") is None, "the further round did not replace the blocker"
    decided = a_repo_with_t1_in_progress(tmp_path / "b")
    item_check.record_run(decided, item_check.merge("T1", item_check.read_run(a_run(tmp_path / "b" / "r1", [("reviewer", "reviewer T1", lens("FAIL", BLOCKER)), LENSES_PASS[1]], run_id="wf_1")), "wf_1", "xhigh"))
    item_check.resolve(decided, "T1", 1, decided="decision 999")
    assert item_check.check(decided, "T1") is None


def test_a_reviewer_blocker_a_verifier_dropped_still_holds_the_pass(tmp_path):
    """Mr. Hamilton's FLAG on M-R35: decision 629 (a) names two ways past the newest round's reviewer blocker, a further
    round on the fix and the planner chat's decision; a verifier's drop is no third way."""
    repo = a_repo_with_t1_in_progress(tmp_path)
    agents = [("reviewer", "reviewer T1", lens("FAIL", BLOCKER)), LENSES_PASS[1], ("verifier", "verify reviewer 0", {"verdict": "dropped", "reason": "test_licensing.py:40 fails on the stub"})]
    record = item_check.record_run(repo, item_check.merge("T1", item_check.read_run(a_run(tmp_path / "r1", agents, run_id="wf_1")), "wf_1", "xhigh"))
    assert [(r["severity"], r["dropped"]) for r in record["rows"]] == [("blocker", True)], record["rows"]
    assert "the reviewer's blocker" in (item_check.check(repo, "T1") or ""), "a dropped reviewer blocker let the pass through"
