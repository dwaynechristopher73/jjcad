"""The push gate, ``tools/hooks/push_gate.py`` (chunk 6 item B2), headless: ``decide(command, repo)`` against a
stand-in repository state, for each of its six checks and for the ways a push hides in a command (after a commit
in a Bash or PowerShell chain, behind ``git -C path``, a quoted ``git push`` that is not one)."""

from __future__ import annotations

import importlib.util
import subprocess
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
        self.pending_shas: list[str] = []  # check 7 (item M-R31): the commits no origin branch holds
        self.contents: dict[str, dict] = {}
        self.kinds: dict[str, str] = {}  # a ref's object type, "commit" unless a test names a tag
        self.aliases: dict[str, str] = {}  # the repository's aliases (round 2)
        self.follow = False  # push.followTags in the repository's config
        self.known_values: list = []
        self.hooks_state: str | None = None  # why git's own hooks are not set (the SPEC's amendment (k)); None: set

    def hooks(self):
        return self.hooks_state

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

    def kind(self, ref):
        return self.kinds.get(ref, "commit")

    def alias(self, word):
        return self.aliases.get(word)

    def follow_tags(self):
        return self.follow

    def known(self):
        return self.known_values

    def pending(self, sha):
        return self.pending_shas

    def content(self, sha):
        return self.contents[sha]



@pytest.fixture
def repo():
    return FakeRepo()


def gated(repo, *levels):
    repo.records[repo.tree(SHA)] = set(levels)
    return repo


def test_a_command_with_no_push_passes(repo):
    assert push_gate.decide("git status --short; git log --oneline -3", repo) is None
    # since the SPEC's amendment (k), text that names git and push outside a plain push is refused, a quoted one too
    assert push_gate.decide('git commit -q -m "P2: fix; git push later" && git status', repo) == push_gate.UNREAD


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


def test_a_session_s_hand_off_commit_needs_the_full_gate_on_its_tree(repo):
    """Item M-R24 (decision 549 (a)): a commit's quick record is the bounded tier's, so a session hands off only on a full
    record of its final tree: a quick one is refused for a closing commit's subject, and stays enough for any other."""
    subject = "P2.5: session PP64 hand-off: item pass M-R24 (the tier)"
    repo.pushed_message = f"{subject}\n\nthe body"
    refused = push_gate.decide(PUSH, gated(repo, "quick"))
    assert "hand-off and has no full gate record" in refused
    # item M-R28 (decision 584 (b), Mr. Hamilton's H1): where that gate is red past mending, the refusal names the way out
    for words in ("commit the hand-off", "do not push it", "end the turn", "failed lines", "the commit's sha", "hand-off line"):
        assert words in refused, words
    assert push_gate.decide(PUSH, gated(repo, "full")) is None
    repo.pushed_message = "P2.5: M-R24: the tier\n\nsession PP63 hand-off is named in the body alone"
    assert push_gate.decide(PUSH, gated(repo, "quick")) is None
    verify = (REPO / "tools" / "verify_report.py").read_text(encoding="utf-8")
    assert f'HANDOFF_SUBJECT = re.compile(r"{push_gate.HANDOFF_SUBJECT.pattern}", re.IGNORECASE)' in verify, "the push gate and the report check read a hand-off subject alike"


def test_a_push_chained_after_a_commit_or_behind_git_dash_c_is_found(repo):
    for command in (f"git commit -F msg.txt && {PUSH}", f"git add -A; git commit -q -F msg.txt; {PUSH} 2>&1 | Out-String", f"git -C C:/Users/dwayn/Documents/jjcad -c color.ui=never push origin {SHA}:refs/heads/x"):
        message = push_gate.decide(command, repo)
        assert message and "no gate record" in message, command
    assert push_gate.find_push(f"git -C C:/repo push origin {SHA}:x").repo == "C:/repo"


