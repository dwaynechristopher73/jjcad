"""A build session's mark that it is at work in the folder, ``tools/session_mark.py`` (chunk 6b item M-L, decision
269), headless on a temporary folder: the SessionStart hook writes the mark from its input without being asked, a
compaction keeps the start, old marks are pruned, a session releases only its own, the nightly releases its own at the
end of its night, and the hook is registered so that it never blocks a session."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TOOLS = REPO / "tools"
sys.path.insert(0, str(TOOLS))

import nightly  # noqa: E402
import session_mark  # noqa: E402

SESSION = "1b2c3d4e-5f60-4718-8a9b-0c1d2e3f4a5b"


def run_hook(folder: Path, payload: object, session_env: str | None = None) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_SESSION_ID"} | {"CLAUDE_PROJECT_DIR": str(folder), "CLAUDE_PID": "4242"}
    if session_env:
        env["CLAUDE_CODE_SESSION_ID"] = session_env
    return subprocess.run(
        [sys.executable, str(TOOLS / "session_mark.py"), "--hook"],
        input=payload if isinstance(payload, str) else json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=folder,
        env=env,
    )


def test_the_hook_writes_the_starting_sessions_mark_unasked(tmp_path):
    proc = run_hook(tmp_path, {"session_id": SESSION, "hook_event_name": "SessionStart", "source": "startup", "cwd": str(tmp_path)})
    assert proc.returncode == 0 and proc.stdout == "", (proc.returncode, proc.stdout, proc.stderr)
    path = tmp_path / ".gate" / "sessions" / f"{SESSION}.json"
    assert path.is_file(), "the SessionStart hook left no mark in .gate/sessions"
    mark = session_mark.read_mark(path)
    assert mark["session"] == SESSION and mark["source"] == "startup" and mark["claude_pid"] == 4242
    # a payload without session_id takes the id Claude Code sets in the hook's environment
    proc = run_hook(tmp_path, {"source": "startup"}, session_env="abc-123")
    assert proc.returncode == 0 and session_mark.read_mark(tmp_path / ".gate" / "sessions" / "abc-123.json")["session"] == "abc-123"


def test_a_compaction_keeps_the_start_and_a_new_start_renews_it(tmp_path):
    first = session_mark.write_mark(tmp_path, {"session_id": SESSION, "source": "startup"}, env={}, now=1_000_000.0)
    session_mark.write_mark(tmp_path, {"session_id": SESSION, "source": "compact"}, env={}, now=1_000_500.0)
    assert session_mark.read_mark(first)["epoch"] == 1_000_000.0, "a compaction moved the session's start"
    session_mark.write_mark(tmp_path, {"session_id": SESSION, "source": "resume"}, env={}, now=1_000_900.0)
    assert session_mark.read_mark(first)["epoch"] == 1_000_900.0, "a resumed session is at work again from its resume"


def test_the_hook_prunes_marks_a_week_old_and_leaves_unreadable_ones(tmp_path):
    now = 2_000_000_000.0
    old = session_mark.write_mark(tmp_path, {"session_id": "old"}, env={}, now=now - 8 * 86400)
    recent = session_mark.write_mark(tmp_path, {"session_id": "recent"}, env={}, now=now - 86400)
    broken = tmp_path / ".gate" / "sessions" / "broken.json"
    broken.write_text("{", encoding="utf-8")
    session_mark.write_mark(tmp_path, {"session_id": SESSION}, env={}, now=now)
    assert not old.exists() and recent.exists() and broken.exists()


def test_a_hook_that_cannot_write_says_so_and_never_blocks(tmp_path):
    (tmp_path / ".gate").write_text("a file where the folder goes", encoding="utf-8")
    proc = run_hook(tmp_path, {"session_id": SESSION})
    assert proc.returncode == 0, proc.stderr
    context = json.loads(proc.stdout)["hookSpecificOutput"]["additionalContext"]
    assert context.startswith("This session's mark (tools/session_mark.py, item M-L) could not be written ("), context
    assert run_hook(tmp_path, "not json").returncode == 0


def test_a_session_releases_only_its_own_mark(tmp_path):
    mine = session_mark.write_mark(tmp_path, {"session_id": SESSION}, env={})
    other = session_mark.write_mark(tmp_path, {"session_id": "other"}, env={})
    assert session_mark.release(tmp_path, env={}) is False, "outside a session there is nothing to release"
    assert session_mark.release(tmp_path, env={"CLAUDE_CODE_SESSION_ID": SESSION}) is True
    assert not mine.exists() and other.exists()
    assert session_mark.release(tmp_path, env={"CLAUDE_CODE_SESSION_ID": SESSION}) is False


def test_the_nightly_releases_its_sessions_mark_at_the_end_of_its_night(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SESSION)
    mark = session_mark.write_mark(tmp_path, {"session_id": SESSION}, env={})
    monkeypatch.setattr(nightly, "wait_unlocked", lambda repo, wait: False)  # a held lock: the night runs no step
    assert nightly.main([], repo=tmp_path) == 0  # the whole night, as the scheduled task runs it (a named step keeps the mark: M-R9)
    assert not mark.exists(), "the nightly's session never hands off, so its mark must go when the night ends"
    assert "this nightly session's mark in .gate/sessions released (item M-L)" in capsys.readouterr().out


def test_the_hook_is_registered_at_session_start_in_exec_form_and_never_blocks():
    settings = json.loads((REPO / ".claude" / "settings.json").read_text(encoding="utf-8"))
    hooks = [h for entry in settings["hooks"]["SessionStart"] for h in entry["hooks"]]
    hook = next((h for h in hooks if h.get("args", [None])[0] == "${CLAUDE_PROJECT_DIR}/tools/session_mark.py"), None)
    assert hook is not None, "no SessionStart hook runs tools/session_mark.py"
    assert hook["type"] == "command" and hook["command"] == "${CLAUDE_PROJECT_DIR}/.venv/Scripts/python.exe"
    assert hook["args"] == ["${CLAUDE_PROJECT_DIR}/tools/session_mark.py", "--hook"]
    assert hook.get("onFailure") != "block", "the mark must never block a session"
    assert any(h.get("args", [None])[0] == "${CLAUDE_PROJECT_DIR}/tools/session_brief.py" for h in hooks), "the brief's hook stays (invariant 10)"


def test_the_release_and_list_commands(tmp_path, monkeypatch, capsys):
    session_mark.write_mark(tmp_path, {"session_id": SESSION}, env={}, now=1_800_000_000.0)
    (tmp_path / ".gate" / "sessions" / "broken.json").write_text("{", encoding="utf-8")
    assert session_mark.main(["list"], repo=tmp_path) == 0
    out = capsys.readouterr().out
    assert f"{SESSION}.json: session {SESSION}, started {session_mark.stamp(1_800_000_000.0)} (startup)" in out and "broken.json: cannot be read (" in out
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SESSION)
    assert session_mark.main(["release"], repo=tmp_path) == 0 and capsys.readouterr().out == "this session's mark released\n"
    assert session_mark.main(["release"], repo=tmp_path) == 0 and capsys.readouterr().out == "no mark of this session to release\n"
    assert session_mark.main(["what"], repo=tmp_path) == 2
