"""``tools/lint_prompt.py`` (chunk 6 items B6 and M-C), headless: a next-session prompt checked against recorded ``git``
and ``gh`` outputs. A sound prompt passes; a stale main sha, a missing guard command, a lost END line, a sixth item,
an idle session, a placeholder, standing rules without decision 101, a prompt over 1,200 words, standing rules without
the idle-input check (M-F's 30-second warning, its successor since M-H) and six open-point lines (M-F, decision 218)
each fail."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
spec = importlib.util.spec_from_file_location("lint_prompt", REPO / "tools" / "lint_prompt.py")
lint_prompt = importlib.util.module_from_spec(spec)
sys.modules["lint_prompt"] = lint_prompt
spec.loader.exec_module(lint_prompt)

PROMPT = """Dwayne: I opt in to the Workflow tool in this session for item-check and fault-hunt.
[From: CAD/CAM BUILD Project planner chat | Step: harness build session B | main @ e18e190, phase-2-chunk-6 @ 6bdecd3, run 366 (40865000000) on 6bdecd3]

WHERE YOU RUN. Print `pwd`, `python -c "import platform; print(platform.platform())"`, `git remote -v`, `git worktree list` and `python tools/stream.py where`; stop on anything but this PC's checkout.

BUILD ITEMS (decision 111)
ITEM B7: the reviewer subagent and the item routine.
ITEM B8: the item list, the progress log, the decision queue and the SPEC.
ITEM T1: the state dump.

OPEN POINTS (from the last hand-off):
- One point.

STANDING RULES (CLAUDE.md applies in full)
- Push every commit alone by sha (decision 100).
- Open points: decision 101.
- Each real-input run and full gate starts itself once 5 minutes pass with no mouse or keyboard input (decision 215's idle-input check).

END OF PROMPT. If this line did not reach you, STOP.
"""


def recorded(args):
    table = {
        ("git", "rev-parse", "origin/main"): "e18e190a1b2c3d4e5f60718293a4b5c6d7e8f901\n",
        ("git", "merge-base", "--is-ancestor", "6bdecd3", "origin/phase-2-chunk-6"): "",
        ("gh", "run", "view", "40865000000", "--json", "number,headSha,workflowName"): json.dumps(
            {"number": 366, "headSha": "6bdecd3ba42496455612577460ca91cdb683e5ff", "workflowName": "tests"}
        ),
    }
    try:
        return table[tuple(args)]
    except KeyError:
        raise RuntimeError("unknown") from None


def test_a_sound_prompt_passes_every_check():
    rows = lint_prompt.lint(PROMPT, runner=recorded)
    assert all(r.ok for r in rows), lint_prompt.table(rows)


@pytest.mark.parametrize(
    "prompt, check",
    [
        (PROMPT.replace("main @ e18e190", "main @ 93baa62"), "main @"),
        (PROMPT.replace(", `git worktree list`", ""), "WHERE YOU RUN"),
        (PROMPT.replace(" and `python tools/stream.py where`", ""), "WHERE YOU RUN"),
        (PROMPT + "\nOne more line.\n", "END line"),
        (PROMPT.replace("ITEM T1: the state dump.", "\n".join(f"ITEM X{i}: item {i}." for i in range(6))), "BUILD ITEMS"),
        (PROMPT.replace("stop on anything", "start an idle session, stop on anything"), "idle"),
        (PROMPT.replace("the state dump.", "the state dump, [MAIN_SHA]."), "placeholder"),
        (PROMPT.replace("- Open points: decision 101.\n", ""), "decisions 100 and 101"),
        (PROMPT.replace("ITEM T1: the state dump.", "ITEM T1: the state dump, " + "word " * 1250), "words"),
        (
            PROMPT.replace(
                "- Each real-input run and full gate starts itself once 5 minutes pass with no mouse or keyboard input (decision 215's idle-input check).\n", ""
            ),
            "idle-input check",
        ),
        (PROMPT.replace("- One point.\n", "".join(f"- Point {n}.\n" for n in range(6))), "OPEN POINTS"),
        (
            PROMPT.replace("- Open points: decision 101.\n", "- Open points: decision 101.\n- HEAD's run green (`gh run list --commit <sha>`).\n"),
            "tests workflow",
        ),
    ],
    ids=[
        "a stale main sha",
        "a missing guard command",
        "no stream check (B11)",
        "a line after END",
        "six items",
        "an idle session",
        "a placeholder",
        "no decision 101",
        "over 1,200 words",
        "no idle-input check (M-F, M-H)",
        "six open-point lines (M-F)",
        "a run list of every workflow (M-I)",
    ],
)
def test_each_planted_fault_fails_its_check(prompt, check):
    rows = lint_prompt.lint(prompt, runner=recorded)
    bad = [r for r in rows if not r.ok]
    assert bad and any(check in r.claim for r in bad), lint_prompt.table(rows)


def test_decision_215s_idle_input_check_is_not_an_idle_session():
    """M-F: the 30-second warning's successor (decision 215, item M-H) is named in prompts; the word stays refused
    anywhere else."""
    named = PROMPT.replace("ITEM T1: the state dump.", "ITEM T1: the state dump, with R1's idle-input check and an idle input wait.")
    assert all(r.ok for r in lint_prompt.lint(named, runner=recorded)), lint_prompt.table(lint_prompt.lint(named, runner=recorded))
    session = named.replace("an idle input wait", "an idle session")
    assert [r.ok for r in lint_prompt.lint(session, runner=recorded) if r.claim == "no idle session"] == [False]


def test_a_commit_subject_the_header_quotes_is_not_an_idle_session():
    """M5 (session PL27): ``make_prompt`` quotes HEAD's commit subject in the header word for word, and PL27's read
    "the idle Command panel's room given back"; the header is the prompt's provenance, not an instruction, so the
    check reads the body below it. The word stays refused in the body."""
    quoted = PROMPT.replace("| Step: harness build session B", '| Step: harness build session B ("P2: the idle Command panel\'s room given back")')
    assert [r.ok for r in lint_prompt.lint(quoted, runner=recorded) if r.claim == "no idle session"] == [True]
    in_body = quoted.replace("stop on anything", "start an idle session, stop on anything")
    assert [r.ok for r in lint_prompt.lint(in_body, runner=recorded) if r.claim == "no idle session"] == [False]


def test_a_digest_run_named_in_the_header_fails_its_row():
    """Decision 235 (item M-I): the header's run must be the tests workflow's; a digest run on the same sha is not."""

    def digest(args):
        if args[:3] == ["gh", "run", "view"]:
            return json.dumps({"number": 366, "headSha": "6bdecd3ba42496455612577460ca91cdb683e5ff", "workflowName": "upstream-digest"})
        return recorded(args)

    rows = [r for r in lint_prompt.lint(PROMPT, runner=digest) if r.claim.startswith("run 366")]
    assert rows and not rows[0].ok and "not tests" in rows[0].detail, lint_prompt.table(rows)
