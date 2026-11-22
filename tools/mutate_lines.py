"""Mutation on an item's changed core lines (item M-R9, decisions 330 and 333): the tests shown able to fail.

    python tools/mutate_lines.py --base <the commit before the item's first> [--item <id>] [--budget SECONDS] [--unreached-tests FILE ...]
    python tools/nightly.py --only mutation --lines-since <commit> [--item <id>]      (the same step, by event)

Run by the item routine (``.claude/skills/item-done/SKILL.md``, step 2a) after the full gate and before the reviewer,
for an item that changed lines under ``jjcad/core``. It takes the lines ``git diff <base> HEAD`` adds or changes there,
and on each the first mutant mutmut 2.5.1 makes of it (one mutant a line; mutmut's own mutation rules, through its
``Context``, ``list_mutations`` and ``mutate``). The work is done in a throwaway copy of the package and the headless
tests (``nightly.mutation_copy``; the checkout is never touched): one pytest run maps each line to the tests that run
it (``tools/line_hits.py``, Python 3.12's ``sys.monitoring``), then each mutant is written into the copy and only the
tests that reach its line run, stopping at the first failure. A mutant no test reaches survives without a run,
unless ``--unreached-tests`` names test files for it: the mapping follows the test process alone, so a line that runs
only in a worker process the tests start (``python -m jjcad --job ...``, item E11) is reached by no test it can see,
and the named files, the tests that start that worker, judge its mutant instead (method change M24).

Each survivor is a finding for the item's reviewer: a test that kills it, or one line saying why the mutant changes
nothing (an equivalent mutant). The survivors and every other mutant go to ``.gate/review/<item>-mutants.md``, the file
the reviewer's brief reads first; the summary line is printed for the report. An item that changed no core line runs
nothing and says so. The step stops at its time budget, the mutants left counted as not run. It fails (exit 1) only
when it cannot judge: the tree differs from HEAD under ``jjcad/core``, the tests fail before any mutation, or the copy's
own package was not the one the tests imported.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import line_hits  # noqa: E402
import nightly  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
TOOLS = Path(__file__).resolve().parent
SCOPE = "jjcad/core"
REVIEW = Path(".gate") / "review"
DEFAULT_BUDGET_S = 1200.0  # item M-R9's budget: over about 5 minutes an item is reported to the planner chat
MAP_TIMEOUT_S = 1800.0  # the mapping pass runs every reaching headless test once, under sys.monitoring
MUTANT_TIMEOUT_S = 300.0  # a mutant that loops forever is a timed-out mutant, not a hung step
OUTPUT = ".pytest_output.txt"  # the last pytest run's output, in the copy
_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")

Runner = Callable[[list[str], Path, dict, float], int]  # pytest's arguments, the folder, the environment, the time limit


class MutateError(Exception):
    """The step cannot judge; the message is the sentence printed."""


@dataclass
class Mutant:
    file: str  # the repository's path, with forward slashes
    line: int  # counted from 1
    before: str
    after: str
    source: str  # the whole mutated file
    outcome: str = "not run"  # killed, survived, timed out, error, not run
    why: str = ""
    tests: int = 0
    seconds: float = 0.0


@dataclass
class Result:
    summary: str
    mutants: list[Mutant]
    report: Path | None
    seconds: float


def run_pytest(args: list[str], cwd: Path, env: dict, timeout: float) -> int:
    """``python -m pytest <args>`` in the copy, its output kept in the copy's ``OUTPUT`` file (the last run's); raises
    ``subprocess.TimeoutExpired`` past ``timeout``."""
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-rfE", *args], cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout
    )
    (cwd / OUTPUT).write_text(proc.stdout + proc.stderr, encoding="utf-8")
    return proc.returncode


def changed_lines(repo: Path, base: str, head: str = "HEAD", scope: str = SCOPE) -> dict[str, list[int]]:
    """The lines ``git diff <base> <head>`` adds or changes in the ``.py`` files under ``scope`` that still exist."""
    command = ["git", "-c", "core.quotePath=false", "diff", "-U0", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", base, head, "--", scope]
    proc = subprocess.run(command, cwd=repo, capture_output=True, text=True, encoding="utf-8", check=True)
    found: dict[str, set[int]] = {}
    current: str | None = None
    for row in proc.stdout.splitlines():
        if row.startswith("+++ "):
            path = row[4:].strip()
            current = path[2:] if path.startswith("b/") and path.endswith(".py") and (repo / path[2:]).is_file() else None
        elif current is not None and (m := _HUNK.match(row)):
            start, count = int(m.group(1)), int(m.group(2) if m.group(2) is not None else 1)
            found.setdefault(current, set()).update(range(start, start + count))
    return {path: sorted(lines) for path, lines in sorted(found.items()) if lines}


def one_mutant_a_line(path: Path, rel: str, lines: list[int]) -> list[Mutant]:
    """The first mutant mutmut makes on each of ``lines`` of the file (a line mutmut leaves alone gives none)."""
    from mutmut import ALL, Context, list_mutations, mutate

    source = path.read_text(encoding="utf-8")
    wanted, first = set(lines), {}
    for mid in list_mutations(Context(source=source, filename=str(path), mutation_id=ALL)):
        number = mid.line_number + 1
        if number in wanted and number not in first:
            first[number] = mid
    original = source.split("\n")
    mutants = []
    for number, mid in sorted(first.items()):
        mutated, _count = mutate(Context(source=source, filename=str(path), mutation_id=mid))
        mutants.append(Mutant(rel, number, original[number - 1].strip(), mutated.split("\n")[number - 1].strip(), mutated))
    return mutants


def map_lines(copy: Path, files: list[str], tests: list[str], runner: Runner, broken: list[str]) -> dict[tuple[str, int], list[str]]:
    """Each line of ``files`` (in the copy) mapped to the tests that run it, by one pytest run under ``line_hits``; the
    tests that fail there with no mutant go into ``broken`` and reach no line."""
    out = copy / ".line_hits.json"
    env = {**test_env(), line_hits.ENV_FILES: os.pathsep.join(str(copy / f) for f in files), line_hits.ENV_OUT: str(out)}
    code = runner(["-q", "-p", "no:cacheprovider", "--continue-on-collection-errors", "-p", "line_hits", *tests], copy, env, MAP_TIMEOUT_S)
    output = copy / OUTPUT
    if code not in (0, 1) or not out.is_file():
        raise MutateError(f"mutation: the mapping run in the copy ended with pytest exit {code}, so nothing can be judged (the output: {output.as_posix()})")
    # A test that fails in the copy with no mutant (it reads a file the copy does not hold, or a timing test slowed by
    # the mapping) can judge no mutant: it is left out, and named in the report.
    rows = output.read_text(encoding="utf-8").splitlines() if output.is_file() else []
    broken.extend(sorted({row.split(" ", 1)[1].split(" - ", 1)[0] for row in rows if row.startswith(("FAILED ", "ERROR "))}))
    if code == 1 and not broken:
        raise MutateError(f"mutation: the mapping run failed with no test named, so nothing can be judged (the output: {output.as_posix()})")
    data = json.loads(out.read_text(encoding="utf-8"))
    missing = [f for f in files if str(copy / f) not in data["imported"]]
    if missing:
        raise MutateError(
            f"mutation: the tests never ran the copy's {', '.join(missing)}: they imported another copy of the package, or none, so a mutant there could not be judged"
        )
    by_place: dict[tuple[str, int], list[str]] = {}
    left_out = set(broken)
    for test, places in data["tests"].items():
        if test in left_out or test.split("::", 1)[0] in left_out:
            continue
        for file, line in places:
            by_place.setdefault((Path(file).relative_to(copy).as_posix(), line), []).append(test)
    # A line run outside any test (a module's import, a constant, a catalogue's key, a set-up shared by a module's or a
    # session's tests) may be leaned on by any test: its mutant runs against the whole mapped set, never counted as
    # unreached. The tests that fail in the copy are left out of it: a file that cannot be collected is not named at
    # all (pytest collects a file named on its command line whatever --ignore says), a failing test is deselected.
    whole = [*(t for t in tests if t not in left_out), *(f"--deselect={b}" for b in broken if "::" in b)]
    for file, line in data.get("outside", []):
        by_place[(Path(file).relative_to(copy).as_posix(), line)] = whole
    return by_place


def test_env() -> dict[str, str]:
    """The mapping run's and every mutant run's environment, alike: ``tools/`` on the path (the plugin's folder, and
    what a test that imports a tool by name finds), no ``.pyc`` written (a mutant's could outlive it within a second)."""
    path = [str(TOOLS), *[p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]]
    return {**os.environ, "PYTHONPATH": os.pathsep.join(path), "PYTHONDONTWRITEBYTECODE": "1"}


def run_mutant(copy: Path, mutant: Mutant, tests: list[str], runner: Runner, timeout: float) -> None:
    """The mutant written into the copy, the tests that reach its line run (``-x``), the file put back."""
    target = copy / mutant.file
    original = target.read_bytes()
    listing = copy / ".mutant_tests.txt"
    listing.write_text("\n".join(tests) + "\n", encoding="utf-8")
    start = time.perf_counter()
    named = len([t for t in tests if not t.startswith("--")])
    try:
        target.write_text(mutant.source, encoding="utf-8", newline="")
        code = runner(["-x", "-q", "-p", "no:cacheprovider", f"@{listing}"], copy, test_env(), timeout)
        mutant.outcome, mutant.why = {
            0: ("survived", f"{named} test(s) or file(s) reach the line and pass"),
            1: ("killed", ""),
            2: ("killed", "the tests could not be collected"),
        }.get(code, ("error", f"pytest exit {code}"))
    except subprocess.TimeoutExpired:
        mutant.outcome, mutant.why = "timed out", f"past {timeout:g} s"
    finally:
        target.write_bytes(original)
        mutant.seconds = round(time.perf_counter() - start, 1)
        mutant.tests = named


def run(
    repo: Path,
    base: str,
    item: str = "item",
    tests: list[str] | None = None,
    budget: float = DEFAULT_BUDGET_S,
    runner: Runner = run_pytest,
    scope: str = SCOPE,
    unreached_tests: list[str] | None = None,
) -> Result:
    start = time.perf_counter()
    try:
        lines = changed_lines(repo, base, scope=scope)
    except subprocess.CalledProcessError as exc:
        raise MutateError(f"mutation: git could not read the changes since {base} ({(exc.stderr or '').strip() or exc})") from exc
    if not lines:
        return Result(f"mutation: no line under {scope} added or changed since {base}, so nothing ran", [], None, 0.0)
    dirty = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", scope], cwd=repo).returncode
    if dirty:
        raise MutateError(f"mutation: the tree differs from HEAD under {scope}; commit the item first")
    files = list(lines)
    tests = nightly.mutation_tests(repo, files) if tests is None else tests
    copy = nightly.mutation_copy(repo, f"item-{item}")
    mutants = [m for f in files for m in one_mutant_a_line(copy / f, f, lines[f])]
    counted = sum(len(v) for v in lines.values())
    broken: list[str] = []
    try:
        reach = map_lines(copy, files, tests, runner, broken) if mutants and tests else {}
    except subprocess.TimeoutExpired as exc:
        raise MutateError(f"mutation: the mapping run passed its {MAP_TIMEOUT_S:g} s, so nothing can be judged") from exc
    for mutant in mutants:
        hitting = reach.get((mutant.file, mutant.line), [])
        named = not hitting and bool(unreached_tests)  # a line the mapping saw no test run: the files named for such lines
        if named:
            hitting = list(unreached_tests or [])
        if not hitting:
            mutant.outcome, mutant.why = "survived", "no test reaches the line"
        elif time.perf_counter() - start > budget:
            mutant.why = f"the {budget:g} s budget was spent"
        else:
            run_mutant(copy, mutant, hitting, runner, MUTANT_TIMEOUT_S)
            if named and mutant.outcome == "survived":
                mutant.why = f"no test reaches the line in the test process, and the {len(hitting)} file(s) named for such lines pass"
    seconds = round(time.perf_counter() - start, 1)
    tally = {k: sum(1 for m in mutants if m.outcome == k) for k in ("killed", "survived", "timed out", "error", "not run")}
    report = repo / REVIEW / f"{item}-mutants.md"
    summary = (
        f"mutation on {counted} changed line(s) of {len(files)} file(s) under {scope} since {base}: {len(mutants)} mutant(s), one a line "
        f"({counted - len(mutants)} line(s) give none): {tally['killed']} killed, {tally['survived']} survived, {tally['timed out']} timed out, "
        f"{tally['error']} error(s), {tally['not run']} not run; {len(tests)} headless test file(s), {len(broken)} test(s) left out as failing "
        f"in the copy with no mutant; {seconds} s ({seconds / 60:.1f} min); survivors: {(REVIEW / report.name).as_posix()}"
    )
    write_report(report, item, base, summary, mutants, broken)
    return Result(summary, mutants, report, seconds)


def cell(text: str) -> str:
    """A line of code for a table cell: a ``|`` would end the cell even inside a code span."""
    return text.replace("|", "\\|")


def write_report(path: Path, item: str, base: str, summary: str, mutants: list[Mutant], broken: list[str] = ()) -> None:
    order = {"survived": 0, "error": 1, "not run": 2, "timed out": 3, "killed": 4}
    rows = [
        f"| {m.outcome} | `{m.file}:{m.line}` | `{cell(m.before)}` | `{cell(m.after)}` | {m.tests} | {m.seconds} | {m.why} |"
        for m in sorted(mutants, key=lambda m: (order[m.outcome], m.file, m.line))
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"# Mutants of {item}'s changed core lines (since {base})\n\n{summary}\n\n"
        "Each survivor is a finding (item M-R9, decision 330): a test that kills it, or one line saying why the mutant "
        "changes nothing (an equivalent mutant).\n\n"
        "| Outcome | Place | The line | The mutant | Tests run | Seconds | Why |\n|---|---|---|---|---|---|---|\n"
        + "\n".join(rows)
        + "\n"
        + (
            "\nLeft out, failing in the copy with no mutant (a file the copy does not hold, a timing test under the mapping):\n\n"
            + "\n".join(f"- `{t}`" for t in broken)
            + "\n"
            if broken
            else ""
        ),
        encoding="utf-8",
    )


def main(argv: list[str] | None = None, repo: Path = REPO) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--base", required=True, help="the commit before the item's first")
    parser.add_argument("--item", default="item", help="the item id; the survivors go to .gate/review/<item>-mutants.md")
    parser.add_argument("--budget", type=float, default=DEFAULT_BUDGET_S)
    parser.add_argument(
        "--unreached-tests", nargs="*", default=None, metavar="FILE",
        help="test files run against a mutant whose line the mapping saw no test reach (a line run only in a worker process the tests start)",
    )
    args = parser.parse_args(argv)
    try:
        result = run(repo, args.base, args.item, budget=args.budget, unreached_tests=args.unreached_tests)
    except MutateError as exc:
        print(exc)
        return 1
    print(result.summary)
    for m in result.mutants:
        if m.outcome == "survived":
            print(f"  survived: {m.file}:{m.line}: {m.before}  ->  {m.after} ({m.why})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
