"""``tools/make_prompt.py`` (chunk 6 item M-C), headless: the next session's prompt built in a temporary repository from
the template, ``items.json``, the SPEC, the decisions file and the hand-off note against recorded ``git`` and ``gh``
output, and linted; five items at most with the rest named as left, fewer when the word limit would be passed; a
hand-off note or template with a placeholder refused; ``tools/lint_prompt.py`` refusing a prompt over its word limit.
Item M-F (decision 218): the standing rules reach the decisions file's last number, the idle-input line (the 30-second line before M-H), the open points
capped at five lines after the items, the merge block with the chunk's last open items, new decisions from the planner
chat's file, and a hand edit caught by the body's digest, each checked by the linter."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
spec = importlib.util.spec_from_file_location("make_prompt", REPO / "tools" / "make_prompt.py")
make_prompt = importlib.util.module_from_spec(spec)
sys.modules["make_prompt"] = make_prompt
spec.loader.exec_module(make_prompt)
lint_prompt = sys.modules["lint_prompt"]

MAIN = "e18e190a1b2c3d4e5f60718293a4b5c6d7e8f901"
HEAD = "3eb88f84f2e533120c24a17ff8ae987568565294"
RUN = {"number": 441, "databaseId": 41204625027, "status": "completed", "conclusion": "success"}
IDS = ("M-C", "M-D", "M-E", "D1", "D2", "D3", "D4")
OPT_IN = "Dwayne: I opt in to the Workflow tool in this session for item-check and fault-hunt."
TEMPLATE = (
    OPT_IN
    + """
{{HEADER}}

WHERE YOU RUN. This PC's checkout, {{ROUTE}}. Print `pwd`, `python -c "import platform; print(platform.platform())"`, `git remote -v`, `git worktree list` and `.venv\\Scripts\\python.exe tools/stream.py where`; stop on anything but this PC's checkout.

SETUP. `git status -sb` clean; `python tools/public_guard.py hooks check`; `python tools/gate.py quick`.

ROLE AND GOAL. You are JJ CAD build session {{SESSION}} on {{BRANCH}}; the report goes to .gate\\session-{{SESSION_LOWER}}-report.md, also committed as `docs/progress/reports/session-{{SESSION_LOWER}}-report.md`.

{{DECISIONS}}

BUILD ITEMS (SPEC `{{SPEC}}`)
{{ITEMS}}

OPEN POINTS (from the last hand-off):
{{OPEN_POINTS}}

