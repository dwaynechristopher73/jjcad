"""The side streams (chunk 6 item B11, ``docs/streams.md``): one more Claude Code session in its own worktree.

    python tools/stream.py list                  the registered streams and their worktrees
    python tools/stream.py where                 the WHERE YOU RUN check: the main checkout or a worktree
                                                 docs/streams.md registers, on its branch (exit 0); else exit 1
    python tools/stream.py new NAME [--skip-venv] from the main checkout: the worktree ..\\jjcad-NAME on the stream's
                                                 branch, its own .venv and its own TMP
    python tools/stream.py merge NAME            from the main checkout: the side branch rebased on the main branch in
                                                 its worktree, its changes (all inside its owned paths) staged here as
                                                 one squashed change; prints the commits and the next steps
    python tools/stream.py rejoin NAME           after the squashed commit: the side branch moved to it

The registry is the main checkout's ``docs/streams.md`` (one table row per stream, its cells in backticks), never a
worktree's copy, so a stream cannot widen its own paths. ``tools/hooks/stream_guard.py`` uses ``where_stream`` and
``owns``. Errors are one plain sentence (exit 1).
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STREAMS = Path("docs") / "streams.md"
_ROW = re.compile(r"^\| `(?P<name>[\w-]+)` \| `(?P<branch>[^`]+)` \| `(?P<worktree>[^`]+)` \| (?P<owned>[^|]+) \| (?P<state>[^|]+) \|")
_MAIN = re.compile(r"^Main checkout: `(?P<path>[^`]+)`")
# what a side stream never touches (build-method.md's side builder row): the core with the file format, and the UI shell
FORBIDDEN = ("jjcad/core/", "jjcad/ui/", "jjcad/plugins/shell/")


class StreamError(Exception):
    """A request refused; the message is the sentence printed."""


@dataclass(frozen=True)
class Stream:
    name: str
    branch: str
    worktree: str
    owned: tuple[str, ...]
    state: str

    def folder(self, main: Path) -> Path:
        return (main / self.worktree.replace("\\", "/")).resolve()


def git(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def checked(args: list[str], cwd: Path) -> str:
    proc = git(args, cwd)
    if proc.returncode:
        raise StreamError(f"git {' '.join(args)} failed in {cwd}: {proc.stderr.strip() or proc.stdout.strip()}")
    return proc.stdout.strip()


def toplevel(start: Path) -> Path:
    return Path(checked(["rev-parse", "--show-toplevel"], start)).resolve()


def main_checkout(start: Path) -> Path:
    """The main checkout: the folder that holds the repository's own ``.git`` directory."""
    return Path(checked(["rev-parse", "--path-format=absolute", "--git-common-dir"], start)).parent.resolve()


def current_branch(start: Path) -> str:
    return checked(["rev-parse", "--abbrev-ref", "HEAD"], start)


def read_streams(main: Path) -> list[Stream]:
    path = main / STREAMS
    if not path.is_file():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = _ROW.match(line)
        if m:
            out.append(Stream(m["name"], m["branch"], m["worktree"], tuple(re.findall(r"`([^`]+)`", m["owned"])), m["state"].strip()))
    return out


def registered_main(main: Path) -> Path | None:
    """The main checkout the registry names (its "Main checkout:" line), resolved; None when it names none."""
    path = main / STREAMS
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            m = _MAIN.match(line)
            if m:
                return Path(m["path"]).resolve()
    return None


def find(main: Path, name: str) -> Stream:
    for stream in read_streams(main):
        if stream.name == name:
            return stream
    raise StreamError(f"{STREAMS.as_posix()} registers no stream named {name}: add its row in the main checkout first")


def owns(stream: Stream, rel: str) -> bool:
    """A path (relative to the worktree, with /) inside the stream's owned paths: a folder ending in /, a file, or a
    pattern with * (fnmatch); never one under FORBIDDEN, whatever a row says."""
    if rel.startswith(FORBIDDEN):
        return False
    for entry in stream.owned:
        if entry.endswith("/"):
            if rel.startswith(entry):
                return True
        elif rel == entry or fnmatch.fnmatchcase(rel, entry):
            return True
    return False


def where_stream(start: Path) -> tuple[Path, Path, Stream | None]:
    """The worktree holding ``start``, the main checkout, and the registered stream that worktree is (None for the main
    checkout, an unregistered worktree, or any worktree of a repository whose main checkout is not the registered one)."""
    top, main = toplevel(start), main_checkout(start)
    if top == main or registered_main(main) != main:
        return top, main, None
    return top, main, next((s for s in read_streams(main) if s.folder(main) == top), None)


