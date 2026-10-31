"""The side streams (chunk 6 item B11, ``docs/streams.md``): ``tools/stream.py`` and the ownership hook
``tools/hooks/stream_guard.py``, headless, on real git worktrees made in ``tmp_path``: a stream's worktree on its own
branch with its own TMP, the WHERE YOU RUN check, the hook's owned paths, the merge (rebase, owned paths, one squashed
change) and the rejoin, the one desktop lock of every worktree, and the hook's registration."""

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


stream = load("stream", TOOLS / "stream.py")
guard = load("stream_guard", TOOLS / "hooks" / "stream_guard.py")
desktop_lock = load("desktop_lock", TOOLS / "desktop_lock.py")

TABLE = """# Streams

Main checkout: `{main}`

| Name | Branch | Worktree | Owned paths | State | What it is for |
|---|---|---|---|---|---|
| `side` | `side-branch` | `..\\jjcad-side` | `docs/plans/` `notes.md` | planned | a test stream |
| `other` | `other-branch` | `..\\jjcad-other` | `docs/other/` | planned | a second stream |
| `core` | `core-branch` | `..\\jjcad-core` | `jjcad/core/` | planned | a stream that may not be |
"""


def git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd, capture_output=True, text=True, check=True)
    return proc.stdout.strip()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def repo(tmp_path) -> Path:
    main = tmp_path / "jjcad"
    write(main / "docs" / "streams.md", TABLE.format(main=main.resolve()))
    write(main / ".gitignore", ".claude/settings.local.json\n/.tmp/\n.gate/\n")
    write(main / "README.md", "main\n")
    git(main, "init", "-q", "-b", "chunk")
    # the repository's own identity, which its worktrees share: the runner has no global one, and stream.py's rebase
    # commits (run 438)
    git(main, "config", "user.name", "t")
    git(main, "config", "user.email", "t@example.invalid")
    git(main, "add", "-A")
    git(main, "commit", "-q", "-m", "start")
    return main


def edit(path: Path, cwd: Path | None = None) -> dict:
    return {"tool_input": {"file_path": str(path)}, **({"cwd": str(cwd)} if cwd else {})}


def test_new_makes_the_worktree_on_its_branch_with_its_own_tmp_and_where_accepts_both_checkouts(repo):
    made = []
    lines = stream.new(repo, "side", venv=made.append)
    folder = repo.parent / "jjcad-side"
    assert made == [folder.resolve()] and folder.is_dir()
    assert git(folder, "rev-parse", "--abbrev-ref", "HEAD") == "side-branch"
    env = json.loads((folder / ".claude" / "settings.local.json").read_text(encoding="utf-8"))["env"]
    assert env == {"TMP": str(folder.resolve() / ".tmp"), "TEMP": str(folder.resolve() / ".tmp"), "JJCAD_STREAM": "side"}
    assert git(folder, "status", "--porcelain") == ""  # its settings and its TMP are git-ignored
    assert "the new branch side-branch from chunk" in lines[0]
    ok, line = stream.where(folder)
    assert ok and line.startswith("stream side at") and "it edits only docs/plans/, notes.md" in line
    assert stream.where(repo) == (True, f"main checkout {repo.resolve()} on chunk")
    with pytest.raises(stream.StreamError, match="exists already"):
        stream.new(repo, "side", venv=None)


def test_where_refuses_an_unregistered_worktree_and_a_stream_on_another_branch(repo):
    stray = repo.parent / "stray"
    git(repo, "worktree", "add", "-q", "-b", "stray", str(stray))
    ok, line = stream.where(stray)
    assert not ok and "neither the main checkout" in line and line.endswith("STOP")
    stream.new(repo, "side", venv=None)
    folder = repo.parent / "jjcad-side"
    git(folder, "checkout", "-q", "-b", "elsewhere")
    ok, line = stream.where(folder)
    assert not ok and "on elsewhere, not side-branch" in line


