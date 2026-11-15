"""Phase 2.5's hands-on check (``p25c1``): the steps each UI item of the phase adds, by real input on the real window.

The step list is the SPEC's (``docs/specs/phase-2-5.md``, "The step list of ``tools/handson/p25c1.py``"); each UI item
writes its step here as it is built and runs it with ``--steps`` at its end (decision 186), and the phase's close-out
runs the whole script (decision 181). A step keeps the SPEC's number, so the script grows out of order:

    python tools/handson_check.py --chunk p25c1              # every step written so far
    python tools/handson_check.py --chunk p25c1 --steps 15   # one step; the other steps' views kept from the last run

Verdicts come from the screenshot's pixels, from the text of a Qt control read through UI Automation and from the
app's state dump; every view is compared with its hands-on golden (a view with none is NEW-VIEW and listed) and read
at full size before its golden is promoted.
"""

from __future__ import annotations

import argparse
import sys
import time
import traceback
from pathlib import Path

import pyautogui

from handson import p2c5
from handson.driver import App, OUT_ROOT, OutsideApp, Result, foreground_owner, fresh_out_dir, start_input, unguard_input
from handson.p2c4 import press, typed
from handson.p2c6 import GateRun, canvas_count, clear_steps, earlier_run, merged, new_document

OUT_DIR = OUT_ROOT / "p25c1"
TITLE = "Phase 2.5 (p25c1, the engine foundations' UI steps)"
STEPS = [
    (
        15,
        "E3a: in a new design S, box, Enter: Box, which has no dialog until Phase 4, executes at once on its defaults (40 x 20 x 10 mm) as one undo step: "
        'a box in the view, the title marked changed, no "Command failed" box (before E3a the search ran Box\'s Phase 0 callback with the session alone '
        "and it failed). Ctrl+Z: the box gone.",
    ),
]
STEP_TEXT = dict(STEPS)
STEP_TITLES = {
    15: "E3a: Box picked in the S search makes a box",
}


class Run(GateRun):
    """p2c6's run with this chunk's report folder."""

    def __init__(self, app: App, results: list[Result]) -> None:
        super().__init__(app, results)
        self.out_dir = OUT_DIR


def is_model(colour) -> bool:
    """A shaded face of a body: grey-blue, at least 100 in every channel, blue the most (not the background, a grid
    line or the sketch's blue; as p2c6b's ``model_drawn`` reads it). The ViewCube's faces are the same colour, so a
    count is judged against the empty view's (the first run of step 15 counted 1227 with no body)."""
    return min(colour) >= 100 and colour[0] <= colour[1] <= colour[2] and colour[2] - colour[0] <= 40


def step_15(run: Run) -> None:
    r = run.begin("15", "Ctrl+N; S; box; Enter; Ctrl+Z", STEP_TEXT[15])
    if not new_document(run, r):
        return
    run.park()
    shot, origin = run.view(
        r, "step_15_empty", "A new, empty design: no body in the view, the title Untitled with no star.", settle=0.4, mask_status_message=True
    )
    empty = canvas_count(run, shot, origin, is_model)
    press("s")
    if run.app.wait_for("command_search", True, timeout=2.0) is None:
        r.check(False, "S did not open the command search box")
        return
    typed("box")
    time.sleep(0.4)
    rows = list((run.app.read().get("command_search") or {}).get("rows") or {})
    run.view(
        r,
        "step_15_search",
        "S, box: the command search open over the canvas, its field reading box and the Box row first in the list, highlighted.",
        settle=0.4,
        mask_status_message=True,
    )
    r.check(rows[:1] == ["solid.box"], f"Box is the first row of the search ({rows[:4]})")
    press("enter")
    time.sleep(1.0)
    run.park()
    shot, origin = run.view(
        r,
        "step_15_box",
        "Enter: the search closed and a box in the view (the first body, so the view fits it); the title reads Untitled* (the design is changed); "
        'no "Command failed" box; the timeline holds Box1.',
        settle=0.6,
        mask_status_message=True,
    )
    drawn = canvas_count(run, shot, origin, is_model)
    r.check(
        drawn > empty + 2000, f"a body's shaded faces are drawn in the view ({drawn} model-coloured pixels sampled; {empty} before, the ViewCube's own faces)"
    )
    state = run.app.state()
    document, undo = state.get("document") or {}, state.get("undo") or {}
    features = [(f.get("name"), f.get("type")) for f in document.get("features") or []]
    r.check(features == [("Box1", "Box")], f"the design holds one feature, Box1 ({features})")
    r.check(
        document.get("modified") is True and undo.get("labels") == ["Add Box1"],
        f"the design is marked changed and the box is one undo step (modified {document.get('modified')}, undo {undo.get('labels')})",
    )
    _pid, title = foreground_owner()
    r.check(title.startswith("Untitled*"), f"the window's title marks the design changed ('{title}')")
    r.check(run.app.read().get("command_search") in (None, False, {}), "the search box closed")
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.8)
    run.park()
    shot, origin = run.view(
        r, "step_15_undone", "Ctrl+Z: one Undo takes the box away: an empty view again, the timeline empty.", settle=0.5, mask_status_message=True
    )
    left = canvas_count(run, shot, origin, is_model)
    features = [(f.get("name"), f.get("type")) for f in (run.app.state().get("document") or {}).get("features") or []]
    r.check(
        abs(left - empty) <= 20 and features == [],
        f"the box is gone after one Undo ({left} model-coloured pixels, {empty} in the empty view before it; features {features})",
    )
    r.note(
        "Item E3a: Session.invoke executes a command that has an execute and no dialog at once, in a transaction of its own (one undo step). "
        "Box's default sizes stand in for its dialog until Phase 4. tests/ui/test_command_search.py holds this on rendered pixels, and Fillet's refusal in the status bar."
    )


