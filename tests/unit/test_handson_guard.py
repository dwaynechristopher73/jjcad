"""Every chunk's hands-on script runs with the input guard on (Phase 2 chunk 6 item T3; its first review, findings 2
and 3; KB B10): each ``main`` (Phase 1's ``chunk5`` and ``p2c1`` to ``p2c5``, each app of ``chunk5`` too) starts its
input through ``driver.start_input``, so its steps run with the guard on, a refusal stops the run with the "STOPPED by
the input guard" line ``--all`` reads from ``summary.json``, the guard is off once ``main`` returns, and with
``--no-countdown`` (every chunk of ``--all``) the title bar gets one click, never two in a row (a double-click
maximizes or restores the window).

Headless and with no real input possible: the scripts are imported afresh against a fake ``pyautogui`` module (the
runner installs no ``handson`` extra), the app is a fake, each script's steps are one probe step, and its report goes
to ``tmp_path``."""

from __future__ import annotations

import importlib
import json
import sys
import time
import types
from collections import namedtuple
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
CHUNKS = ("chunk5", "p2c1", "p2c2", "p2c3", "p2c4", "p2c5")
APP_PID = 4242
INPUT = (
    "click", "doubleClick", "tripleClick", "rightClick", "middleClick", "mouseDown", "mouseUp", "dragTo", "drag", "scroll",
    "hscroll", "vscroll", "press", "hotkey", "write", "typewrite", "keyDown", "keyUp", "moveTo", "moveRel", "dragRel",
)  # fmt: skip


def fake_pyautogui(sent: list) -> types.ModuleType:
    """A stand-in for pyautogui whose input functions only record their call."""
    fake = types.ModuleType("pyautogui")

    class FailSafeException(Exception):
        pass

    fake.FailSafeException = FailSafeException
    fake.FAILSAFE, fake.PAUSE = True, 0.05
    size = namedtuple("Size", "width height")
    fake.size = lambda: size(1366, 768)
    fake.position = lambda: (683, 384)
    for name in INPUT:
        setattr(fake, name, lambda *args, _name=name, **kwargs: sent.append(_name))
    return fake


class Scripts:
    """The driver and the six chunk scripts imported against the fake, with a fake app and one probe step each."""

    def __init__(self, tmp_path: Path, monkeypatch) -> None:
        self.events: list[tuple] = []  # ("activate", tag), ("countdown",), ("close", tag, the guard's pid then)
        self.guard_seen: list = []  # the guard's pid in each probe step
        self.apps: list = []
        self.sent: list[str] = []
        self.stop = False
        sys.modules["pyautogui"] = fake_pyautogui(self.sent)
        self.driver = importlib.import_module("handson.driver")
        self.modules = {c: importlib.import_module(f"handson.{c}") for c in CHUNKS}
        driver, scripts = self.driver, self
        monkeypatch.setattr(driver, "foreground_owner", lambda: (APP_PID, "Untitled - JJ CAD 0.0.1"))
        monkeypatch.setattr(driver, "countdown", lambda seconds=5: scripts.events.append(("countdown",)))
        monkeypatch.setattr(time, "sleep", lambda seconds: None)

        class FakeApp:
            def __init__(self, args, tag, preferences=None) -> None:
                self.tag, self.rects, self.guarded_pid = tag, {}, 0
                self.data_dir = tmp_path / f"app_{len(scripts.apps)}"
                self.data_dir.mkdir()
                self.proc = types.SimpleNamespace(pid=1, poll=lambda: None, returncode=None)
                scripts.apps.append(self)

            def wait_ready(self, timeout: float = 60.0) -> dict:
                return {}

            def activate(self) -> None:
                scripts.events.append(("activate", self.tag))

            def read(self) -> dict:
                return {}

            def close(self) -> None:
                scripts.events.append(("close", self.tag, driver._GUARDED.get("pid")))

        def probe(*_args) -> None:
            scripts.guard_seen.append(driver._GUARDED.get("pid"))
            if scripts.stop:
                raise driver.OutsideApp("the test's refusal")

        big = tmp_path / "big.step"
        big.write_text("a stand-in, never read", encoding="utf-8")
        for chunk, module in self.modules.items():
            monkeypatch.setattr(module, "App", FakeApp)
            monkeypatch.setattr(module, "OUT_DIR", tmp_path / "handson_out" / chunk)
            if hasattr(module, "SAMPLE_STEPS"):
                monkeypatch.setattr(module, "SAMPLE_STEPS", {1: probe})
            else:
                monkeypatch.setattr(module, "ALL_STEPS", {0: probe})
        monkeypatch.setattr(self.modules["p2c5"], "ORDER", [0])
        monkeypatch.setattr(self.modules["chunk5"], "step_12", probe)
        monkeypatch.setattr(self.modules["chunk5"], "big_part_timing", probe)
        monkeypatch.setattr(self.modules["chunk5"], "DEFAULT_BIG", big)

    def run(self, chunk: str, argv: list[str]) -> dict:
        self.modules[chunk].main(argv)
        return json.loads((self.modules[chunk].OUT_DIR / "summary.json").read_text(encoding="utf-8"))


