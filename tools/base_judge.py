"""A change never judges itself (item M-R15; decisions 548, 549 and 553 (a); Mr. Hamilton's H6, B4 and B5).

An item whose diff touches a checker file passes only on gates and checks run with those files as they stood at the
item's base commit, the commit ``tools/items.py start`` records; ``tools/items.py pass`` refuses otherwise. This module
holds the list (``is_checker``), works out what an item changed (``changed``), runs each judge at the base and says why
a pass is refused (``refusal``):

    python tools/base_judge.py status ITEM                  the item's base, its changed checker files and how each
                                                            judge reads them
    python tools/base_judge.py gate LEVEL ITEM              the gate at the item's base on this working tree (quick
                                                            with --base set to the item's base)
    python tools/base_judge.py hold ITEM                    item-check's changed files put back to the base in the
                                                            working tree, until
    python tools/base_judge.py release                      gives the item's own versions back
    python tools/base_judge.py record-check ITEM --run WF --session-effort E
                                                            item-check's record written by the base item_check.py
                                                            while the hold stands, stamped with the files the run read
    python tools/base_judge.py run ITEM TOOL [ARGS ...]     items, mutate_lines, nightly, verify_report or fault_hunt
                                                            run from the base copy on this working tree, logged in
                                                            .gate/judge/runs.jsonl

The base copy is the base commit's ``tools/`` and ``.claude/`` written by ``git archive`` into ``.gate/judge/<base>/``,
a plain folder (no extra git worktree, invariant 6); a tool runs from it with this working tree as its repository, so
the item's own tests still run the item's own code while the base's tool judges them. A file a judge reads as a plain
file in the working tree is held: written back to its base version for the run and given back after from a kept copy
(a hold starts only on a clean tree and is refused while one stands). How each judge reads each checker file:

- the gate (full, screen, quick): ``gate.py``, ``gate_counts.py`` and ``gate_map.py`` from the copy, since ``gate.py``
  imports them from its own folder; ``tests/conftest.py``, ``tools/gate_smoke.txt``, ``tools/static_baseline.json`` and
  ``pyproject.toml``'s four checker tables held, so the gate's record is of the judged tree, HEAD's with those files at
  the base (``judged_tree``); ``gate_reach.py`` and ``gate_durations.py`` (pytest plugins loaded by name from the
  working tree), any other ``tools/gate*.py`` and ``static_checks.py`` (run by its path in the working tree) from the
  working tree, so a change to one of them cannot be judged at the base by this tool and its item does not pass;
- item-check: the agents, the workflows, the item routine, ``.claude/settings.json`` and the hooks held for the whole
  workflow run, ``item_check.py`` from the copy; a session reads the settings' start-only keys and a new hook's wiring
  at its start, so a check run in a session that started after the item changed them is refused, held or not;
- ``items.py pass``, the mutation step (``mutate_lines.py`` with ``line_hits.py``, ``nightly.py``), ``verify_report.py``
  and ``fault_hunt.py``: from the copy; ``items.py pass`` refuses an item that changes ``items.py`` unless the running
  ``items.py`` is the base's, and one that changes a mutation tool unless the mutation step ran from the copy.

A changed file that acts only from a session's start (the settings, a new hook) has its effect shown in the next fresh
session and recorded there (``items.py shown``); that showing is not the item's pass. ``.github/workflows/tests.yml``
cannot run at its base on the runner and is not on the list: an item that changes it is named in its planner file
first, and its report sets the old and new job steps side by side (Mr. Hamilton's B5).
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple

REPO = Path(__file__).resolve().parents[1]
ITEMS = Path("docs") / "progress" / "items.json"
JUDGE_DIR = Path(".gate") / "judge"
HOLD = JUDGE_DIR / "hold.json"
KEPT = JUDGE_DIR / "held"
RUNS = JUDGE_DIR / "runs.jsonl"
RECORDS = Path(".gate") / "records"
REVIEW = Path(".gate") / "review"
PROJECTS = Path.home() / ".claude" / "projects"
COPIED = ("tools", ".claude")  # what the base copy holds: every judge's own folder and its helpers

# The list (the SPEC's, from Mr. Hamilton's H6 and B5), and this file, which holds it and runs the judges.
CHECKER_DIRS = (".claude/agents/", ".claude/workflows/", ".claude/skills/item-done/", "tools/hooks/")
CHECKER_FILES = frozenset(
    {
        ".claude/settings.json",
        "tools/item_check.py",
        "tools/items.py",
        "tools/gate_smoke.txt",
        "tools/mutate_lines.py",
        "tools/nightly.py",
        "tools/verify_report.py",
        "tools/static_checks.py",
        "tools/static_baseline.json",
        "tools/fault_hunt.py",
        "tools/line_hits.py",
        "tests/conftest.py",
        "tools/base_judge.py",
    }
)
_GATE_FILE = re.compile(r"^tools/gate[^/]*\.py$")  # tools/gate*.py
PYPROJECT = "pyproject.toml"
# pyproject.toml's checker tables, each with its sub-tables ([tool.ruff.lint], [[tool.importlinter.contracts]]), named
# as one path each.
TABLES = {
    "pyproject.toml [tool.ruff*]": "tool.ruff",
    "pyproject.toml [tool.importlinter*]": "tool.importlinter",
    "pyproject.toml [tool.pyright]": "tool.pyright",
    "pyproject.toml [tool.pytest.ini_options]": "tool.pytest.ini_options",
}

# How each judge reads them (the module's docstring).
GATE_COPY = frozenset({"tools/gate.py", "tools/gate_counts.py", "tools/gate_map.py", "tools/base_judge.py"})
GATE_HELD = frozenset({"tests/conftest.py", "tools/gate_smoke.txt", "tools/static_baseline.json", *TABLES})
QUICK_ONLY = frozenset(
    {
        "tools/gate_smoke.txt",
        "tools/static_checks.py",
        "tools/static_baseline.json",
        "pyproject.toml [tool.ruff*]",
        "pyproject.toml [tool.importlinter*]",
        "pyproject.toml [tool.pyright]",
    }
)
CHECK_COPY = frozenset({"tools/item_check.py", "tools/base_judge.py"})
RUN_TOOLS = {
    "items": ("tools/items.py", "tools/item_check.py", "tools/gate_counts.py"),
    "mutate_lines": ("tools/mutate_lines.py", "tools/line_hits.py"),
    "nightly": ("tools/nightly.py", "tools/mutate_lines.py", "tools/line_hits.py"),
    "verify_report": ("tools/verify_report.py",),
    "fault_hunt": ("tools/fault_hunt.py",),
}
MUTATION = frozenset({"tools/mutate_lines.py", "tools/line_hits.py", "tools/nightly.py"})
SETTINGS = ".claude/settings.json"
_HEADER = re.compile(r"^\s*\[\[?\s*([^\[\]]+?)\s*\]\]?\s*(?:#.*)?$")
_ZERO = "0" * 40

# Runs a tool's main() from the base copy with this working tree as its repository: the copy's folder first on the path,
# the module's REPO and its main's ``repo`` (where it has one) set to the working tree.
BOOT = r"""
import importlib, inspect, sys
from pathlib import Path
tools, repo, name = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
sys.path.insert(0, tools)
sys.argv = [str(Path(tools) / (name + ".py")), *sys.argv[4:]]
module = importlib.import_module(name)
if hasattr(module, "REPO"):
    module.REPO = repo
