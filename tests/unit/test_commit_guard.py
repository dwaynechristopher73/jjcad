"""The commit hook, ``tools/hooks/commit_guard.py`` (chunk 6 item B6), headless: ``decide(command, cwd)`` reads a
commit's message from its ``-F`` file or ``-m`` text and blocks a placeholder marker, in a Bash or PowerShell chain."""

from __future__ import annotations

import importlib.util
import json
import subprocess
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
    # decision 572 (item M-R31): an item's pass commit names "item pass <ID>" in its subject, and no other message names it
    assert "'item pass'" in commit_guard.decide('git commit -m "P2.5: M-R31: the rows" -m "the item pass M-R31 follows"', tmp_path)
    assert commit_guard.decide('git commit -m "P2.5: M-R31: the rows; item pass M-R31" -m "The body."', tmp_path) is None


def test_a_message_file_named_by_a_shell_variable_is_refused_and_a_command_with_no_commit_goes(tmp_path):
    message = commit_guard.decide("$m = 'msg.txt'; git commit -q -F $m", tmp_path)
    assert message and "shell variable" in message, message
    assert commit_guard.decide("git status -sb; git log --oneline -3", tmp_path) is None
    assert commit_guard.decide('git commit -q -m "P2: a finished message"', tmp_path) is None


# -- item M-R10 (decision 331): an existing test's assertion changed with product code is reported --------------------

TEST_X = "from jjcad.core.x import f\n\n\n@pytest.fixture\ndef two():\n    return 2\n\n\ndef test_f(two):\n    assert f(two) == 4\n    assert f(0) == 0\n"


def git(repo: Path, *args: str) -> str:
    # the hosted runner has no git identity: each commit names one
    proc = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=repo, check=True, capture_output=True, text=True)
    return proc.stdout.strip()


