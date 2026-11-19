"""The session brief, ``tools/session_brief.py`` (chunk 6 item M-E), headless, on a temporary git repository: the
statements it makes, the parts it cannot read, the hook form that never blocks, and its registration as a SessionStart
hook in exec form; and its Read first list (item M-R4): each part's text on a made repository, the command's short
line with the list kept whole in its file, and the list's size on this repository's own files."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
TOOLS = REPO / "tools"
sys.path.insert(0, str(TOOLS))


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


brief = load("session_brief", TOOLS / "session_brief.py")


def git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd, capture_output=True, text=True, check=True)
    return proc.stdout.strip()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def repo(tmp_path) -> Path:
    """A main checkout on branch ``work`` with an upstream it is one commit ahead of, and every file the brief reads."""
    main = tmp_path / "jjcad"
    write(
        main / "docs" / "streams.md",
        f"# Streams\n\nMain checkout: `{main.resolve()}`\n\n| Name | Branch | Worktree | Owned paths | State | What it is for |\n|---|---|---|---|---|---|\n",
    )
    write(main / ".gitignore", ".gate/\n")
    git(main, "init", "-q", "-b", "work")
    git(main, "add", "-A")
    git(main, "commit", "-q", "-m", "P2: the first commit")
    bare = tmp_path / "origin.git"
    git(tmp_path, "init", "-q", "--bare", str(bare))
    git(main, "remote", "add", "origin", str(bare))
    git(main, "push", "-q", "-u", "origin", "work")
    write(
        main / "docs" / "progress" / "items.json",
        json.dumps(
            {
                "schema": 1,
                "items": [
                    {"id": "B1", "chunk": "c6", "title": "one", "spec": "s", "status": "passed", "sessions": ["A"]},
                    {"id": "M-D", "chunk": "c6", "title": "two", "spec": "s", "status": "in-progress", "sessions": ["M2"]},
                    {"id": "M-E", "chunk": "c6", "title": "three", "spec": "s", "status": "todo"},
                    {"id": "X1", "chunk": "c6", "title": "four", "spec": "s", "status": "blocked", "blocked_by": ["Q2"]},
                ],
                "findings": [],
            }
        ),
    )
    write(
        main / "docs" / "decisions" / "queue.md",
        "# Decision queue\n\n| ID | Asked | Item | Question | Options (recommended first) | Answered | Decision |\n|---|---|---|---|---|---|---|\n"
        "| Q1 | 2026-10-29 15:00 | T1 | an answered one? | (1) yes (recommended); (2) no | 2026-10-29 18:09 | 120 |\n"
        "| Q2 | 2026-10-31 09:00 | X1 | should the selector be drawn pressed? | (1) yes (recommended); (2) no |  |  |\n",
    )
    write(
        main / "docs" / "progress" / "log.md",
        "# Progress log\n\n- 2026-10-30 23:50 nightly 2026-10-30 (night 20261030-2350): deep (passed, 10 s); 0 defect(s)\n",
    )
    write(
        main / ".gate" / "nightly" / "nights.jsonl",
        json.dumps({"night": "20261030-2350", "day": "2026-10-30", "line": "- ...", "defects": []})
        + "\n"
        + json.dumps({"night": "20261031-2350", "day": "2026-10-31", "line": "- ...", "defects": [{"step": "deep", "key": "k"}]})
        + "\n"
        + json.dumps({"night": "20261101-0001", "day": "2026-11-01", "defects": []})  # no line: items.py never folds it
        + "\n",
    )
    write(
        main / "docs" / "progress" / "handoff.md",
        "# Hand-off note: session M1\n\nThe last session's state.\n\n## State\n\n- Branch work; M-A passed.\n- M-B passed.\n",
    )
    git(main, "add", "-A")
    git(main, "commit", "-q", "-m", "P2: the second commit, unpushed")
    tree = git(main, "rev-parse", "HEAD^{tree}")
    write(
        main / ".gate" / "records" / f"{tree}.json",
        json.dumps(
            {
                "tree": tree,
                "levels": {
                    "quick": {"level": "quick", "count": 40, "seconds": 24.1, "date": "2026-10-31T12:12:41"},
                    "full": {"level": "full", "count": 1868, "seconds": 492.3, "date": "2026-10-31T12:22:02"},
                },
            }
        ),
    )
    return main


def test_the_brief_states_the_repository_s_state_in_plain_sentences(repo):
    text = brief.brief(repo)
    assert "Branch work at " in text and ": P2: the second commit, unpushed" in text
    assert "HEAD is 1 commit(s) ahead of and 0 behind origin/work." in text
    assert f"WHERE YOU RUN (tools/stream.py where): main checkout {repo.resolve()} on work" in text
    assert (
        "The latest gate record for HEAD's tree " in text
        and ": full passed, 1868 tests in 492.3 s on 2026-10-31T12:22:02 (levels recorded: full, quick)." in text
    )
    assert "Items (docs/progress/items.json): 1 passed; in-progress: M-D (session M2); blocked: X1; todo: M-E." in text
    assert (
        "Open queue rows for Dwayne: 1" in text
        and "  Q2 (item X1): should the selector be drawn pressed?" in text
        and "Q1" not in text.split("Open queue rows")[1].split("\n")[1]
    )
    assert "No gate run holds .gate/run.lock." in text
    assert "Nightly runs not yet folded into the progress log (tools/items.py folds them at its next event): 20261031-2350 (2026-10-31, 1 defect(s))." in text
    assert "20261101-0001" not in text, "a night without its line, which items.py never folds, is listed as pending"
    assert "The first lines of docs/progress/handoff.md:" in text and "  # Hand-off note: session M1" in text and "  - M-B passed." in text
    assert "Could not read" not in text, text
    # pushed, the branch is level; with the upstream unset, the brief says so rather than guessing
    git(repo, "push", "-q", "origin", "work")
    assert "HEAD is level with origin/work." in brief.brief(repo)
    git(repo, "branch", "--unset-upstream")
    assert "HEAD has no upstream branch: nothing is pushed yet, or the branch is not tracking origin." in brief.brief(repo)


def test_a_held_run_lock_names_its_level_and_pid_and_a_stale_one_is_said_to_be_stale(repo):
    write(repo / ".gate" / "run.lock", json.dumps({"pid": os.getpid(), "level": "full", "start": "2026-10-31T13:00:00"}))
    text = brief.brief(repo)
    assert f"A gate run holds .gate/run.lock: level full, pid {os.getpid()}, started 2026-10-31T13:00:00; the edit guard blocks edits until it ends." in text
    write(repo / ".gate" / "run.lock", json.dumps({"pid": 2**22 + 7, "level": "quick", "start": "2026-10-30T13:00:00"}))
    assert f".gate/run.lock is left over from pid {2**22 + 7} (level quick, started 2026-10-30T13:00:00), which is not running: a stale lock." in brief.brief(
        repo
    )


def test_a_part_it_cannot_read_is_one_line_and_the_rest_is_still_there(repo):
    write(repo / "docs" / "progress" / "items.json", "{not json")
    (repo / "docs" / "progress" / "handoff.md").unlink()
    (repo / "docs" / "decisions" / "queue.md").unlink()
    text = brief.brief(repo)
    assert "Could not read the items: " in text
    assert "No hand-off note (docs/progress/handoff.md)." in text and "No decision queue file (docs/decisions/queue.md)." in text
    assert "Branch work at " in text and "No gate run holds .gate/run.lock." in text
    # no record for HEAD's tree: said, not an error
    for record in (repo / ".gate" / "records").glob("*.json"):
        record.unlink()
    assert "No gate record for HEAD's tree " in brief.brief(repo) and "the tree has not passed a gate level since its last change." in brief.brief(repo)
    # no repository at all: one line per part, exit 0, still a brief
    text = brief.brief(repo.parent / "nowhere")
    assert text.count("Could not read ") >= 4 and f"Could not read the branch and HEAD: no folder {repo.parent / 'nowhere'}" in text


def test_the_brief_says_which_jj_cad_data_folder_the_session_s_processes_get(repo):
    """Decision 361: the hook is started as the session's shells are, so its environment is theirs, and the brief
    says whether a ``python -m jjcad`` started in this session writes to the build's folder or to Dwayne's own."""
    build = r"C:\Users\dwayn\Documents\jjcad\.gate\appdata"
    assert brief.data_folder(repo, {"JJCAD_DATA_DIR": build}) == [f"JJ CAD's data folder for this session's processes: {build}, the build's (decision 361)."]
    unset = brief.data_folder(repo, {})
    assert len(unset) == 1 and "not set" in unset[0] and "Dwayne's own" in unset[0], unset
    other = brief.data_folder(repo, {"JJCAD_DATA_DIR": "appdata"})
    assert len(other) == 1 and "not a checkout's `.gate/appdata`" in other[0], other
    assert "JJ CAD's data folder for this session's processes: " in brief.brief(repo)


def test_the_hook_form_prints_the_brief_as_session_start_context_and_exits_0_on_any_error(repo, capsys, monkeypatch):
    monkeypatch.setattr("sys.stdin", __import__("io").StringIO('{"session_id": "s", "hook_event_name": "SessionStart"}'))
    assert brief.main(["--hook"], repo) == 0
    out = json.loads(capsys.readouterr().out)
    context = out["hookSpecificOutput"]
    assert (
        context["hookEventName"] == "SessionStart"
        and "Branch work at " in context["additionalContext"]
        and "Open queue rows for Dwayne: 1" in context["additionalContext"]
    )
    # the brief itself raising (a fault of the tool, not of a part) still exits 0 with one line
    monkeypatch.setattr(brief, "brief", lambda repo, now=None: (_ for _ in ()).throw(RuntimeError("the tool broke")))
    monkeypatch.setattr("sys.stdin", __import__("io").StringIO("{}"))
    assert brief.main(["--hook"], repo) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["hookSpecificOutput"]["additionalContext"] == "The session brief could not run: the tool broke\n"
    # the plain form prints the text
    monkeypatch.undo()
    assert brief.main([], repo) == 0
    assert capsys.readouterr().out.startswith("JJ CAD session brief (")


def test_the_hook_is_registered_at_session_start_in_exec_form_with_the_venv_s_python():
    settings = json.loads((REPO / ".claude" / "settings.json").read_text(encoding="utf-8"))
    starts = settings["hooks"]["SessionStart"]
    hooks = [h for entry in starts for h in entry["hooks"]]
    hook = next((h for h in hooks if h.get("args", [None])[0] == "${CLAUDE_PROJECT_DIR}/tools/session_brief.py"), None)
    assert hook is not None, "no SessionStart hook runs tools/session_brief.py"
    assert (
        hook["type"] == "command"
        and hook["command"] == "${CLAUDE_PROJECT_DIR}/.venv/Scripts/python.exe"
        and hook["args"] == ["${CLAUDE_PROJECT_DIR}/tools/session_brief.py", "--hook"]
    )
    assert hook.get("onFailure") != "block", "the brief must never block a session"
    # and the real tool runs on this repository as the hook would, exit 0
    proc = subprocess.run(
        [sys.executable, str(TOOLS / "session_brief.py"), "--hook"],
        input="{}",
        capture_output=True,
        text=True,
        cwd=REPO,
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(REPO)},
    )
    assert proc.returncode == 0, proc.stderr
    context = json.loads(proc.stdout)["hookSpecificOutput"]["additionalContext"]
    # the where line's prefix only: on the hosted runner (D:\a\jjcad\jjcad) and in a side-stream worktree the line is
    # not "main checkout ..." (run 456); that wording is tested on the temporary repository above
    assert "Branch " in context and "WHERE YOU RUN (tools/stream.py where): " in context and "Items (docs/progress/items.json):" in context
    assert "Could not read tools/stream.py where" not in context, context


READ_CAP = 55_000  # characters: the Read tool returns only the head of a file past 25,000 tokens, about 60,000 characters
# at the 2.36 characters a token measured on the list (M-R4's round 2); the list and each file it names stay under this
READ_FIRST_BUDGET = 40_000  # characters: item M-R4 (decisions 325, 340), the list itself, the two KB files read beside it
KB_FILES = ("docs/kb/INDEX.md", "docs/kb/07-tricky-code-solutions.md")
WHOLE = ("docs/decisions/queue.md", "docs/progress/handoff.md", *KB_FILES)
TRAP = "a trap line of the tricky-code index\n" * 1100  # about 40,000 characters: past the 30,000 a command's output may carry


def made_repo(tmp_path: Path) -> Path:
    """A repository holding only what the Read first list reads, each part with text inside it and text beside it."""
    files = {
        "STATUS.md": "# JJ CAD status\n\n## Build session X1 hand-off (2026-01-01)\n\nthe older section\n\n"
        "## Build session X2 hand-off (2026-01-02)\n\nthe last section\n\n| a | b |\n|---|---|\n\n"
        "## Moved at session X2's hand-off: old notes\n\nthe moved notes\n\n## Next step\n\nthe next step\n",
        "docs/progress/handoff.md": "".join(f"note line {n:02d}\n\n" for n in range(1, 15)),
        "docs/progress/items.json": json.dumps({"items": [
            {"id": "X1", "chunk": "phase-2-5", "spec": "docs/specs/phase-2-5.md#x1", "status": "in-progress"},
            {"id": "Y1", "chunk": "phase-3-chunk-1", "spec": "docs/specs/phase-3-chunk-1.md#y1", "status": "todo"},
        ]}),
        "docs/specs/phase-2-5.md": "# SPEC\n\n### X1. The item (route B)\n\nthe item's own text\n\n### X2. Another\n\nanother item's text\n",
        "docs/specs/phase-3-chunk-1.md": "### Y1. A later item\n\nthe later item's text\n",
        "docs/decisions/queue.md": "| ID | Asked | Item | Question | Options | Answered |\n|---|---|---|---|---|---|\n"
        "| Q1 | 2026-01-01 10:00 | X1 | an open question | (1) yes |  |\n| Q2 | 2026-01-01 10:00 | X1 | an answered question | (1) yes | 2026-01-02: yes |\n",
        "ROADMAP.md": "### Phase 2.5: Engine\n\n**Features**\n\na feature line\n\n**Tests**\n\n- a test of 2.5\n\n**Pass criteria**\n\n- a pass line of 2.5\n\n"
        "**Hands-on script steps**\n\na hands-on line\n\n### Phase 3: Leather\n\n**Tests:** an inline test of 3\n**Pass criteria:** an inline pass line of 3\n**Sessions:** a session line\n",
        "docs/kb/INDEX.md": "# The KB's index\n\nthe index's own text\n",
        "docs/kb/07-tricky-code-solutions.md": "# Tricky code\n\n" + TRAP,
    }
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def test_the_read_first_list_holds_each_part_s_own_text_and_nothing_beside_it(tmp_path):
    # item M-R4's review, major 2: the content, not the labels: the last session's hand-off section (never a later
    # "moved at ... hand-off" note: round 2's note), the Next step, the hand-off note past the brief's first 12 lines, the
    # item's SPEC section, the queue's open row, the phase's tests and pass criteria in both of ROADMAP's forms; and the
    # two KB files named to be read whole beside it (round 2's major), the list ending on its end line
    repo = made_repo(tmp_path)
    text = brief.read_first(repo, ["X1"])
    assert "the last section" in text and "the older section" not in text and "the moved notes" not in text and "the next step" in text
    assert "note line 13" in text and "note line 14" in text and "note line 12" not in text
    assert "the item's own text" in text and "another item's text" not in text
    assert "an open question" in text and "an answered question" not in text
    assert "a test of 2.5" in text and "a pass line of 2.5" in text and "a feature line" not in text and "a hands-on line" not in text
    assert all(name in text for name in KB_FILES) and "a trap line" not in text and "the index's own text" not in text
    assert text.rstrip().splitlines()[-1] == brief.READ_FIRST_END, "the list does not end on its end line"
    later = brief.read_first(repo, ["Y1"])  # Phase 3's inline form, as ROADMAP writes it from Phase 6 on too
    assert "an inline test of 3" in later and "an inline pass line of 3" in later and "a session line" not in later


def test_the_read_first_command_prints_a_short_line_and_keeps_the_list_whole_in_its_file(tmp_path, capsys):
    # item M-R4's review, blocker 1: a command's output reaches a session cut at 30,000 characters, so the list is kept
    # in .gate/read-first.md and the command prints where it is, each part's size and the two KB files to read whole;
    # a file left from an earlier run goes first (round 2's note: a stale list is never read as today's)
    repo = made_repo(tmp_path)
    (repo / ".gate").mkdir()
    (repo / brief.READ_FIRST_OUT).write_text("a stale list\n", encoding="utf-8")
    assert brief.main(["--read-first", "X1"], repo=repo) == 0
    printed = capsys.readouterr().out
    kept = (repo / brief.READ_FIRST_OUT).read_text(encoding="utf-8")
    assert len(printed) < 2000 and "a trap line" not in printed, f"the command printed {len(printed)} characters"
    assert brief.READ_FIRST_OUT.as_posix() in printed and all(name in printed for name in KB_FILES), printed
    assert "a stale list" not in kept and kept.rstrip().splitlines()[-1] == brief.READ_FIRST_END


def test_the_read_first_list_and_each_file_it_names_are_read_whole_within_the_read_tool_s_cap():
    # item M-R4: CLAUDE.md's Read first list, its content unchanged, only how much of it enters: STATUS.md's Next step
    # and last hand-off section, the hand-off note past the brief's own first lines, the items' SPEC sections, the
    # queue's open rows, ROADMAP.md's current phase's tests and pass criteria (decision 151); the KB's index and the
    # tricky-code index each read whole beside it (the item's guard: a known trap is never missed). The list and each
    # of the two files under the Read tool's cap (round 2's major). On this repository's own files.
    text = brief.read_first(REPO, ["E5f", "M-R4"])
    for part in ("STATUS.md, Next step", "STATUS.md, the last hand-off", "docs/progress/handoff.md", "### E5f.", "### M-R4.", "docs/decisions/queue.md",
                 "ROADMAP.md, Phase 2.5", "**Tests**", "**Pass criteria**", *KB_FILES):
        assert part in text, f"the Read first text lacks {part!r}"
    for fallback in ("(no Next step section)", "(no hand-off section)", "(no section)", "(not found)"):
        assert fallback not in text, f"the Read first text fell back: {fallback}"
    sections = brief._sections((REPO / "STATUS.md").read_text(encoding="utf-8"), "## ")
    phase = next(body for heading, body in brief._sections((REPO / "ROADMAP.md").read_text(encoding="utf-8"), "### ") if heading.startswith("### Phase 2.5:"))
    before = sum(len(body) for heading, body in sections[-2:]) + len(phase) + sum(len((REPO / p).read_text(encoding="utf-8")) for p in WHOLE)
    sizes = {name: len((REPO / name).read_text(encoding="utf-8")) for name in KB_FILES}
    print(f"\nread first: {len(text)} characters, budget {READ_FIRST_BUDGET}; the two KB files {sizes}, each under {READ_CAP}; the same parts read whole: about {before}")
    assert len(text) <= READ_FIRST_BUDGET, f"the Read first text is {len(text)} characters, over its budget of {READ_FIRST_BUDGET}"
    assert all(size <= READ_CAP for size in sizes.values()), f"a KB file is past the Read tool's cap: {sizes}"