kwargs = {"repo": repo} if "repo" in inspect.signature(module.main).parameters else {}
sys.exit(module.main(sys.argv[1:], **kwargs))
"""


class JudgeError(Exception):
    """A judge that cannot run, or a hold that cannot be taken or given back, with the sentence that says why."""


class Judgement(NamedTuple):
    """What ``items.py pass`` judges an item by: its base, the checker paths it changed (base to HEAD) and the tree whose
    gate record the pass reads (HEAD's with the held gate files at the base; HEAD's own when none changed)."""

    base: str
    changed: tuple[str, ...]
    gate_tree: str


# ---------------------------------------------------------------------------- the list
def is_checker(path: str) -> bool:
    """A checker file, or one of pyproject.toml's checker tables by its name in ``TABLES``."""
    return path in CHECKER_FILES or path in TABLES or path.startswith(CHECKER_DIRS) or bool(_GATE_FILE.match(path))


def gate_reads(path: str, level: str) -> bool:
    """Whether a gate of ``level`` reads the checker path."""
    full = bool(_GATE_FILE.match(path)) or path in ("tests/conftest.py", "pyproject.toml [tool.pytest.ini_options]", "tools/base_judge.py")
    return full or (level == "quick" and path in QUICK_ONLY)


def check_holds(path: str) -> bool:
    """A file item-check reads from the working tree, which a hold puts back to the base."""
    return path == SETTINGS or path.startswith(CHECKER_DIRS)


def check_reads(path: str) -> bool:
    return check_holds(path) or path in CHECK_COPY


# ---------------------------------------------------------------------------- git and blobs
def git(repo: Path, *args: str, data: bytes | None = None, env: dict | None = None) -> str:
    proc = subprocess.run(["git", *args], cwd=repo, input=data, capture_output=True, env=env)
    if proc.returncode:
        raise JudgeError(f"git {' '.join(args)} failed: {proc.stderr.decode('utf-8', 'replace').strip()}")
    return proc.stdout.decode("utf-8", "replace").strip()


def git_bytes(repo: Path, *args: str) -> bytes:
    proc = subprocess.run(["git", *args], cwd=repo, capture_output=True)
    if proc.returncode:
        raise JudgeError(f"git {' '.join(args)} failed: {proc.stderr.decode('utf-8', 'replace').strip()}")
    return proc.stdout


