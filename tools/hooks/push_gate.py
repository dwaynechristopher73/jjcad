"""PreToolUse hook (``Bash|PowerShell``): the push gate (chunk 6 item B2, ``docs/research/test-harness-plan.md``,
section 2; exec form with ``"onFailure": "block"``, decision 108).

It reads the hook's JSON from stdin, splits the command at ``;``, ``&&``, ``||``, ``|`` and new lines outside
quotes, and looks for ``git`` (after any ``-C path`` or ``-c key=value``) followed by ``push``. A command with no
push exits 0 at once. A push is blocked (exit 2, one plain sentence on stderr saying what to do) unless every check
passes:

1. a pass record from ``tools/gate.py`` for the pushed commit's tree at ``quick`` or above (``full`` for ``main``);
2. a clean working tree (``git status --porcelain`` empty);
3. one commit per push: the pushed commit exactly one ahead of the remote branch (decision 100); for ``main``, every
   pushed commit already on ``origin``, where it was pushed and run on its chunk branch;
4. the red-run stop (decision 100): when the branch's latest completed run is red, its fix (a commit whose message
   names "run N") is already on the remote branch or is this commit; ``gh`` unreachable: a warning, and the push goes;
5. a push to ``main`` waits for green: the commit's own run completed and successful (``gh`` unreachable: blocked);
6. no force push, no remote delete, no ``--all``, ``--mirror`` or ``--tags``: "ask Dwayne";
7. the public-repo guard (item M-R31, decisions 566 and 575): no push of a ref named ``docs/team-records`` or
   ``docs/leather-kb``; each commit of ``git rev-list <sha> --not --remotes=origin`` read by ``tools/public_guard.py``
   (its message, added lines with rename detection, new names, author and committer addresses, the baseline before
   and after), and a hit the baseline does not hold, another address than the noreply one or a grown baseline refused
   (a fast-forward of ``main`` holds no such commit, check 3 having put every one on origin).

It fails closed only for a push: an error after a push is found exits 2 naming the error; an error before that
exits 0, so the hook never blocks ordinary work.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

ACCEPTED = {"quick", "full"}
MAIN = "main"
TESTS = "tests.yml"  # the runs read: the tests workflow's alone, never an upstream-digest run (decision 235)
_FORCE = ("-f", "--force", "--force-if-includes", "--mirror", "--all", "--tags")
_DELETE = ("-d", "--delete", "--prune")
_VALUE_OPTIONS = ("-o", "--push-option", "--repo", "--receive-pack", "--exec", "--signed")
_REDIRECT = re.compile(r"^[0-9*]?>>?(?:&[0-9])?")  # 2>&1, >, >>, *>, 2>file (Bash and PowerShell)


class GhUnavailable(Exception):
    """``gh`` could not be run or reached."""


class Push(NamedTuple):
    """One ``git push`` found in a command."""

    repo: str | None
    flags: list[str]
    positionals: list[str]
    configs: tuple[str, ...] = ()  # the -c values given before push (item M-R31: push.followTags)


def split_commands(command: str) -> list[str]:
    """The command's parts, split at ``;``, ``&&``, ``||``, ``|`` and new lines that are not inside quotes."""
    parts, current, quote, i = [], [], None, 0
    while i < len(command):
        ch = command[i]
        if quote:
            current.append(ch)
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
            current.append(ch)
        elif ch in ";\n\r" or (ch == "|" or (ch == "&" and command[i : i + 2] == "&&")):
            parts.append("".join(current))
            current = []
            if command[i : i + 2] in ("&&", "||"):
                i += 1
        else:
            current.append(ch)
        i += 1
    parts.append("".join(current))
    return [p.strip() for p in parts if p.strip()]


def tokens(part: str) -> list[str]:
    out, current, quote = [], [], None
    for ch in part:
        if quote:
            if ch == quote:
                quote = None
            else:
                current.append(ch)
        elif ch in "'\"":
            quote = ch
        elif ch.isspace():
            if current:
                out.append("".join(current))
                current = []
        else:
            current.append(ch)
    if current:
        out.append("".join(current))
    return out


def _is_git(word: str) -> bool:
    return Path(word.replace("\\", "/")).name.lower() in ("git", "git.exe")


