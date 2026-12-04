#!/usr/bin/env python3
"""Token use of a Claude Code session, by model and effort, read from the transcripts on this PC (Phase 2.5 method
item M-R5, decision 312).

    python tools/usage_report.py --session PP5          one session's usage line, for its report's first lines
    python tools/usage_report.py                        a table of every session of the jjcad project folders
    python tools/usage_report.py --since 2026-11-09     only sessions that started on or after that day
    python tools/usage_report.py --csv .gate/usage.csv  the table as a CSV file too (inside .gate only)
    python tools/usage_report.py --root <folder>        the transcripts' folder (default: ~/.claude/projects)
    python tools/usage_report.py --project <part>       another project folder name's part (default: jjcad)
    python tools/usage_report.py --session PP5 --by-item
                                                        that session's requests split by each item's window (item M-R16
                                                        (f), Franklin's M3): from its ``start`` line to its ``pass`` line in
                                                        ``docs/progress/log.md`` (``--log`` for another file), local time
    python tools/usage_report.py --workflow <run id>    each agent of a workflow run (item-check's lenses and verifiers) by
                                                        the label the run gave it: its tokens and its wall time (item M-R16 (e))

It reads the ``.jsonl`` transcripts Claude Code keeps under ``~/.claude/projects`` and writes nothing but the CSV when
asked, which it refuses outside this repository's ``.gate/``. Standard library only.

Which transcript a name means: one whose id starts with it, when it is eight or more characters of an id; else those
whose title, kept by Claude Code beside the transcript, says ``session <name>``; else, among the transcripts with no
title, those whose first message says it. More than one left is refused with each one's id, never chosen between: a
report's figures are one session's.

What a figure is:

- requests: model requests, one for each assistant message (a message written in several lines counts once, with its
  last line's figures);
- peak context: the largest context one request carried (input + cached re-read + cache write), in tokens;
- cached re-reads: tokens read again from the cache, summed over every request: the price of carrying a long session,
  since every request sends everything before it again;
- output: tokens the model wrote.

A session's own requests and its subagents' are kept apart (a subagent's transcript is
``<session>/subagents/agent-<id>.jsonl``; a line marked ``isSidechain`` is a subagent's too), each by model and by the
effort its lines carry, so a session that ran at two levels shows as two. The usage line names its source, the
command and the transcript's path (invariant 5): ``tools/verify_report.py`` wants the line in a report's first lines.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

GATE = ".gate"
REPO = Path(__file__).resolve().parents[1]  # the repository this tool is in: its .gate/ is the one place a CSV may go
ID_START = re.compile(r"[0-9a-f-]{8,}", re.IGNORECASE)  # what reads as the start of a session's id: never a session's name (C6, BC1)


def entries(path: Path):
    """Each line of one transcript that parses as a JSON object (a line that does not is skipped)."""
    try:
        handle = path.open(encoding="utf-8", errors="replace")
    except OSError:
        return
    with handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if isinstance(entry, dict):
                yield entry


def text_of(entry: dict) -> str:
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(part.get("text", "") for part in content if isinstance(part, dict) and isinstance(part.get("text"), str))
    return ""


def kept_title(path: Path) -> str:
    """The title Claude Code keeps beside a session's transcript ("" when there is none)."""
    try:
        title = json.loads((path.parent / path.stem / "custom-title.json").read_text(encoding="utf-8")).get("customTitle")
    except (OSError, ValueError, AttributeError):
        return ""
    return title if isinstance(title, str) else ""


def first_message(path: Path, lines: int = 400) -> str:
    """The text of a session's first user message ("" when its first lines hold none)."""
    for n, entry in enumerate(entries(path)):
        if entry.get("type") == "user" and not entry.get("isSidechain") and text_of(entry):
            return text_of(entry)
        if n >= lines:
            break
    return ""