def test_a_push_that_names_no_refspec_is_refused_and_one_naming_its_sha_and_branch_passes(repo):
    """Item M-R33 (d) (decision 578 (a), Mr. Hamilton's G3): a bare git push and a push naming its remote alone name no
    refspec, so a configured ``remote.<name>.push`` could make it send, even force, every branch unseen: each is refused,
    as is one whose remote comes by ``--repo``; a push naming the remote, the full sha and the branch passes."""
    gated(repo, "quick")
    for command in ("git push", "git push origin", "git push -q origin", "git push --repo=origin", f"git push --repo origin {SHA}:refs/heads/phase-2-chunk-6"):
        assert push_gate.decide(command, repo) == push_gate.NO_REFSPEC, command
    assert push_gate.decide(PUSH, repo) is None


def test_a_refspec_with_no_destination_is_refused(repo):
    """Item M-R33's check round 1, Mr. Hamilton's row 2: git sends a refspec with no ``:<dst>`` through a configured
    ``remote.<name>.push`` (keeping its ``+``) or ``push.default``, which can send it, forced, to another branch than the
    one the gate judged: a branch, HEAD or a sha alone is refused; the prescribed ``<sha>:refs/heads/<branch>`` passes."""
    gated(repo, "quick")
    for command in ("git push origin phase-2-chunk-6", "git push origin HEAD", f"git push origin {SHA}", "git push -q origin phase-2-chunk-6"):
        assert push_gate.decide(command, repo) == push_gate.NO_DESTINATION, command
    assert push_gate.decide(PUSH, repo) is None
    assert push_gate.decide(f"git push origin {SHA}:phase-2-chunk-6", repo) is None


def test_a_force_or_delete_flag_in_any_form_git_reads_is_refused(repo):
    """Item M-R33's check round 1, Mr. Hamilton's row 4: git reads grouped short options (``-qf`` is ``-q -f``) and a long
    option by any unique prefix (``--force-w`` is ``--force-with-lease``, ``--tag`` is ``--tags``), so each force, wide or
    delete flag is refused in those forms too; a quiet push passes."""
    gated(repo, "quick")
    for command in (
        f"git push -qf origin {SHA}:refs/heads/x",
        f"git push --force-w origin {SHA}:refs/heads/x",
        f"git push --forc origin {SHA}:refs/heads/x",
        f"git push --tag origin {SHA}:refs/heads/x",
        f"git push --mir origin {SHA}:refs/heads/x",
        f"git push --al origin {SHA}:refs/heads/x",
        f"git push --force-if origin {SHA}:refs/heads/x",
        "git push -qd origin refs/heads/x",
        "git push --del origin x:refs/heads/x",
        f"git push --pru origin {SHA}:refs/heads/x",
    ):
        message = push_gate.decide(command, repo)
        assert message and "ask Dwayne" in message, command
    assert push_gate.decide(f"git push -q origin {SHA}:refs/heads/phase-2-chunk-6", repo) is None
    assert push_gate.decide(f"git push --quiet origin {SHA}:refs/heads/phase-2-chunk-6", repo) is None


def test_gh_out_of_reach_lets_a_branch_push_go_with_a_warning(repo):
    gated(repo, "quick")
    repo.gh_down = True
    warnings = []
    assert push_gate.decide(PUSH, repo, warn=warnings.append) is None
    assert warnings and "red-run check is skipped" in warnings[0]


# -- check 7, item M-R31 (decisions 566 and 575): the public-repo guard ----------------------------------------------------

sys.path.insert(0, str(REPO / "tools"))
import public_guard  # noqa: E402

TOKEN = "gh" + "p_" + "Q7" * 18  # built from parts: this file holds no literal a rule matches
OTHER = "someone" + "@" + "mail.invalid"


def made(message="P2: a change", added=(), names=(), author=public_guard.NOREPLY, committer=public_guard.NOREPLY, before=None, after=None):
    return {"message": message, "added": list(added), "names": list(names), "author": author, "committer": committer, "before": before, "after": after}


def test_a_records_branch_is_never_pushed(repo):
    gated(repo, "quick")
    for command in ("git push origin docs/team-records", "git push origin HEAD:refs/heads/docs/leather-kb", f"git push origin {SHA}:docs/team-records"):
        message = push_gate.decide(command, repo)
        assert message and "records branch" in message, command
    repo.branch = "docs/leather-kb"
    assert "records branch" in push_gate.decide("git push origin HEAD", repo)


