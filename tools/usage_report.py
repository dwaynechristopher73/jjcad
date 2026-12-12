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
    python tools/usage_report.py --session PP5 --by-item --item M-R27
                                                        that item's row alone, its windows since its last earlier pass: what
                                                        ``tools/items.py pass`` writes into the progress log (item M-R27 (b))
    python tools/usage_report.py --session PP5 --stages the "Usage by stage" table a hand-off report copies (decision 579,
                                                        item M-R27 (g)): setup, each item's build, each item-check round with
                                                        its agents, each fix stretch and the hand-off, the rows adding up to
                                                        the session's usage line
    python tools/usage_report.py --workflow <run id>    each agent of a workflow run (item-check's lenses and verifiers) by
                                                        the label the run gave it: its tokens and its wall time (item M-R16 (e))
    python tools/usage_report.py --session PP5 --waits  each gate wait and run wait of that session with the requests and
                                                        tokens spent while it lasted (item M-R34 (8))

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
- new input: the rest of what the requests sent (input + cache write), summed;
- output: tokens the model wrote.

A session's own requests and its subagents' are kept apart (a subagent's transcript is
``<session>/subagents/agent-<id>.jsonl``, a workflow's agent's ``<session>/subagents/workflows/<run>/agent-<id>.jsonl``,
counted since item M-R27: the reports of sessions before it say "no subagent" of an item-check's five; a line marked
``isSidechain`` is a subagent's too), each by model and by the effort its lines carry, so a session that ran at two
levels shows as two. The usage line names its source, the command and the transcript's path (invariant 5):
``tools/verify_report.py`` wants the line in a report's first lines.

The stages (``--stages``): the log's times are this machine's, to the minute, so a request made in the minute of a start
or a pass may count in the stage beside it. An item-check run is known by its lenses' labels (``reviewer <item>``,
``hamilton <item>``); its round holds every agent of the run and what the session itself asked while it ran, and the
stretch after it, its fixes and whatever else came before the next round or the pass, runs from its last agent's last
request. The rounds are the session's own: of an item an earlier session began, they are named "of this session", since
the item's record counts them all. The hand-off runs from the last item's pass or block; where that
item is still open, from the session's first edit of ``docs/progress/handoff.md`` or run of ``tools/make_prompt.py``.

The waits (``--waits``): a gate wait is a command of the session's own that runs a gate (``tools/gate.py`` quick, full,
screen or setup, or ``tools/base_judge.py gate``), a run wait one that watches an Actions run (``gh run watch``). Each
lasts from the request that started it to its end: its result, for a command run in the foreground; the notice of its
end, for one run in the background (Claude Code's task notification, which names the command's tool use). A wait with
no end in the transcript was still going when it was read and lasts to the last request read. Its figures are those of
every request made while it lasted, after the one that started it, the session's and its subagents'.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple

GATE = ".gate"
REPO = Path(__file__).resolve().parents[1]  # the repository this tool is in: its .gate/ is the one place a CSV may go
CONTEXT_WINDOW = 1_000_000  # the sessions' window in tokens, as get_usage's contextWindow reads it (decision 554 (g)'s pin)
HAND_OFF = "docs/progress/handoff.md"
_MAKES_PROMPT = re.compile(r"python\S*\s+\S*tools[/\\]make_prompt\.py\b")  # a command that runs it, by any path: every hand-off's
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


def message_of(entry: dict) -> dict:
    """A line's message, {} where it has none or it is no object."""
    message = entry.get("message")
    return message if isinstance(message, dict) else {}


def text_of(entry: dict) -> str:
    content = message_of(entry).get("content")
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
        message = message_of(entry)
        usage = message.get("usage")
        model = str(message.get("model") or "")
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
            "fresh": tokens("input_tokens") + tokens("cache_creation_input_tokens"),
            "output": tokens("output_tokens"),
            "at": entry.get("timestamp") or "",
            "sub": bool(sub or entry.get("isSidechain")),
            "agent": entry.get("agentId") or (path.stem if sub else ""),
            "run": path.parent.name if sub and path.parent.parent.name == "workflows" else "",
        }
    return list(found.values())


