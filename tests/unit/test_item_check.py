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


def a_run(tmp_path: Path, agents: list[tuple[str, str, object]], effort: str | None = "xhigh") -> Path:
    """A run record: one (type, label, result) per agent, in the journal's order."""
    run = tmp_path / "projects" / "proj" / "sess" / "subagents" / "workflows" / "wf_test-1"
    run.mkdir(parents=True)
    lines = [{"type": "launched"}]
    for n, (kind, label, result) in enumerate(agents):
        agent_id = f"a{n:03d}"
        lines.append({"type": "started", "agentId": agent_id, "label": label, "phase": "Verify" if kind == "verifier" else "Lenses"})
        if result is not None:
            lines.append({"type": "result", "agentId": agent_id, "result": result})
        meta = {"agentType": kind, "model": "claude-opus-5-5", **({"effort": effort} if effort else {})}
        (run / f"agent-{agent_id}.meta.json").write_text(json.dumps(meta), encoding="utf-8")
        usage = {"message": {"usage": {"input_tokens": 10, "cache_read_input_tokens": 90, "output_tokens": 5}}}
        (run / f"agent-{agent_id}.jsonl").write_text(json.dumps(usage) + "\n", encoding="utf-8")
    (run / "journal.jsonl").write_text("\n".join(json.dumps(line) for line in lines) + "\n", encoding="utf-8")
    return run


def recorded(tmp_path: Path, agents, session_effort: str = "xhigh", effort: str | None = "xhigh") -> dict:
    run = a_run(tmp_path, agents, effort)
    found = item_check.find_run("wf_test-1", tmp_path / "projects")
    assert found == run
    record = item_check.merge("T1", item_check.read_run(found), "wf_test-1", session_effort)
    item_check.write(tmp_path, record)
    return record


def a_repo_with_t1_in_progress(tmp_path: Path) -> Path:
    data = {"schema": 1, "items": [{"id": "T1", "chunk": "c6", "title": "t", "spec": "docs/specs/c6.md", "status": "in-progress"}], "findings": []}
    (tmp_path / "docs" / "progress").mkdir(parents=True)
    (tmp_path / "docs" / "progress" / "items.json").write_text(json.dumps(data), encoding="utf-8")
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