def test_a_pushed_commit_with_a_secret_in_a_line_or_its_message_or_by_another_address_is_refused(repo):
    gated(repo, "quick")
    repo.pending_shas = [SHA]
    repo.contents[SHA] = made(added=[("docs/a.md", 3, "the key " + TOKEN)])
    message = push_gate.decide(PUSH, repo)
    assert message and "docs/a.md, line 3" in message and "(token)" in message and TOKEN not in message, message
    repo.contents[SHA] = made(message="P2: a change\n\nthe key " + TOKEN + "\n")
    message = push_gate.decide(PUSH, repo)
    assert message and "the commit message, line 3" in message and TOKEN not in message, message
    repo.contents[SHA] = made(author=OTHER)
    message = push_gate.decide(PUSH, repo)
    assert message and "author's address" in message and OTHER not in message, message
    repo.contents[SHA] = made(committer=OTHER)
    assert "committer's address" in push_gate.decide(PUSH, repo)
    repo.contents[SHA] = made(after=public_guard.baseline_text(public_guard.Counter({("a.md", "email", "0" * 16): 1})))
    assert "only shrinks" in push_gate.decide(PUSH, repo)
    repo.contents[SHA] = made(added=[("docs/a.md", 3, "an ordinary line")], names=["docs/a.md"])
    assert push_gate.decide(PUSH, repo) is None


def test_a_guard_that_cannot_read_the_commits_refuses_the_push(repo):
    gated(repo, "quick")
    repo.pending_shas = [SHA]  # no content for it: the reading fails
    message = push_gate.decide(PUSH, repo)
    assert message and "could not read the pushed commits (KeyError)" in message, message


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def test_main_goes_out_over_old_address_history_and_a_new_commit_is_read_from_git(tmp_path):
    """The real reading: a history already on origin holding commits by another address is never read again (main's
    fast-forward holds no new commit); a commit not yet on origin is read from git, its added line refused."""
    origin, work = tmp_path / "origin.git", tmp_path / "work"
    _git(tmp_path, "init", "-q", "--bare", str(origin))
    _git(tmp_path, "init", "-q", str(work))
    _git(work, "remote", "add", "origin", str(origin))
    for name, email in (("a.md", OTHER), ("b.md", public_guard.NOREPLY)):
        (work / name).write_text("one line\n", encoding="utf-8")
        _git(work, "add", "-A")
        _git(work, "-c", "user.name=D", "-c", f"user.email={email}", "commit", "-q", "-m", f"P2: {name}")
    _git(work, "push", "-q", "origin", "HEAD:refs/heads/main")
    real = push_gate.GitRepo(work)
    head = _git(work, "rev-parse", "HEAD")
    assert real.pending(head) == [] and push_gate.content_refusal(real, head) is None
    (work / "c.md").write_text("x\nthe key " + TOKEN + "\n", encoding="utf-8")
    _git(work, "add", "-A")
    _git(work, "-c", "user.name=D", "-c", f"user.email={public_guard.NOREPLY}", "commit", "-q", "-m", "P2: c")
    sha = _git(work, "rev-parse", "HEAD")
    assert real.pending(sha) == [sha]
    why = push_gate.content_refusal(real, sha)
    assert why and "c.md, line 2" in why and "(token)" in why and TOKEN not in why, why


def test_a_push_the_gate_cannot_read_or_a_second_push_or_a_tag_is_refused(repo):
    """Item-check round 1 (Mr. Hamilton's rows 7 and 14): check 7 reads every push a command holds or refuses it."""
    gated(repo, "quick")
    for command in (
        f"X=1 git push origin {SHA}:refs/heads/phase-2-chunk-6",
        f"env git push origin {SHA}:refs/heads/phase-2-chunk-6",
        f'bash -c "git push origin {SHA}:refs/heads/phase-2-chunk-6"',
        f"powershell -Command 'git -C . push origin {SHA}:refs/heads/x'",
        f"git -c alias.p=push p origin {SHA}:refs/heads/phase-2-chunk-6",
    ):
        message = push_gate.decide(command, repo)
        assert message and "cannot read" in message, command
    assert "more than one git push" in push_gate.decide(f"{PUSH}; git push origin {SHA}:refs/heads/scratch", repo)
    for command in (f"{PUSH} --follow-tags", "git push origin refs/tags/v1:refs/tags/v1"):
        assert "pushes a tag" in (push_gate.decide(command, repo) or ""), command
    repo.kinds["v1"] = "tag"
    assert "pushes a tag" in push_gate.decide("git push origin v1", repo)
    # text that only names a push is refused since the SPEC's amendment (k): a fail-safe over-refusal (decision 576 (b))
    assert push_gate.decide('Select-String -Pattern "git push" -Path notes.md', repo) == push_gate.UNREAD
    assert push_gate.decide(PUSH, repo) is None


