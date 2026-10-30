"""The hands-on reports' views section and the combined report of ``--all`` (Phase 2 chunk 6 item T3, D4 and D6).

Each chunk's ``REPORT.md`` keeps its step table and gains a Views section that lists **only the FAIL and NEW-VIEW
images**, under the line "Views: N PASS, F FAIL, W NEW-VIEW"; the PASS images stay on disk unlisted. Beside it,
``summary.json`` gives the chunk's totals, which ``python tools/handson_check.py --all`` gathers into
``handson_out/all/REPORT.md``: one table (chunk; steps PASS, FAIL and NEEDS-HUMAN; views PASS, FAIL and NEW-VIEW; the
report's link) and only the FAIL and NEW-VIEW images. No Qt, no screen: ``tests/unit/test_handson_report.py`` runs it.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

STATES = ("PASS", "FAIL", "NEW-VIEW")
VERDICTS = ("PASS", "FAIL", "NEEDS-HUMAN")


def view_counts(views: list[dict]) -> dict[str, int]:
    counts = Counter(v["state"] for v in views)
    return {s: counts.get(s, 0) for s in STATES}


def _links(name: str, state: str, pending: str) -> str:
    files = ("before", "after", "diff") if state == "FAIL" else ("after",)
    return " ".join(f"[{f}]({pending}/{name}/{f}.png)" for f in files)


def views_section(views: list[dict], pending: str = "../../golden_pending/handson", not_compared: dict | None = None) -> list[str]:
    """The Views section: the totals line, then one line per FAIL or NEW-VIEW view with its reason and images, and the
    views no golden can hold (``not_compared``: view -> why), each named with its reason (T3's first review, finding 12)."""
    counts = view_counts(views)
    lines = ["## Views", "", f"Views: {counts['PASS']} PASS, {counts['FAIL']} FAIL, {counts['NEW-VIEW']} NEW-VIEW", ""]
    if not_compared:
        lines += [f"Not compared with a golden ({len(not_compared)}): " + "; ".join(f"`{name}.png` ({why})" for name, why in not_compared.items()), ""]
    shown = [v for v in views if v["state"] in ("FAIL", "NEW-VIEW")]
    for v in shown:
        lines.append(f"- **{v['state']}** `{v['name']}`: {v.get('reason') or ''} ({_links(v['name'], v['state'], pending)})")
    if not views:
        lines.append("No view was taken.")  # a chunk stopped at its start (T3's second review, finding 9)
    elif not shown:
        lines.append("Every view matches its hands-on golden.")
    return lines


def write_summary(out_dir: Path, chunk: str, verdicts: list[str], views: list[dict], stopped: str = "") -> Path:
    """``summary.json`` beside the chunk's REPORT.md: its step and view totals, the views to look at, and why the run
    stopped early (the input guard or the fail-safe), if it did."""
    steps = Counter(verdicts)
    data = {
        "chunk": chunk,
        "steps": {v: steps.get(v, 0) for v in VERDICTS},
        "views": view_counts(views),
        "shown": [v for v in views if v["state"] in ("FAIL", "NEW-VIEW")],
        "stopped": stopped,
    }
    path = out_dir / "summary.json"
    path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    return path


def _state(summary: dict) -> str:
    """What the chunk's row says beside its name: from an earlier run (``--from``), stopped (the input guard or the
    fail-safe ended the whole run there), or failed (the script raised or wrote no summary)."""
    said = []
    if summary.get("earlier"):
        said.append("from the earlier run")
    if summary.get("stopped"):
        said.append(f"stopped: {summary['stopped']}")
    if summary.get("failed"):
        said.append(f"failed: {summary['failed']}")
    return f" ({'; '.join(said)})" if said else ""


def combined(summaries: list[dict], when: str, notes: list[str] = ()) -> str:
    """``handson_out/all/REPORT.md``: one row per chunk and the totals, then only the FAIL and NEW-VIEW images."""
    lines = ["# Every chunk's hands-on check (--all)", "", f"Run on {when}; each chunk with a fresh app, each writing its own report.", ""]
    lines += [f"- {n}" for n in notes]
    lines += ["", "| Chunk | Steps PASS | FAIL | NEEDS-HUMAN | Views PASS | FAIL | NEW-VIEW | Report |", "|---|---|---|---|---|---|---|---|"]
    total_steps, total_views = Counter(), Counter()
    for s in summaries:
        total_steps.update(s["steps"])
        total_views.update(s["views"])
        stopped = _state(s).replace("|", "/")
        lines.append(
            f"| {s['chunk']}{stopped} | {s['steps']['PASS']} | {s['steps']['FAIL']} | {s['steps']['NEEDS-HUMAN']} | "
            f"{s['views']['PASS']} | {s['views']['FAIL']} | {s['views']['NEW-VIEW']} | [REPORT.md](../{s['chunk']}/REPORT.md) |"
        )
    lines.append(
        f"| **all** | {total_steps['PASS']} | {total_steps['FAIL']} | {total_steps['NEEDS-HUMAN']} | "
        f"{total_views['PASS']} | {total_views['FAIL']} | {total_views['NEW-VIEW']} | |"
    )
    lines += ["", f"Views: {total_views['PASS']} PASS, {total_views['FAIL']} FAIL, {total_views['NEW-VIEW']} NEW-VIEW", ""]
    for s in summaries:
        for v in s["shown"]:
            lines.append(f"- **{v['state']}** `{v['name']}`: {v.get('reason') or ''} ({_links(v['name'], v['state'], '../../golden_pending/handson')})")
    return "\n".join(lines) + "\n"
