"""Item M-R14 (decisions 336, 535 and 540): ``fault-hunt``'s merge (``tools/fault_hunt.py``) on run records made here as the
Workflow tool writes them: an investigator that returns nothing is "not checked", the run record's model is read for
each investigator, the cap and the typed agents hold, an answer over 15 lines is named, and the merged verdict names a
cause only when its owner says it holds and no other investigator disproved it."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import fault_hunt  # noqa: E402
import item_check  # noqa: E402


def answer(own: str, *others: tuple[int, str], lines: int = 3) -> dict:
    return {"own": own, "others": [{"cause": c, "verdict": v} for c, v in others], "lines": "\n".join(f"line {n}" for n in range(lines))}


def a_hunt(tmp_path: Path, results: list, model: str = "claude-fable-5-2", kind: str = "investigator", run_id: str = "wf_hunt") -> list[dict]:
    run = tmp_path / "projects" / "p" / "s" / "subagents" / "workflows" / run_id
    run.mkdir(parents=True)
    lines = [{"type": "launched"}]
    for n, result in enumerate(results, 1):
        agent_id = f"b{n:03d}"
        lines.append({"type": "started", "key": f"v2:{n}", "agentId": agent_id, "label": f"investigate {n}", "phase": "Investigate"})
        if result is not None:
            lines.append({"type": "result", "key": f"v2:{n}", "agentId": agent_id, "result": result})
        (run / f"agent-{agent_id}.meta.json").write_text(json.dumps({"agentType": kind, "model": model}), encoding="utf-8")
    (run / "journal.jsonl").write_text("\n".join(json.dumps(line) for line in lines) + "\n", encoding="utf-8")
    return item_check.read_run(item_check.find_run(run_id, tmp_path / "projects"))


def test_the_merged_verdict_names_the_cause_its_owner_holds_and_no_other_disproves(tmp_path):
    record = fault_hunt.merge(
        "run-1", a_hunt(tmp_path, [answer("holds", (2, "disproved"), (3, "disproved")), answer("holds", (1, "not settled")), answer("disproved")]), "wf_hunt"
    )
    assert record["named"] == [1] and not record["survives"], record
    assert [c["model"] for c in record["causes"]] == ["claude-fable-5-2"] * 3 and not any(c["off_model"] for c in record["causes"])
    assert fault_hunt.table(record)[-1] == "verdict: cause 1 holds, undisproved"


def test_an_investigator_that_returns_nothing_reads_not_checked_and_a_fault_no_cause_holds_survives(tmp_path):
    record = fault_hunt.merge("run-1", a_hunt(tmp_path, [None, answer("not settled"), answer("disproved")]), "wf_hunt")
    assert record["causes"][0]["state"].startswith("not checked") and record["causes"][0]["own"] is None, record["causes"][0]
    assert record["survives"] and "the fault survives fault-hunt" in fault_hunt.table(record)[-1]


def test_an_investigator_off_fable_and_an_answer_over_15_lines_are_named(tmp_path):
    record = fault_hunt.merge(
        "run-1", a_hunt(tmp_path, [answer("holds", lines=16), answer("disproved"), answer("disproved")], model="claude-opus-5-5"), "wf_hunt"
    )
    assert record["causes"][0]["over_lines"] and record["causes"][0]["off_model"]
    assert "(over 15 lines) (on claude-opus-5-5, not claude-fable-5-2: decision 540 (b))" in fault_hunt.table(record)[1]


def test_the_cap_and_the_type_hold(tmp_path):
    with pytest.raises(fault_hunt.HuntError, match="past fault-hunt's cap of 3"):
        fault_hunt.merge("run-1", a_hunt(tmp_path, [answer("holds")] * 4), "wf_hunt")
    with pytest.raises(fault_hunt.HuntError, match="typed investigator"):
        fault_hunt.merge("run-1", a_hunt(tmp_path / "b", [answer("holds")], kind="general-purpose"), "wf_hunt")
    workflow = (ROOT / ".claude" / "workflows" / "fault-hunt.js").read_text(encoding="utf-8")
    assert "const INVESTIGATORS = 3" in workflow and "args.causes.slice(0, INVESTIGATORS)" in workflow and "agentType: 'investigator'" in workflow


# The reviewer's round on M-R14 (S242): the major and notes 2 to 5 and 9, each test seen failing first.
def test_a_run_off_fable_stops_for_route_f_and_names_no_cause(tmp_path):
    record = fault_hunt.merge("run-1", a_hunt(tmp_path, [answer("holds"), answer("disproved"), answer("disproved")], model="claude-opus-5-5"), "wf_hunt")
    assert record["stop"] == "decision 540 (b)" and record["named"] == [], record
    assert fault_hunt.table(record)[-1].startswith("verdict: the investigators did not run on claude-fable-5-2: decision 540 (b)"), fault_hunt.table(record)[-1]


def test_a_run_where_no_investigator_returned_says_it_did_not_run_and_a_named_cause_lists_the_unchecked(tmp_path):
    record = fault_hunt.merge("run-1", a_hunt(tmp_path, [None, None, None]), "wf_hunt")
    assert record["stop"] == "not run" and fault_hunt.table(record)[-1].startswith("verdict: fault-hunt did not run"), fault_hunt.table(record)[-1]
    record = fault_hunt.merge("run-1", a_hunt(tmp_path / "b", [answer("holds"), answer("disproved"), None]), "wf_hunt")
    assert fault_hunt.table(record)[-1] == "verdict: cause 1 holds, undisproved (cause 3 not checked)", fault_hunt.table(record)[-1]


def test_two_investigators_on_one_cause_are_refused_and_an_answer_of_15_lines_is_within(tmp_path):
    run = a_hunt(tmp_path, [answer("holds", lines=15), answer("disproved"), answer("disproved")])
    assert not fault_hunt.merge("run-1", run, "wf_hunt")["causes"][0]["over_lines"]
    run[1]["label"] = "investigate 1"
    with pytest.raises(fault_hunt.HuntError, match="cause 1 twice"):
        fault_hunt.merge("run-1", run, "wf_hunt")


def test_the_record_command_writes_its_file_and_refuses_a_run_it_cannot_find(tmp_path, capsys):
    a_hunt(tmp_path, [answer("holds"), answer("disproved"), answer("disproved")])
    args = ["record", "run-1", "--run", "wf_hunt", "--projects", str(tmp_path / "projects")]
    assert fault_hunt.main(args, repo=tmp_path) == 0
    assert json.loads((tmp_path / ".gate" / "review" / "fault-run-1-wf_hunt.json").read_text(encoding="utf-8"))["named"] == [1]
    assert "verdict: cause 1 holds, undisproved" in capsys.readouterr().out
    assert fault_hunt.main(["record", "run-1", "--run", "wf_none", "--projects", str(tmp_path / "projects")], repo=tmp_path) == 2


# Mr. Hamilton's check of M-R14 (S243): row 2 and notes 5 and 6, each test seen failing first.
def test_each_run_keeps_its_own_record_so_a_later_run_never_overwrites_a_survival(tmp_path):
    a_hunt(tmp_path / "a", [None, answer("not settled"), answer("disproved")], run_id="wf_a")
    a_hunt(tmp_path / "b", [answer("holds"), answer("disproved"), answer("disproved")], run_id="wf_b")
    for run, root in (("wf_a", "a"), ("wf_b", "b")):
        assert fault_hunt.main(["record", "run-1", "--run", run, "--projects", str(tmp_path / root / "projects")], repo=tmp_path) == 0
    kept = {p.name: json.loads(p.read_text(encoding="utf-8")) for p in (tmp_path / ".gate" / "review").glob("fault-run-1*.json")}
    assert sorted(kept) == ["fault-run-1-wf_a.json", "fault-run-1-wf_b.json"], sorted(kept)
    assert kept["fault-run-1-wf_a.json"]["survives"] and kept["fault-run-1-wf_b.json"]["named"] == [1]


def test_a_name_outside_the_review_folder_and_a_cause_outside_one_to_three_are_refused(tmp_path):
    a_hunt(tmp_path, [answer("holds"), answer("disproved"), answer("disproved")])
    assert fault_hunt.main(["record", "../outside", "--run", "wf_hunt", "--projects", str(tmp_path / "projects")], repo=tmp_path) == 2
    assert not list(tmp_path.glob("**/outside*.json"))
    run = a_hunt(tmp_path / "b", [answer("holds"), {"own": "disproved", "others": None, "lines": "x"}])
    assert fault_hunt.merge("run-1", run, "wf_hunt")["causes"][1]["others"] == []
    run[1]["label"] = "investigate 4"
    with pytest.raises(fault_hunt.HuntError, match="cause 4"):
        fault_hunt.merge("run-1", run, "wf_hunt")
