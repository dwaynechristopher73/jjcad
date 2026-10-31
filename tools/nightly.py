"""The nightly runs (chunk 6 item B10, ``docs/specs/phase-2-chunk-6.md``): what is too slow for the suite, once a night.

    python tools/nightly.py [--seeds N] [--only STEP[,STEP...]] [--dry-run]

Run by a Claude Desktop scheduled task on this PC (local, while the PC is awake and the app is open), from the repo
root inside ``.venv``. The steps, in order:

- ``property``: the sketch editor's Hypothesis state machine (``tests/unit/sketch/test_sketch_properties.py``) at its
  deep profile (``JJCAD_PROPERTY_PROFILE=deep``: random, many more and longer sequences; failing examples kept in the
  git-ignored ``.hypothesis/`` so the next night tries them first);
- ``random``: the modify tools' random-order test (``test_modify_random_order.py``) over ``--seeds`` seeds (200), a
  new block of seeds each night (the block follows the date), its time limit scaled with the seeds;
- ``mutation``: mutmut on the ``jjcad/core`` modules changed that day (``git log --since`` midnight); mutmut 3 asks
  for WSL on Windows, so on this PC the step reports the modules and why it did not run (S-entry, open point);
- ``fuzz``: every importer fuzz test (``tests/**/test_*_fuzz.py``), which the DXF and SVG importers bring with them;
  until one exists the step says so.

A step whose tests are under ``tests/ui`` runs inside the desktop lock (``tools/desktop_lock.py``); every step's
pytest uses its own ``--basetemp`` (``.gate/nightly/tmp``) so a gate run's ``.pytest_tmp`` is never touched. Each
step's output is kept in ``.gate/nightly/<date>-<step>.txt`` (git-ignored). The night ends as one entry of the
git-ignored ``.gate/nightly/nights.jsonl``; ``tools/items.py`` folds it at its next event, as it does the gate runs:
the summary becomes one line of ``docs/progress/log.md`` and each failed step a row of ``docs/decisions/queue.md``, so
the night itself never leaves a tracked file changed for the next session's setup to find.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime
from importlib import metadata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import items  # noqa: E402
from desktop_lock import DesktopLock  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
OUT = Path(".gate") / "nightly"
PROPERTY_TEST = "tests/unit/sketch/test_sketch_properties.py"
RANDOM_TEST = "tests/unit/sketch/test_modify_random_order.py"
DEFAULT_SEEDS = 200
STEPS = ("property", "random", "mutation", "fuzz")

Runner = Callable[[list[str], dict, Path], tuple[int, str]]


@dataclass
class Step:
    name: str
    status: str  # "passed", "failed", "not run"
    summary: str
    seconds: float = 0.0
    detail: list[str] = field(default_factory=list)  # the failure's lines, for the queue


def run_pytest(args: list[str], env: dict, repo: Path) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", *args], cwd=repo, env={**os.environ, **env}, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    return proc.returncode, proc.stdout + proc.stderr


def needs_window(paths: list[str]) -> bool:
    """A test under tests/ui shows windows: its step takes the desktop lock."""
    return any(Path(p).as_posix().startswith("tests/ui") for p in paths)


def night_seeds(day: date, count: int) -> range:
    """A new block of ``count`` seeds each night, following the date, past the suite's seeds 1 to 12."""
    first = 13 + (day.toordinal() % 1000) * count
    return range(first, first + count)


def failure_lines(output: str, most: int = 12) -> list[str]:
    """The lines a reader needs: pytest's error lines and Hypothesis's falsifying example, at most ``most``."""
    keep = [line.strip() for line in output.splitlines() if line.lstrip().startswith(("E ", "FAILED", "Falsifying", "state"))]
    return keep[:most] or [line.rstrip() for line in output.splitlines()[-most:]]


def pytest_step(name: str, paths: list[str], env: dict, repo: Path, day: date, runner: Runner, lock: Callable[[str], object], summary: str) -> Step:
    out = repo / OUT
    out.mkdir(parents=True, exist_ok=True)
    args = [*paths, "-q", "-p", "no:cacheprovider", f"--basetemp={(out / 'tmp').as_posix()}"]
    start = time.perf_counter()
    if needs_window(paths):
        with lock(f"the nightly {name} step"):
            code, text = runner(args, env, repo)
    else:
        code, text = runner(args, env, repo)
    seconds = round(time.perf_counter() - start, 1)
    (out / f"{day.isoformat()}-{name}.txt").write_text(text, encoding="utf-8")
    last = next(
        (line.strip("= ") for line in reversed(text.splitlines()) if " in " in line and ("passed" in line or "failed" in line)), "no pytest summary line"
    )
    if code == 0:
        return Step(name, "passed", f"{summary}: {last}", seconds)
    return Step(name, "failed", f"{summary}: {last}", seconds, failure_lines(text))


def changed_core_modules(repo: Path, day: date) -> list[str]:
    proc = subprocess.run(
        ["git", "log", f"--since={day.isoformat()} 00:00", "--name-only", "--format=", "--", "jjcad/core"], cwd=repo, capture_output=True, text=True
    )
    return sorted({line.strip() for line in proc.stdout.splitlines() if line.strip().endswith(".py") and (repo / line.strip()).is_file()})


def mutation_step(modules: list[str], system: str, mutmut_version: str | None) -> Step:
    if not modules:
        return Step("mutation", "not run", "mutation: no jjcad/core module changed today")
    listed = ", ".join(modules)
    if mutmut_version is None:
        return Step("mutation", "not run", f"mutation: mutmut is not installed; waiting: {listed}")
    if system == "Windows" and int(mutmut_version.split(".")[0]) >= 3:
        return Step("mutation", "not run", f"mutation: mutmut {mutmut_version} asks for WSL on Windows (upstream issue 397), so nothing ran; waiting: {listed}")
    return Step("mutation", "not run", f"mutation: no runner for mutmut {mutmut_version} on {system} yet; waiting: {listed}")


