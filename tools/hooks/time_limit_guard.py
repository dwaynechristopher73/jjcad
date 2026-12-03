"""PreToolUse hook (``Bash|PowerShell``): a background Python run goes through ``tools/time_limit.py`` (decision 539).

Session PP45 ended its turn on a background timing run it expected to take five minutes; the run took five hours
and no notification came until Dwayne asked (decision 539). So every timing or benchmark run runs under a hard limit
of at most 40 minutes, and a session ends no turn on a background run that lacks one. A foreground command is
already bounded by the shell tool's own timeout (at most 10 minutes); a background one is not. This hook refuses a
background command (``run_in_background``) any of whose statements starts Python (``python``, ``python.exe``,
``.venv\\Scripts\\python.exe``, ``py``, ``pytest``) unless that statement runs ``tools/time_limit.py`` or one of the
project's own run tools in ``OWN_TOOLS``, which are not timing runs and keep their own bounds (the gate's levels,
the deep test steps, the hands-on runs, the record tools). The refusal is exit 2 with one sentence on stderr naming
the way through. Anything it cannot read lets the command go ahead (a guard never blocks ordinary work on its own
fault). The hook runs in exec form, ``.venv``'s python on this script (``.claude/settings.json``).
"""

from __future__ import annotations

import json
import re
import sys

OWN_TOOLS = (
    "gate",
    "base_judge",  # its `gate` alone (item M-R15): the gate's own bounds, and a cut hold is not given back; `run` keeps its tool's limit
    "nightly",
    "handson_check",
    "golden",
    "items",
    "kb_gen",
    "static_checks",
    "make_prompt",
    "verify_report",
    "run_count",
    "session_start",
    "session_brief",
    "usage_report",
    "stream",
    "lint_prompt",
    "time_limit",
)

_STATEMENTS = re.compile(r"\r?\n|;|&&|\|\||\|")
_PYTHON = re.compile(r"""(?ix)(?:^|[\s&("'])(?:[^\s"'&;|()]*[\\/])?(?:python(?:3(?:\.\d+)?)?|pythonw|py|pytest)(?:\.exe)?(?=["'\s]|$)""")
_OWN = re.compile(r"(?i)(?:^|[\s\"'\\/])tools[\\/](?P<name>[A-Za-z_]+)\.py(?=[\"'\s]|$)")


def statements(command: str) -> list[str]:
    return [s.strip() for s in _STATEMENTS.split(command) if s.strip()]


def unlimited(statement: str) -> bool:
    """Whether this statement starts Python outside ``time_limit.py`` and the project's own run tools."""
    if not _PYTHON.search(statement):
        return False
    first = _OWN.search(statement)
    if first and first["name"] == "base_judge":
        # the runner of the gate at an item's base is an own tool for its gate alone; a tool it runs from the base copy
        # (`run ITEM mutate_lines ...`) is held to that tool's own limit (item M-R15, item-check round 1, row 3)
        return statement[first.end() :].lstrip("\"'").split()[:1] != ["gate"]  # a quoted path's closing quote (round 2, row 14)
    return not (first and first["name"] in OWN_TOOLS)


def decide(payload: dict) -> str | None:
    """The sentence that refuses this command, or None to let it through."""
    tool_input = payload.get("tool_input") or {}
    if not tool_input.get("run_in_background"):
        return None
    command = str(tool_input.get("command") or "")
    found = [s for s in statements(command) if unlimited(s)]
    if not found:
        return None
    return (
        f"A background run of Python needs a hard time limit (decision 539): start it as "
        f"`python tools/time_limit.py --limit <seconds, at most 2400; 600 for a 'before' figure of a slow path> -- "
        f"{found[0][:80]}`, so it stops at the limit with a lower bound and the profile of the part that ran."
    )


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        message = decide(payload if isinstance(payload, dict) else {})
    except Exception as exc:  # the guard never blocks ordinary work on its own fault
        print(f"time_limit_guard: could not read the command ({exc}); it goes ahead.", file=sys.stderr)
        return 0
    if message:
        print(message, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