def read_session(path: Path) -> dict:
    """One session: its own requests and its subagents', from its transcript and the files beside it."""
    requests = requests_of(path, sub=False)
    folder = path.parent / path.stem / "subagents"
    for sub in [*sorted(folder.glob("*.jsonl")), *sorted(folder.glob("workflows/*/agent-*.jsonl"))]:  # a workflow's agents too (item M-R27)
        requests += requests_of(sub, sub=True)
    stamps = sorted(r["at"] for r in requests if r["at"])
    return {"id": path.stem, "path": path, "title": kept_title(path), "said": first_message(path), "requests": requests, "start": stamps[0] if stamps else ""}


def groups(requests: list[dict]) -> list[tuple[tuple[str, str], dict]]:
    """The requests by model and effort, in the order each pair was first used."""
    out: dict[tuple[str, str], dict] = {}
    for request in sorted(requests, key=lambda r: r["at"]):
        row = out.setdefault((request["model"], request["effort"]), {"requests": 0, "peak": 0, "reread": 0, "fresh": 0, "output": 0, "agents": set()})
        row["requests"] += 1
        row["peak"] = max(row["peak"], request["context"])
        row["reread"] += request["reread"]
        row["fresh"] += request["fresh"]
        row["output"] += request["output"]
        row["agents"].add(request["agent"])
    return list(out.items())


def figures(row: dict) -> str:
    plural = "" if row["requests"] == 1 else "s"
    return (
        f"{row['requests']} request{plural}, peak context {row['peak']} tokens, cached re-reads {row['reread']} tokens, "
        f"new input {row['fresh']} tokens, output {row['output']} tokens"
    )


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


class Window(NamedTuple):
    """One stretch of work on an item: its start, its end (None while open) and the log line that ended it."""

    item: str
    start: datetime
    end: datetime | None = None
    ended: str = ""  # "pass", "block" or "start"; "" while open


def item_windows(log_text: str, name: str) -> list[Window]:
    """Each window of an item the session ``name`` started, as ``docs/progress/log.md`` gives them: from its ``start`` line
    to its item's next ``pass`` or ``block`` line, or to the session's next ``start`` (one item runs at a time, so a start
    ends any window still open: item-check rows 2 and 8); None while open. An item blocked and taken up again has two."""
    windows: list[Window] = []

    def close(at: datetime, how: str, item: str | None = None) -> None:
        for n, window in enumerate(windows):
            if window.end is None and window.start <= at and (item is None or window.item == item):
                windows[n] = window._replace(end=at, ended=how)

    for line in log_text.splitlines():
        match = _LOG_LINE.match(line.strip())
        at = _utc(match["at"]) if match else None
        if match is None or at is None:
            continue
        if match["what"] == "start" and re.search(rf"\bsession {re.escape(name)}\b", match["rest"]):
            close(at, "start")
            windows.append(Window(match["item"], at))
        elif match["what"] in ("pass", "block"):
            close(at, match["what"], match["item"])
    return windows


def last_stretch(windows: list[Window], item: str) -> list[Window]:
    """The item's windows since its last earlier pass: what its pass now records. A fix after a pass is a row of its own,
    and an item blocked and taken up again is one row over its windows (item M-R27 (b))."""
    own = [w for w in windows if w.item == item]
    first = max(len(own) - 1, 0)
    while first > 0 and own[first - 1].ended != "pass":
        first -= 1
    return own[first:]


def stretch_sessions(log_text: str, name: str, item: str) -> list[str]:
    """The sessions that worked on the item in the stretch the session ``name`` worked on, from one pass of the item to its
    next, in the log's order: each one's requests are in its own transcript, so one session's row is a part where there are
    others (item M-R27, item-check round 1's rows 2 and 3)."""
    stretches: list[list[str]] = [[]]
    for line in log_text.splitlines():
        match = _LOG_LINE.match(line.strip())
        if match is None or match["item"] != item:
            continue
        if match["what"] == "pass":
            stretches.append([])
        elif match["what"] == "start" and (found := re.search(r"\bsession ([A-Za-z0-9-]+)", match["rest"])):
            stretches[-1].append(found[1])
    return list(dict.fromkeys(next((s for s in reversed(stretches) if name in s), [name])))