def test_round_2s_forms_of_a_push_are_read_or_refused_and_ordinary_commands_pass(repo):
    """Item-check round 2 (Mr. Hamilton's row 2, the reviewer's notes 5 to 7, his note 15): git's value-taking global
    options and a bracketed or substituted call are read as the push they are; an alias of push, on the line or in
    the repository's config, a wrapper's or a program's command text and send-pack are refused; push.followTags is a
    tag push; prose and ordinary git commands that only name a push pass."""
    for command in (f"git --git-dir .git push origin {SHA}:refs/heads/x", f"(git push origin {SHA}:refs/heads/x)", f"$(git push origin {SHA}:refs/heads/x)"):
        message = push_gate.decide(command, repo)
        assert message and "no gate record" in message, (command, message)  # read as a push: its checks ran
    gated(repo, "quick")
    repo.aliases = {"p": "push", "lg": "log --graph"}
    for command in (
        f"git --config-env=alias.q=PUSHCMD q origin {SHA}:refs/heads/x",  # q is no alias of the repository's
        f"git p origin {SHA}:refs/heads/x",
        f"Start-Process git -ArgumentList push,origin,{SHA}:refs/heads/x",
        "python -c \"import subprocess; subprocess.run(['git', 'push'])\"",
        f"timeout 60 git push origin {SHA}:refs/heads/x",
        f"git send-pack origin {SHA}:refs/heads/x",
    ):
        message = push_gate.decide(command, repo)
        # --config-env and send-pack are among (k)'s refused words since the amendment
        assert message and ("cannot read" in message or "switches git's own hooks off" in message), command
    for command in (f"git -c push.followTags=true push origin {SHA}:refs/heads/phase-2-chunk-6",):
        assert "pushes a tag" in push_gate.decide(command, repo), command
    repo.follow = True
    assert "pushes a tag" in push_gate.decide(PUSH, repo)
    repo.follow = False
    for command in ("git lg", "git -c alias.lg=log lg"):
        assert push_gate.decide(command, repo) is None, command
    # prose and git commands that only name a push are refused since the amendment (k): a fail-safe over-refusal
    for command in ("git log --grep push", "python tools/items.py note x @'\nthe gate's reading of git push forms\n'@"):
        assert push_gate.decide(command, repo) == push_gate.UNREAD, command


# -- the SPEC's amendment (k) to (m), decisions 576 and 577: the Claude hooks only refuse ----------------------------------


def test_the_words_that_switch_gits_hooks_off_are_refused_anywhere_in_a_command(repo):
    """(k): each refused word, case ignored, in any command, reads included; quotes, backticks and a backslash do not
    hide one."""
    for command in (
        "git commit --no-veri -m x",
        "git config Core.HooksPath x",
        "git --config-env=core.hookspath=X status",
        "$env:git_config_count = 1",
        "git config include.path ../x",
        "git config includeIf.gitdir:x.path y",
        "git send-pack origin main",
        f"git --git-dir .git push --no-veri origin {SHA}:refs/heads/x",
        "git -c core.fsmonitor=x status",
        "git -c 'core.editor=x' status",
        "Select-String -Pattern hooks`Path .git/config",
        "git config hooks\\Path x",
    ):
        message = push_gate.decide(command, repo)
        assert message and "switches git's own hooks off" in message, command
    assert push_gate.decide("git -c color.ui=never status; git config --get user.name", repo) is None