def test_the_hook_blocks_an_edit_outside_the_owned_paths_only_in_a_stream_worktree(repo, tmp_path):
    stream.new(repo, "side", venv=None)
    folder = repo.parent / "jjcad-side"
    assert guard.decide(edit(folder / "docs" / "plans" / "a.md"), folder) is None
    assert guard.decide(edit(folder / "notes.md"), folder) is None
    assert guard.decide(edit(folder / ".gate" / "record.json"), folder) is None  # a run folder: the stream's own
    # git-ignored but what runs the hooks (B11's review, finding 4)
    assert "settings.local.json is outside them" in guard.decide(edit(folder / ".claude" / "settings.local.json"), folder)
    assert "x.pth is outside them" in guard.decide(edit(folder / ".venv" / "Lib" / "site-packages" / "x.pth"), folder)
    assert "README.md is outside them" in guard.decide(edit(folder / "README.md"), folder)
    assert "docs/streams.md is outside them" in guard.decide(edit(folder / "docs" / "streams.md"), folder)  # it cannot widen itself
    assert "README.md is outside them" in guard.decide(edit(Path("README.md"), cwd=folder), folder)
    assert "another worktree of this repository" in guard.decide(edit(repo / "README.md"), folder)
    assert guard.decide(edit(tmp_path / "scratch.txt"), folder) is None  # outside the repository
    assert guard.decide(edit(repo / "README.md"), repo) is None  # the main checkout: nothing blocked
    # as Claude Code runs it (exec form): the payload on stdin, the session's folder in CLAUDE_PROJECT_DIR, exit 2 to block
    for target, code in ((folder / "README.md", 2), (folder / "notes.md", 0)):
        proc = subprocess.run(
            [sys.executable, str(TOOLS / "hooks" / "stream_guard.py")],
            input=json.dumps(edit(target)),
            capture_output=True,
            text=True,
            env={**os.environ, "CLAUDE_PROJECT_DIR": str(folder)},
        )
        assert proc.returncode == code, (target, proc.stderr)
        assert ("README.md is outside them" in proc.stderr) == (code == 2)


def test_merge_rebases_the_side_and_stages_it_as_one_change_then_rejoin_moves_the_branch(repo):
    stream.new(repo, "side", venv=None)
    folder = repo.parent / "jjcad-side"
    for n in (1, 2):
        write(folder / "docs" / "plans" / "plan.md", f"draft {n}\n")
        git(folder, "add", "-A")
        git(folder, "commit", "-q", "-m", f"plan {n}")
    write(repo / "README.md", "main moved on\n")
    git(repo, "commit", "-q", "-am", "main work")
    lines = stream.merge(repo, "side")
    assert lines[0].startswith("staged in the main checkout: 1 file(s) from 2 commit(s) of side-branch, rebased on chunk")
    assert git(repo, "diff", "--cached", "--name-only") == "docs/plans/plan.md"
    assert subprocess.run(["git", "merge-base", "--is-ancestor", "chunk", "side-branch"], cwd=repo).returncode == 0  # rebased
    git(repo, "commit", "-q", "-m", "merge stream side")
    assert stream.rejoin(repo, "side")[0].startswith("side-branch now at")
    assert git(repo, "rev-parse", "side-branch") == git(repo, "rev-parse", "HEAD")
    assert (folder / "docs" / "plans" / "plan.md").read_text(encoding="utf-8") == "draft 2\n" and (folder / "README.md").read_text(
        encoding="utf-8"
    ) == "main moved on\n"


def test_merge_refuses_a_side_change_outside_its_owned_paths_and_stages_nothing(repo):
    stream.new(repo, "side", venv=None)
    folder = repo.parent / "jjcad-side"
    write(folder / "README.md", "the side wrote here\n")
    git(folder, "commit", "-q", "-am", "outside")
    with pytest.raises(stream.StreamError, match="changes README.md, outside stream side's owned paths: nothing was merged"):
        stream.merge(repo, "side")
    assert git(repo, "status", "--porcelain") == "" and git(repo, "diff", "--cached", "--name-only") == ""
    with pytest.raises(stream.StreamError, match="holds changes"):
        stream.rejoin(repo, "side")


def test_every_worktree_shares_the_one_desktop_lock(monkeypatch, tmp_path):
    """Window tests in any worktree run under the desktop lock: its mutex name and its record do not follow the
    worktree, its folder or the stream's own TMP."""
    monkeypatch.delenv(desktop_lock.NAME_ENV, raising=False)
    monkeypatch.delenv(desktop_lock.INFO_ENV, raising=False)
    monkeypatch.setenv("TMP", str(tmp_path / ".tmp"))
    monkeypatch.setenv("TEMP", str(tmp_path / ".tmp"))
    monkeypatch.chdir(tmp_path)
    lock = desktop_lock.DesktopLock("a stream's gate run")
    assert lock.name == "Local\\JJCAD_DESKTOP"
    assert lock.info == Path(os.environ["LOCALAPPDATA"]) / "JJCAD" / "desktop_lock.json"