def split_by_items(requests: list[dict], windows: list[Window]) -> dict[str, dict]:
    """The requests (the session's and its subagents') of each item's window, and those of no window, summed."""
    out: dict[str, dict] = {}
    outside = "outside the items' windows"
    for request in requests:
        at = _utc(request["at"]) if request["at"] else None
        key = next((w.item for w in windows if at is not None and w.start <= at and (w.end is None or at < w.end)), outside)
        row = out.setdefault(key, {"requests": 0, "own": 0, "sub": 0, "in": 0, "sub_in": 0, "reread": 0, "fresh": 0, "output": 0})
        row["requests"] += 1
        row["sub" if request["sub"] else "own"] += 1
        row["in"] += request["context"]
        row["sub_in"] += request["context"] if request["sub"] else 0
        row["reread"] += request["reread"]
        row["fresh"] += request["fresh"]
        row["output"] += request["output"]
    ordered = {w.item: out[w.item] for w in windows if w.item in out}
    return {**ordered, **({outside: out[outside]} if outside in out else {})}


def last_request(requests: list[dict]) -> datetime | None:
    return max((at for at in (_utc(r["at"]) for r in requests if r["at"]) if at), default=None)


def item_lines(session: dict, windows: list[Window]) -> list[str]:
    spans: dict[str, list[tuple[datetime, datetime | None]]] = {}
    for window in windows:
        spans.setdefault(window.item, []).append((window.start, window.end))
    read = last_request(session["requests"])
    lines = []
    for key, row in split_by_items(session["requests"], windows).items():
        plural = "" if row["requests"] == 1 else "s"
        own = spans.get(key, [])
        start, end = (own[0][0], own[-1][1]) if own else (None, None)
        count = f"{len(own)} windows, " if len(own) > 1 else ""
        until = f"{end:%H:%M}Z" if end else f"{read:%H:%M}Z, the last request read" if read else "now"  # an open window: up to what was read
        when = f" ({count}{start:%Y-%m-%d %H:%M}Z to {until})" if start else ""
        lines.append(
            f"{key}:{when} {row['requests']} request{plural} ({row['own']} the session's, {row['sub']} its subagents'), tokens in {row['in']} "
            f"({row['in'] - row['sub_in']} the session's, {row['sub_in']} its subagents'), cached re-reads {row['reread']}, new input {row['fresh']}, "
            f"output {row['output']}"
        )
    return lines


# ---------------------------------------------------------------------------- by stage (decision 579, item M-R27 (g))
_LENS_LABEL = re.compile(r"^(?:reviewer|hamilton) (?P<item>[A-Za-z0-9-]+)$")


def check_rounds(session: dict) -> list[tuple[str, str, datetime, datetime]]:
    """The session's item-check runs in the order they began: each run's id, its item (its lenses' label) and its first
    and last agent's request. A workflow that is not item-check (fault-hunt's) is no round: its agents count in the stage
    they ran in."""
    rounds = []
    for run in sorted({r["run"] for r in session["requests"] if r["run"]}):
        folder = session["path"].parent / session["path"].stem / "subagents" / "workflows" / run
        labels = [_LENS_LABEL.match(str(e.get("label", ""))) for e in entries(folder / "journal.jsonl") if e.get("type") == "started"]
        item = next((match["item"] for match in labels if match), "")
        stamps = [at for at in (_utc(r["at"]) for r in session["requests"] if r["run"] == run) if at]
        if item and stamps:
            rounds.append((run, item, min(stamps), max(stamps)))
    return sorted(rounds, key=lambda r: r[2])


