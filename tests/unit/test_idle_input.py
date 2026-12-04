"""Decision 215's idle-input check (chunk 6b item M-H): ``tools/idle_input.py``, which the gate's ``full`` and ``screen``
and the hands-on driver wait on before real input.

Headless: the wait runs against a fake clock, a fake last-input time and a ``.gate/dwayne-here`` under ``tmp_path``;
one test reads Windows' own last-input time and tick clock (no input is sent)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def load(name: str):
    """A tool module loaded from its file, entered in ``sys.modules`` first (KB B14)."""
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


idle_input = load("idle_input")


class World:
    """A clock in seconds, the last input's time on it, and what the wait says; ``sleep`` moves the clock on and runs
    whatever ``events`` holds for the time reached (input, the file written or removed)."""

    def __init__(self, now: float, last_input: float, events: dict | None = None) -> None:
        self.now, self.last_input, self.events, self.said, self.slept = now, last_input, dict(events or {}), [], 0

    def age(self) -> float:
        return self.now - self.last_input

    def sleep(self, seconds: float) -> None:
        self.slept += 1
        self.now += seconds
        for at in sorted(t for t in self.events if t <= self.now):
            self.events.pop(at)(self)

    def wait(self, path: Path) -> float:
        return idle_input.wait_for_quiet(path=path, age=self.age, sleep=self.sleep, clock=lambda: self.now, say=self.said.append)


def test_a_pc_left_alone_for_5_minutes_starts_real_input_at_once_and_says_nothing(tmp_path):
    world = World(now=1000.0, last_input=700.0)
    assert world.wait(tmp_path / "dwayne-here") == 0.0
    assert world.slept == 0 and world.said == [], world.said


def test_the_wait_lasts_until_5_minutes_after_the_last_input_and_says_so_once_a_minute(tmp_path):
    world = World(now=10.0, last_input=0.0)
    assert world.wait(tmp_path / "dwayne-here") == 290.0
    waiting = [line for line in world.said if "waits for 5 min 0 s with no mouse or keyboard input" in line]
    assert len(waiting) == 5, world.said  # at 10 s, then 70, 130, 190 and 250 s
    assert "the last input 10 s ago" in waiting[0] and "the last input 4 min 10 s ago" in waiting[-1], waiting
    assert world.said[-1].endswith("real input goes on after 4 min 50 s of waiting."), world.said[-1]


def test_input_during_the_wait_starts_the_5_minutes_again(tmp_path):
    def touched(world):
        world.last_input = world.now

    world = World(now=0.0, last_input=0.0, events={200.0: touched})
    assert world.wait(tmp_path / "dwayne-here") == 500.0


def test_dwayne_here_holds_real_input_however_long_the_pc_has_been_left_alone(tmp_path):
    here = tmp_path / "dwayne-here"
    here.write_text("", encoding="utf-8")
    world = World(now=4000.0, last_input=0.0, events={4400.0: lambda _world: here.unlink()})
    assert world.wait(here) == 400.0
    assert ".gate/dwayne-here is there" in world.said[0] and "python tools/idle_input.py away" in world.said[0], world.said


def test_the_tick_clock_is_read_across_its_32_bit_wrap():
    assert idle_input.elapsed_ms(0xFFFFFF00, 0x100) == 0x200
    assert idle_input.elapsed_ms(0x100, 0x80) == 0, "a later reading a little before the earlier one is no time, not 49 days"


def test_input_after_the_run_s_own_is_told_from_the_run_s_own_across_the_wrap(monkeypatch):
    mark = 0xFFFFFF00  # the run's own last input, just before the clock wraps
    for stamp, outside in ((0xFFFFFF00 + 100, False), (0xFFFFFF00 + 300, True), (0x1000, True), (0xFFFFFE00, False)):
        monkeypatch.setattr(idle_input, "last_input_tick", lambda stamp=stamp: stamp)
        assert idle_input.input_after(mark) is outside, (hex(stamp), outside)


def test_windows_gives_the_last_input_time_on_its_own_tick_clock():
    """Windows' own reading, no input sent: the last input is not after now, and the age is that span in seconds."""
    last, now = idle_input.last_input_tick(), idle_input.tick()
    assert (now - last) % (1 << 32) < (1 << 31), f"the last input ({last}) reads as after now ({now})"
    assert idle_input.input_age_s() >= (now - last) % (1 << 32) / 1000.0 - 0.001


def test_here_and_away_write_and_remove_the_file_and_status_reads_it(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(idle_input, "HERE", tmp_path / ".gate" / "dwayne-here")
    monkeypatch.setattr(idle_input, "input_age_s", lambda: 75.0)
    assert idle_input.main(["here"]) == 0 and idle_input.HERE.is_file()
    assert "is there." in capsys.readouterr().out
    assert idle_input.main(["away"]) == 0 and not idle_input.HERE.exists()
    out = capsys.readouterr().out
    assert "The last mouse or keyboard input 1 min 15 s ago; .gate/dwayne-here is absent." in out, out


def test_as_the_gate_s_plugin_it_holds_the_next_test_only_while_dwayne_here_is_there(tmp_path, monkeypatch):
    waits = []
    monkeypatch.delenv(idle_input.HOLDS_VAR, raising=False)  # run inside a real gate, this process names that gate's holds file
    monkeypatch.setattr(idle_input, "HERE", tmp_path / "dwayne-here")
    monkeypatch.setattr(idle_input, "wait_for_quiet", lambda **kwargs: waits.append(kwargs) or 0.0)
    idle_input.pytest_runtest_setup(None)
    assert waits == []
    idle_input.HERE.write_text("", encoding="utf-8")
    idle_input.pytest_runtest_setup(None)
    assert len(waits) == 1, waits