def requests_of(path: Path, sub: bool) -> list[dict]:
    """The requests of one transcript file, the last line kept for each message: its model, effort, figures, time,
    and whether it is a subagent's (the file is one, or the line says so)."""
    found: dict[tuple, dict] = {}
    for entry in entries(path):
        message = entry.get("message") or {}
        usage = message.get("usage")
        model = message.get("model") or ""
        if entry.get("type") != "assistant" or not isinstance(usage, dict) or not model or model.startswith("<"):
            continue
        effort = entry.get("effort")
        if isinstance(effort, dict):
            effort = effort.get("level")

        def tokens(key: str, usage=usage) -> int:
            value = usage.get(key)
            return value if isinstance(value, int) else 0

        found[(message.get("id") or entry.get("uuid"), entry.get("requestId"))] = {
            "model": model,
            "effort": str(effort) if effort else "an unstated effort",
            "context": tokens("input_tokens") + tokens("cache_read_input_tokens") + tokens("cache_creation_input_tokens"),
            "reread": tokens("cache_read_input_tokens"),
            "output": tokens("output_tokens"),
            "at": entry.get("timestamp") or "",
            "sub": bool(sub or entry.get("isSidechain")),
            "agent": entry.get("agentId") or (path.stem if sub else ""),
        }
    return list(found.values())


def read_session(path: Path) -> dict:
    """One session: its own requests and its subagents', from its transcript and the files beside it."""
    requests = requests_of(path, sub=False)
    for sub in sorted((path.parent / path.stem / "subagents").glob("*.jsonl")):
        requests += requests_of(sub, sub=True)
    stamps = sorted(r["at"] for r in requests if r["at"])
    return {"id": path.stem, "path": path, "title": kept_title(path), "said": first_message(path), "requests": requests, "start": stamps[0] if stamps else ""}


def groups(requests: list[dict]) -> list[tuple[tuple[str, str], dict]]:
    """The requests by model and effort, in the order each pair was first used."""
    out: dict[tuple[str, str], dict] = {}
    for request in sorted(requests, key=lambda r: r["at"]):
        row = out.setdefault((request["model"], request["effort"]), {"requests": 0, "peak": 0, "reread": 0, "output": 0, "agents": set()})
        row["requests"] += 1
        row["peak"] = max(row["peak"], request["context"])
        row["reread"] += request["reread"]
        row["output"] += request["output"]
        row["agents"].add(request["agent"])
    return list(out.items())


def figures(row: dict) -> str:
    plural = "" if row["requests"] == 1 else "s"
    return f"{row['requests']} request{plural}, peak context {row['peak']} tokens, cached re-reads {row['reread']} tokens, output {row['output']} tokens"


def usage_line(session: dict, name: str) -> str:
    """The one line a report carries: the session's requests by model and effort, its subagents' apart, and the source."""
    own = [r for r in session["requests"] if not r["sub"]]
    subs = [r for r in session["requests"] if r["sub"]]
    parts = [f"session {model} at {effort}: {figures(row)}" for (model, effort), row in groups(own)] or ["session: no request"]
    for (model, effort), row in groups(subs):
        agents = len(row["agents"])
        parts.append(f"subagents {model} at {effort} ({agents} agent{'' if agents == 1 else 's'}): {figures(row)}")
    if not subs:
        parts.append("no subagent")
    return f"Usage: {'; '.join(parts)} (python tools/usage_report.py --session {name}; transcript {session['path']})"


def transcripts(root: Path, project: str) -> list[Path]:
    """Every session's transcript in the project folders whose name holds ``project`` (a subagent's file is not one)."""
    folders = sorted(d for d in root.iterdir() if d.is_dir() and project.lower() in d.name.lower()) if root.is_dir() else []
    return [path for folder in folders for path in sorted(folder.glob("*.jsonl"))]


def named(paths: list[Path], name: str) -> list[Path]:
    """The transcripts ``name`` means, the surest reading first: an id that starts with it (eight characters of an id
    or more), else a kept title that says ``session <name>``, else, among the transcripts with no title, a first
    message that says it."""
    if ID_START.fullmatch(name):
        by_id = [path for path in paths if path.stem.lower().startswith(name.lower())]
        if by_id:
            return by_id
    words = re.compile(rf"\bsession {re.escape(name)}\b", re.IGNORECASE)
    titled = [path for path in paths if words.search(kept_title(path))]
    return titled or [path for path in paths if not kept_title(path) and words.search(first_message(path))]


