"""UserPromptSubmit hook (``.claude/settings.json``): no ultracode in a JJ CAD session (decision 428, guardrail 3).

Claude Code turns a session's multi-agent orchestration on when the person's prompt holds the keyword ``ultracode``;
a build session's scale is decided by its prompt and the method (decisions 318, 426 and 428), never by that keyword.
So a prompt holding the word, in any case, is refused here with one sentence (exit 2: Claude Code then drops the
prompt and shows the sentence); a build prompt that held it would be refused at its paste, before any work. A fault of
this script refuses the prompt too, and the hook carries ``onFailure: "block"`` (decision 434). The hook runs in exec
form, ``.venv``'s python on this script.
"""

from __future__ import annotations

import json
import re
import sys

KEYWORD = re.compile(r"ultracode", re.IGNORECASE)


def decide(payload: dict) -> str | None:
    """The sentence that refuses this prompt, or None to let it through."""
    if KEYWORD.search(str(payload.get("prompt") or "")):
        return (
            "This prompt holds the word that turns ultracode on, and a JJ CAD session never runs it (decision 428, guardrail 3): "
            "write the prompt without that word."
        )
    return None


def main() -> int:
    try:
        message = decide(json.loads(sys.stdin.read() or "{}"))
    except Exception as exc:  # a fault refuses the prompt: the guard never lets the keyword through on its own fault
        print(f"no_ultracode: could not read the prompt ({exc}), so it is refused.", file=sys.stderr)
        return 2
    if message:
        print(message, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
