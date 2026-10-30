"""The hands-on scripts' start and ``--all`` (Phase 2 chunk 6 item T3; its first review, findings 2 to 6; KB B10).

Every chunk's script runs with the input guard on: each ``main`` (Phase 1's ``chunk5`` and ``p2c1`` to ``p2c5``, each
app of ``chunk5`` too) starts its input through ``driver.start_input``, so its steps run with the guard on, a refusal
stops the run with the "STOPPED by the input guard" line ``--all`` reads from ``summary.json``, the guard is off once
``main`` returns, and with ``--no-countdown`` (every chunk of ``--all``) the title bar gets one click, never two in a
row (a double-click maximizes or restores the window). ``driver.run_all`` runs the chunks in order, resumes with the
earlier run's rows, stops the whole run at a stopped chunk, records a script that raised and goes on, refuses
``--steps`` and writes its table in every case. p2c5's finalized report shows an unread view that matches its golden
as PASS in its row as in its Totals.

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


# ---------------------------------------------------------------------------- --all (findings 4 and 5)
P2 = ["p2c1", "p2c2", "p2c3", "p2c4", "p2c5"]


def fake_mains(scripts, monkeypatch, tmp_path, outcome: dict | None = None):
    """Each chunk's ``main`` replaced by one that records its call and writes a summary (one PASS and one FAIL step,
    one NEW-VIEW view), or stops (a string) or raises (an exception) as ``outcome`` says for that chunk."""
    out_root = tmp_path / "handson_out"
    monkeypatch.setattr(scripts.driver, "OUT_ROOT", out_root)
    calls: list[tuple[str, list[str]]] = []

    for chunk, module in scripts.modules.items():

        def main(argv, _chunk=chunk):
            calls.append((_chunk, list(argv)))
            what = (outcome or {}).get(_chunk, "")
            if isinstance(what, BaseException):
                raise what
            (out_root / _chunk).mkdir(parents=True, exist_ok=True)
            view = {"name": f"{_chunk}.step_00", "state": "NEW-VIEW", "figures": {}, "reason": "no approved golden"}
            scripts.driver.report.write_summary(out_root / _chunk, _chunk, ["PASS", "FAIL"], [view], what)
            return 0

        monkeypatch.setattr(module, "main", main)
    return calls, out_root


def table(out_root: Path) -> dict[str, str]:
    text = (out_root / "all" / "REPORT.md").read_text(encoding="utf-8")
    return {line.split(" | ")[0].lstrip("| ").split(" (")[0]: line for line in text.splitlines() if line.startswith("| ") and not line.startswith("| Chunk")}


def test_all_runs_every_chunk_in_order_each_without_its_own_countdown_and_writes_one_table(scripts, monkeypatch, tmp_path):
    calls, out_root = fake_mains(scripts, monkeypatch, tmp_path)
    assert scripts.driver.run_all("p2c1", False, ["--no-countdown"], countdown_first=True) == 0
    assert [c for c, _argv in calls] == P2 and all(argv == ["--no-countdown"] for _c, argv in calls), calls
    assert scripts.events.count(("countdown",)) == 1  # one countdown for the whole run
    rows = table(out_root)
    assert list(rows) == [*P2, "**all**"] and rows["**all**"].startswith("| **all** | 5 | 5 | 0 | 0 | 0 | 5 |"), rows


def test_all_with_phase1_runs_chunk5_first_and_a_resume_keeps_the_earlier_rows_without_running_them(scripts, monkeypatch, tmp_path):
    calls, out_root = fake_mains(scripts, monkeypatch, tmp_path)
    assert scripts.driver.run_all("p2c1", True, [], countdown_first=False) == 0
    assert [c for c, _a in calls] == ["chunk5", *P2]
    calls.clear()
    assert scripts.driver.run_all("p2c3", True, [], countdown_first=False) == 0
    assert [c for c, _a in calls] == ["p2c3", "p2c4", "p2c5"], "a resume ran an earlier chunk (or chunk5)"
    rows = table(out_root)
    assert list(rows) == ["chunk5", *P2, "**all**"], rows
    assert all("(from the earlier run)" in rows[c] for c in ("chunk5", "p2c1", "p2c2")), rows
    assert not any("earlier" in rows[c] for c in ("p2c3", "p2c4", "p2c5")), rows


def test_all_stops_the_whole_run_at_a_chunk_the_input_guard_stopped(scripts, monkeypatch, tmp_path):
    calls, out_root = fake_mains(scripts, monkeypatch, tmp_path, {"p2c2": "STOPPED by the input guard: the window in front is 'Settings'."})
    assert scripts.driver.run_all("p2c1", False, [], countdown_first=False) == 1
    assert [c for c, _a in calls] == ["p2c1", "p2c2"]
    rows = table(out_root)
    assert "(stopped: STOPPED by the input guard" in rows["p2c2"] and "p2c3" not in rows, rows


def test_all_records_a_script_that_raised_and_goes_on_but_a_fail_safe_stops_it(scripts, monkeypatch, tmp_path):
    calls, out_root = fake_mains(scripts, monkeypatch, tmp_path, {"p2c2": RuntimeError("the app window did not appear in time")})
    assert scripts.driver.run_all("p2c1", False, [], countdown_first=False) == 1
    assert [c for c, _a in calls] == P2, "the run stopped at a chunk that raised"
    assert "(failed: the script raised RuntimeError('the app window did not appear in time'))" in table(out_root)["p2c2"]
    calls, out_root = fake_mains(scripts, monkeypatch, tmp_path, {"p2c3": scripts.driver.OutsideApp("the window in front is 'Settings'")})
    assert scripts.driver.run_all("p2c1", False, [], countdown_first=False) == 1
    assert [c for c, _a in calls] == ["p2c1", "p2c2", "p2c3"], "the run went on after a fail-safe stop"
    rows = table(out_root)
    assert "(stopped: OutsideApp: the window in front is 'Settings')" in rows["p2c3"] and "p2c4" not in rows, rows


def test_all_writes_its_table_when_the_run_is_interrupted_and_refuses_steps(scripts, monkeypatch, tmp_path):
    calls, out_root = fake_mains(scripts, monkeypatch, tmp_path, {"p2c2": KeyboardInterrupt()})
    with pytest.raises(KeyboardInterrupt):
        scripts.driver.run_all("p2c1", False, [], countdown_first=False)
    text = (out_root / "all" / "REPORT.md").read_text(encoding="utf-8")
    assert "| p2c1 |" in text and "The run was interrupted" in text, text
    with pytest.raises(SystemExit, match="--steps is not taken"):
        scripts.driver.run_all("p2c1", False, ["--steps", "1"], countdown_first=False)


# ---------------------------------------------------------------------------- p2c5's finalized report (finding 6)
def test_p2c5_s_finalized_report_shows_an_unread_view_that_matches_its_golden_as_pass_in_its_row(scripts):
    p2c5 = scripts.modules["p2c5"]
    views = [
        {"step": "1", "file": "a.png", "path": "", "expected": "the line", "first_pass": "PASS", "observed": ["ok: drawn"], "golden": "PASS"},
        {"step": "1", "file": "b.png", "path": "", "expected": "the arc", "first_pass": "PASS", "observed": ["ok: drawn"], "golden": "NEW-VIEW"},
    ]
    step = {"step": "1", "action": "draw", "expected": "a line and an arc", "first_pass": "PASS", "lines": [], "views": ["a.png", "b.png"], "confirm": []}
    data = {"title": "T", "run_at": "2026-10-30 12:00", "notes": [], "steps": [step], "views": views, "goldens": []}
    assert p2c5.view_verdict(views[0], None) == "PASS" and p2c5.view_verdict(views[1], None) == "NOT READ"
    text = p2c5.render(data, {})
    rows = {line.split("](")[0].lstrip("| ["): line for line in text.splitlines() if line.startswith("| [")}
    assert rows["a.png"].endswith("| **PASS** |") and "NOT READ" not in rows["a.png"], rows["a.png"]
    assert rows["b.png"].endswith("| **NOT READ** |"), rows["b.png"]
    assert "Screenshots: 2: 1 PASS, 0 FAIL, 1 not read" in text
    unread = text.split("## Screenshots with no reading", 1)[1].split("##", 1)[0]
    assert "b.png" in unread and "a.png" not in unread, unread