def fuzz_tests(repo: Path) -> list[str]:
    return sorted(p.relative_to(repo).as_posix() for p in (repo / "tests").rglob("test_*_fuzz.py"))


def installed(package: str) -> str | None:
    try:
        return metadata.version(package)
    except metadata.PackageNotFoundError:
        return None


def run_night(
    repo: Path,
    day: date,
    seeds: int,
    only: tuple[str, ...] = STEPS,
    runner: Runner = run_pytest,
    lock: Callable[[str], object] = DesktopLock,
    modules: list[str] | None = None,
    system: str | None = None,
    mutmut_version: str | None = "?",
) -> list[Step]:
    steps = []
    if "property" in only:
        steps.append(pytest_step("property", [PROPERTY_TEST], {"JJCAD_PROPERTY_PROFILE": "deep"}, repo, day, runner, lock, "property, the deep profile"))
    if "random" in only:
        block = night_seeds(day, seeds)
        env = {"JJCAD_RANDOM_ORDER_SEEDS": str(seeds), "JJCAD_RANDOM_ORDER_FIRST": str(block.start)}
        steps.append(pytest_step("random", [RANDOM_TEST], env, repo, day, runner, lock, f"random order, seeds {block.start} to {block.stop - 1}"))
    if "mutation" in only:
        found = changed_core_modules(repo, day) if modules is None else modules
        steps.append(mutation_step(found, system or platform.system(), installed("mutmut") if mutmut_version == "?" else mutmut_version))
    if "fuzz" in only:
        tests = fuzz_tests(repo)
        if tests:
            steps.append(pytest_step("fuzz", tests, {"JJCAD_FUZZ_PROFILE": "deep"}, repo, day, runner, lock, f"importer fuzz, {len(tests)} test file(s)"))
        else:
            steps.append(Step("fuzz", "not run", "importer fuzz: no tests/**/test_*_fuzz.py yet (the DXF and SVG importers bring them)"))
    return steps


def summary_line(day: date, steps: list[Step], night: str) -> str:
    """The progress log's line for the night; ``tools/items.py`` adds the queue ids of its defects when it folds it."""
    failed = [s for s in steps if s.status == "failed"]
    parts = "; ".join(f"{items.cell(s.summary)} ({s.status}{f', {s.seconds} s' if s.seconds else ''})" for s in steps)
    return f"- {items.now()} nightly {day.isoformat()} (night {night}): {parts}; {len(failed)} defect(s)"


def record_night(repo: Path, day: date, steps: list[Step], night: str) -> dict:
    """The night as one entry of the git-ignored ``.gate/nightly/nights.jsonl``: its summary line and a question per
    failed step. ``tools/items.py`` folds it into the progress log and the queue at its next event, as it does the gate
    runs, so a night never leaves a tracked file changed for the next session's setup to find."""
    defects = [
        {
            "step": s.name,
            "question": f"The nightly {s.name} step of {day.isoformat()} found a defect: {' / '.join(s.detail)} (its output: .gate/nightly/{day.isoformat()}-{s.name}.txt). What now?",
            "options": [
                "The next build session reproduces it from the failing example and fixes it, a failing test first",
                "Log it as an open known issue for chunk 6b",
            ],
        }
        for s in steps
        if s.status == "failed"
    ]
    entry = {"night": night, "day": day.isoformat(), "line": summary_line(day, steps, night), "defects": defects}
    path = repo / items.NIGHTS
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry) + "\n")
    return entry


def main(argv: list[str] | None = None, repo: Path = REPO) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--seeds", type=int, default=DEFAULT_SEEDS)
    parser.add_argument("--only", default=",".join(STEPS), help="the steps to run, comma-separated: " + ", ".join(STEPS))
    parser.add_argument("--dry-run", action="store_true", help="print the steps and their inputs, run nothing")
    args = parser.parse_args(argv)
    only = tuple(s for s in args.only.split(",") if s)
    unknown = [s for s in only if s not in STEPS]
    if unknown:
        print(f"nightly: no step named {', '.join(unknown)}; the steps are {', '.join(STEPS)}")
        return 2
    day = date.today()
    if args.dry_run:
        block = night_seeds(day, args.seeds)
        print(
            f"nightly {day.isoformat()}: steps {', '.join(only)}; property at the deep profile; random seeds {block.start} to {block.stop - 1}; "
            f"core modules changed today: {', '.join(changed_core_modules(repo, day)) or 'none'}; fuzz tests: {', '.join(fuzz_tests(repo)) or 'none'}"
        )
        return 0
    started = datetime.now()
    print(f"nightly {day.isoformat()} started at {started:%H:%M}: {', '.join(only)}", flush=True)
    steps = run_night(repo, day, args.seeds, only)
    for step in steps:
        print(f"  {step.name}: {step.status}: {step.summary}", flush=True)
    entry = record_night(repo, day, steps, f"{started:%Y%m%d-%H%M%S}")
    print(entry["line"])
    print(
        f"written to {items.NIGHTS.as_posix()}; tools/items.py adds it to {items.LOG.as_posix()} and its {len(entry['defects'])} defect(s) to {items.QUEUE.as_posix()} at its next event"
    )
    return 1 if entry["defects"] else 0


if __name__ == "__main__":
    sys.exit(main())
