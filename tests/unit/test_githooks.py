"""Git's own hooks (item M-R31's amendment (j), decisions 576 and 577): the shims in ``tools/githooks`` run the
public-repo guard on every commit and push git makes, whatever command line makes it, and fail closed.

How the shims' interpreter is present wherever these tests run, the runner included (S317): a shim runs the venv's
Python at its own repository's root (``.venv/Scripts/python.exe``, found from the shim's own place, no environment
variable). The hosted runner has no ``.venv``, so this module builds one template folder once: a venv made with
``python -m venv --without-pip`` (the guard needs the standard library alone) beside copies of the three shims and of
``tools/public_guard.py``. Each test repository's ``core.hooksPath`` names the template's shims folder, so git runs the
committed shims, which run the committed guard on the test's repository.

Every refused input is built from parts at run time (H8), from values ``git log -S`` finds nowhere (decision 576 (f)).
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tools" / "hooks"))

import public_guard as pg  # noqa: E402
import push_gate  # noqa: E402

TOKEN = "gh" + "p_" + "Q7" * 18
OTHER = "someone" + "@" + "mail.invalid"
PRIVATE = "10" + ".20.30.40"
SHIMS = REPO / "tools" / "githooks"


def git(cwd: Path, *args: str, check: bool = True, **kwargs) -> subprocess.CompletedProcess:
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kwargs)
    if check and done.returncode:
        raise AssertionError(f"git {' '.join(args)} failed: {done.stderr}")
    return done


@pytest.fixture(scope="module")
def template(tmp_path_factory) -> Path:
    """The shims' root: a venv of the standard library, the three shims and the guard, as committed."""
    root = tmp_path_factory.mktemp("hooks-root")
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(root / ".venv")], check=True, capture_output=True)
    shutil.copytree(SHIMS, root / "tools" / "githooks")
    shutil.copy2(REPO / "tools" / "public_guard.py", root / "tools" / "public_guard.py")
    assert (root / ".venv" / "Scripts" / "python.exe").is_file(), "the venv the shims run was not made"
    return root


class Work:
    """A repository and its bare origin; the noreply address as its author."""

    def __init__(self, base: Path):
        self.path, self.origin = base / "work", base / "origin.git"
        git(base, "init", "-q", "--bare", str(self.origin))
        git(base, "init", "-q", "-b", "main", str(self.path))
        git(self.path, "remote", "add", "origin", str(self.origin))
        git(self.path, "config", "user.name", "D")
        git(self.path, "config", "user.email", pg.NOREPLY)

    def write(self, name: str, text: str) -> None:
        (self.path / name).parent.mkdir(parents=True, exist_ok=True)
        (self.path / name).write_text(text, encoding="utf-8")

    def commit(self, message: str = "P2: a change", *more: str) -> subprocess.CompletedProcess:
        git(self.path, "add", "-A")
        return git(self.path, "commit", "-q", "-m", message, *more, check=False)

    def push(self, *refspecs: str) -> subprocess.CompletedProcess:
        return git(self.path, "push", "-q", "origin", *refspecs, check=False)


def use_hooks(work: Work, root: Path) -> None:
    """Git's own hooks for this repository: its core.hooksPath names the shims."""
    git(work.path, "config", "core.hooksPath", (root / "tools" / "githooks").as_posix())


def refused(done: subprocess.CompletedProcess, rule: str) -> bool:
    return done.returncode != 0 and f"({rule})" in done.stderr


@pytest.fixture
def work(tmp_path) -> Work:
    made = Work(tmp_path)
    made.write("a.md", "one line\n")
    assert made.commit("P2: the first").returncode == 0
    assert made.push("HEAD:refs/heads/main").returncode == 0
    return made