def hand_off_began(path: Path, after: datetime) -> datetime | None:
    """When the session first edited the hand-off note or made the next prompt after ``after``: where a hand-off inside an
    open item begins (a note written by a script shows as no edit of it, as PP60's did)."""
    for entry in entries(path):
        content = message_of(entry).get("content")
        at = _utc(entry.get("timestamp") or "")
        if entry.get("type") != "assistant" or entry.get("isSidechain") or not isinstance(content, list) or at is None or at < after:
            continue
        for part in content:
            if not isinstance(part, dict) or part.get("type") != "tool_use":
                continue
            given = part.get("input") or {}
            edits = part.get("name") in ("Edit", "Write") and str(given.get("file_path", "")).replace("\\", "/").endswith(HAND_OFF)
            if edits or _MAKES_PROMPT.search(str(given.get("command", ""))):
                return at
    return None


def stage_rows(session: dict, windows: list[Window], continued: frozenset[str] = frozenset()) -> list[dict]:
    """Each stage's figures in the order the stages began: every request of the session and of its subagents in exactly one
    stage, an item-check agent's in its run's round, any other in the stage that had begun last when it was made.
    ``continued`` names the items an earlier session began: their rounds here are not the item's first."""
    rounds = check_rounds(session)
    marks: list[tuple[datetime, int, str]] = []  # a stage's start, a tie's order (an end before a start), its name
    begun: set[str] = set()
    for n, window in enumerate(windows):
        marks.append((window.start, 1, f"{window.item}: {'build, taken up again' if window.item in begun else 'build'}"))
        begun.add(window.item)
        if window.end is not None:
            marks.append((window.end, 0, "the hand-off" if n == len(windows) - 1 else f"between {window.item} and {windows[n + 1].item}"))
    named: dict[str, str] = {}
    count: Counter[str] = Counter()  # this session's rounds of each item
    for run, item, start, end in rounds:
        count[item] += 1
        number = f"{count[item]}{' of this session' if item in continued else ''}"
        named[run] = f"{item}: item-check round {number} ({run})"
        marks += [(start, 2, named[run]), (end, 3, f"{item}: after round {number} (fixes)")]
    last = last_request([r for r in session["requests"] if not r["sub"]])
    if windows and last and (windows[-1].end is None or windows[-1].end > last):  # open when the session ended, whoever passed it later
        began = hand_off_began(session["path"], max([windows[-1].start, *(end for *_, end in rounds)]))
        if began is not None:
            marks.append((began, 4, "the hand-off"))
    marks.sort()
    out: dict[str, dict] = {}
    for name in ["setup", *(name for _, _, name in marks)]:
        out.setdefault(name, {"stage": name, "requests": 0, "own": 0, "sub": 0, "reread": 0, "fresh": 0, "output": 0, "context": 0})
    for request in sorted(session["requests"], key=lambda r: r["at"]):
        at = _utc(request["at"]) if request["at"] else None
        name = named.get(request["run"]) or next((name for start, _, name in reversed(marks) if at is not None and start <= at), "setup")
        row = out[name]
        row["requests"] += 1
        row["sub" if request["sub"] else "own"] += 1
        for key in ("reread", "fresh", "output"):
            row[key] += request[key]
        if not request["sub"]:
            row["context"] = request["context"]  # the session's own last request of the stage: its context at the stage's end
    return [row for row in out.values() if row["requests"]]


def stage_table(session: dict, rows: list[dict], window: int = CONTEXT_WINDOW) -> tuple[list[str], str | None]:
    """The "Usage by stage" table as markdown, and why its rows do not add up to the usage line's figures, or None."""
    line = {"requests": 0, "reread": 0, "fresh": 0, "output": 0}
    for _, row in [*groups([r for r in session["requests"] if not r["sub"]]), *groups([r for r in session["requests"] if r["sub"]])]:
        for key in line:
            line[key] += row[key]
    total = {key: sum(row[key] for row in rows) for key in line}
    lines = ["| Stage | Requests (the session's, its agents') | Cached re-reads | New input | Output | Context at its end |", "|---|---|---|---|---|---|"]
    for row in rows:
        context = f"{100 * row['context'] / window:.0f} %" if row["own"] else "-"
        lines.append(f"| {row['stage']} | {row['requests']} ({row['own']}, {row['sub']}) | {row['reread']} | {row['fresh']} | {row['output']} | {context} |")
    own = sum(row["own"] for row in rows)
    lines.append(f"| all stages | {total['requests']} ({own}, {total['requests'] - own}) | {total['reread']} | {total['fresh']} | {total['output']} | |")
    wrong = [f"{key} {total[key]} against {line[key]}" for key in line if total[key] != line[key]]
    return lines, f"the stages do not add up to the session's usage line: {', '.join(wrong)}" if wrong else None


