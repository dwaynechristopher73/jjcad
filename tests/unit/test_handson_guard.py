"""The hands-on scripts' start and ``--all`` (Phase 2 chunk 6 item T3; its first review, findings 2 to 6; KB B10).

Every chunk's script runs with the input guard on: each ``main`` (Phase 1's ``chunk5`` and ``p2c1`` to ``p2c6``, each
app of ``chunk5`` too) starts its input through ``driver.start_input``, so its steps run with the guard on, a refusal
stops the run with the "STOPPED by the input guard" line ``--all`` reads from ``summary.json``, the guard is off once
``main`` returns, and the title bar gets one click, never two in a row (a double-click maximizes or restores the
window); no option skips decision 215's idle-input wait (chunk 6b item M-H). ``driver.run_all`` runs the chunks in order, resumes with the
earlier run's rows, stops the whole run at a stopped chunk, records a script that raised and goes on, refuses
``--steps`` and writes its table in every case. p2c5's finalized report shows an unread view that matches its golden
as PASS in its row as in its Totals.

Headless and with no real input possible: the scripts are imported afresh against a fake ``pyautogui`` module (the
runner installs no ``handson`` extra), the app is a fake, each script's steps are one probe step, and its report goes
to ``tmp_path``."""

from __future__ import annotations

import ctypes
import importlib
import json
import os
import shutil
import subprocess
import sys
import time
import types
from collections import namedtuple
from ctypes import wintypes
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
CHUNKS = ("chunk5", "p2c1", "p2c2", "p2c3", "p2c4", "p2c5", "p2c6", "p2c6b", "p25c1")
APP_PID = 4242
INPUT = (
    "click", "doubleClick", "tripleClick", "rightClick", "middleClick", "mouseDown", "mouseUp", "dragTo", "drag", "scroll",
    "hscroll", "vscroll", "press", "hotkey", "write", "typewrite", "keyDown", "keyUp", "moveTo", "moveRel", "move", "dragRel",
)  # fmt: skip


def fake_pyautogui(sent: list, guarded: list | None = None) -> types.ModuleType:
    """A stand-in for pyautogui whose input functions only record their call, and in ``guarded`` whether the driver's
    input guard was on when it came."""
    fake = types.ModuleType("pyautogui")

    def record(name):
        driver = sys.modules.get("handson.driver")
        sent.append(name)
        if guarded is not None:
            guarded.append(bool(driver is not None and driver._GUARDED.get("pid")))

    class FailSafeException(Exception):
        pass

    fake.FailSafeException = FailSafeException
    fake.FAILSAFE, fake.PAUSE = True, 0.05
    size = namedtuple("Size", "width height")
    fake.size = lambda: size(1366, 768)
    fake.position = lambda: (683, 384)
    for name in INPUT:
        setattr(fake, name, lambda *args, _name=name, **kwargs: record(_name))
    return fake


class Scripts:
    """The driver and the six chunk scripts imported against the fake, with a fake app and one probe step each."""

    def __init__(self, tmp_path: Path, monkeypatch) -> None:
        self.events: list[tuple] = []  # ("activate", tag), ("wait",) for an idle-input wait, ("close", tag, the guard's pid then)
        self.own_at_launch: list = []  # the run's own-input time as each app was launched: None, so the real App waits first
        self.here = False  # .gate/dwayne-here, as idle_input.here reads it
        self.foreign: int | None = None  # the tick of input from outside the run, if any
        self.ticks = iter(range(1000, 10**9, 1000))  # Windows' tick clock: a second further at each read
        self.guard_seen: list = []  # the guard's pid in each probe step
        self.apps: list = []
        self.opened: list = []  # the guard's pid as each app was launched
        self.never_ready = ""  # the tag of an app that does not start
        self.sent: list[str] = []
        self.sent_guarded: list[bool] = []  # for each input sent, whether the guard was on
        self.stop = False
        sys.modules["pyautogui"] = fake_pyautogui(self.sent, self.sent_guarded)
        self.driver = importlib.import_module("handson.driver")
        self.modules = {c: importlib.import_module(f"handson.{c}") for c in CHUNKS}
        self.views = importlib.import_module("handson.views")
        monkeypatch.setattr(self.views, "PENDING", tmp_path / "golden_pending" / "handson")  # each main clears its chunk's candidates
        driver, scripts = self.driver, self
        monkeypatch.setattr(driver, "foreground_owner", lambda: (APP_PID, "Untitled - JJ CAD 0.0.1"))
        idle = driver.idle_input  # decision 215's idle-input check against this fake world, never Windows' own reading
        monkeypatch.setattr(idle, "wait_for_quiet", lambda *args, **kwargs: scripts.events.append(("wait",)) or setattr(scripts, "here", False) or 0.0)  # it returns once the file is gone
        monkeypatch.setattr(idle, "here", lambda path=None: scripts.here)
        monkeypatch.setattr(idle, "tick", lambda: next(scripts.ticks))
        monkeypatch.setattr(idle, "input_after", lambda mark, slack_ms=250: scripts.foreign is not None and scripts.foreign > mark + slack_ms)
        monkeypatch.setattr(driver, "caps_lock_on", lambda: True)  # read as on, so the switch's key press is sent and checked
        self.open_process = driver.open_process  # the real one, for the test that guards a real process
        monkeypatch.setattr(driver, "open_process", lambda pid: None)  # no handle on whatever real process has the fake id
        monkeypatch.setattr(time, "sleep", lambda seconds: None)

        class FakeApp:
            def __init__(self, args, tag, preferences=None, addons=(), data_dir=None, recovery_minute_s=None) -> None:  # addons: p25c1's test add-on (item E12); the last two its step 9's (E13)
                self.tag, self.rects, self.guarded_pid = tag, {}, 0
                self.data_dir = tmp_path / f"app_{len(scripts.apps)}"
                self.data_dir.mkdir()
                self.proc = types.SimpleNamespace(pid=1, poll=lambda: None, returncode=None)
                scripts.apps.append(self)
                scripts.opened.append(driver._GUARDED.get("pid"))
                scripts.own_at_launch.append(driver._RUN["own"])

            def wait_ready(self, timeout: float = 60.0) -> dict:
                if self.tag == scripts.never_ready:
                    raise RuntimeError(f"the {self.tag} app did not start")
                return {}

            def pids(self) -> set[int]:
                return {1, APP_PID}

            def owns(self, pid: int, title: str) -> bool:
                return pid in self.pids() and "JJ CAD" in title

            def activate(self) -> None:
                scripts.events.append(("activate", self.tag))

            def read(self) -> dict:
                return {}

            def kill(self) -> Path:
                scripts.events.append(("kill", self.tag, driver._GUARDED.get("pid")))
                return self.data_dir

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
        monkeypatch.setattr(self.modules["p2c6b"], "SAMPLE_STEPS", {1: probe, 5: probe})  # step 5 opens the app a second time, on the sample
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
def test_every_step_runs_with_the_input_guard_on_and_one_title_bar_click(scripts, chunk):
    summary = scripts.run(chunk, [])
    apps = [a.tag for a in scripts.apps]
    assert scripts.guard_seen and all(pid == APP_PID for pid in scripts.guard_seen), f"{chunk}: a step ran with the guard {scripts.guard_seen} (apps {apps})"
    assert len(scripts.guard_seen) == {"chunk5": 3, "p2c6b": 2}.get(chunk, 1), scripts.guard_seen  # chunk5: the sample, two_boxes and the big part; p2c6b: new, the sample
    assert scripts.opened == [None] * len(apps), f"{chunk}: an app was launched with the guard on: {scripts.opened}"
    for tag in apps:
        clicks = [e for e in scripts.events if e == ("activate", tag)]
        assert len(clicks) == 1, f"{chunk}: {len(clicks)} title-bar clicks for the {tag} app: {scripts.events}"
    assert scripts.driver._GUARDED == {}, f"{chunk}: the input guard is still on after main returned"
    assert summary["stopped"] == "", summary
    unguarded = [name for name, on in zip(scripts.sent, scripts.sent_guarded) if not on]
    assert not unguarded, f"{chunk}: input sent with the guard off: {unguarded} (T3's third review, finding 4: Caps Lock)"
    assert "press" in scripts.sent, f"{chunk}: Caps Lock read as on, but no key was pressed to switch it off (every chunk types paths)"


@pytest.mark.parametrize("chunk", CHUNKS)
def test_a_refusal_by_the_input_guard_stops_the_run_and_says_so_in_its_summary(scripts, chunk):
    scripts.stop = True
    summary = scripts.run(chunk, [])
    assert summary["stopped"].startswith("STOPPED by the input guard: the test's refusal"), f"{chunk}: {summary['stopped']!r}"
    assert len(scripts.guard_seen) == 1 and len(scripts.apps) == 1, f"{chunk}: the run went on after the refusal ({[a.tag for a in scripts.apps]})"
    assert scripts.driver._GUARDED == {}


@pytest.mark.parametrize("chunk", CHUNKS)
def test_the_first_app_is_launched_before_the_run_has_waited_so_it_waits_there_and_gets_one_title_bar_click(scripts, chunk):
    """Decision 215 (M-H): the real ``App`` waits for idle input before its launch while the run has not waited yet
    (``test_the_app_s_launch_comes_after_the_idle_input_wait``); the five-second countdown and its second click are gone."""
    scripts.run(chunk, [])
    first = scripts.apps[0].tag
    assert scripts.own_at_launch[0] is None, f"{chunk}: the run was marked as waited before its first launch: {scripts.own_at_launch}"
    assert scripts.events.count(("activate", first)) == 1, f"{chunk}: not one title-bar click for the {first} app: {scripts.events}"
    assert scripts.guard_seen and all(pid == APP_PID for pid in scripts.guard_seen)