def test_a_clean_commit_and_push_pass_and_a_staged_secret_is_refused(template, work):
    """F4: through the shims a clean commit and a clean push pass, and pre-commit refuses a staged secret by its rule's
    name, so a shim that cannot start fails here."""
    use_hooks(work, template)
    work.write("b.md", "two\n")
    assert work.commit("P2: clean").returncode == 0, "a clean commit was refused"
    assert work.push("HEAD:refs/heads/main").returncode == 0, "a clean push was refused"
    work.write("c.md", "the key " + TOKEN + "\n")
    done = work.commit("P2: c")
    assert refused(done, "token") and TOKEN not in done.stderr, done.stderr
    assert git(work.origin, "rev-parse", "main").stdout.strip() == git(work.path, "rev-parse", "HEAD").stdout.strip()


def _local_records_branch(work: Work) -> subprocess.CompletedProcess:
    git(work.path, "branch", "docs/team-records")
    return work.push("docs/team-records:refs/heads/elsewhere")


REFUSALS = [
    ("another author (pre-commit)", lambda w: w.commit("P2: d", "--allow-empty", "--author", f"O <{OTHER}>"), "author"),
    ("a private address in the message (commit-msg)", lambda w: w.commit("P2: e at " + PRIVATE, "--allow-empty"), "private-address"),
    ("a records branch on the remote side (pre-push)", lambda w: w.push("HEAD:refs/heads/docs/team-records"), "record-ref"),
    ("a records branch in another case (pre-push)", lambda w: w.push("HEAD:refs/heads/Docs/Leather-KB"), "record-ref"),
    ("a records branch on the local side (pre-push)", _local_records_branch, "record-ref"),
    ("a tag (pre-push)", lambda w: w.push("HEAD:refs/tags/v1"), "remote-ref"),
    ("a deletion (pre-push)", lambda w: w.push(":refs/heads/main"), "deletion"),
]


@pytest.mark.parametrize("what, act, rule", REFUSALS, ids=[r[0] for r in REFUSALS])
def test_gits_own_hooks_refuse_each_rule_by_its_name(template, work, what, act, rule):
    """(j) and F6: pre-commit refuses another author, commit-msg a private address, and pre-push a records name on
    either side (case ignored), a tag and a deletion; each refusal names its rule."""
    use_hooks(work, template)
    done = act(work)
    assert refused(done, rule), f"{what}: {done.returncode} {done.stderr}"


def test_a_commit_and_a_push_in_forms_the_claude_hooks_do_not_read_are_refused_by_gits_hooks(template, work, tmp_path):
    """(o): a script file that runs git commit and git push, and PowerShell's ``$r = git push``, reach git's hooks."""
    use_hooks(work, template)
    script = tmp_path / "go.py"
    script.write_text(
        "import subprocess, sys\n"
        "done = subprocess.run(['git', *sys.argv[1:]], capture_output=True, text=True)\n"
        "sys.stderr.write(done.stderr)\n"
        "sys.exit(done.returncode)\n",
        encoding="utf-8",
    )
    work.write("c.md", "the key " + TOKEN + "\n")
    git(work.path, "add", "-A")
    done = subprocess.run([sys.executable, str(script), "commit", "-q", "-m", "P2: c"], cwd=work.path, capture_output=True, text=True)
    assert refused(done, "token"), done.stderr
    git(work.path, "-c", f"core.hooksPath={(work.path / 'no-hooks').as_posix()}", "commit", "-q", "-m", "P2: c")  # made past the hooks
    done = subprocess.run([sys.executable, str(script), "push", "-q", "origin", "HEAD:refs/heads/main"], cwd=work.path, capture_output=True, text=True)
    assert refused(done, "token"), done.stderr
    shell = shutil.which("pwsh") or shutil.which("powershell")
    assert shell, "no PowerShell to run the statement form"
    statement = "$r = git push -q origin HEAD:refs/heads/main 2>&1; $r | Out-String | Write-Output; exit $LASTEXITCODE"
    done = subprocess.run([shell, "-NoProfile", "-Command", statement], cwd=work.path, capture_output=True, text=True)
    assert done.returncode != 0 and "(token)" in done.stdout + done.stderr, done.stdout + done.stderr