def commit(repo: Path, files: dict[str, str], message: str) -> str:
    for path, text in files.items():
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text(text, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def a_repo(repo: Path) -> None:
    git(repo, "init", "-q")
    # item M-R31: the hook's public-repo guard reads the author git would use, which must be the noreply address
    git(repo, "config", "user.name", "Dwayne Christopher")
    git(repo, "config", "user.email", NOREPLY)
    commit(repo, {"jjcad/core/x.py": "def f(x):\n    return x * 2\n", "tests/unit/test_x.py": TEST_X}, "base")


NOREPLY = "100168064+dwaynechristopher73@users.noreply.github.com"


def test_an_assertion_changed_with_product_code_is_reported_unless_the_message_says_why(tmp_path):
    """Three made commits (the SPEC's test): an assertion changed with product code and no reason is reported; the same
    with its "Test changed:" line is not; a new test with product code is not. A moved assertion, a renamed fixture and
    an assertion changed with no product code raise nothing either."""
    a_repo(tmp_path)
    bent = TEST_X.replace("== 4", "== 6")
    sha = commit(tmp_path, {"jjcad/core/x.py": "def f(x):\n    return x * 3\n", "tests/unit/test_x.py": bent}, "P2.5: f triples")
    report = commit_guard.test_changes(tmp_path, sha)
    assert report and "tests/unit/test_x.py" in report and "assert f(two) == 4" in report and "Test changed:" in report, report
    sha = commit(tmp_path, {"jjcad/core/x.py": "def f(x):\n    return x * 4\n", "tests/unit/test_x.py": bent.replace("== 6", "== 8")},
                 "P2.5: f quadruples\n\nTest changed: the SPEC's f is four times its value now.")  # fmt: skip
    assert commit_guard.test_changes(tmp_path, sha) is None
    sha = commit(tmp_path, {"jjcad/core/y.py": "def g():\n    return 1\n", "tests/unit/test_y.py": "def test_g():\n    assert 1 == 1\n"}, "P2.5: g")
    assert commit_guard.test_changes(tmp_path, sha) is None
    now = (tmp_path / "tests/unit/test_x.py").read_text(encoding="utf-8")
    moved = now.replace("    assert f(two) == 8\n    assert f(0) == 0\n", "    assert f(0) == 0\n    assert f(two) == 8\n").replace("two", "pair")
    renamed = {"jjcad/core/y.py": "def g():\n    return 2\n", "tests/unit/test_x.py": moved, "tests/unit/test_a.py": "def test_a():\n    assert 1\n"}
    sha = commit(tmp_path, renamed, "P2.5: a fixture renamed, two lines swapped, a new test beside them")  # S82: test_a is no rename
    assert commit_guard.test_changes(tmp_path, sha) is None
    sha = commit(tmp_path, {"tests/unit/test_x.py": moved.replace("== 0", "== 0.0")}, "P2.5: a test alone")
    assert commit_guard.test_changes(tmp_path, sha) is None


def test_a_test_file_deleted_moved_or_split_and_a_helper_assertion_are_read_and_a_set_up_line_is_not(tmp_path):
    """The review's round 1 (S81): a test file deleted or moved (git mv) with product code is read whole; a test split
    into a new file moves its lines and raises nothing; an `assert_...(` helper call removed is an assertion; a changed
    set-up line is not one. The range mode writes the same reports for an item's commits whatever hook fired."""
    a_repo(tmp_path)
    base = git(tmp_path, "rev-parse", "HEAD")
    code = iter(f"def f(x):\n    return x * 2  # {n}\n" for n in range(9))
    split = commit(tmp_path, {"jjcad/core/x.py": next(code), "tests/unit/test_x.py": "", "tests/unit/test_x2.py": TEST_X}, "P2.5: split")
    assert commit_guard.test_changes(tmp_path, split) is None
    git(tmp_path, "mv", "tests/unit/test_x2.py", "tests/unit/test_moved.py")
    moved = commit(tmp_path, {"jjcad/core/x.py": next(code), "tests/unit/test_moved.py": TEST_X.replace("== 4", "== 5")}, "P2.5: moved")
    report = commit_guard.test_changes(tmp_path, moved)
    assert report and "assert f(two) == 4" in report and "assert f(0) == 0" not in report, report
    setup = commit(tmp_path, {"jjcad/core/x.py": next(code), "tests/unit/test_moved.py": TEST_X.replace("== 4", "== 5").replace("return 2", "return 3")}, "P2.5: set-up")
    assert commit_guard.test_changes(tmp_path, setup) is None
    forms = ["assert_clean(1)", "self._assert_ok(1)", 'pytest.fail("x")', "qtbot.waitUntil(lambda: x)"]
    head = "def assert_clean(x):\n    assert x\n\n\ndef test_h(self, qtbot, x):\n"
    commit(tmp_path, {"tests/unit/test_h.py": head + "".join(f"    {f}\n" for f in forms)}, "P2.5: a helper")
    helper = commit(tmp_path, {"jjcad/core/x.py": next(code), "tests/unit/test_h.py": head + "    pass\n"}, "P2.5: no helper\n\nTest changed:")
    report = commit_guard.test_changes(tmp_path, helper) or ""  # a bare "Test changed:" gives no reason (S81 note 3)
    assert all(f in report for f in forms), report
    git(tmp_path, "rm", "-q", "tests/unit/test_moved.py")
    deleted = commit(tmp_path, {"jjcad/core/x.py": next(code)}, "P2.5: deleted")
    assert "assert f(0) == 0" in (commit_guard.test_changes(tmp_path, deleted) or "")
    commit_guard.range_reports(tmp_path, base)
    kept = sorted(p.stem for p in (tmp_path / ".gate" / "review" / "test-changes").glob("*.md"))
    assert kept == sorted([moved, helper, deleted]), kept


def test_the_hooks_entry_points_report_through_stdin_and_stdout_and_never_fail(tmp_path):
    """The hook as Claude Code runs it: the PreToolUse call on a commit command writes the note; the --after call prints
    the report as added context and exits 0; a cwd that is no repository exits 0 with the words."""
    a_repo(tmp_path)
    hook = REPO / "tools" / "hooks" / "commit_guard.py"

    def call(*args, payload):
        return subprocess.run([sys.executable, str(hook), *args], input=json.dumps(payload), capture_output=True, text=True)

    command = "git commit -q -m done"
    assert call(payload={"tool_input": {"command": command}, "cwd": str(tmp_path)}).returncode == 0
    assert (tmp_path / ".gate" / "commit_guard_head").is_file()
    sha = commit(tmp_path, {"jjcad/core/x.py": "def f(x):\n    return x * 3\n", "tests/unit/test_x.py": TEST_X.replace("== 4", "== 6")}, "P2.5: f triples")
    after = call("--after", payload={"tool_input": {"command": command}, "cwd": str(tmp_path)})
    context = json.loads(after.stdout)["hookSpecificOutput"]
    assert after.returncode == 0 and context["hookEventName"] == "PostToolUse" and sha[:7] in context["additionalContext"]
    elsewhere = tmp_path / "elsewhere"  # a note no commit answers (an all-zero sha): the reading fails, the hook does not
    (elsewhere / ".gate").mkdir(parents=True)
    (elsewhere / ".gate" / "commit_guard_head").write_text("0" * 40, encoding="utf-8")
    broken = call("--after", payload={"tool_input": {"command": command}, "cwd": str(elsewhere)})
    assert broken.returncode == 0 and "could not read" in json.loads(broken.stdout)["hookSpecificOutput"]["additionalContext"]
    # the item routine's step 3, as it runs it (S82): the range's reports printed and kept; a clean range said; a bad call refused
    first = git(tmp_path, "rev-list", "--max-parents=0", "HEAD")
    ranged = subprocess.run([sys.executable, str(hook), "--range", first], cwd=tmp_path, capture_output=True, text=True)
    assert ranged.returncode == 0 and sha[:7] in ranged.stdout and (tmp_path / ".gate" / "review" / "test-changes" / f"{sha}.md").is_file()
    clean = subprocess.run([sys.executable, str(hook), "--range", "HEAD"], cwd=tmp_path, capture_output=True, text=True)
    assert clean.returncode == 0 and "no commit since HEAD" in clean.stdout
    bad = subprocess.run([sys.executable, str(hook), "--range"], cwd=tmp_path, capture_output=True, text=True, input="")
    assert bad.returncode == 2 and "--range" in bad.stderr


def test_the_hook_reports_after_the_commit_never_blocks_it_and_keeps_the_report_for_the_reviewer(tmp_path):
    """The guard runs before a commit and after it: before, it notes HEAD; after, each commit made since is read, and a
    report goes to the session (the hook's added context) and to .gate/review/test-changes/<sha>.md, where the item
    routine hands it to the reviewer first. The commit itself is never held back."""
    a_repo(tmp_path)
    command = "git add -A; git commit -q -F msg.txt"
    (tmp_path / "msg.txt").write_text("P2.5: f triples\n", encoding="utf-8")
    assert commit_guard.decide(command, tmp_path) is None
    commit_guard.note_head(command, tmp_path)
    sha = commit(tmp_path, {"jjcad/core/x.py": "def f(x):\n    return x * 3\n", "tests/unit/test_x.py": TEST_X.replace("== 4", "== 6")}, "P2.5: f triples")
    context = commit_guard.after(command, tmp_path)
    assert context and sha[:7] in context and "assert f(two) == 4" in context, context
    kept = tmp_path / ".gate" / "review" / "test-changes" / f"{sha}.md"
    assert kept.is_file() and "assert f(two) == 4" in kept.read_text(encoding="utf-8")
    assert commit_guard.after(command, tmp_path) is None  # read once: the note is gone after its reading
    settings = json.loads((REPO / ".claude" / "settings.json").read_text(encoding="utf-8"))
    (entry,) = [e for e in settings["hooks"]["PostToolUse"] if "commit_guard.py" in json.dumps(e)]
    assert entry["matcher"] == "Bash|PowerShell" and entry["hooks"][0]["args"][-1] == "--after"


# -- item M-R31 (decisions 566 and 575): the public-repo guard before a commit ---------------------------------------------

AT = "@"
OTHER = "someone" + AT + "mail.invalid"  # built from parts: this file holds no literal a rule matches
PRIVATE = "192" + ".168.4.2"


def guarded_repo(repo: Path) -> Path:
    a_repo(repo)
    (repo / "notes.md").write_text("a line\n", encoding="utf-8")
    return repo


def test_the_public_guard_refuses_a_staged_secret_shape_and_lets_a_clean_commit_go(tmp_path):
    repo = guarded_repo(tmp_path)
    git(repo, "add", "-A")
    assert commit_guard.public_refusal('git commit -q -m "P2: notes"', repo, known=[]) is None
    (repo / "notes.md").write_text(f"a line\nthe box at {PRIVATE}\n", encoding="utf-8")
    git(repo, "add", "-A")
    why = commit_guard.public_refusal('git commit -q -m "P2: notes"', repo, known=[])
    assert why and "notes.md, line 2" in why and "(private-address)" in why and PRIVATE not in why, why
    git(repo, "reset", "-q")  # unstaged: a bare commit holds none of it, a command that stages it holds it all
    assert commit_guard.public_refusal('git commit -q -m "P2: notes"', repo, known=[]) is None
    for command in ('git add -A; git commit -q -m "P2: notes"', 'git commit -a -m "P2: notes"', 'git commit -qam "P2: notes"', 'git commit -m "P2: notes" notes.md'):
        assert "(private-address)" in (commit_guard.public_refusal(command, repo, known=[]) or ""), command
    (repo / "notes.md").write_text("a line\n", encoding="utf-8")
    (repo / "server.pem").write_text("not a key\n", encoding="utf-8")
    assert "server.pem, its name" in commit_guard.public_refusal('git add -A && git commit -q -m "P2: x"', repo, known=[])
    (repo / "server.pem").unlink()
    why = commit_guard.public_refusal(f'git commit -q -m "P2: x" -m "the box at {PRIVATE}"', repo, known=[])
    assert why and "the commit message, line 3" in why, why


def test_the_public_guard_refuses_another_author(tmp_path):
    repo = guarded_repo(tmp_path)
    git(repo, "add", "-A")
    for command in (f'git -c user.email={OTHER} commit -q -m "P2: x"', f'git commit --author="D <{OTHER}>" -q -m "P2: x"'):
        why = commit_guard.public_refusal(command, repo, known=[])
        assert why and "author's address" in why and OTHER not in why, command
    git(repo, "config", "user.email", OTHER)
    assert "author's address" in commit_guard.public_refusal('git commit -q -m "P2: x"', repo, known=[])


def test_a_staged_diff_that_grows_the_baseline_is_refused_and_an_unreadable_one_refuses(tmp_path):
    sys.path.insert(0, str(REPO / "tools"))
    import public_guard as pg

    repo = guarded_repo(tmp_path)
    one = pg.Counter({("docs/a.md", "email", "0" * 16): 1})
    commit(repo, {"tools/public_baseline.json": pg.baseline_text(one)}, "P2: the baseline")
    git(repo, "config", "user.email", NOREPLY)
    (repo / "tools" / "public_baseline.json").write_text(pg.baseline_text(one + pg.Counter({("docs/b.md", "phone", "1" * 16): 1})), encoding="utf-8")
    git(repo, "add", "-A")
    why = commit_guard.public_refusal('git commit -q -m "P2: x"', repo, known=[])
    assert why and "only shrinks" in why, why
    (repo / "tools" / "public_baseline.json").write_text(pg.baseline_text(pg.Counter()), encoding="utf-8")
    git(repo, "add", "-A")
    assert commit_guard.public_refusal('git commit -q -m "P2: x"', repo, known=[]) is None  # it shrinks
    (repo / "tools" / "public_baseline.json").write_text("{ not json", encoding="utf-8")
    git(repo, "add", "-A")
    why = commit_guard.public_refusal('git commit -q -m "P2: x"', repo, known=[])
    assert why and "could not check this commit (JSONDecodeError)" in why, why


def test_a_commit_the_guard_cannot_read_is_refused_and_a_message_error_still_runs_the_guard(tmp_path, monkeypatch, capsys):
    """Item-check round 1 (Mr. Hamilton's row 7, the reviewer's note 18): a hidden commit is refused, and an error in
    the message checks no longer skips the public-repo guard."""
    import io

    repo = guarded_repo(tmp_path)
    for command in ('X=1 git commit -q -m "P2: x"', 'bash -c "git commit -q -m x"', 'git -c alias.ci=commit ci -q -m "P2: x"'):
        assert "cannot read this git commit" in (commit_guard.public_refusal(command, repo, known=[]) or ""), command
    (repo / "notes.md").write_text(f"a line\nthe box at {PRIVATE}\n", encoding="utf-8")
    git(repo, "add", "-A")

    def broken(command, cwd):
        raise OSError("the message file could not be read")

    monkeypatch.setattr(commit_guard, "decide", broken)
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps({"tool_input": {"command": 'git commit -q -m "P2: notes"'}, "cwd": str(repo)})))
    monkeypatch.setattr(sys, "argv", ["commit_guard.py"])
    assert commit_guard.main() == 2
    assert "public-repo guard refuses" in capsys.readouterr().err