def test_a_step_run_again_clears_its_own_pictures_however_its_number_is_written(scripts, tmp_path, monkeypatch):
    """``--steps 8`` clears ``step_8_*`` as it clears ``step_08_*``, the pictures and the pending candidates: left, the
    re-run's pictures took new names (``step_8_refused_2``), which no approved golden has, so none was compared. Steps
    18 and 80 keep theirs."""
    module = scripts.modules["p2c6"]
    out, pending = tmp_path / "p25c1", tmp_path / "pending"
    out.mkdir()
    for name in ("step_8_refused", "step_08_kept", "step_18_set", "step_80_far"):
        (out / f"{name}.png").write_bytes(b"")
        (pending / f"p25c1.{name}").mkdir(parents=True)
    monkeypatch.setattr(module.views, "PENDING", pending)
    module.clear_steps(out, [8])
    assert sorted(p.name for p in out.iterdir()) == ["step_18_set.png", "step_80_far.png"]
    assert sorted(p.name for p in pending.iterdir()) == ["p25c1.step_18_set", "p25c1.step_80_far"]


def test_a_run_of_the_sample_step_alone_opens_one_app_and_waits_before_it(scripts):
    """p2c6b's step 5 by ``--steps 5``: the launch for steps 1 to 4 is skipped, and the start wait is not spent on it."""
    scripts.run("p2c6b", ["--steps", "5"])
    assert [a.tag for a in scripts.apps] == ["sample"] and scripts.guard_seen == [APP_PID]
    assert scripts.own_at_launch == [None], scripts.own_at_launch


def test_a_second_app_that_does_not_start_still_writes_the_first_apps_report(scripts):
    """F3's review: the run's folder was emptied at its start, so a launch failing with no report lost steps 1 to 4."""
    scripts.never_ready = "sample"
    summary = scripts.run("p2c6b", [])
    assert "the sample app did not start" in summary["stopped"], summary
    assert scripts.guard_seen == [APP_PID] and scripts.driver._GUARDED == {}


# ---------------------------------------------------------------------------- the app's first click and its close (round 2, finding 2)
def semi_real_app(scripts, tmp_path, monkeypatch, under: str, front: str, guarded: int = 0, other_pid: int = 99):
    """``driver.App`` as built, without a launch: its processes the launcher 77 and its child ``APP_PID``, its window
    frame known, the window under its title bar and the one in front as given (a JJ CAD title belongs to the app's
    child unless ``other_pid`` says another process shows it), the process ending recorded (``kill_pid``'s ids and
    ``LAUNCHER`` for the launcher's own ``kill``), every fake process opening to a fake handle."""
    app = scripts.driver.App.__new__(scripts.driver.App)
    app.rects_path = tmp_path / "rects.json"
    app.rects_path.write_text(json.dumps({"window_frame": [8, 0, 1350, 700]}), encoding="utf-8")
    app.rects, app.data_dir, app.guarded_pid = json.loads(app.rects_path.read_text(encoding="utf-8")), tmp_path / "data", guarded
    app.data_dir.mkdir()
    killed: list = []
    app.proc = types.SimpleNamespace(pid=77, poll=lambda: None, wait=lambda timeout=None: 0, kill=lambda: killed.append(LAUNCHER))
    owner = {"under": APP_PID if "JJ CAD" in under and other_pid == 99 else other_pid, "front": APP_PID if "JJ CAD" in front and other_pid == 99 else other_pid}
    monkeypatch.setattr(scripts.driver, "child_pids", lambda parent: [APP_PID, ORPHAN] if parent == 77 else [])
    monkeypatch.setattr(scripts.driver, "process_started", lambda pid: {77: 100, APP_PID: 150, ORPHAN: 50}.get(pid, -1))
    monkeypatch.setattr(scripts.driver, "window_at", lambda point: (owner["under"], under))
    monkeypatch.setattr(scripts.driver, "foreground_owner", lambda: (owner["front"], front))
    monkeypatch.setattr(scripts.driver, "kill_pid", killed.append)
    monkeypatch.setattr(scripts.driver, "open_process", lambda pid: f"handle {pid}")  # every fake process opens
    monkeypatch.setattr(scripts.driver, "close_handle", lambda handle: None)  # never a real CloseHandle on a fake handle
    monkeypatch.setattr(scripts.driver, "process_ended", lambda handle: False)  # nor a real wait (the guard's check)
    return app, killed


ORPHAN = 3030  # a process older than the launcher whose dead parent had the launcher's id (explorer.exe's userinit)
LAUNCHER = "the launcher's own handle"  # what the fake launcher's kill records: App.end ends it through its Popen handle


def test_an_older_process_naming_the_launcher_as_its_parent_is_not_the_app(scripts, tmp_path, monkeypatch):
    """T3's review of S51, finding 1: Windows never clears a dead parent's id and reuses ids, so an orphan started
    before the launcher can name its id as parent; it is not this app's, so its window gets no click and no guard."""
    driver = scripts.driver
    app, killed = semi_real_app(scripts, tmp_path, monkeypatch, under="File Explorer", front="File Explorer", other_pid=ORPHAN)
    assert app.pids() == {77, APP_PID}, app.pids()
    assert app.owns(APP_PID, "Untitled - JJ CAD 0.0.1") and not app.owns(APP_PID, "Console"), "a window of the app's process that is not JJ CAD's"
    with pytest.raises(driver.OutsideApp, match=rf"'File Explorer' \(process {ORPHAN}\), not this app's; no click was sent"):
        driver.start_input(app, [])
    assert scripts.sent == [] and driver._GUARDED == {}


def test_the_process_lookup_finds_a_real_child_started_after_its_parent(scripts):
    """``child_pids`` and ``process_started`` on Windows itself (no stand-in): a child of this test's own process."""
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(20)"])
    try:
        assert child.pid in scripts.driver.child_pids(os.getpid())
        assert scripts.driver.process_started(child.pid) >= scripts.driver.process_started(os.getpid()) > 0
    finally:
        child.kill()
        child.wait(timeout=10)


def test_the_guard_stops_the_run_once_the_app_s_process_has_exited(scripts, monkeypatch):
    """The focused review of S52, finding 1: the guard holds a handle on the app's process, so its id is not reused
    while the guard is on, and input after the app has exited is refused (a real process, no stand-in)."""
    monkeypatch.setattr(scripts.driver, "open_process", scripts.open_process)
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(20)"])
    monkeypatch.setattr(scripts.driver, "foreground_owner", lambda: (child.pid, "Untitled - JJ CAD 0.0.1"))
    try:
        scripts.driver.guard_input(child.pid)
        assert scripts.driver._GUARDED.get("handle"), "no handle held on the guarded process"
        scripts.driver.check_input("pyautogui.press('esc')")  # running: let through (the fake front window is the app's)
    finally:
        child.kill()
        child.wait(timeout=10)
    with pytest.raises(scripts.driver.OutsideApp, match=rf"the app \(process {child.pid}\) has exited; the run stops here"):
        scripts.driver.check_input("pyautogui.press('esc')")
    scripts.driver.unguard_input()
    assert scripts.driver._GUARDED == {}


def test_caps_lock_is_switched_at_most_once_a_process(scripts):
    """The focused review of S52, finding 3: the script's own key state need not follow its press to the app, so a
    second start in the same process (the next chunk of --all) does not read it again and switch it back on."""
    app = types.SimpleNamespace(activate=lambda: None, owns=lambda pid, title: True, guarded_pid=0)
    notes: list[str] = []
    for _ in range(3):
        scripts.driver.start_input(app, notes)
        scripts.driver.unguard_input()
    assert scripts.sent.count("press") == 1 and sum("Caps Lock" in n for n in notes) == 1, (scripts.sent, notes)


# ---------------------------------------------------------------------------- decision 215's idle-input check (chunk 6b item M-H)
def under_way(driver) -> None:
    """The run as it stands once its start wait has passed: its own-input time read."""
    driver._RUN["own"] = driver.idle_input.tick()


def test_the_app_s_launch_comes_after_the_idle_input_wait(scripts, monkeypatch):
    """The real ``App``: its window takes the front, so a run that has not waited yet waits before the launch, and a run
    under way waits there while ``.gate/dwayne-here`` is there; with nobody at the PC a later launch is not held."""
    driver, apps = scripts.driver, []
    # the launch's own seam: the app starts through tied.launch, its life tied to the script's (decision 364)
    monkeypatch.setattr(driver.tied, "launch", lambda *args, **kwargs: scripts.events.append(("launch",)) or types.SimpleNamespace(pid=1))
    try:
        apps.append(driver.App(["--sample"], "sample"))
        assert scripts.events == [("wait",), ("launch",)], scripts.events
        apps.append(driver.App([], "new"))
        assert scripts.events[2:] == [("launch",)], f"a later launch waited with nobody at the PC: {scripts.events}"
        scripts.here = True
        apps.append(driver.App([], "new"))
        assert scripts.events[3:] == [("wait",), ("launch",)], scripts.events
    finally:
        for app in apps:
            shutil.rmtree(app.data_dir, ignore_errors=True)
    assert [n.split("(")[1].split(")")[0] for n in driver.PAUSES] == ["the run's start, before the sample app's launch", ".gate/dwayne-here, before the new app's launch"], driver.PAUSES