STANDING RULES (CLAUDE.md applies in full)
- CLAUDE.md as amended by decisions 99 to 101 and 179 to {{LAST_DECISION}}.
- Push every commit alone by sha (decision 100).
- Open points: decision 101.
- Each real-input run and full gate starts itself once 5 minutes pass with no mouse or keyboard input (decision 215's idle-input check).

{{MERGE}}

END OF PROMPT. If this line did not reach you, STOP.
"""
)
HANDOFF = """# Hand-off: session M1 (2026-10-31)

## State

- M-A and M-B passed; M-C in progress.

## Items left

- M-C, M-D, M-E.

## Open points for Dwayne

- Invariant 6's wording awaits a numbered decision.
- Run 447's ui job ran on a body word.

## Minors decided

- none

## Method changes

- M2: the ui-job words as a commit-guard rule.
"""


def a_repo(tmp_path: Path, words_per_item: int = 20, todo=IDS) -> Path:
    (tmp_path / "docs" / "progress").mkdir(parents=True)
    (tmp_path / "docs" / "specs").mkdir()
    (tmp_path / "docs" / "status").mkdir()
    (tmp_path / "docs" / "prompt-template.md").write_text(TEMPLATE, encoding="utf-8")
    items = [
        {
            "id": i,
            "chunk": "c6",
            "title": f"item {i}",
            "spec": f"docs/specs/c6.md#{i.lower()}",
            "status": "todo" if i in todo else "passed",
            "sessions": [] if i in todo else ["M1"],
        }
        for i in IDS
    ]
    items.insert(0, {"id": "M-B", "chunk": "c6", "title": "done", "spec": "docs/specs/c6.md#m-b", "status": "passed", "sessions": ["M1"]})
    (tmp_path / "docs" / "progress" / "items.json").write_text(json.dumps({"schema": 1, "items": items, "findings": []}), encoding="utf-8")
    sections = "".join(
        f'<a id="{i.lower()}"></a>\n\n### {i}. Item {i}\n\n**ITEM {i}:** '
        + " ".join(f"word{n}" for n in range(words_per_item))
        + f" of {i}.\n\nA second paragraph the prompt leaves out.\n\n- Session: M2.\n\n"
        for i in IDS
    )
    (tmp_path / "docs" / "specs" / "c6.md").write_text("# SPEC\n\n## 8. Items\n\n" + sections, encoding="utf-8")
    (tmp_path / "docs" / "status" / "c6-decisions.md").write_text(
        "# decisions\n\n208. one.\n209. two.\n\n- **S102 (M-B):** a point.\n\n#### Method changes\n\n- **M1 (C5):** Before: a. After: b. Evidence: c. Risk: d. Commit `db73e28`.\n",
        encoding="utf-8",
    )
    (tmp_path / "docs" / "progress" / "handoff.md").write_text(HANDOFF, encoding="utf-8")
    return tmp_path


def recorded(args):
    table = {
        ("git", "rev-parse", "--abbrev-ref", "HEAD"): "phase-2-chunk-6\n",
        ("git", "rev-parse", "origin/main"): MAIN + "\n",
        ("git", "rev-parse", "HEAD"): HEAD + "\n",
        ("git", "rev-list", "--count", "origin/main..HEAD"): "12\n",
        ("git", "log", "-1", "--format=%s", "HEAD"): "P2: chunk 6 M-C review round 1: the header names the closing commit\n",
        ("gh", "run", "list", "--commit", HEAD, "--workflow", "tests.yml", "--json", "number,databaseId,status,conclusion"): json.dumps([RUN]),
        ("git", "merge-base", "--is-ancestor", HEAD[:7], "origin/phase-2-chunk-6"): "",
        ("git", "merge-base", "--is-ancestor", HEAD[:7], "origin/c6"): "",
        ("gh", "run", "view", "41204625027", "--json", "number,headSha,workflowName"): json.dumps({"number": 441, "headSha": HEAD, "workflowName": "tests"}),
    }
    try:
        return table[tuple(args)]
    except KeyError:
        raise RuntimeError(f"unknown: {' '.join(args)}") from None


def test_the_prompt_is_built_from_the_records_with_five_items_and_passes_the_linter(tmp_path):
    repo = a_repo(tmp_path)
    text, notes = make_prompt.build(repo, recorded)
    header = text.splitlines()[1]
    assert (
        header.startswith("[From: tools/make_prompt.py, ")
        and f"main @ {MAIN[:7]}, phase-2-chunk-6 @ {HEAD[:7]}" in header
        and "run 441 (41204625027) on 3eb88f8 green" in header
    )
    assert '("P2: chunk 6 M-C review round 1: the header names the closing commit", run 441' in header and "session M2: M-C, M-D, M-E, D1, D2 |" in header
    assert header.endswith("plus the closing commit on top of it, which carries this prompt and whose own run the setup reads]")
    items = [line for line in text.splitlines() if line.startswith("ITEM ")]
    assert [line.split(":")[0] for line in items] == ["ITEM M-C", "ITEM M-D", "ITEM M-E", "ITEM D1", "ITEM D2"]
    assert items[0].startswith("ITEM M-C: word0 word1") and items[0].endswith(" of M-C.") and "second paragraph" not in text
    assert (
        "DECISIONS. Decisions 1 to 209 stand (`docs/status/c6-decisions.md`), with the session-settled entries S1 to S102 and the method changes M1 to M1 in force."
        in text
    )
    assert (
        "- Invariant 6's wording awaits a numbered decision.\n- Run 447's ui job ran on a body word.\n" in text
        and "- none" not in text.split("OPEN POINTS")[1].split("STANDING")[0]
    )
    assert "session M2 on phase-2-chunk-6; the report goes to .gate\\session-m2-report.md" in text and "SPEC `docs/specs/c6.md`" in text
    assert notes == ["items taken: M-C, M-D, M-E, D1, D2 (5 of 7 todo; 5 at most, under 1200 words)", "items left for a later prompt: D3, D4"]
    assert "MERGE" not in text and "{{" not in text and "\n\n\n" not in text  # items are left, so no merge block and no gap where it would stand
    rows = lint_prompt.lint(text, recorded, repo)
    assert all(r.ok for r in rows), lint_prompt.table(rows)
    assert make_prompt.main(["--out", "out/prompt.md"], repo=repo, runner=recorded) == 0
    assert (repo / "out" / "prompt.md").read_text(encoding="utf-8") == text


def test_an_item_a_session_left_in_progress_comes_first(tmp_path):
    """Method change M4 (session M4 stopped inside X4 under the Redraw fault's stop rule): an item left in progress is
    the next session's first item, before the todo ones, never dropped from the prompt."""
    repo = a_repo(tmp_path, todo=IDS[2:])
    path = repo / "docs" / "progress" / "items.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for item in data["items"]:
        if item["id"] == IDS[1]:
            item.update(status="in-progress", sessions=["M1"])
    path.write_text(json.dumps(data), encoding="utf-8")
    text, notes = make_prompt.build(repo, recorded)
    assert [line.split(":")[0] for line in text.splitlines() if line.startswith("ITEM ")] == [f"ITEM {i}" for i in IDS[1:6]]
    assert notes[0].startswith(f"items taken: {', '.join(IDS[1:6])} (5 of 6 todo")


def test_fewer_items_are_taken_when_the_word_limit_would_be_passed(tmp_path):
    repo = a_repo(tmp_path, words_per_item=400)
    text, notes = make_prompt.build(repo, recorded)
    assert [line.split(":")[0] for line in text.splitlines() if line.startswith("ITEM ")] == ["ITEM M-C", "ITEM M-D"]
    assert notes[0].startswith("items taken: M-C, M-D (2 of 7 todo") and notes[1] == "items left for a later prompt: M-E, D1, D2, D3, D4"
    assert "session M2: M-C, M-D |" in text.splitlines()[1]  # the header names the items taken, not the five
    assert lint_prompt.word_count(text) <= lint_prompt.MAX_WORDS
    one = a_repo(tmp_path / "one", words_per_item=1500)  # one item always goes in, over the limit, and the linter says so
    text, _notes = make_prompt.build(one, recorded)
    assert [r.ok for r in lint_prompt.lint(text, recorded) if "words" in r.claim] == [False]


def test_a_hand_off_note_or_template_with_a_placeholder_is_refused_and_so_is_an_item_without_its_spec_section(tmp_path):
    repo = a_repo(tmp_path)
    (repo / "docs" / "progress" / "handoff.md").write_text(HANDOFF + "- TODO\n", encoding="utf-8")
    with pytest.raises(make_prompt.PromptError, match="handoff.md holds a placeholder marker \\(TODO\\)"):
        make_prompt.build(repo, recorded)
    assert make_prompt.main(["--out", "out/prompt.md"], repo=repo, runner=recorded) == 1 and not (repo / "out").exists()
    (repo / "docs" / "progress" / "handoff.md").write_text(HANDOFF.replace("## Open points for Dwayne", "## Open points"), encoding="utf-8")
    with pytest.raises(make_prompt.PromptError, match="lacks the section\\(s\\) Open points for Dwayne"):  # never a silent "- none"
        make_prompt.build(repo, recorded)
    (repo / "docs" / "progress" / "handoff.md").write_text(HANDOFF, encoding="utf-8")
    red = lambda args: json.dumps([{**RUN, "conclusion": "failure"}]) if args[:3] == ["gh", "run", "list"] else recorded(args)  # noqa: E731
    with pytest.raises(make_prompt.PromptError, match="run 441 on 3eb88f8 is failure, not green"):
        make_prompt.build(repo, red)
    (repo / "docs" / "prompt-template.md").write_text(TEMPLATE.replace("{{HEADER}}", "[From: planner | main @ <sha>]"), encoding="utf-8")
    with pytest.raises(make_prompt.PromptError, match="prompt-template.md holds a placeholder marker"):
        make_prompt.build(repo, recorded)
    (repo / "docs" / "prompt-template.md").write_text(TEMPLATE, encoding="utf-8")
    (repo / "docs" / "specs" / "c6.md").write_text("# SPEC\n", encoding="utf-8")
    with pytest.raises(make_prompt.PromptError, match="the SPEC has no section for M-C"):
        make_prompt.build(repo, recorded)


def test_the_session_report_is_committed_in_the_closing_commit(tmp_path):
    """Decision 247 (M3): the report verify_report.py passed is also committed as docs/progress/reports/
    session-<name>-report.md in the closing commit; a template whose prompt would not say so is refused, and the real
    template's prompt names the next session's own file."""
    repo = a_repo(tmp_path)
    (repo / "docs" / "prompt-template.md").write_text(TEMPLATE.replace(", also committed as `docs/progress/reports/session-{{SESSION_LOWER}}-report.md`", ""), encoding="utf-8")
    with pytest.raises(make_prompt.PromptError, match="decision 247"):
        make_prompt.build(repo, recorded)
    real = (REPO / "docs" / "prompt-template.md").read_text(encoding="utf-8")
    (repo / "docs" / "prompt-template.md").write_text(real, encoding="utf-8")
    text = make_prompt.build(repo, recorded)[0]
    assert "docs/progress/reports/session-m2-report.md" in text and "{{" not in text


def test_an_item_from_another_spec_file_is_read_from_that_file(tmp_path):
    repo = a_repo(tmp_path)
    items = json.loads((repo / "docs" / "progress" / "items.json").read_text(encoding="utf-8"))
    for item in items["items"]:
        if item["id"] == "M-D":
            item["spec"] = "docs/specs/c6b.md#m-d"
    (repo / "docs" / "progress" / "items.json").write_text(json.dumps(items), encoding="utf-8")
    (repo / "docs" / "specs" / "c6b.md").write_text(
        "# SPEC 6b\n\n### M-D. Elsewhere\n\n**M-D. Elsewhere.** The older bold form, read from the other file.\n", encoding="utf-8"
    )
    text, _notes = make_prompt.build(repo, recorded)
    assert "ITEM M-D: The older bold form, read from the other file." in text


def test_the_next_session_name_follows_the_last_one_and_no_todo_item_is_refused(tmp_path):
    assert make_prompt.next_session([{"sessions": ["C6"]}, {"sessions": ["M1", "M1-step0"]}]) == "M2"
    assert make_prompt.next_session([{"sessions": ["C5"]}, {"sessions": ["C6"]}]) == "C7"
    assert make_prompt.next_session([]) == "A2"
    repo = a_repo(tmp_path, todo=())
    with pytest.raises(make_prompt.PromptError, match="no item with status todo"):
        make_prompt.build(repo, recorded)


def test_the_next_session_name_follows_the_latest_session_not_the_last_item_in_the_list():
    """PP15's hand-off named the next session PP14: M-R4, started by PP12 and PP13 and open again, stands after E5d
    (PP15) in items.json's order, and the name was taken from the list's last item with a session."""
    items = [{"sessions": ["PP14"]}, {"sessions": ["PP15"]}, {"sessions": ["PP12", "PP13"]}]
    assert make_prompt.next_session(items) == "PP16"
    assert make_prompt.next_session([{"sessions": ["PL30"]}, {"sessions": ["PP1"]}, {"sessions": ["PL12"]}]) == "PP2"
    assert make_prompt.next_session([{"sessions": ["B"]}, {"sessions": ["B2", "C-step0"]}]) == "C2"


def test_the_linter_refuses_a_prompt_over_its_word_limit():
    sound = (
        TEMPLATE.replace("{{HEADER}}", f"[From: planner | main @ {MAIN[:7]}]")
        .replace("{{ITEMS}}", "ITEM M-C: a short item.")
        .replace("{{DECISIONS}}", "DECISIONS. Decisions 1 to 209 stand.")
        .replace("{{LAST_DECISION}}", "209")
        .replace("{{OPEN_POINTS}}", "- none")
    )
    for field in ("{{SESSION}}", "{{SESSION_LOWER}}", "{{BRANCH}}", "{{SPEC}}"):
        sound = sound.replace(field, "x")
    rows = lint_prompt.lint(sound, recorded)
    assert all(r.ok for r in rows), lint_prompt.table(rows)
    long = sound.replace("ITEM M-C: a short item.", "ITEM M-C: " + "word " * 1300)
    assert [r.ok for r in lint_prompt.lint(long, recorded) if r.claim == f"under {lint_prompt.MAX_WORDS} words"] == [False]


def merge_section(text: str) -> str:
    return lint_prompt.sections(text).get("MERGE", "")


def set_status(repo: Path, item_id: str, status: str) -> None:
    path = repo / "docs" / "progress" / "items.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    next(i for i in data["items"] if i["id"] == item_id)["status"] = status
    path.write_text(json.dumps(data), encoding="utf-8")


def test_the_close_out_prompt_carries_decision_182s_merge_block(tmp_path):
    """N3: with every item of the branch's chunk passed the prompt is the close-out session's own (chunk 6b's SPEC gives
    the close-out a session and no item): every step PASS and the green run first, the fast-forward pushed by sha, main's
    own run green, any FAIL no merge, and its hand-off makes no prompt, the merge coming after it. The real template
    holds the field and the block keeps the prompt under the linter's limit."""
    repo = a_repo(tmp_path, todo=())
    real = (REPO / "docs" / "prompt-template.md").read_text(encoding="utf-8")
    (repo / "docs" / "prompt-template.md").write_text(real, encoding="utf-8")
    text, notes = make_prompt.build(repo, recorded, session="M9", branch="c6")
    assert [line.split(":")[0] for line in text.splitlines() if line.startswith("ITEM ")] == ["ITEM CLOSE-OUT"]
    assert "session M9: CLOSE-OUT |" in text.splitlines()[1] and "SPEC `docs/specs/c6.md`" in text
    block = merge_section(text)
    assert block.startswith("MERGE (decision 182). ")
    for words in (
        "Every item of c6 has passed",
        "whole hands-on script",
        "`python tools/handson_check.py --all`",
        "this hand-off makes no prompt",
        "every step PASS",
        "closing commit's run green",
        "`git merge --ff-only c6`",
        ":refs/heads/main`",
        "`main`'s own run green",
        "`python tools/run_count.py",
        "Any FAIL: no merge, the defect becomes an item, and that hand-off makes the next prompt",
    ):
        assert words in block, words
    assert text.index("HAND-OFF.") < text.index("MERGE (decision 182)") < text.index("END OF PROMPT")
    assert "{{" not in text and "\n\n\n" not in text
    assert notes == ["no build item is left in c6: the close-out's prompt, with decision 182's merge block"]
    rows = lint_prompt.lint(text, recorded, repo)
    assert all(r.ok for r in rows), lint_prompt.table(rows)


def test_both_merge_blocks_run_decision_333s_deep_steps_before_the_merge():
    """Decision 333 (S71): a close-out runs the deep steps by event before its merge: mutation's wider net on every core
    module changed since `main`, the deep property run, the random-order run and the importer fuzz, through
    `tools/nightly.py`'s entry point by step, which keeps the session's mark; each step's result is in the report."""
    for block in (make_prompt.MERGE_BLOCK, make_prompt.MERGE_BLOCK_LAST):
        for words in (
            "the deep steps by event (decision 333)",
            "`python tools/nightly.py --only mutation,property,random,fuzz --since main`",
            "each step's result in your report",
        ):
            assert words in block, words
        assert block.index("decision 333") < block.index("`git checkout main`")


def test_the_merge_block_goes_with_the_chunks_last_open_items(tmp_path):
    """Decision 218 (M-F; S14 had the close-out's prompt alone carry it): a prompt that holds every open item of its chunk
    carries decision 182's merge block, worded for the case: the close-out run here once the items pass and the context
    leaves room, else the hand-off as usual. An item left out by the limit, or a blocked one, leaves the block out; the
    linter checks both ways against items.json."""
    repo = a_repo(tmp_path, todo=IDS[-2:])
    text, notes = make_prompt.build(repo, recorded)
    assert [line.split(":")[0] for line in text.splitlines() if line.startswith("ITEM ")] == ["ITEM D3", "ITEM D4"]
    block = merge_section(text)
    assert block.startswith("MERGE (decision 182). This prompt holds every open item of c6 as it was made.")
    for words in (
        "Once `python tools/items.py list` shows every item of c6 passed (the planner chat's edits may add some)",  # read at run time (review)
        "context leaves room",
        "`git merge --ff-only phase-2-chunk-6`",
        ":refs/heads/main`",
        "Any FAIL: no merge",
        "No room, or an item still open: hand off as usual",
    ):
        assert words in block, words
    assert text.index("STANDING RULES") < text.index("MERGE (decision 182)") < text.index("END OF PROMPT") and "\n\n\n" not in text
    assert all(r.ok for r in lint_prompt.lint(text, recorded, repo)), lint_prompt.table(lint_prompt.lint(text, recorded, repo))
    one = make_prompt.build(repo, recorded, max_items=1)[0]
    assert not merge_section(one) and all(r.ok for r in lint_prompt.lint(one, recorded, repo))
    without = text[: text.index("MERGE (decision 182)")] + "END OF PROMPT. If this line did not reach you, STOP.\n"
    assert [r.ok for r in lint_prompt.lint(without, recorded, repo) if r.claim.startswith("MERGE block")] == [False]
    set_status(repo, "D1", "blocked")
    blocked = make_prompt.build(repo, recorded)[0]
    assert not merge_section(blocked) and all(r.ok for r in lint_prompt.lint(blocked, recorded, repo))
    assert [r.ok for r in lint_prompt.lint(text, recorded, repo) if r.claim.startswith("MERGE block")] == [False]


def test_every_item_passed_gives_the_close_out_prompt_until_the_branch_is_merged(tmp_path):
    repo = a_repo(tmp_path, todo=())
    merged = lambda args: "0\n" if args == ["git", "rev-list", "--count", "origin/main..HEAD"] else recorded(args)  # noqa: E731
    with pytest.raises(make_prompt.PromptError, match="no item with status todo"):
        make_prompt.build(repo, merged, branch="c6")
    with pytest.raises(make_prompt.PromptError, match="no item with status todo"):
        make_prompt.build(repo, recorded, branch="another")  # no item of that branch's chunk
    set_status(repo, "D4", "blocked")
    with pytest.raises(make_prompt.PromptError, match="no item with status todo"):
        make_prompt.build(repo, recorded, branch="c6")


def test_the_branchs_own_chunk_goes_first_so_a_chunk_closes_before_the_next_one_starts(tmp_path):
    """An item of the next chunk on the planner's list neither takes the close-out's place nor rides in a prompt of this
    branch; on a branch with no items of its own the first open item says the chunk."""
    repo = a_repo(tmp_path, todo=())
    path = repo / "docs" / "progress" / "items.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["items"].append({"id": "E1", "chunk": "c7", "title": "next", "spec": "docs/specs/c7.md#e1", "status": "todo"})
    path.write_text(json.dumps(data), encoding="utf-8")
    text, _notes = make_prompt.build(repo, recorded, branch="c6")
    assert [line.split(":")[0] for line in text.splitlines() if line.startswith("ITEM ")] == ["ITEM CLOSE-OUT"] and merge_section(text)
    open_item = a_repo(tmp_path / "open", todo=IDS[-2:])
    path = open_item / "docs" / "progress" / "items.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["items"][-1]["chunk"] = "c7"
    path.write_text(json.dumps(data), encoding="utf-8")
    text, _notes = make_prompt.build(open_item, recorded, branch="c6")
    # D3 is c6's last open item, so its prompt carries the merge block (decision 218)
    assert [line.split(":")[0] for line in text.splitlines() if line.startswith("ITEM ")] == ["ITEM D3"] and merge_section(text)
    assert [line.split(":")[0] for line in make_prompt.build(open_item, recorded, branch="main")[0].splitlines() if line.startswith("ITEM ")] == ["ITEM D3"]


def test_a_template_without_the_merge_line_is_refused(tmp_path):
    repo = a_repo(tmp_path)
    for template in (TEMPLATE.replace("{{MERGE}}\n\n", ""), TEMPLATE.replace("{{MERGE}}\n\n", "{{MERGE}}\n")):
        (repo / "docs" / "prompt-template.md").write_text(template, encoding="utf-8")
        with pytest.raises(make_prompt.PromptError, match="prompt-template.md has no \\{\\{MERGE\\}\\} line"):
            make_prompt.build(repo, recorded)


def rules(text: str) -> str:
    return lint_prompt.sections(text)["STANDING RULES"]


def failed(text: str, repo: Path) -> list[str]:
    return [r.claim for r in lint_prompt.lint(text, recorded, repo) if not r.ok]


def test_the_standing_rules_reach_the_decisions_files_last_number_and_carry_the_idle_input_line(tmp_path):
    """M-F: the range is read from the decisions file, never typed; the linter fails a range short of it and a prompt
    without the idle-input check (decision 215, item M-H); the real template holds both."""
    repo = a_repo(tmp_path)
    text, _notes = make_prompt.build(repo, recorded)
    assert "decisions 99 to 101 and 179 to 209." in rules(text) and "5 minutes pass with no mouse or keyboard input" in rules(text)
    assert not failed(text, repo)
    with (repo / "docs" / "status" / "c6-decisions.md").open("a", encoding="utf-8") as f:
        f.write("\n210. three.\n")
    assert [c for c in failed(text, repo) if c.startswith("STANDING RULES")] == ["STANDING RULES reach decision 210"]
    assert "179 to 210." in rules(make_prompt.build(repo, recorded)[0])
    quiet = text.replace("- Each real-input run and full gate starts itself once 5 minutes pass with no mouse or keyboard input (decision 215's idle-input check).\n", "")
    assert "the idle-input check in the STANDING RULES" in failed(quiet, repo)
    real = (REPO / "docs" / "prompt-template.md").read_text(encoding="utf-8")
    assert "{{LAST_DECISION}}" in real and "5 minutes pass with no mouse or keyboard input" in real and "30 seconds" not in real


def test_the_open_points_are_capped_at_five_lines_after_the_items(tmp_path):
    """M-F: a hand-off with more open points gives four and a line naming where the rest are, so the items keep their
    room; the linter fails six lines, and open points above the items."""
    repo = a_repo(tmp_path)
    many = "".join(f"- Point {n}.\n" for n in range(1, 9))
    (repo / "docs" / "progress" / "handoff.md").write_text(HANDOFF.replace("- Run 447's ui job ran on a body word.\n", many), encoding="utf-8")
    text, _notes = make_prompt.build(repo, recorded)
    points = lint_prompt.sections(text)["OPEN POINTS"].splitlines()[1:]
    points = [p for p in points if p.strip()]
    assert points[:4] == ["- Invariant 6's wording awaits a numbered decision.", "- Point 1.", "- Point 2.", "- Point 3."]
    assert len(points) == 5 and points[4] == '- 5 more line(s) under "Open points for Dwayne" in `docs/progress/handoff.md`.'
    assert not failed(text, repo)
    six = text.replace(points[4], "- Point 4.\n- Point 5.")
    assert "OPEN POINTS: at most 5 lines, after BUILD ITEMS" in failed(six, repo)
    block = "OPEN POINTS (from the last hand-off):\n" + "\n".join(points) + "\n\n"
    above = text.replace(block, "").replace("BUILD ITEMS", block + "BUILD ITEMS", 1)
    assert "OPEN POINTS: at most 5 lines, after BUILD ITEMS" in failed(above, repo)
    unread = text.replace("OPEN POINTS (from the last hand-off):", "OPEN POINTS from the last hand-off:")  # the old heading is no section
    assert "OPEN POINTS: at most 5 lines, after BUILD ITEMS" in failed(unread, repo)


def test_the_open_points_leave_out_the_hand_off_notes_lines_for_the_planner_chat(tmp_path):
    """Item M-R34: a hand-off note's points for the planner chat ask nothing of the session (the planner chat's file
    answers them), so the prompt carries the note's other open points and leaves those out; a note with no other
    point gives "- none"."""
    repo = a_repo(tmp_path)
    planner = "- For the planner chat (S1): a point the planner chat places.\n"
    note = repo / "docs" / "progress" / "handoff.md"
    note.write_text(HANDOFF.replace("- Run 447's ui job", planner + "- Run 447's ui job").replace("on a body word.\n", "on a body word.\n" + planner), encoding="utf-8")
    text, _notes = make_prompt.build(repo, recorded)
    points = [p for p in lint_prompt.sections(text)["OPEN POINTS"].splitlines()[1:] if p.strip()]
    assert points == ["- Invariant 6's wording awaits a numbered decision.", "- Run 447's ui job ran on a body word."], points
    assert not failed(text, repo)
    head, rest = HANDOFF.split("## Open points for Dwayne\n\n")
    note.write_text(head + "## Open points for Dwayne\n\n" + planner + "\n" + rest.split("\n\n", 1)[1], encoding="utf-8")
    text, _notes = make_prompt.build(repo, recorded)
    assert [p for p in lint_prompt.sections(text)["OPEN POINTS"].splitlines()[1:] if p.strip()] == ["- none"]


def test_new_decisions_come_from_the_planner_chats_file(tmp_path):
    """M-F: the planner chat writes its decisions to docs/research/planner-decisions.md; the prompt names those above the
    decisions file's last number and tells the first docs commit to record them, and says so for any added after the
    prompt is made; the standing rules reach the last; a gap in the numbering is refused."""
    repo = a_repo(tmp_path)
    plain, _notes = make_prompt.build(repo, recorded)
    decisions = lint_prompt.sections(plain)["DECISIONS"]
    assert "`docs/research/planner-decisions.md`" in decisions and "above 209" in decisions and "210" not in decisions
    planner = repo / "docs" / "research" / "planner-decisions.md"
    planner.parent.mkdir(parents=True, exist_ok=True)
    planner.write_text("# Planner\n\n## A. Decisions\n\n209. old.\n210. a.\n211. b.\n\n## B. Edits\n\n1. The SPEC.\n", encoding="utf-8")
    text, _notes = make_prompt.build(repo, recorded)
    decisions = lint_prompt.sections(text)["DECISIONS"]
    assert "decisions 210 to 211" in decisions and "above 209" in decisions and '("Decisions 1 to <the last> stand.")' in decisions
    assert "nothing above 209, nothing to do" in decisions and "commits the file" not in decisions  # a recorded file asks for nothing again
    assert "179 to 211." in rules(text) and not failed(text, repo)
    assert "STANDING RULES reach decision 211" in failed(text.replace("179 to 211.", "179 to 209."), repo)  # the planner's last counts
    ignored = (REPO / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "docs/research/planner-decisions.md" in ignored  # a planner write never dirties a session's tree (review)
    dropped = text.replace(decisions, decisions.split(" New decisions")[0])
    assert "DECISIONS name the planner chat's file above 209" in failed(dropped, repo)
    planner.write_text("210. a.\n212. c.\n", encoding="utf-8")
    with pytest.raises(make_prompt.PromptError, match="planner-decisions.md numbers decisions 210, 212 after 209"):
        make_prompt.build(repo, recorded)


def test_a_hand_edit_of_a_generated_prompt_fails_the_linter(tmp_path):
    """Decision 218: after M-F no generated prompt is edited by hand. The header carries the body's digest; any edit
    below it fails the linter, while a prompt the planner chat writes itself has no digest to check."""
    repo = a_repo(tmp_path)
    text, _notes = make_prompt.build(repo, recorded)
    assert lint_prompt.body_digest(text) in text.splitlines()[1]
    assert lint_prompt.body_digest(text.replace("\n", "  \r\n")) == lint_prompt.body_digest(text)  # a CRLF checkout, trailing spaces
    edited = text.replace("ITEM M-D: word0", "ITEM M-D: word0 edited")
    assert failed(edited, repo) == ["no hand edit: the body matches the header's digest"]
    header_only = text.replace("[From: tools/make_prompt.py, ", "[From: tools/make_prompt.py, edited by hand, ")
    assert not failed(header_only, repo)
    assert not [r for r in lint_prompt.lint(TEMPLATE.replace("{{HEADER}}", "[From: planner]"), recorded) if "digest" in r.claim]


def set_items(repo: Path, **changes: dict) -> None:
    """Fields set on items.json's entries by id (a keyword per id; an id with a hyphen through ``**{...}``)."""
    path = repo / "docs" / "progress" / "items.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for item in data["items"]:
        item.update(changes.get(item["id"], {}))
    path.write_text(json.dumps(data), encoding="utf-8")


def route_headings(repo: Path, routes: dict[str, str]) -> None:
    """Each named item's SPEC heading given its route, as the planner chat writes it: ``### E4. Title (route F)``."""
    path = repo / "docs" / "specs" / "c6.md"
    text = path.read_text(encoding="utf-8")
    for item_id, route in routes.items():
        text = text.replace(f"### {item_id}. Item {item_id}\n", f"### {item_id}. Item {item_id} (route {route})\n")
    path.write_text(text, encoding="utf-8")


def taken(text: str) -> list[str]:
    return [line.split(":")[0][len("ITEM ") :] for line in text.splitlines() if line.startswith("ITEM ")]


def test_a_prompt_holds_the_items_of_one_route_and_names_its_model_and_effort(tmp_path):
    """Item M-R1 (decisions 310 and 318): route B is Opus 5.5 at xhigh, C Sonnet 5.5 at high, F Fable 5.2 at its
    default, medium, or at the level an item's entry raises with its reason; an item with no route reads B. A prompt
    takes the first open item's route and level and stops at the first item of another, and names the route's /model
    and /effort in its header for Dwayne and the model and effort in WHERE YOU RUN."""
    repo = a_repo(tmp_path)
    set_items(repo, **{"M-E": {"route": "F"}, "D1": {"route": "F"}, "D2": {"route": "B"}})
    route_headings(repo, {"M-E": "F", "D1": "F", "D2": "B"})
    text, notes = make_prompt.build(repo, recorded)
    assert taken(text) == ["M-C", "M-D"]  # a B item followed by an F item: the prompt holds the B items alone
    assert notes == ["items taken: M-C, M-D (2 of 7 todo; 5 at most, under 1200 words)", "items left for a later prompt: M-E, D1, D2, D3, D4 (M-E is route F at medium: a prompt holds one route at one level)"]
    assert "| Route B: /model claude-opus-5-5, /effort xhigh |" in text.splitlines()[1]
    assert "route B (decision 318): Opus 5.5 (`claude-opus-5-5`) at effort xhigh" in lint_prompt.sections(text)["WHERE YOU RUN"]
    assert not failed(text, repo)
    set_items(repo, **{"M-C": {"status": "passed"}, "M-D": {"status": "passed"}})
    text, notes = make_prompt.build(repo, recorded)
    assert taken(text) == ["M-E", "D1"] and "| Route F: /model claude-fable-5-2, /effort medium |" in text.splitlines()[1]
    assert "route F (decision 318): Fable 5.2 (`claude-fable-5-2`) at effort medium" in lint_prompt.sections(text)["WHERE YOU RUN"]
    assert not failed(text, repo)
    set_items(repo, **{"M-E": {"status": "in-progress", "effort": "high", "effort_reason": "its review found a blocker"}})
    text, notes = make_prompt.build(repo, recorded)
    assert taken(text) == ["M-E"] and "| Route F: /model claude-fable-5-2, /effort high |" in text.splitlines()[1]
    assert "Fable 5.2 (`claude-fable-5-2`) at effort high (raised: its review found a blocker)" in lint_prompt.sections(text)["WHERE YOU RUN"]
    assert notes[1] == "items left for a later prompt: D1, D2, D3, D4 (D1 is route F at medium: a prompt holds one route at one level)"
    assert not failed(text, repo)


def test_a_route_its_spec_heading_does_not_name_or_no_route_at_all_is_refused(tmp_path):
    """Item M-R1: items.json and the SPEC heading carry one route (a heading with none reads B), a route is B, C or F,
    and only a route F item's level is raised, to high or xhigh, with its reason (decision 318)."""
    repo = a_repo(tmp_path)
    set_items(repo, **{"M-C": {"route": "F"}})
    with pytest.raises(make_prompt.PromptError, match="M-C is route F in docs/progress/items.json and route B in its SPEC heading"):
        make_prompt.build(repo, recorded)
    route_headings(repo, {"M-C": "F"})
    assert taken(make_prompt.build(repo, recorded)[0]) == ["M-C"]
    for fields, words in (
        ({"route": "A"}, "M-C has route 'A': a route is B, C or F"),
        ({"route": "F", "effort": "high"}, "M-C's raised level high carries no reason"),
        ({"route": "F", "effort": "low", "effort_reason": "x"}, "M-C carries effort 'low' on route F: a level is raised on route F only, and only to high or xhigh"),
        ({"route": "F", "effort": "medium", "effort_reason": "x"}, "route F runs at medium with no effort in its entry"),
        ({"route": "B", "effort": "high", "effort_reason": "x"}, "M-C carries effort 'high' on route B: a level is raised on route F only"),
        ({"route": "C", "effort": "xhigh", "effort_reason": "x"}, "M-C carries effort 'xhigh' on route C: a level is raised on route F only"),
    ):
        set_items(repo, **{"M-C": fields})
        with pytest.raises(make_prompt.PromptError, match=words):
            make_prompt.build(repo, recorded)
        set_items(repo, **{"M-C": {"route": "F", "effort": None, "effort_reason": None}})
    (repo / "docs" / "prompt-template.md").write_text(TEMPLATE.replace("{{ROUTE}}", "the model decision 294 names"), encoding="utf-8")
    with pytest.raises(make_prompt.PromptError, match="prompt-template.md has no \\{\\{ROUTE\\}\\}"):
        make_prompt.build(repo, recorded)
    real = (REPO / "docs" / "prompt-template.md").read_text(encoding="utf-8")
    assert "{{ROUTE}}" in lint_prompt.sections(real)["WHERE YOU RUN"] and "decision 294 names" not in real


def test_a_template_whose_setup_does_not_check_gits_own_hooks_is_refused(tmp_path):
    """Item M-R31's amendment (j), decision 577: the prompt's SETUP names the hooks check every later session runs."""
    repo = a_repo(tmp_path)
    for template in (TEMPLATE.replace(" `python tools/public_guard.py hooks check`;", ""), TEMPLATE.replace("SETUP. ", "Setup. ")):
        (repo / "docs" / "prompt-template.md").write_text(template, encoding="utf-8")
        with pytest.raises(make_prompt.PromptError, match="SETUP does not name `python tools/public_guard.py hooks check`"):
            make_prompt.build(repo, recorded)
    real = (REPO / "docs" / "prompt-template.md").read_text(encoding="utf-8")
    assert make_prompt.HOOKS_CHECK in lint_prompt.sections(real)["SETUP"]


def test_the_linter_fails_a_prompt_that_mixes_routes_or_names_another_route_in_its_header(tmp_path):
    """Item M-R1: a hand-mixed prompt fails the lint, and so does a header or a WHERE YOU RUN whose route, model or
    effort is not the items' (the header lies outside the body's digest, so only this row catches it)."""
    repo = a_repo(tmp_path)
    set_items(repo, **{"M-E": {"route": "F"}})
    route_headings(repo, {"M-E": "F"})
    text, _notes = make_prompt.build(repo, recorded)
    mixed = text.replace("ITEM M-D:", "ITEM M-E: added by hand.\nITEM M-D:")
    assert "BUILD ITEMS of one route" in failed(mixed, repo)
    row = "the header's route, model and effort are the items' and WHERE YOU RUN's"
    other = text.replace("| Route B: /model claude-opus-5-5, /effort xhigh |", "| Route F: /model claude-fable-5-2, /effort medium |")
    assert failed(other, repo) == [row]
    for header, wanted in (
        ("| Route B: /model claude-fable-5-2, /effort xhigh |", [row]),
        ("| Route B: /model claude-opus-5-5, /effort high |", [row]),
        ("|", [row]),
    ):
        assert failed(text.replace("| Route B: /model claude-opus-5-5, /effort xhigh |", header), repo) == wanted, header
    guard = text.replace("Opus 5.5 (`claude-opus-5-5`) at effort xhigh", "Fable 5.2 (`claude-fable-5-2`) at effort medium")
    assert row in failed(guard, repo)
    route_part = "| Route B: /model claude-opus-5-5, /effort xhigh |"
    second = text.replace(route_part, route_part + " Route F: /model claude-fable-5-2, /effort medium |")  # read first, a second passed unread
    assert failed(second, repo) == [row]
    set_items(repo, **{"M-C": {"route": "Q"}})  # an item the linter cannot place: the header row names that cause
    detail = next(r.detail for r in lint_prompt.lint(text, recorded, repo) if r.claim == row)
    assert detail.startswith("an item's route or level is refused: M-C has route 'Q'"), detail
    set_items(repo, **{"M-C": {"route": "B"}})
    hand = OPT_IN + "\n[From: the planner chat]\n" + "\n".join(text.splitlines()[2:])  # a hand-written prompt: the mix still fails
    assert "BUILD ITEMS of one route" in failed(hand.replace("ITEM M-D:", "ITEM M-E: by hand.\nITEM M-D:"), repo)
    assert row not in failed(hand, repo)


def test_the_start_check_reads_the_header_this_tool_writes(tmp_path):
    """M-R1's review note, M-R2's (moved here from the start check's tests): the start check's header patterns are read
    on this tool's own output, not only on the committed prompt."""
    start_spec = importlib.util.spec_from_file_location("session_start", REPO / "tools" / "session_start.py")
    start = importlib.util.module_from_spec(start_spec)
    sys.modules["session_start"] = start
    start_spec.loader.exec_module(start)
    repo = a_repo(tmp_path)
    first = make_prompt.build(repo, recorded)[0].splitlines()[1]
    found = start.HEADER.match(first)
    assert found and (found["chunk"], found["session"], found["sha"]) == ("c6", "M2", HEAD[:7]), first
    route = start.routes.HEADER_ROUTE.search(first)
    assert route and (route["route"], route["model"], route["effort"]) == ("B", "claude-opus-5-5", "xhigh")


def test_a_made_prompt_opens_with_the_opt_in_line_and_carries_its_header_on_line_2(tmp_path):
    """Decision 537 and 541 (g), item M-R13: the template's first line is Dwayne's opt-in for the Workflow tool, word for
    word, so every made prompt opens with it; the header is the second line, the digest leaves out both, a prompt
    without the line fails the linter, and the start check reads the header there."""
    real = (REPO / "docs" / "prompt-template.md").read_text(encoding="utf-8").splitlines()
    assert real[:2] == [OPT_IN, "{{HEADER}}"], real[:2]
    assert lint_prompt.OPT_IN == OPT_IN
    repo = a_repo(tmp_path)
    text, _notes = make_prompt.build(repo, recorded)
    lines = text.splitlines()
    assert lines[0] == OPT_IN and lines[1].startswith("[From: tools/make_prompt.py, "), lines[:2]
    assert not failed(text, repo)
    assert lint_prompt.body_digest(text) == lint_prompt.body_digest("another first line\n" + "\n".join(lines[1:]))
    assert failed("\n".join(lines[1:]), repo)[:1] == ["first line is decision 537's opt-in"]
    start_spec = importlib.util.spec_from_file_location("session_start", REPO / "tools" / "session_start.py")
    start = importlib.util.module_from_spec(start_spec)
    sys.modules["session_start"] = start
    start_spec.loader.exec_module(start)
    assert start.header_line(text) == lines[1]


def test_a_digest_run_on_head_is_never_read_as_heads_run(tmp_path):
    """Decision 235 (item M-I): gh lists HEAD's digest run first unless asked for the tests workflow; the prompt's run is
    the tests run, and a failed digest run does not stop the prompt."""
    repo = a_repo(tmp_path)
    digest = {"number": 442, "databaseId": 41204625099, "status": "completed", "conclusion": "failure"}

    def ask(args):
        if args[:3] == ["gh", "run", "list"] and "--workflow" not in args:
            return json.dumps([digest, RUN])
        return recorded(args)

    text, _notes = make_prompt.build(repo, ask)
    assert "run 441 (41204625027)" in text and "run 442" not in text, text[:600]


def test_the_prompt_template_and_a_side_streams_venv_install_the_groups_claude_md_names():
    """M23 (the planner chat's note for session PP24): CLAUDE.md's Install row names the install groups (`mcp` since E8,
    decision 303); the prompt template's SETUP and `tools/stream.py`'s new worktree install the same groups, so neither
    a session nor a side stream starts without the MCP add-on's group."""
    groups = re.compile(r'"\.\[([a-z,]+)\]"')
    row = next(line for line in (REPO / "CLAUDE.md").read_text(encoding="utf-8").splitlines() if line.startswith("| Install |"))
    wanted = groups.findall(row)
    assert len(wanted) == 1, row
    for path in ("docs/prompt-template.md", "tools/stream.py"):
        found = groups.findall((REPO / path).read_text(encoding="utf-8"))
        assert found and set(found) == set(wanted), f"{path} installs {found}, CLAUDE.md's Install row {wanted}"
