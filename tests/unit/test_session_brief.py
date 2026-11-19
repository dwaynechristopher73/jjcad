"""The session brief, ``tools/session_brief.py`` (chunk 6 item M-E), headless, on a temporary git repository: the
statements it makes, the parts it cannot read, the hook form that never blocks, and its registration as a SessionStart
hook in exec form."""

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


READ_FIRST_BUDGET = 75_000  # characters: item M-R4 (decisions 325, 340), the Read first list at a session's setup
WHOLE = ("docs/decisions/queue.md", "docs/progress/handoff.md", "docs/kb/INDEX.md", "docs/kb/07-tricky-code-solutions.md")


def test_the_read_first_list_enters_a_session_within_its_budget_every_part_there_and_the_tricky_code_index_whole():
    # item M-R4: CLAUDE.md's Read first list, its content unchanged, only how much of it enters: STATUS.md's Next step
    # and last hand-off section, the hand-off note past the brief's own first lines, the items' SPEC sections, the
    # queue's open rows, ROADMAP.md's current phase's tests and pass criteria (decision 151), the KB's index and the
    # tricky-code index whole (the item's guard: a known trap is never missed). On this repository's own files.
    text = brief.read_first(REPO, ["E5f", "M-R4"])
    for part in ("STATUS.md, Next step", "STATUS.md, the last hand-off", "docs/progress/handoff.md", "### E5f.", "### M-R4.", "docs/decisions/queue.md",
                 "ROADMAP.md, Phase 2.5", "**Tests**", "**Pass criteria**", "docs/kb/INDEX.md", "docs/kb/07-tricky-code-solutions.md"):
        assert part in text, f"the Read first text lacks {part!r}"
    assert (REPO / "docs/kb/07-tricky-code-solutions.md").read_text(encoding="utf-8").strip() in text, "the tricky-code index is not whole"
    status = (REPO / "STATUS.md").read_text(encoding="utf-8")
    roadmap = (REPO / "ROADMAP.md").read_text(encoding="utf-8")
    phase = roadmap[roadmap.index("### Phase 2.5"):roadmap.index("### Phase 3:")]
    before = len(status[status.rindex("hand-off (2026") - 40:]) + len(phase) + sum(len((REPO / p).read_text(encoding="utf-8")) for p in WHOLE)
    print(f"\nread first: {len(text)} characters (the same parts read whole: about {before}); budget {READ_FIRST_BUDGET}")
    assert len(text) <= READ_FIRST_BUDGET, f"the Read first text is {len(text)} characters, over its budget of {READ_FIRST_BUDGET}"