def test_input_from_outside_the_run_pauses_its_next_input_and_brings_the_app_back_first(scripts, monkeypatch):
    """Dwayne's input mid-run (stamped after the run's own last input) holds the next input until 5 minutes pass with no
    input; then the app's title bar is clicked (its own check, not the guard's: another window is in front) and the
    input goes on under the guard."""
    driver = scripts.driver
    front = [(4343, "notes.txt - Notepad")]

    class Stand:
        def activate(self):
            driver.pyautogui.click(8, 8)  # App.activate's title-bar click
            front.append((APP_PID, "Untitled - JJ CAD 0.0.1"))
            scripts.events.append(("activate", "app"))

    monkeypatch.setattr(driver, "foreground_owner", lambda: front[-1])
    under_way(driver)
    driver.guard_input(APP_PID)
    driver._RUN["app"] = Stand()
    scripts.foreign = driver._RUN["own"] + 500  # half a second after the run's own last input
    driver.pyautogui.press("esc")
    driver.pyautogui.press("esc")
    assert scripts.events == [("wait",), ("activate", "app")], scripts.events
    assert scripts.sent == ["click", "press", "press"], scripts.sent
    assert len(driver.PAUSES) == 1 and "(input from outside the run, before pyautogui.press)" in driver.PAUSES[0], driver.PAUSES
    driver.unguard_input()


def test_the_run_s_own_input_is_never_taken_for_input_from_outside(scripts):
    driver = scripts.driver
    under_way(driver)
    driver.guard_input(APP_PID)
    before = driver._RUN["own"]
    driver.pyautogui.press("esc")
    scripts.foreign = before + 500  # the press's own stamp: after the run's time before it, before its time after it
    driver.pyautogui.moveTo(10, 10)
    driver.pyautogui.press("esc")
    assert scripts.events == [] and scripts.sent == ["press", "moveTo", "press"], (scripts.events, scripts.sent)
    driver.unguard_input()


def test_dwayne_here_pauses_a_pointer_move_too(scripts):
    driver = scripts.driver
    under_way(driver)
    driver.guard_input(APP_PID)
    scripts.here = True
    driver.pyautogui.moveTo(10, 10)
    assert scripts.events == [("wait",)] and scripts.sent == ["moveTo"], (scripts.events, scripts.sent)
    driver.unguard_input()


def test_a_wait_mid_gesture_lets_go_of_the_held_key_first(scripts):
    """M-H's review, round 1: nothing is held down through a wait, and a wait is never put off for a release."""
    driver = scripts.driver
    under_way(driver)
    driver.guard_input(APP_PID)
    driver.pyautogui.keyDown("shift")
    scripts.foreign = driver._RUN["own"] + 500  # someone touches the PC mid-gesture
    driver.pyautogui.moveTo(20, 20)
    assert scripts.sent == ["keyDown", "keyUp", "moveTo"] and scripts.events == [("wait",)], (scripts.sent, scripts.events)
    assert driver._RUN["held"] == {} and "shift key let go first" in driver.PAUSES[0], (driver._RUN["held"], driver.PAUSES)
    driver.unguard_input()


def test_a_button_a_raising_step_left_held_is_let_go_in_the_app_before_the_file_s_wait(scripts, monkeypatch):
    """M-H's review, round 1's major: a step that raised between a press and its release left the run holding the
    button, and from then on no input paused for ``.gate/dwayne-here``. The release goes where the run's last pointer
    input was (the guard checked it as the app's), so it reaches the app as the press did."""
    driver = scripts.driver
    monkeypatch.setattr(driver, "check_input", lambda what, point=None: None)  # the guard's window check is not at issue
    under_way(driver)
    driver.guard_input(APP_PID)
    driver.pyautogui.mouseDown(button="right")  # the step raises here: no mouseUp
    scripts.here = True
    driver.pyautogui.press("esc")  # the next step's first input
    assert scripts.sent == ["mouseDown", "moveTo", "mouseUp", "press"] and scripts.events == [("wait",)], (scripts.sent, scripts.events)
    assert "right button let go first" in driver.PAUSES[0], driver.PAUSES
    driver.unguard_input()


def test_a_wait_at_the_app_s_own_title_bar_click_brings_one_click_not_two(scripts, tmp_path, monkeypatch):
    """M-H's review, round 1's major: a wait inside ``App.activate`` with another window in front clicked the title bar
    to bring the app back and then made activate's own click about half a second later, a double-click that maximizes
    or restores the window. Now activate's own click, after its own check of the window there, is the only one."""
    driver = scripts.driver
    app, _killed = semi_real_app(scripts, tmp_path, monkeypatch, under="Untitled - JJ CAD 0.0.1", front="notes.txt - Notepad", guarded=APP_PID)
    under_way(driver)
    driver.guard_input(APP_PID)
    driver._RUN["app"] = app
    scripts.here = True
    app.activate()
    assert scripts.sent == ["click"] and scripts.events == [("wait",)], (scripts.sent, scripts.events)
    driver.unguard_input()


@pytest.mark.parametrize("chunk", CHUNKS)
def test_every_chunk_s_report_says_when_the_run_waited(scripts, chunk):
    """M-H's review, round 1's major: p2c5, p2c6 and p2c6b write their reports themselves, so the waits went to none."""
    scripts.run(chunk, [])
    report = (scripts.modules[chunk].OUT_DIR / "REPORT.md").read_text(encoding="utf-8")
    assert "Idle-input check at" in report and "(the run's start, before pyautogui.press" in report, report[:3000]


def test_a_pause_before_an_input_sent_with_the_guard_off_stops_the_run_with_nothing_sent(scripts):
    """The only unguarded input is ``App.activate``'s click, which waits before its own check of the window; a wait
    inside the click itself would leave that check stale, so the run stops there."""
    driver = scripts.driver
    under_way(driver)
    scripts.here = True
    with pytest.raises(driver.OutsideApp, match="while the input guard was off"):
        driver.pyautogui.press("esc")
    assert scripts.sent == [], scripts.sent


# ---------------------------------------------------------------------------- the close's fallback and the guard's handle (decision 131, Q11)
GRANDCHILD = 5252  # a process the app's interpreter starts (a STEP worker): the launcher's grandchild
ORPHAN2 = 6363  # a process older than the interpreter (yet newer than the launcher) naming the interpreter's reused id

TREE = """
import os, subprocess, sys, time
depth = int(sys.argv[1])
if depth:
    subprocess.Popen([sys.executable, "-c", sys.argv[2], str(depth - 1), sys.argv[2]])
print(depth, os.getpid(), flush=True)
time.sleep(60)
"""  # a real python at each depth, each started through .venv's launcher as the app is, printing its depth and id


def kernel32():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel32.WaitForSingleObject.restype = wintypes.DWORD
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    kernel32.GetProcessHandleCount.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    return kernel32


def ended(handle, timeout_ms: int = 10000) -> bool:
    """Whether the process has ended; a wait that fails (no handle) fails the test rather than reading as running."""
    result = kernel32().WaitForSingleObject(handle, timeout_ms)
    assert result in (0, 0x102), f"the wait on handle {handle} failed ({result:#x})"  # WAIT_OBJECT_0, WAIT_TIMEOUT
    return result == 0


def real_tree(scripts, depth: int) -> tuple[subprocess.Popen, dict[int, int], dict[int, int]]:
    """A real process tree ``depth`` + 1 pythons deep: the launched process, and each python's id and a handle on it
    (opened at once, so a reused id can never stand in for an ended process) by its depth."""
    root = subprocess.Popen([sys.executable, "-c", TREE, str(depth), TREE], stdout=subprocess.PIPE, text=True)
    pids = {}
    for _ in range(depth + 1):
        level, pid = map(int, root.stdout.readline().split())
        pids[level] = pid
    handles = {level: scripts.open_process(pid) for level, pid in pids.items()}
    assert all(handles.values()), f"no handle on a process of the tree: {handles} (by depth: {pids})"
    return root, pids, handles


def end_tree(scripts, root: subprocess.Popen, pids: dict, handles: dict) -> None:
    for pid in pids.values():
        scripts.driver.kill_pid(pid)
    root.kill()
    root.wait(timeout=10)
    for handle in handles.values():
        if handle:
            kernel32().CloseHandle(handle)


REUSED = 7474  # a process that took the id of a child which ended between the first list and the open


def fake_tree(scripts, monkeypatch, events: list | None = None, reused: bool = False) -> None:
    """Below the launcher 77: the app's interpreter ``APP_PID`` and an orphan older than the launcher; below the
    interpreter: a STEP worker started after it and an orphan started between the launcher and the interpreter. With
    ``reused``, the interpreter's first list also names ``REUSED`` (started after it), which its later lists do not:
    the child that had that id ended, and another process took the id before the open."""
    lists = {77: [[APP_PID, ORPHAN]], APP_PID: [[GRANDCHILD, ORPHAN2, REUSED], [GRANDCHILD, ORPHAN2]] if reused else [[GRANDCHILD, ORPHAN2]]}
    calls: dict[int, int] = {}

    def child_pids(parent):
        calls[parent] = calls.get(parent, 0) + 1
        if events is not None:
            events.append(("list", parent))  # Q13 (2): each list recorded, so its order against the opens is asserted
        found = lists.get(parent, [[]])
        return found[min(calls[parent], len(found)) - 1]

    times = {77: 100, APP_PID: 150, ORPHAN: 50, GRANDCHILD: 200, ORPHAN2: 120, REUSED: 300}
    monkeypatch.setattr(scripts.driver, "child_pids", child_pids)
    monkeypatch.setattr(scripts.driver, "process_started", lambda pid: (events.append(("started", pid)) if events is not None else None) or times.get(pid, -1))
    if events is not None:
        monkeypatch.setattr(scripts.driver, "open_process", lambda pid: events.append(("open", pid)) or f"handle {pid}")
        monkeypatch.setattr(scripts.driver, "close_handle", lambda handle: events.append(("close", int(handle.split()[1]))))


