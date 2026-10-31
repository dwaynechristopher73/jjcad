"""The commit hook, ``tools/hooks/commit_guard.py`` (chunk 6 item B6), headless: ``decide(command, cwd)`` reads a
commit's message from its ``-F`` file or ``-m`` text and blocks a placeholder marker, in a Bash or PowerShell chain."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tools" / "hooks"))
spec = importlib.util.spec_from_file_location("commit_guard", REPO / "tools" / "hooks" / "commit_guard.py")
commit_guard = importlib.util.module_from_spec(spec)
sys.modules["commit_guard"] = commit_guard
spec.loader.exec_module(commit_guard)


def test_a_message_with_a_placeholder_is_blocked_and_a_finished_one_goes(tmp_path):
    (tmp_path / "finished.txt").write_text("P2: item B6\n\nAll 1560 passed.\n", encoding="utf-8")
    (tmp_path / "unfinished.txt").write_text("P2: item B6\n\nThe run: HANDOFF_RUN.\n", encoding="utf-8")
    assert commit_guard.decide("git commit -q -F finished.txt", tmp_path) is None
    message = commit_guard.decide("git add -A; git commit -q -F unfinished.txt; git log -1", tmp_path)
    assert message and "HANDOFF_" in message and "unfinished.txt" in message, message
    assert "TODO" in commit_guard.decide('git add -A && git commit -m "P2: TODO name the run"', tmp_path)
    assert commit_guard.decide(f'git -C "{tmp_path}" commit --file={tmp_path / "unfinished.txt"}', REPO)


def test_the_ui_job_words_are_refused_outside_the_subject(tmp_path):
    """Decision 153's workflow reads the whole message, so a body naming a hand-off or a run's fix runs the ui job (M2)."""
    (tmp_path / "body.txt").write_text("P2: chunk 6 M-B: the guard\n\nThe base is the last hand-off commit; see fix run 438 too.\n", encoding="utf-8")
    message = commit_guard.decide("git commit -q -F body.txt", tmp_path)
    assert message and "'fix run', 'hand-off'" in message and "runs the hosted ui job" in message, message
    (tmp_path / "closing.txt").write_text("P2: chunk 6 session M1 hand-off: M-A to M-C\n\nThe hand-off table is filled.\n", encoding="utf-8")
    assert commit_guard.decide("git commit -q -F closing.txt", tmp_path) is None
    (tmp_path / "fix.txt").write_text("P2: fix run 438: the stream test's git identity\n\nThe fix for run 438 adds user.name.\n", encoding="utf-8")
    assert commit_guard.decide("git commit -q -F fix.txt", tmp_path) is None
    assert "'hand-off'" in commit_guard.decide('git commit -m "P2: step 0: the row filled" -m "session C6 hand-off row"', tmp_path)
    assert commit_guard.decide('git commit -m "P2: step 0: C6 hand-off row filled"', tmp_path) is None  # the subject says it: the run keeps the ui job, decision 153
    # a subject with either word already runs the ui job, so a body with the other kind costs nothing more
    (tmp_path / "cross.txt").write_text("P2: chunk 6 session M1 hand-off: M-A to M-C\n\nThe fix for run 448 is in.\n", encoding="utf-8")
    assert commit_guard.decide("git commit -q -F cross.txt", tmp_path) is None
    # a PowerShell here-string: its opener and closer are not the subject
    here = "git commit -m @'\nP2: chunk 6 session M1 hand-off: M-A to M-C\n\nThe hand-off table is filled.\n'@"
    assert commit_guard.decide(here, tmp_path) is None
    assert commit_guard.decide("git commit -m @'\nP2: fix run 448: the gate\n\nThe fix for run 448.\n'@", tmp_path) is None
    assert "'hand-off'" in commit_guard.decide("git commit -m @'\nP2: chunk 6 M-C: the template\n\nThe last hand-off note.\n'@", tmp_path)


def test_a_message_file_named_by_a_shell_variable_is_refused_and_a_command_with_no_commit_goes(tmp_path):
    message = commit_guard.decide("$m = 'msg.txt'; git commit -q -F $m", tmp_path)
    assert message and "shell variable" in message, message
    assert commit_guard.decide("git status -sb; git log --oneline -3", tmp_path) is None
    assert commit_guard.decide('git commit -q -m "P2: a finished message"', tmp_path) is None
