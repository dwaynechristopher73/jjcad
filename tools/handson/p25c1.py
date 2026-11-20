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
import json
import math
import sys
import time
import traceback
from pathlib import Path

import pyautogui

from handson import p2c5
from handson.driver import App, OUT_ROOT, OutsideApp, Result, foreground_owner, fresh_out_dir, start_input, unguard_input
from handson.p2c1 import _find_dialog
from handson.p2c4 import draw_line, press, typed
from handson.p2c6 import GateRun, canvas_count, clear_steps, dimension_at, earlier_run, merged, new_document, sketch_on_xy

OUT_DIR = OUT_ROOT / "p25c1"
TITLE = "Phase 2.5 (p25c1, the engine foundations' UI steps)"
STEPS = [
    (
        1,
        "E3b: in a new design a sketch on XY, the bracket drawn (six lines closed into an L) and dimensioned (its width and its height), then Ctrl+Z and "
        "Ctrl+Y. The record of commands, a file in JJ CAD's own folder, holds one line for each step in the order of the clicks: the sketch added and "
        "entered, each line, each dimension, the undo and the redo, each naming the step it took back or did again; rebuilt from the record, the undo "
        "list is the one the app holds. Since items E5b to E5f every step is a typed command named on its line, and the record replayed on a new "
        "design with no window gives the state the window shows.",
    ),
    (
        3,
        "E4: in a new design S, box, Enter (the design is changed), then Ctrl+N. New is of class destructive: with unsaved changes the class's check "
        "asks first, in JJ CAD's own box (Save, Don't Save, Cancel). Cancel keeps the design: the box is still in the view and the title still marked "
        "changed. Ctrl+N again and Don't Save: a new, empty design. The step's other half, a machine-class command of a test add-on typed by its alias "
        "and refused with its code in the status bar, is written by item E12, which brings the add-on.",
    ),
    (
        4,
        "E6b: in a new design a sketch on XY, two lines that do not meet (0, -20) to (20, -20) and (30, -15) to (30, 10); Fillet, click each line. "
        'The status bar says why, unchanged ("The lines do not meet: the fillet would touch ... and Fillet does not lengthen a line"), with the fix '
        'beside it as a small button, "Fix: extend both lines to their corner". A click on it brings both lines to their corner (30, -20), joined, '
        "as one undo step; Esc, then Ctrl+Z takes both back.",
    ),
    (
        15,
        "E3a: in a new design S, box, Enter: Box, which has no dialog until Phase 4, executes at once on its defaults (40 x 20 x 10 mm) as one undo step: "
        'a box in the view, the title marked changed, no "Command failed" box (before E3a the search ran Box\'s Phase 0 callback with the session alone '
        "and it failed). Ctrl+Z: the box gone.",
    ),
]
STEP_TEXT = dict(STEPS)
STEP_TITLES = {
    1: "E3b: the bracket drawn and dimensioned; the record of commands line by line",
    3: "E4: New with unsaved changes asks first; Cancel keeps the design",
    4: "E6b: a refused Fillet's fix offered beside its sentence; one click runs it as one undo step",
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


BRACKET = [(-45, 10), (-5, 10), (-5, 25), (-30, 25), (-30, 50), (-45, 50), (-45, 10)]  # an L, 40 x 40 mm, its legs 15 wide


def record_of(run: Run) -> tuple[Path | None, list[dict]]:
    """The open design's record of commands as it is on disk: the newest file of the script's own data folder
    (``<data folder>/journal/<stamp>-<n>.jsonl``, item E3b) and its lines, the header first."""
    folder = run.app.data_dir / "journal"
    files = sorted(folder.glob("*.jsonl"), key=lambda path: (path.stem.rsplit("-", 1)[0], int(path.stem.rsplit("-", 1)[1]))) if folder.is_dir() else []
    if not files:
        return None, []
    return files[-1], [json.loads(text) for text in files[-1].read_text(encoding="utf-8").splitlines() if text.strip()]


def undo_lists(steps: list[dict]) -> tuple[list, list]:
    """The undo and redo lists as the record tells them, oldest first: a step that raised the undo depth by its command
    (a line made outside execute by its undo label), an undo and a redo moving the last one across; a line that left
    the depth as it was (a save) is no undo step."""
    done: list = []
    redo: list = []
    for line in steps:
        if line.get("ok") is False:
            continue
        if line.get("command") == "edit.undo" and done:
            redo.append(done.pop())
        elif line.get("command") == "edit.redo" and redo:
            done.append(redo.pop())
        elif line.get("undo_depth", 0) > len(done):
            done.append(line.get("label") if line.get("untyped") else line.get("command"))
            redo.clear()
    return done, redo


WINDOW_ONLY = ("app", "selection")  # a state dump's parts that are the window's or the build's, not the design's


def replayed_with_no_window(steps: list[dict]) -> dict:
    """The record's steps replayed on a new design in a session with no window, and its state dump: in a process of
    its own (``handson.no_window``), never this script's, where the OCR's ``winrt`` has loaded an older MSVCP140 that
    JJ CAD's core crashes in (S134)."""
    from handson.no_window import replay

    return replay(steps)


def design_part(state: dict) -> dict:
    """A state dump without what is the window's: the selections, the sketch's message and its running tool (as the
    replay check of the UI tests reads it, ``tests/replay_parity.py``)."""
    out = {key: value for key, value in state.items() if key not in WINDOW_ONLY}
    if isinstance(out.get("sketch"), dict):
        out["sketch"] = {key: value for key, value in out["sketch"].items() if key not in ("selection", "message", "tool")}
    return out


def differences(a: dict, b: dict, path: str = "") -> list[str]:
    """The places where two state dumps differ, by path (the first ten)."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for key in sorted(set(a) | set(b), key=str):
            out += differences(a.get(key), b.get(key), f"{path}/{key}") if key in a and key in b else [f"{path}/{key}"]
        return out[:10]
    return [] if a == b else [path or "/"]


def step_1(run: Run) -> None:
    r = run.begin(
        "1", "Ctrl+N; a sketch on XY; L: the bracket's six lines; D: its width 40 and its height 40; Ctrl+Z; Ctrl+Y; the record of commands read", STEP_TEXT[1]
    )
    if not new_document(run, r) or not sketch_on_xy(run, r, (-20, 30), 80):
        return
    draw_line(run, BRACKET)
    width, _reading = dimension_at(run, [(-25, 10)], (-25, 3), "40")
    height, _reading = dimension_at(run, [(-45, 30)], (-53, 30), "40")
    if width is None or height is None:
        run.fail(r, "no_dimension", f"a dimension was not made (width {width}, height {height})")
        return
    run.rest()
    run.view(
        r,
        "step_01_bracket",
        "The bracket drawn and dimensioned: six lines closed into an L (its profile filled), a 40 along its bottom line and a 40 along its left line.",
        settle=0.5,
        mask_status_message=True,
    )
    before = run.app.state().get("undo") or {}
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.8)
    run.rest()
    run.view(
        r,
        "step_01_undone",
        "Ctrl+Z: the last step is taken back, the 40 typed into the left line's dimension: it reads the length as drawn again (40.093), "
        "the bracket and the bottom line's 40 as they were.",
        settle=0.5,
        mask_status_message=True,
    )
    undone = run.app.state().get("undo") or {}
    pyautogui.hotkey("ctrl", "y")
    time.sleep(0.8)
    run.rest()
    after = run.app.state().get("undo") or {}
    r.check(
        undone.get("depth") == (before.get("depth") or 0) - 1 and after.get("labels") == before.get("labels") and after.get("redo_depth") == 0,
        f"Ctrl+Z took one step back and Ctrl+Y did it again (undo depth {before.get('depth')}, {undone.get('depth')}, {after.get('depth')})",
    )
    path, lines = record_of(run)
    if path is None or not lines:
        run.fail(r, "no_record", f"no record of commands in the script's data folder ({run.app.data_dir / 'journal'})")
        return
    header, steps = lines[0], lines[1:]
    r.check(
        header.get("journal") == "jjcad.journal/1" and (header.get("design") or {}).get("start") == "new" and (header.get("design") or {}).get("path") is None,
        f"the record is {path.name} in JJ CAD's own folder and its first line says how the design began ({header.get('journal')}, {header.get('design')})",
    )
    r.check([line.get("seq") for line in steps] == list(range(1, len(steps) + 1)), f"its steps are numbered from 1 with none missing ({len(steps)} lines)")
    commands = [line.get("command") for line in steps if line.get("command") != "file.new"]  # Ctrl+N's own line made the design
    first = next((line for line in steps if line.get("command") == "sketch.create"), {})
    r.check(
        commands[:1] == ["sketch.create"] and "XY" in json.dumps(first.get("params") or {}),
        f"the click on the XY square is its first line: the sketch made on XY and entered ({commands[:1]}, {first.get('params')})",
    )
    told, told_redo = undo_lists(steps)
    r.check(
        len(told) == len(after.get("labels") or []) and len(told_redo) == len(after.get("redo_labels") or []),
        f"read line by line, the record gives the undo list the app holds: each click that drew or dimensioned is one line naming its command ({told})",
    )
    drawn = [command for command in told if command == "sketch.line"]
    r.check(len(drawn) == 6, f"six of them are the bracket's six lines, one for each click that ended a line ({len(drawn)} sketch.line)")
    last_two = steps[-2:]
    target = max((line["seq"] for line in steps[:-2] if line.get("undo_depth") == before.get("depth")), default=None)
    r.check(
        [line.get("command") for line in last_two] == ["edit.undo", "edit.redo"] and last_two[0].get("undoes") == target and last_two[1].get("redoes") == target,
        f"Ctrl+Z and Ctrl+Y are the last two lines and name the step they took back and did again (step {target}: "
        f"{[(line.get('command'), line.get('undoes', line.get('redoes'))) for line in last_two]})",
    )
    untyped = [line.get("label") for line in steps if line.get("untyped")]
    r.check(
        not untyped and all(line.get("command") for line in steps),
        f"every line names its command and none was made outside execute ({len(steps)} lines; untyped: {untyped})",
    )
    window = run.app.state()
    try:
        replayed = replayed_with_no_window(lines)
    except Exception as exc:  # noqa: BLE001 - a replay that raises is the finding, said in the check
        r.check(False, f"the record replayed on a new design with no window gives the state the window shows (the replay raised {type(exc).__name__}: {exc})")
    else:
        places = differences(design_part(replayed), design_part(window))
        r.check(not places, f"the record replayed on a new design with no window gives the state the window shows (they differ at: {places or 'nothing'})")
    design = (window.get("document") or {}).get("path")
    r.check(design is None and path.parent == run.app.data_dir / "journal", f"the design has no file and the record is not beside one ({path.parent})")
    r.note(
        "Item E3b: every committed step is one JSON line of the design's record (jjcad/core/journal.py). Since items E5b to E5f each of the sketch's "
        "tools, constraints and dimensions runs through execute, so every line names its typed command, and the record, replayed on a new design in a "
        "session with no window in the script's own process, gives the state dump the window shows (its selections, the sketch's message and running "
        "tool left out, as tests/replay_parity.py reads it). tests/unit/test_journal.py holds the record's lines, history.list, history.diff and the replay."
    )


def design_of(run: Run) -> tuple[list, bool | None]:
    """The open design's feature names and whether it is marked changed, from the state dump."""
    document = run.app.state().get("document") or {}
    return [f.get("name") for f in document.get("features") or []], document.get("modified")


def step_3(run: Run) -> None:
    r = run.begin("3", "Ctrl+N; S; box; Enter; Ctrl+N; Cancel; Ctrl+N; Don't Save", STEP_TEXT[3])
    if not new_document(run, r):
        return
    press("s")
    if run.app.wait_for("command_search", True, timeout=2.0) is None:
        r.check(False, "S did not open the command search box")
        return
    typed("box")
    time.sleep(0.4)
    press("enter")
    time.sleep(1.0)
    run.park()
    r.check(design_of(run) == (["Box1"], True), f"the design holds Box1 and is marked changed before New is asked for ({design_of(run)})")
    pyautogui.hotkey("ctrl", "n")
    if _find_dialog("Unsaved changes", timeout=4.0) is None:
        run.fail(r, "no_question", "Ctrl+N asked nothing, though the design has unsaved changes")
        return
    words = run.box_message("unsaved_changes")
    run.view(
        r,
        "step_03_question",
        "Ctrl+N with unsaved changes: JJ CAD's own box over the window, titled Unsaved changes, asking 'Save changes to Untitled?' with "
        "'Your changes will be lost if you don't save them.' and three buttons, Save (the default), Don't Save and Cancel; the box still in the view behind it.",
        settle=0.4,
        mask_status_message=True,
    )
    r.check(words == "Save changes to Untitled?", f"the box asks about the open design by its name ('{words}')")
    r.check(design_of(run) == (["Box1"], True), f"nothing is replaced while the question stands ({design_of(run)})")
    cancel = run.control("unsaved_changes_cancel", within="unsaved_changes")
    if cancel is None:
        run.fail(r, "no_cancel", "the question has no Cancel button")
        return
    run.click_control(cancel)
    time.sleep(0.8)
    run.park()
    run.view(
        r,
        "step_03_kept",
        "Cancel: the question is gone and the design is kept: the box still in the view, the timeline still holding Box1, the title still Untitled*.",
        settle=0.5,
        mask_status_message=True,
    )
    _pid, title = foreground_owner()
    r.check(
        _find_dialog("Unsaved changes", timeout=1.0) is None and design_of(run) == (["Box1"], True) and title.startswith("Untitled*"),
        f"Cancel kept the design and its changed mark ({design_of(run)}, title '{title}')",
    )
    pyautogui.hotkey("ctrl", "n")
    if _find_dialog("Unsaved changes", timeout=4.0) is None:
        run.fail(r, "no_second_question", "the second Ctrl+N asked nothing, though the design is still changed")
        return
    dont = run.control("unsaved_changes_dont_save", within="unsaved_changes")
    if dont is None:
        run.fail(r, "no_dont_save", "the question has no Don't Save button")
        return
    run.click_control(dont)
    time.sleep(1.0)
    run.park()
    run.view(
        r, "step_03_new", "Ctrl+N again and Don't Save: a new, empty design: no body in the view, the timeline empty, the title Untitled with no star.",
        settle=0.5, mask_status_message=True,
    )
    r.check(design_of(run) == ([], False), f"Don't Save went ahead: the new design is empty and not marked changed ({design_of(run)})")
    r.note(
        "Item E4: a command's permission class is judged on every way in (jjcad/core/permission.py). New and Open are destructive: what is at risk is the "
        "open design's unsaved changes, and their own unsaved-changes box is the question for the person at the window. tests/ui/test_permission_box.py "
        "holds this box, the window's own box for a destructive command with no question of its own (naming who asks) and a machine command's refusal in "
        "the status bar with its code, on rendered pixels; tests/unit/test_permission_classes.py holds the paths with no window. The machine-class stub of "
        "a test add-on, typed by its alias, joins this step with item E12."
    )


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


def bright_in(shot, origin, rect) -> int:
    """Light pixels (text on the dark status bar) inside a screen rectangle of a window shot."""
    x0, y0, w, h = rect
    return sum(
        min(shot.getpixel((x - origin[0], y - origin[1]))[:3]) >= 150
        for x in range(x0, x0 + w)
        for y in range(y0, y0 + h)
        if 0 <= x - origin[0] < shot.width and 0 <= y - origin[1] < shot.height
    )


def mm_lines(run: Run) -> dict:
    """The open sketch's entities from the state dump, their points in sketch millimetres (the probe's are screen pixels)."""
    return (run.app.state().get("sketch") or {}).get("entities") or {}


def step_4(run: Run) -> None:
    r = run.begin("4", "Ctrl+N; sketch on XY; L twice; Fillet: each line; the offer; Esc; Ctrl+Z", STEP_TEXT[4])
    if not new_document(run, r) or not sketch_on_xy(run, r, (15.0, -5.0), 70.0):
        return
    draw_line(run, [(0.0, -20.0), (20.0, -20.0)])
    draw_line(run, [(30.0, -15.0), (30.0, 10.0)])
    if not p2c5.click_button(run, r, "sketch.fillet", "fillet"):
        return
    run.click_mm(15.0, -20.0)  # the first line
    run.click_mm(30.0, 0.0)  # the second: they do not meet
    run.park()
    shot, origin = run.view(
        r,
        "step_04_offer",
        "Fillet refused: the status bar reads 'The lines do not meet: the fillet would touch the second line beyond its near end, and Fillet does not "
        "lengthen a line' (cut to fit, its whole text the tooltip), and right after it a small button 'Fix: extend both lines to their corner'; the two "
        "lines as drawn, apart.",
        settle=0.6,
    )
    data = run.app.read()
    offer, label = data.get("status_offer"), data.get("status_offer_text", "")
    lit = bright_in(shot, origin, offer) if offer else 0
    r.check(offer is not None and lit >= 40, f"a button is drawn beside the sentence ({lit} light pixels in its box {offer})")
    r.check(label == "Fix: extend both lines to their corner", f"the button offers the fix ('{label}')")
    lines = mm_lines(run)  # the clicks land on pixel places: the lines as drawn, within half a millimetre
    first, second = lines_named(lines, (0.0, -20.0), (20.0, -20.0), 0.5), lines_named(lines, (30.0, -15.0), (30.0, 10.0), 0.5)
    r.check(first is not None and second is not None and len(lines) == 2, f"the refusal changed nothing: both lines as drawn ({first}, {second})")
    if offer is None or first is None or second is None:
        return
    drawn = {eid: dict(lines[eid]["points"]) for eid in (first, second)}
    corner = crossing(drawn[first]["start"], drawn[first]["end"], drawn[second]["start"], drawn[second]["end"])
    depth = len((run.app.state().get("undo") or {}).get("labels") or [])
    pyautogui.click(offer[0] + offer[2] // 2, offer[1] + offer[3] // 2)
    time.sleep(0.8)
    run.park()
    run.view(r, "step_04_fixed", "The click: both lines go on to their corner at (30, -20) and meet there; the button is gone; the status bar 'Extended ... to the corner'.", settle=0.6)
    lines = mm_lines(run)
    undo = (run.app.state().get("undo") or {}).get("labels") or []
    at_corner = [eid for eid in (first, second) if any(math.dist(p, corner) < 1e-6 for p in lines[eid]["points"].values())]
    r.check(len(at_corner) == 2, f"both lines end at their corner ({corner[0]:.3f}, {corner[1]:.3f}) ({at_corner})")
    r.check(len(undo) == depth + 1 and run.app.read().get("status_offer") is None, f"the fix is one undo step ({undo[depth:]}) and its button is gone")
    press("esc")
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.8)
    run.park()
    run.view(r, "step_04_undone", "Esc, then Ctrl+Z: one Undo takes both lines back to where they were drawn, apart.", settle=0.6, mask_status_message=True)
    lines = mm_lines(run)
    back = all(eid in lines and all(math.dist(lines[eid]["points"][k], drawn[eid][k]) < 1e-9 for k in ("start", "end")) for eid in drawn)
    r.check(back, "one Ctrl+Z takes both lines back to where they were drawn")
    r.note(
        "Item E6b: a refusal carries its own code and, where a command mends its cause, that command as its fix (jjcad/core/errors.py, Fix); the "
        "status bar offers the first fix right after the sentence (jjcad/ui/main_window.py, StatusBar.offer) and a click runs it through the typed "
        "command, one undo step. tests/ui/sketch/test_refusal_offer.py holds this on rendered pixels; tests/unit/sketch/test_refusal_fixes.py holds "
        "the codes and the fixes of a conflict and an over-constraining dimension."
    )


def crossing(a, c, b, d) -> tuple[float, float]:
    """Where the line through ``a`` and ``c`` crosses the line through ``b`` and ``d``."""
    (ux, uy), (vx, vy) = (c[0] - a[0], c[1] - a[1]), (d[0] - b[0], d[1] - b[1])
    t = ((b[0] - a[0]) * vy - (b[1] - a[1]) * vx) / (ux * vy - uy * vx)
    return (a[0] + t * ux, a[1] + t * uy)


def lines_named(lines: dict, a, b, tol: float = 1e-6) -> str | None:
    """The line whose ends are ``a`` and ``b`` (either way round), or None."""
    for eid, info in lines.items():
        if info.get("type") == "line":
            s, e = info["points"]["start"], info["points"]["end"]
            if (math.dist(s, a) <= tol and math.dist(e, b) <= tol) or (math.dist(s, b) <= tol and math.dist(e, a) <= tol):
                return eid
    return None


SAMPLE_STEPS = {1: step_1, 3: step_3, 4: step_4, 15: step_15}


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
