"""The nightly runs (chunk 6 item B10, ``docs/specs/phase-2-chunk-6.md``): what is too slow for the suite, once a night.

    python tools/nightly.py [--seeds N] [--only STEP[,STEP...]] [--dry-run]

Run by a Claude Desktop scheduled task on this PC (local, while the PC is awake and the app is open; its prompt is in
``docs/testing/nightly-task.md``), from the repo root inside ``.venv``. The steps, in order:

- ``property``: the sketch editor's Hypothesis state machine (``tests/unit/sketch/test_sketch_properties.py``) at its
  deep profile (``JJCAD_PROPERTY_PROFILE=deep``: random, many more and longer sequences; failing examples kept in the
  git-ignored ``.hypothesis/`` so the next night tries them first);
- ``random``: the modify tools' random-order test (``test_modify_random_order.py``) over ``--seeds`` seeds (200), a
  new block of seeds each night (the block follows the date), its time limit scaled with the seeds;
- ``mutation``: mutmut on the ``jjcad/core`` modules changed in the 24 hours before the run; mutmut 3 asks for WSL on
  Windows, so on this PC the step names the modules and why nothing ran (Dwayne's open point, the decision queue);
- ``fuzz``: every importer fuzz test (``tests/**/test_*_fuzz.py``), which the DXF and SVG importers bring with them;
  until one exists the step says so.

The night waits up to two hours for a gate run that holds ``.gate/run.lock`` (the two would share the CPU and the
tree). A step whose tests are under ``tests/ui`` runs inside the desktop lock (``tools/desktop_lock.py``); every
step's pytest uses its own ``--basetemp`` (``.gate/nightly/tmp``) so a gate run's ``.pytest_tmp`` is never touched,
and has a time limit. A step that cannot run (the desktop held past the lock's timeout) is "not run", one that raises
or overruns is "failed"; the night is recorded whatever its steps did. Each step's output is kept in
``.gate/nightly/<night>-<step>.txt`` (git-ignored). The night ends as one entry of the git-ignored
``.gate/nightly/nights.jsonl``; ``tools/items.py`` folds it at its next event, as it does the gate runs: the summary
becomes one line of ``docs/progress/log.md`` and each failed step a row of ``docs/decisions/queue.md`` (a failure
already open in the queue is named again, not queued twice), so the night itself never leaves a tracked file changed
for the next session's setup to find.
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
from datetime import date, datetime, timedelta
from importlib import metadata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import items  # noqa: E402
from desktop_lock import DesktopLock, DesktopLockTimeout  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
OUT = Path(".gate") / "nightly"
PROPERTY_TEST = "tests/unit/sketch/test_sketch_properties.py"
RANDOM_TEST = "tests/unit/sketch/test_modify_random_order.py"
DEFAULT_SEEDS = 200
STEPS = ("property", "random", "mutation", "fuzz")
STEP_TIMEOUT_S = 2 * 3600  # a step's pytest, about ten times its usual length (the deep profile took 581 s)
LOCK_WAIT_S = 2 * 3600  # how long the night waits for a gate run's .gate/run.lock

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
        [sys.executable, "-m", "pytest", *args],
        cwd=repo,
        env={**os.environ, **env},
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=STEP_TIMEOUT_S,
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


def pytest_step(name: str, paths: list[str], env: dict, repo: Path, night: str, runner: Runner, lock: Callable[[str], object], summary: str) -> Step:
    """One pytest call; whatever it raises becomes the step's result, so the night is recorded anyway."""
    out = repo / OUT
    out.mkdir(parents=True, exist_ok=True)
    args = [*paths, "-q", "-p", "no:cacheprovider", f"--basetemp={(out / 'tmp').as_posix()}"]
    start = time.perf_counter()
    try:
        if needs_window(paths):
            with lock(f"the nightly {name} step"):
                code, text = runner(args, env, repo)
        else:
            code, text = runner(args, env, repo)
    except DesktopLockTimeout as exc:
        return Step(name, "not run", f"{summary}: not run, {exc}")
    except subprocess.TimeoutExpired:
        seconds = round(time.perf_counter() - start, 1)
        return Step(
            name, "failed", f"{summary}: stopped after {seconds} s, past its {STEP_TIMEOUT_S} s limit", seconds, [f"the step ran past {STEP_TIMEOUT_S} s"]
        )
    except Exception as exc:  # noqa: BLE001 - a step's fault is the night's finding, not its end
        return Step(name, "failed", f"{summary}: {type(exc).__name__}: {exc}", round(time.perf_counter() - start, 1), [f"{type(exc).__name__}: {exc}"])
    seconds = round(time.perf_counter() - start, 1)
    (out / f"{night}-{name}.txt").write_text(text, encoding="utf-8")
    last = next(
        (line.strip("= ") for line in reversed(text.splitlines()) if " in " in line and ("passed" in line or "failed" in line)), "no pytest summary line"
    )
    if code == 0:
        return Step(name, "passed", f"{summary}: {last}", seconds)
    return Step(name, "failed", f"{summary}: {last}", seconds, failure_lines(text))