def head_of(repo: Path) -> str | None:
    """HEAD's full sha when ``repo`` is the top of a git work tree; None for a folder inside one (a test's scratch
    folder under this repository) or outside any."""
    proc = subprocess.run(["git", "rev-parse", "--show-toplevel", "HEAD"], cwd=repo, capture_output=True, text=True)
    lines = proc.stdout.split("\n")
    if proc.returncode or len(lines) < 2 or Path(lines[0]).resolve() != repo.resolve():
        return None
    return lines[1].strip()


def blob_id(data: bytes) -> str:
    """git's blob id of the content (line ends read as the repository stores them: CRLF as LF)."""
    data = data.replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def table_name(header: str) -> str:
    return re.sub(r"\s*\.\s*", ".", header.strip())


def blocks(text: str) -> list[tuple[str | None, str]]:
    """The TOML text cut at each table header: (the table's name, its text); the text before the first header has None."""
    out: list[tuple[str | None, list[str]]] = [(None, [])]
    for line in text.replace("\r\n", "\n").splitlines(keepends=True):
        match = _HEADER.match(line)
        if match:
            out.append((table_name(match.group(1)), [line]))
        else:
            out[-1][1].append(line)
    return [(name, "".join(lines)) for name, lines in out]


def table_of(name: str | None) -> str | None:
    """The checker table a TOML table belongs to (its name in ``TABLES``), or None."""
    if name is None:
        return None
    for path, key in TABLES.items():
        if name == key or name.startswith(key + "."):
            return path
    return None


def table_ids(text: str) -> dict[str, str]:
    """Each checker table present in pyproject.toml's text, by its name, with a digest of its text."""
    parts: dict[str, str] = {}
    for name, body in blocks(text):
        path = table_of(name)
        if path:
            parts[path] = parts.get(path, "") + body
    return {path: "table:" + hashlib.sha256(body.encode("utf-8")).hexdigest() for path, body in parts.items()}


def held_pyproject(head_text: str, base_text: str) -> str:
    """pyproject.toml with HEAD's other tables and the base's checker tables (appended after them, TOML's tables being
    unordered), the one a gate hold writes and ``judged_tree`` hashes."""
    keep = "".join(body for name, body in blocks(head_text) if table_of(name) is None)
    if keep and not keep.endswith("\n"):
        keep += "\n"
    return keep + "".join(body for name, body in blocks(base_text) if table_of(name) is not None)


def listed(repo: Path, rev: str) -> dict[str, tuple[str, str]]:
    """Every file at ``rev`` (a commit or a tree): its mode and blob."""
    out = {}
    for line in git(repo, "ls-tree", "-r", "--full-tree", rev).splitlines():
        meta, _, path = line.partition("\t")
        mode, kind, sha = meta.split()
        if kind == "blob":
            out[path] = (mode, sha)
    return out


def checker_ids(repo: Path, rev: str) -> dict[str, str]:
    """Each checker path at ``rev`` with its blob id (a checker table's digest for pyproject.toml's tables)."""
    files = listed(repo, rev)
    ids = {path: sha for path, (_mode, sha) in files.items() if is_checker(path)}
    if PYPROJECT in files:
        ids.update(table_ids(git_bytes(repo, "cat-file", "blob", files[PYPROJECT][1]).decode("utf-8", "replace")))
    return ids


def changed(repo: Path, base: str, rev: str = "HEAD") -> list[str]:
    """The checker paths whose content differs between ``base`` and ``rev`` (added and removed ones included)."""
    before, after = checker_ids(repo, base), checker_ids(repo, rev)
    return sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))


def real(paths) -> list[str]:
    """The files the paths name (pyproject.toml once for its tables)."""
    return sorted({PYPROJECT if p in TABLES else p for p in paths})


def base_content(repo: Path, base: str, head: str, path: str) -> bytes | None:
    """What a hold writes for ``path``: the base's blob, None where the base has no such file, pyproject.toml rebuilt."""
    files = listed(repo, base)
    if path == PYPROJECT:
        head_files = listed(repo, head)
        text = lambda files_, rev: git_bytes(repo, "cat-file", "blob", files_[PYPROJECT][1]).decode("utf-8") if PYPROJECT in files_ else ""  # noqa: E731
        return held_pyproject(text(head_files, head), text(files, base)).encode("utf-8")
    return git_bytes(repo, "cat-file", "blob", files[path][1]) if path in files else None


def judged_tree(repo: Path, head: str, base: str, held) -> str:
    """HEAD's tree with the held paths at the base, written from a scratch index (the real index and the object store
    untouched): the tree a gate run under the hold records."""
    head_files, base_files = listed(repo, head), listed(repo, base)
    lines = []
    for path in real(held):
        content = base_content(repo, base, head, path)
        mode = (head_files.get(path) or base_files.get(path) or ("100644", ""))[0]
        lines.append(f"0 {_ZERO}\t{path}" if content is None else f"{mode} {blob_id(content)}\t{path}")
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"))
        git(repo, "read-tree", head, env=env)
        if lines:
            git(repo, "update-index", "--index-info", data=("\n".join(lines) + "\n").encode("utf-8"), env=env)
        return git(repo, "write-tree", "--missing-ok", env=env)