def test_round_2s_forms_of_a_commit_are_read_or_refused(tmp_path):
    """Item-check round 2 (Mr. Hamilton's row 2): git's value-taking global options and a bracketed call are read as
    the commit they are; an alias of commit in the repository's config is refused."""
    repo = guarded_repo(tmp_path)
    (repo / "notes.md").write_text(f"a line\nthe box at {PRIVATE}\n", encoding="utf-8")
    git(repo, "add", "-A")
    for command in ('git --git-dir .git commit -q -m "P2: x"', '(git commit -q -m "P2: x")'):
        assert "(private-address)" in (commit_guard.public_refusal(command, repo, known=[]) or ""), command
    git(repo, "config", "alias.ci", "commit")
    assert "cannot read this git commit" in (commit_guard.public_refusal('git ci -q -m "P2: x"', repo, known=[]) or "")
    assert commit_guard.public_refusal("git -c alias.lg=log lg", repo, known=[]) is None
    # a git command that only names a commit is refused since the SPEC's amendment (k): a fail-safe over-refusal
    assert "cannot read this git commit" in (commit_guard.public_refusal("git log --grep commit", repo, known=[]) or "")


def test_a_part_naming_git_commit_that_is_not_a_plain_commit_or_one_that_skips_gits_hooks_is_refused(tmp_path):
    """The SPEC's amendment (k): a git commit in another statement, a wrapper, a shell's text or prose, a git command
    that makes a commit (commit-tree), and a plain commit with -n are refused; a plain commit is read."""
    repo = guarded_repo(tmp_path)
    git(repo, "add", "-A")
    for command in (
        '$r = git commit -q -m "P2: x"',
        'if ($?) { git commit -q -m "P2: x" }',
        "bash -lc 'git commit -q -m x'",
        "echo 'git commit'",
        "git commit-tree HEAD^{tree} -m x",
        "wsl git commit -m x",
    ):
        assert "cannot read this git commit" in (commit_guard.public_refusal(command, repo, known=[]) or ""), command
    for command in ('git commit -n -m "P2: x"', 'git commit -qnm "P2: x"', 'git commit -m "P2: x" -n', 'git commit `\n-n -m "P2: x"'):
        assert "skips git's own hooks" in (commit_guard.public_refusal(command, repo, known=[]) or ""), command
    assert commit_guard.public_refusal('git commit -q -m "P2: x"', repo, known=[]) is None


