"""The push gate, ``tools/hooks/push_gate.py`` (chunk 6 item B2), headless: ``decide(command, repo)`` against a
stand-in repository state, for each of its six checks and for the ways a push hides in a command (after a commit
in a Bash or PowerShell chain, behind ``git -C path``, a quoted ``git push`` that is not one)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


def load(name: str, path: Path):
    """A tool module loaded from its file, entered in ``sys.modules`` first (KB B14)."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


push_gate = load("push_gate", REPO / "tools" / "hooks" / "push_gate.py")
SHA = "1234567890abcdef1234567890abcdef12345678"
PUSH = f"git push origin {SHA}:refs/heads/phase-2-chunk-6"


class FakeRepo:
    """The state the checks read, set by each test; by default a clean tree, one commit ahead, a green last run."""

    def __init__(self):
        self.commits = {"HEAD": SHA, SHA: SHA, "phase-2-chunk-6": SHA}
        self.branch = "phase-2-chunk-6"
        self.changed: list[str] = []
        self.records: dict[str, set[str]] = {}
        self.ahead_by: int | None = 1
        self.not_on_origin = 1
        self.last_run: dict | None = {"number": 361, "conclusion": "success", "headSha": "a" * 40}
        self.fixes_on_branch: list[str] = []
        self.pushed_message = "P2: a change"
        self.sha_runs: list[dict] = []
        self.gh_down = False

    def rev(self, ref):
        return self.commits.get(ref)

    def tree(self, sha):
        return f"tree-of-{sha[:7]}"

    def current_branch(self):
        return self.branch

    def dirty(self):
        return self.changed

    def ahead(self, sha, branch):
        return self.ahead_by

    def unpushed(self, sha):
        return self.not_on_origin

    def levels(self, tree):
        return self.records.get(tree, set())

    def message(self, sha):
        return self.pushed_message

    def messages_after(self, base, branch):
        return self.fixes_on_branch

    def _gh(self):
        if self.gh_down:
            raise push_gate.GhUnavailable("no network")

    def latest_completed_run(self, branch):
        self._gh()
        return self.last_run

    def runs_on(self, sha):
        self._gh()
        return self.sha_runs


@pytest.fixture
def repo():
    return FakeRepo()


def gated(repo, *levels):
    repo.records[repo.tree(SHA)] = set(levels)
    return repo


def test_a_command_with_no_push_passes(repo):
    assert push_gate.decide("git status --short; git log --oneline -3", repo) is None
    assert push_gate.decide('git commit -q -m "P2: fix; git push later" && git status', repo) is None, "a quoted git push was taken for a push"


def test_a_push_without_a_gate_record_is_blocked_and_with_one_on_a_clean_tree_it_passes(repo):
    message = push_gate.decide(PUSH, repo)
    assert message and "no gate record" in message and "gate.py quick" in message, message
    assert push_gate.decide(PUSH, gated(repo, "quick")) is None
    assert push_gate.decide(PUSH, gated(repo, "full")) is None


def test_a_dirty_tree_a_two_commit_push_and_a_force_push_or_a_remote_delete_are_each_blocked(repo):
    gated(repo, "quick")
    repo.changed = [" M tools/gate.py"]
    assert "not clean" in push_gate.decide(PUSH, repo)
    repo.changed = []
    repo.ahead_by = 2
    assert "2 commits ahead" in push_gate.decide(PUSH, repo)
    repo.ahead_by = 1
    for command in (f"git push -f origin {SHA}:refs/heads/x", f"git push --force origin {SHA}:x", f"git push --force-with-lease origin {SHA}:x", f"git push origin +{SHA}:refs/heads/x", "git push origin --delete x", "git push origin :refs/heads/x"):
        message = push_gate.decide(command, repo)
        assert message and "ask Dwayne" in message, command


def test_an_unaddressed_red_run_blocks_until_its_fix_naming_the_run_is_pushed(repo):
    gated(repo, "quick")
    repo.last_run = {"number": 362, "conclusion": "failure", "headSha": "b" * 40}
    message = push_gate.decide(PUSH, repo)
    assert message and 'names "run 362"' in message, message
    repo.pushed_message = "P2: fix run 362: the timing test"
    assert push_gate.decide(PUSH, repo) is None
    repo.pushed_message = "P2: the next item"
    repo.fixes_on_branch = ["P2: fix run 362: the timing test"]
    assert push_gate.decide(PUSH, repo) is None, "a push after the fix was pushed was blocked"


def test_a_push_to_main_needs_the_full_gate_and_a_green_run_on_its_commit(repo):
    command = f"git push origin {SHA}:refs/heads/main"
    repo.not_on_origin = 0
    assert "no full gate record" in push_gate.decide(command, gated(repo, "quick"))
    gated(repo, "full")
    repo.sha_runs = [{"status": "in_progress", "conclusion": ""}]
    assert "no green run" in push_gate.decide(command, repo)
    repo.gh_down = True
    assert "cannot be checked" in push_gate.decide(command, repo)
    repo.gh_down = False
    repo.sha_runs = [{"status": "completed", "conclusion": "success"}]
    assert push_gate.decide(command, repo) is None


def test_a_push_chained_after_a_commit_or_behind_git_dash_c_is_found(repo):
    for command in (f"git commit -F msg.txt && {PUSH}", f"git add -A; git commit -q -F msg.txt; {PUSH} 2>&1 | Out-String", f"git -C C:/Users/dwayn/Documents/jjcad -c core.quotepath=off push origin {SHA}:refs/heads/x"):
        message = push_gate.decide(command, repo)
        assert message and "no gate record" in message, command
    assert push_gate.find_push(f"git -C C:/repo push origin {SHA}:x").repo == "C:/repo"


def test_gh_out_of_reach_lets_a_branch_push_go_with_a_warning(repo):
    gated(repo, "quick")
    repo.gh_down = True
    warnings = []
    assert push_gate.decide(PUSH, repo, warn=warnings.append) is None
    assert warnings and "red-run check is skipped" in warnings[0]


def test_the_runs_the_gate_reads_are_the_tests_workflows_alone(monkeypatch):
    """Decision 235 (item M-I): a digest run on the pushed sha or the branch is never read as its run."""
    seen = []

    class Done:
        returncode, stdout, stderr = 0, "[]", ""

    monkeypatch.setattr(push_gate.subprocess, "run", lambda args, **kwargs: seen.append(args) or Done())
    repo = push_gate.GitRepo(REPO)
    repo.latest_completed_run("phase-2-chunk-6b")
    repo.runs_on(SHA)
    assert len(seen) == 2 and all(args[args.index("--workflow") + 1] == "tests.yml" for args in seen if "--workflow" in args), seen
    assert all("--workflow" in args for args in seen), seen