# Item M-R31 (item-check rounds 1 and 2, Mr. Hamilton's rows 7 and 2): how the hooks read a git command part.
# git's global options that take the next word as their value
_GIT_VALUES = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--super-prefix"})
# words that run the command after them: git after one of these, or after a NAME=value prefix, is read as hidden
_WRAPPERS = frozenset({"env", "time", "nohup", "timeout", "sudo", "start", "start-process", "xargs", "nice", "stdbuf"})
# programs that run a command text given after one of _TEXT_FLAGS
_SHELLS = frozenset({"bash", "sh", "zsh", "pwsh", "powershell", "cmd", "wsl", "python", "python3", "py", "node"})
_TEXT_FLAGS = frozenset({"-c", "-command", "--command", "/c", "/k", "-e"})
# git's own commands; another first word is an alias or an outside program, read through the repository's config
_GIT_BUILTINS = frozenset(
    "add am annotate apply archive bisect blame branch bundle cat-file check-attr check-ignore checkout cherry cherry-pick "
    "clean clone commit commit-tree config count-objects describe diff diff-files diff-index diff-tree difftool fetch "
    "filter-branch for-each-ref format-patch fsck gc grep hash-object help init log ls-files ls-remote ls-tree merge "
    "merge-base mergetool mv name-rev notes pull push range-diff read-tree rebase reflog remote repack replace reset "
    "restore rev-list rev-parse revert rm shortlog show show-branch show-ref sparse-checkout stash status submodule switch "
    "symbolic-ref tag update-index update-ref var verify-commit verify-tag version whatchanged worktree write-tree".split()
)


def _words(part: str) -> list[str]:
    """A command part's words, a call operator dropped and a group's or a substitution's opening ((, $(, @(, `, {)
    taken off its first word, so ``(git push ...)`` reads as a git push."""
    words = tokens(part)
    while words and words[0] in ("&", "call", "exec", "command"):
        words = words[1:]
    if words:
        first = words[0].lstrip("($@`{")
        words = ([first] if first else []) + words[1:]
    return words


def _git_sub(words: list[str]) -> tuple[int, list[tuple[str, str]]]:
    """The index of git's command word after its global options, and each config the line gives (``-c`` or
    ``--config-env``, with its value)."""
    i, configs = 1, []
    while i < len(words) and words[i].startswith("-"):
        word = words[i]
        if word in _GIT_VALUES and i + 1 < len(words):
            if word in ("-c", "--config-env"):
                configs.append((word, words[i + 1]))
            i += 2
            continue
        if word.startswith("--config-env="):
            configs.append(("--config-env", word.split("=", 1)[1]))
        i += 1
    return i, configs


def hidden_git(part: str, sub: str, alias_of=None) -> bool:
    """Whether one command part runs ``git <sub>`` in a form the hooks do not read as one: git after a prefix or a
    wrapper word (``X=1 git push``, ``env``, ``timeout``, ``Start-Process``), inside a second shell's or a program's
    command text (``bash -c``, ``powershell -Command``, ``cmd /c``, ``python -c``), under an alias given on the line
    whose body is ``sub`` or a shell (``git -c alias.p=push p``, any ``--config-env`` alias), an alias of the
    repository's config (``alias_of`` reads it), or ``git send-pack``. The hooks refuse such a part rather than let it
    through unread (item-check rounds 1 and 2, Mr. Hamilton's rows 7 and 2)."""
    words = _words(part)
    if not words:
        return False
    if _is_git(words[0]):
        i, configs = _git_sub(words)
        for kind, value in configs:
            key, _, body = value.partition("=")
            if key.lower().startswith("alias.") and (kind == "--config-env" or body.strip().startswith("!") or body.split()[:1] == [sub]):
                return True
        if i < len(words) and words[i] not in _GIT_BUILTINS:
            if sub == "push" and words[i] in ("send-pack", "http-push"):
                return True
            body = alias_of(words[i]) if alias_of is not None else None
            return body is not None and (body.strip().startswith("!") or body.split()[:1] == [sub])
        return False
    first = Path(words[0].replace("\\", "/")).name.lower().removesuffix(".exe")
    if "=" in words[0] or first in _WRAPPERS:
        return any(_is_git(word) and any(sub in later.split(",") for later in words[k + 1 :]) for k, word in enumerate(words[1:], 1))
    if first in _SHELLS:
        lowered = [w.lower() for w in words[1:]]
        if "-encodedcommand" in lowered:
            return True  # a command text that cannot be read
        if any(flag in _TEXT_FLAGS for flag in lowered):
            inner = re.compile(rf"(?:^|[\s;&|(\[,'\"`])(?:\S*[\\/])?git(?:\.exe)?['\"]?[\s,]+(?:\S+[\s,]+)*?['\"]?{sub}\b")
            return bool(inner.search(" ".join(words[1:])))
    return False


