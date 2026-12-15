"""``item-check``'s merge and its record (decision 535, item M-R13): the table, made by this script, not by an agent.

The item routine runs the ``item-check`` workflow (``.claude/workflows/item-check.js``) on Dwayne's opt-in for the
Workflow tool (decision 537): the ``reviewer`` and ``hamilton`` lenses in parallel as typed agents, then one typed
``verifier`` per FAIL, FLAG, blocker or major, at most three, each trying to disprove its finding. The workflow's run
record (``~/.claude/projects/<project>/<session>/subagents/workflows/<run id>/``: ``journal.jsonl`` with each agent's
return value, and each agent's ``agent-<id>.meta.json`` and transcript) is what this script reads:

    python tools/item_check.py record <item> --run <wf_...> --session-effort <the session's effort, as get_session reads it>
    python tools/item_check.py resolve <item> <row> --fixed <sha> | --decided "<the planner chat's decision>"
    python tools/item_check.py show <item>

``record`` merges one table, most severe first, keeping per finding the lens that raised it, its verifier's verdict and
whether that verdict dropped it, and writes it with each lens's state (returned, or "not checked") to
``.gate/review/<item>-check.json``. The rules (decision 535, decision 428's guardrails 2, 4 and 5):

- a lens that returned nothing, for any cause, is "not checked", never PASS, and the item does not pass on it;
- "a verifier never drops a FAIL from the ``hamilton`` lens": its disproof is written under the row and the FAIL stands
  until it is fixed (root cause first, test first) or decided by the planner chat (``resolve``);
- a verifier may drop a ``hamilton`` FLAG or a reviewer blocker or major; each dropped finding is listed with its reason
  for the session to decide in one line (a dropped blocker answered in writing, decision 138);
- the run holds at most ``MAX_AGENTS`` agents (two lenses and three verifiers), or it is refused;
- each agent's effort is read from its record; where the record does not show it, ``item-check`` stands only in a
  session whose own effort is xhigh, and a session at a lower effort keeps the sequential trial (decision 535);
- each agent's tokens are summed from its transcript, one count a request (``usage_report.requests_of``; until item
  M-R27 every transcript line was added, two to five times that), for the report's swarm usage (guardrail 5);
- an agent that ran below the ``effort`` its agent file sets is named in the record and the table, from the as-run
  hook's record (``.gate/as-run.jsonl``), the agent's own transcript and the run record: a note, never a refusal (item
  M-R27 (d)), as a figure that cannot be read is none;
- an item's earlier rounds stay in its record (``rounds``), each with its run, its tokens and its rows as they stood, so
  a later round never replaces an earlier one's figure (item M-R27 (e)).

``tools/items.py pass`` calls ``check``: it refuses an item whose file is missing, names a lens not checked, holds a
``hamilton`` FAIL neither fixed nor decided, or whose newest round holds a reviewer blocker (decision 629 (a)), which a
further round on the fix replaces or the planner chat decides; ``--sequential`` names the sequential trial's two
verdicts instead.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

LENSES = ("reviewer", "hamilton")
VERIFIER = "verifier"
MAX_VERIFIERS = 3
MAX_AGENTS = len(LENSES) + MAX_VERIFIERS  # decision 428's guardrail 2: the script caps its own agent count
ORDER = ("FAIL", "blocker", "major", "FLAG", "minor", "note", "not checked", "PASS")
VERIFIED = ("FAIL", "blocker", "major", "FLAG")
# Decision 535: a verifier may drop a Hamilton FLAG, never a FAIL; a Hamilton row past FLAG (a stray blocker or major)
# is held as a FAIL is. The reviewer's, hamilton's and the verifiers' files run at xhigh (item M-R19: hamilton
# and the verifiers no longer at the session's effort, so a session below xhigh does not lower the check).
HAMILTON_HOLDS = ("FAIL", "blocker", "major")
FILE_EFFORT = {"reviewer": "xhigh", "hamilton": "xhigh", "verifier": "xhigh"}
LEVELS = ("low", "medium", "high", "xhigh", "max")  # Claude Code's effort levels, lowest first
CHECK_DIR = Path(".gate") / "review"
AS_RUN = Path(".gate") / "as-run.jsonl"  # tools/hooks/as_run.py's record
AGENTS = Path(".claude") / "agents"
COUNTED = "once a request"  # how the record's tokens are counted; a record with no such word was counted a line at a time
PROJECTS = Path.home() / ".claude" / "projects"
_VERIFY_LABEL = re.compile(r"^verify (?P<lens>reviewer|hamilton) (?P<index>\d+)\b")


class CheckError(Exception):
    """A run or a record item-check refuses, with the sentence that says why."""


def check_path(repo: Path, item_id: str) -> Path:
    return repo / CHECK_DIR / f"{item_id}-check.json"


def find_run(run_id: str, projects: Path = PROJECTS) -> Path:
    found = sorted(projects.glob(f"*/*/subagents/workflows/{run_id}"))
    if len(found) != 1:
        raise CheckError(
            f"the workflow run {run_id} is {'not' if not found else 'more than once'} under {projects}: give its id as the Workflow tool printed it"
        )
    return found[0]


def requests_in(transcript: Path) -> list[dict]:
    """The requests an agent's transcript records, each once (it is written in several lines, each with the request's
    usage): ``usage_report``'s reading, the one the reports use."""
    import usage_report  # here, not at the top: `items.py pass` loads this module and reads no transcript

    return usage_report.requests_of(transcript, sub=True)


