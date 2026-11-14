"""The count of an Actions run split in jobs (chunk 6 item B3; Phase 2.5 item M-Q): each job's pytest summary line
from the run's log, their sum and the run's artifacts. Since M-Q the ui job is three shards, so a closing run's line
reads "N passed (headless A in X s, ui B: shard 1 B1 in Y1 s, shard 2 B2 in Y2 s, shard 3 B3 in Y3 s)"; a run of
before M-Q reads "N passed (headless A in X s, ui B in Y s)".

    python tools/run_count.py <run id>

It reads ``gh run view <id> --log``, the run's jobs and its artifacts through ``gh``. The jobs are printed in one
fixed order whatever the log's (the headless job, then the ui job or its shards by number, then any other), since
the log lists them in the order they finished and ``tools/verify_report.py`` reads "headless ..., ui ...". A shard
that ran and left no summary line (cut off, crashed) is named and the tool exits 1 with the other jobs' lines and no
sum, since a sum would be short. A run of the
one-job workflow (before B3) has one line, named ``test``; it is counted the same way, and so is a push whose ui job
was skipped by decision 153 (the job named on a line of its own). ``tools/verify_report.py`` uses ``count_lines``
and ``shard_of``.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from typing import NamedTuple

REPOSITORY = "dwaynechristopher73/jjcad"
_SUMMARY = re.compile(r"=+ (?P<body>[^=]*?\b(?P<passed>\d+) passed[^=]*?) in (?P<seconds>[\d.]+)s(?: \([\d:]+\))? =+")
_SHARD = re.compile(r"^ui \((\d+)\)$")  # a matrix leg's job name, as GitHub writes it


class JobCount(NamedTuple):
    job: str
    passed: int
    seconds: float
    failed: int
    line: str


def shard_of(job: str) -> int | None:
    """The shard number of a ui matrix leg (``ui (2)`` gives 2), None for any other job."""
    match = _SHARD.match(job)
    return int(match.group(1)) if match else None


def job_order(job: str) -> tuple[int, int]:
    """The fixed order: the headless job, the ui job or its shards by number, then any other job as the log has it."""
    if job == "headless":
        return (0, 0)
    if job == "ui":
        return (1, 0)
    shard = shard_of(job)
    return (1, shard) if shard is not None else (2, 0)


def count_lines(log: str) -> list[JobCount]:
    """Every pytest summary line of a run's log, one per job, in the fixed order of ``job_order`` whatever the log's
    (the log lists the jobs as they finished: two of three closing runs before M-Q read "ui ..., headless ...")."""
    found = []
    for line in log.splitlines():
        match = _SUMMARY.search(line)
        if match:
            failed = re.search(r"(\d+) failed", match.group("body"))
            found.append(JobCount(line.split("\t", 1)[0].strip(), int(match.group("passed")), float(match.group("seconds")), int(failed.group(1)) if failed else 0, match.group(0).strip("= ")))
    return sorted(found, key=lambda c: job_order(c.job))


def describe(counts: list[JobCount]) -> str:
    """``"1543 passed (headless 1142 in 120.5 s, ui 401 in 700.1 s)"``; one job alone reads ``"1536 passed in 1177.64 s"``;
    with ui shards, ``"2787 passed (headless 2052 in 380.86 s, ui 735: shard 1 250 in 610.25 s, shard 2 ...)"``."""
    total = sum(c.passed for c in counts)
    if len(counts) == 1:
        return f"{total} passed in {counts[0].seconds} s"
    shards = [c for c in counts if shard_of(c.job) is not None]
    parts = [f"{c.job} {c.passed} in {c.seconds} s" for c in counts if shard_of(c.job) is None]
    if shards:
        parts.append(f"ui {sum(c.passed for c in shards)}: " + ", ".join(f"shard {shard_of(c.job)} {c.passed} in {c.seconds} s" for c in shards))
    return f"{total} passed (" + ", ".join(parts) + ")"


def ui_total(counts: list[JobCount]) -> str | None:
    """The ui shards' sum on a line of its own (``"ui: 735 passed in 3 shards (250 + 245 + 240)"``); None for a run
    with no shards."""
    shards = [c for c in counts if shard_of(c.job) is not None]
    if not shards:
        return None
    return f"ui: {sum(c.passed for c in shards)} passed in {len(shards)} shards ({' + '.join(str(c.passed) for c in shards)})"


def shards_without_a_line(jobs: list[dict], counts: list[JobCount]) -> list[dict]:
    """The ui shards that ran (not skipped) and left no summary line in the log."""
    counted = {c.job for c in counts}
    return [j for j in jobs if shard_of(j.get("name", "")) is not None and j.get("conclusion") != "skipped" and j.get("name") not in counted]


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
    cut = shards_without_a_line(meta.get("jobs", []), counts)
    for job in cut:
        print(f"{job.get('name')}: no pytest summary line in its log ({job.get('conclusion') or job.get('status') or 'unknown'})")
    for name in skipped:
        print(f"{name}: skipped (decision 153: not a hand-off commit, a red run's fix or a manual run)")
    if not counts:
        print(f"run {run_id}: no pytest summary line in its log")
        return 1
    if cut:
        print(f"run {run_id}: no sum: {', '.join(str(job.get('name')) for job in cut)} left no summary line, so a sum would be short")
    else:
        if ui_total(counts):
            print(ui_total(counts))
        print(describe(counts) + ("" if not any(c.failed for c in counts) else f"; {sum(c.failed for c in counts)} failed"))
    print("artifacts: " + (", ".join(artifacts) or "none"))
    return 1 if cut else 0


if __name__ == "__main__":
    sys.exit(main())
