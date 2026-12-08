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
        block = _children(lines, i)
        # a mapping, a flow list on the line, or a block sequence (- name rows; item-check round 1, row 4)
        items = [re.sub(r"^-\s*", "", row.strip()).strip("'\"") for row in block if _indent(row) == _block_indent(block) and row.lstrip().startswith("-")]
        named = re.findall(r"[\w-]+", value) if value else [key for key, _v, _i in _keys(block)] + items
        unclosed = bool(value) and value[0] in "[{" and value.count(value[0]) != value.count("]" if value[0] == "[" else "}")
        if not named or unclosed:  # a flow list running across lines is not read (round 2, row 3)
            out.append("an on: the reader cannot read")
        out += [f"the trigger {t}, which no decision names" for t in named if t not in TRIGGERS]
    if "jobs" in top:
        jobs = _children(lines, top["jobs"][1])
        for job, _v, j in _keys(jobs):
            body = _children(jobs, j)
            for key, value, k in _keys(body):
                if key == "permissions":
                    out += _permissions(value, _children(body, k), f"the job {job}", allowed)
    for line in lines:
        if "self-hosted" in line:
            out.append("a self-hosted runner")
        # each key read wherever it stands: after a dash and any spaces, quoted, or inside a flow mapping (round 1, row 8)
        for found in _RUNS_ON.finditer(line):
            runner = found.group(1).strip().strip("'\"")
            if runner not in RUNNERS:
                out.append(f"runs-on: {runner}, not windows-latest or ubuntu-latest")
        for found in _USES.finditer(line):
            action = found.group(1)
            if not action.startswith("actions/"):
                out.append(f"uses: {action}, not one of GitHub's own actions")
        if _USES_EMPTY.search(line):
            out.append("a uses: with its value on another line, which the reader cannot read")
    # the secrets context is read inside expressions alone: ${{ ... }} and an if:'s bare condition (round 2, row 3), each
    # read across the lines it is folded over (item-check round 3, rows 5 and 8): an expression from its ${{ to its }},
    # and an if: with the lines nested under its key (a folded or a plain multi-line condition)
    exprs = re.findall(r"\$\{\{(.*?)(?:\}\}|\Z)", "\n".join(lines), re.S)
    for i, line in enumerate(lines):
        condition = re.match(r"""\s*(?:-\s+)?["']?if["']?\s*:\s*(.*)$""", line)
        if condition:
            column = len(line) - len(line.lstrip(" -"))
            nested = []
            for row in lines[i + 1 :]:
                if row.strip() and _indent(row) <= column:
                    break
                nested.append(row.strip())
            whole = " ".join([condition.group(1), *nested])
            if "${{" not in whole:
                exprs.append(whole)
    for expr in exprs:
        # GitHub reads a context's name and a secret's name in any case (item-check round 4, row 8)
        for secret in re.finditer(r"\bsecrets\b(?:\s*\.\s*([\w-]+))?", expr, re.IGNORECASE):
            if (secret.group(1) or "").upper() != "GITHUB_TOKEN":
                out.append(f"the secret {secret.group(1) or 'read by index or whole'}, not GITHUB_TOKEN")
    for i, line in enumerate(lines):
        if _UPLOAD.search(line):
            step = _step(lines, i)
            days = [m.group(1) for row in step if (m := re.search(r"""\bretention-days['"]?\s*:\s*['"]?([^\s,'"}]*)""", row))]
            if not days:
                out.append(f"the upload at line {i + 1} keeps its files with no retention-days")
            elif not all(d.isdigit() and 1 <= int(d) <= 90 for d in days):
                out.append(f"the upload at line {i + 1} keeps its files for {days[0]} days, not 1 to 90 (0 reads as the repository's default)")
    return out


_UPLOAD = re.compile(r"actions/upload-artifact(?:/[\w-]+)?@")  # the merge action too (round 2, row 3)
_USES_EMPTY = re.compile(r"""["']?\buses\b["']?\s*:\s*$""")


_RUNS_ON = re.compile(r"""["']?\bruns-on\b["']?\s*:\s*([^,}#]*)""")
_USES = re.compile(r"""["']?\buses\b["']?\s*:\s*["']?([^\s,"'}\]]+)""")


def _block_indent(block: list[str]) -> int:
    rows = [row for row in block if row.strip()]
    return min((_indent(row) for row in rows), default=0)


def workflow_files(folder: Path = WORKFLOWS) -> list[Path]:
    """Every workflow file GitHub runs: ``*.yml`` and ``*.yaml`` (round 1, row 8)."""
    return sorted(p for p in folder.iterdir() if p.suffix in (".yml", ".yaml"))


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
    for path in workflow_files():
        for problem in problems(path.read_text(encoding="utf-8"), path.name):
            print(f"{path.name}: {problem}")
            found += 1
    print(f"workflow_rules: {found} breach(es)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
