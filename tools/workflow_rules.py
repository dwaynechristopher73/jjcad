"""The workflows' rules (item M-R31, decision 566 (c), rule 9), read from ``.github/workflows/*.yml``.

    python tools/workflow_rules.py     each workflow's breaches, one line each; exit 1 on any

The repository is public (decision 563), so every workflow: has a top-level ``permissions:`` that maps
``contents: read`` and grants no ``write`` scope beyond the named list (``WRITE_ALLOWED``), never ``write-all``; holds
any job-level ``permissions:`` the same way; is triggered only by ``push``, ``workflow_dispatch`` and ``schedule`` (a new
trigger is a planner-chat decision; never ``pull_request_target`` or ``workflow_run``); runs on ``windows-latest`` or
``ubuntu-latest`` alone, never ``self-hosted`` or a larger runner; uses GitHub's own actions alone (``actions/*``); reads
no secret but ``secrets.GITHUB_TOKEN``; and keeps every ``actions/upload-artifact`` step's files for a set time
(``retention-days``). ``tests/unit/test_workflows.py`` holds them. Standard library only: the files are read by
their indentation, as far as these rules need (no YAML parser is a dependency).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
WORKFLOWS = REPO / ".github" / "workflows"
WRITE_ALLOWED = {"upstream-digest.yml": frozenset({"issues"})}  # a new write scope is a planner-chat decision
TRIGGERS = frozenset({"push", "workflow_dispatch", "schedule"})
RUNNERS = frozenset({"windows-latest", "ubuntu-latest"})


def _uncommented(line: str) -> str:
    """The line without its YAML comment (a ``#`` outside quotes that starts the line or follows a space)."""
    quote = None
    for i, ch in enumerate(line):
        if quote:
            quote = None if ch == quote else quote
        elif ch in "'\"":
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1].isspace()):
            return line[:i].rstrip()
    return line.rstrip()


def _lines(text: str) -> list[str]:
    return [_uncommented(line) for line in text.splitlines()]


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _children(lines: list[str], at: int) -> list[str]:
    """The lines nested under ``lines[at]`` (more indented, blank lines kept), up to the next of its level."""
    level, out = _indent(lines[at]), []
    for line in lines[at + 1 :]:
        if line.strip() and _indent(line) <= level:
            break
        out.append(line)
    return out


def _keys(lines: list[str]) -> list[tuple[str, str, int]]:
    """``(key, inline value, index)`` for each key at the block's first (least) indentation."""
    rows = [(i, line) for i, line in enumerate(lines) if line.strip() and not line.lstrip().startswith("- ")]
    if not rows:
        return []
    level = min(_indent(line) for _i, line in rows)
    out = []
    for i, line in rows:
        if _indent(line) == level and ":" in line:
            key, _, value = line.strip().partition(":")
            out.append((key.strip().strip("'\""), value.strip().strip("'\""), i))
    return out


def _permissions(value: str, block: list[str], where: str, allowed: frozenset[str]) -> list[str]:
    problems = []
    if value:
        return [f"{where}'s permissions: are '{value}', not a mapping with contents: read"]
    scopes = {key: val for key, val, _i in _keys(block)}
    if scopes.get("contents") != "read":
        problems.append(f"{where}'s permissions: do not map contents: read")
    for key, val in scopes.items():
        if val == "write" and key not in allowed:
            problems.append(f"{where}'s permissions: grant {key}: write, which no decision names")
    return problems


def problems(text: str, name: str) -> list[str]:
    """Every breach of rule 9 in one workflow's text, each in plain words."""
    lines = _lines(text)
    out: list[str] = []
    allowed = WRITE_ALLOWED.get(name, frozenset())
    if re.search(r"\b(?:write|read)-all\b", "\n".join(lines)):
        out.append("a permissions: of write-all or read-all")
    top = {key: (value, i) for key, value, i in _keys(lines)}
    if "permissions" not in top:
        out.append("no top-level permissions:")
    else:
        value, i = top["permissions"]
        out += _permissions(value, _children(lines, i), "the workflow", allowed)
    trigger = top.get("on") or top.get("true")  # YAML 1.1 reads a bare on: as true
    if trigger is None:
        out.append("no on:")
    else:
        value, i = trigger
        named = re.findall(r"[\w-]+", value) if value else [key for key, _v, _i in _keys(_children(lines, i))]
        out += [f"the trigger {t}, which no decision names" for t in named if t not in TRIGGERS]
    if "jobs" in top:
        jobs = _children(lines, top["jobs"][1])
        for job, _v, j in _keys(jobs):
            body = _children(jobs, j)
            for key, value, k in _keys(body):
                if key == "permissions":
                    out += _permissions(value, _children(body, k), f"the job {job}", allowed)
    for line in lines:
        stripped = line.strip().removeprefix("- ")
        if "self-hosted" in stripped:
            out.append("a self-hosted runner")
        if stripped.startswith("runs-on:"):
            runner = stripped.split(":", 1)[1].strip().strip("'\"")
            if runner not in RUNNERS:
                out.append(f"runs-on: {runner}, not windows-latest or ubuntu-latest")
        if stripped.startswith("uses:"):
            action = stripped.split(":", 1)[1].strip().strip("'\"")
            if not action.startswith("actions/"):
                out.append(f"uses: {action}, not one of GitHub's own actions")
        for secret in re.findall(r"secrets\.([\w-]+)", stripped):
            if secret != "GITHUB_TOKEN":
                out.append(f"the secret {secret}, not GITHUB_TOKEN")
    for i, line in enumerate(lines):
        if re.match(r"\s*(?:- )?uses:\s*['\"]?actions/upload-artifact@", line):
            step = _step(lines, i)
            if not any(row.strip().startswith("retention-days:") for row in step):
                out.append(f"the upload at line {i + 1} keeps its files with no retention-days")
    return out


def _step(lines: list[str], at: int) -> list[str]:
    """The lines of the step that holds ``lines[at]``: from its ``- `` line to the next step or the block's end."""
    start = at
    while start > 0 and not lines[start].lstrip().startswith("- "):
        start -= 1
    level = _indent(lines[start])
    out = [lines[start]]
    for line in lines[start + 1 :]:
        if line.strip() and (_indent(line) < level or (_indent(line) == level and line.lstrip().startswith("- "))):
            break
        out.append(line)
    return out


def main() -> int:
    found = 0
    for path in sorted(WORKFLOWS.glob("*.yml")):
        for problem in problems(path.read_text(encoding="utf-8"), path.name):
            print(f"{path.name}: {problem}")
            found += 1
    print(f"workflow_rules: {found} breach(es)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
