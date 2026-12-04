"""Decision 215's idle-input check (chunk 6b item M-H): real input starts only once 5 minutes pass with no mouse or
keyboard input, and ``.gate/dwayne-here`` pauses it.

It replaced two countdowns: the gate's 30 seconds before ``full`` and ``screen`` (``tools/gate.py``) and the hands-on
scripts' 5 seconds before their first input (``tools/handson/driver.py``). Windows keeps the time of the session's last
mouse or keyboard input (``GetLastInputInfo``, on the ``GetTickCount`` millisecond clock); a wait reads it once a second
until it is 300 s old and ``.gate/dwayne-here`` is absent. Input a program sends (pyautogui's) counts as input too, so
the hands-on driver tells its own from Dwayne's by time: input stamped more than ``SLACK_MS`` after the driver's own
last input came from outside the run (``input_after``).

    python tools/idle_input.py status   the last input's age and whether .gate/dwayne-here is there
    python tools/idle_input.py here     write .gate/dwayne-here: real input pauses (the gate's next test, a script's next input)
    python tools/idle_input.py away     remove it: a paused run goes on once 5 minutes pass with no input

Loaded as a pytest plugin (``-p tools.idle_input``, by the gate's ``full`` and ``screen``, and by ``quick`` when its run
reaches a UI test, decision 261), it holds each test while ``.gate/dwayne-here`` is there: a test already running
finishes, the next starts after the wait. Each hold is written, as it starts and as it ends, to the file the gate names
in ``JJCAD_GATE_HOLDS`` (item M-R17), so the gate can add every per-test hold to its start wait and say so once their
sum passes 20 minutes; the hold itself is unchanged.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import sys
import time
from collections.abc import Callable
from ctypes import wintypes
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
HERE = REPO / ".gate" / "dwayne-here"
QUIET_S = 300  # decision 215: 5 minutes with no mouse or keyboard input
SLACK_MS = 250  # input stamped this soon after the run's own last input is the run's own (Windows' input thread lags it)
POLL_S = 1.0
SAY_EVERY_S = 60.0
_WRAP = 1 << 32  # the tick clock is 32 bits of milliseconds: it wraps after 49.7 days
HOLDS_VAR = "JJCAD_GATE_HOLDS"  # item M-R17: the gate's file for this run's per-test holds (tools/gate.py's HOLDS_VAR)


class _LastInputInfo(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def _user32():
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.GetLastInputInfo.argtypes = [ctypes.POINTER(_LastInputInfo)]
    user32.GetLastInputInfo.restype = wintypes.BOOL
    return user32


def tick() -> int:
    """Windows' millisecond clock (``GetTickCount``), the one ``last_input_tick`` is stamped on."""
    kernel32 = ctypes.WinDLL("kernel32")
    kernel32.GetTickCount.restype = wintypes.DWORD
    return int(kernel32.GetTickCount())


def last_input_tick() -> int:
    """When the session's last mouse or keyboard input came, on ``tick``'s clock (``GetLastInputInfo``)."""
    info = _LastInputInfo(ctypes.sizeof(_LastInputInfo), 0)
    if not _user32().GetLastInputInfo(ctypes.byref(info)):
        raise OSError(f"Windows did not give the last input's time (GetLastInputInfo, error {ctypes.get_last_error()})")
    return int(info.dwTime)


def elapsed_ms(earlier: int, later: int) -> int:
    """Milliseconds from ``earlier`` to ``later`` on the 32-bit tick clock, across its wrap; a ``later`` a little before
    ``earlier`` (read in the other order) is 0."""
    span = (later - earlier) % _WRAP
    return 0 if span >= _WRAP // 2 else span


def input_age_s() -> float:
    """Seconds since the last mouse or keyboard input."""
    last = last_input_tick()
    return elapsed_ms(last, tick()) / 1000.0


def input_after(mark: int, slack_ms: int = SLACK_MS) -> bool:
    """Whether input came more than ``slack_ms`` after ``mark``, a ``tick`` read after the run's own last input."""
    span = (last_input_tick() - mark) % _WRAP
    return slack_ms < span < _WRAP // 2


def here(path: Path | None = None) -> bool:
    """Whether ``.gate/dwayne-here`` is there."""
    return (HERE if path is None else path).exists()


