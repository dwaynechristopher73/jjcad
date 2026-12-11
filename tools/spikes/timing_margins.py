"""How near each timing test's figure comes to its limit (Phase 2.5 item M-R25; Mr. Hamilton's H2: "the serial-phase timing
figures stay under 70 % of their limits, each the faster of two").

A pytest plugin: every ``assert`` a test marked ``timing`` passes is read as pytest explains it, its values filled in, and each
comparison of two numbers is kept with its share of the limit: the figure over an upper limit (``0.012 < 0.05``: 24 %), a
floor over the figure (``59.8 >= 30.0``: 50 %). It needs pytest's ``enable_assertion_pass_hook``, which is compiled into the test
modules, so the run gets a bytecode folder of its own. The timing tests are run one at a time, with no worker left, as the gate
runs them:

    PYTHONPYCACHEPREFIX=.gate/margins-pyc JJCAD_TIMING_MARGINS=.gate/margins-1.json \\
        python -m pytest -m timing -p tools.spikes.timing_margins -o enable_assertion_pass_hook=true

    python tools/spikes/timing_margins.py .gate/margins-1.json .gate/margins-2.json [--over 70]

The second form reads two runs' files and prints each comparison's smaller share of the two, the largest first; a test that
judges its time some other way (an ``if`` that fails it, a helper's own check) is listed by name, for a reader."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

ENV_VAR = "JJCAD_TIMING_MARGINS"
_NUMBER = r"\(?(-?\d+(?:\.\d+)?(?:e-?\d+)?)\)?"
# two numbers compared, neither a part of a sum pytest wrote out (``(20.0 - 19.9) <= 1e-07``)
_COMPARED = re.compile(rf"(?<![\w.])(?<![-+*/]\s){_NUMBER}\s*(<=|<|>=|>)\s*{_NUMBER}(?![\w.])(?!\s*[-+*/]\s)")
_KEPT: dict[str, list[dict]] = {}


def shares(explained: str) -> list[tuple[float, str]]:
    """Each comparison of two numbers on an explained assert's first line: its share of the limit, and its text."""
    line = explained.splitlines()[0] if explained else ""
    out = []
    for match in _COMPARED.finditer(line):
        left, sign, right = float(match[1]), match[2], float(match[3])
        figure, limit = (left, right) if sign in ("<", "<=") else (right, left)
        if limit > 0 and figure >= 0:
            out.append((round(figure / limit, 4), match[0]))
    return out


def pytest_configure(config) -> None:
    os.environ.pop("PYTHONPYCACHEPREFIX", None)  # this process's own (read at its start): one a test starts compiles nothing anew


def pytest_runtest_setup(item) -> None:
    if item.get_closest_marker("timing") is not None:
        _KEPT.setdefault(item.nodeid, [])


def pytest_assertion_pass(item, lineno, orig, expl) -> None:
    if item.nodeid in _KEPT:
        _KEPT[item.nodeid] += [{"line": lineno, "assert": orig.splitlines()[0][:160], "read": text, "share": share} for share, text in shares(expl)]


def pytest_sessionfinish(session) -> None:
    path = os.environ.get(ENV_VAR)
    if path:
        Path(path).write_text(json.dumps(_KEPT, indent=1), encoding="utf-8")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="timing_margins.py", description="each timing test's figure against its limit, the faster of the runs given")
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--over", type=float, default=70.0, help="print the comparisons at or over this share (per cent)")
    args = parser.parse_args(argv)
    runs = [json.loads(path.read_text(encoding="utf-8")) for path in args.runs]
    best: dict[tuple, tuple[float, str, str]] = {}
    for run in runs:
        worst: dict[tuple, tuple[float, str, str]] = {}  # one assert in a loop: its largest share of this run
        for test, rows in run.items():
            for row in rows:
                key = (test, row["line"])
                worst[key] = max(worst.get(key, (0.0, "", "")), (row["share"], row["read"], row["assert"]))
        for key, row in worst.items():
            best[key] = min(best.get(key, row), row)
    for (test, line), (share, read, source) in sorted(best.items(), key=lambda kept: -kept[1][0]):
        if share * 100 >= args.over:
            print(f"{share:6.0%}  {test} line {line}: {read}   ({source})")
    tests = set().union(*runs)
    silent = sorted(test for test in tests if not any(key[0] == test for key in best))
    over = sum(1 for share, _read, _source in best.values() if share * 100 >= args.over)
    print(
        f"{len(tests)} timing test(s), {len(best)} comparison(s) read, {over} at or over {args.over:g} per cent of the limit in the faster of {len(runs)} run(s)"
    )
    print(f"{len(silent)} judge their time another way: {', '.join(silent)}" if silent else "every test's comparison read")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