# ---------------------------------------------------------------------------- the waits (item M-R34 (8))
_GATE_RUN = re.compile(r"python\S*(?:\s+-\S+)*\s+\S*tools[/\\](?:gate\.py\s+(?:quick|full|screen|setup)|base_judge\.py\s+gate\s+(?:quick|full))\b")
_RUN_WATCH = re.compile(r"\bgh\s+run\s+watch\b")
_IN_BACKGROUND = re.compile(r"running in background with ID: \w+")
_NOTICE = re.compile(r"<tool-use-id>([^<\s]+)</tool-use-id>")


def notice_of(entry: dict) -> str:
    """A task notification's own text where the line is one, else "": Claude Code queues it (``queue-operation``), hands
    it on (an ``attachment``'s prompt) or gives it as a user message; a tool's result that quotes one (a search of the
    transcripts) is none."""
    attachment = entry.get("attachment")
    for text in (entry.get("content") if entry.get("type") == "queue-operation" else None, attachment.get("prompt") if isinstance(attachment, dict) else None, text_of(entry)):
        if isinstance(text, str) and text.lstrip().startswith("<task-notification>"):
            return text
    return ""


class Wait(NamedTuple):
    """One gate or run wait: its kind, its command, its start and its end (None when the transcript holds none)."""

    kind: str  # "gate" or "run"
    command: str
    start: datetime
    end: datetime | None
    background: bool


def waits_of(path: Path) -> list[Wait]:
    """Each gate wait and run wait of a session's own transcript, in the order they began."""
    began: dict[str, tuple[str, str, datetime]] = {}  # a tool use's id: its kind, its command, its request's time
    background: set[str] = set()
    ended: dict[str, datetime] = {}
    for entry in entries(path):
        at = _utc(entry.get("timestamp") or "")
        if at is None or entry.get("isSidechain"):
            continue
        content = message_of(entry).get("content")
        parts = [part for part in content if isinstance(part, dict)] if isinstance(content, list) else []
        if entry.get("type") == "assistant":
            for part in parts:
                command = str((part.get("input") or {}).get("command", "")) if isinstance(part.get("input"), dict) else ""
                kind = "gate" if _GATE_RUN.search(command) else "run" if _RUN_WATCH.search(command) else ""
                if part.get("type") == "tool_use" and kind and part.get("id"):
                    began[str(part["id"])] = (kind, command, at)
            continue
        for part in parts:  # a command's result: its end, or word that it went to the background
            use = str(part.get("tool_use_id", ""))
            if part.get("type") == "tool_result" and use in began:
                if _IN_BACKGROUND.search(json.dumps(part.get("content"))):
                    background.add(use)
                else:
                    ended[use] = min(at, ended.get(use, at))
        for use in _NOTICE.findall(notice_of(entry)):  # a background command's end, as its task notification names it
            if use in background:
                ended[use] = min(at, ended.get(use, at))
    return sorted((Wait(kind, command, start, ended.get(use), use in background) for use, (kind, command, start) in began.items()), key=lambda w: w.start)


def _spent(requests: list[dict]) -> str:
    """Requests' figures in words: how many (the session's, its subagents'), tokens in, cached re-reads, new input, output."""
    own = sum(1 for r in requests if not r["sub"])
    return (
        f"{len(requests)} request{'' if len(requests) == 1 else 's'} ({own} the session's, {len(requests) - own} its subagents'), "
        f"tokens in {sum(r['context'] for r in requests)}, cached re-reads {sum(r['reread'] for r in requests)}, "
        f"new input {sum(r['fresh'] for r in requests)}, output {sum(r['output'] for r in requests)}"
    )