def _span(seconds: float) -> str:
    whole = int(seconds)
    return f"{whole // 60} min {whole % 60} s" if whole >= 60 else f"{whole} s"


def waiting_line(present: bool, age_s: float, quiet_s: float) -> str:
    """What a wait says, at its start and once a minute while it lasts."""
    if present:
        return f"Idle-input check (decision 215): real input waits while .gate/dwayne-here is there (`python tools/idle_input.py away` removes it); the last input {_span(age_s)} ago."
    return f"Idle-input check (decision 215): real input waits for {_span(quiet_s)} with no mouse or keyboard input; the last input {_span(age_s)} ago."


def wait_for_quiet(
    quiet_s: float = QUIET_S,
    *,
    path: Path | None = None,
    age: Callable[[], float] | None = None,
    sleep: Callable[[float], None] | None = None,
    clock: Callable[[], float] | None = None,
    say: Callable[[str], None] = print,
    poll_s: float = POLL_S,
    say_every_s: float = SAY_EVERY_S,
) -> float:
    """Return once ``.gate/dwayne-here`` is absent and the last mouse or keyboard input is ``quiet_s`` old: at once when
    both hold, else after polling every ``poll_s``. Says why it waits at its start and once a minute, and when it ends.
    Returns the seconds it waited."""
    age = input_age_s if age is None else age
    sleep = time.sleep if sleep is None else sleep
    clock = time.monotonic if clock is None else clock
    start = clock()
    said_at: float | None = None
    while True:
        present = here(path)
        idle = age()
        if not present and idle >= quiet_s:
            waited = clock() - start
            if said_at is not None:
                say(f"Idle-input check (decision 215): {_span(idle)} with no mouse or keyboard input; real input goes on after {_span(waited)} of waiting.")
            return waited
        now = clock()
        if said_at is None or now - said_at >= say_every_s:
            say(waiting_line(present, idle, quiet_s))
            said_at = now
        sleep(poll_s)


def note_hold(test: str, start: float, seconds: float | None = None) -> None:
    """Item M-R17: one line in the gate's holds file (``JJCAD_GATE_HOLDS``), none when the run has no such file: a hold
    as it starts (``start``, on ``time.time``'s clock), then again with the ``seconds`` it lasted."""
    path = os.environ.get(HOLDS_VAR)
    if not path:
        return
    entry = {"test": test, "start": start, **({} if seconds is None else {"seconds": round(seconds, 3)})}
    try:
        with open(path, "a", encoding="utf-8") as stream:
            stream.write(json.dumps(entry) + "\n")
    except OSError:
        pass  # the log is the gate's to read; a file it cannot be written to never fails the test the hold is for


def pytest_runtest_setup(item) -> None:
    """The gate's ``full`` and ``screen`` levels and a ``quick`` that reaches a UI test: while ``.gate/dwayne-here`` is
    there the next test waits for it to go and for 5 minutes with no input (the level's start waited the same way,
    ``tools/gate.py``); the hold is written to the gate's holds file as it starts and as it ends (item M-R17)."""
    if here():
        test, start = getattr(item, "nodeid", ""), time.time()
        note_hold(test, start)
        held = wait_for_quiet(say=lambda line: print(f"\n{line}", file=sys.__stdout__, flush=True))
        note_hold(test, start, held)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="idle_input.py", description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=("status", "here", "away"), help="status: read; here: pause real input; away: let it go on")
    args = parser.parse_args(argv)
    if args.action == "here":
        HERE.parent.mkdir(parents=True, exist_ok=True)
        HERE.write_text(f"written {time.strftime('%Y-%m-%d %H:%M:%S')} by tools/idle_input.py here\n", encoding="utf-8")
        print(f".gate/dwayne-here written: real input pauses until `python tools/idle_input.py away` and then {_span(QUIET_S)} with no input.")
    elif args.action == "away":
        HERE.unlink(missing_ok=True)
        print(f".gate/dwayne-here removed: a paused run goes on after {_span(QUIET_S)} with no mouse or keyboard input.")
    print(f"The last mouse or keyboard input {_span(input_age_s())} ago; .gate/dwayne-here " + ("is there." if here() else "is absent."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
