"""The count of an Actions run split in two jobs (chunk 6 item B3): each job's pytest summary line from the run's
log, their sum and the run's artifacts, so a run line reads "N passed (headless A in X s, ui B in Y s)".

    python tools/run_count.py <run id>

It reads ``gh run view <id> --log``, the run's jobs and its artifacts through ``gh``. A run of the one-job workflow
(before B3) has one line, named ``test``; it is counted the same way, and so is a push whose ui job was skipped by
decision 153 (the job named on a line of its own). ``tools/verify_report.py`` uses ``count_lines``.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from typing import NamedTuple

REPOSITORY = "dwaynechristopher73/jjcad"
_SUMMARY = re.compile(r"=+ (?P<body>[^=]*?\b(?P<passed>\d+) passed[^=]*?) in (?P<seconds>[\d.]+)s(?: \([\d:]+\))? =+")


class JobCount(NamedTuple):
    job: str
    passed: int
    seconds: float
    failed: int
    line: str


def count_lines(log: str) -> list[JobCount]:
    """Every pytest summary line of a run's log, one per job, in the order they appear."""
    found = []
    for line in log.splitlines():
        match = _SUMMARY.search(line)
        if match:
            failed = re.search(r"(\d+) failed", match.group("body"))
            found.append(JobCount(line.split("\t", 1)[0].strip(), int(match.group("passed")), float(match.group("seconds")), int(failed.group(1)) if failed else 0, match.group(0).strip("= ")))
    return found


def describe(counts: list[JobCount]) -> str:
    """``"1543 passed (headless 1142 in 120.5 s, ui 401 in 700.1 s)"``; one job alone reads ``"1536 passed in 1177.64 s"``."""
    total = sum(c.passed for c in counts)
    if len(counts) == 1:
        return f"{total} passed in {counts[0].seconds} s"
    return f"{total} passed (" + ", ".join(f"{c.job} {c.passed} in {c.seconds} s" for c in counts) + ")"


def skipped_jobs(jobs: list[dict]) -> list[str]:
    """The names of the jobs GitHub skipped (``gh run view <id> --json jobs``): the ui job on a push that is not a
    hand-off or a red run's fix (decision 153)."""
    return [j.get("name", "?") for j in jobs if j.get("conclusion") == "skipped"]


def gh(*args: str) -> str:
    return subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1 or not argv[0].isdigit():
        print(__doc__)
        return 2
    run_id = argv[0]
    meta = json.loads(gh("run", "view", run_id, "--json", "jobs,workflowName"))
    if meta.get("workflowName") != "tests":  # decision 235: an upstream-digest run is never a sha's run
        print(f"run {run_id} belongs to the {meta.get('workflowName')} workflow, not tests: it counts no tests and is no sha's run (decision 235)")
        return 1
    counts = count_lines(gh("run", "view", run_id, "--log"))
    artifacts = [a["name"] for a in json.loads(gh("api", f"repos/{REPOSITORY}/actions/runs/{run_id}/artifacts")).get("artifacts", [])]
    skipped = skipped_jobs(meta.get("jobs", []))
    for c in counts:
        print(f"{c.job}: {c.line}")
    for name in skipped:
        print(f"{name}: skipped (decision 153: not a hand-off commit, a red run's fix or a manual run)")
    if not counts:
        print(f"run {run_id}: no pytest summary line in its log")
        return 1
    print(describe(counts) + ("" if not any(c.failed for c in counts) else f"; {sum(c.failed for c in counts)} failed"))
    print("artifacts: " + (", ".join(artifacts) or "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