def read_run(run_dir: Path) -> list[dict]:
    """Each agent call the run made, in order: its label, phase, type, model, effort as recorded, result and tokens. A call
    is keyed by the journal's ``key``, so a resumed run that starts a call again counts it once, its last start kept."""
    calls: dict[str, dict] = {}
    try:
        lines = (run_dir / "journal.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise CheckError(f"{run_dir / 'journal.jsonl'} cannot be read ({exc})") from None
    for number, line in enumerate(lines, 1):
        try:
            event = json.loads(line)
        except ValueError:
            raise CheckError(f"{run_dir / 'journal.jsonl'} cannot be read: its line {number} is not whole") from None
        agent_id = event.get("agentId")
        key = event.get("key") or agent_id
        if event.get("type") == "started" and agent_id:
            calls[key] = {"id": agent_id, "label": event.get("label", ""), "phase": event.get("phase", ""), "result": None}
        elif event.get("type") == "result" and key in calls and calls[key]["id"] == agent_id:
            calls[key]["result"] = event.get("result")
    agents = {call["id"]: call for call in calls.values()}
    for agent_id, agent in agents.items():
        try:
            meta = json.loads((run_dir / f"agent-{agent_id}.meta.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            meta = {}
        agent["type"] = meta.get("agentType")
        agent["model"] = meta.get("model")
        agent["effort"] = meta.get("effort")
        requests = requests_in(run_dir / f"agent-{agent_id}.jsonl")
        agent["tokens"] = {"input": sum(r["context"] for r in requests), "output": sum(r["output"] for r in requests)}
        agent["shown"] = [r["effort"] for r in requests]
    return list(agents.values())


def file_effort(repo: Path, kind: str) -> str | None:
    """The ``effort`` the agent's file sets; ``FILE_EFFORT``'s where there is no such file or no level can be read in it."""
    try:
        text = (repo / AGENTS / f"{kind}.md").read_text(encoding="utf-8-sig", errors="replace")  # a byte-order mark read away
    except OSError:
        text = ""
    head = text.split("---", 2)[1] if text.startswith("---") and text.count("---") > 1 else ""
    found = re.search(r"^effort:[ \t]*[\"']?(\w+)", head, re.M)
    return found.group(1) if found and found.group(1) in LEVELS else FILE_EFFORT.get(kind)


def note_efforts(repo: Path, agents: list[dict]) -> None:
    """Write into each agent the effort it ran at and, where that is below its file's or nothing shows it, the note that
    says so (item M-R27 (d)): the as-run hook's lines for the agent, its transcript's requests and the run record's
    ``meta.json``, the lowest of them."""
    lines: dict[str, list[str]] = {}
    try:
        text = (repo / AS_RUN).read_text(encoding="utf-8", errors="replace")
    except OSError:
        text = ""
    for raw in text.splitlines():
        try:
            line = json.loads(raw)
        except ValueError:
            continue
        if isinstance(line, dict) and line.get("event") == "SubagentStop":
            lines.setdefault(str(line.get("agent_id")), []).append(str(line.get("effort")))
    for agent in agents:
        seen = [(LEVELS.index(e), e, "the as-run record") for e in lines.get(agent["id"], []) if e in LEVELS]
        seen += [(LEVELS.index(e), e, "its transcript") for e in agent.get("shown") or [] if e in LEVELS]
        seen += [(LEVELS.index(e), e, "the run record") for e in [agent.get("effort")] if e in LEVELS]
        level, agent["as_run"], source = min(seen, key=lambda s: s[0], default=(None, None, ""))
        want = file_effort(repo, str(agent.get("type")))
        if want not in LEVELS:
            continue
        if level is None:
            agent["effort_note"] = f"{agent['label']}: no record shows the effort it ran at (its file's is {want})"
        elif level < LEVELS.index(want):
            agent["effort_note"] = f"{agent['label']} ran at {agent['as_run']}, below its file's {want} ({source})"


def _lens_state(agent: dict | None) -> tuple[str, list[dict]]:
    if agent is None:
        return "not checked: the run started no agent of this type", []
    result = agent.get("result")
    if not isinstance(result, dict) or not isinstance(result.get("findings"), list):
        return "not checked: the lens returned nothing", []
    return "returned", [f for f in result["findings"] if isinstance(f, dict)]


def merge(item_id: str, agents: list[dict], run_id: str, session_effort: str) -> dict:
    """The merged table and each lens's state, by the rules of decision 535."""
    if len(agents) > MAX_AGENTS:
        raise CheckError(
            f"the run started {len(agents)} agents, past item-check's cap of {MAX_AGENTS} (two lenses and three verifiers, decision 428's guardrail 2)"
        )
    unknown = [a["label"] for a in agents if a.get("type") not in (*LENSES, VERIFIER)]
    if unknown:
        raise CheckError(f"every agent item-check starts is typed reviewer, hamilton or verifier (decision 535): {', '.join(unknown)} is not")
    unshown = [a["label"] for a in agents if not a.get("effort")]
    below = [f"{a['label']} at {a['effort']}" for a in agents if a.get("effort") and a["effort"] != FILE_EFFORT.get(a.get("type"), session_effort)]
    if (unshown or below) and session_effort != "xhigh":
        why = f"does not show the effort of {', '.join(unshown)}" if unshown else f"shows {', '.join(below)}, not its file's effort"
        raise CheckError(
            f"the run record {why}, so item-check stands only in a session at effort xhigh, "
            f"and this session is at {session_effort}: keep the sequential trial (decision 535)"
        )
    lenses: dict[str, dict] = {}
    rows: list[dict] = []
    for lens in LENSES:
        typed = [a for a in agents if a.get("type") == lens]
        if len(typed) > 1:
            raise CheckError(f"the run started {len(typed)} {lens} lenses; item-check starts one")
        agent = typed[0] if typed else None
        state, findings = _lens_state(agent)
        overall = (agent or {}).get("result") or {}
        lenses[lens] = {
            "state": state,
            "model": (agent or {}).get("model"),
            "effort": (agent or {}).get("effort") or (f"the session's, {session_effort}" if agent else None),
            "as_run": (agent or {}).get("as_run"),
            "overall": overall.get("overall") if isinstance(overall, dict) else None,
            "tokens": (agent or {}).get("tokens"),
        }
        if lens == "hamilton" and lenses[lens]["overall"] == "FAIL" and not any(str(f.get("severity")) in HAMILTON_HOLDS for f in findings):
            findings = [*findings, {"severity": "FAIL", "finding": "Mr. Hamilton's overall verdict is FAIL with no FAIL row", "evidence": "the lens's overall", "overall": True}]
        for index, finding in enumerate(findings):
            rows.append(
                {
                    "lens": lens,
                    "index": index,
                    "severity": str(finding.get("severity", "")),
                    "finding": str(finding.get("finding", "")),
                    "evidence": str(finding.get("evidence", "")),
                    "fix": str(finding.get("fix", "")),
                    "verifier": None,
                    "dropped": False,
                    "overall": bool(finding.get("overall")),
                }
            )
    by_key = {(r["lens"], r["index"]): r for r in rows}
    verifiers = [a for a in agents if a.get("type") == VERIFIER]
    if len(verifiers) > MAX_VERIFIERS:
        raise CheckError(f"the run started {len(verifiers)} verifiers, past the cap of {MAX_VERIFIERS} (decision 535)")
    for agent in verifiers:
        label = _VERIFY_LABEL.match(agent.get("label", ""))
        row = by_key.get((label["lens"], int(label["index"]))) if label else None
        if row is None:
            raise CheckError(f"the verifier {agent.get('label')!r} names no finding of the lenses' tables")
        result = agent.get("result") if isinstance(agent.get("result"), dict) else None
        verdict = str((result or {}).get("verdict", "")).lower() or "not checked"
        row["verifier"] = {
            "verdict": verdict,
            "reason": str((result or {}).get("reason", "")),
            "model": agent.get("model"),
            "effort": agent.get("effort") or f"the session's, {session_effort}",
            "as_run": agent.get("as_run"),
            "tokens": agent.get("tokens"),
        }
        if verdict == "dropped":
            if row["lens"] == "hamilton" and row["severity"] in HAMILTON_HOLDS:
                row["disproof"] = row["verifier"]["reason"]  # a verifier drops a Hamilton FLAG alone, never a FAIL (decision 535)
            else:
                row["dropped"] = True
    rows.sort(key=lambda r: (ORDER.index(r["severity"]) if r["severity"] in ORDER else len(ORDER), LENSES.index(r["lens"]), r["index"]))
    for number, row in enumerate(rows, 1):
        row["row"] = number
    return {
        "item": item_id,
        "run": run_id,
        "session_effort": session_effort,
        "agents": len(agents),
        "lenses": lenses,
        "rows": rows,
        "unverified": unverified(rows),
        "tokens": {k: sum((a.get("tokens") or {}).get(k, 0) for a in agents) for k in ("input", "output")},
        "counted": COUNTED,
        "effort_notes": [a["effort_note"] for a in agents if a.get("effort_note")],
        "recorded": datetime.now().isoformat(timespec="seconds"),
    }


def table(check: dict) -> list[str]:
    """The merged table as markdown rows, most severe first, then each dropped finding with its reason."""
    spent = check.get("tokens") or {}  # a record repaired by hand may lack it: a figure, never a refusal
    out = [f"item-check of {check['item']} (run {check['run']}, {check['agents']} agents, tokens in {spent.get('input', '-')}, out {spent.get('output', '-')}):"]
    for lens, state in check["lenses"].items():
        out.append(f"- {lens}: {state['state']}, overall {state['overall'] or '-'}, {state['model'] or '-'} at {state['effort'] or '-'}")
    out += [f"- effort, for the report (a note, not a refusal, decision 535): {note}" for note in check.get("effort_notes") or []]
    if check.get("rounds"):
        for number, r in enumerate([*check["rounds"], check], 1):
            counted = "" if r.get("counted") == COUNTED else " (counted a transcript line at a time, before item M-R27: more than the requests')"
            spent = r.get("tokens") or {}
            figures = f"in {spent.get('input')}, out {spent.get('output')}{counted}" if spent else "not recorded"
            out.append(f"- round {number} (run {r.get('run')}): {r.get('agents')} agents, tokens {figures}")
    out.append("| # | Lens | Severity | Finding | Verifier | Dropped |")
    out.append("|---|---|---|---|---|---|")
    for r in check["rows"]:
        v = r["verifier"]
        out.append(
            f"| {r['row']} | {r['lens']} | {r['severity']}{' (carried from ' + r['carried_from'] + ')' if r.get('carried_from') else ''} | "
            f"{' '.join(r['finding'].split())[:160]} | {v['verdict'] + ' (' + str(v['model']) + ' at ' + str(v['effort']) + ')' if v else '-'} | "
            f"{'yes' if r['dropped'] else 'no'} |"
        )
        if r.get("disproof"):
            out.append(f"|   | | | the verifier's disproof (the FAIL stands, decision 535): {' '.join(r['disproof'].split())[:300]} | | |")
    for r in check["rows"]:
        if r["dropped"]:
            out.append(f"- dropped, row {r['row']} ({r['lens']} {r['severity']}): {' '.join(r['verifier']['reason'].split())[:300]}")
    return out


def write(repo: Path, check: dict) -> Path:
    """Write the record whole or not at all: a temporary file beside it, then a replace (an interrupted write leaves the
    old record, never a cut one)."""
    path = check_path(repo, check["item"])
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_text(json.dumps(check, indent=1), encoding="utf-8")
    os.replace(part, path)
    return path


def open_holds(record: dict | None) -> list[dict]:
    """The record's Hamilton rows a pass cannot go past: a FAIL (or a row past FLAG) neither fixed nor decided."""
    return [r for r in (record or {}).get("rows", []) if r.get("lens") == "hamilton" and r.get("severity") in HAMILTON_HOLDS and not r.get("resolution")]


def open_blockers(record: dict | None) -> list[dict]:
    """Decision 629 (a): the newest round's reviewer blockers a pass cannot go past. A further round on the fix replaces
    the record's rows (decision 323; a reviewer's row is never carried forward), so a blocker its round raised stands
    until a round finds none, or until the planner chat's numbered decision (``resolve --decided``); a fix commit alone
    (``--fixed``) does not end it, and neither does a verifier's drop (decision 629 (a) names no third way; Mr. Hamilton's
    FLAG on M-R35): the dropped blocker is answered in writing (decision 138) and decided by the planner chat."""
    return [
        r
        for r in (record or {}).get("rows", [])
        if r.get("lens") == "reviewer" and r.get("severity") == "blocker" and not (r.get("resolution") or {}).get("decided")
    ]


ROUND_KEYS = ("run", "head", "recorded", "agents", "tokens", "counted", "rows")  # what a record keeps of an earlier round


def record_run(repo: Path, record: dict) -> dict:
    """Write a run's record, carrying forward every open Hamilton FAIL of the item's earlier record: decision 323's
    further round runs on the fix alone and cannot see it, and only a fix or a decision ends it (decision 535). The
    earlier rounds stay in it, each with its tokens beside its rows as they stood (item M-R27 (e)); a run recorded again
    is no new round."""
    earlier = load(repo, record["item"]) or {}
    rounds = [r for r in earlier.get("rounds") or [] if r.get("run") != record["run"]]
    if earlier and earlier.get("run") != record["run"]:
        rounds.append({key: earlier.get(key) for key in ROUND_KEYS})
    if rounds:
        record["rounds"] = rounds
    # a run recorded again carries nothing of its own (its rows are there already), only what it carried before
    carried = [
        {**row, "carried_from": row.get("carried_from") or earlier.get("run")}
        for row in open_holds(earlier)
        if (row.get("carried_from") or earlier.get("run")) != record["run"]
    ]
    if carried:
        record["rows"] = [*carried, *record["rows"]]
        for number, row in enumerate(record["rows"], 1):
            row["row"] = number
        record["unverified"] = unverified(record["rows"])
    write(repo, record)
    return record


def unverified(rows: list[dict]) -> list[int]:
    """The rows a verifier would have been asked about but was not: past the cap, carried or never asked."""
    return [r["row"] for r in rows if r["severity"] in VERIFIED and r["verifier"] is None and not r.get("overall") and not r.get("carried_from")]


def load(repo: Path, item_id: str) -> dict | None:
    """The item's record, or None when it has none; a record that is there but cannot be read raises, never reads as
    none, so an open FAIL in it is not lost (Mr. Hamilton's row 2 on M-R13)."""
    path = check_path(repo, item_id)
    if not path.exists():
        return None
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise CheckError(f"{item_id}'s item-check record ({path.name}) cannot be read ({exc}): repair it by hand, or move it aside and run item-check again; the pass waits, so an open FAIL in it is not lost") from None
    if not isinstance(record, dict):
        raise CheckError(f"{item_id}'s item-check record ({path.name}) cannot be read: it holds no record")
    return record


def resolve(repo: Path, item_id: str, row: int, fixed: str | None = None, decided: str | None = None) -> dict:
    if bool(fixed) == bool(decided):
        raise CheckError("a row is resolved by its fix commit (--fixed) or by the planner chat's decision (--decided), one of the two")
    if decided:
        named = re.search(r"\bdecision (\d+)\b", decided)
        if not named:
            raise CheckError(f"--decided names its decision by number ('decision N', invariant 11): {decided[:80]!r} does not")
        numbered = {m.group(1) for f in (repo / "docs" / "status").glob("*-decisions.md") for m in re.finditer(r"^(\d+)\. ", f.read_text(encoding="utf-8"), re.M)}
        if named.group(1) not in numbered:
            raise CheckError(f"there is no decision {named.group(1)} on record in docs/status: the planner chat's decision is recorded first")
    check = load(repo, item_id)
    if check is None:
        raise CheckError(f"{item_id} has no item-check record to resolve")
    match = [r for r in check["rows"] if r["row"] == row]
    if not match:
        raise CheckError(f"{item_id}'s item-check record has no row {row}")
    if fixed and match[0] in open_blockers(check):
        raise CheckError(
            f"row {row} is the reviewer's blocker: its fix is reviewed by a further item-check round, whose record replaces the "
            "row (decision 323), or the planner chat decides it (--decided); a fix commit alone does not end it (decision 629 (a))"
        )
    match[0]["resolution"] = {"fixed": fixed} if fixed else {"decided": decided}
    write(repo, check)
    return check


def check(repo: Path, item_id: str) -> str | None:
    """Why ``items.py pass`` refuses the item on its item-check record, or None when the record lets it pass."""
    try:
        record = load(repo, item_id)
    except CheckError as exc:
        return str(exc)
    if record is None or record.get("item") != item_id:
        return (
            f"{item_id} has no item-check record ({check_path(repo, item_id).relative_to(repo).as_posix()}): run item-check, "
            "or name the sequential trial's two verdicts with --sequential (decision 535)"
        )
    for lens in LENSES:
        state = (record.get("lenses") or {}).get(lens, {}).get("state", "not checked: missing")
        if state != "returned":
            return (
                f"{item_id}'s {lens} lens was {state}: a lens that returns nothing is never PASS, and the item does not pass on it (decision 428's guardrail 4)"
            )
    return hold_sentence(item_id, record)


def hold_sentence(item_id: str, record: dict | None) -> str | None:
    """The refusal for a record's open Hamilton FAIL, or for its newest round's reviewer blocker (decision 629 (a)), or
    None; read by the sequential trial too (decision 535), so a later sequential trial never passes either."""
    for row in open_holds(record):
        return (
            f"{item_id} holds Mr. Hamilton's FAIL (row {row.get('row')}: {' '.join(str(row.get('finding', '')).split())[:120]}) neither fixed "
            "nor decided: fix it root cause first and test first, then item_check.py resolve --fixed, or stop the item for the planner "
            "chat's decision (invariant 11)"
        )
    for row in open_blockers(record):
        return (
            f"{item_id}'s newest item-check round (run {(record or {}).get('run')}) holds the reviewer's blocker (row {row.get('row')}: "
            f"{' '.join(str(row.get('finding', '')).split())[:120]}): fix it test first, then run a further round on the fix, whose "
            "record replaces the round's rows (decision 323), or stop the item for the planner chat's decision, item_check.py resolve "
            "--decided (decision 629 (a))"
        )
    return None


def main(argv: list[str] | None = None, repo: Path | None = None) -> int:
    parser = argparse.ArgumentParser(prog="item_check.py", description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("record")
    p.add_argument("item")
    p.add_argument("--run", required=True, help="the workflow run's id (wf_...)")
    p.add_argument("--session-effort", required=True, help="the session's effort as get_session reads it")
    p.add_argument("--projects", type=Path, default=PROJECTS)
    p = sub.add_parser("resolve")
    p.add_argument("item")
    p.add_argument("row", type=int)
    p.add_argument("--fixed")
    p.add_argument("--decided")
    p = sub.add_parser("show")
    p.add_argument("item")
    args = parser.parse_args(argv)
    repo = repo or Path(__file__).resolve().parents[1]
    try:  # the agents' words reach a cp1252 pipe here: a character it lacks prints as "?", never raises (row 3)
        sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    except AttributeError:
        pass
    try:
        if args.command == "record":
            agents = read_run(find_run(args.run, args.projects))
            note_efforts(repo, agents)
            record = merge(args.item, agents, args.run, args.session_effort)
            head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True)
            record["head"] = head.stdout.strip() if head.returncode == 0 else None  # the commit the lenses read
            record_run(repo, record)
            print(f"written: {check_path(repo, args.item).relative_to(repo).as_posix()}")
        elif args.command == "resolve":
            if args.fixed and subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"{args.fixed}^{{commit}}"], cwd=repo, capture_output=True).returncode:
                raise CheckError(f"{args.fixed} is not a commit here: --fixed names the fix's commit")
            record = resolve(repo, args.item, args.row, args.fixed, args.decided)
        else:
            record = load(repo, args.item)
            if record is None:
                raise CheckError(f"{args.item} has no item-check record")
    except CheckError as exc:
        print(f"item_check: {exc}.", file=sys.stderr)
        return 2
    print("\n".join(table(record)))
    why = check(repo, args.item)
    print(f"items.py pass: {why or 'the record lets the item pass'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