def test_the_close_s_fallback_ends_the_app_s_grandchildren_first_and_its_launcher_last(scripts, tmp_path, monkeypatch):
    """Q11 (1): ``App.end`` walks every process below the launcher, deepest first, so a STEP worker the app's
    interpreter starts is ended too; at each level a child counts only when it started at or after its own parent, so
    neither the orphan older than the launcher nor the one older than the interpreter is ended (S52's rule, every
    level; decision 131's review, finding 1); the launcher goes last, through its own Popen handle (finding 2)."""
    app, killed = semi_real_app(scripts, tmp_path, monkeypatch, under="Settings", front="Settings")
    fake_tree(scripts, monkeypatch)
    app.end()
    assert killed == [GRANDCHILD, APP_PID, LAUNCHER], killed


def test_each_process_the_close_ends_stays_open_from_the_walk_until_after_its_kill(scripts, tmp_path, monkeypatch, capsys):
    """Decision 131's review, finding 5: each process kept is opened before its start time is read and stays open until
    every kill is done, so its id cannot pass to another process in between; one kill that fails is said and the rest
    are still ended (the second review, finding 1: the order and the sentence checked)."""
    app, killed = semi_real_app(scripts, tmp_path, monkeypatch, under="Settings", front="Settings")
    events: list = []
    fake_tree(scripts, monkeypatch, events)

    def kill(pid):
        events.append(("kill", pid))
        if pid == GRANDCHILD:
            raise OSError("taskkill could not be started")
        killed.append(pid)

    monkeypatch.setattr(scripts.driver, "kill_pid", kill)
    app.end()
    assert killed == [APP_PID, LAUNCHER], killed
    kept = [GRANDCHILD, APP_PID]
    for pid in kept:
        opened, killed_at, closed = events.index(("open", pid)), events.index(("kill", pid)), events.index(("close", pid))
        assert opened < killed_at < closed, events
    assert max(events.index(("kill", pid)) for pid in kept) < min(events.index(("close", pid)) for pid in kept), events
    assert ("close", ORPHAN2) in events and ("kill", ORPHAN2) not in events, "a child left out is closed at once and never ended"
    for pid in (APP_PID, ORPHAN, GRANDCHILD, ORPHAN2):
        assert events.index(("open", pid)) < events.index(("started", pid)), f"process {pid}'s start time was read before it was opened: {events}"
    assert f"The app's process {GRANDCHILD} could not be ended (taskkill could not be started)" in capsys.readouterr().err


def test_the_app_s_processes_are_listed_with_every_handle_closed(scripts, tmp_path, monkeypatch):
    """The second review, finding 2: ``pids`` (every ``owns`` check) opens each child to read it and closes each at once,
    so no handle pins the app's ids for the rest of ``--all``."""
    app, _killed = semi_real_app(scripts, tmp_path, monkeypatch, under="Settings", front="Settings")
    events: list = []
    fake_tree(scripts, monkeypatch, events)
    assert app.pids() == {77, APP_PID, GRANDCHILD}
    opened = sorted(pid for kind, pid in events if kind == "open")
    assert opened and opened == sorted(pid for kind, pid in events if kind == "close"), events


def test_a_child_that_gave_its_id_away_before_the_open_is_not_ended(scripts, tmp_path, monkeypatch):
    """The second review, finding 3: a child named in the parent's first list can end and its id pass to another process
    before the open; the parent's children listed again after the open no longer name it, so the process holding the
    id now is closed and never ended, though it started after the parent."""
    app, killed = semi_real_app(scripts, tmp_path, monkeypatch, under="Settings", front="Settings")
    events: list = []
    fake_tree(scripts, monkeypatch, events, reused=True)
    app.end()
    assert killed == [GRANDCHILD, APP_PID, LAUNCHER], killed
    assert ("open", REUSED) in events and ("close", REUSED) in events, events
    lists = [i for i, event in enumerate(events) if event == ("list", APP_PID)]  # Q13 (2): the second list after the opens
    assert len(lists) == 2 and lists[0] < events.index(("open", REUSED)) < lists[1], events


def test_a_list_that_fails_after_the_opens_leaves_no_handle_open(scripts, tmp_path, monkeypatch, capsys):
    """Q13 (1): the interpreter's children are opened and its second list raises (a snapshot failing milliseconds after
    one succeeded): every handle the walk had opened is closed, none kept from reuse for the rest of ``--all``, and
    the close still ends the launcher and says the rest could not all be ended."""
    app, killed = semi_real_app(scripts, tmp_path, monkeypatch, under="Settings", front="Settings")
    events: list = []
    fake_tree(scripts, monkeypatch, events)
    first = scripts.driver.child_pids

    def fails_second(parent):
        if parent == APP_PID and ("list", APP_PID) in events:
            events.append(("list", parent))
            raise RuntimeError("Windows gave no list of the running processes (error 8)")
        return first(parent)

    monkeypatch.setattr(scripts.driver, "child_pids", fails_second)
    app.close()
    opened = sorted(pid for kind, pid in events if kind == "open")
    assert opened and opened == sorted(pid for kind, pid in events if kind == "close"), f"a handle was left open: {events}"
    assert killed == [LAUNCHER], killed
    assert "could not all be ended" in capsys.readouterr().err


def test_the_close_s_own_walk_closes_what_it_opened_when_a_second_list_fails(scripts, tmp_path, monkeypatch):
    """The N15 review's note: the walk ``end`` makes with a ``held`` list, called directly, its interpreter's second list
    raising after the opens: the error goes on, every handle it opened is closed and none is left in ``held``."""
    app, _killed = semi_real_app(scripts, tmp_path, monkeypatch, under="Settings", front="Settings")
    events: list = []
    fake_tree(scripts, monkeypatch, events)
    first = scripts.driver.child_pids

    def fails_second(parent):
        if parent == APP_PID and ("list", APP_PID) in events:
            events.append(("list", parent))
            raise RuntimeError("Windows gave no list of the running processes (error 8)")
        return first(parent)

    monkeypatch.setattr(scripts.driver, "child_pids", fails_second)
    held: list = []
    with pytest.raises(RuntimeError, match="no list"):
        app.descendants(held)
    opened = sorted(pid for kind, pid in events if kind == "open")
    assert opened and opened == sorted(pid for kind, pid in events if kind == "close") and held == [], (events, held)


def test_the_app_s_process_list_holds_every_kept_handle_until_its_walk_is_done(scripts, tmp_path, monkeypatch):
    """Q13 (3): ``pids`` (no ``held`` list) keeps each kept child's handle open until the walk has listed the deeper
    level, so that level's second list is held as ``end``'s is; then every handle is closed."""
    app, _killed = semi_real_app(scripts, tmp_path, monkeypatch, under="Settings", front="Settings")
    events: list = []
    fake_tree(scripts, monkeypatch, events)
    assert app.pids() == {77, APP_PID, GRANDCHILD}
    last_list = max(i for i, event in enumerate(events) if event[0] == "list")
    assert events.index(("close", APP_PID)) > last_list, f"the interpreter's handle was closed before the walk was done: {events}"


def test_a_launcher_that_cannot_be_ended_is_said(scripts, tmp_path, monkeypatch, capsys):
    """The second review, finding 4: ``Popen.kill`` returns quietly for an exited process, so an error from it means
    the launcher still runs: said in a plain sentence, never raised past ``unguard_input``."""
    app, killed = semi_real_app(scripts, tmp_path, monkeypatch, under="Settings", front="Settings")

    def kill():
        raise PermissionError(5, "Access is denied")

    app.proc.kill = kill
    app.end()
    assert killed == [APP_PID], killed
    assert "The app's launcher (process 77) could not be ended" in capsys.readouterr().err


def test_the_close_never_raises_when_windows_gives_no_process_list(scripts, tmp_path, monkeypatch, capsys):
    """Q11 (1): a failed process snapshot in the close's fallback is said, not raised, so the script's ``unguard_input``
    after ``close`` still runs; the launcher is still ended through its own handle."""
    app, killed = semi_real_app(scripts, tmp_path, monkeypatch, under="Settings", front="Settings")

    def no_list(parent):
        raise RuntimeError("Windows gave no list of the running processes (error 8)")

    monkeypatch.setattr(scripts.driver, "child_pids", no_list)
    app.close()
    assert killed == [LAUNCHER], killed
    assert "could not all be ended" in capsys.readouterr().err


def test_a_launcher_that_does_not_end_in_time_is_said(scripts, tmp_path, monkeypatch, capsys):
    """Decision 131's review, finding 4: the close's fallback says when the launcher outlives its 10 s, so the next
    chunk of ``--all`` never starts beside a running app with nothing in the output to explain it."""
    app, killed = semi_real_app(scripts, tmp_path, monkeypatch, under="Settings", front="Settings")

    def wait(timeout=None):
        raise subprocess.TimeoutExpired("python -m jjcad", timeout)

    app.proc.wait = wait
    app.end()
    assert killed == [APP_PID, LAUNCHER], killed
    assert "The app's launcher (process 77) did not end within 10 s" in capsys.readouterr().err


def test_the_close_s_fallback_ends_a_real_app_s_whole_tree(scripts, monkeypatch):
    """Q11 (1) on Windows itself: a launched python whose child starts a grandchild, each through ``.venv``'s launcher
    (the app's interpreter and a STEP worker would be the same); ``App.end`` leaves none of them running."""
    monkeypatch.setattr(scripts.driver, "open_process", scripts.open_process)
    app = scripts.driver.App.__new__(scripts.driver.App)
    app.proc, pids, handles = real_tree(scripts, 2)
    try:
        app.end()
        running = [pids[level] for level, handle in handles.items() if not ended(handle)]
        assert not running, f"processes of the app's tree still running after end(): {running} (by depth: {pids})"
    finally:
        end_tree(scripts, app.proc, pids, handles)