def where(start: Path) -> tuple[bool, str]:
    top, main, stream = where_stream(start)
    branch = current_branch(top)
    registered = registered_main(main)
    if registered != main:
        return False, f"{top} belongs to a checkout at {main}, not the main checkout {STREAMS.as_posix()} names ({registered}): a clone or a copy, STOP"
    if top == main:
        return True, f"main checkout {top} on {branch}"
    if stream is None:
        return False, f"{top} is neither the main checkout ({main}) nor a worktree {STREAMS.as_posix()} registers: STOP"
    if branch != stream.branch:
        return False, f"{top} is stream {stream.name}'s worktree but it is on {branch}, not {stream.branch}: STOP"
    return True, f"stream {stream.name} at {top} on {branch}; it edits only {', '.join(stream.owned)}"


def dirty(folder: Path) -> list[str]:
    return [line for line in checked(["status", "--porcelain"], folder).splitlines() if line.strip()]


def from_main(start: Path) -> Path:
    top, main = toplevel(start), main_checkout(start)
    if top != main or registered_main(main) != main:
        raise StreamError(f"run this from the main checkout {STREAMS.as_posix()} names ({registered_main(main)}), not from {top}")
    return main


def make_venv(folder: Path) -> None:
    """The worktree's own .venv from the same pyproject.toml, made by the base interpreter of the running one."""
    base = getattr(sys, "_base_executable", sys.executable)
    for args in (
        [base, "-m", "venv", str(folder / ".venv")],
        [str(folder / ".venv" / "Scripts" / "python.exe"), "-m", "pip", "install", "-e", ".[dev,handson,mcp]"],
    ):
        proc = subprocess.run(args, cwd=folder, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode:
            last = ((proc.stderr or proc.stdout).strip().splitlines() or ["no output"])[-1]
            raise StreamError(
                f"{' '.join(args[:3])} failed in {folder} ({last}); the worktree is made: finish its .venv by hand or remove it with git worktree remove"
            )


def new(start: Path, name: str, venv: Callable[[Path], None] | None = make_venv) -> list[str]:
    main = from_main(start)
    stream = find(main, name)
    folder = stream.folder(main)
    if folder.exists():
        raise StreamError(f"{folder} exists already: open the stream's session there, or remove it with git worktree remove first")
    banned = [e for e in stream.owned if e.startswith(FORBIDDEN) or any(f.startswith(e.rstrip("*")) for f in FORBIDDEN)]
    if banned:
        raise StreamError(f"stream {name} owns {banned[0]}: a side stream never touches jjcad/core (the file format with it) or the UI shell")
    live = [s.name for s in read_streams(main) if s.name != name and s.folder(main).exists()]
    if live:
        raise StreamError(f"stream {live[0]}'s worktree exists: one side stream at a time (build-method.md's side builder)")
    base = current_branch(main)
    if git(["rev-parse", "--verify", "--quiet", f"refs/heads/{stream.branch}"], main).returncode == 0:
        checked(["worktree", "add", str(folder), stream.branch], main)
        made = f"the worktree {folder} on the existing branch {stream.branch}"
    else:
        checked(["worktree", "add", "-b", stream.branch, str(folder), base], main)
        made = f"the worktree {folder} on the new branch {stream.branch} from {base}"
    tmp = folder / ".tmp"
    tmp.mkdir(exist_ok=True)
    settings = folder / ".claude" / "settings.local.json"
    settings.parent.mkdir(exist_ok=True)
    settings.write_text(json.dumps({"env": {"TMP": str(tmp), "TEMP": str(tmp), "JJCAD_STREAM": name}}, indent=2) + "\n", encoding="utf-8")
    lines = [made, f"its TMP and TEMP: {tmp} (in {settings.relative_to(folder).as_posix()}, git-ignored)"]
    if venv is not None:
        venv(folder)
        lines.append(f'its own .venv: {folder / ".venv"} (pip install -e ".[dev,handson,mcp]")')
    lines.append(f"open the stream's Claude Code session on {folder}; it edits only {', '.join(stream.owned)}")
    return lines


def merge(start: Path, name: str) -> list[str]:
    main = from_main(start)
    stream = find(main, name)
    folder = stream.folder(main)
    if not folder.is_dir():
        raise StreamError(f"stream {name} has no worktree at {folder}")
    main_branch = current_branch(main)
    for where_, files in (("the main checkout", dirty(main)), (f"stream {name}'s worktree", dirty(folder))):
        if files:
            raise StreamError(f"{where_} is not clean ({len(files)} changed or untracked file(s), first: {files[0].strip()}): commit or clear them first")
    if current_branch(folder) != stream.branch:
        raise StreamError(f"stream {name}'s worktree is on {current_branch(folder)}, not {stream.branch}")
    rebase = git(["rebase", main_branch], folder)
    if rebase.returncode:
        git(["rebase", "--abort"], folder)
        why = ((rebase.stdout + rebase.stderr).strip().splitlines() or ["no output"])[0]
        raise StreamError(
            f"rebasing {stream.branch} on {main_branch} stopped ({why}) and was taken back: the stream's session rebases and resolves it, then merge again"
        )
    # --no-renames: a file moved into the owned paths shows its old path as deleted, which the owned-paths check refuses
    changed = [p for p in checked(["diff", "--no-renames", "--name-only", f"{main_branch}..{stream.branch}"], main).splitlines() if p]
    if not changed:
        return [f"nothing to merge: {stream.branch} holds no change beside {main_branch}"]
    outside = [p for p in changed if not owns(stream, p)]
    if outside:
        raise StreamError(
            f"{stream.branch} changes {outside[0]}"
            + (f" and {len(outside) - 1} more" if len(outside) > 1 else "")
            + f", outside stream {name}'s owned paths: nothing was merged"
        )
    commits = checked(["log", "--reverse", "--format=%h %s", f"{main_branch}..{stream.branch}"], main).splitlines()
    checked(["merge", "--squash", stream.branch], main)
    return [
        f"staged in the main checkout: {len(changed)} file(s) from {len(commits)} commit(s) of {stream.branch}, rebased on {main_branch}:",
        *(f"  {c}" for c in commits),
        f"next: python tools/gate.py full; commit with -F, the message naming stream {name} and those commits; push it by its sha; then python tools/stream.py rejoin {name}",
    ]


def rejoin(start: Path, name: str) -> list[str]:
    main = from_main(start)
    stream = find(main, name)
    folder = stream.folder(main)
    head = checked(["rev-parse", "HEAD"], main)
    base = checked(["merge-base", head, stream.branch], main)
    side = [p for p in checked(["diff", "--no-renames", "--name-only", f"{base}..{stream.branch}"], main).splitlines() if p]
    if side and git(["diff", "--quiet", stream.branch, head, "--", *side], main).returncode:
        raise StreamError(f"{stream.branch} holds changes {head[:7]} does not ({side[0]} first): merge it first")
    if dirty(folder):
        raise StreamError(f"stream {name}'s worktree is not clean: commit or clear it first")
    checked(["reset", "--keep", head], folder)
    return [f"{stream.branch} now at {head[:7]}: stream {name} goes on from the merged commit"]


def listing(start: Path) -> list[str]:
    main = main_checkout(start)
    lines = []
    for s in read_streams(main):
        folder = s.folder(main)
        there = f"worktree at {folder} on {current_branch(folder)}" if folder.is_dir() else f"no worktree yet ({folder})"
        lines.append(f"{s.name}: branch {s.branch}, {s.state}, owns {', '.join(s.owned)}; {there}")
    return lines or [f"{STREAMS.as_posix()} registers no stream"]


def main(argv: list[str] | None = None, start: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    sub.add_parser("where")
    n = sub.add_parser("new")
    n.add_argument("name")
    n.add_argument("--skip-venv", action="store_true", help="make the worktree only (the .venv later, by hand)")
    for command in ("merge", "rejoin"):
        sub.add_parser(command).add_argument("name")
    args = parser.parse_args(argv)
    start = start or Path.cwd()
    try:
        if args.command == "where":
            ok, line = where(start)
            print(line)
            return 0 if ok else 1
        if args.command == "list":
            lines = listing(start)
        elif args.command == "new":
            lines = new(start, args.name, venv=None if args.skip_venv else make_venv)
        elif args.command == "merge":
            lines = merge(start, args.name)
        else:
            lines = rejoin(start, args.name)
    except StreamError as exc:
        print(f"stream: {exc}")
        return 1
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