def changed_core_modules(repo: Path, until: datetime) -> list[str]:
    """The ``jjcad/core`` modules committed in the 24 hours before ``until`` that still exist."""
    since = until - timedelta(hours=24)
    proc = subprocess.run(
        [
            "git",
            "log",
            f"--since={since.isoformat(timespec='seconds')}",
            f"--until={until.isoformat(timespec='seconds')}",
            "--name-only",
            "--format=",
            "--",
            "jjcad/core",
        ],
        cwd=repo,
        capture_output=True,
        text=True,
    )
    return sorted({line.strip() for line in proc.stdout.splitlines() if line.strip().endswith(".py") and (repo / line.strip()).is_file()})


def mutation_step(modules: list[str], system: str, mutmut_version: str | None) -> Step:
    if not modules:
        return Step("mutation", "not run", "mutation: no jjcad/core module changed in the 24 hours before the run")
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
    night: str,
    day: date,
    seeds: int,
    only: tuple[str, ...] = STEPS,
    runner: Runner = run_pytest,
    lock: Callable[[str], object] = DesktopLock,
    modules: list[str] | None = None,
    system: str | None = None,
    mutmut_version: str | None = "?",
    until: datetime | None = None,
) -> list[Step]:
    steps = []
    if "property" in only:
        steps.append(pytest_step("property", [PROPERTY_TEST], {"JJCAD_PROPERTY_PROFILE": "deep"}, repo, night, runner, lock, "property, the deep profile"))
    if "random" in only:
        block = night_seeds(day, seeds)
        env = {"JJCAD_RANDOM_ORDER_SEEDS": str(seeds), "JJCAD_RANDOM_ORDER_FIRST": str(block.start)}
        steps.append(pytest_step("random", [RANDOM_TEST], env, repo, night, runner, lock, f"random order, seeds {block.start} to {block.stop - 1}"))
    if "mutation" in only:
        found = changed_core_modules(repo, until or datetime.now()) if modules is None else modules
        steps.append(mutation_step(found, system or platform.system(), installed("mutmut") if mutmut_version == "?" else mutmut_version))
    if "fuzz" in only:
        tests = fuzz_tests(repo)
        if tests:
            steps.append(pytest_step("fuzz", tests, {"JJCAD_FUZZ_PROFILE": "deep"}, repo, night, runner, lock, f"importer fuzz, {len(tests)} test file(s)"))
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
    failed step, with the key ``tools/items.py`` matches against the open queue rows. ``tools/items.py`` folds it into
    the progress log and the queue at its next event, as it does the gate runs, so a night never leaves a tracked file
    changed for the next session's setup to find."""
    defects = [
        {
            "step": s.name,
            "key": f"nightly {s.name}: {' / '.join(s.detail)}",
            "question": f"The nightly {s.name} step of {day.isoformat()} found a defect. nightly {s.name}: {' / '.join(s.detail)} (its output: .gate/nightly/{night}-{s.name}.txt). What now?",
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


def wait_unlocked(repo: Path, wait_s: float, poll: float = 60.0) -> bool:
    """True once no live gate run holds ``.gate/run.lock``; False after ``wait_s``."""
    deadline = time.monotonic() + wait_s
    while True:
        try:
            items.check_unlocked(repo)
            return True
        except items.ItemsError:
            if time.monotonic() >= deadline:
                return False
            time.sleep(poll)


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
    started = datetime.now()
    day, night = started.date(), f"{started:%Y%m%d-%H%M%S}"
    if args.dry_run:
        block = night_seeds(day, args.seeds)
        print(
            f"nightly {day.isoformat()}: steps {', '.join(only)}; property at the deep profile; random seeds {block.start} to {block.stop - 1}; "
            f"core modules changed in the 24 hours before now: {', '.join(changed_core_modules(repo, started)) or 'none'}; fuzz tests: {', '.join(fuzz_tests(repo)) or 'none'}"
        )
        return 0
    print(f"nightly {day.isoformat()} started at {started:%H:%M}: {', '.join(only)}", flush=True)
    if wait_unlocked(repo, LOCK_WAIT_S):
        steps = run_night(repo, night, day, args.seeds, only, until=started)
    else:
        held = f"not run: a gate run held .gate/run.lock for the {LOCK_WAIT_S} s the night waits"
        steps = [Step(name, "not run", f"{name}: {held}") for name in only]
    for step in steps:
        print(f"  {step.name}: {step.status}: {step.summary}", flush=True)
    entry = record_night(repo, day, steps, night)
    print(entry["line"])
    print(
        f"written to {items.NIGHTS.as_posix()}; tools/items.py adds it to {items.LOG.as_posix()} and its {len(entry['defects'])} defect(s) to {items.QUEUE.as_posix()} at its next event"
    )
    return 1 if entry["defects"] else 0


if __name__ == "__main__":
    sys.exit(main())
