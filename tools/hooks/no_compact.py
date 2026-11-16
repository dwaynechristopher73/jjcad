"""PreCompact hook: no compaction in the jjcad folder, manual or automatic (Phase 2.5 method item M-R7, decision 315).

Claude Code runs it before it would replace a session's context with a summary (``/compact``, or the automatic one
near a full window). It always answers exit 2 with one line on stderr, which Claude Code's hooks page gives as the
way to refuse one ("Exit with code 2 to block compaction."; read 2026-11-15): a manual one shows the line, an
automatic one triggered before the limit is skipped and "the conversation continues uncompacted", and one triggered
by a context-limit error already returned makes the current request fail. So a session never loses its early
content to a summary: at worst a request fails at a full window, with everything it did already committed or on
disk. Decision 285's lines, as decisions 317 and 324 set them (no new item past 70 percent of the context, a hand-off
past 90 percent inside an item), stay the first guard, so this hook should never fire.

It refuses whatever its input says, an input it cannot read included: ``.claude/settings.json`` runs it for
``PreCompact`` alone, so being run at all means a compaction is about to happen. It reads nothing but its input and
writes nothing. The hook runs in exec form, ``.venv``'s python on this script.
"""

from __future__ import annotations

import json
import sys

TRIGGERS = {"manual": "a manual compaction (/compact)", "auto": "an automatic compaction"}


def reason(payload: dict) -> str:
    """The one line that says what was refused, why, and what to do instead."""
    what = TRIGGERS.get(str(payload.get("trigger", "")), "a compaction")
    return (
        f"JJ CAD refuses {what} in this folder (decision 315): a summary would lose the session's early content, "
        "so hand off at the item's last commit instead (CLAUDE.md, the hand-off rule)."
    )


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        line = reason(payload if isinstance(payload, dict) else {})
    except Exception:  # whatever went wrong reading the input (not JSON, nested too deep, no stdin): still a refusal
        line = reason({})
    try:
        print(line, file=sys.stderr)
    except Exception:  # a closed stderr takes the sentence, never the refusal
        pass
    return 2


if __name__ == "__main__":
    sys.exit(main())
