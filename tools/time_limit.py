"""Run one command under a hard time limit, with a sampled profile of the part that ran (decision 539).

Every timing or benchmark run a session starts runs under a hard limit of at most 40 minutes (``MAX_LIMIT_S``); a
"before" figure of a path known to be slow is capped at 10 minutes (``--limit 600``) and, past the cap, recorded as
a lower bound ("more than 600 s") with the profile of the part that ran. Session PP45 waited five hours on a timing
run it expected to take five minutes (decision 539); this tool is the limit, and ``tools/hooks/time_limit_guard.py``
refuses a background Python run that does not go through it.

    python tools/time_limit.py --limit 600 [--sample 5] [--samples FILE] -- python script.py args...
    python tools/time_limit.py --limit 2400 -- python -m pytest tests/... -q

The child runs in a process group of its own and the whole tree is stopped at the limit (``taskkill /T /F`` on
Windows). A Python child (``python script.py``, ``python -m module``, ``python -c code``) is started through a short
bootstrap that turns on ``faulthandler.dump_traceback_later(sample, repeat=True)``: the stacks are written from
faulthandler's own C watchdog thread, so a sample is taken even while a C extension (the solver, OCCT) holds the
GIL. The tool prints the samples' profile at the end, whether the child finished or was stopped: each function's
share of the samples, inclusive (anywhere on a stack) and innermost. Exit codes: the child's own when it finished;
124 when it was stopped at the limit (as GNU ``timeout``); 2 when the command line is refused.
"""

from __future__ import annotations

import argparse
import collections
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

MAX_LIMIT_S = 2400.0  # decision 539 (a): 40 minutes at most for any timing or benchmark run
BEFORE_CAP_S = 600.0  # decision 539 (a): a "before" figure of a slow path stops at 10 minutes
STOPPED = 124

BOOT = (
    "import faulthandler, os, runpy, sys\n"
    "out = open(sys.argv[1], 'w', encoding='utf-8')\n"
    "faulthandler.dump_traceback_later(float(sys.argv[2]), repeat=True, file=out)\n"
    "args = sys.argv[3:]\n"
    "if args[0] == '-m':\n"
    "    sys.argv = [args[1]] + args[2:]\n"
    "    sys.path.insert(0, os.getcwd())\n"
    "    runpy.run_module(args[1], run_name='__main__', alter_sys=True)\n"
    "elif args[0] == '-c':\n"
    "    sys.argv = ['-c'] + args[2:]\n"
    "    exec(compile(args[1], '<string>', 'exec'), {'__name__': '__main__'})\n"
    "else:\n"
    "    sys.argv = args\n"
    "    sys.path.insert(0, os.path.dirname(os.path.abspath(args[0])))\n"
    "    runpy.run_path(args[0], run_name='__main__')\n"
)

_PYTHON = re.compile(r"(?i)^(.*[\\/])?(python(3(\.\d+)?)?|pythonw)(\.exe)?$")
_FRAME = re.compile(r'^\s+File "(?P<file>[^"]*)", line (?P<line>\d+) in (?P<func>\S+)')
_THREAD = re.compile(r"^(Current thread|Thread) 0x[0-9a-fA-F]+")


class Refused(Exception):
    """A command line this tool will not run, with the sentence that says why."""


def check_limit(limit: float) -> float:
    if not limit > 0:
        raise Refused(f"the limit must be a positive number of seconds, not {limit:g}")
    if limit > MAX_LIMIT_S:
        raise Refused(
            f"a timing or benchmark run is limited to {MAX_LIMIT_S:g} s (40 minutes, decision 539), so --limit "
            f"{limit:g} is refused: cut the run into parts or record a lower bound"
        )
    return limit


def is_python(word: str) -> bool:
    return bool(_PYTHON.match(word.strip("\"'")))


def child_command(command: list[str], samples: Path, sample_s: float) -> list[str]:
    """The command to start: a Python child through the sampling bootstrap, anything else as given."""
    if not command:
        raise Refused("no command was given after --")
    if not is_python(command[0]) or len(command) < 2 or command[1].startswith("-") and command[1] not in ("-m", "-c"):
        return list(command)
    if command[1] in ("-m", "-c") and len(command) < 3:
        raise Refused(f"{command[1]} needs its argument")
    return [command[0], "-c", BOOT, str(samples), f"{sample_s:g}", *command[1:]]