def test_a_part_naming_git_push_that_is_not_a_plain_push_is_refused(repo):
    """(k), and item-check round 3's rows 1, 2, 4 and 7: a git push in another statement, a wrapper, a shell's text, a
    git command that runs another, or prose is refused; a plain push still reaches its checks."""
    gated(repo, "quick")
    for command in (
        f"$r = git push origin {SHA}:refs/heads/x",
        f"if ($?) {{ git push origin {SHA}:refs/heads/x }}",
        f"try {{ git push origin {SHA}:refs/heads/x }} catch {{}}",
        f"iex 'git push origin {SHA}:refs/heads/x'",
        f"Invoke-Expression 'git push origin {SHA}:refs/heads/x'",
        f"bash -lc 'git push origin {SHA}:refs/heads/x'",
        f'powershell "git push origin {SHA}:refs/heads/x"',
        f"wsl git push origin {SHA}:refs/heads/x",
        "git subtree push --prefix d origin x",
        "git submodule foreach git push",
        f"Start-Process git -ArgumentList 'push origin {SHA}:refs/heads/x'",
        f"then git push origin {SHA}:refs/heads/x",
        "echo 'git push'",
    ):
        assert push_gate.decide(command, repo) == push_gate.UNREAD, command
    assert push_gate.decide(PUSH, repo) is None


def test_gh_is_read_only_for_a_build_session(repo):
    """(l): one gh command of each refused family is refused; the reads on the list pass."""
    for command in (
        "gh run rerun 5",
        "gh workflow enable tests.yml",
        "gh auth token",
        "gh issue create -t x -b y",
        "gh api -X POST repos/o/r/issues",
        "gh api --method=PATCH repos/o/r",
        "gh api repos/o/r/issues -f title=x",
        "gh api graphql --input q.json",
        "gh alias set x y",
        "gh auth status --show-token",
        "Select-String -Pattern 'gh issue create' notes.md",
    ):
        message = push_gate.decide(command, repo)
        assert message and "decision 576 (c)" in message, command
    for command in (
        "gh run list --workflow tests.yml --json number,databaseId",
        "gh run view 5 --log-failed",
        "gh run watch 5 --exit-status",
        "gh api repos/o/r/actions/runs --jq .total_count",
        "gh api -X GET repos/o/r/actions/runs",
        "gh pr checks 3",
        "gh auth status",
        "gh search issues digest",
        "$id = (gh run list --json databaseId --jq '.[0].databaseId')",
    ):
        assert push_gate.decide(command, repo) is None, command


def test_a_bracketed_push_keeps_no_bracket_on_its_refspec(repo):
    """Item-check round 3, rows 3 and 6: a bracketed or substituted push reaches main's checks and the records
    branch's refusal with its closing bracket taken off; a refspec still holding one is refused."""
    gated(repo, "quick")
    repo.not_on_origin = 0
    for command in (f"(git push origin {SHA}:refs/heads/main)", f"$(git push origin {SHA}:main)"):
        assert "no full gate record" in (push_gate.decide(command, repo) or ""), command
    assert "records branch" in (push_gate.decide(f"(git push origin {SHA}:docs/team-records)", repo) or "")
    assert "bracket or a variable" in (push_gate.decide(f"git push origin {SHA}:refs/heads/main)", repo) or "")


CONTINUED = [
    f"git `\npush origin {SHA}:refs/heads/main",
    f"git -C . `\r\npush origin {SHA}:refs/heads/main",
    f"git -C . \\\npush origin {SHA}:refs/heads/main",
    f"git push -n --no-dry-run origin {SHA}:refs/heads/main",
]


@pytest.mark.parametrize("command", CONTINUED, ids=["backtick", "backtick-crlf", "backslash", "dry-run-off"])
def test_a_push_continued_across_lines_is_read_as_one_statement(repo, command):
    """Item-check round 4, row 2 and Hamilton's row 3: a line continued after git by a trailing backtick or backslash is
    one part, read as the plain push it is (main's checks run), and a dry run switched back off is checked (note 10)."""
    gated(repo, "quick")
    repo.not_on_origin = 0
    assert "no full gate record" in (push_gate.decide(command, repo) or ""), repr(command)


