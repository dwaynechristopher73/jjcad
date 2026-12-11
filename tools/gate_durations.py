"""Where the gate's time goes: every test's set-up, call and teardown seconds (item M-R8, decision 326).

As a pytest plugin (``-p tools.gate_durations``, on for every ``gate.py`` level that runs tests), it keeps each test's three
phases as pytest times them (the same figures as pytest's own ``--durations`` report, which the gate also asks for, its 20
slowest printed with the run) and writes them to the file ``JJCAD_GATE_DURATIONS`` names: ``gate.py`` gives each run its own
``.gate/durations/<level>-<time>.json``. With no path given it writes nothing, so a pytest run inside a test that inherits
the variable without the plugin, or a plain ``pytest``, is untouched. In a run across pytest-xdist's workers (item M-R25)
the main process, which hears every worker's reports, writes the one file; a worker writes none.

As a command it reads such a record, or pytest's ``--durations`` lines in a log (a hosted job's, behind the runner's time
stamps), and prints the slowest tests with their phases and the slowest files with their sums:

    python tools/gate_durations.py .gate/durations/full-20261116-200000.json [--top 20]
    python tools/gate_durations.py --log run-897-ui-1.log [--top 20]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import NamedTuple

ENV_VAR = "JJCAD_GATE_DURATIONS"
PHASES = ("setup", "call", "teardown")
_TIMES: dict[str, dict[str, float]] = {}
# pytest's --durations line, behind whatever a log puts first: "29.20s call     tests/ui/x.py::test_y[a b]".
_LINE = re.compile(r"(?:^|\s)(?P<seconds>\d+(?:\.\d+)?)s (?P<when>setup|call|teardown)\s+(?P<test>\S.*?)\s*$")


# ---------------------------------------------------------------------------- the plugin
def pytest_runtest_logreport(report) -> None:
    _TIMES.setdefault(report.nodeid, {})[report.when] = round(float(report.duration), 3)


def pytest_sessionfinish(session, exitstatus) -> None:
    path = os.environ.get(ENV_VAR)
    if not path or hasattr(getattr(session, "config", None), "workerinput"):  # a worker's share: the main process writes them all
        return
    record = {
        "date": datetime.now().isoformat(timespec="seconds"),
        "count": len(_TIMES),
        "seconds": round(sum(sum(phases.values()) for phases in _TIMES.values()), 2),
        "tests": _TIMES,
    }
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(".tmp")
    temp.write_text(json.dumps(record, indent=0), encoding="utf-8")
    os.replace(temp, target)


# ---------------------------------------------------------------------------- the report
class Row(NamedTuple):
    test: str
    total: float
    setup: float
    call: float
    teardown: float


class FileRow(NamedTuple):
    file: str
    count: int
    total: float
    setup: float
    call: float
    teardown: float


def _row(test: str, phases: dict) -> Row:
    setup, call, teardown = (round(float(phases.get(p, 0.0)), 3) for p in PHASES)
    return Row(test, round(setup + call + teardown, 3), setup, call, teardown)


def slowest(record: dict, top: int = 20) -> list[Row]:
    """The ``top`` tests by their three phases' sum, slowest first."""
    rows = [_row(test, phases) for test, phases in record["tests"].items()]
    return sorted(rows, key=lambda r: (-r.total, r.test))[:top]


def by_file(record: dict) -> list[FileRow]:
    """Every test file by its tests' sum, slowest first: where a shared set-up would pay."""
    sums: dict[str, list[float]] = {}
    for test, phases in record["tests"].items():
        row = _row(test, phases)
        acc = sums.setdefault(test.split("::", 1)[0], [0, 0.0, 0.0, 0.0, 0.0])
        acc[0] += 1
        for i, value in enumerate((row.total, row.setup, row.call, row.teardown), start=1):
            acc[i] += value
    rows = [FileRow(f, int(a[0]), *(round(v, 3) for v in a[1:])) for f, a in sums.items()]
    return sorted(rows, key=lambda r: (-r.total, r.file))


def report(record: dict, top: int = 20) -> str:
    tests = record["tests"]
    total = sum(_row(t, p).total for t, p in tests.items())
    lines = [f"{len(tests)} tests, {total:.1f} s in their set-up, call and teardown", "", f"the {top} slowest tests: total, set-up, call, teardown (s)"]
    lines += [f"{r.total:8.2f} {r.setup:8.2f} {r.call:8.2f} {r.teardown:8.2f}  {r.test}" for r in slowest(record, top)]
    lines += ["", f"the {top} slowest files, by file: tests, total, set-up, call, teardown (s)"]
    lines += [f"{f.count:5d} {f.total:8.1f} {f.setup:8.1f} {f.call:8.1f} {f.teardown:8.1f}  {f.file}" for f in by_file(record)[:top]]
    return "\n".join(lines)


def from_log(text: str) -> dict:
    """pytest's ``--durations`` lines in a log, as a record of the same shape as the plugin's."""
    tests: dict[str, dict[str, float]] = {}
    for line in text.splitlines():
        match = _LINE.search(line)
        if match:
            tests.setdefault(match.group("test"), {})[match.group("when")] = float(match.group("seconds"))
    return {"tests": tests}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gate_durations.py", description=__doc__.splitlines()[0])
    parser.add_argument("record", nargs="?", help="a .gate/durations record")
    parser.add_argument("--log", help="a log holding pytest's --durations lines instead")
    parser.add_argument("--top", type=int, default=20)
    args = parser.parse_args(argv)
    if args.log:
        record = from_log(Path(args.log).read_text(encoding="utf-8", errors="replace"))
    elif args.record:
        record = json.loads(Path(args.record).read_text(encoding="utf-8"))
    else:
        parser.error("a record or --log is needed")
    print(report(record, args.top))
    return 0


if __name__ == "__main__":
    sys.exit(main())