def test_a_commit_only_a_stale_remote_tracking_ref_holds_is_read_at_the_push(template, work):
    """F5: the remote's heads and tags are read with ``git ls-remote`` at the push, so a commit that only a
    remote-tracking ref the remote no longer holds names is read and refused, by git's pre-push and by the push gate's
    checks 3 and 7 alike."""
    work.write("c.md", "the key " + TOKEN + "\n")
    assert work.commit("P2: c").returncode == 0
    secret = git(work.path, "rev-parse", "HEAD").stdout.strip()
    assert work.push("HEAD:refs/heads/side").returncode == 0
    git(work.path, "fetch", "-q", "origin")
    git(work.origin, "update-ref", "-d", "refs/heads/side")  # the remote drops it; origin/side stays here
    assert git(work.path, "rev-parse", "origin/side").stdout.strip() == secret
    gate = push_gate.GitRepo(work.path)
    assert gate.pending(secret) == [secret] and gate.unpushed(secret) == 1, "the push gate took the stale ref for the remote's"
    assert gate.ahead(secret, "main") == 1
    why = push_gate.content_refusal(gate, secret)
    assert why and "(token)" in why, why
    use_hooks(work, template)
    done = work.push(f"{secret}:refs/heads/main")
    assert refused(done, "token"), done.stderr


def broken(template: Path, tmp_path: Path, name: str) -> Path:
    """A copy of the template whose entry point raises for one hook, outside the guard's own error handling."""
    root = tmp_path / f"broken-{name}"
    shutil.copytree(template / "tools", root / "tools")
    shutil.copytree(template / ".venv", root / ".venv")
    guard = root / "tools" / "public_guard.py"
    text = guard.read_text(encoding="utf-8")
    hook = (
        "\n\n_run_hook = run_hook\n\n\ndef run_hook(name, args, stdin=()):\n    if name == "
        + repr(name)
        + ":\n        raise RuntimeError('a made fault')\n    return _run_hook(name, args, stdin)\n"
    )
    guard.write_text(text.replace('\n\nif __name__ == "__main__":', hook + '\n\nif __name__ == "__main__":'), encoding="utf-8")
    return root


@pytest.mark.parametrize("name", pg.SHIMS)
def test_each_shim_exits_non_zero_when_its_entry_point_raises(template, work, tmp_path, name):
    """F7: a shim carries its entry point's exit status (``exec``), so a raise refuses the commit or the push."""
    use_hooks(work, broken(template, tmp_path, name))
    work.write("b.md", "two\n")
    done = work.commit("P2: b") if name != "pre-push" else (work.commit("P2: b"), work.push("HEAD:refs/heads/main"))[1]
    assert done.returncode != 0 and "a made fault" in done.stderr, f"{name}: {done.stderr}"


def test_the_guards_own_error_refuses_and_names_its_kind(template, work):
    """An error inside the guard (here a deny file it cannot read) refuses through each hook, in plain words."""
    use_hooks(work, template)
    work.write(".gate/public-deny.txt", "")
    (work.path / ".gate" / "public-deny.txt").write_bytes(b"\x80\x81 not text")
    work.write(".gitignore", ".gate/\n")
    done = work.commit("P2: b")
    assert refused(done, "guard-error") and "public-deny.txt is neither UTF-8" in done.stderr, done.stderr


def test_the_shims_hold_no_cr_and_run_the_venv_at_their_own_root(template):
    """F7: LF line ends (.gitattributes keeps them), ``#!/bin/sh``, the interpreter found from the shim's own place
    and no environment variable choosing it; the venv the tests build is there."""
    attributes = (REPO / ".gitattributes").read_text(encoding="utf-8").splitlines()
    assert "tools/githooks/** text eol=lf" in attributes
    for name in pg.SHIMS:
        data = (SHIMS / name).read_bytes()
        assert b"\r" not in data, f"{name} holds a CR"
        text = data.decode("utf-8")
        assert text.startswith("#!/bin/sh\n"), name
        code = [line for line in text.splitlines() if line.strip() and not line.startswith("#")]
        assert code == [
            'root=$(cd "$(dirname "$0")/../.." && pwd) || exit 1',
            f'exec "$root/.venv/Scripts/python.exe" "$root/tools/public_guard.py" hook {name} "$@"',
        ], f"{name}'s code is not the shim decision 577 (F7) describes: {code}"
        assert set(re.findall(r"\$\{?(\w+|[@0])", "\n".join(code))) <= {"root", "0", "@"}, f"{name} reads an environment variable"
    assert (template / ".venv" / "Scripts" / "python.exe").is_file()