def ids_in(repo: Path, tree: str) -> dict[str, str]:
    """``checker_ids`` of a tree, for a gate record's tree."""
    return checker_ids(repo, tree)


def first_change(repo: Path, base: str, path: str) -> datetime | None:
    """When the earliest commit after ``base`` that changed the file was made."""
    out = git(repo, "log", "--reverse", "--format=%cI", f"{base}..HEAD", "--", PYPROJECT if path in TABLES else path)
    return datetime.fromisoformat(out.splitlines()[0]) if out else None


def start_only(path: str, base_ids: dict[str, str]) -> bool:
    """A file a session reads at its start: the settings, or a hook new since the base (its wiring is in the settings)."""
    return path == SETTINGS or (path.startswith("tools/hooks/") and path not in base_ids)


# ---------------------------------------------------------------------------- the item
def load_item(repo: Path, item_id: str) -> dict:
    try:
        data = json.loads((repo / ITEMS).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise JudgeError(f"{ITEMS.as_posix()} cannot be read ({exc})") from None
    for item in data.get("items", []):
        if item.get("id") == item_id:
            return item
    raise JudgeError(f"there is no item {item_id} in {ITEMS.as_posix()}")


def judgement(repo: Path, item_id: str, item: dict) -> Judgement | None:
    """The item's judgement; None outside a git work tree's top (a test's scratch folder), where there is no diff."""
    head = head_of(repo)
    if head is None:
        return None
    base = item.get("base")
    if not base:
        raise JudgeError(f"{item_id} has no base commit: `items.py start` records it (item M-R15), and the pass judges the item's checker files by it")
    if subprocess.run(["git", "merge-base", "--is-ancestor", base, head], cwd=repo, capture_output=True).returncode:
        raise JudgeError(f"{item_id}'s base commit {base[:7]} is not an ancestor of HEAD: its diff cannot be judged")
    diff = tuple(changed(repo, base, head))
    held = [p for p in diff if p in GATE_HELD]
    tree = judged_tree(repo, head, base, held) if held else git(repo, "rev-parse", f"{head}^{{tree}}")
    return Judgement(base, diff, tree)


def _say(path: str, used: str | None, base_ids: dict, head_ids: dict) -> str:
    if used == head_ids.get(path):
        return "the item's own version"
    return "a version that is not the base's" if used is not None else "no such file"


def gate_refusal(repo: Path, item_id: str, j: Judgement) -> str | None:
    """Why the item's gate records do not judge its changed gate files at the base, or None."""
    need = [p for p in j.changed if gate_reads(p, "full") or gate_reads(p, "quick")]
    if not need:
        return None
    base_ids, head_ids = checker_ids(repo, j.base), checker_ids(repo, "HEAD")
    try:
        levels = json.loads((repo / RECORDS / f"{j.gate_tree}.json").read_text(encoding="utf-8")).get("levels", {})
    except (OSError, ValueError):
        levels = {}
    tree_ids = None
    for level in ("full", "quick"):
        read = [p for p in need if gate_reads(p, level) and (level == "full" or p in QUICK_ONLY)]
        if not read:
            continue
        entry = levels.get(level)
        command = f"python tools/base_judge.py gate {level} {item_id}"
        if not entry:
            return (
                f"{item_id} changes {read[0]}, which the {level} gate reads, and its judged tree {j.gate_tree[:12]} (HEAD's with the held "
                f"gate files at the base {j.base[:7]}) has no `{level}` record: run `{command}` (item M-R15: a change never judges itself)"
            )
        if level == "quick" and entry.get("base") != j.base:
            return f"{item_id}'s quick gate of its judged tree ran from {str(entry.get('base'))[:7]}, not the item's base {j.base[:7]}: run `{command}`"
        copy = (entry.get("judge") or {}).get("copy") or {}
        if tree_ids is None:
            tree_ids = ids_in(repo, j.gate_tree)
        for path in read:
            used = copy[path] if path in copy else tree_ids.get(path)
            if used != base_ids.get(path):
                where = (
                    "the gate reads it from the working tree, so this tool cannot run it at the base yet"
                    if path not in GATE_COPY and path not in GATE_HELD
                    else f"run `{command}`"
                )
                return (
                    f"{item_id} changes {path}, and its {level} gate ran with {_say(path, used, base_ids, head_ids)} of it: an item whose "
                    f"diff touches a checker file passes only on gates run with it as it stood at the base {j.base[:7]} (item M-R15); {where}"
                )
    return None


def _when(text: str | None) -> datetime | None:
    try:
        when = datetime.fromisoformat(str(text))
    except ValueError:
        return None
    return when if when.tzinfo else when.astimezone()


def check_refusal(repo: Path, item_id: str, j: Judgement, record: dict | None, sequential: bool) -> str | None:
    """Why the item's check did not read its changed checker files at the base, or None."""
    need = [p for p in j.changed if check_reads(p)]
    if not need:
        return None
    how = "hold them (`python tools/base_judge.py hold ITEM`), run item-check, then `python tools/base_judge.py record-check ITEM ...` and `release`"
    if sequential:
        return f"{item_id} changes {need[0]}, which item-check's lenses read, and the sequential trial's verdicts carry no record of the files they read: {how}"
    stamp = (record or {}).get("judge")
    if not isinstance(stamp, dict) or stamp.get("base") != j.base:
        return (
            f"{item_id} changes {need[0]}, and its item-check record has no stamp of a run at the base {j.base[:7]}: the lenses read the working "
            f"tree's files, the item's own (item M-R15: a change never judges itself); {how}"
        )
    base_ids, head_ids = checker_ids(repo, j.base), checker_ids(repo, "HEAD")
    held_at, started = _when(stamp.get("held_at")), _when(stamp.get("run_started"))
    if any(check_holds(p) for p in need) and (held_at is None or started is None or held_at > started):
        return f"{item_id}'s item-check run began at {stamp.get('run_started')}, before the hold of {stamp.get('held_at')}: the hold covers a whole run; {how}"
    session_started = _when(stamp.get("session_started"))
    for path in need:
        held = stamp.get("copy") if path in CHECK_COPY else stamp.get("held")
        used = (held or {}).get(path, "missing")
        if used != base_ids.get(path):
            what = "no version" if used == "missing" else _say(path, used, base_ids, head_ids)
            return (
                f"{item_id} changes {path}, and its item-check ran with {what} of it, not the base's {j.base[:7]} (item M-R15: a change never "
                f"judges itself); {how}"
            )
        if start_only(path, base_ids):
            changed_at = first_change(repo, j.base, path)
            if changed_at is not None and (session_started is None or session_started >= changed_at):
                return (
                    f"{item_id} changes {path}, which a session reads at its start, and its item-check ran in session {stamp.get('session')}, "
                    f"started {stamp.get('session_started')}, after the change of {changed_at.isoformat()}: it ran with the item's own version, "
                    "held or not (item M-R15); run item-check from a session that started before the change, and show the change's effect in "
                    "the next fresh session (`items.py shown`)"
                )
    return None


def runs(repo: Path) -> list[dict]:
    try:
        lines = (repo / RUNS).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def runs_refusal(repo: Path, item_id: str, j: Judgement) -> str | None:
    """Why the item's mutation step did not run its changed mutation tools at the base, or None."""
    need = [p for p in j.changed if p in MUTATION]
    if not need:
        return None
    base_ids = checker_ids(repo, j.base)
    done = [
        r for r in runs(repo) if r.get("item") == item_id and r.get("base") == j.base and r.get("exit") == 0 and r.get("tool") in ("mutate_lines", "nightly")
    ]
    for path in need:
        if not any((r.get("copy") or {}).get(path, "missing") == base_ids.get(path) for r in done):
            return (
                f"{item_id} changes {path}, and no mutation step of the item ran it at the base {j.base[:7]}: run it with "
                f"`python tools/base_judge.py run {item_id} mutate_lines ...` (item M-R15: a change never judges itself)"
            )
    return None


def self_refusal(repo: Path, item_id: str, j: Judgement, running: Path) -> str | None:
    """Why this ``items.py`` may not judge the item (it changes ``items.py`` and this one is not the base's), or None."""
    if "tools/items.py" not in j.changed:
        return None
    if blob_id(running.read_bytes()) == checker_ids(repo, j.base).get("tools/items.py"):
        return None
    return (
        f"{item_id} changes tools/items.py, so its pass is judged by tools/items.py as it stood at the base {j.base[:7]}: run "
        f"`python tools/base_judge.py run {item_id} items pass {item_id} ...` (item M-R15: a change never judges itself)"
    )


def refusal(repo: Path, item_id: str, j: Judgement, running: Path, record: dict | None, sequential: bool) -> str | None:
    """The first reason ``items.py pass`` refuses the item under item M-R15, or None."""
    for why in (
        self_refusal(repo, item_id, j, running),
        gate_refusal(repo, item_id, j),
        check_refusal(repo, item_id, j, record, sequential),
        runs_refusal(repo, item_id, j),
    ):
        if why:
            return why
    return None


def start_only_paths(repo: Path, j: Judgement) -> list[str]:
    base_ids = checker_ids(repo, j.base)
    return [p for p in j.changed if start_only(p, base_ids)]


# ---------------------------------------------------------------------------- the copy and the hold
def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def export(repo: Path, base: str) -> Path:
    """The base commit's tools/ and .claude/ in .gate/judge/<base>/, written afresh (a plain folder, not a worktree)."""
    dest = repo / JUDGE_DIR / base[:12]
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    names = [p for p in COPIED if any(path.startswith(p + "/") for path in listed(repo, base))]
    data = git_bytes(repo, "archive", "--format=tar", base, "--", *names)
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(dest, filter="data")
    return dest


def clean(repo: Path) -> None:
    dirty = git(repo, "status", "--porcelain", "--untracked-files=all")
    if dirty:
        first = dirty.splitlines()[0]
        raise JudgeError(
            f"the working tree is not clean ({first.strip()}{', ...' if len(dirty.splitlines()) > 1 else ''}): commit first, since a hold puts "
            "files back to the base and gives them back from its copies"
        )


def hold(repo: Path, item_id: str, base: str, judge: str, paths) -> dict:
    """Put the paths back to the base in the working tree, keeping the item's own versions in .gate/judge/held/."""
    if (repo / HOLD).exists():
        raise JudgeError(f"a hold stands already ({HOLD.as_posix()}): `python tools/base_judge.py release` first")
    clean(repo)
    head = git(repo, "rev-parse", "HEAD")
    kept = KEPT / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    manifest = {"item": item_id, "base": base, "head": head, "judge": judge, "held_at": now(), "kept": kept.as_posix(), "paths": {}}
    writes = {}
    for path in real(paths):
        target = repo / path
        entry = {"had": target.is_file()}
        if target.is_file():
            (repo / kept / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(target, repo / kept / path)
        content = base_content(repo, base, head, path)
        entry["base"] = None if content is None else blob_id(content)
        manifest["paths"][path] = entry
        writes[path] = content
    (repo / HOLD).parent.mkdir(parents=True, exist_ok=True)
    (repo / HOLD).write_text(json.dumps(manifest, indent=1), encoding="utf-8")  # before any file changes: release can undo a cut hold
    for path, content in writes.items():
        target = repo / path
        if content is None:
            target.unlink(missing_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
    return manifest


def read_hold(repo: Path) -> dict | None:
    try:
        return json.loads((repo / HOLD).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        raise JudgeError(f"{HOLD.as_posix()} cannot be read ({exc}): its kept copies are in {KEPT.as_posix()}") from None


def current(repo: Path, path: str) -> str | None:
    target = repo / path
    return blob_id(target.read_bytes()) if target.is_file() else None


def release(repo: Path) -> list[str]:
    """Give the held files their own versions back; refused, the hold kept, where a held file was edited meanwhile."""
    manifest = read_hold(repo)
    if manifest is None:
        return ["no hold stands"]
    kept = repo / manifest["kept"]
    edited = []
    for path, entry in manifest["paths"].items():
        now_id = current(repo, path)
        own = blob_id((kept / path).read_bytes()) if entry["had"] else None
        if now_id not in (entry["base"], own):
            edited.append(path)
    if edited:
        raise JudgeError(
            f"{', '.join(edited)} changed during the hold: nothing is given back; the item's own versions are in {manifest['kept']} "
            f"and the hold's record in {HOLD.as_posix()}"
        )
    for path, entry in manifest["paths"].items():
        target = repo / path
        if entry["had"]:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(kept / path, target)
        else:
            target.unlink(missing_ok=True)
    (repo / HOLD).unlink()
    shutil.rmtree(kept, ignore_errors=True)
    return [f"given back: {', '.join(manifest['paths'])}"]


def boot(repo: Path, tools: Path, name: str, args: list[str]) -> int:
    """Run the module's main() from the base copy's tools folder on this working tree."""
    return subprocess.run([sys.executable, "-c", BOOT, str(tools), str(repo), name, *args], cwd=repo).returncode


def write_json(path: Path, data: dict) -> None:
    part = path.with_name(path.name + ".part")
    part.write_text(json.dumps(data, indent=1), encoding="utf-8")
    os.replace(part, path)


def tree_now(repo: Path) -> str:
    """The working tree's id as ``tools/gate.py`` records it (every file git does not ignore, from a copy of the index)."""
    index = Path(git(repo, "rev-parse", "--git-path", "index"))
    index = index if index.is_absolute() else repo / index
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp) / "index"
        if index.exists():
            shutil.copyfile(index, temp)
        env = dict(os.environ, GIT_INDEX_FILE=str(temp))
        git(repo, "add", "-A", env=env)
        return git(repo, "write-tree", env=env)


def own_id() -> str:
    return blob_id(Path(__file__).read_bytes())


def copy_ids(repo: Path, base: str, paths) -> dict[str, str | None]:
    """The base's blob of each path the copy supplies; this runner's own file for base_judge.py."""
    ids = checker_ids(repo, base)
    return {p: (own_id() if p == "tools/base_judge.py" else ids.get(p)) for p in paths}


def run_gate(repo: Path, item_id: str, level: str) -> int:
    item = load_item(repo, item_id)
    j = judgement(repo, item_id, item)
    if j is None:
        raise JudgeError(f"{repo} is not the top of a git work tree")
    copy = export(repo, j.base)
    held = [p for p in j.changed if p in GATE_HELD]
    if held:
        hold(repo, item_id, j.base, "gate", held)
    else:
        clean(repo)
    try:
        tree = tree_now(repo)
        if tree != j.gate_tree:
            raise JudgeError(f"the working tree's id {tree[:12]} is not the judged tree {j.gate_tree[:12]}: nothing else may differ from HEAD")
        code = boot(repo, copy / "tools", "gate", [level, *(["--base", j.base] if level == "quick" else [])])
    finally:
        if held:
            print("\n".join(release(repo)))
    if code:
        return code
    path = repo / RECORDS / f"{tree}.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    entry = record["levels"][level]
    entry["judge"] = {
        "item": item_id,
        "base": j.base,
        "copy": copy_ids(repo, j.base, sorted(GATE_COPY)),
        "held": {p: checker_ids(repo, j.base).get(p) for p in held},
        "date": now(),
    }
    write_json(path, record)
    print(f"base_judge: the {level} gate of {item_id} ran at its base {j.base[:7]} on the judged tree {tree[:12]}; its record is stamped")
    return 0


def find_run(run_id: str, projects: Path) -> Path:
    found = sorted(projects.glob(f"*/*/subagents/workflows/{run_id}"))
    if len(found) != 1:
        raise JudgeError(f"the workflow run {run_id} is {'not' if not found else 'more than once'} under {projects}")
    return found[0]


def first_time(path: Path) -> str | None:
    """The first ``timestamp`` in a transcript's lines."""
    try:
        with path.open(encoding="utf-8", errors="replace") as lines:
            for line in lines:
                try:
                    stamp = json.loads(line).get("timestamp")
                except (ValueError, AttributeError):
                    continue
                if stamp:
                    return stamp
    except OSError:
        return None
    return None


def run_times(run_dir: Path) -> tuple[str | None, str, str | None]:
    """When the workflow run's first agent started, its session's id, and when that session's transcript began."""
    starts = [t for t in (first_time(p) for p in sorted(run_dir.glob("agent-*.jsonl"))) if t]
    session = run_dir.parents[2].name
    return (
        min(starts, key=lambda t: _when(t) or datetime.max.replace(tzinfo=timezone.utc)) if starts else None,
        session,
        first_time(run_dir.parents[3] / f"{session}.jsonl"),
    )


def record_check(repo: Path, item_id: str, run_id: str, effort: str, projects: Path = PROJECTS) -> int:
    item = load_item(repo, item_id)
    j = judgement(repo, item_id, item)
    if j is None:
        raise JudgeError(f"{repo} is not the top of a git work tree")
    held_paths = real(p for p in j.changed if check_holds(p))
    manifest = read_hold(repo)
    if held_paths and (manifest is None or manifest.get("item") != item_id or manifest.get("judge") != "check"):
        raise JudgeError(f"{item_id} changes {held_paths[0]}: item-check runs under its hold (`python tools/base_judge.py hold {item_id}`), and none stands")
    if held_paths and set(manifest["paths"]) != set(held_paths):
        raise JudgeError(f"the hold holds {', '.join(manifest['paths'])}, not the item's {', '.join(held_paths)}")
    started, session, session_started = run_times(find_run(run_id, projects))
    held_ids = {p: current(repo, p) for p in held_paths}
    base_ids = checker_ids(repo, j.base)
    moved = [p for p in held_paths if held_ids[p] != base_ids.get(p)]
    if moved:
        raise JudgeError(f"{', '.join(moved)} is not at the base under the hold: it was edited since the hold began")
    copy = export(repo, j.base)
    code = boot(repo, copy / "tools", "item_check", ["record", item_id, "--run", run_id, "--session-effort", effort, "--projects", str(projects)])
    if code:
        return code
    path = repo / REVIEW / f"{item_id}-check.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    record["judge"] = {
        "item": item_id,
        "base": j.base,
        "held": held_ids,
        "copy": copy_ids(repo, j.base, sorted(CHECK_COPY)),
        "held_at": manifest["held_at"] if manifest else None,
        "run_started": started,
        "session": session,
        "session_started": session_started,
        "date": now(),
    }
    write_json(path, record)
    print(f"base_judge: {item_id}'s item-check record is stamped: the run read {', '.join(held_paths) or 'no held file'} at the base {j.base[:7]}")
    return 0


def run_tool(repo: Path, item_id: str, tool: str, args: list[str]) -> int:
    if tool not in RUN_TOOLS:
        raise JudgeError(f"{tool} is not one of the tools run from the base copy ({', '.join(RUN_TOOLS)})")
    item = load_item(repo, item_id)
    base = item.get("base")
    if not base:
        raise JudgeError(f"{item_id} has no base commit: `items.py start` records it (item M-R15)")
    copy = export(repo, base)
    started = now()
    code = boot(repo, copy / "tools", tool, args)
    entry = {
        "item": item_id,
        "tool": tool,
        "args": args,
        "base": base,
        "copy": copy_ids(repo, base, [*RUN_TOOLS[tool], "tools/base_judge.py"]),
        "head": git(repo, "rev-parse", "HEAD"),
        "started": started,
        "finished": now(),
        "exit": code,
    }
    (repo / RUNS).parent.mkdir(parents=True, exist_ok=True)
    with (repo / RUNS).open("a", encoding="utf-8") as log:
        log.write(json.dumps(entry) + "\n")
    return code


def status(repo: Path, item_id: str) -> list[str]:
    item = load_item(repo, item_id)
    j = judgement(repo, item_id, item)
    if j is None:
        raise JudgeError(f"{repo} is not the top of a git work tree")
    lines = [f"{item_id}: base {j.base[:7]}; {len(j.changed)} checker path(s) changed"]
    for path in j.changed:
        how = []
        if gate_reads(path, "full") or gate_reads(path, "quick"):
            how.append(
                "the gate: "
                + ("from the copy" if path in GATE_COPY else "held" if path in GATE_HELD else "from the working tree (cannot be judged at the base)")
            )
        if check_reads(path):
            how.append(
                "item-check: "
                + ("from the copy" if path in CHECK_COPY else "held")
                + (" (read at a session's start)" if start_only(path, checker_ids(repo, j.base)) else "")
            )
        if path in MUTATION:
            how.append("the mutation step: from the copy")
        if path in ("tools/items.py", "tools/verify_report.py", "tools/fault_hunt.py"):
            how.append("run from the copy")
        lines.append(f"- {path}: {'; '.join(how) or 'read by no judge of the pass'}")
    if any(p in GATE_HELD for p in j.changed):
        lines.append(f"the gate's judged tree: {j.gate_tree[:12]}")
    return lines


def main(argv: list[str] | None = None, repo: Path | None = None) -> int:
    parser = argparse.ArgumentParser(prog="base_judge.py", description=__doc__.split("\n\n")[0])
    parser.add_argument("--repo", type=Path, help=argparse.SUPPRESS)  # set when this runs from a base copy
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("status")
    p.add_argument("item")
    p = sub.add_parser("gate")
    p.add_argument("level", choices=("quick", "full", "screen"))
    p.add_argument("item")
    p = sub.add_parser("hold")
    p.add_argument("item")
    sub.add_parser("release")
    p = sub.add_parser("record-check")
    p.add_argument("item")
    p.add_argument("--run", required=True)
    p.add_argument("--session-effort", required=True)
    p.add_argument("--projects", type=Path, default=PROJECTS)
    p = sub.add_parser("run")
    p.add_argument("item")
    p.add_argument("tool")
    p.add_argument("args", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    repo = (args.repo or repo or REPO).resolve()
    try:
        if args.command not in ("release",) and args.repo is None:
            item = load_item(repo, args.item)
            base = item.get("base")
            base_runner = checker_ids(repo, base).get("tools/base_judge.py") if base else None
            if base_runner is None and base:
                print(f"base_judge: {args.item}'s base {base[:7]} has no tools/base_judge.py, so this one, the first, runs its base's tools")
            elif base and own_id() != base_runner:
                copy = export(repo, base)  # this runner changed: the base's runs the judges
                return subprocess.run(
                    [sys.executable, str(copy / "tools" / "base_judge.py"), "--repo", str(repo), *(argv if argv is not None else sys.argv[1:])], cwd=repo
                ).returncode
        if args.command == "status":
            lines = status(repo, args.item)
        elif args.command == "gate":
            return run_gate(repo, args.item, args.level)
        elif args.command == "hold":
            item = load_item(repo, args.item)
            j = judgement(repo, args.item, item)
            if j is None:
                raise JudgeError(f"{repo} is not the top of a git work tree")
            paths = [p for p in j.changed if check_holds(p)]
            if not paths:
                raise JudgeError(f"{args.item} changes none of the files item-check reads from the working tree: run item-check as it is")
            manifest = hold(repo, args.item, j.base, "check", paths)
            lines = [f"held at the base {j.base[:7]}: {', '.join(manifest['paths'])}; run item-check, `record-check`, then `release`"]
        elif args.command == "release":
            lines = release(repo)
        elif args.command == "record-check":
            return record_check(repo, args.item, args.run, args.session_effort, args.projects)
        else:
            rest = args.args[1:] if args.args[:1] == ["--"] else args.args
            return run_tool(repo, args.item, args.tool, rest)
    except JudgeError as exc:
        print(f"base_judge {args.command}: {exc}.", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