SAMPLE_STEPS = {15: step_15}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Phase 2.5 hands-on check (the steps each UI item of the phase adds)")
    parser.add_argument("--steps", default="", help="comma-separated steps to run (default: all); a re-run keeps the other steps' views from the last run")
    parser.add_argument(
        "--finalize", default="", metavar="SEEN_JSON", help="no app: rewrite handson_out/p25c1/REPORT.md from views.json and the session's readings"
    )
    args = parser.parse_args(argv)
    if args.finalize:
        return p2c5.finalize(Path(args.finalize), OUT_DIR)
    wanted = sorted({int(s) for s in args.steps.split(",") if s.strip()}) or list(SAMPLE_STEPS)
    earlier = earlier_run(OUT_DIR) if args.steps else None
    if earlier is None:
        fresh_out_dir(OUT_DIR)  # the report folder and this chunk's earlier hands-on candidates cleared
    else:
        clear_steps(OUT_DIR, wanted)
    results: list[Result] = []
    notes: list[str] = []
    screen = pyautogui.size()
    notes.append(f"Screen {screen.width} x {screen.height}; pyautogui fail-safe on (top-left corner aborts).")
    try:
        app = App([], "new")
        try:
            app.wait_ready()
            start_input(app, notes)  # the input guard on (KB B10)
            run = Run(app, results)
            for number in wanted:
                try:
                    SAMPLE_STEPS[number](run)
                except pyautogui.FailSafeException:
                    raise
                except Exception as exc:  # noqa: BLE001 - one broken step must not stop the report
                    r = run.current if run.current is not None and run.current.step == str(number) else run.begin(str(number), "", STEP_TEXT[number])
                    r.end_views()
                    r.check(False, f"the step could not be completed by the script: {exc!r} ({traceback.format_exc(limit=3).splitlines()[-3].strip()})")
                    pyautogui.press("esc")
        finally:
            app.close()
            unguard_input()
    except RuntimeError as exc:  # an app that did not start: the steps run so far still get their report
        notes.append(f"STOPPED: {exc}.")
    except OutsideApp as exc:
        notes.append(f"STOPPED by the input guard: {exc}.")
    except pyautogui.FailSafeException:
        notes.append("ABORTED by the mouse fail-safe (top-left corner).")
    data = p2c5.results_data(results, notes, OUT_DIR, TITLE, STEP_TITLES)
    if earlier is not None:
        data = merged(earlier, data, wanted)
    report = p2c5.write_data_report(data, OUT_DIR)
    print(f"report: {report}")
    for step in data["steps"]:
        print(f"step {step['step']}: {step['first_pass']} (the script's first pass; {len(step['views'])} views to read)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