@pytest.fixture
def scripts(tmp_path, monkeypatch):
    """The scripts against the fake pyautogui; every ``handson`` module and pyautogui put back as they were after."""
    monkeypatch.syspath_prepend(str(REPO / "tools"))
    kept = {k: v for k, v in sys.modules.items() if k == "pyautogui" or k == "handson" or k.startswith("handson.")}
    for name in kept:
        del sys.modules[name]
    try:
        yield Scripts(tmp_path, monkeypatch)
    finally:
        for name in [k for k in sys.modules if k == "pyautogui" or k == "handson" or k.startswith("handson.")]:
            del sys.modules[name]
        sys.modules.update(kept)


@pytest.mark.parametrize("chunk", CHUNKS)
def test_every_step_runs_with_the_input_guard_on_and_one_title_bar_click_without_the_countdown(scripts, chunk):
    summary = scripts.run(chunk, ["--no-countdown"])
    apps = [a.tag for a in scripts.apps]
    assert scripts.guard_seen and all(pid == APP_PID for pid in scripts.guard_seen), f"{chunk}: a step ran with the guard {scripts.guard_seen} (apps {apps})"
    assert len(scripts.guard_seen) == (3 if chunk == "chunk5" else 1), scripts.guard_seen  # chunk5: the sample, two_boxes and the big part
    for tag in apps:
        clicks = [e for e in scripts.events if e == ("activate", tag)]
        assert len(clicks) == 1, f"{chunk}: {len(clicks)} title-bar clicks for the {tag} app with --no-countdown: {scripts.events}"
    assert ("countdown",) not in scripts.events
    assert scripts.driver._GUARDED == {}, f"{chunk}: the input guard is still on after main returned"
    assert summary["stopped"] == "", summary


@pytest.mark.parametrize("chunk", CHUNKS)
def test_a_refusal_by_the_input_guard_stops_the_run_and_says_so_in_its_summary(scripts, chunk):
    scripts.stop = True
    summary = scripts.run(chunk, ["--no-countdown"])
    assert summary["stopped"].startswith("STOPPED by the input guard: the test's refusal"), f"{chunk}: {summary['stopped']!r}"
    assert len(scripts.guard_seen) == 1 and len(scripts.apps) == 1, f"{chunk}: the run went on after the refusal ({[a.tag for a in scripts.apps]})"
    assert scripts.driver._GUARDED == {}


@pytest.mark.parametrize("chunk", CHUNKS)
def test_with_the_countdown_the_second_title_bar_click_comes_after_it(scripts, chunk):
    scripts.run(chunk, [])
    first = scripts.apps[0].tag
    assert scripts.events[:3] == [("activate", first), ("countdown",), ("activate", first)], f"{chunk}: {scripts.events}"
    assert scripts.guard_seen and all(pid == APP_PID for pid in scripts.guard_seen)