UNREADABLE = [
    ("git a origin x", "cannot read"),  # an alias chain in the repository's config: a -> b -> push
    ("git loop", "cannot read"),  # an alias that names itself
    ("git $cmd origin x", "cannot read"),
    ("git @args", "cannot read"),
    (f"git -c alias.q=a q origin {SHA}:refs/heads/x", "cannot read"),  # a chain from the line into the config
    (f"$g='git'; & $g push origin {SHA}:refs/heads/main", "calls through a variable"),
    ("g=git; $g push origin x", "calls through a variable"),
    ("$f='--no-'+'verify'; git status", "switches git's own hooks off"),
    ("powershell -enc QQBCAEMA", "encoded command"),
    ("pwsh -ec QQBCAEMA", "encoded command"),
    ("powershell /e QQBCAEMA", "encoded command"),
    ('gh run list --json x "$(gh issue create -t a -b b)"', "decision 576 (c)"),
    ("gh auth status -th github.com", "decision 576 (c)"),
]


@pytest.mark.parametrize("command, words", UNREADABLE, ids=[f"case-{n}" for n in range(len(UNREADABLE))])
def test_a_form_the_reader_cannot_read_is_refused(repo, command, words):
    """Item-check round 4, rows 3 and 4 and notes 11 and 16: git's command word read to its end (an alias chain on the
    line or in the repository's config, a variable, a splat), a call through a variable in a command naming git, a
    hooks-off word joined at run time, an encoded PowerShell text and a gh inside a quoted part are refused."""
    gated(repo, "quick")
    repo.aliases = {"a": "b", "b": "push", "loop": "loop", "lg": "log --graph"}
    assert words in (push_gate.decide(command, repo) or ""), command


def test_ordinary_commands_beside_the_new_readings_pass(repo):
    repo.aliases = {"lg": "log --graph"}
    for command in ("git lg", "git -c alias.lg=log lg", "git status; $LASTEXITCODE", "$id = (gh run list --json databaseId)", "pwsh -NoProfile -Command Get-Date", "gh auth status"):
        assert push_gate.decide(command, repo) is None, command


def test_a_plain_push_waits_while_gits_hooks_are_not_set(repo):
    """(k): where HEAD holds tools/githooks, a plain push is refused while core.hooksPath does not read it or a shim
    differs from HEAD's."""
    gated(repo, "quick")
    repo.hooks_state = "core.hooksPath is unset, not tools/githooks"
    message = push_gate.decide(PUSH, repo)
    assert message and "git's own hooks are not set" in message and "hooks install" in message, message
    repo.hooks_state = None
    assert push_gate.decide(PUSH, repo) is None


def test_a_dirty_trees_refusal_withholds_a_name_holding_a_known_value(repo):
    host = "BOX" + "-7Q2"
    gated(repo, "quick")
    repo.known_values = public_guard.known_values({"host": host, "addresses": []}, None)
    repo.changed = [f"?? notes/{host.lower()}.md"]
    message = push_gate.decide(PUSH, repo)
    assert message and "not clean" in message and host.lower() not in message.lower(), message


def test_an_added_line_that_starts_with_two_pluses_is_read_from_git(tmp_path):
    """Item-check round 1 (Mr. Hamilton's row 1): the line after an added "++ note" is read, and refused."""
    work = tmp_path / "work"
    _git(tmp_path, "init", "-q", "--bare", str(tmp_path / "origin.git"))  # the remote's heads are read at the push (m)
    _git(tmp_path, "init", "-q", str(work))
    _git(work, "remote", "add", "origin", str(tmp_path / "origin.git"))
    (work / "c.md").write_text("x\n++ note\nthe key " + TOKEN + "\n", encoding="utf-8")
    _git(work, "add", "-A")
    _git(work, "-c", "user.name=D", "-c", f"user.email={public_guard.NOREPLY}", "commit", "-q", "-m", "P2: c")
    real = push_gate.GitRepo(work)
    sha = _git(work, "rev-parse", "HEAD")
    why = push_gate.content_refusal(real, sha)
    assert why and "c.md, line 3" in why and "(token)" in why, why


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
