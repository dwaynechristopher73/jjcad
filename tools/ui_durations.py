"""The timings file of the hosted ui job's three shards (Phase 2.5 item M-Q, decisions 288 and 289).

    python tools/ui_durations.py <run id>     fetch a manual run's three recorded files, merge them, write the file
    python tools/ui_durations.py --check      how many collected UI tests the file names, and how many it does not

``tests/ui/.test_durations`` holds each UI test's duration in seconds, keyed by its pytest id; pytest-split deals the
tests out to the shards by it (``.github/workflows/tests.yml``). The figures are the runner's (Mesa on a hosted
Windows machine), never this PC's, so the file is made there: a manual run with ``store_durations`` ticked
(``gh workflow run tests.yml --ref <branch> -f store_durations=true``) records each shard's durations and uploads
them as ``ui-durations-1`` to ``-3``, each holding that shard's own tests alone (``--clean-durations``); this tool
downloads the three through ``gh`` (fewer than three is refused), merges them (a test two files name keeps the longer
time) and writes the file, which is then committed. A test the file does not name is dealt out
at the average duration, so a new test needs no edit; ``tests/unit/test_ui_durations.py`` fails once the file names
fewer than nine tenths of the collected tests, which is the time to record it again.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DURATIONS = REPO / "tests" / "ui" / ".test_durations"
ARTIFACT = "ui-durations-"
SHARDS = 3  # the ui job's matrix in .github/workflows/tests.yml
NEEDED = 0.9  # the share of the collected UI tests the file must name


def merge(parts: list[dict[str, float]]) -> dict[str, float]:
    """The shards' recorded durations as one table; an id two shards name keeps the longer time."""
    merged: dict[str, float] = {}
    for part in parts:
        for test, seconds in part.items():
            merged[test] = max(float(seconds), merged.get(test, 0.0))
    return dict(sorted(merged.items()))


def write(durations: dict[str, float], path: Path = DURATIONS) -> None:
    """The file as pytest-split writes it (sorted keys, four spaces), so a later recording shows as a plain diff."""
    path.write_text(json.dumps(durations, sort_keys=True, indent=4) + "\n", encoding="utf-8", newline="\n")


def collected(repo: Path = REPO) -> list[str]:
    """The ids of every UI test pytest collects (``tests/ui/x.py::test_y[case]``), read from a collect-only run. The
    project's ``addopts`` (its ``--basetemp``) is left out, so a run inside another pytest run shares no folder."""
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/ui", "--collect-only", "-q", "-p", "no:cacheprovider", "-o", "addopts="],
        cwd=repo,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    ids = [line.strip() for line in proc.stdout.splitlines() if line.startswith("tests/ui/") and "::" in line]
    if not ids:
        raise RuntimeError(f"pytest collected no UI test (exit {proc.returncode}): {proc.stdout[-400:]} {proc.stderr[-400:]}")
    return ids


def coverage(ids: list[str], durations: dict[str, float]) -> tuple[int, list[str]]:
    """How many of the collected ids the file names, and the ids it does not."""
    missing = [test for test in ids if test not in durations]
    return len(ids) - len(missing), missing


def fetch(run_id: str, into: Path) -> list[dict[str, float]]:
    """A run's ``ui-durations-<n>`` artifacts, downloaded through ``gh`` and read."""
    subprocess.run(["gh", "run", "download", run_id, "--pattern", f"{ARTIFACT}*", "--dir", str(into)], check=True)
    files = sorted(into.glob(f"{ARTIFACT}*/.test_durations"))
    if not files:
        raise RuntimeError(f"run {run_id} has no {ARTIFACT}<n> artifact: was it started with store_durations ticked?")
    if len(files) != SHARDS:
        raise RuntimeError(
            f"run {run_id} has {len(files)} of the {SHARDS} shards' files ({', '.join(f.parent.name for f in files)}): a shard's upload failed, record again"
        )
    return [json.loads(f.read_text(encoding="utf-8")) for f in files]


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--check"]:
        if not DURATIONS.exists():
            print(f"{DURATIONS.relative_to(REPO).as_posix()} does not exist: record it with a manual run (see this tool's first lines)")
            return 1
        ids = collected()
        named, missing = coverage(ids, json.loads(DURATIONS.read_text(encoding="utf-8")))
        print(f"the durations file names {named} of {len(ids)} collected UI tests; {len(missing)} missing (dealt out at the average)")
        return 0 if named >= NEEDED * len(ids) else 1
    if len(argv) != 1 or not argv[0].isdigit():
        print(__doc__)
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        parts = fetch(argv[0], Path(tmp))
    durations = merge(parts)
    write(durations)
    print(
        f"{len(parts)} shard file(s) of run {argv[0]} merged: {len(durations)} tests, {sum(durations.values()):.0f} s in all, written to {DURATIONS.relative_to(REPO).as_posix()}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
