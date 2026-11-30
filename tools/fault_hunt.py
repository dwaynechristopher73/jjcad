"""``fault-hunt``'s merge and its record (decisions 336, 427 (c), 535 and 540; item M-R14), made by this script.

When a fault survives one root-cause pass, the session runs the ``fault-hunt`` workflow (``.claude/workflows/fault-hunt.js``)
on Dwayne's opt-in for the Workflow tool (decision 537): three typed ``investigator`` agents
(``.claude/agents/investigator.md``, read-only, on ``claude-fable-5-2`` where the agent file can name it, decision 540
(a)), each owning one named cause and trying to disprove the other two, each answering in 15 lines or fewer
(decision 336). This script reads the run's record and writes ``.gate/review/fault-<name>.json``:

    python tools/fault_hunt.py record <name> --run <wf_...>

- an investigator that returned nothing, for any cause, is "not checked", never a verdict (decision 428's guardrail 4);
- the run holds at most three investigators, each typed ``investigator``, or it is refused;
- each investigator's model is read from the run record; one not on ``claude-fable-5-2`` is named, and decision 540 (b)
  applies (the session hands off at the item's last commit for route F);
- an answer over 15 lines is named;
- the merged verdict names each cause its owner says holds and no other investigator disproved; none such, or every
  owner "not settled", and the fault survives ``fault-hunt``: the session stops at that item's last commit and hands off
  with the fault named, for a Hamilton helper's root cause (decision 535).

The session decides and fixes, test first.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import item_check  # noqa: E402  (the run record's reader)

INVESTIGATOR = "investigator"
MAX_INVESTIGATORS = 3
MAX_LINES = 15
MODEL = "claude-fable-5-2"  # decision 540 (a)


class HuntError(Exception):
    """A run fault-hunt refuses, with the sentence that says why."""


def merge(name: str, agents: list[dict], run_id: str) -> dict:
    if len(agents) > MAX_INVESTIGATORS:
        raise HuntError(f"the run started {len(agents)} agents, past fault-hunt's cap of {MAX_INVESTIGATORS} (decision 336)")
    untyped = [a["label"] for a in agents if a.get("type") != INVESTIGATOR]
    if untyped:
        raise HuntError(f"every agent fault-hunt starts is typed investigator (decision 535): {', '.join(untyped)} is not")
    by_cause: dict[int, dict] = {}
    for agent in agents:
        label = str(agent.get("label", ""))
        if not label.startswith("investigate ") or not label.split()[-1].isdigit():
            raise HuntError(f"the investigator {label!r} names no cause")
        if not 1 <= int(label.split()[-1]) <= MAX_INVESTIGATORS:
            raise HuntError(f"the investigator {label!r} names cause {label.split()[-1]}, outside 1 to {MAX_INVESTIGATORS}")
        if int(label.split()[-1]) in by_cause:
            raise HuntError(f"two investigators own cause {label.split()[-1]} twice over; each owns one cause (decision 336)")
        by_cause[int(label.split()[-1])] = agent
    causes = []
    for number in range(1, MAX_INVESTIGATORS + 1):
        agent = by_cause.get(number)
        result = (agent or {}).get("result")
        returned = isinstance(result, dict) and result.get("own") in ("holds", "disproved", "not settled")
        lines = str((result or {}).get("lines", "")).strip().splitlines() if returned else []
        causes.append(
            {
                "cause": number,
                "state": "returned" if returned else ("not checked: the investigator returned nothing" if agent else "not checked: no investigator ran"),
                "own": result.get("own") if returned else None,
                "others": [o for o in (result.get("others") or []) if isinstance(o, dict) and str(o.get("cause", "")).isdigit()] if returned else [],
                "lines": lines,
                "over_lines": len(lines) > MAX_LINES,
                "model": (agent or {}).get("model"),
                "off_model": bool(agent) and (agent or {}).get("model") != MODEL,
                "tokens": (agent or {}).get("tokens"),
            }
        )
    disproved = {int(o.get("cause", 0)) for c in causes for o in c["others"] if o.get("verdict") == "disproved"}
    # decision 540 (b): an investigator off Fable 5.2 stops the session for route F, whatever it found; a run where none
    # returned did not hunt the fault, so it is run again rather than sent on as a fault that survived (S242)
    if any(c["off_model"] for c in causes):
        stop = "decision 540 (b)"
    elif not any(c["state"] == "returned" for c in causes):
        stop = "not run"
    else:
        stop = None
    named = [] if stop else [c["cause"] for c in causes if c["own"] == "holds" and c["cause"] not in disproved]
    return {
        "fault": name,
        "run": run_id,
        "causes": causes,
        "named": named,
        "stop": stop,
        "unchecked": [c["cause"] for c in causes if c["state"] != "returned"],
        "survives": not named and not stop,
        "tokens": {k: sum((c["tokens"] or {}).get(k, 0) for c in causes) for k in ("input", "output")},
    }


def table(record: dict) -> list[str]:
    out = [f"fault-hunt of {record['fault']} (run {record['run']}, tokens in {record['tokens']['input']}, out {record['tokens']['output']}):"]
    for c in record["causes"]:
        others = ", ".join(f"cause {o.get('cause')} {o.get('verdict')}" for o in c["others"]) or "-"
        flags = (" (over 15 lines)" if c["over_lines"] else "") + (f" (on {c['model']}, not {MODEL}: decision 540 (b))" if c["off_model"] else "")
        out.append(f"- cause {c['cause']}: {c['state']}, own {c['own'] or '-'}; of the others: {others}; {c['model'] or '-'}{flags}")
    unchecked = f" (cause {', '.join(map(str, record['unchecked']))} not checked)" if record.get("unchecked") else ""
    if record.get("stop") == "decision 540 (b)":
        out.append(
            f"verdict: the investigators did not run on {MODEL}: decision 540 (b): stop at the item's last commit and hand off with the stuck "
            "point named, for route F; no cause is taken from this run"
        )
    elif record.get("stop") == "not run":
        out.append("verdict: fault-hunt did not run (no investigator returned): run it again before the fault goes anywhere")
    elif record["survives"]:
        out.append(
            "verdict: no cause holds undisproved; the fault survives fault-hunt: stop at the item's last commit and hand off with it named (decision 535)"
            + unchecked
        )
    else:
        out.append(f"verdict: cause {', '.join(map(str, record['named']))} holds, undisproved{unchecked}")
    return out


def main(argv: list[str] | None = None, repo: Path | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fault_hunt.py", description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("record")
    p.add_argument("name", help="the fault's short name, such as run-1152")
    p.add_argument("--run", required=True)
    p.add_argument("--projects", type=Path, default=item_check.PROJECTS)
    args = parser.parse_args(argv)
    repo = repo or Path(__file__).resolve().parents[1]
    try:
        sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    except AttributeError:
        pass
    try:
        if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*", args.name) or ".." in args.name:
            raise HuntError(f"the fault's name {args.name!r} is letters, digits, '.', '_' and '-' alone: its record stays in .gate/review")
        record = merge(args.name, item_check.read_run(item_check.find_run(args.run, args.projects)), args.run)
    except (HuntError, item_check.CheckError) as exc:
        print(f"fault_hunt: {exc}.", file=sys.stderr)
        return 2
    # each run keeps its own record, written whole or not at all: a later run never overwrites a survival or a route F stop
    # (Mr. Hamilton's row 2 on M-R14, S243; invariant 5: a rerun is not evidence)
    path = repo / item_check.CHECK_DIR / f"fault-{args.name}-{args.run}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_text(json.dumps(record, indent=1), encoding="utf-8")
    os.replace(part, path)
    print(f"written: {path.relative_to(repo).as_posix()}")
    print("\n".join(table(record)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