def test_kill_pid_ends_one_real_process_and_not_its_children(scripts):
    """Q11 (2): ``kill_pid`` is ``taskkill /F`` without ``/T``: it ends the process it names and leaves its children (the
    close ends each of the app's processes by its own id, deepest first; the focused review of S52, finding 2)."""
    root, pids, handles = real_tree(scripts, 1)
    try:
        scripts.driver.kill_pid(pids[1])
        assert ended(handles[1]), f"the process kill_pid named ({pids[1]}) is still running"
        assert not ended(handles[0], 1000), f"kill_pid ended a child ({pids[0]}) of the process it named ({pids[1]})"
    finally:
        end_tree(scripts, root, pids, handles)


def handle_count() -> int:
    count = wintypes.DWORD()
    assert kernel32().GetProcessHandleCount(kernel32().GetCurrentProcess(), ctypes.byref(count))
    return count.value


def test_unguard_input_releases_the_handle_the_guard_holds(scripts, monkeypatch):
    """Q11 (3): the guard's handle on the app's process (the focused review of S52, finding 1) is closed by
    ``unguard_input`` and by a second ``guard_input``, so a run of five chunks leaves no handle open in the script."""
    monkeypatch.setattr(scripts.driver, "open_process", scripts.open_process)
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        before = handle_count()
        for _ in range(40):
            scripts.driver.guard_input(child.pid)
            scripts.driver.guard_input(child.pid)  # a second guard releases the first one's handle
            scripts.driver.unguard_input()
        grown = handle_count() - before
        assert grown < 20, f"{grown} more handles open after 40 rounds of guard_input twice and unguard_input (80 held without the release)"
        assert scripts.driver._GUARDED == {}
    finally:
        child.kill()
        child.wait(timeout=10)


def test_a_dialog_is_found_only_among_the_app_s_windows_once_the_guard_is_on(scripts, monkeypatch):
    """T3's review of S51, finding 2: a dialog is found by its title, which another program's window may hold (a
    browser tab "JJ CAD crashed ..."); with the guard on only the app's own windows count."""
    windows = [types.SimpleNamespace(_hWnd=1, width=300, title="JJ CAD crashed - a browser tab"), types.SimpleNamespace(_hWnd=2, width=300, title="JJ CAD crashed")]
    monkeypatch.setitem(sys.modules, "pygetwindow", types.SimpleNamespace(getWindowsWithTitle=lambda title: [w for w in windows if title.lower() in w.title.lower()]))
    p2c1 = scripts.modules["p2c1"]
    monkeypatch.setattr(p2c1, "window_owner", lambda hwnd: ({1: 5150, 2: APP_PID}[hwnd], ""))
    assert p2c1._find_dialog("JJ CAD crashed", timeout=0.2) is windows[0]  # no guard yet: the first by title
    monkeypatch.setitem(scripts.driver._GUARDED, "pid", APP_PID)
    assert p2c1._find_dialog("JJ CAD crashed", timeout=0.2) is windows[1]
    windows.pop()
    assert p2c1._find_dialog("JJ CAD crashed", timeout=0.2) is None


def test_another_jj_cad_on_the_pc_is_never_clicked_driven_or_closed(scripts, tmp_path, monkeypatch):
    """T3's third review, finding 1: the app is told apart by its own processes, not by "JJ CAD" in a title, so
    Dwayne's own JJ CAD over the app's title bar or in front gets no click, no Alt+F4, and the start is refused."""
    driver, mine = scripts.driver, "Sketch for the bench - JJ CAD 0.0.1"
    app, killed = semi_real_app(scripts, tmp_path, monkeypatch, under=mine, front=mine, other_pid=5150)
    with pytest.raises(driver.OutsideApp, match=r"\(process 5150\), not this app's; no click was sent"):
        driver.start_input(app, [])
    app.close()
    assert scripts.sent == [] and killed == [APP_PID, LAUNCHER], (scripts.sent, killed)
    monkeypatch.setattr(driver, "window_at", lambda point: (APP_PID, "Untitled - JJ CAD 0.0.1"))  # the app's title bar, the other JJ CAD in front
    with pytest.raises(driver.OutsideApp, match=r"\(process 5150\), not this app's; the run did not start"):
        driver.start_input(app, [])
    assert scripts.sent == ["click"] and driver._GUARDED == {}, (scripts.sent, driver._GUARDED)
    scripts.sent.clear()
    killed.clear()
    app.close()  # its title bar takes the click, but the other JJ CAD stays in front: no Alt+F4 to it
    assert scripts.sent == ["click"] and killed == [APP_PID, LAUNCHER], (scripts.sent, killed)


def test_no_click_and_no_alt_f4_go_to_a_window_that_is_not_jj_cad(scripts, tmp_path, monkeypatch):
    """T3's second review, finding 2: the first title-bar click comes before the guard is on and the close's Alt+F4
    after it is off; neither may reach the window in front when that is not JJ CAD's (the window that made the
    guard refuse the start): the click is refused, the Alt+F4 never sent, the app's processes ended instead."""
    driver, jj = scripts.driver, "Untitled - JJ CAD 0.0.1"
    app, killed = semi_real_app(scripts, tmp_path, monkeypatch, under="Settings", front="Settings")
    with pytest.raises(driver.OutsideApp, match=r"'Settings' \(process 99\), not this app's; no click was sent"):
        driver.start_input(app, [])
    app.close()
    assert scripts.sent == [] and killed == [APP_PID, LAUNCHER], (scripts.sent, killed)
    (tmp_path / "b").mkdir()
    app, killed = semi_real_app(scripts, tmp_path / "b", monkeypatch, under=jj, front="Settings")
    app.close()  # the title bar is JJ CAD's, but another window stays in front after the click
    assert scripts.sent == ["click"] and killed == [APP_PID, LAUNCHER], (scripts.sent, killed)
    scripts.sent.clear()
    (tmp_path / "c").mkdir()
    app, killed = semi_real_app(scripts, tmp_path / "c", monkeypatch, under=jj, front=jj)
    app.close()
    assert scripts.sent == ["click", "hotkey"] and killed == [], (scripts.sent, killed)


# ---------------------------------------------------------------------------- the saved document's name, a chunk's fresh start (findings 1 and 7)
def test_each_script_saves_under_the_same_name_on_every_run(scripts, tmp_path):
    """T3's second review, finding 1: the saved file's name shows in the title bar, the Browser, the status bar and
    the unsaved-changes prompt, all in compared views, so it holds no time: the same name each run, in a fresh folder
    inside the given parent (the app's data folder in the scripts)."""
    first, second = scripts.driver.save_path("p2c5", "mirror", parent=tmp_path), scripts.driver.save_path("p2c5", "mirror", parent=tmp_path)
    assert first.name == second.name == "p2c5_mirror.jjcad" and first.parent != second.parent and first.parent.parent == tmp_path
    timed = [f"{p.name}:{n}" for p in sorted((REPO / "tools" / "handson").glob("*.py")) for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1) if ".jjcad" in line and "time.time()" in line]
    assert not timed, f"a document saved under a name holding the time: {timed}"


def test_a_chunk_s_run_starts_with_its_earlier_candidates_cleared(scripts, tmp_path):
    """T3's second review, finding 7: a view an earlier run took and this one did not (a failure-only view, a renamed
    one) never stays among the candidates ``promote --handson --all`` would take."""
    pending = scripts.views.PENDING
    for name in ("p2c3.step_01_exception", "p2c3.step_02_line", "p2c4.step_01_arc"):
        (pending / name).mkdir(parents=True)
    out = tmp_path / "handson_out" / "p2c3"
    out.mkdir(parents=True)
    (out / "REPORT.md").write_text("an earlier run", encoding="utf-8")
    scripts.driver.VIEWS["p2c3"] = {"step_01_exception": {}}
    scripts.driver.fresh_out_dir(out)
    assert out.is_dir() and not any(out.iterdir())
    assert sorted(p.name for p in pending.iterdir()) == ["p2c4.step_01_arc"] and "p2c3" not in scripts.driver.VIEWS


# ---------------------------------------------------------------------------- --all (findings 4 and 5)
P2 = ["p2c1", "p2c2", "p2c3", "p2c4", "p2c5", "p2c6", "p2c6b", "p25c1"]  # every chunk --all runs: Phase 2's, then Phase 2.5's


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


def test_all_runs_every_chunk_in_order_with_one_idle_input_wait_at_the_first_launch_and_writes_one_table(scripts, monkeypatch, tmp_path):
    """Decision 215 (M-H): no chunk is told to skip the wait, so the first chunk's first launch waits (the run has not
    waited yet) and every later launch only pauses for ``.gate/dwayne-here`` or input from outside the run."""
    calls, out_root = fake_mains(scripts, monkeypatch, tmp_path)
    assert scripts.driver.run_all("p2c1", False, []) == 0
    assert [c for c, _argv in calls] == P2 and all(argv == [] for _c, argv in calls), calls
    assert scripts.driver._RUN["own"] is None, "the run was marked as waited before any launch: the first launch would not wait"
    rows = table(out_root)
    assert list(rows) == [*P2, "**all**"] and rows["**all**"].startswith("| **all** | 8 | 8 | 0 | 0 | 0 | 8 |"), rows


@pytest.mark.parametrize("chunk", CHUNKS)
def test_no_script_takes_an_option_that_skips_the_idle_input_wait(scripts, chunk, capsys):
    """M-H's review, round 1's blocker: decision 215 starts a real-input run only once 5 minutes pass with no input, so
    ``--no-countdown`` is gone from every script, as the gate's ``--countdown`` is."""
    with pytest.raises(SystemExit) as stopped:
        scripts.modules[chunk].main(["--no-countdown"])
    assert stopped.value.code == 2 and "unrecognized arguments: --no-countdown" in capsys.readouterr().err
    assert scripts.apps == [] and scripts.sent == [], (scripts.apps, scripts.sent)


