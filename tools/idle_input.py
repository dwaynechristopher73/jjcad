"""Decision 215's idle-input check (chunk 6b item M-H): real input starts only once 5 minutes pass with no mouse or
keyboard input, and ``.gate/dwayne-here`` pauses it.

It replaced two countdowns: the gate's 30 seconds before ``full`` and ``screen`` (``tools/gate.py``) and the hands-on
scripts' 5 seconds before their first input (``tools/handson/driver.py``). Windows keeps the time of the session's last
mouse or keyboard input (``GetLastInputInfo``, on the ``GetTickCount`` millisecond clock); a wait reads it once a second
until it is 300 s old and ``.gate/dwayne-here`` is absent, and once the file has been there, until 300 s have passed
with no input since it went (item M-R33: a pause ended while the PC sat idle still leaves it 5 minutes). Input a program sends (pyautogui's) counts as input too, so
the hands-on driver tells its own from Dwayne's by time: input stamped more than ``SLACK_MS`` after the driver's own
last input came from outside the run (``input_after``).

    python tools/idle_input.py status   the last input's age and whether .gate/dwayne-here is there
    python tools/idle_input.py here     write .gate/dwayne-here: real input pauses (the gate's next test, a script's next input)
    python tools/idle_input.py away     remove it: a paused run goes on once 5 minutes pass with no input

Loaded as a pytest plugin (``-p tools.idle_input``, by the gate's ``full`` and ``screen``, and by ``quick`` when its run
reaches a UI test, decision 261), it holds each test while ``.gate/dwayne-here`` is there: a test already running
finishes, the next starts after the wait. Each hold is written, as it starts and as it ends, to the file the gate names
in ``JJCAD_GATE_HOLDS`` (item M-R17), so the gate can add every per-test hold to its start wait and say so once their
sum passes 20 minutes; the hold itself is unchanged. In a run across pytest-xdist's workers (item M-R25) every worker holds
its own next test, so no test starts while the file is there; each writes its holds to a file of its own beside the gate's
(``worker_holds``: two processes adding to one file can lose a line), and the gate counts the time any of them waited once.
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


def waiting_line(present: bool, age_s: float, quiet_s: float, gone_s: float | None = None) -> str:
    """What a wait says, at its start and once a minute while it lasts; ``gone_s``, the seconds since
    ``.gate/dwayne-here`` went during this wait (item M-R33)."""
    if present:
        return f"Idle-input check (decision 215): real input waits while .gate/dwayne-here is there (`python tools/idle_input.py away` removes it); the last input {_span(age_s)} ago."
    if gone_s is not None:
        return f"Idle-input check (decision 215): .gate/dwayne-here went {_span(gone_s)} ago; real input waits for {_span(quiet_s)} with no mouse or keyboard input from then; the last input {_span(age_s)} ago."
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
    parts: dict | None = None,
    seen: bool = False,
) -> float:
    """Return once ``.gate/dwayne-here`` is absent and the last mouse or keyboard input is ``quiet_s`` old: at once when
    both hold, else after polling every ``poll_s``. Once the file has been seen there, its going starts the quiet time
    again (item M-R33, S312, decision 574 (c)): real input then waits ``quiet_s`` with no input counted from the moment it
    went, as at the gate's start, so a pause ended from away from the PC (the file removed while the PC sat idle under
    it) still leaves the PC 5 minutes before the next real input. Says why it waits at its start, when the file goes and
    once a minute, and when it ends. Returns the seconds it waited; ``parts``, when given, gets the two waits: ``paused``,
    the seconds until the file went (0.0 when it was never there), and ``quiet``, the rest. ``seen``: the caller has just
    seen the file there (the gate's plugin), so a going before the first poll still counts (the check's round 1, note 10)."""
    age = input_age_s if age is None else age
    sleep = time.sleep if sleep is None else sleep
    clock = time.monotonic if clock is None else clock
    start = clock()
    said_at: float | None = None
    gone_at: float | None = None  # when the file was seen gone, once it had been seen there
    while True:
        present = here(path)
        now = clock()
        if present:
            seen, gone_at = True, None
        elif seen and gone_at is None:
            gone_at = now
            say(f"Idle-input check (decision 215): .gate/dwayne-here is gone after {_span(now - start)}; real input waits for {_span(quiet_s)} with no mouse or keyboard input from now, as at the gate's start.")
            said_at = now
        last = age()
        idle = last if gone_at is None else min(last, now - gone_at)
        if not present and idle >= quiet_s:
            waited = now - start
            paused = 0.0 if gone_at is None else gone_at - start
            if parts is not None:
                parts.update(paused=paused, quiet=waited - paused)
            if said_at is not None:
                held = f" ({_span(paused)} while .gate/dwayne-here was there, {_span(waited - paused)} of quiet after it went)" if gone_at is not None else ""
                say(f"Idle-input check (decision 215): {_span(idle)} with no mouse or keyboard input; real input goes on after {_span(waited)} of waiting{held}.")
            return waited
        if said_at is None or now - said_at >= say_every_s:
            say(waiting_line(present, last, quiet_s, None if gone_at is None else now - gone_at))
            said_at = now
        sleep(poll_s)


def worker_holds(path: Path, worker: str) -> Path:
    """The holds file of one pytest-xdist worker, beside the gate's own (``tools/gate.py``'s ``read_holds`` reads both)."""
    return path.with_name(f"{path.stem}.{worker}{path.suffix}")


def note_hold(test: str, start: float, seconds: float | None = None, parts: dict | None = None, worker: str = "") -> None:
    """Item M-R17: one line in the gate's holds file (``JJCAD_GATE_HOLDS``), none when the run has no such file: a hold
    as it starts (``start``, on ``time.time``'s clock), then again with the ``seconds`` it lasted and, from item M-R33,
    its two waits (``parts``: ``paused`` while ``.gate/dwayne-here`` was there, ``quiet`` after it went)."""
    path = os.environ.get(HOLDS_VAR)
    if not path:
        return
    entry = {"test": test, "start": start, **({} if seconds is None else {"seconds": round(seconds, 3)})}
    entry.update({key: round(value, 3) for key, value in (parts or {}).items()})
    if worker:
        path = str(worker_holds(Path(path), worker))
    try:
        with open(path, "a", encoding="utf-8") as stream:
            stream.write(json.dumps(entry) + "\n")
    except OSError:
        pass  # the log is the gate's to read; a file it cannot be written to never fails the test the hold is for


def pytest_runtest_setup(item) -> None:
    """The gate's ``full`` and ``screen`` levels and a ``quick`` that reaches a UI test: while ``.gate/dwayne-here`` is
    there the next test waits for it to go and for 5 minutes with no input (the level's start waited the same way,
    ``tools/gate.py``); once it goes, the 5 minutes count from its going (item M-R33). The hold is written to the gate's
    holds file as it starts and as it ends (item M-R17), its end with both waits."""
    if here():
        test, start, parts = getattr(item, "nodeid", ""), time.time(), {}
        worker = getattr(getattr(item, "config", None), "workerinput", {}).get("workerid", "")
        note_hold(test, start, worker=worker)
        # a worker's own output goes nowhere (execnet's channel has its place): the gate says its holds (Waits.say_holds)
        held = wait_for_quiet(say=lambda line: print(f"\n{line}", file=sys.__stdout__, flush=True), parts=parts, seen=True)
        note_hold(test, start, held, parts, worker)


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
