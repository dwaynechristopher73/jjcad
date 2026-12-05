"""Records the model and effort each session and agent ran at (Phase 2.5 method item M-R19, Mr. Hamilton's H7).

Claude Code runs it, in exec form on ``.venv``'s python, for three events (``.claude/settings.json``); each becomes
one JSON line added to ``.gate/as-run.jsonl``:

- ``SubagentStop``: the agent's type and id, the path of its own transcript, and the effort it ran at, from the
  common input field ``effort.level`` (code.claude.com/docs/en/hooks, read 2026-12-05: present "for PreToolUse,
  PostToolUse, Stop, SubagentStop, and other events with a tool-use context");
- ``SessionStart``: the model, where Claude Code gives it ("Claude Code doesn't always include it"), and the source;
- ``PostModelSwitch``: the model switched from and to, and how (``source``).

Every line also keeps ``CLAUDE_EFFORT`` from the hook's environment as ``env_effort``, since ``SessionStart`` and
``PostModelSwitch`` carry no effort of their own; for a SubagentStop it is the agent's level, not the session's (the
first live line, 2026-12-05: a ``reader`` at low read ``low`` in a session at xhigh).

It never blocks (H7: "writes to `.gate` only, exits 0 on any fault of its own and is never set to block"): it prints
nothing (a SessionStart hook's output is added to the session's context, and a SubagentStop hook's JSON or exit 2
keeps the agent from stopping), it answers exit 0 whatever happens, a fault of its own included, writes nothing but
its record under the repository's ``.gate`` (found from this file's place, never from its input), and its settings
entries carry no ``"onFailure": "block"``. A fault of its own is written as a line with its ``fault`` where it can be.
The entries run it through a guarded loader (``python -c`` with this file's path as its argument) that does nothing
where the file is missing: python on a missing script answers exit 2, which a SubagentStop hook would read as "keep
the agent from stopping" (item-check round 1, row 4; base_judge's hold removes this file before the settings reload).

    python tools/hooks/as_run.py show [--since <ISO time>]   each agent's line beside the effort its transcript shows
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RECORD = Path(".gate") / "as-run.jsonl"
# what a line keeps of the input; never the agent's last message or anything else of its text
KEYS = ("session_id", "agent_type", "agent_id", "agent_transcript_path", "model", "source", "from_model", "to_model", "requested_model")


def line_of(payload: object, env_effort: str | None) -> dict:
    """The record's line for one hook input: what it names of the model and effort, or the fault that kept it from it."""
    at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if not isinstance(payload, dict):
        return {"at": at, "fault": f"the input is a {type(payload).__name__}, not a JSON object", "env_effort": env_effort}
    effort = payload.get("effort")
    line = {"at": at, "event": str(payload.get("hook_event_name", "")) or None}
    line.update({key: payload[key] for key in KEYS if isinstance(payload.get(key), str)})
    line["effort"] = effort.get("level") if isinstance(effort, dict) and isinstance(effort.get("level"), str) else None
    line["env_effort"] = env_effort
    return line


def write(repo: Path, line: dict) -> None:
    """One line added to the record in one write (agents stop at once, so each line goes whole)."""
    path = repo / RECORD
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(line) + "\n")


def hook(repo: Path = REPO) -> int:
    env_effort = os.environ.get("CLAUDE_EFFORT") or None
    try:
        try:
            # read as UTF-8 bytes, never in the console's code page: a piped stdin on Windows decodes in cp1252, where
            # some characters of an agent's last message have no place, and the line would be lost (item-check row 3)
            data = sys.stdin.buffer.read() if sys.stdin else b""
            payload = json.loads(data.decode("utf-8", errors="replace") or "{}")
        except Exception as exc:  # not JSON, nested past the reader's depth (a RecursionError, which is no ValueError), no stdin
            line = {
                "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "fault": f"the input is not JSON ({type(exc).__name__})",
                "env_effort": env_effort,
            }
        else:
            line = line_of(payload, env_effort)
        write(repo, line)
    except Exception:  # a fault of its own (no .gate, a full disk, a closed stdin) never stops the session or an agent
        pass
    return 0


# ---------------------------------------------------------------------------- the trial's reading
def lines(repo: Path = REPO) -> list[dict]:
    path = repo / RECORD
    out = []
    for text in path.read_text(encoding="utf-8").splitlines() if path.is_file() else []:
        try:
            out.append(json.loads(text))
        except ValueError:
            continue
    return out


def transcript_efforts(path: str | None) -> list[str]:
    """The efforts an agent's own transcript shows for its requests, in first-use order ([] where it cannot be read)."""
    if not path or not Path(path).is_file():
        return []
    sys.path.insert(0, str(REPO / "tools"))
    import usage_report

    return list(dict.fromkeys(r["effort"] for r in usage_report.requests_of(Path(path), sub=True)))


def show(repo: Path, since: str | None) -> list[str]:
    """Each SubagentStop line since ``since``: the agent's type and the effort recorded, beside its transcript's."""
    out = []
    for line in lines(repo):
        if line.get("event") != "SubagentStop" or (since and str(line.get("at", "")) < since):
            continue
        seen = transcript_efforts(line.get("agent_transcript_path"))
        if not seen:
            verdict = "transcript not read"
        elif line.get("effort") and seen == [line["effort"]]:
            verdict = "matches"
        else:
            verdict = "differs"
        out.append(
            f"{line.get('at')} {line.get('agent_type')} {line.get('agent_id')}: recorded {line.get('effort')}, "
            f"transcript {'/'.join(seen) or '-'} ({verdict}); CLAUDE_EFFORT {line.get('env_effort')}"
        )
    return out


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args:
        return hook()
    if args[0] == "show":
        since = args[args.index("--since") + 1] if "--since" in args and args.index("--since") + 1 < len(args) else None
        shown = show(REPO, since)
        for text in shown:
            print(text)
        print(f"{len(shown)} agent line(s) in {RECORD.as_posix()}" + (f" since {since}" if since else ""))
        return 0
    print("usage: as_run.py (no arguments: the hook, reading its input on stdin) | show [--since <ISO time>]", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