def test_the_hook_is_registered_beside_the_edit_guard_and_the_registry_parses():
    settings = json.loads((REPO / ".claude" / "settings.json").read_text(encoding="utf-8"))
    (entry,) = [e for e in settings["hooks"]["PreToolUse"] if e["matcher"] == "Edit|Write|MultiEdit|NotebookEdit"]
    assert [h["args"] for h in entry["hooks"]] == [["${CLAUDE_PROJECT_DIR}/tools/hooks/edit_guard.py"], ["${CLAUDE_PROJECT_DIR}/tools/hooks/stream_guard.py"]]
    (hook,) = entry["hooks"][1:]
    assert hook["command"] == "${CLAUDE_PROJECT_DIR}/.venv/Scripts/python.exe" and hook["onFailure"] == "block" and hook["type"] == "command"
    streams = stream.read_streams(REPO)
    assert streams and all(s.worktree == f"..\\jjcad-{s.name}" and s.owned for s in streams)
    assert stream.registered_main(REPO) == Path(r"C:\Users\dwayn\Documents\jjcad").resolve()


def test_where_refuses_a_clone_of_the_main_checkout(repo, tmp_path):
    """B11's review, finding 2: a clone holds its own .git, so only the registry's "Main checkout:" line tells it apart."""
    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-q", str(repo), str(clone))
    ok, line = stream.where(clone)
    assert not ok and "a clone or a copy, STOP" in line
    with pytest.raises(stream.StreamError, match="run this from the main checkout"):
        stream.new(clone, "side", venv=None)
    assert stream.where(repo)[0]


def test_merge_refuses_a_file_moved_into_the_owned_paths(repo):
    """B11's review, finding 1: a rename shows its new path only; the old one, outside the owned paths, is refused."""
    stream.new(repo, "side", venv=None)
    folder = repo.parent / "jjcad-side"
    (folder / "docs" / "plans").mkdir(parents=True)
    git(folder, "mv", "README.md", "docs/plans/README.md")
    git(folder, "commit", "-q", "-m", "moved")
    with pytest.raises(stream.StreamError, match="changes README.md, outside stream side's owned paths"):
        stream.merge(repo, "side")
    assert git(repo, "status", "--porcelain") == "" and (repo / "README.md").is_file()


def test_merge_refuses_an_unclean_tree_and_takes_a_conflicting_rebase_back(repo):
    """B11's review, finding 5: the clean-tree check keeps the main checkout's other changes; a conflict leaves the
    side branch where it was and no rebase half done."""
    stream.new(repo, "side", venv=None)
    folder = repo.parent / "jjcad-side"
    write(repo / "scratch.txt", "the main builder's work\n")
    with pytest.raises(stream.StreamError, match="the main checkout is not clean"):
        stream.merge(repo, "side")
    (repo / "scratch.txt").unlink()
    write(folder / "docs" / "plans" / "plan.md", "unsaved\n")
    with pytest.raises(stream.StreamError, match="stream side's worktree is not clean"):
        stream.merge(repo, "side")
    git(folder, "add", "-A")
    git(folder, "commit", "-q", "-m", "the side's plan")
    write(repo / "docs" / "plans" / "plan.md", "the main's plan\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "the main's plan")
    before = git(repo, "rev-parse", "side-branch")
    with pytest.raises(stream.StreamError, match="rebasing side-branch on chunk stopped"):
        stream.merge(repo, "side")
    assert git(repo, "rev-parse", "side-branch") == before and git(repo, "diff", "--cached", "--name-only") == ""
    assert not Path(git(folder, "rev-parse", "--path-format=absolute", "--git-path", "rebase-merge")).exists()


def test_one_side_stream_at_a_time_and_never_the_core_or_the_ui_shell(repo):
    """B11's review, finding 6: build-method.md's one side builder, which never touches jjcad/core, the file format or
    the UI shell."""
    with pytest.raises(stream.StreamError, match="stream core owns jjcad/core/: a side stream never touches"):
        stream.new(repo, "core", venv=None)
    anything = stream.Stream("any", "any-branch", "..\\jjcad-any", ("*",), "planned")
    assert stream.owns(anything, "docs/a.md") and not stream.owns(anything, "jjcad/core/fileformat.py") and not stream.owns(anything, "jjcad/ui/main_window.py")
    stream.new(repo, "side", venv=None)
    with pytest.raises(stream.StreamError, match="stream side's worktree exists: one side stream at a time"):
        stream.new(repo, "other", venv=None)