def test_all_refuses_no_countdown_before_any_chunk_runs(scripts, monkeypatch, tmp_path):
    calls, _out_root = fake_mains(scripts, monkeypatch, tmp_path)
    with pytest.raises(SystemExit, match="--no-countdown is gone"):
        scripts.driver.run_all("p2c1", False, ["--no-countdown"])
    assert calls == [], calls


def test_all_with_phase1_runs_chunk5_first_and_a_resume_keeps_the_earlier_rows_without_running_them(scripts, monkeypatch, tmp_path):
    calls, out_root = fake_mains(scripts, monkeypatch, tmp_path)
    assert scripts.driver.run_all("p2c1", True, []) == 0
    assert [c for c, _a in calls] == ["chunk5", *P2]
    calls.clear()
    assert scripts.driver.run_all("p2c3", True, []) == 0
    assert [c for c, _a in calls] == ["p2c3", "p2c4", "p2c5", "p2c6", "p2c6b", "p25c1"], "a resume ran an earlier chunk (or chunk5)"
    rows = table(out_root)
    assert list(rows) == ["chunk5", *P2, "**all**"], rows
    assert all("(from the earlier run)" in rows[c] for c in ("chunk5", "p2c1", "p2c2")), rows
    assert not any("earlier" in rows[c] for c in ("p2c3", "p2c4", "p2c5", "p2c6", "p2c6b", "p25c1")), rows


def test_all_stops_the_whole_run_at_a_chunk_the_input_guard_stopped(scripts, monkeypatch, tmp_path):
    calls, out_root = fake_mains(scripts, monkeypatch, tmp_path, {"p2c2": "STOPPED by the input guard: the window in front is 'Settings'."})
    assert scripts.driver.run_all("p2c1", False, []) == 1
    assert [c for c, _a in calls] == ["p2c1", "p2c2"]
    rows = table(out_root)
    assert "(stopped: STOPPED by the input guard" in rows["p2c2"] and "p2c3" not in rows, rows


def test_all_records_a_script_that_raised_and_goes_on_but_a_fail_safe_stops_it(scripts, monkeypatch, tmp_path):
    calls, out_root = fake_mains(scripts, monkeypatch, tmp_path, {"p2c2": RuntimeError("the app window did not appear in time")})
    assert scripts.driver.run_all("p2c1", False, []) == 1
    assert [c for c, _a in calls] == P2, "the run stopped at a chunk that raised"
    assert "(failed: the script raised RuntimeError('the app window did not appear in time'))" in table(out_root)["p2c2"]
    calls, out_root = fake_mains(scripts, monkeypatch, tmp_path, {"p2c3": scripts.driver.OutsideApp("the window in front is 'Settings'")})
    assert scripts.driver.run_all("p2c1", False, []) == 1
    assert [c for c, _a in calls] == ["p2c1", "p2c2", "p2c3"], "the run went on after a fail-safe stop"
    rows = table(out_root)
    assert "(stopped: OutsideApp: the window in front is 'Settings')" in rows["p2c3"] and "p2c4" not in rows, rows


def test_all_writes_its_table_when_the_run_is_interrupted(scripts, monkeypatch, tmp_path):
    calls, out_root = fake_mains(scripts, monkeypatch, tmp_path, {"p2c2": KeyboardInterrupt()})
    with pytest.raises(KeyboardInterrupt):
        scripts.driver.run_all("p2c1", False, [])
    text = (out_root / "all" / "REPORT.md").read_text(encoding="utf-8")
    assert "| p2c1 |" in text and "The run was interrupted" in text, text


def test_all_refuses_steps_and_runs_nothing(scripts, monkeypatch, tmp_path):
    calls, _out_root = fake_mains(scripts, monkeypatch, tmp_path)
    with pytest.raises(SystemExit, match="--steps is not taken"):
        scripts.driver.run_all("p2c1", False, ["--steps", "1"])
    assert calls == [], "a chunk ran with --steps"


# ---------------------------------------------------------------------------- the readings by name (finding 1)
class FakeUia:
    """UI Automation's answer as ``uia.Uia.all`` gives it, from a fixed list of controls."""

    def __init__(self, uia, controls) -> None:
        self.uia, self.list = uia, controls

    def all(self, name, within=None):
        return [c for c in self.list if self.uia.named(c.automation_id, name) and (within is None or self.uia.inside(c.automation_id, within))]

    def wait(self, name, within=None, text=None, timeout=3.0):
        found = [c for c in self.all(name, within) if not c.offscreen and (text is None or c.text == text)]
        return found[0] if found else None


def reading_run(scripts, controls):
    uia = importlib.import_module("handson.uia")
    run = scripts.driver.Run(types.SimpleNamespace(), [])
    run._uia = FakeUia(uia, [uia.Control(t, n, a, r, v, None) for t, n, a, r, v in controls])
    return run


def test_the_readers_by_name_pick_the_control_the_probe_points_at_and_read_its_text(scripts):
    main, dock = "QApplication.MainWindow", "QApplication.MainWindow.dock:command_dialogs"
    run = reading_run(scripts, [
        ("StatusBar", "Select a plane for the sketch", f"{main}.StatusBar", (8, 691, 1350, 21), ""),
        ("Text", "Sketch1: Fully constrained", f"{main}.StatusBar.status:sketch", (1181, 694, 157, 16), ""),
        ("Tab", "Solid", f"{main}.toolbar.toolbar_tabs", (95, 94, 1257, 28), ""),
        ("TabItem", "Surface", f"{main}.toolbar.toolbar_tabs", (149, 94, 67, 28), ""),
        ("TabItem", "Solid", f"{main}.toolbar.toolbar_tabs", (95, 94, 54, 28), ""),
        ("Edit", "", f"{main}.canvas_host.value_box", (400, 300, 60, 20), "25"),
        ("Edit", "", f"{main}.canvas_host.value_box", (400, 330, 60, 20), "90"),
        ("Edit", "Distance 1", f"{dock}.dialog_body.pattern_rectangular_distance1", (1177, 324, 173, 22), "20"),
        ("Text", "Save changes to Untitled?", "QApplication.unsaved_changes.qt_msgbox_label", (560, 330, 200, 20), ""),
    ])  # fmt: skip
    assert run.status_text(None, None) == "Select a plane for the sketch"  # the StatusBar's Name, not its label's
    assert run.tab_names() == ["Solid", "Surface"]  # the TabItems left to right, not the bar
    assert run.control_at("value_box", [405, 332, 40, 10]).text == "90" and run.control_at("value_box", [0, 0, 5, 5]) is None
    assert run.control_text("pattern_rectangular_distance1", within="dock:command_dialogs") == "20"
    assert run.box_message("unsaved_changes") == "Save changes to Untitled?" and run.box_message("over_constrained", timeout=0) == ""


def test_a_region_shot_is_compared_with_its_golden_unless_no_golden_can_hold_it(scripts, tmp_path, monkeypatch):
    """T3's first review, finding 12: a dialog's or the whole screen's shot goes through the hands-on comparison, the
    whole screen with the band outside the work area masked; a native file dialog's is listed as not compared."""
    from PIL import Image

    pyautogui = sys.modules["pyautogui"]
    monkeypatch.setattr(pyautogui, "screenshot", lambda region=None: Image.new("RGB", (region[2], region[3]) if region else (1366, 768)), raising=False)
    run = scripts.driver.Run(types.SimpleNamespace(read=dict), [], tmp_path / "p2c9")
    compared = []
    monkeypatch.setattr(run, "compare_view", lambda name, image, origin, extra_masks=(): compared.append((name, image.size, origin, list(extra_masks))))
    run.shot_region("step_01_prompt", (100, 200, 30, 20))
    run.shot_region("step_02_screen")
    run.shot_region("step_03_save_dialog", not_compared="a native file dialog")
    assert [(n, size, origin) for n, size, origin, _m in compared] == [("step_01_prompt", (30, 20), (100, 200)), ("step_02_screen", (1366, 768), (0, 0))]
    assert scripts.driver.NOT_COMPARED["p2c9"] == {"step_03_save_dialog": "a native file dialog"}
    assert all((tmp_path / "p2c9" / f"step_0{n}_{s}.png").is_file() for n, s in ((1, "prompt"), (2, "screen"), (3, "save_dialog")))


def test_no_older_script_clicks_a_toolbar_button_at_its_full_rectangle():
    """T3D: chunk 5's tools pushed Horizontal/Vertical, Fix, Equal, Coincident and Change Parameters past the 1366 px
    window's scrolled Sketch row, so a click at the probe's full rectangle (``run.button``) lands off the button; p2c1 to
    p2c4 click every toolbar button through ``click_toolbar_button`` (``driver.show_button`` scrolls the row first). Its
    reach: a ``click_rect`` of ``X.button(...)`` or of a name assigned from it in the same function; a click by
    ``click_at`` or ``pyautogui`` at a rectangle read from the probe's toolbar is not seen (none is in the scripts today;
    ``pick_dropdown``'s arrow click has its own test below)."""
    import ast

    found = []
    for chunk in ("p2c1", "p2c2", "p2c3", "p2c4"):
        path = REPO / "tools" / "handson" / f"{chunk}.py"
        for func in (n for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))) if isinstance(n, ast.FunctionDef)):

            def is_button(node) -> bool:
                return isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "button"

            held = {t.id for n in ast.walk(func) if isinstance(n, ast.Assign) and is_button(n.value) for t in n.targets if isinstance(t, ast.Name)}
            for call in (n for n in ast.walk(func) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "click_rect" and n.args):
                if is_button(call.args[0]) or (isinstance(call.args[0], ast.Name) and call.args[0].id in held):
                    found.append(f"{chunk}.py:{call.lineno} ({func.name})")
    assert not found, f"toolbar buttons clicked at the probe's full rectangle, not through click_toolbar_button: {found}"