def committed_shims(work: Work) -> None:
    """The shims committed as jjcad commits them, with the attributes line that keeps their LF on a checkout (without it,
    git's autocrlf writes CRLF and the shim no longer matches HEAD's)."""
    shutil.copytree(SHIMS, work.path / "tools" / "githooks")
    shutil.copy2(REPO / ".gitattributes", work.path / ".gitattributes")
    git(work.path, "add", "--chmod=+x", "tools/githooks")
    assert work.commit("P2: the shims").returncode == 0


def test_the_shims_are_executable_and_one_that_is_not_is_a_problem(work):
    """Item-check round 4, row 6: git on POSIX skips a hook that is not executable, so the shims are committed 100755
    and the check names a shim that is not."""
    rows = git(REPO, "ls-files", "-s", "--", "tools/githooks/").stdout.splitlines()
    assert sorted(row.split()[0] for row in rows) == ["100755"] * len(pg.SHIMS), rows
    shutil.copytree(SHIMS, work.path / "tools" / "githooks")
    shutil.copy2(REPO / ".gitattributes", work.path / ".gitattributes")
    assert work.commit("P2: the shims, not executable").returncode == 0
    git(work.path, "config", "core.hooksPath", "tools/githooks")
    assert pg.hooks_problem(work.path) == "tools/githooks/pre-commit is not executable in the index (mode 100644)"
    git(work.path, "add", "--chmod=+x", "tools/githooks")
    assert pg.hooks_problem(work.path) is None


def test_hooks_install_sets_the_folder_once_and_the_check_stops_when_unset_another_or_a_shim_differs(template, work, monkeypatch, capsys):
    """(j): the install command sets core.hooksPath in the repository's own configuration and a second run changes
    nothing; the check names the cause and the install command, for an unset value, another folder and a changed shim.
    Since item M-R33 (e) the check also runs the commit-msg hook, so the repository is given the venv and the guard its
    shims run (untracked, as jjcad's own .venv is)."""
    assert pg.hooks_problem(work.path) == "HEAD holds no tools/githooks/"
    assert pg.hooks_problem(work.path, need_head=False) is None
    committed_shims(work)
    assert pg.hooks_problem(work.path) == "core.hooksPath is unset, not tools/githooks"
    assert pg.install(work.path).startswith("set core.hooksPath to tools/githooks")
    config = (work.path / ".git" / "config").read_bytes()
    assert pg.hooks_problem(work.path) is None
    assert "nothing changed" in pg.install(work.path) and (work.path / ".git" / "config").read_bytes() == config
    git(work.path, "config", "core.hooksPath", "elsewhere")
    assert pg.hooks_problem(work.path) == "core.hooksPath reads another folder, not tools/githooks"
    git(work.path, "config", "core.hooksPath", "tools/githooks")
    with open(work.path / "tools" / "githooks" / "pre-push", "ab") as shim:
        shim.write(b"exit 0\n")
    assert pg.hooks_problem(work.path) == "tools/githooks/pre-push differs from HEAD's"
    monkeypatch.setattr(pg, "REPO", work.path)
    assert pg.main(["hooks", "check"]) == 1
    line = capsys.readouterr().out.strip()
    assert line.startswith("STOP: git's own hooks are not set") and pg.INSTALL in line and "differs from HEAD's" in line, line
    git(work.path, "checkout", "HEAD", "--", "tools/githooks")
    given_the_shims_venv(work.path, template)
    assert pg.main(["hooks", "check"]) == 0
    out = capsys.readouterr().out
    assert "are set" in out and f"refused it by its rule ({pg.PROOF_RULE})" in out, out