def _git_word(part: str) -> str | None:
    """A git command part's command word after git's global options, None for any other part."""
    words = _words(part)
    if not words or not _is_git(words[0]):
        return None
    i, _configs = _git_sub(words)
    return words[i] if i < len(words) else None


def find_pushes(command: str) -> list[Push]:
    """Every ``git ... push`` the command holds, in order."""
    found = []
    for part in split_commands(command):
        push = find_push(part)
        if push is not None:
            found.append(push)
    return found


def find_push(command: str) -> Push | None:
    """The first ``git ... push`` in the command, or None."""
    for part in split_commands(command):
        words = _words(part)
        if not words or not _is_git(words[0]):
            continue
        i, configs = _git_sub(words)
        repo = next((words[k + 1] for k in range(1, i - 1) if words[k] == "-C"), None)
        if i < len(words) and words[i] == "push":
            flags, positionals, rest = [], [], words[i + 1 :]
            j = 0
            while j < len(rest):
                word = rest[j]
                redirect = _REDIRECT.match(word)
                if redirect:
                    j += 2 if redirect.end() == len(word) and not word.endswith(("&1", "&2")) else 1  # a bare `>` takes the next word as its file
                    continue
                if word.startswith("-"):
                    flags.append(word)
                    if word in _VALUE_OPTIONS and j + 1 < len(rest):
                        j += 1
                else:
                    positionals.append(word)
                j += 1
            return Push(repo, flags, positionals, tuple(value for kind, value in configs if kind == "-c"))
    return None


