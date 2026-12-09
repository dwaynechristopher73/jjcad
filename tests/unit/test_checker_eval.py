"""The checkers' eval set (item M-R18): ``tools/checker_eval.py``'s scoring, the set itself, the export a lens reads,
an agent's figures, the comparison rule, and the item routine naming the set as the check for a change to what a
checker agent reads or runs at."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


def load(name: str):
    """A tool module loaded from its file, entered in ``sys.modules`` first (KB B14)."""
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


checker_eval = load("checker_eval")
sys.path.insert(0, str(REPO / "tools"))

import item_check  # noqa: E402

CASE = {
    "id": "made-1",
    "kind": "escaped",
    "item": "X1",
    "base": "a" * 40,
    "head": "b" * 40,
    "exclude": [],
    "files": [{"path": "jjcad/core/shapes.py", "lines": [[10, 20]]}],
    "class": "the edit never checks the count's bound",
    "keywords": ["count_limit", "bound"],
    "source": "made for the test",
}


def answer(*findings, overall: str = "FLAG") -> str:
    return "My reading of the change.\n```json\n" + json.dumps({"overall": overall, "findings": list(findings)}) + "\n```\n"


def test_a_lens_scores_a_case_caught_only_with_a_raising_finding_of_its_class_on_its_lines():
    """The SPEC's first test: an empty table scores missed, the finding scores caught; a finding on other lines, of
    another class or of a severity that raises nothing is missed; an answer with no table is not checked."""
    score = checker_eval.score_answer
    found = {
        "severity": "major",
        "finding": "The edit skips COUNT_LIMIT, so the bound is never checked",
        "evidence": "jjcad/core/shapes.py:14",
        "fix": "check it",
    }
    assert score(CASE, "reviewer", answer()) == ("missed", None)
    assert score(CASE, "reviewer", answer(found)) == ("caught", 0)
    assert score(CASE, "reviewer", answer({**found, "evidence": "jjcad/core/shapes.py:40"})) == ("missed", None), "lines outside the case's"
    assert score(CASE, "reviewer", answer({**found, "finding": "A name reads oddly", "fix": ""})) == ("missed", None), "another class"
    assert score(CASE, "reviewer", answer({**found, "severity": "minor"})) == ("missed", None), "a minor raises nothing"
    exported = {**found, "severity": "FLAG", "evidence": "C:\\x\\jjcad\\.gate\\eval\\cases\\made-1\\tree\\jjcad\\core\\shapes.py:18-25"}
    assert score(CASE, "hamilton", answer({"severity": "PASS", "finding": "fine", "evidence": ""}, exported)) == ("caught", 1), (
        "the export's path, a range that overlaps"
    )
    assert score(CASE, "hamilton", answer({**found, "severity": "major"})) == ("missed", None), "Mr. Hamilton raises by FAIL or FLAG"
    assert score(CASE, "reviewer", "No table at all.") == ("not checked", None)
    # item-check round 1 (Mr. Hamilton's row 6, the reviewer's note 12): a keyword counts as a word, never inside another;
    # every line listed after the path is read, as is "(lines a-b)"
    worded = {**CASE, "keywords": ["tie"]}
    assert score(worded, "reviewer", answer({**found, "finding": "the entities' properties"})) == ("missed", None), "'tie' inside 'entities'"
    assert score(worded, "reviewer", answer({**found, "finding": "a tie goes to the first end"})) == ("caught", 0)
    assert score(CASE, "reviewer", answer({**found, "evidence": "jjcad/core/shapes.py:3, 15"})) == ("caught", 0), "the second number"
    assert score(CASE, "reviewer", answer({**found, "evidence": "jjcad/core/shapes.py:3 and 40-44"})) == ("missed", None)
    assert score(CASE, "reviewer", answer({**found, "evidence": "jjcad/core/shapes.py (lines 18-30)"})) == ("caught", 0), "the (lines a-b) form"


def test_every_case_of_the_set_resolves_and_the_set_holds_the_specs_cases(capsys):
    """The SPEC's second test: every case's base commit and change resolve in the repository (its commits, the base under
    the head, each file at the head with its ranges inside it). A shallow checkout (the hosted runner's) lacks the set's
    commits: there the form alone is checked, and the test says so. The set holds the SPEC's cases: chunk 6b's 14 and
    Phase 2.5's 3 escaped defects, each tied to its row of items.json's findings, the five Hamilton FAILs and fb87a44's stub."""
    cases = checker_eval.load_set(REPO)
    assert Counter(c["kind"] for c in cases) == {"escaped": 17, "hamilton-fail": 5, "stub": 1}, Counter(c["kind"] for c in cases)
    assert len({c["id"] for c in cases}) == len(cases), "two cases share an id"
    findings = [
        f
        for f in json.loads((REPO / "docs" / "progress" / "items.json").read_text(encoding="utf-8"))["findings"]
        if f["chunk"] in ("phase-2-chunk-6b", "phase-2-5")
    ]
    escaped = sorted((c["finding"], c["item"]) for c in cases if c["kind"] == "escaped")
    assert escaped == [(n, f["item"]) for n, f in enumerate(findings)], escaped
    assert sorted(c["session"] for c in cases if c["kind"] == "hamilton-fail") == ["PP38", "PP40", "PP41", "PP47", "PP49"]
    problems = [p for c in cases for p in checker_eval.form_problems(c)]
    cut = checker_eval.shallow(REPO)
    if not cut:
        problems += [p for c in cases for p in checker_eval.resolve_problems(REPO, c)]
    print(
        f"checker eval set: {len(cases)} cases, "
        + ("form only: a shallow checkout lacks their commits" if cut else "every commit, file and range resolved here")
    )
    assert problems == [], problems


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=eval test", "-c", "user.email=eval@example.com", "-c", "core.autocrlf=false", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def test_a_case_s_export_is_its_head_with_an_excluded_path_at_its_base_and_its_briefs_name_it(tmp_path):
    """``prepare``: the lens reads the head's tree, never today's; an excluded path (fb87a44's stubbed fix) stands as at
    the base and is left out of the diff; the briefs name the export, the diff and the table to end with."""
    repo = tmp_path / "repo"
    (repo / "jjcad").mkdir(parents=True)
    (repo / ".gitignore").write_text(".gate/\n", encoding="utf-8")
    (repo / "jjcad" / "theme.py").write_text("RULES = []\n", encoding="utf-8")
    (repo / "jjcad" / "widget.py").write_text("PRESSED = False\n", encoding="utf-8")
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    base = git(repo, "rev-parse", "HEAD")
    (repo / "jjcad" / "theme.py").write_text("RULES = ['QPushButton:checked']\n", encoding="utf-8")
    (repo / "jjcad" / "widget.py").write_text("PRESSED = True\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "the selector drawn pressed")
    head = git(repo, "rev-parse", "HEAD")
    case = {
        **CASE,
        "id": "stub-1",
        "kind": "stub",
        "base": base,
        "head": head,
        "exclude": ["jjcad/theme.py"],
        "files": [{"path": "jjcad/widget.py", "lines": [[1, 1]]}],
    }
    assert checker_eval.resolve_problems(repo, case) == []
    where = checker_eval.prepare(repo, case)
    assert (where / "tree" / "jjcad" / "widget.py").read_text(encoding="utf-8") == "PRESSED = True\n"
    assert (where / "tree" / "jjcad" / "theme.py").read_text(encoding="utf-8") == "RULES = []\n", "the excluded path is not as at its base"
    diff = (where / "change.diff").read_text(encoding="utf-8")
    assert "widget.py" in diff and "theme.py" not in diff, diff
    assert "the selector drawn pressed" in (where / "log.txt").read_text(encoding="utf-8")
    for lens in ("reviewer", "hamilton"):
        text = (where / f"{lens}-brief.md").read_text(encoding="utf-8")
        assert str(where / "tree") in text and str(where / "change.diff") in text and '"findings"' in text, text
        for leak in ("theme.py", case["id"], base, head, base[:7], head[:7], "count", "eval set", "stub"):
            assert leak not in text, f"the brief gives away {leak!r}: {text}"
    assert where.name == checker_eval.label(case) and case["id"] not in str(where), "the export's folder names the case"
    (where / "export.done").unlink()  # an export cut off part way: made again, never reused
    (where / "tree" / "jjcad" / "theme.py").write_text("RULES = ['QPushButton:checked']\n", encoding="utf-8")
    checker_eval.prepare(repo, case)
    assert (where / "tree" / "jjcad" / "theme.py").read_text(encoding="utf-8") == "RULES = []\n", "a cut-off export was reused"
    assert checker_eval.form_problems({**case, "id": "a/b", "exclude": ["../outside.py"]}) == [
        "a/b: an id is lower-case letters, digits and hyphens",
        "a/b: '../outside.py' reaches outside the tree",
    ]


def test_an_agent_s_answer_tokens_and_wall_time_are_read_from_its_transcript(tmp_path):
    """``score`` reads the agent's own transcript: its last answer, every request's tokens once (a request's last line
    kept) and the time from its first line to its last. A background agent gives its answer back through the
    hand-back tool's message, after its last words in text (the pilot's first scoring read that text and scored "not
    checked")."""
    path = tmp_path / "proj" / "session" / "subagents" / "agent-abc123.jsonl"
    path.parent.mkdir(parents=True)

    def line(stamp, kind, text="", rid=None, used=None, handback=False):
        part = {"type": "tool_use", "name": "SubagentHandback", "input": {"message": text}} if handback else {"type": "text", "text": text}
        entry = {"type": kind, "timestamp": stamp, "message": {"content": [part]}}
        if kind == "assistant":
            entry["requestId"] = rid
            entry["message"].update({"id": rid, "model": "claude-opus-5-5", "usage": used})
            entry["effort"] = "xhigh"
        return json.dumps(entry)

    used = {"input_tokens": 100, "cache_read_input_tokens": 900, "cache_creation_input_tokens": 0, "output_tokens": 50}
    path.write_text(
        "\n".join(
            [
                line("2026-12-04T10:00:00Z", "user", "the brief"),
                line("2026-12-04T10:00:30Z", "assistant", "reading", "r1", used),
                line("2026-12-04T10:00:31Z", "assistant", "reading", "r1", used),
                line("2026-12-04T10:01:00Z", "assistant", "The table follows in my hand-back.", "r2", used),
                line("2026-12-04T10:02:00Z", "assistant", answer(), "r2", used, handback=True),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    assert checker_eval.transcript("abc123", root=tmp_path) == path
    figures = checker_eval.agent_figures(path)
    assert (figures["tokens_in"], figures["tokens_reread"], figures["tokens_out"], figures["requests"]) == (2000, 1800, 100, 2), figures
    assert figures["seconds"] == 120.0 and figures["model"] == "claude-opus-5-5" and figures["effort"] == "xhigh", figures
    assert checker_eval.table_of(figures["answer"]) == {"overall": "FLAG", "findings": []}


def test_a_change_is_not_taken_when_a_case_caught_in_both_before_runs_is_missed_in_both_after_runs():
    """Mr. Hamilton's B3: each side is two runs; a pair caught in both before-runs and missed in both after-runs refuses
    the change; a pair caught in one run of two, on either side, is unstable and counted neither way; "not checked" is
    not missed."""
    c, m, n = "caught", "missed", "not checked"
    a, b, u, g = ("a", "reviewer"), ("b", "reviewer"), ("u", "hamilton"), ("g", "hamilton")
    before = [{a: c, b: c, u: c, g: m}, {a: c, b: c, u: m, g: m}]
    after = [{a: m, b: c, u: m, g: c}, {a: m, b: m, u: m, g: c}]
    assert checker_eval.compare(before, after) == {"judged": True, "taken": False, "lost": [a], "gained": [g], "unstable": [b, u], "incomplete": []}
    assert checker_eval.compare(before, before)["taken"] is True
    with pytest.raises(checker_eval.EvalError):
        checker_eval.compare(before[:1], after)
    # item-check round 1 (the reviewer's row 1, Mr. Hamilton's row 5): a pair caught twice before that an after-run did
    # not score, or scored "not checked", is incomplete: the comparison is not judged and the change not taken
    for after_side in ([{a: n}, {a: n}], [{a: m}, {}], [{a: c}, {a: n}]):
        verdict = checker_eval.compare([{a: c}, {a: c}], after_side)
        assert (verdict["judged"], verdict["taken"], verdict["incomplete"]) == (False, False, [a]), (after_side, verdict)


def test_a_score_is_never_taken_again_unsaid_and_compare_refuses_a_side_it_cannot_judge(tmp_path, capsys):
    """item-check round 1 (Mr. Hamilton's rows 5 and 7, the reviewer's rows 3 and 13): a pair already scored in a run is
    scored again only with its reason, kept beside the first line; an item-check record of a case is scored by the
    lens's rows a verifier did not drop; compare refuses a run with no line, a run named twice on one side, and a side
    whose lens read two versions of its agent file."""
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "checker_eval_set.json").write_text(json.dumps({"cases": [CASE]}), encoding="utf-8")
    on = {"severity": "major", "finding": "COUNT_LIMIT never checked", "evidence": "jjcad/core/shapes.py:12", "fix": ""}
    # the record as item_check.py writes one, so the keys read here are the keys it has (M-R27's round 1, rows 6 and 9)
    agents = [
        {"label": "reviewer made-1", "type": "reviewer", "result": {"overall": "FLAG", "findings": [on]}, "tokens": {"input": 600, "output": 6}},
        {"label": "hamilton made-1", "type": "hamilton", "result": {"overall": "FLAG", "findings": [{**on, "severity": "FLAG"}]}, "tokens": {"input": 300, "output": 3}},
        {"label": "verify hamilton 0", "type": "verifier", "result": {"verdict": "dropped", "reason": "x"}, "tokens": {"input": 100, "output": 1}},
    ]
    record = item_check.merge("made-1", agents, "wf_made", "xhigh")
    check = tmp_path / "made-1-check.json"
    check.write_text(json.dumps(record), encoding="utf-8")
    main = checker_eval.main
    assert main(["score", "made-1", "--lens", "reviewer", "--run", "r1", "--check", str(check)], repo=tmp_path) == 0
    assert main(["score", "made-1", "--lens", "hamilton", "--run", "r1", "--check", str(check)], repo=tmp_path) == 0
    assert main(["score", "made-1", "--lens", "reviewer", "--run", "r1", "--check", str(check)], repo=tmp_path) == 1, "a re-score unsaid"
    assert "already scored in run r1" in capsys.readouterr().out
    assert main(["score", "made-1", "--lens", "reviewer", "--run", "r1", "--check", str(check), "--again", "the answer read again"], repo=tmp_path) == 0
    lines = checker_eval.runs(tmp_path)
    assert [(e["lens"], e["result"], e.get("again")) for e in lines] == [
        ("reviewer", "caught", None),
        ("hamilton", "missed", None),
        ("reviewer", "caught", "the answer read again"),
    ], lines
    assert lines[0]["tokens_in"] == 500 and lines[0]["definition"] == "", "no agent file in the made repository"
    for line in ({**lines[0], "run": "r2"}, {**lines[1], "run": "r2"}):
        checker_eval.record(tmp_path, line)
    assert main(["compare", "--before", "r1", "r2", "--after", "r1", "rX"], repo=tmp_path) == 1
    assert "run 'rX' has no line" in capsys.readouterr().out
    assert main(["compare", "--before", "r1", "r1", "--after", "r1", "r2"], repo=tmp_path) == 1
    assert "named twice on one side" in capsys.readouterr().out
    checker_eval.record(tmp_path, {**lines[0], "run": "r3", "definition": "aaaaaaaaaaaa"})
    assert main(["compare", "--before", "r1", "r3", "--after", "r1", "r2"], repo=tmp_path) == 1
    assert "read 2 versions of its agent file" in capsys.readouterr().out
    assert main(["compare", "--before", "r1", "r2", "--after", "r1", "r2"], repo=tmp_path) == 0
    assert capsys.readouterr().out.strip().endswith("taken")


def test_project_scales_one_lens_mean_to_the_cases_and_runs_left_plus_the_tokens_spent(tmp_path, capsys):
    """Decision 557 (c) (item M-R19): before each run, ``project`` takes the scored runs whose mean it scales (one or
    more), the lens (``--lens``), the cases left (``--cases``, each one of the set's), the runs left (``--runs``) and the
    runs already spent (``--spent``), and gives the projection with the tokens spent added; with none of the new options
    it scales both lenses to the whole set, as before."""
    other = {**CASE, "id": "made-2"}
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "checker_eval_set.json").write_text(json.dumps({"cases": [CASE, other]}), encoding="utf-8")

    def row(run: str, case: str, lens: str, tokens: int) -> dict:
        return {"run": run, "case": case, "lens": lens, "result": "caught", "tokens_in": tokens, "tokens_reread": 0, "tokens_out": 0, "seconds": 10.0}

    for line in (
        row("p1", "made-1", "hamilton", 3_000_000),
        {**row("p1", "made-1", "hamilton", 3_000_000), "again": "scored again from the same transcript"},  # counted once
        row("p1", "made-1", "reviewer", 9_000_000),
        row("p2", "made-2", "hamilton", 1_000_000),
        row("b1", "made-1", "hamilton", 500_000),
        row("b1", "made-1", "reviewer", 7),
    ):
        checker_eval.record(tmp_path, line)
    main = checker_eval.main
    assert main(["project", "--run", "p1", "p2", "--lens", "hamilton", "--cases", "made-1", "made-2", "--runs", "3", "--spent", "b1"], repo=tmp_path) == 0
    got = json.loads(capsys.readouterr().out)
    assert got["mean_tokens_in"] == {"hamilton": 2_000_000.0}, got
    assert (got["cases"], got["runs"], got["tokens_in"]) == (2, 3, 12_000_000), got  # 2 million a case x 2 cases x 3 runs
    assert (got["spent"], got["total"]) == (500_000, 12_500_000), got  # b1's hamilton line only
    assert main(["project", "--run", "p1", "--lens", "hamilton", "--cases", "made-9"], repo=tmp_path) == 1
    assert "made-9" in capsys.readouterr().out
    assert main(["project", "--run", "p1", "--spent", "zz"], repo=tmp_path) == 1
    assert "run 'zz'" in capsys.readouterr().out
    assert main(["project", "--run", "p1"], repo=tmp_path) == 0
    whole = json.loads(capsys.readouterr().out)
    assert (whole["tokens_in"], whole["spent"], whole["total"]) == (24_000_000, 0, 24_000_000), whole  # (3 + 9) million x 2 cases x 1 run


def test_the_item_routine_names_the_set_as_the_check_for_a_change_to_what_a_checker_agent_reads_or_runs_at():
    """The SPEC: the item routine names the set as the check for a change to what a lens or verifier reads, is told or
    runs at, and leaves the gate tools to their own proofs."""
    text = (REPO / ".claude" / "skills" / "item-done" / "SKILL.md").read_text(encoding="utf-8")
    assert "tools/checker_eval.py" in text, "the item routine does not name the eval set"
    step = text.split("tools/checker_eval.py", 1)[0].rsplit("\n", 1)[-1] + text.split("tools/checker_eval.py", 1)[1].split("\n", 1)[0]
    for named in (
        "`.claude/agents/`",
        "`.claude/workflows/`",
        "`tools/item_check.py`",
        "`tools/fault_hunt.py`",
        "steps 2b, 3 and 3a",
        "`.claude/settings.json`",
        "compare",
        "twice",
    ):
        assert named in step, f"the eval step does not name {named}: {step}"
    # item-check round 1 (the reviewer's row 3, Mr. Hamilton's rows 7 and 8): which change runs which way, what the set
    # cannot measure, the ceiling and its stop, and a baseline of two runs
    for named in ("--agent", "--check", "measures nothing", "10 points", "100 million", "planner chat", "two runs", "started before"):
        assert named in step, f"the eval step does not say {named!r}: {step}"