def given_the_shims_venv(path: Path, template: Path) -> None:
    """The venv and the guard a repository's committed shims run (``$root/.venv``, ``$root/tools/public_guard.py``),
    copied from the template and left untracked."""
    shutil.copytree(template / ".venv", path / ".venv")
    shutil.copy2(template / "tools" / "public_guard.py", path / "tools" / "public_guard.py")


def shimmed(base: Path, template: Path, commit_msg: bytes | None = None) -> Work:
    """A repository whose HEAD holds the shims, executable, and whose core.hooksPath reads them, with the venv and the
    guard they run beside them untracked; ``commit_msg``, a commit-msg shim of other bytes committed in its place."""
    base.mkdir(parents=True, exist_ok=True)
    made = Work(base)
    committed_shims(made)
    if commit_msg is not None:
        (made.path / "tools" / "githooks" / "commit-msg").write_bytes(commit_msg)
        assert made.commit("P2: another commit-msg shim").returncode == 0
    git(made.path, "config", "core.hooksPath", "tools/githooks")
    given_the_shims_venv(made.path, template)
    assert pg.hooks_problem(made.path) is None, pg.hooks_problem(made.path)
    return made


def test_a_shim_changed_only_in_the_index_is_refused_by_the_check_and_by_a_plain_commit(template, tmp_path, monkeypatch, capsys):
    """Item M-R33 (c) (decision 578 (a), Mr. Hamilton's G1): a shim changed and staged, its working-tree copy put back to
    HEAD's, would go into the next commit unseen by a working-tree compare: ``hooks check`` stops on it and the commit
    guard refuses a plain commit before it; a file staged in the hooks folder that HEAD lacks is refused too."""
    import commit_guard

    made = shimmed(tmp_path, template)
    shim = made.path / "tools" / "githooks" / "pre-commit"
    kept = shim.read_bytes()
    shim.write_bytes(b"#!/bin/sh\nexit 0\n")
    git(made.path, "add", "tools/githooks/pre-commit")
    shim.write_bytes(kept)  # the working tree as HEAD holds it; the change stays staged
    assert git(made.path, "diff", "--quiet", "HEAD", "--", "tools/githooks", check=False).returncode == 0  # the working tree is HEAD's
    assert git(made.path, "diff", "--cached", "--quiet", "--", "tools/githooks", check=False).returncode == 1  # the index is not
    why = pg.hooks_problem(made.path)
    assert why == "tools/githooks/pre-commit's staged copy in the index differs from HEAD's", why
    monkeypatch.setattr(pg, "REPO", made.path)
    assert pg.main(["hooks", "check"]) == 1
    line = capsys.readouterr().out.strip()
    assert line.startswith("STOP: git's own hooks are not set") and "staged copy in the index differs from HEAD's" in line, line
    refusal = commit_guard.public_refusal('git commit -q -m "P2: x"', made.path, known=[])
    assert refusal and "pre-commit's staged copy in the index differs from HEAD's" in refusal, refusal
    git(made.path, "reset", "-q", "--", "tools/githooks/pre-commit")
    assert pg.hooks_problem(made.path) is None
    (made.path / "tools" / "githooks" / "post-commit").write_bytes(b"#!/bin/sh\nexit 0\n")
    git(made.path, "add", "tools/githooks/post-commit")
    assert pg.hooks_problem(made.path) == "tools/githooks/post-commit is staged in the index, and HEAD holds no such file"
    git(made.path, "rm", "-q", "--cached", "tools/githooks/post-commit")
    (made.path / "tools" / "githooks" / "post-commit").unlink()
    # item-check round 1, Mr. Hamilton's row 1: a file of the same name in a sub-folder, holding HEAD's shim, staged
    # executable after the lax one, must not stand in for it (each file is read by its path in the folder)
    shim.write_bytes(b"#!/bin/sh\nexit 0\n")
    git(made.path, "add", "tools/githooks/pre-commit")
    shim.write_bytes(kept)
    (made.path / "tools" / "githooks" / "sub").mkdir()
    (made.path / "tools" / "githooks" / "sub" / "pre-commit").write_bytes(kept)
    git(made.path, "add", "--chmod=+x", "tools/githooks/sub/pre-commit")
    assert pg.hooks_problem(made.path) == "tools/githooks/pre-commit's staged copy in the index differs from HEAD's", pg.hooks_problem(made.path)