def stop_tree(proc: subprocess.Popen) -> None:
    """Stop the child and every process it started."""
    if proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
    else:  # pragma: no cover - this project runs on Windows (decision 253)
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            proc.kill()
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:  # pragma: no cover
        proc.kill()


def read_samples(text: str) -> list[list[tuple[str, int, str]]]:
    """Each sampled thread's stack, innermost frame first, as (file, line, function)."""
    stacks: list[list[tuple[str, int, str]]] = []
    current: list[tuple[str, int, str]] | None = None
    for line in text.splitlines():
        if _THREAD.match(line):
            current = []
            stacks.append(current)
            continue
        m = _FRAME.match(line)
        if m and current is not None:
            current.append((m["file"], int(m["line"]), m["func"]))
        elif not line.strip():
            current = None
    return [s for s in stacks if s]


def profile(text: str, rows: int = 12) -> list[str]:
    """The samples' profile in plain lines: inclusive and innermost shares per function."""
    stacks = read_samples(text)
    if not stacks:
        return ["profile: no samples (the run ended before the first sample, or the child is not Python)"]
    total = len(stacks)
    inclusive: collections.Counter[str] = collections.Counter()
    innermost: collections.Counter[str] = collections.Counter()
    for stack in stacks:
        names = [f"{func} ({Path(file).name}:{line})" for file, line, func in stack]
        innermost[names[0]] += 1
        for name in {f"{func} ({Path(file).name})" for file, _, func in stack}:
            inclusive[name] += 1
    out = [f"profile: {total} sampled stack(s); share of samples, inclusive (anywhere on the stack):"]
    out += [f"  {100.0 * n / total:5.1f} %  {name}" for name, n in inclusive.most_common(rows)]
    out.append("innermost frame (where the time went):")
    out += [f"  {100.0 * n / total:5.1f} %  {name}" for name, n in innermost.most_common(rows)]
    return out


def run(command: list[str], limit: float, sample_s: float, samples: Path | None = None, echo=print) -> int:
    """Run ``command`` under ``limit`` seconds; print the outcome and the profile; return the exit code."""
    check_limit(limit)
    if not sample_s > 0:
        raise Refused(f"the sample interval must be a positive number of seconds, not {sample_s:g}")
    own = samples is None
    if own:
        fd, name = tempfile.mkstemp(prefix="time-limit-", suffix=".txt")
        os.close(fd)
        samples = Path(name)
    argv = child_command(command, samples, sample_s)
    flags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
    start = time.perf_counter()
    proc = subprocess.Popen(argv, creationflags=flags, start_new_session=os.name != "nt")
    try:
        code = proc.wait(timeout=limit)
        stopped = False
    except subprocess.TimeoutExpired:
        stop_tree(proc)
        code, stopped = STOPPED, True
    except BaseException:
        stop_tree(proc)
        raise
    elapsed = time.perf_counter() - start
    try:
        text = samples.read_text(encoding="utf-8", errors="replace")
    except OSError:
        text = ""
    if stopped:
        echo(f"time_limit: past the limit: stopped after {elapsed:.1f} s; record a lower bound: more than {limit:g} s (decision 539)")
    else:
        echo(f"time_limit: finished in {elapsed:.1f} s (limit {limit:g} s), exit code {code}")
    for line in profile(text):
        echo(line)
    if own:
        try:
            samples.unlink()
        except OSError:
            pass
    return code


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" not in argv:
        print("time_limit: give the command after --, e.g. time_limit.py --limit 600 -- python script.py", file=sys.stderr)
        return 2
    cut = argv.index("--")
    parser = argparse.ArgumentParser(prog="time_limit.py", description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--limit",
        type=float,
        required=True,
        help=f"seconds before the run is stopped, at most {MAX_LIMIT_S:g} (decision 539); {BEFORE_CAP_S:g} for a 'before' figure of a slow path",
    )
    parser.add_argument("--sample", type=float, default=5.0, help="seconds between two sampled stacks (default 5)")
    parser.add_argument("--samples", type=Path, help="keep the raw sampled stacks in this file")
    args = parser.parse_args(argv[:cut])
    try:
        return run(argv[cut + 1 :], args.limit, args.sample, args.samples)
    except Refused as exc:
        print(f"time_limit: {exc}.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