def test_a_bracketed_commit_reads_its_message_file(tmp_path):
    """Item-check round 4, note 17: ``(git commit -F msg.txt)`` reads ``msg.txt``, not ``msg.txt)``."""
    repo = guarded_repo(tmp_path)
    git(repo, "add", "-A")
    (repo / "msg.txt").write_text(f"P2: x\n\nthe box at {PRIVATE}\n", encoding="utf-8")
    why = commit_guard.public_refusal("(git commit -q -F msg.txt)", repo, known=[])
    assert why and "the commit message, line 3" in why and "(private-address)" in why, why


def test_a_deny_file_the_guard_cannot_read_refuses_in_plain_words(tmp_path):
    repo = guarded_repo(tmp_path)
    git(repo, "add", "-A")
    (repo / ".gate").mkdir()
    (repo / ".gate" / "public-deny.txt").write_bytes(b"\x80\x81 not text")
    why = commit_guard.public_refusal('git commit -q -m "P2: notes"', repo)
    assert why and ".gate/public-deny.txt is neither UTF-8 nor UTF-16 text" in why, why


def test_the_hook_refuses_a_staged_secret_through_its_entry_point(tmp_path):
    repo = guarded_repo(tmp_path)
    (repo / "notes.md").write_text(f"a line\nthe box at {PRIVATE}\n", encoding="utf-8")
    git(repo, "add", "-A")
    hook = REPO / "tools" / "hooks" / "commit_guard.py"
    payload = {"tool_input": {"command": 'git commit -q -m "P2: notes"'}, "cwd": str(repo)}
    done = subprocess.run([sys.executable, str(hook)], input=json.dumps(payload), capture_output=True, text=True)
    assert done.returncode == 2 and "public-repo guard refuses" in done.stderr and PRIVATE not in done.stderr, done.stderr