def wait_lines(session: dict) -> list[str]:
    """One line for each wait of the session, with the requests made while it lasted and their tokens, then their sum
    (a request inside two waits that overlap counted once)."""
    read = last_request(session["requests"])
    timed = [(at, n) for n, at in enumerate(_utc(r["at"]) if r["at"] else None for r in session["requests"]) if at is not None]
    lines, inside, number = [], set(), {"gate": 0, "run": 0}
    for wait in waits_of(session["path"]):
        number[wait.kind] += 1
        end = wait.end or max(read or wait.start, wait.start)
        # the requests after the one that started it, up to its end; an open wait holds the last request read
        mine = [n for at, n in timed if wait.start < at < end or (wait.end is None and wait.start < at == end)]
        inside.update(mine)
        until = f"{wait.end:%H:%M}Z" if wait.end else f"{end:%H:%M}Z, still going at the last request read"
        lines.append(
            f"{wait.kind} wait {number[wait.kind]} ({'background' if wait.background else 'foreground'}), {wait.start:%Y-%m-%d %H:%M}Z to {until} "
            f"({(end - wait.start).total_seconds() / 60:.1f} min): {_spent([session['requests'][n] for n in mine])}: {' '.join(wait.command.split())[:120]}"
        )
    lines.append(f"{number['gate']} gate wait(s) and {number['run']} run wait(s): {_spent([session['requests'][n] for n in sorted(inside)])}")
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
    parser.add_argument("--item", default="", help="with --by-item: this item's row alone, its windows since its last earlier pass")
    parser.add_argument("--stages", action="store_true", help="with --session: the 'Usage by stage' table of decision 579")
    parser.add_argument("--window", type=int, default=CONTEXT_WINDOW, help="with --stages: the session's context window in tokens")
    parser.add_argument("--log", default="", help="the progress log the items' windows are read from (default: docs/progress/log.md)")
    parser.add_argument("--name", default="", help="with --by-item or --stages: the session's name in the log, where its title and first message do not say it")
    parser.add_argument("--workflow", default="", help="a workflow run's id: each agent's tokens and wall time")
    parser.add_argument("--waits", action="store_true", help="with --session: each gate wait and run wait, with the requests and tokens spent during it")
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
        if args.waits:
            print("\n".join(wait_lines(sessions[0])))
        if args.by_item or args.stages:
            log = Path(args.log) if args.log else repo / "docs" / "progress" / "log.md"
            name = args.name or name_in(sessions[0]["title"]) or name_in(sessions[0]["said"]) or args.session
            try:
                log_text = log.read_text(encoding="utf-8")
                windows = item_windows(log_text, name)
            except OSError as exc:
                print(f"{log} cannot be read ({exc}): no item's window.", file=sys.stderr)
                return 1
            if args.by_item:
                if args.item:
                    windows = last_stretch(windows, args.item)
                shown = [text for text in item_lines(sessions[0], windows) if not args.item or text.startswith(f"{args.item}:")]
                others = [s for s in stretch_sessions(log_text, name, args.item) if s != name] if args.item else []
                if others:  # never left out without a word: the item's row is this session's part of it
                    shown = [f"{text}; not counted here: the part of session {', '.join(others)}" for text in shown]
                print("\n".join(shown) or f"session {name} started no item {args.item + ' ' if args.item else ''}in {log}")
            if args.stages:
                continued = frozenset(w.item for w in windows if stretch_sessions(log_text, name, w.item)[0] != name)
                table, wrong = stage_table(sessions[0], stage_rows(sessions[0], windows, continued), args.window)
                print("\n".join(table))
                if wrong:
                    print(f"{wrong}.", file=sys.stderr)
                    return 1
                read = last_request(sessions[0]["requests"])  # a table printed while the session runs holds nothing after it
                print(
                    f"Read up to the request of {f'{read:%Y-%m-%d %H:%M}Z' if read else 'none'}; the stages add up to the session's usage line "
                    f"(python tools/usage_report.py --session {args.session} --stages --name {name})."
                )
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