@pytest.mark.parametrize("hook_run", [True, False], ids=["git hook run", "a made commit"])
def test_the_hooks_check_shows_the_commit_msg_hook_refusing_a_made_message_by_its_rule(template, tmp_path, monkeypatch, capsys, hook_run):
    """Item M-R33 (e) (decision 578 (a), Mr. Hamilton's G4): the hooks set as HEAD holds them are also shown to run: git's
    own commit-msg hook, run on a made message holding a private address (by ``git hook run``, or for a git before 2.36 by
    a made commit in a temporary repository with these hooks), refuses it by its rule, and the check's line names the
    rule; a committed commit-msg shim that exits 0 passes the set check but not this one, and the check stops."""
    made = shimmed(tmp_path / "good", template)
    why, how = pg.hooks_proof(made.path, hook_run=hook_run)
    assert why is None and ("git hook run" in how) is hook_run, (why, how)
    monkeypatch.setattr(pg, "REPO", made.path)
    assert pg.main(["hooks", "check"]) == 0
    out = capsys.readouterr().out
    assert f"refused it by its rule ({pg.PROOF_RULE})" in out and pg.PROOF_RULE == "private-address", out
    lax = shimmed(tmp_path / "lax", template, commit_msg=b"#!/bin/sh\nexit 0\n")
    why, _how = pg.hooks_proof(lax.path, hook_run=hook_run)
    assert why and "let a made message holding a private address through" in why, why
    monkeypatch.setattr(pg, "REPO", lax.path)
    assert pg.main(["hooks", "check"]) == 1
    line = capsys.readouterr().out.strip()
    assert line.startswith("STOP: git's own hooks are not set") and "let a made message holding a private address through" in line, line
    # item-check round 1, the reviewer's note 9: a hook that refuses by another rule is named by that rule
    odd = shimmed(tmp_path / "odd", template, commit_msg=b"#!/bin/sh\necho 'refused (token)' >&2\nexit 1\n")
    why, _how = pg.hooks_proof(odd.path, hook_run=hook_run)
    assert why and "by the rule token, not by the rule private-address" in why, why


def test_the_claude_hooks_refuse_a_plain_commit_or_push_while_gits_hooks_are_not_set(work):
    """(k): where HEAD holds tools/githooks, the commit guard and the push gate refuse a plain commit or push while
    core.hooksPath does not read it or a shim differs from HEAD's (read by the hook's own subprocess)."""
    import commit_guard

    committed_shims(work)
    gate = push_gate.GitRepo(work.path)
    assert "is unset" in (gate.hooks() or "")
    why = commit_guard.public_refusal('git commit -q -m "P2: x"', work.path, known=[])
    assert why and "git's own hooks are not set" in why and "is unset" in why, why
    git(work.path, "config", "core.hooksPath", "tools/githooks")
    assert gate.hooks() is None
    assert commit_guard.public_refusal('git commit -q -m "P2: x"', work.path, known=[]) is None
    (work.path / "tools" / "githooks" / "pre-commit").write_bytes(b"#!/bin/sh\nexit 0\n")
    assert "differs from HEAD's" in (gate.hooks() or "")
    why = commit_guard.public_refusal('git commit -q -m "P2: x"', work.path, known=[])
    assert why and "differs from HEAD's" in why, why