def test_a_drop_down_entry_is_clicked_only_where_the_probe_places_it_in_its_panels_menu(scripts):
    """Chunk 6b item N22 (T3D, round 1's finding 4, as the panels left it): p2c4's ``pick_dropdown`` runs a family's
    variant through the Create drop-down (``driver.run_from_menu``). A variant the probe places in no group, or in
    another family's, is never clicked for: the step fails with its line and no input is sent; and one whose panel's
    drop-down does not open after the click on the panel's name fails there, the entry never clicked."""
    p2c4 = scripts.modules["p2c4"]
    toolbar = {"tab": "sketch", "buttons": {}, "visible": {}, "panel_menus": {"sketch.create": [100, 170, 60, 14]},
               "menu_of": {"sketch.arc.center": {"panel": "sketch.create", "group": "group:sketch.arc"}}}
    run = p2c4.SketchRun(types.SimpleNamespace(read=lambda: {"toolbar": toolbar}, wait_for=lambda *_a, **_k: None), [])
    r = scripts.driver.Result("4", "", "")
    assert run.pick_dropdown(r, "sketch.circle", "sketch.arc.center", "Center Point Arc", "step_04_arc_menu") is False
    assert run.pick_dropdown(r, "sketch.arc", "sketch.arc.tangent", "Tangent Arc", "step_04_arc_menu") is False
    assert "click" not in scripts.sent, scripts.sent
    assert run.pick_dropdown(r, "sketch.arc", "sketch.arc.center", "Center Point Arc", "step_04_arc_menu") is False  # the name clicked, no drop-down
    assert scripts.sent.count("click") == 1 and any("did not open its drop-down" in line for line in r.observed), (scripts.sent, r.observed)


def test_p2c1_s_camera_and_plane_checks_leave_out_what_is_not_the_part(scripts):
    """T3D, p2c1 steps 8 and 10: the camera restored on a canvas 10 px taller than at launch draws the part's box scaled
    by the heights' ratio about the canvas centre (decision 136; the figures measured on the app at fa61044); the
    ViewCube's grey faces below part_mask's 130 px corner and the constraint badges' light grey are not the part."""
    from PIL import Image, ImageDraw

    p2c1 = scripts.modules["p2c1"]
    expected = p2c1.box_on_canvas((463, 217, 902, 554), [292, 208, 782, 413], [292, 198, 782, 423])
    assert [round(v, 1) for v in expected] == [457.7, 207.2, 907.3, 552.4], expected

    canvas = [100, 50, 600, 400]
    shot = Image.new("RGB", (800, 500), p2c1.CANVAS_BG)
    draw = ImageDraw.Draw(shot)
    draw.rectangle([300, 150, 450, 300], fill=(150, 155, 165))  # the part's face, square on
    draw.rectangle([640, 120, 680, 200], fill=(170, 170, 170))  # the ViewCube, reaching 150 px below the canvas's top
    draw.rectangle([150, 380, 165, 392], fill=(200, 200, 200))  # a badge
    draw.rectangle([520, 330, 535, 342], fill=(200, 200, 200))  # another
    assert p2c1.part_box(shot, (0, 0), canvas) == (150, 150, 535, 392), "the ViewCube's corner is left out, the badges are not yet"
    draw.rectangle([640, 120, 680, 200], fill=p2c1.CANVAS_BG)  # step 10's top view: the ViewCube within part_mask's corner
    probe = {"canvas": canvas, "sketch": {"badges": {"c1": [[150, 380, 16, 13]], "c2": [[520, 330, 16, 13]]}}}
    run = p2c1.SketchRun(types.SimpleNamespace(read=lambda: probe), [])
    bbox, fill = p2c1.part_fill(run.canvas_without_badges(shot, (0, 0)))
    assert bbox == (200, 100, 350, 250) and fill > 0.99, (bbox, fill)
    assert p2c1.part_fill(run.canvas_crop(shot, (0, 0)))[1] < 0.3  # the badges counted as part: step 10's failure


def test_every_view_new_then_open_takes_leaves_the_status_bar_s_message_out_of_the_comparison(scripts, tmp_path, monkeypatch):
    """T3D: p2c5's ``step_12_file_new_document`` failed its golden on the status bar's "Saved p2c5.jjcad" alone, the
    view coming 4 to 5 s after the save, at the edge of the message's 4 s; every view ``new_then_open`` compares masks
    the message area alone, from the bar's left end to its first permanent widget (the probe's ``status_message``; the
    selection label beside it stays compared, round 1's finding 3), in the shot's own pixels."""
    from PIL import Image

    p2c5 = scripts.modules["p2c5"]
    pyautogui = sys.modules["pyautogui"]
    monkeypatch.setattr(pyautogui, "screenshot", lambda region=None: Image.new("RGB", (1366, 768)), raising=False)
    probe = {
        "canvas": [292, 208, 782, 413], "status_bar": [5, 700, 1366, 22], "status_message": [5, 700, 1070, 22],
        "status_labels": {"selection": [1075, 702, 30, 18], "renderer": [1105, 702, 140, 18]}, "browser_sketches": {"Sketch1": [40, 400, 80, 18]},
    }  # fmt: skip
    app = types.SimpleNamespace(
        read=lambda: probe, screenshot=lambda: (Image.new("RGB", (1366, 740)), (5, 10)), wait_for=lambda *_a, **_k: probe, activate=lambda: None,
    )  # fmt: skip
    run = p2c5.SketchRun(app, [])
    compared = {}
    monkeypatch.setattr(run, "compare_view", lambda name, image, origin, extra_masks=(), **_k: compared.setdefault(name, list(extra_masks)))  # M-G: layout, fields
    monkeypatch.setattr(run, "controls_named", lambda *_a, **_k: [])
    monkeypatch.setattr(run, "park", lambda: None)
    monkeypatch.setattr(p2c5, "_find_dialog", lambda title, timeout=4.0: None if title == "Unsaved changes" else object())
    r = p2c5.StepResult("12", "", "")
    p2c5.new_then_open(run, r, tmp_path / "p2c5.jjcad", "file")
    message = (0, 690, 1070, 22)  # the message area (5, 700, 1070, 22) less the shot's origin (5, 10): the selection label at x 1075 outside it
    edge = [(0, 0, 1366, 1), (0, 739, 1366, 1), (0, 0, 1, 740), (1365, 0, 1, 740), (0, 0, 8, 8), (1358, 0, 8, 8), (0, 732, 8, 8), (1358, 732, 8, 8)]  # the window's ring and corners (N1), in the 1366 x 740 shot
    assert compared["step_xx_file_new_document"] == [*edge, message] and compared["step_xx_file_opened"] == [*edge, message], compared
    assert scripts.driver.NOT_COMPARED[run.out_dir.name] == {"step_xx_file_open_dialog": p2c5.NATIVE_FILE_DIALOG}


def test_a_value_box_s_caption_is_read_again_when_the_first_read_is_a_neighbour_s(scripts, monkeypatch):
    """S82 (chunk 6b item N15): p2c4 step 9's Major caption once read 'Angle', the probe's caption rectangle and UI
    Automation's labels a moment apart while the box followed the cursor; ``caption_check`` reads both again, up to three
    times, before it judges."""
    from PIL import Image

    p2c4 = scripts.modules["p2c4"]
    monkeypatch.setattr(p2c4.time, "sleep", lambda _s: None)
    reads = iter(["Angle", "Major", "Major"])
    run = types.SimpleNamespace(
        value_boxes=lambda: [{"purpose": "major", "caption": [10, 10, 40, 16], "rect": [60, 10, 50, 20]}],
        control_at=lambda name, rect, kind=None: types.SimpleNamespace(text=next(reads)),
    )
    r = scripts.driver.Result("9", "", "")
    shot = Image.new("RGB", (200, 60), (200, 200, 200))  # the field drawn, not the canvas's background
    assert p2c4.caption_check(run, r, shot, (0, 0), {"purpose": "major"}, "Major"), r.observed
    assert "caption 'Major'" in r.observed[-1], r.observed


def test_a_region_view_stacks_its_widgets_with_their_masks_moved_and_a_sentinel_stays_whole(scripts, tmp_path, monkeypatch):
    """M-G review, major 3: ``Run.shot``'s region branch, driven with a fake UI Automation: the canvas and the status bar
    found by their names and stacked, the edit field's mask, the status bar's message area and the window's bottom
    corners moved into the stacked picture; a chunk's sentinel stays the whole window with its edge and field masks."""
    from handson.uia import Control
    from PIL import Image

    p2c5 = scripts.modules["p2c5"]
    probe = {"status_message": [5, 728, 1000, 22]}
    app = types.SimpleNamespace(read=lambda: probe, screenshot=lambda: (Image.new("RGB", (1366, 740)), (5, 10)))
    run = p2c5.SketchRun(app, [])
    run.out_dir = tmp_path / "p2c5"
    controls = [
        Control("Pane", "", "QApplication.MainWindow.canvas_host", (297, 218, 782, 423), "", None),
        Control("StatusBar", "", "QApplication.MainWindow.StatusBar", (5, 728, 1366, 22), "", None),
        Control("Edit", "", "QApplication.MainWindow.canvas_host.value_box", (400, 300, 60, 20), "", None),
    ]
    monkeypatch.setattr(run, "uia", lambda: types.SimpleNamespace(controls=lambda within=None: controls))
    compared = {}
    monkeypatch.setattr(run, "compare_view", lambda name, image, origin, extra_masks=(), layout=(), fields=True: compared.setdefault(name, (image.size, list(extra_masks), list(layout), fields)))
    r = p2c5.StepResult("4", "", "")
    run.view(r, "step_04_line", "A line drawn; the status bar reads 'Pick the second point'.", mask_status_message=True)
    size, masks, layout, fields = compared["step_04_line"]
    assert layout == [("canvas", (0, 0, 782, 423)), ("status", (0, 431, 1366, 22))] and size == (1366, 453) and fields is False, (layout, size)
    assert (103, 82, 60, 20) in masks, masks  # the value box's field (its caret), in the canvas's part
    assert (0, 431, 1000, 22) in masks, masks  # the status bar's message area, in the status bar's part
    assert (0, 445, 8, 8) in masks and (1358, 445, 8, 8) in masks, masks  # the window's bottom corners, where the status bar meets them
    run.view(r, "step_00_new_document", "Ctrl+N: a new, empty document.")  # p2c5's first sentinel
    size, masks, layout, fields = compared["step_00_new_document"]
    assert layout == [("window", (0, 0, 1366, 740))] and size == (1366, 740) and fields is False, layout
    assert (395, 290, 60, 20) in masks and (0, 732, 8, 8) in masks, masks  # the field and the bottom-left corner in the window's own pixels