class GitRepo:
    """The repository state the checks read, from ``git``, ``gh`` and the gate's records."""

    def __init__(self, root: Path):
        self.root = root

    def git(self, *args: str) -> str:
        proc = subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode:
            raise RuntimeError(f"git {' '.join(args)}: {proc.stderr.strip()}")
        return proc.stdout.strip()

    def rev(self, ref: str) -> str | None:
        try:
            return self.git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
        except RuntimeError:
            return None

    def tree(self, sha: str) -> str:
        return self.git("rev-parse", f"{sha}^{{tree}}")

    def current_branch(self) -> str:
        return self.git("rev-parse", "--abbrev-ref", "HEAD")

    def dirty(self) -> list[str]:
        return [line for line in self.git("status", "--porcelain").splitlines() if line.strip()]

    def ahead(self, sha: str, branch: str) -> int | None:
        """Commits of ``sha`` not on ``origin/<branch>``; None when that remote branch does not exist."""
        if self.rev(f"origin/{branch}") is None:
            return None
        return int(self.git("rev-list", "--count", f"origin/{branch}..{sha}"))

    def unpushed(self, sha: str) -> int:
        return int(self.git("rev-list", "--count", sha, "--not", "--remotes=origin"))

    def levels(self, tree: str) -> set[str]:
        from gate import read_record

        return set(read_record(self.root, tree).get("levels", {}))

    def message(self, sha: str) -> str:
        return self.git("log", "-1", "--format=%B", sha)

    def messages_after(self, base: str, branch: str) -> list[str]:
        """The messages of the commits on ``origin/<branch>`` after ``base``."""
        out = self.git("log", "--format=%B%x00", f"{base}..origin/{branch}")
        return [m.strip() for m in out.split("\x00") if m.strip()]

    def gh(self, *args: str) -> list:
        try:
            proc = subprocess.run(["gh", *args], cwd=self.root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise GhUnavailable(str(exc)) from exc
        if proc.returncode:
            raise GhUnavailable(proc.stderr.strip() or f"gh exited {proc.returncode}")
        return json.loads(proc.stdout or "[]")

    def latest_completed_run(self, branch: str) -> dict | None:
        runs = self.gh("run", "list", "--branch", branch, "--workflow", TESTS, "--status", "completed", "--limit", "1", "--json", "number,databaseId,conclusion,headSha")
        return runs[0] if runs else None

    def runs_on(self, sha: str) -> list[dict]:
        return self.gh("run", "list", "--commit", sha, "--workflow", TESTS, "--limit", "5", "--json", "number,databaseId,status,conclusion,headBranch")

    def alias(self, word: str) -> str | None:
        """The body of the repository's alias named ``word``, None when there is none."""
        proc = subprocess.run(["git", "config", "--get", f"alias.{word}"], cwd=self.root, capture_output=True, text=True)
        return proc.stdout.strip() if proc.returncode == 0 else None

    def follow_tags(self) -> bool:
        """Whether the repository's config pushes annotated tags with every push (push.followTags)."""
        proc = subprocess.run(["git", "config", "--bool", "--get", "push.followTags"], cwd=self.root, capture_output=True, text=True)
        return proc.stdout.strip() == "true"

    def kind(self, ref: str) -> str:
        """The object type a ref names (``commit``, ``tag``...), "" when it names none."""
        proc = subprocess.run(["git", "cat-file", "-t", ref], cwd=self.root, capture_output=True, text=True)
        return proc.stdout.strip() if proc.returncode == 0 else ""

    def pending(self, sha: str) -> list[str]:
        """The commits the push sends that no origin branch holds, oldest first."""
        return self.git("rev-list", "--reverse", sha, "--not", "--remotes=origin").split()

    def content(self, sha: str) -> dict:
        import public_guard

        return public_guard.commit_content(self.root, sha)

    def known(self) -> list:
        import public_guard

        return public_guard.known_values(deny=self.root / public_guard.DENY_FILE)


def content_refusal(repo, sha: str) -> str | None:
    """Check 7: the first pushed commit the public-repo guard refuses, and why; an error refuses, naming the error alone."""
    try:
        import public_guard

        known = repo.known()
        for commit in repo.pending(sha):
            info = repo.content(commit)
            emails = [("author", info["author"]), ("committer", info["committer"])]
            why = public_guard.refusal(info["message"], info["added"], info["names"], emails, info["before"], info["after"], known)
            if why:
                return f"{commit[:7]} is refused by the public-repo guard: {why}; amend it before the push (decision 566)."
    except Exception as exc:  # noqa: BLE001 - a push the guard cannot read waits (decision 566 (b))
        what = str(exc) if type(exc).__name__ == "GuardError" else type(exc).__name__  # the guard's own errors hold no value
        return f"The public-repo guard could not read the pushed commits ({what}): the push waits until it can (decision 566 (b))."
    return None


RECORD_REFS = ("docs/team-records", "docs/leather-kb")  # rule (1): the records stay in the private records repository


def target(push: Push, repo) -> tuple[str, str]:
    """The pushed commit's sha and the remote branch it goes to."""
    refspecs = push.positionals[1:]
    if len(refspecs) > 1:
        raise Blocked("This pushes more than one refspec: push one commit, by its sha, to one branch (decision 100).")
    spec = refspecs[0] if refspecs else "HEAD"
    source, _, dest = spec.partition(":")
    if not _:
        dest = repo.current_branch() if source == "HEAD" else source
    dest = dest.removeprefix("refs/heads/")
    sha = repo.rev(source or "HEAD")
    if sha is None:
        raise Blocked(f"The push names '{source}', which is not a commit here (the hook reads the command before the shell expands a variable): write the full sha itself, as `git push origin` followed by the sha, a colon and `refs/heads/` with the branch.")
    return sha, dest


class Blocked(Exception):
    """A check failed; its message is the one sentence the hook prints."""


def _shown(line: str, repo) -> str:
    """A ``git status`` line as a refusal shows it: a name holding a rule's match or a known value withheld (item M-R31,
    round 2's note 16); withheld too when the guard cannot be read."""
    try:
        import public_guard

        return public_guard.shown_name(line, repo.known())
    except Exception:  # noqa: BLE001 - nothing shown rather than a value
        return "a file whose name is withheld"


def decide(command: str, repo, warn=lambda text: None) -> str | None:
    """The sentence that blocks this command, or None to let it run. ``repo`` is a ``GitRepo`` or a test's stand-in."""
    if any(hidden_git(part, "push", repo.alias) for part in split_commands(command)):
        return "This command runs git push in a form the push gate cannot read (after a prefix or a wrapper, inside another program's command text, through an alias, or as send-pack): write it as a plain git push of one sha (decision 566 (b))."
    pushes = find_pushes(command)
    if not pushes:
        return None
    if len(pushes) > 1:
        return "This command holds more than one git push: push one commit at a time, each in its own command, so each is read and gets its own run (decisions 100 and 566)."
    push = pushes[0]
    if "-n" in push.flags or "--dry-run" in push.flags:
        return None
    try:
        return _check_push(push, repo, warn)
    except Blocked as exc:
        return str(exc)


def _check_push(push: Push, repo, warn) -> str | None:
    if any(f.startswith("--force-with-lease") or f in _FORCE for f in push.flags) or any(p.startswith("+") for p in push.positionals[1:]):
        raise Blocked("A force push (or --all, --mirror, --tags) rewrites or widens what the remote holds: ask Dwayne, who pushes it by hand if it is meant.")
    if any(f in _DELETE for f in push.flags) or any(p.startswith(":") for p in push.positionals[1:]):
        raise Blocked("This deletes a branch on the remote: ask Dwayne, who does it by hand if it is meant.")
    sides = [side for spec in push.positionals[1:] for side in spec.partition(":")[::2] if side]
    named = {side.removeprefix("refs/heads/") for side in sides}
    records = "This pushes a records branch, which stays in the private records repository and never goes to jjcad (decision 566, rule 1)."
    if named & set(RECORD_REFS):
        raise Blocked(records)
    # a tag's object carries its own message and tagger, which check 7 does not read (item-check round 1, row 14)
    follow = any(value.lower().startswith("push.followtags") for value in push.configs) or repo.follow_tags()  # round 2's note 15
    tagged = follow or "--follow-tags" in push.flags or any(side.startswith("refs/tags/") for side in sides)
    if tagged or any(repo.kind(spec.partition(":")[0]) == "tag" for spec in push.positionals[1:] if spec.partition(":")[0]):
        raise Blocked("This pushes a tag, whose message and tagger the gate does not read: ask Dwayne, who pushes it by hand if it is meant.")
    sha, branch = target(push, repo)
    if branch in RECORD_REFS:
        raise Blocked(records)
    dirty = repo.dirty()
    if dirty:
        raise Blocked(f"The working tree is not clean ({len(dirty)} changed or untracked file(s), first: {_shown(dirty[0].strip(), repo)}): commit or clear them, run the gate, then push.")
    levels = repo.levels(repo.tree(sha))
    if branch == MAIN:
        if "full" not in levels:
            raise Blocked(f"{sha[:7]} has no full gate record: run `python tools/gate.py full` on that tree before it goes to main.")
        if repo.unpushed(sha):
            raise Blocked(f"{sha[:7]} has commits that are on no origin branch: push them to the chunk branch one at a time first; main only takes commits already run there.")
        why = content_refusal(repo, sha)
        if why:
            raise Blocked(why)
        try:
            runs = repo.runs_on(sha)
        except GhUnavailable as exc:
            raise Blocked(f"The run on {sha[:7]} cannot be checked ({exc}): a merge waits for a green run, so try again when gh works.")
        if not any(r.get("status") == "completed" and r.get("conclusion") == "success" for r in runs):
            raise Blocked(f"{sha[:7]} has no green run yet: a merge waits for its run to finish green (CLAUDE.md).")
        return None
    if not levels & ACCEPTED:
        raise Blocked(f"{sha[:7]} has no gate record for its tree: run `python tools/gate.py quick` (or full) on exactly that tree, then push.")
    ahead = repo.ahead(sha, branch)
    count = repo.unpushed(sha) if ahead is None else ahead
    if count > 1:
        raise Blocked(f"{sha[:7]} is {count} commits ahead of origin/{branch}: push one commit at a time, each by its sha, so each gets its own run (decision 100).")
    why = content_refusal(repo, sha)
    if why:
        raise Blocked(why)
    try:
        run = repo.latest_completed_run(branch)
    except GhUnavailable as exc:
        warn(f"push_gate: gh is not reachable ({exc}); the red-run check is skipped for this push.")
        return None
    if run and run.get("conclusion") != "success":
        number = run.get("number")
        named = re.compile(rf"\brun {number}\b")
        try:
            fixed = ahead is not None and any(named.search(m) for m in repo.messages_after(run["headSha"], branch))
        except RuntimeError:
            fixed = False
        if not fixed and not named.search(repo.message(sha)):
            raise Blocked(f"Run {number} on {branch} is red ({run.get('conclusion')}): the next push is its fix, in a commit whose message names \"run {number}\" (decision 100).")
    return None


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        command = (payload.get("tool_input") or {}).get("command") or ""
        push = find_push(command)
        hidden = any(hidden_git(part, "push") for part in split_commands(command))
        # a git word that is not one of git's own may be an alias of push: read through the repository (round 2, row 2)
        unknown = any(_git_word(part) not in (None, *_GIT_BUILTINS) for part in split_commands(command))
    except Exception:
        return 0
    if push is None and not hidden and not unknown:
        return 0
    try:
        start = Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd())
        if push is not None and push.repo:
            start = (Path(payload.get("cwd") or start) / push.repo).resolve()
        root = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=start, capture_output=True, text=True, check=True).stdout.strip())
        message = decide(command, GitRepo(root), warn=lambda text: print(text, file=sys.stderr))
    except Exception as exc:
        if push is None and not hidden:
            return 0  # an unknown git word outside a repository: no alias of this repository to read
        print(f"push_gate: the push could not be checked ({type(exc).__name__}: {exc}); fix that, then push again.", file=sys.stderr)
        return 2
    if message:
        print(f"push_gate: {message}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