def inside_gate(path: Path, repo: Path) -> bool:
    try:
        path.resolve().relative_to((repo / GATE).resolve())
    except ValueError:
        return False
    return True


def name_in(text: str) -> str:
    found = re.search(r"\bsession ([A-Z][A-Z0-9]*[a-z]?)\b", text)
    return found.group(1) if found else ""


def table_row(session: dict) -> dict:
    own = sorted((r for r in session["requests"] if not r["sub"]), key=lambda r: r["at"])
    pairs = groups(own)
    return {
        "session": session["id"][:8],
        # a name read from a first message, with no title kept, carries its doubt
        "name": (name_in(session["title"]) or (name_in(session["said"]) + "?" if name_in(session["said"]) else "")),
        "start": session["start"][:16].replace("T", " "),
        "model": "/".join(dict.fromkeys(model for (model, _), _ in pairs)),
        "effort": "/".join(dict.fromkeys(effort for (_, effort), _ in pairs)),
        "requests": len(own),
        "peak": max((r["context"] for r in own), default=0),
        "quarter": own[len(own) // 4]["context"] if own else 0,
        "reread": sum(r["reread"] for r in own),
        "output": sum(r["output"] for r in own),
        "sub_requests": sum(1 for r in session["requests"] if r["sub"]),
    }


# ---------------------------------------------------------------------------- by item and by agent (item M-R16)
_LOG_LINE = re.compile(r"^- (?P<at>\d{4}-\d{2}-\d{2} \d{2}:\d{2}) (?P<what>start|pass|block) (?P<item>[A-Za-z0-9-]+):(?P<rest>.*)$")


def _utc(text: str) -> datetime | None:
    """A transcript's time (UTC, ``Z``) or a log line's (this machine's local time, to the minute) as a UTC time."""
    try:
        when = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return (when if when.tzinfo else when.astimezone()).astimezone(timezone.utc)


def item_windows(log_text: str, name: str) -> list[tuple[str, datetime, datetime | None]]:
    """Each window of an item the session ``name`` started, as ``docs/progress/log.md`` gives them: from its ``start`` line
    to its item's next ``pass`` or ``block`` line, or to the session's next ``start`` (one item runs at a time, so a start
    ends any window still open: item-check rows 2 and 8); None while open. An item blocked and taken up again has two."""
    windows: list[tuple[str, datetime, datetime | None]] = []

    def close(at: datetime, item: str | None = None) -> None:
        for n in range(len(windows) - 1, -1, -1):
            who, start, end = windows[n]
            if end is None and start <= at and (item is None or who == item):
                windows[n] = (who, start, at)

    for line in log_text.splitlines():
        match = _LOG_LINE.match(line.strip())
        at = _utc(match["at"]) if match else None
        if match is None or at is None:
            continue
        if match["what"] == "start" and re.search(rf"\bsession {re.escape(name)}\b", match["rest"]):
            close(at)
            windows.append((match["item"], at, None))
        elif match["what"] in ("pass", "block"):
            close(at, match["item"])
    return windows


def split_by_items(requests: list[dict], windows: list[tuple[str, datetime, datetime | None]]) -> dict[str, dict]:
    """The requests (the session's and its subagents') of each item's window, and those of no window, summed."""
    out: dict[str, dict] = {}
    outside = "outside the items' windows"
    for request in requests:
        at = _utc(request["at"]) if request["at"] else None
        key = next((item for item, start, end in windows if at is not None and start <= at and (end is None or at < end)), outside)
        row = out.setdefault(key, {"requests": 0, "own": 0, "sub": 0, "in": 0, "reread": 0, "output": 0})
        row["requests"] += 1
        row["sub" if request["sub"] else "own"] += 1
        row["in"] += request["context"]
        row["reread"] += request["reread"]
        row["output"] += request["output"]
    ordered = {item: out[item] for item, _, _ in windows if item in out}
    return {**ordered, **({outside: out[outside]} if outside in out else {})}


def item_lines(session: dict, windows: list[tuple[str, datetime, datetime | None]]) -> list[str]:
    spans: dict[str, list[tuple[datetime, datetime | None]]] = {}
    for item, start, end in windows:
        spans.setdefault(item, []).append((start, end))
    lines = []
    for key, row in split_by_items(session["requests"], windows).items():
        plural = "" if row["requests"] == 1 else "s"
        own = spans.get(key, [])
        start, end = (own[0][0], own[-1][1]) if own else (None, None)
        count = f"{len(own)} windows, " if len(own) > 1 else ""
        when = f" ({count}{start:%Y-%m-%d %H:%M}Z to {f'{end:%H:%M}Z' if end else 'the session end'})" if start else ""
        lines.append(
            f"{key}:{when} {row['requests']} request{plural} ({row['own']} the session's, {row['sub']} its subagents'), tokens in {row['in']}, "
            f"cached re-reads {row['reread']}, output {row['output']}"
        )
    return lines


def workflow_agents(root: Path, run_id: str) -> list[dict]:
    """Each agent of a workflow run under ``root`` (``<project>/<session>/subagents/workflows/<run>``): its label from the
    run's journal, its model and effort, requests, tokens in (input, cached re-reads and cache writes of every request),
    cached re-reads, output and wall time (its first request to its last)."""
    found = sorted(root.glob(f"*/*/subagents/workflows/{run_id}"))
    if len(found) != 1:
        raise LookupError(f"the workflow run {run_id} is {'not' if not found else 'more than once'} under {root}")
    labels = {}
    for entry in entries(found[0] / "journal.jsonl"):
        if entry.get("type") == "started" and entry.get("agentId"):
            labels[entry["agentId"]] = entry.get("label") or entry["agentId"]
    rows = []
    for path in sorted(found[0].glob("agent-*.jsonl")):
        agent = path.stem.removeprefix("agent-")
        requests = sorted(requests_of(path, sub=True), key=lambda r: r["at"])
        stamps = [t for t in (_utc(r["at"]) for r in requests if r["at"]) if t]
        rows.append(
            {
                "label": labels.get(agent, agent),
                "agent": agent,
                "model": "/".join(dict.fromkeys(f"{r['model']} at {r['effort']}" for r in requests)) or "no request",
                "requests": len(requests),
                "in": sum(r["context"] for r in requests),
                "reread": sum(r["reread"] for r in requests),
                "output": sum(r["output"] for r in requests),
                "wall": round((max(stamps) - min(stamps)).total_seconds()) if stamps else 0,
            }
        )
    return sorted(rows, key=lambda r: r["label"])


def main(argv: list[str] | None = None, repo: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--session", default="", help="a session's name (PP5) or the start of its id: print its usage line")
    parser.add_argument("--project", default="jjcad")
    parser.add_argument("--root", default="", help="the transcripts' folder (default: ~/.claude/projects)")
    parser.add_argument("--since", default="")
    parser.add_argument("--min-requests", type=int, default=5, help="leave out sessions shorter than this (idle ticks)")
    parser.add_argument("--csv", default="")
    parser.add_argument("--by-item", action="store_true", help="with --session: its requests split by each item's window (log.md)")
    parser.add_argument("--log", default="", help="the progress log the items' windows are read from (default: docs/progress/log.md)")
    parser.add_argument("--name", default="", help="with --by-item: the session's name in the log, where its title and first message do not say it")
    parser.add_argument("--workflow", default="", help="a workflow run's id: each agent's tokens and wall time")
    args = parser.parse_args(argv)
    repo = repo or REPO
    root = Path(args.root) if args.root else Path.home() / ".claude" / "projects"

    if args.workflow:
        try:
            rows = workflow_agents(root, args.workflow)
        except LookupError as exc:
            print(f"{exc}.", file=sys.stderr)
            return 1
        for r in rows:
            plural = "" if r["requests"] == 1 else "s"
            print(
                f"{r['label']}: agent {r['agent']}, {r['model']}: {r['requests']} request{plural}, tokens in {r['in']}, cached re-reads {r['reread']}, "
                f"output {r['output']}, wall {r['wall']} s"
            )
        print(f"(python tools/usage_report.py --workflow {args.workflow}; {len(rows)} agent(s) under {root})")
        return 0

    if args.csv and not inside_gate(Path(args.csv), repo):
        print(f"{args.csv} is outside {repo / GATE}: this tool writes nowhere else. Nothing was written.", file=sys.stderr)
        return 1
    paths = transcripts(root, args.project)
    if not paths:
        print(f"No transcript in a project folder holding '{args.project}' under {root}.", file=sys.stderr)
        return 1

    if args.session:
        found = named(paths, args.session)
        if not found:
            print(f"No session called {args.session} among {len(paths)} transcripts under {root}.", file=sys.stderr)
            return 1
        sessions = sorted((read_session(path) for path in found), key=lambda s: s["start"])
        if len(sessions) > 1:  # never chosen between: the line's figures would be given another session's source
            each = "; ".join(f"{s['id']} ({s['title'] or 'no title'}, started {s['start'][:16].replace('T', ' ')})" for s in sessions)
            print(f"{len(sessions)} transcripts are called {args.session}: {each}. Name the one you mean by its id.", file=sys.stderr)
            return 1
        print(usage_line(sessions[0], args.session))
        if args.by_item:
            log = Path(args.log) if args.log else repo / "docs" / "progress" / "log.md"
            name = args.name or name_in(sessions[0]["title"]) or name_in(sessions[0]["said"]) or args.session
            try:
                windows = item_windows(log.read_text(encoding="utf-8"), name)
            except OSError as exc:
                print(f"{log} cannot be read ({exc}): no item's window.", file=sys.stderr)
                return 1
            print("\n".join(item_lines(sessions[0], windows)) or f"session {name} started no item in {log}")
        return 0

    rows, short = [], 0
    for path in paths:
        session = read_session(path)
        if not session["requests"] or (args.since and session["start"][:10] < args.since):
            continue
        row = table_row(session)
        if row["requests"] < args.min_requests:
            short += 1
            continue
        rows.append(row)
    rows.sort(key=lambda r: r["start"])
    head = f"{'session':<9}{'name':<6}{'start':<17}{'model':<24}{'effort':<13}{'requests':>9}{'peak k':>8}{'at 25% k':>10}{'re-read M':>11}{'out k':>8}{'sub req':>9}"
    print(head)
    print("-" * len(head))
    for r in rows:
        print(
            f"{r['session']:<9}{r['name']:<6}{r['start']:<17}{r['model'][:23]:<24}{r['effort'][:12]:<13}{r['requests']:>9}"
            f"{r['peak'] / 1000:>8.0f}{r['quarter'] / 1000:>10.0f}{r['reread'] / 1e6:>11.1f}{r['output'] / 1000:>8.0f}{r['sub_requests']:>9}"
        )
    print(f"\nSessions of fewer than {args.min_requests} requests, left out: {short}.")
    if args.csv:
        Path(args.csv).resolve().parent.mkdir(parents=True, exist_ok=True)  # inside the repository's .gate/, checked above
        with open(args.csv, "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(
                [
                    "session",
                    "name",
                    "start",
                    "model",
                    "effort",
                    "requests",
                    "peak_tokens",
                    "tokens_at_25pct",
                    "cache_read_tokens",
                    "output_tokens",
                    "subagent_requests",
                ]
            )
            for r in rows:
                writer.writerow(
                    [
                        r["session"],
                        r["name"],
                        r["start"],
                        r["model"],
                        r["effort"],
                        r["requests"],
                        r["peak"],
                        r["quarter"],
                        r["reread"],
                        r["output"],
                        r["sub_requests"],
                    ]
                )
        print(f"CSV written: {args.csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