@pytest.mark.timing
def test_the_state_beside_a_view_is_read_once_its_file_is_quiet(scripts, tmp_path):
    """M-G review, major 3: ``view_state`` waits for the dump to be a quarter second old (the writer polls every 100
    ms) and gives its digest."""
    p2c5 = scripts.modules["p2c5"]
    path = tmp_path / "state.json"
    path.write_text(json.dumps({"schema": "jjcad.state/1", "app": {"version": "0.1"}, "document": {"path": "C:/t/a.jjcad"}, "mode": "model"}), encoding="utf-8")
    app = types.SimpleNamespace(state_path=path, state=lambda: json.loads(path.read_text(encoding="utf-8")))
    run = p2c5.SketchRun(app, [])
    start = time.monotonic()
    state = run.view_state()
    assert time.monotonic() - start >= 0.2, "the dump was read before it had been quiet a quarter second"
    assert state == {"document": {"path": "a.jjcad"}, "mode": "model"}, state


def test_a_region_shot_and_a_whole_screen_shot_leave_out_what_shows_behind_the_app(scripts, tmp_path, monkeypatch):
    """N1's review: the masks reach the comparison of a region shot and of a whole-screen one (the taskbar's band stays)."""
    from PIL import Image

    p2c5 = scripts.modules["p2c5"]
    pyautogui = sys.modules["pyautogui"]
    monkeypatch.setattr(pyautogui, "screenshot", lambda region=None: Image.new("RGB", (151, 158) if region else (1366, 768)), raising=False)
    probe = {"window_frame": [8, 10, 1350, 704]}
    app = types.SimpleNamespace(read=lambda: probe)
    run = p2c5.SketchRun(app, [])
    run.out_dir = tmp_path
    monkeypatch.setattr(scripts.driver, "REPO", tmp_path)
    compared = {}
    monkeypatch.setattr(run, "compare_view", lambda name, image, origin, extra_masks=(): compared.setdefault(name, list(extra_masks)))
    run.shot_region("a_menu", (1200, 40, 151, 158))
    assert (150, 0, 1, 158) in compared["a_menu"] and (0, 0, 151, 1) in compared["a_menu"]
    run.shot_region("the_screen")
    assert (1358, 10, 8, 704) in compared["the_screen"] and (0, 0, 1366, 10) in compared["the_screen"], compared


def test_a_view_that_reaches_the_taskbar_leaves_the_whole_strip_out_and_a_change_above_it_still_fails(scripts, tmp_path, monkeypatch):
    """Chunk 6b item M-P (PL27's finding: the taskbar's weather and the clock's date differed between a view and its
    golden): two pictures that differ only inside the taskbar's strip compare equal, whole-screen and in a region that
    reaches into the strip, with the window itself reaching under the taskbar so that only the work area's mask covers
    it; a difference above the strip still fails."""
    from PIL import Image, ImageDraw

    p2c5 = scripts.modules["p2c5"]
    views = sys.modules["handson.views"]
    pyautogui = sys.modules["pyautogui"]
    monkeypatch.setattr(scripts.driver, "work_area", lambda: (0, 0, 1366, 720))  # the screen's own: the taskbar is y 720 to 768
    golden = Image.new("RGB", (1366, 768), (40, 40, 40))
    monkeypatch.setattr(pyautogui, "screenshot", lambda region=None: golden.crop((region[0], region[1], region[0] + region[2], region[1] + region[3])) if region else golden.copy(), raising=False)
    app = types.SimpleNamespace(read=lambda: {"window_frame": [0, 8, 1366, 760]})  # the window off the work area, under the taskbar
    run = p2c5.SketchRun(app, [])
    run.out_dir = tmp_path
    monkeypatch.setattr(scripts.driver, "REPO", tmp_path)
    compared = {}
    monkeypatch.setattr(run, "compare_view", lambda name, image, origin, extra_masks=(): compared.setdefault(name, list(extra_masks)))
    run.shot_region("the_screen")
    run.shot_region("a_dialog", (1000, 700, 200, 60))  # its lower 40 px over the taskbar

    weather = golden.copy()
    ImageDraw.Draw(weather).rectangle((0, 720, 1365, 767), fill=(250, 250, 250))  # the whole strip another colour: 54F for 43F, the date
    figures = views.compare(golden, weather, compared["the_screen"])
    assert figures["ok"] and figures["differing"] == 0, f"a whole-screen view failed on the taskbar's strip alone: {views.reason(figures)}"
    region = (1000, 700, 1200, 760)
    figures = views.compare(golden.crop(region), weather.crop(region), compared["a_dialog"])
    assert figures["ok"] and figures["differing"] == 0, f"a region view that reaches into the taskbar failed on the strip alone: {views.reason(figures)}"

    above = golden.copy()
    ImageDraw.Draw(above).rectangle((600, 670, 640, 710), fill=(250, 250, 250))  # 41 x 41 px of the window, just above the strip
    assert not views.compare(golden, above, compared["the_screen"])["ok"], "a change above the taskbar's strip no longer fails the view"
    assert views.off_work_area_masks((1366, 768), (0, 0), None) == []  # the work area not read: nothing masked for it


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


@pytest.mark.parametrize("fault", ["", "recovered", "start"], ids=["the relaunch works", "the second app never ready", "its start refused"])
def test_the_relaunch_after_a_killed_app_sends_nothing_with_the_guard_off(scripts, monkeypatch, fault):
    """Item E13's step 9 (its review's blocker): the guard stays on over the kill and the next launch, until the new
    app's own start; where that launch or start fails, no key goes to whatever is in front, and every app is closed."""
    module, driver = scripts.modules["p25c1"], scripts.driver
    monkeypatch.setattr(module, "SAMPLE_STEPS", {9: module.relaunch})
    scripts.never_ready = fault if fault == "recovered" else ""
    if fault == "start":
        real, starts = module.start_input, []

        def start_input(app, notes):
            starts.append(app.tag)
            if len(starts) == 2:
                raise RuntimeError("Windows gave no process list")
            return real(app, notes)

        monkeypatch.setattr(module, "start_input", start_input)
    module.main(["--steps", "9"])
    assert all(scripts.sent_guarded), (scripts.sent, scripts.sent_guarded)
    killed = [e for e in scripts.events if e[0] == "kill"]
    assert killed == [("kill", "recovery", APP_PID)] and scripts.opened == [None, APP_PID]  # the second launch is inside the first's guard
    assert [e[1] for e in scripts.events if e[0] == "close"] == ["recovered"] and driver._GUARDED == {}
    if fault == "start":
        assert "STOPPED: " in json.dumps(json.loads((module.OUT_DIR / "summary.json").read_text(encoding="utf-8")))


def test_no_app_is_launched_on_a_folder_a_launch_did_not_make(scripts, tmp_path, monkeypatch):
    """No process is started here whatever the driver does, and no folder of anyone's is handed to it but the test's
    own (E13's review, round 2): a launch reads, writes and, when it is refused, clears the folder it made."""
    launched: list = []
    monkeypatch.setattr(scripts.driver.tied, "launch", lambda *args, **kwargs: launched.append(args))
    temp = tmp_path / "temp"
    (temp / "someone").mkdir(parents=True)
    monkeypatch.setattr(scripts.driver.tempfile, "gettempdir", lambda: str(temp))
    (tmp_path / "jjcad_handson_x").mkdir()
    for folder in (temp / "someone", tmp_path / "jjcad_handson_x", temp / "jjcad_handson_absent"):
        with pytest.raises(RuntimeError, match="not a data folder a hands-on launch made"):
            scripts.driver.App([], "recovered", data_dir=folder)
    assert launched == []


def test_a_refused_launch_keeps_the_folder_it_was_given_and_clears_the_one_it_made(scripts, tmp_path, monkeypatch):
    temp = tmp_path / "temp"
    given = temp / "jjcad_handson_left"
    given.mkdir(parents=True)
    (given / "copy.jjcad").write_text("what the crash left", encoding="utf-8")
    (given / "rects.json").write_text("{}", encoding="utf-8")
    made = temp / "jjcad_handson_made"

    def refused(*_args, **_kwargs):
        raise OSError("the app could not be started")

    def mkdtemp(prefix):
        made.mkdir()
        return str(made)

    monkeypatch.setattr(scripts.driver.tied, "launch", refused)
    monkeypatch.setattr(scripts.driver.tempfile, "gettempdir", lambda: str(temp))
    monkeypatch.setattr(scripts.driver.tempfile, "mkdtemp", mkdtemp)
    for folder in (given, None):
        with pytest.raises(OSError, match="could not be started"):
            scripts.driver.App([], "recovered", data_dir=folder)
    assert (given / "copy.jjcad").is_file() and not (given / "rects.json").exists() and not made.exists()
