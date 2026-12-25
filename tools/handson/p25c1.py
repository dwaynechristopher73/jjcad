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
from handson.driver import REPO, App, OUT_ROOT, OutsideApp, Result, foreground_owner, fresh_out_dir, guarded, start_input, text_matches, unguard_input
from handson.p2c1 import _find_dialog
from handson.p2c4 import draw_line, press, typed
from handson.p2c6 import GateRun, canvas_count, clear_steps, close_parameters, dimension_at, earlier_run, insert_file, merged, new_document, pick_xy, sketch_on_xy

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
        "changed. Ctrl+N again and Don't Save: a new, empty design. E12: the test add-on (tests/data/addons/spacers, loaded at the launch from the "
        "run's own plugins folder through its addon.json) brings Home Spindle, a machine-class command typed as HOME; View, Command line, HOME and "
        "Enter in its field: refused in the status bar with its code, permission.machine_refused, and nothing in the design changes; View, Command "
        "line again puts the strip away.",
    ),
    (
        4,
        "E6b: in a new design a sketch on XY, two lines that do not meet (0, -20) to (20, -20) and (30, -15) to (30, 10); Fillet, click each line. "
        'The status bar says why, unchanged ("The lines do not meet: the fillet would touch ... and Fillet does not lengthen a line"), with the fix '
        'beside it as a small button, "Fix: extend both lines to their corner". A click on it brings both lines to their corner (30, -20), joined, '
        "as one undo step; Esc, then Ctrl+Z takes both back.",
    ),
    (
        5,
        "E11: in a new design S, box, Enter; then Ctrl+O, Don't Save, and a large STEP file (4,000 solids, written for the step into the run's own "
        "folder). The file is read by a job in a worker process: while it reads, the status bar names the stage the worker is at, with how far "
        "through it or, for a stage the geometry kernel gives no figure for, that in words, and a Cancel button stands beside it; the box is still "
        "in the view. A click on the ViewCube's top face while the file is read: the view turns within a second. A click on Cancel: the read stops "
        "within a second, the status bar says so, and the design is as it was: the box, the title still marked changed.",
    ),
    (
        6,
        "E8: the MCP server started as a client would start it (python -m jjcad --mcp with one start folder) and driven by the official SDK's own "
        "client over stdio, in the 2026-07-28 form: fifteen tools listed, each with its four hints set; new_design, a sketch on XY with one line "
        "(execute sketch.line), the sketch finished, a box; inspect_design names Sketch1 with one line and Box1; the server's screenshot, drawn off "
        "screen in its own process at the canvas's size; the design saved into the start folder. Then in the window, by real input, Ctrl+N and "
        "Ctrl+O on that file: the window's view of the same design, framed as the server framed it, the box's top face and the line where the "
        "picture has them. The other direction (E8d): S, box, Enter in the window, and Ctrl+S; a server started the same way opens the file the window "
        "saved, with nothing to say about it, and names its sketch and its two bodies (before E8d every feature came back a placeholder).",
    ),
    (
        7,
        "E14: Ctrl+N, then Ctrl+O on tests/data/pattern_ten.jjcad (tests/data/make_pattern_ten.py writes it), double-click Sketch1 in the "
        "Browser, F6: a rectangle 10 x 6 on the origin with both sides dimensioned (d1 10, d2 6), its 10 x 10 rectangular pattern at 15 mm "
        "and 10 mm, and a free line from the seed's far corner: 2 degrees of freedom, every rectangle in the fixed colour and the free line "
        "alone free (before E14 the pattern's ties took 2.3 s to solve and diagnose and the probe gave up, the copies drawn free). Double-click "
        "d1's text, type 12, Enter: within a second every rectangle is 12 wide, the time from Enter to the solved state printed, and every "
        "copy still fixed.",
    ),
    (
        8,
        "E15: in a new design, Solid tab, Insert SVG, and a crafted file of 1,297 bytes (sixteen groups, each drawing the one before it twice with "
        "use: 65,536 copies of one line; written for the step into the run's folder): the dialog's message line refuses it in one sentence with the "
        "count within a few seconds (a worker reads it, item E28), and nothing is in the design. The SVG File row again and a traced drawing of 2,000 small Bezier curves (40 rows of 50, "
        "written for the step), then XY: the drawing previewed in the sketch blue with the manipulator on it. The X arrow dragged left along "
        "itself: the whole drawing follows the pointer and X Distance falls below 0. Cancel: no sketch, the design as it was.",
    ),
    (
        9,
        "E13: an app of the step's own, its recovery timer's minute shortened to 0.4 s. S, box, Enter; within a few seconds a recovery copy is in the "
        "run's own data folder, recovery, and nothing else was written. The app is ended from outside, as a crash ends it: no close, no question. The "
        "next launch on the same folder: the Recover Documents list in the Command panel, one row, Untitled and the time of the copy, with Open, "
        "Delete and Close; the view empty. A click on Open: the box is in the view, the title Untitled*, the list gone. Ctrl+S and a name in a folder "
        "of the step's: the design file is there and nothing beside it, and the copy is gone.",
    ),
    (
        10,
        "E17: in a sketch the pointer rests on Line: after about half a second a card below the button, 300 pixels wide in the dark theme, with "
        "Line, its key L and its one-liner; about a second and a half later the card grows with when to use it and a Learn more link in blue. "
        "The pointer leaves: the card goes. Preferences, General: Show Tooltips cleared, OK; the pointer rests on Line again: no card.",
    ),
    (
        11,
        "E9: in a new design a sketch on XY, R and a rectangle from (-20, -10) to (20, 10): four lines, the long sides Horizontal, the short ones "
        "Vertical. Horizontal/Vertical, click the bottom side, already horizontal: nothing is added, the degrees of freedom are as they were and the "
        'status bar reads "Already satisfied by the existing constraints (the Horizontal constraint on this line), so nothing was added". '
        "Perpendicular, click the bottom side, then the top: nothing is added, the degrees of freedom as they were, and the status bar says "
        '"Perpendicular cannot be added: ..." in its own words (before E9 the two sides collapsed, the edit was refused, and the tool answered '
        "as if it had been added).",
    ),
    (
        12,
        "E19: Ctrl+N, then Ctrl+O on bracket.step, a copy of the hand-written inch box in the run's own folder. The model opens as a design: the "
        "title reads bracket.step, with no 'view only', and the design is in inches, the file's own unit. Create Sketch, a click on the model's top "
        "face, L and one line, Finish Sketch: the title bracket.step*. Ctrl+S: the design has no file yet, so Save asks for a name, offering "
        "bracket.jjcad beside the STEP file; Enter takes it. The title reads bracket.jjcad. The STEP file is then deleted, Ctrl+N, and Ctrl+O on "
        "bracket.jjcad: the model and the line on its top face are back, the design still in inches (before E19 Save was refused: 'opened for "
        "viewing').",
    ),
    (
        13,
        "E10: Ctrl+O on tests/data/flip_recipes.jjcad (tests/data/make_flip_recipes.py writes it), double-click Sketch1 in the Browser, F6: a triangle "
        "on a fixed base 30 long from (0, 60), its apex above the base, d1 14.88 and d2 43. Double-click d1's text, type 72.70, Enter: the apex far "
        "to the left, still above the base. d1 again, 14.88, Enter: the triangle back where it started, above its base (before E10 it came back "
        "mirrored below it, with no message). Finish Sketch, double-click Sketch2, F6: a line 40 long from the fixed point (-60, 0) tangent to the "
        "circle of radius 40 on the origin, its upper side. Double-click d3's text (the radius), type 2, Enter: the circle 2 in radius and the line "
        "still on the same side of its centre (before E10 the line passed under it), or the status bar's refusal 'd3 cannot be 2: the new value "
        "would flip the sketch over', the sketch unchanged.",
    ),
    (
        15,
        "E3a: in a new design S, box, Enter: Box, which has no dialog until Phase 4, executes at once on its defaults (40 x 20 x 10 mm) as one undo step: "
        'a box in the view, the title marked changed, no "Command failed" box (before E3a the search ran Box\'s Phase 0 callback with the session alone '
        "and it failed). Ctrl+Z: the box gone.",
    ),
    (
        16,
        "E14 (decisions 481 and 514): Ctrl+N; Ctrl+O on tests/data/free_outline.jjcad (tests/data/make_free_outline.py writes it), double-click Sketch1 "
        "in the Browser: a free closed outline of 1,000 small lines and arcs round a circle and a long free line from its first point, one piece too "
        "large to count at each change (the freedoms label says so). L and a short line apart from it, inside the outline (its own small piece, one "
        "undo step). Horizontal/Vertical, a click on the long line: the status bar reads "
        "'Checking Horizontal against a piece of 1,001 curves', with its progress and a Cancel button beside it; while the check runs a turn of the "
        "wheel zooms the view, and Ctrl+Z is refused in one sentence ('Wait for the check of Horizontal to finish, or Cancel it: the sketch takes no "
        "other edit while it runs.'). When the check's answer comes the long line is level and the checking words and Cancel go (before decision 481 "
        "the click held the window for the whole count and refused the constraint as already satisfied).",
    ),
    (
        17,
        "E14d (decision 534): Ctrl+N; Ctrl+O on tests/data/free_outline_2000.jjcad, double-click Sketch1 in the Browser (step 16's design at 2,000 segments, S251: the long line "
        "is joined to the outline, so the piece a Move holds is 2,001 curves, too large to diagnose at each change, its check about 16 s). L and a "
        "short line apart from it, inside the outline (its own small piece, one undo step, as in step 16). M, a click "
        "on the long line, Move "
        "Type Translate, X Distance 5, OK: the status bar reads 'Checking the move against a piece of 2,001 curves' with a Cancel button beside it, "
        "the long line still where it was drawn; while the check runs a turn of the wheel zooms the view, and Ctrl+Z is refused in one sentence "
        "('Wait for the check of the move to finish, or Cancel it: the sketch takes no other edit while it runs.'). A click on Cancel: the status "
        "bar 'The move was not made: its check was cancelled, so the sketch is as it was.', the long line as it was. The same move again, left to "
        "finish: the long line 5 mm to the right, the outline following its first point, the status bar 'Moved this line 5 mm along X and 0 mm "
        "along Y' (before decision 534 the OK held the window for the whole held solve of the outline).",
    ),
    (
        18,
        "E14e (decision 541 (b)): Ctrl+N; Ctrl+O on tests/data/free_outline_2000_d1.jjcad (the 2,000-segment free outline alone, its first line's length the "
        "driving dimension d1, 2 mm; tests/data/make_free_outline.py --dimensioned). Modify > Change Parameters; in d1's row a double-click on "
        "its Expression, 2.01, Enter: the dialog's line under the table reads 'Checking d1 = 2.01 against a piece of 2,000 curves' with a Cancel button "
        "beside it, the status bar says the same, and d1's row still reads its old value. A click on the dialog's Cancel: the line and the status "
        "bar read 'd1 was not changed: its check was cancelled, so the design is as it was.', the Cancel button gone, the row as it was. 2.01 typed "
        "again and left to finish: d1's row reads 2.01 (a small change, which the worker solves in about 17 s, S260) (before decision 541 (b) the Enter held the window for the "
        "whole solve of the outline, and for about four minutes on a value it cannot meet). OK closes the dialog.",
    ),
    (
        19,
        "E28: in a new design Insert SVG takes a page of text drawn glyph by glyph (10,000 characters, 279,649 curves, written for the step into the "
        "run's own folder). A worker reads it: the dialog's message line says 'Reading page.svg' while XY is clicked, then the whole page stands in the "
        "sketch blue with the manipulator on it. OK closes the dialog and a worker inserts the page: the status bar names the stage it is at, with how "
        "far through it, and a Cancel button stands beside it. A click on the ViewCube turns the view while it works; Cancel leaves the design empty and "
        "the bar says so. The same again, left to finish (about three minutes): the page in the Fix green, its letters filled, one sketch, one undo step, "
        "279,649 entities in the status bar's count. The wheel over its middle brings its letters near: two outlines each, closed and filled.",
    ),
    (
        20,
        "E29: Ctrl+N; Box from the S search, unsaved. Ctrl+O, Don't Save, and damaged_spline.jjcad typed into the Open dialog (the run's own copy of "
        "tests/data/fuzz/jjcad/f14f95eedfbc4bed.jjcad, a design whose spline has five multiplicities for four knots): JJ CAD's box 'Cannot open file' says in "
        "one sentence that the design in the file is wrong inside and names Sketch1 and S1 (before E29 the app ended there, unsaved work with it). Enter closes "
        "the box: the box body is still in the view, the title still Untitled* and Ctrl+Z still undoes the Box.",
    ),
]
STEP_TEXT = dict(STEPS)
STEP_TITLES = {
    1: "E3b: the bracket drawn and dimensioned; the record of commands line by line",
    3: "E4: New with unsaved changes asks first; Cancel keeps the design",
    4: "E6b: a refused Fillet's fix offered beside its sentence; one click runs it as one undo step",
    5: "E11: a large STEP file read as a job: the readout and Cancel; a ViewCube click answered meanwhile; Cancel keeps the design",
    6: "E8: the MCP server over stdio; its screenshot against the window's view of the same design",
    8: "E15: a crafted SVG refused in one sentence with its count; a drawing of 2,000 Beziers previewed and dragged by the X arrow",
    7: "E14: a 10 x 10 pattern of a rectangle on a constrained seed: the edit timed, no copy coloured free",
    9: "E13: the app killed during an edit; the next launch offers its recovery copy; Open gives the edit back; a save ends the copy",
    10: "E17: the tooltip card in two stages on Line; none with Show Tooltips off",
    11: "E9: a redundant Horizontal names what sets it; Perpendicular on a rectangle's two horizontal sides refused",
    12: "E19: an opened STEP model saved as a design with the sketch on its face; reopened with the STEP file gone; the file's own unit",
    13: "E10: a dimension edit keeps the sketch's side: the triangle there and back, the tangent line's radius from 40 to 2",
    15: "E3a: Box picked in the S search makes a box",
    17: "E14d: a Move of a line joined to a piece too large to diagnose, run in a worker: its words and Cancel, the view live, Ctrl+Z held, the move made",
    18: "E14e: a value typed in Change Parameters for a piece too large to solve at once, checked in a worker: its words and Cancel in the dialog, the value set",
    19: "E28: a page of 10,000 characters inserted as SVG by its worker: the read's and the insert's words, Cancel, the view live, the whole insert one step",
    20: "E29: a design file whose spline is damaged refused in words, the open design and its unsaved change kept",
    16: "E14: a new constraint on a piece too large to count, checked in a worker: its words and Cancel, the view live, Ctrl+Z held, the answer",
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
FLIP_RECIPES = REPO / "tests" / "data" / "flip_recipes.jjcad"  # step 13's two recipes (item E10)
FLIP_WORDS = "the new value would flip the sketch over"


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
    machine_by_alias(run, r)
    r.note(
        "Item E4: a command's permission class is judged on every way in (jjcad/core/permission.py). New and Open are destructive: what is at risk is the "
        "open design's unsaved changes, and their own unsaved-changes box is the question for the person at the window. tests/ui/test_permission_box.py "
        "holds this box, the window's own box for a destructive command with no question of its own (naming who asks) and a machine command's refusal in "
        "the status bar with its code, on rendered pixels; tests/unit/test_permission_classes.py holds the paths with no window. Item E12: the test "
        "add-on's manifest declares the machine class with its reason, without which the add-on is refused at load (tests/unit/test_addon_manifest.py)."
    )


TEST_ADDON = REPO / "tests" / "data" / "addons" / "spacers"  # step 3's machine-class stub, typed as HOME (item E12)
MACHINE_WORDS = "Home Spindle moves a machine, and JJ CAD moves none: it runs from JJ Control's own window. (permission.machine_refused)"


def command_line_switch(run: Run, r) -> bool:
    """View, Command line: the strip shown or put away by its menu entry, as p2c4 step 14 does; False when it could not."""
    view = (run.app.read().get("app_bar") or {}).get("view.layout_menu")
    if not view:
        r.check(False, "no View button on the app bar")
        return False
    run.click_rect(view)
    menu = run.app.wait_for("popup_menu", True, timeout=3.0)
    time.sleep(0.4)
    if not menu or "action:view.command_line" not in (menu.get("actions") or {}):
        r.check(False, f"the View menu has no Command line entry ({list(((menu or {}).get('actions') or {}))})")
        press("esc")
        return False
    run.click_rect(menu["actions"]["action:view.command_line"]["rect"])
    time.sleep(0.8)
    return True


def machine_by_alias(run: Run, r) -> None:
    """Step 3's E12 half: the test add-on's Home Spindle, typed as HOME on the command line, refused with its code."""
    if not command_line_switch(run, r):
        return
    field = (run.app.read().get("command_line") or {}).get("field")
    if not field:
        r.check(False, "the command line strip did not appear")
        return
    run.click_rect(field)
    time.sleep(0.3)
    pyautogui.typewrite("HOME", interval=0.05)
    time.sleep(0.15)
    press("enter")
    time.sleep(0.6)
    run.park()
    shot, origin = run.view(
        r,
        "step_03_machine",
        "HOME typed on the command line and Enter: the status bar reads 'Home Spindle moves a machine, and JJ CAD moves none: it runs from JJ "
        "Control's own window. (permission.machine_refused)'; the command line strip stands above the timeline, its field empty; the view empty.",
        settle=0.5,
    )
    words = run.status_text(shot, origin)
    r.check(words == MACHINE_WORDS, f"the add-on's machine command is refused in the status bar with its code ('{words}')")
    r.check(design_of(run) == ([], False), f"nothing in the design changed ({design_of(run)})")
    if command_line_switch(run, r):
        r.check(not (run.app.read().get("command_line") or {}).get("field"), "View, Command line again puts the strip away for the steps after")


MANY_SOLIDS_MAKER = REPO / "tests" / "data" / "make_many_solids_step.py"  # step 5's large STEP file (item E11)
GLYPH_TEXT_MAKER = REPO / "tests" / "data" / "make_glyph_text.py"  # step 19's page of text (item E28)
CANCELLED_WORDS = "Import of many_solids.step cancelled"


def changed_pixels(a, b, level: int = 24) -> int:
    """How many pixels of two shots of the same region differ by more than ``level`` in brightness."""
    from PIL import ImageChops

    return sum(ImageChops.difference(a.convert("RGB"), b.convert("RGB")).convert("L").histogram()[level:])


def cancel_button(run: Run) -> list[int] | None:
    """The status bar's Cancel for a running read, where the probe has it; None when there is none."""
    return (run.app.read().get("status_buttons") or {}).get("import_cancel")


def step_5(run: Run) -> None:
    import subprocess

    from handson.driver import PYTHON

    r = run.begin(
        "5",
        "Ctrl+N; S; box; Enter; Ctrl+O; Don't Save; many_solids.step, Enter; a click on the ViewCube's top face; a click on Cancel in the status bar",
        STEP_TEXT[5],
    )
    big = run.app.data_dir / "many_solids.step"
    made = subprocess.run([PYTHON, str(MANY_SOLIDS_MAKER), str(big)], capture_output=True, text=True, timeout=300)  # a process of its own (the core's work stays out of this one)
    if made.returncode != 0 or not big.is_file():
        r.check(False, f"the step's STEP file was written ({made.stderr.strip().splitlines()[-1:] or made.returncode})")
        return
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
    r.check(design_of(run) == (["Box1"], True), f"the design holds Box1 and is marked changed before the file is opened ({design_of(run)})")
    cx, cy, cw, ch = run.canvas()
    pyautogui.hotkey("ctrl", "o")
    if _find_dialog("Unsaved changes", timeout=4.0) is None:
        run.fail(r, "no_question", "Ctrl+O asked nothing, though the design has unsaved changes")
        return
    dont = run.control("unsaved_changes_dont_save", within="unsaved_changes")
    if dont is None:
        run.fail(r, "no_dont_save", "the question has no Don't Save button")
        return
    run.click_control(dont)
    if _find_dialog("Open", timeout=5.0) is None:
        run.fail(r, "no_open", "the Open dialog did not appear")
        return
    time.sleep(0.5)
    pyautogui.typewrite(str(big), interval=0.01)
    pyautogui.press("enter")
    deadline = time.time() + 10
    while time.time() < deadline and cancel_button(run) is None:
        time.sleep(0.05)
    if cancel_button(run) is None:
        run.fail(r, "no_cancel", "no Cancel button came to the status bar after the file was chosen")
        return
    run.app.activate()
    run.park()
    shot, origin = run.view(
        r,
        "step_05_reading",
        "The STEP file being read: the box still in the view as it was, the title still Untitled*; in the status bar, left, a sentence that starts "
        "'Reading many_solids.step:' and names the stage (its words change as the read goes on, so they are not compared), and beside the "
        "renderer's name a Cancel button.",
        settle=0.3,
        mask_status_message=True,
    )
    said = run.app.read().get("status_full") or ""
    r.check(
        said.startswith("Reading many_solids.step: ") and (said.endswith("%)") or said.endswith("(no progress figure for this stage)")),
        f"the status bar names the read's stage, with a percentage or the plain words that the stage gives no figure ('{said}')",
    )
    r.check(design_of(run) == (["Box1"], True), f"the design is as it was while the file is read ({design_of(run)})")
    view = run.canvas_crop(shot, origin).convert("RGB")
    before_box = bbox_of(clear_of_cube(view), is_model)
    corner = view.crop((cw - CUBE_CORNER[0], 0, cw, CUBE_CORNER[1]))
    cube = bbox_of(corner, is_model)
    if cube is None or before_box is None:
        r.check(False, f"the ViewCube's faces ({cube}) and the box ({before_box}) are in the view")
        return
    # The cube stands corner on in the home view, its top face a rhombus under its highest point (its axes' arrows read
    # as the model's colour too and stand lower, so the box round all of it is not the cube's): the face's middle is a
    # quarter of the cube's height below that point, in its column (the first run's click, at the box's middle, took
    # the edge between TOP and FRONT).
    top_row = [x for x in range(corner.width) if is_model(corner.getpixel((x, cube[1])))]
    apex_x = (top_row[0] + top_row[-1]) // 2
    foot = max(y for y in range(corner.height) if is_model(corner.getpixel((apex_x, y))))
    face = (cx + cw - CUBE_CORNER[0] + apex_x, cy + cube[1] + round(0.25 * (foot - cube[1])))
    rest = (cx + cw // 2, cy + ch + 80)  # below the canvas, on the Command panel: the fitted box fills the canvas, and a pointer on it lights it
    region = (cx + 40, cy + CUBE_CORNER[1], cw - CUBE_CORNER[0] - 80, ch - CUBE_CORNER[1] - BAR_STRIP - 10)  # the box's part of the canvas
    pyautogui.moveTo(*face, duration=0.2)
    time.sleep(0.3)
    still = pyautogui.screenshot(region=region)
    clicked = time.perf_counter()
    pyautogui.click()
    answered = None
    while time.perf_counter() - clicked < 3.0:
        if changed_pixels(still, pyautogui.screenshot(region=region)) > 400:
            answered = time.perf_counter() - clicked
            break
    reading = cancel_button(run) is not None
    r.check(
        answered is not None and answered < 1.0 and reading,
        f"the view began to turn {'never' if answered is None else f'{answered * 1000:.0f} ms'} after the click on the ViewCube, the file "
        f"{'still being read' if reading else 'no longer being read'} (one second allowed)",
    )
    time.sleep(1.2)
    pyautogui.moveTo(*rest, duration=0.15)
    time.sleep(0.3)
    shot, origin = run.view(
        r,
        "step_05_turned",
        "After the click on the ViewCube's top face, the file still being read: the view from above, fitted to the box, its top face a plain "
        "grey-blue rectangle across the canvas's whole width (a ViewCube click fits the view to the model); the ViewCube square on, its TOP face "
        "still lit white from the click; the Cancel button still in the status bar.",
        settle=0.4,
        mask_status_message=True,
    )
    turned_box = bbox_of(clear_of_cube(run.canvas_crop(shot, origin).convert("RGB")), is_model)
    r.check(
        turned_box is not None and max(abs(a - b) for a, b in zip(turned_box, before_box)) > 10,
        f"the box is drawn from another side (its outline {turned_box}; before the click {before_box})",
    )
    button = cancel_button(run)
    if button is None:
        run.fail(r, "read_over", "the read ended before Cancel could be clicked (the file is too small for this PC)")
        return
    pyautogui.moveTo(button[0] + button[2] // 2, button[1] + button[3] // 2, duration=0.2)
    clicked = time.perf_counter()
    pyautogui.click()
    while time.perf_counter() - clicked < 5.0 and cancel_button(run) is not None:
        time.sleep(0.02)
    took = time.perf_counter() - clicked
    words = ""
    while time.perf_counter() - clicked < 3.0 and words != CANCELLED_WORDS:
        words = run.app.read().get("status_full") or ""
        time.sleep(0.05)
    pyautogui.moveTo(*rest, duration=0.15)
    time.sleep(0.3)
    run.view(
        r,
        "step_05_cancelled",
        "After Cancel: the Cancel button gone from the status bar; the design as it was: the box, seen from above as the click left it, the "
        "title still Untitled*, the timeline still holding Box1, the Browser listing Body1 and no sketch.",
        settle=0.3,
        mask_status_message=True,
    )
    r.check(cancel_button(run) is None and took < 1.0, f"the read stopped {took * 1000:.0f} ms after the click on Cancel (one second allowed; the probe writes every 100 ms)")
    r.check(words == CANCELLED_WORDS, f"the status bar says the import was cancelled ('{words}')")
    _pid, title = foreground_owner()
    r.check(design_of(run) == (["Box1"], True) and title.startswith("Untitled*"), f"the design is unchanged after Cancel ({design_of(run)}, title '{title}')")
    r.note(
        "Item E11: heavy work is a job in a worker process (jjcad/core/jobs.py: one JSON-lines contract, start, progress, cancel, done) and the STEP "
        "import is its first kind. OCCT's own transfer progress cannot be heard through the OCP package (no progress indicator can be made there), so "
        "the file's read and its translation say they give no figure; the check of the bodies and their loading count them. tests/unit/test_jobs.py "
        "holds the contract, the cancel, a worker that dies and the time limit; tests/ui/test_step_open.py the readout on the bar's pixels and the "
        "ViewCube click by QTest. Fusion's own display of an import's progress was not read (Confirm row U125)."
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


MCP_TOOLS = (
    "list_commands", "describe_command", "execute", "batch", "inspect_design", "measure", "body_topology", "set_parameter",
    "screenshot", "export", "new_design", "open", "save", "crash_reports", "running",
)  # the SPEC's fifteen, in the order the server lists them
MCP_READ_TOOLS = ("list_commands", "describe_command", "inspect_design", "measure", "body_topology", "screenshot", "crash_reports", "running")
MCP_ASKING_TOOLS = ("execute", "batch", "new_design", "open")  # each can run a destructive command: the host asks every time


def near(a, b, tolerance: int = 12) -> bool:
    """Two colours within ``tolerance`` per channel (the same scene, styles and lights: tests/ui/test_mcp_screenshot.py's)."""
    return all(abs(p - q) <= tolerance for p, q in zip(a[:3], b[:3]))


def bbox_of(image, predicate, pad: int = 0) -> tuple[int, int, int, int] | None:
    """The box (x0, y0, x1, y1, ends excluded) round every pixel of ``image`` that ``predicate`` takes, ``pad`` wider."""
    xs, ys = [], []
    for y in range(image.height):
        for x in range(image.width):
            if predicate(image.getpixel((x, y))):
                xs.append(x)
                ys.append(y)
    if not xs:
        return None
    return (max(0, min(xs) - pad), max(0, min(ys) - pad), min(image.width, max(xs) + 1 + pad), min(image.height, max(ys) + 1 + pad))


CUBE_CORNER = (160, 150)  # the canvas's top right corner the ViewCube and its axes take, left out of both views
BAR_STRIP = 60  # the canvas's foot, where the navigation bar's light icons read as the model's grey-blue


def clear_of_cube(image):
    """``image`` (a canvas's size) with its top right corner and its foot painted black: the window's ViewCube and
    navigation bar are the window's, not the scene's, and their faces and icons read as the model's grey-blue."""
    out = image.copy()
    out.paste((0, 0, 0), (image.width - CUBE_CORNER[0], 0, image.width, CUBE_CORNER[1]))
    out.paste((0, 0, 0), (0, image.height - BAR_STRIP, image.width, image.height))
    return out


def framed(box, zoom: float, reserve: float, width: int, height: int) -> tuple[float, float, float, float]:
    """``box`` (x0, y0, x1, y1) of a view fitted with no reserve, where the window's fit puts it: zoomed by ``zoom``
    about the canvas's centre and panned up half the ``reserve`` (``Scene._keep_clear``)."""
    cx, cy = width / 2, height / 2
    x0, y0, x1, y1 = box
    return (cx + zoom * (x0 - cx), cy + zoom * (y0 - cy) - reserve / 2, cx + zoom * (x1 - cx), cy + zoom * (y1 - cy) - reserve / 2)


def server_opens_the_windows_design(run: Run, r, folder: Path, data: Path, saved: Path) -> None:
    """Step 6's other direction (item E8d): the window changes the open design and saves it, and a server opens that file."""
    from handson import mcp_client

    press("s")
    if run.app.wait_for("command_search", True, timeout=2.0) is None:
        r.check(False, "S did not open the command search box")
        return
    typed("box")
    time.sleep(0.4)
    press("enter")
    names = ["Sketch1", "Box1", "Box2"]
    deadline = time.time() + 6
    while time.time() < deadline and design_of(run) != (names, True):
        time.sleep(0.1)
    before = saved.stat().st_mtime_ns
    pyautogui.hotkey("ctrl", "s")
    deadline = time.time() + 6
    while time.time() < deadline and design_of(run) != (names, False):
        time.sleep(0.1)
    r.check(design_of(run) == (names, False) and saved.stat().st_mtime_ns != before, f"the window saved the design with its own Box2 ({design_of(run)})")
    try:
        answer = mcp_client.open_child(folder, data, run.app.data_dir / "mcp_open_answer.json", saved)
    except RuntimeError as exc:
        r.check(False, f"the second server was driven to its end ({exc})")
        return
    opened, summary, running = (a["data"] or {} for a in answer["answers"])
    r.check(not any(a["is_error"] for a in answer["answers"]), f"the server opened the window's design ({opened.get('error')})")
    message = (opened.get("value") or {}).get("message")
    r.check(message == "", f"the open has nothing to say: no feature is a placeholder ('{message}')")
    sketches = [(s.get("name"), s.get("entities")) for s in summary.get("sketches") or []]
    bodies = [b.get("id") for b in summary.get("bodies") or []]
    r.check(sketches == [("Sketch1", 1)] and bodies == ["Body1", "Body2"], f"it names Sketch1 with its line, and Body1 and Body2 ({sketches}, {bodies})")
    r.check((running.get("design") or {}).get("path") == str(saved), f"running names the file ({(running.get('design') or {}).get('path')})")


def step_6(run: Run) -> None:
    import shutil

    from PIL import Image

    from handson import mcp_client
    from handson.p2c1 import is_sketch_blue

    r = run.begin(
        "6",
        "python -m jjcad --mcp --folder <the step's folder>, through the SDK's client: list the tools; new_design; execute sketch.create XY, "
        "sketch.line, sketch.finish, solid.box; inspect_design; screenshot at the canvas's size; save into the folder; running. Then Ctrl+N; "
        "Ctrl+O, the saved file, Enter; S; box; Enter; Ctrl+S; a server on the same folder: open, inspect_design, running",
        STEP_TEXT[6],
    )
    if not new_document(run, r):
        return
    cx, cy, cw, ch = run.canvas()
    folder, data = run.app.data_dir / "mcp_work", run.app.data_dir / "mcp_data"
    for place in (folder, data):
        shutil.rmtree(place, ignore_errors=True)
        place.mkdir(parents=True)
    name = run.view_pending(
        r,
        "step_06_server_picture",
        "The server's own picture (its screenshot tool, drawn off screen in the server's process at the canvas's size): the design framed to fit on "
        "the window's dark background: the box shaded grey-blue on the right, the line on the left in the sketch's blue with a small circle at each "
        "end; no ViewCube and no navigation bar (they are the window's widgets, not the scene's).",
    )
    picture_path = run.out_dir / f"{name}.png"
    try:
        answer = mcp_client.run_child(folder, data, run.app.data_dir / "mcp_answer.json", picture_path, cw, ch)
    except RuntimeError as exc:
        r.check(False, f"the server was driven to its end ({exc})")
        return
    tools = answer["tools"]
    r.check(answer["protocol"] == "2026-07-28", f"the SDK's client and the server speak the 2026-07-28 form ('{answer['protocol']}')")
    r.check(tuple(t["name"] for t in tools) == MCP_TOOLS, f"the server lists the fifteen tools in order ({[t['name'] for t in tools]})")
    unset = [t["name"] for t in tools if None in t["hints"].values()]
    r.check(not unset, f"every tool sets its four hints (unset on {unset})")
    hints = {t["name"]: t for t in tools}
    wrong_read = [n for n in MCP_READ_TOOLS if n in hints and not (hints[n]["hints"]["readOnlyHint"] and not hints[n]["hints"]["destructiveHint"])]
    wrong_ask = [n for n in MCP_ASKING_TOOLS if n in hints and not (hints[n]["hints"]["destructiveHint"] and hints[n]["always_ask"])]
    r.check(not wrong_read and not wrong_ask, f"the read tools are read-only ({wrong_read or 'all'}); the four that can run a destructive command carry destructiveHint and the always-ask mark ({wrong_ask or 'all'})")
    answers = answer["answers"]
    refused = [(a["tool"], (a["data"] or {}).get("error")) for a in answers if a["is_error"]]
    r.check(not refused, f"every call answered, none refused ({refused})")
    line = next((a["data"] for a in answers if a["arguments"].get("command") == "sketch.line"), {}) or {}
    r.check((line.get("changed") or {}).get("added") == ["Sketch1/L1"], f"execute sketch.line added Sketch1/L1 ({line.get('changed')})")
    summary = next((a["data"] for a in answers if a["tool"] == "inspect_design"), {}) or {}
    features = [f.get("name") for f in summary.get("features") or []]
    sketches = [(s.get("name"), s.get("entities")) for s in summary.get("sketches") or []]
    r.check(features == ["Sketch1", "Box1"] and sketches == [("Sketch1", 1)], f"inspect_design names Sketch1 with one line and Box1 (features {features}, sketches {sketches})")
    client = ((next((a["data"] for a in answers if a["tool"] == "running"), {}) or {}).get("server") or {}).get("client")
    r.check(client == f"mcp:{mcp_client.CLIENT_NAME}", f"the server names its client from the request ('{client}')")
    gl_lines = [text.strip() for text in answer.get("stderr") or [] if "GL error" in text]
    r.note(f"The server's standard error held {len(answer.get('stderr') or [])} lines; OCCT's GL lines as the picture's context starts: {gl_lines or 'none'} (S146 (7)).")
    saved = folder / mcp_client.DESIGN_FILE
    if not picture_path.is_file() or not saved.is_file():
        r.check(False, f"the server's picture ({picture_path.is_file()}) and the saved design ({saved.is_file()}) are on disk")
        return
    picture = Image.open(picture_path).convert("RGB")
    run.compare_view(name, picture, (0, 0), fields=False)
    r.screenshots.append(str(picture_path.relative_to(REPO)))
    run.pending_golden(r, name)
    r.check(picture.size == (cw, ch), f"the picture is the canvas's size ({picture.size}, the canvas {cw} x {ch})")
    pyautogui.hotkey("ctrl", "o")
    if _find_dialog("Open", timeout=5.0) is None:
        run.fail(r, "no_open", "the Open dialog did not appear")
        return
    time.sleep(0.5)
    pyautogui.typewrite(str(saved), interval=0.01)
    pyautogui.press("enter")
    run.app.wait_bodies(1, timeout=30.0)
    time.sleep(1.0)
    run.app.activate()
    run.park()
    shot, origin = run.view(
        r,
        "step_06_window",
        "The same design opened in the window: the canvas shows the box on the right and the line on the left as the server's picture has them, "
        "a little smaller and higher (the window's Fit keeps the navigation bar's strip clear; the picture has no bar); the ViewCube at the top "
        "right; the title reads step_06_mcp.jjcad; the Browser holds Body1 and Sketch1.",
        settle=0.6,
        mask_status_message=True,
    )
    r.check(design_of(run) == (["Sketch1", "Box1"], False), f"the window opened the server's design, unchanged ({design_of(run)})")
    _pid, title = foreground_owner()
    r.check(title.startswith(mcp_client.DESIGN_FILE), f"the window's title names the file ('{title}')")
    view = run.canvas_crop(shot, origin).convert("RGB")
    if view.size != picture.size:
        r.check(False, f"the window's canvas ({view.size}) and the picture ({picture.size}) are the same size")
        return
    left = (6, ch // 2)  # the canvas's left edge, half way down: background in both
    r.check(near(view.getpixel(left), picture.getpixel(left)), f"the picture's background is the window's ({picture.getpixel(left)}, the window {view.getpixel(left)})")
    body = (run.app.read().get("projected") or {}).get("Body1") or {}
    top = body.get("top_centre")
    if top is None:
        r.check(False, "the probe gives no place for Body1's top face")
        return
    at = (top[0] - cx, top[1] - cy)
    seen, drawn = view.getpixel(at), picture.getpixel(at)
    r.check(is_model(seen) and near(seen, drawn), f"the box's top face is at the same place in both, the same colour (the window {seen}, the picture {drawn} at {at})")
    # The window's Fit keeps the navigation bar's strip clear (Scene._keep_clear: zoomed by (h - r) / h about the
    # canvas's centre, then panned up r / 2); the picture has no bar, so it is fitted with none. The box gives the
    # zoom; the same transform must then put the line where the window draws it, and r must be the bar's strip.
    picture_box, window_box = bbox_of(clear_of_cube(picture), is_model), bbox_of(clear_of_cube(view), is_model)
    picture_line, window_line = bbox_of(clear_of_cube(picture), is_sketch_blue), bbox_of(clear_of_cube(view), is_sketch_blue)
    if None in (picture_box, window_box, picture_line, window_line):
        r.check(False, f"both views show the box ({picture_box}, {window_box}) and the line ({picture_line}, {window_line})")
        return
    zoom = (window_box[2] - window_box[0]) / (picture_box[2] - picture_box[0])
    reserve = ch * (1 - zoom)
    navbar = run.app.read().get("navbar")  # the bar's own rectangle; the window keeps its height and a margin each side clear
    strip = navbar[3] + 2 * (cy + ch - navbar[1] - navbar[3]) if navbar else None
    r.check(
        strip is not None and abs(reserve - strip) <= 3,
        f"the window's framing is the picture's kept clear of the navigation bar: zoom {zoom:.3f}, a strip of {reserve:.1f} px (the bar's height and its margins: {strip})",
    )
    moved = [round(v) for v in framed(picture_box, zoom, reserve, cw, ch)]
    r.check(all(abs(a - b) <= 4 for a, b in zip(moved, window_box)), f"the box is where that framing puts it (the picture's {picture_box} moved to {moved}; the window's {window_box})")
    moved = [round(v) for v in framed(picture_line, zoom, reserve, cw, ch)]
    r.check(all(abs(a - b) <= 4 for a, b in zip(moved, window_line)), f"the line is where that framing puts it (the picture's {picture_line} moved to {moved}; the window's {window_line})")
    server_opens_the_windows_design(run, r, folder, data, saved)
    r.note(
        "Item E8: the bundled MCP add-on (jjcad/plugins/mcp) serves a design with no window over stdio; the screenshot draws through the viewer's "
        "own Scene into a framebuffer object on a hidden native window's context (jjcad/plugins/mcp/screenshot.py). tests/unit/test_mcp_server.py "
        "holds the tools, the hints, the batch, the folders, the read-only start and standard output; tests/ui/test_mcp_screenshot.py the picture "
        "against the window's view. The step's client runs in a process of its own (tools/handson/mcp_client.py), as the replay does (S134)."
    )


COPIES = "*.jjcad"  # the recovery copies in step 9's recovery folder
RECOVERY_MINUTE_S = 0.4  # step 9's minute: the preference's five are two seconds
RECOVERY_LAUNCH: dict = {"tag": "recovery", "recovery_minute_s": RECOVERY_MINUTE_S}
RELAUNCH_NOTES: list[str] = []  # the notes of step 9's second launch (the guard's own line), added to the run's


def files_in(folder: Path, pattern: str) -> list[str]:
    return sorted(p.name for p in folder.glob(pattern)) if folder.is_dir() else []


def relaunch(run: Run) -> None:
    """The run's app ended from outside, and the next launch on its data folder. The guard stays on over both, refusing
    every input since its app is gone, until just before the new app's own start, whose click on the title bar it
    would refuse too."""
    data_dir = run.app.kill()
    run.app = App([], "recovered", data_dir=data_dir, recovery_minute_s=RECOVERY_MINUTE_S)
    run._uia = None  # the controls are read from the new app's window
    run.app.wait_ready()
    unguard_input()
    start_input(run.app, RELAUNCH_NOTES)


def step_9(run: Run) -> None:
    r = run.begin("9", "S; box; Enter; the app ended from outside; the next launch; Open in the recovery list; Ctrl+S and a name", STEP_TEXT[9])
    folder = run.app.data_dir / "recovery"
    r.check(files_in(folder, COPIES) == [], "there is no recovery copy before the edit")
    press("s")
    if run.app.wait_for("command_search", True, timeout=2.0) is None:
        r.check(False, "S did not open the command search box")
        return
    typed("box")
    time.sleep(0.4)
    press("enter")
    deadline = time.time() + 12
    while time.time() < deadline and not files_in(folder, COPIES):
        time.sleep(0.1)
    run.park()
    shot, origin = run.view(r, "step_09_edit", "The edit, before the app is ended: the box in the view; the timeline holds Box1; the document name reads Untitled*.")
    copies = files_in(folder, COPIES)
    r.check(design_of(run) == (["Box1"], True) and len(copies) == 1, f"the design holds Box1, unsaved, and its recovery copy is there ({design_of(run)}, {copies})")
    r.check(files_in(folder, "*.tmp") == [] and files_in(run.app.data_dir / "backup", "**/*") == [], "nothing is half written, and no save has kept a previous version")
    before = canvas_count(run, shot, origin, is_model)
    ended = run.app.proc
    relaunch(run)
    r.check(files_in(folder, COPIES) == copies and ended.poll() is not None, "the app was ended and its copy is left")
    run.park()
    listed = run.control("recover_list", timeout=5.0)
    if listed is None:
        run.fail(r, "no_list", "the launch after the app was ended did not show the recovery list")
        return
    shot, origin = run.view_screen(
        r,
        "step_09_offered",
        "The launch after the app was ended: in the Command panel, titled Recover Documents, one row that reads Untitled and the copy's date and time, "
        "lit; under the list 'Never saved to a file' and where to find the list again; Open, Delete and Close at the panel's foot. The view empty.",
        settle=0.5,
        not_compared="the list shows the time of this run's copy",
    )
    rows = [c.name for c in run.controls_named("recover_list") if c.type in ("TreeItem", "DataItem")]
    r.check(any(name.startswith("Untitled") for name in rows), f"the list's row names the design ({rows})")
    x, y, w, h = listed.rect
    crop = shot.crop((x - origin[0], y - origin[1], x - origin[0] + w, y - origin[1] + h)).convert("L")
    drawn = sum(1 for level in crop.getdata() if level > 150)
    r.check(drawn > 60, f"the list's text is drawn ({drawn} light pixels)")
    empty = canvas_count(run, shot, origin, is_model)
    r.check(empty < 0.6 * before, f"the view holds no box before Open ({empty} model pixels, the ViewCube's; with the box {before})")
    open_button = run.control("recover_open")
    if open_button is None:
        run.fail(r, "no_open_button", "the list has no Open button")
        return
    run.click_control(open_button)
    deadline = time.time() + 6
    while time.time() < deadline and design_of(run) != (["Box1"], True):
        time.sleep(0.1)
    run.park()
    shot, origin = run.view(
        r,
        "step_09_recovered",
        "After Open: the box back in the view as it was; the timeline holds Box1; the document name reads Untitled*; the status bar says the copy's "
        "time (it changes from run to run, so its words are not compared).",
        mask_status_message=True,
    )
    back = canvas_count(run, shot, origin, is_model)
    r.check(design_of(run) == (["Box1"], True), f"the edit is back, unsaved ({design_of(run)})")
    r.check(back > 0.9 * before, f"the box is drawn ({back} model pixels; before the app was ended {before})")
    r.check(files_in(folder, COPIES) == copies, "the copy is kept until the design is saved (decision 296)")
    r.check(run.control("recover_list", timeout=0.5) is None, "the list closed as the design opened")
    place = run.app.data_dir / "designs"
    place.mkdir()
    pyautogui.hotkey("ctrl", "s")
    if _find_dialog("Save project as", timeout=5.0) is None:
        run.fail(r, "no_save_as", "Ctrl+S did not ask for a name")
        return
    time.sleep(0.5)
    pyautogui.typewrite(str(place / "bracket"), interval=0.01)
    pyautogui.press("enter")
    deadline = time.time() + 6
    while time.time() < deadline and design_of(run) != (["Box1"], False):
        time.sleep(0.1)
    time.sleep(0.5)
    saved = files_in(place, "*")
    r.check(design_of(run) == (["Box1"], False) and saved == ["bracket.jjcad"], f"the design is saved and nothing is beside it ({saved})")
    r.check(files_in(folder, COPIES) == [], f"the copy is gone with the save ({files_in(folder, '*')})")
    r.note(
        "Item E13: what a copy is and how long it stays is jjcad/core/recovery.py's; tests/unit/test_recovery.py holds the copies, the killed write, the "
        "previous versions and the crash reports, tests/ui/test_recovery.py the list, the timer and Don't Save by QTest. Fusion's interval is 5 to 120 "
        "minutes and its dialog shows at startup when there is something to recover (Confirm rows U121 and U122)."
    )


def card_state(run: Run) -> dict:
    return run.app.read().get("help_card") or {}


def wait_card(run: Run, stage: int, timeout: float) -> tuple[dict, float]:
    """The card's state once it reaches ``stage`` (or what it is at ``timeout``), and the seconds that took."""
    start = time.monotonic()
    while time.monotonic() - start < timeout:
        state = card_state(run)
        if state.get("stage", 0) >= stage:
            return state, time.monotonic() - start
        time.sleep(0.05)
    return card_state(run), time.monotonic() - start


def card_view(run: Run, r: Result, name: str, expected: str, around: list[int]) -> tuple:
    """A view of the screen round the card and its control: the card is a window of its own, over the main one."""
    x, y, w, h = around
    region = [x - 24, y - 24, w + 48, h + 48]
    name = run.unique(name)
    image, origin, path = run.shot_region(name, region, settle=0.25)
    run._add_view(r, name, path, expected)
    return image, origin


def lit(image, origin, rect, test) -> int:
    x0, y0, w, h = rect
    rgb = image.convert("RGB")
    return sum(
        bool(test(rgb.getpixel((x - origin[0], y - origin[1]))))
        for x in range(x0, x0 + w)
        for y in range(y0, y0 + h)
        if 0 <= x - origin[0] < rgb.width and 0 <= y - origin[1] < rgb.height
    )


def step_10(run: Run) -> None:
    from handson.driver import show_button

    r = run.begin(
        "10",
        "Ctrl+N; a sketch on XY; the pointer rested on Line; it leaves; Profile > Preferences: Show Tooltips cleared, OK; rested on Line again; "
        "Preferences: Show Tooltips ticked again, OK",
        STEP_TEXT[10],
    )
    if not new_document(run, r) or not sketch_on_xy(run, r, (0.0, 0.0), 80.0):
        return
    line = show_button(run, r, "sketch.line")
    if line is None:
        return
    run.park()
    time.sleep(0.6)
    bare = pyautogui.screenshot()  # the screen with no card: what lies under the card's box (the Browser's words)
    pyautogui.moveTo(line[0] + line[2] // 2, line[1] + line[3] // 2, duration=0.25)
    first, took = wait_card(run, 1, 3.0)
    if first.get("stage", 0) < 1 or not first.get("rect"):
        run.fail(r, "no_card", f"no card after the pointer rested on Line for {took:.1f} s ({first})")
        return
    card = first["rect"]
    around = [min(card[0], line[0]), min(card[1], line[1]), max(card[0] + card[2], line[0] + line[2]) - min(card[0], line[0]), max(card[1] + card[3], line[1] + line[3]) - min(card[1], line[1])]
    shot, origin = card_view(
        run,
        r,
        "step_10_stage_one",
        "The pointer resting on Line (the pointer itself is not in the shot): a card right below the Line button, 300 pixels wide on the dark "
        "panel with a thin dark border: Line in bold with its key L at the right, and under it 'Draws straight lines one after another; press "
        "and drag from an end for a tangent arc.'",
        around,
    )
    r.check(first.get("command") == "sketch.line" and first.get("title") == "Line", f"the card is Line's ({first.get('command')}, '{first.get('title')}')")
    r.check(0.3 <= took <= 1.5, f"stage one came about half a second after the pointer arrived ({took:.2f} s by the probe's polling)")
    words = lit(shot, origin, card, lambda c: min(c) >= 150)
    r.check(words >= 150, f"the card's words are drawn ({words} light pixels in its {card[2]} x {card[3]} box)")
    r.check(card[1] >= line[1] + line[3], f"the card is below the button (the card's top {card[1]}, the button's foot {line[1] + line[3]})")
    second, took = wait_card(run, 2, 3.5)
    if second.get("stage", 0) < 2 or not second.get("rect"):
        run.fail(r, "no_second", f"the card did not grow to its second stage ({second})")
        return
    grown = second["rect"]
    around = [around[0], around[1], max(around[2], grown[0] + grown[2] - around[0]), max(around[3], grown[1] + grown[3] - around[1])]
    shot, origin = card_view(
        run,
        r,
        "step_10_stage_two",
        "About a second and a half later the same card, taller: under a thin rule 'Use it for the straight sides of a profile. Each click ends one "
        "line and starts the next from it; Esc or Enter ends the chain.' and, last, 'Learn more' in the accent blue.",
        around,
    )
    link = second.get("link") or [0, 0, 0, 0]
    blue = lit(shot, origin, link, lambda c: c[2] >= 150 and c[2] > c[0] + 60)
    r.check(grown[3] > card[3] + 30, f"the card grew downward for its second stage ({card[3]} px high, then {grown[3]})")
    r.check(blue >= 15, f"the Learn more link is drawn in blue ({blue} blue pixels in its box {link})")
    run.park()
    gone, _took = wait_card(run, 99, 1.0)
    r.check(gone.get("stage", 0) == 0, f"the card went when the pointer left Line (stage {gone.get('stage')})")
    if not toggle_tooltips(run, r, False):
        return
    pyautogui.moveTo(line[0] + line[2] // 2, line[1] + line[3] // 2, duration=0.25)
    off, _took = wait_card(run, 1, 2.6)
    shot, origin = card_view(
        run,
        r,
        "step_10_off",
        "Show Tooltips cleared in Preferences and the pointer resting on Line again for over two seconds: no card below the button, no tooltip of any kind.",
        around,
    )
    r.check(off.get("stage", 0) == 0, f"no card with Show Tooltips off (stage {off.get('stage')})")
    words, under = lit(shot, origin, card, lambda c: min(c) >= 150), lit(bare, (0, 0), card, lambda c: min(c) >= 150)
    r.check(abs(words - under) <= 15, f"nothing is drawn where the card was ({words} light pixels in that box, {under} there with no card)")
    run.park()
    toggle_tooltips(run, r, True)
    r.note(
        "Item E17: every command's help record (jjcad/plugins/<plugin>/help.py, decision 238) shows in the card (jjcad/ui/help_card.py, decision "
        "239); Preferences > General holds Show Tooltips and Inventor's second stage and delays (decision 302). tests/ui/test_help_card.py holds "
        "the stages' times, the leave, click, key and focus change, the edited field and a menu entry on rendered pixels."
    )


def toggle_tooltips(run: Run, r: Result, on: bool) -> bool:
    """Profile > Preferences, Show Tooltips set to ``on`` by a click when it is not, OK: by real input."""
    profile = (run.app.read().get("app_bar") or {}).get("app.profile_menu")  # as p2c6b's step 29 finds it
    if not profile:
        r.check(False, "no profile button on the app bar")
        return False
    run.click_rect(profile)
    menu = run.app.wait_for("popup_menu", True, timeout=3.0)
    time.sleep(0.3)
    entry = ((menu or {}).get("actions") or {}).get("action:app.preferences")
    if not entry:
        r.check(False, "the profile menu has no Preferences entry")
        press("esc")
        return False
    run.click_rect(entry["rect"])
    if run.wait_dialog("preferences_dialog") is None:
        run.fail(r, "no_preferences", "Preferences did not open in the Command panel")
        return False
    time.sleep(0.4)
    switch = run.control("preferences_show_tooltips", within="dock:command_dialogs")
    if switch is None:
        run.fail(r, "no_switch", "Preferences has no Show Tooltips")
        return False
    if switch.checked != on:
        run.click_control(switch)
        time.sleep(0.3)
    if not on:
        run.park()
        run.view(
            r,
            "step_10_preferences",
            "Preferences in the Command panel: General first, Show Tooltips cleared, its Seconds to delay and Show second-level Tooltips with its own "
            "greyed under it; then Default Units: Design; Apply, OK and Cancel.",
            settle=0.4,
            mask_status_message=True,
        )
        shown = run.control("preferences_show_tooltips", within="dock:command_dialogs")
        r.check(shown is not None and shown.checked is False, "Show Tooltips reads cleared")
    ok = run.control("preferences_ok", within="dock:command_dialogs")
    if ok is None:
        run.fail(r, "no_ok", "Preferences has no OK")
        return False
    run.click_control(ok)
    time.sleep(0.6)
    return True


REDUNDANT_WORDS = "Already satisfied by the existing constraints (the Horizontal constraint on this line), so nothing was added"


def constraint_tried(run: Run, r: Result, command_id: str, clicks: list[tuple[float, float]], name: str, expected: str) -> tuple[str, dict, dict]:
    """A constraint tool's button clicked, then each place (sketch millimetres), the pointer parked and the view taken:
    the status bar's words and the sketch's state before and after."""
    before = run.app.state().get("sketch") or {}
    if not run.click_toolbar_button(command_id):
        r.check(False, f"the {command_id} button could not be shown and clicked")
        return "", before, before
    time.sleep(0.3)
    for x, y in clicks:
        run.click_mm(x, y)
    run.park()
    shot, origin = run.view(r, name, expected, settle=0.6)
    return run.status_text(shot, origin), before, run.app.state().get("sketch") or {}


def step_11(run: Run) -> None:
    r = run.begin("11", "Ctrl+N; sketch on XY; R: a rectangle; Horizontal/Vertical on its bottom; Perpendicular on its bottom and top", STEP_TEXT[11])
    if not new_document(run, r) or not sketch_on_xy(run, r, (0.0, 0.0), 70.0):
        return
    press("r")
    run.click_mm(-20.0, -10.0)
    run.click_mm(20.0, 10.0)
    press("esc")
    time.sleep(0.4)
    lines = mm_lines(run)
    bottom, top = lines_named(lines, (-20.0, -10.0), (20.0, -10.0), 0.5), lines_named(lines, (-20.0, 10.0), (20.0, 10.0), 0.5)
    r.check(len(lines) == 4 and bottom is not None and top is not None, f"a rectangle of four lines, its bottom {bottom} and its top {top}")
    if bottom is None or top is None:
        return
    words, before, after = constraint_tried(
        run,
        r,
        "sketch.constraint.horizontal_vertical",
        [(0.0, -10.0)],
        "step_11_redundant",
        "Horizontal/Vertical on the rectangle's bottom side, already horizontal: no badge added; the status bar reads 'Already satisfied by the "
        "existing constraints (the Horizontal constraint on this line), so nothing was added'.",
    )
    r.check(text_matches(words, REDUNDANT_WORDS, 0.8), f"the status bar names what already sets it ('{words}')")
    r.check(after.get("constraints") == before.get("constraints"), "nothing was added")
    r.check((after.get("solve") or {}).get("dof") == (before.get("solve") or {}).get("dof"), f"the degrees of freedom as they were ({(after.get('solve') or {}).get('dof')})")
    press("esc")
    time.sleep(0.3)
    words, before, after = constraint_tried(
        run,
        r,
        "sketch.constraint.perpendicular",
        [(0.0, -10.0), (0.0, 10.0)],
        "step_11_refused",
        "Perpendicular on the bottom side, then the top: nothing changed, the rectangle as drawn; the status bar reads 'Perpendicular cannot be "
        "added: with the existing constraints it would collapse the first line and the second line to nothing'.",
    )
    r.check(text_matches(words, "Perpendicular cannot be added: with the existing constraints it would collapse the first line and the second line to nothing", 0.8), f"Perpendicular is refused in its own words ('{words}')")
    r.check(after.get("constraints") == before.get("constraints") and after.get("entities") == before.get("entities"), "nothing was added and nothing moved")
    r.check((after.get("solve") or {}).get("dof") == (before.get("solve") or {}).get("dof"), f"the degrees of freedom as they were ({(after.get('solve') or {}).get('dof')})")
    press("esc")
    r.note(
        "Item E9: the redundant refusal names one smallest set of the new constraint's neighbours that already sets it (jjcad/core/sketch/editor.py, "
        "SketchEditor._already_setting), and a constraint the commit refuses answers False in its own words; tests/unit/sketch/test_constraint_refusals.py "
        "holds both headless, and tests/ui/sketch/test_sketch_chunk2_constraints.py the status bar's words."
    )


def point_mm(run: Run, ref: str) -> tuple[float, float]:
    """A point of the open sketch in sketch millimetres, by the state dump (NaN when it has none)."""
    eid, role = ref.split(".")
    value = (((mm_lines(run).get(eid) or {}).get("points") or {}).get(role)) or (math.nan, math.nan)
    return (float(value[0]), float(value[1]))


def left_of(start: tuple[float, float], end: tuple[float, float], point: tuple[float, float]) -> float:
    """Positive when ``point`` is left of the line from ``start`` to ``end``, negative right of it."""
    return (end[0] - start[0]) * (point[1] - start[1]) - (end[1] - start[1]) * (point[0] - start[0])


def open_from_browser(run: Run, r: Result, name: str) -> bool:
    """A double-click on the sketch's row in the Browser, as the user opens a finished sketch, then F6 (Fit)."""
    row = (run.app.read().get("browser_sketches") or {}).get(name)
    if not row:
        run.fail(r, f"no_{name.lower()}", f"no {name} row in the Browser")
        return False
    pyautogui.moveTo(row[0] + row[2] // 2, row[1] + row[3] // 2, duration=0.2)
    pyautogui.click(clicks=2, interval=0.12)
    if run.wait_sketch(True) is None:
        run.fail(r, f"{name.lower()}_not_opened", f"a double-click on {name} did not open it")
        return False
    time.sleep(0.8)
    press("f6")  # Fit: the sketch's look-at frames the origin, and the triangle stands above it (the first run's view)
    time.sleep(0.8)
    return True


def value_typed(run: Run, r: Result, did: str, value: str) -> bool:
    """A double-click on the dimension's text, the value typed into the box it opens (its old text selected), Enter."""
    rect = run.dimensions().get(did)
    if rect is None:
        r.check(False, f"no text rectangle for {did}")
        return False
    pyautogui.moveTo(rect[0] + rect[2] // 2, rect[1] + rect[3] // 2, duration=0.25)
    pyautogui.click(clicks=2, interval=0.12)
    if run.wait_box("dimension:") is None:
        r.check(False, f"the double-click on {did}'s text did not open its value box")
        return False
    typed(value)
    press("enter")
    run.wait_box("dimension:", present=False)
    time.sleep(0.6)
    return True


def step_13(run: Run) -> None:
    r = run.begin("13", "Ctrl+N; Ctrl+O flip_recipes.jjcad; Sketch1: d1 to 72.70 and back to 14.88; Finish Sketch; Sketch2: d3 to 2", STEP_TEXT[13])
    if not FLIP_RECIPES.is_file():
        r.check(False, f"{FLIP_RECIPES} is missing (run tests/data/make_flip_recipes.py)")
        return
    if not new_document(run, r):
        return
    pyautogui.hotkey("ctrl", "o")
    if _find_dialog("Open", timeout=5.0) is None:
        run.fail(r, "no_open", "the Open dialog did not appear")
        return
    time.sleep(0.5)
    pyautogui.typewrite(str(FLIP_RECIPES), interval=0.01)
    pyautogui.press("enter")
    deadline = time.time() + 15
    while time.time() < deadline and len(run.app.read().get("browser_sketches") or {}) < 2:
        time.sleep(0.3)
    run.app.activate()
    time.sleep(0.8)
    if not open_from_browser(run, r, "Sketch1"):
        return
    base = (point_mm(run, "L1.start"), point_mm(run, "L1.end"))
    start = point_mm(run, "L2.end")
    run.park()
    run.view(r, "step_13_triangle", "Sketch1 open: the triangle on its base 30 long at y 60, the apex above the base's right end, d1 14.88 and d2 43; the tangent line's circle (Sketch2) below it.", settle=0.6)
    r.check(left_of(*base, start) > 0, f"the apex {start} is above the base {base}")
    apex = start
    for value, name, expected in (
        ("72.70", "step_13_triangle_far", "d1 72.70: the apex far to the left of the base, still above it; d1 reads 72.7 (the app writes no trailing nought)."),
        ("14.88", "step_13_triangle_back", "d1 14.88 again: the triangle as it started, the apex above the base's right end (before E10 it came back mirrored below the base)."),
    ):
        if not value_typed(run, r, "d1", value):
            return
        run.park()
        shot, origin = run.view(r, name, expected, settle=0.6)
        apex, words = point_mm(run, "L2.end"), run.status_text(shot, origin)
        r.check(left_of(*base, apex) > 0, f"d1 {value}: the apex {apex} is still above the base")
        r.check(abs(math.dist(point_mm(run, "L2.start"), apex) - float(value)) < 1e-6, f"d1 {value}: the side is {value} long")
        r.check("cannot be" not in words, f"d1 {value}: no refusal in the status bar ('{words}')")
    r.check(math.dist(apex, start) < 1e-6, f"the apex is back where it started ({apex} against {start})")
    if not p2c5.finish_sketch(run, r) or not open_from_browser(run, r, "Sketch2"):
        return
    line, centre = (point_mm(run, "L1.start"), point_mm(run, "L1.end")), point_mm(run, "C1.center")
    side = left_of(*line, centre)
    before = mm_lines(run)
    run.park()
    run.view(r, "step_13_tangent", "Sketch2 open: the circle of radius 40 on the origin and the line 40 long from (-60, 0) up to it, tangent on its upper left; R40 on the circle.", settle=0.6)
    if not value_typed(run, r, "d3", "2"):
        return
    run.park()
    shot, origin = run.view(
        r,
        "step_13_tangent_radius_2",
        "d3 2: a circle 2 in radius on the origin (R2) and the line from (-60, 0), still 40 long, whose extension touches it above its centre, "
        "on the same side as before (the Tangent holds the line's extension, so the line stops short of the circle); or the status bar's "
        "refusal and the sketch as it was.",
        settle=0.6,
    )
    words = run.status_text(shot, origin)
    line_now, centre_now = (point_mm(run, "L1.start"), point_mm(run, "L1.end")), point_mm(run, "C1.center")
    if FLIP_WORDS in words:
        r.check(mm_lines(run) == before, f"refused in words ('{words}') and nothing changed")
    else:
        r.check(left_of(*line_now, centre_now) * side > 0, f"the circle's centre {centre_now} on the same side of the line {line_now} as before")
        radius = float(((mm_lines(run).get("C1") or {}).get("params") or {}).get("radius", math.nan))
        r.check(abs(radius - 2.0) < 1e-9, f"the circle is 2 in radius ({radius})")
    p2c5.finish_sketch(run, r)
    r.note(
        "Item E10: a dimension edit that turns a side of the sketch over is solved again in steps from the old value (jjcad/core/sketch/orientation.py, "
        "solve_sketch's keep_sides); tests/unit/sketch/test_flip_guard.py holds the five recipes, the triangle there and back, the four-bar's refusal "
        "and the parameter path headless."
    )


PATTERN_TEN = REPO / "tests" / "data" / "pattern_ten.jjcad"  # step 7's design (item E14, tests/data/make_pattern_ten.py)
# Step 7's edit, by real input, from Enter to the solved state in the state dump: the 10 x 10 tests' loose tier
# (tests/unit/sketch/test_pattern_placed.py, 1.0 s on a software renderer; its GPU tier, 250 ms, is the solve's alone,
# where this time holds the editor's commit, the regeneration and the redraw too)
PATTERN_EDIT_LIMIT_S = 1.0


def solve_state(run: Run) -> dict:
    return ((run.app.state().get("sketch") or {}).get("solve")) or {}


def free_entities(solve: dict) -> list[str]:
    return sorted(eid for eid, fixed in (solve.get("constrained") or {}).items() if not fixed)


def step_7(run: Run) -> None:
    r = run.begin("7", "Ctrl+N; Ctrl+O pattern_ten.jjcad; Sketch1; d1 10 to 12 by its text, timed", STEP_TEXT[7])
    if not PATTERN_TEN.is_file():
        r.check(False, f"{PATTERN_TEN} is missing (run tests/data/make_pattern_ten.py)")
        return
    if not new_document(run, r) or not open_by_dialog(run, r, PATTERN_TEN):
        return
    deadline = time.time() + 15
    while time.time() < deadline and not (run.app.read().get("browser_sketches") or {}).get("Sketch1"):
        time.sleep(0.3)
    run.app.activate()
    time.sleep(0.8)
    if not open_from_browser(run, r, "Sketch1"):
        return
    run.park()
    run.view(
        r,
        "step_7_pattern",
        "Sketch1 open: the rectangle 10 x 6 on the origin with d1 10 and d2 6, its 10 x 10 pattern of copies at 15 mm across and 10 mm up, "
        "and a free line from the seed's far corner; every rectangle in the fixed colour, the free line alone in the free colour.",
        settle=0.6,
    )
    solve = solve_state(run)
    entities = mm_lines(run)
    lines = [eid for eid, info in entities.items() if info.get("type") == "line"]
    free = free_entities(solve)
    r.check(len(lines) == 401, f"401 lines: the seed's 4, 396 copies and the free line ({len(lines)})")
    r.check(solve.get("dof") == 2 and solve.get("probe_complete") is True, f"2 degrees of freedom, the colouring complete ({solve.get('dof')}, {solve.get('probe_complete')})")
    r.check(len(free) == 1, f"one curve free, the free line, every copy fixed ({len(free)} free: {free[:6]})")
    rect = run.dimensions().get("d1")
    if rect is None:
        r.check(False, "no text rectangle for d1")
        return
    pyautogui.moveTo(rect[0] + rect[2] // 2, rect[1] + rect[3] // 2, duration=0.25)
    pyautogui.click(clicks=2, interval=0.12)
    if run.wait_box("dimension:") is None:
        r.check(False, "the double-click on d1's text did not open its value box")
        return
    typed("12")
    widths = lambda: sorted({round(math.dist(*[(info.get("points") or {}).get(k) for k in ("start", "end")]), 6) for eid, info in mm_lines(run).items() if info.get("type") == "line"})  # noqa: E731
    started = time.perf_counter()
    press("enter")
    elapsed = math.inf
    while time.perf_counter() - started < 5.0:
        if 12.0 in widths() and 10.0 not in widths():
            elapsed = time.perf_counter() - started
            break
        time.sleep(0.02)
    run.wait_box("dimension:", present=False)
    print(f"step 7: d1 10 to 12 on the 10 x 10 pattern, Enter to the solved state {elapsed * 1000:.0f} ms (limit {PATTERN_EDIT_LIMIT_S * 1000:.0f} ms)", flush=True)
    r.check(elapsed <= PATTERN_EDIT_LIMIT_S, f"the edit from Enter to every rectangle 12 wide took {elapsed * 1000:.0f} ms (limit {PATTERN_EDIT_LIMIT_S * 1000:.0f} ms)")
    run.park()
    run.view(
        r,
        "step_7_pattern_d1_12",
        "d1 12: every rectangle of the pattern 12 wide, the gaps narrower, every rectangle still in the fixed colour, the free line alone free; "
        "d1 reads 12.",
        settle=0.6,
    )
    solve = solve_state(run)
    free = free_entities(solve)
    r.check(solve.get("dof") == 2 and solve.get("probe_complete") is True, f"after the edit: 2 degrees of freedom, the colouring complete ({solve.get('dof')}, {solve.get('probe_complete')})")
    r.check(len(free) == 1, f"after the edit: one curve free, every copy fixed ({len(free)} free: {free[:6]})")
    p2c5.finish_sketch(run, r)
    r.note(
        "Item E14: a pattern whose copies nothing else names is solved without them and each copy placed from the solved seed "
        "(jjcad/core/sketch/solve.py, _placing and _place_copies); tests/unit/sketch/test_pattern_placed.py times it headless "
        "and holds it to the full form."
    )


FREE_OUTLINE = REPO / "tests" / "data" / "free_outline.jjcad"  # step 16's design (item E14, tests/data/make_free_outline.py)
LONG_LINE = "L501"  # its free line from the chain's first point, 80 mm out and 30 up
CHECK_LIMIT_S = 180.0  # the worker's check of 1,001 curves: about 13 s in a process alone here, with the worker's start and the PC's load


FAN_OUT_REFUSAL = "fan_out.svg was not read: its use elements would draw more than 20,000 pieces, the most JJ CAD reads that way from one file."


def write_fan_out(path: Path, levels: int = 16) -> None:
    """Item E15's crafted SVG: a line, and ``levels`` groups each drawing the one before it twice with ``use``."""
    head = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="100mm" height="100mm" viewBox="0 0 100 100">'
    groups = "".join(f'<g id="g{n}"><use xlink:href="#g{n - 1}"/><use xlink:href="#g{n - 1}" x="1"/></g>' for n in range(1, levels + 1))
    path.write_text(f'{head}<defs><path id="g0" d="M0 0 L1 1"/>{groups}</defs><use xlink:href="#g{levels}"/></svg>', encoding="utf-8")


def write_traced(path: Path, columns: int = 50, rows: int = 40) -> None:
    """A drawing of 2,000 cubic Beziers, each a small S some 4 mm long, 5 mm apart (as ``tests/ui/sketch/test_insert_svg_drag.py``'s)."""
    curves = []
    for i in range(columns * rows):
        x, y = 5.0 * (i % columns), 5.0 * (i // columns)
        curves.append(f"M{x} {y} C{x + 1.5} {y + 3} {x + 2.5} {y - 3} {x + 4} {y}")
    width, height = 5 * columns, 5 * rows
    path.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}mm" height="{height}mm" viewBox="0 -5 {width} {height}"><path d="{" ".join(curves)}"/></svg>',
        encoding="utf-8",
    )


def step_8(run: Run) -> None:
    r = run.begin("8", "Insert SVG: a crafted file; then 2,000 Beziers; XY; drag the X arrow left; Cancel", STEP_TEXT[8])
    if not new_document(run, r):
        return
    fan, traced = run.out_dir / "fan_out.svg", run.out_dir / "traced_2000.svg"
    write_fan_out(fan)
    write_traced(traced)
    r.note(f"the crafted file is {fan.stat().st_size} bytes, the traced drawing {traced.stat().st_size} bytes")
    if not run.click_toolbar_button("sketch.insert_svg"):
        return
    began = time.perf_counter()
    if not insert_file(run, r, "Select SVG File", fan):
        return
    said, answered = "", 0.0
    while time.perf_counter() - began < 10.0:  # a worker reads it (item E28): more than the window's thread draws again
        message = p2c5.dialog_control(run, "insert_svg_dialog", "message")
        said, answered = (message.text if message is not None else ""), time.perf_counter() - began
        if said and not said.startswith("Reading "):
            break
        time.sleep(0.05)
    run.park()
    run.view(
        r,
        "step_8_refused",
        "The crafted file chosen: the Insert SVG dialog in the Command panel, its message line reading that fan_out.svg was not read: its use "
        "elements would draw more than 20,000 pieces, the most JJ CAD reads that way from one file; nothing of the file drawn on the canvas, where only the "
        "three origin planes offered for the dialog's plane pick stand, small, at the origin; no sketch in the Browser.",
        settle=0.5,
    )
    r.check(said == FAN_OUT_REFUSAL, f"the dialog's message line refuses the file in one sentence with the count (UI Automation '{said}')")
    r.check(answered < 6.0, f"the refusal stood {answered:.1f} s after the file selection opened (the typing of its path, a second's wait and the worker's start in that)")
    features = [(f.get("name"), f.get("type")) for f in (run.app.state().get("document") or {}).get("features") or []]
    r.check(features == [] and not run.app.read().get("sketch"), f"nothing is in the design and no sketch is open ({features})")
    if not p2c5.click_widget(run, r, "insert_svg_dialog", "file"):
        return
    if not insert_file(run, r, "Select SVG File", traced) or not pick_xy(run, r):
        return
    if run.app.wait_for("sketch", True, timeout=6.0) is None:
        run.fail(r, "no_preview", "picking XY made no preview sketch for the traced drawing")
        return
    time.sleep(1.2)
    run.rest()
    run.view(
        r,
        "step_8_preview",
        "The traced drawing chosen and XY picked: 2,000 small S curves in 40 rows of 50, in the sketch blue, fitted to the canvas, the manipulator "
        "(an X and a Y arrow, a ring, a scale grip) on their middle; the message line empty, the SVG File row reading traced_2000.svg.",
        settle=0.6,
    )
    after = p2c5.dialog_control(run, "insert_svg_dialog", "message")
    r.check(after is None or after.text == "", f"the message line is empty for a file that reads ('{after.text if after is not None else ''}')")
    x_before = p2c5.dialog_control(run, "insert_svg_dialog", "x")
    x0 = x_before.text if x_before is not None else ""
    man = run.manipulator() or {}
    hub, tips = man.get("hub"), man.get("tips") or []
    if not hub or len(tips) != 2:
        run.fail(r, "no_manipulator", f"no X arrow to drag (probe {man})")
        return
    tip = tips[0]
    length = math.dist(hub, tip) or 1.0
    ux, uy = (tip[0] - hub[0]) / length, (tip[1] - hub[1]) / length
    grip = run.grips().get("x")
    start = (grip[0] + grip[2] // 2, grip[1] + grip[3] // 2) if grip else (round(hub[0] + ux * length * 0.8), round(hub[1] + uy * length * 0.8))
    began = time.perf_counter()
    run.drag(start, (round(start[0] - ux * 60), round(start[1] - uy * 60)), steps=12)  # left: to the right the drawing would pass under the ViewCube
    dragged = time.perf_counter() - began
    time.sleep(0.6)
    x_after = p2c5.dialog_control(run, "insert_svg_dialog", "x")
    x1 = x_after.text if x_after is not None else ""
    run.rest()
    run.view(
        r,
        "step_8_dragged",
        "The X arrow dragged 60 px left along itself: the whole drawing and its manipulator moved left with it, every curve still drawn, clear of "
        "the ViewCube, and X Distance in the dialog reads a number below 0.",
        settle=0.5,
    )

    def number(text: str) -> float:
        digits = "".join(ch for ch in text if ch.isdigit() or ch in ".-")
        return float(digits) if digits not in ("", "-", ".") else float("nan")

    r.check(number(x1) < number(x0), f"X Distance fell with the drag to the left ('{x0}' then '{x1}')")
    r.note(f"the drag of 12 moves took {dragged:.1f} s by real input, the pointer's own pauses in that; the frame rate is tests/ui/sketch/test_insert_svg_drag.py's")
    if not p2c5.click_widget(run, r, "insert_svg_dialog", "cancel"):
        return
    time.sleep(0.8)
    run.park()
    run.view(
        r, "step_8_cancelled", "Cancel: the dialog closed, the preview and its sketch gone: an empty design, no sketch in the Browser.", settle=0.5, mask_status_message=True
    )
    state = run.app.state()
    features = [(f.get("name"), f.get("type")) for f in (state.get("document") or {}).get("features") or []]
    r.check(features == [] and not run.app.read().get("sketch"), f"nothing is left in the design ({features})")
    r.note(
        "Item E15: what a file's use elements walk and draw is counted and refused past 20,000 (jjcad/core/sketch/imported.py, EXPANDED_MOST); the "
        "preview's curves are sampled once and a drag only changes the map they are drawn through (jjcad/plugins/sketch/insert_display.py). "
        "tests/unit/sketch/test_import_hardening.py and tests/ui/sketch/test_insert_svg_drag.py hold both."
    )


def step_16(run: Run) -> None:
    r = run.begin("16", "Ctrl+N; Ctrl+O free_outline.jjcad; Sketch1; Horizontal/Vertical on the long line; its check: the words, Cancel, the wheel, Ctrl+Z; the answer", STEP_TEXT[16])
    if not FREE_OUTLINE.is_file():
        r.check(False, f"{FREE_OUTLINE} is missing (run tests/data/make_free_outline.py)")
        return
    if not new_document(run, r) or not open_by_dialog(run, r, FREE_OUTLINE):
        return
    deadline = time.time() + 20
    while time.time() < deadline and not (run.app.read().get("browser_sketches") or {}).get("Sketch1"):
        time.sleep(0.3)
    run.app.activate()
    time.sleep(0.8)
    if not open_from_browser(run, r, "Sketch1"):
        return
    run.park()
    run.view(
        r,
        "step_16_open",
        "Sketch1 open and fitted (F6): a closed outline of 1,000 small lines and arcs round a circle and one long line from its first point, out "
        "and up to the right, every curve in the free colour; the status bar's freedoms label reads that they are not counted.",
        settle=0.6,
    )
    # F6's Fit starts a command, which takes the sketch's message off the bar (KB B15); the label holds it
    label = solve_state(run).get("label", "")
    r.check("not counted" in label, f"the sketch's freedoms are not counted at each change ('{label}')")
    # a line of its own, apart from the outline (a piece below the bound, committed at once): the undo step Ctrl+Z is held from below
    draw_line(run, [(-60.0, -40.0), (-30.0, -40.0)])
    points = ((mm_lines(run).get(LONG_LINE) or {}).get("points")) or {}
    if "start" not in points or "end" not in points:
        r.check(False, f"no {LONG_LINE} in the sketch")
        return
    (sx, sy), (ex, ey) = points["start"], points["end"]
    middle = ((sx + ex) / 2, (sy + ey) / 2)
    if not p2c5.click_button(run, r, "sketch.constraint.horizontal_vertical", "constraint.horizontal_vertical"):
        return
    clicked = time.perf_counter()
    run.click_mm(*middle)
    while time.perf_counter() - clicked < 10.0 and not run.app.read().get("status_full", "").startswith("Checking Horizontal"):
        time.sleep(0.1)
    run.park()
    shot, origin = run.view(
        r,
        "step_16_checking",
        "Horizontal picked on the long line: the status bar 'Checking Horizontal against a piece of 1,001 curves' (with its progress) and a Cancel "
        "button right after it; the long line still sloped as drawn, the outline as it was.",
        settle=0.3,
        mask_status_message=True,
    )
    data = run.app.read()
    words, offer, label = data.get("status_full", ""), data.get("status_offer"), data.get("status_offer_text", "")
    lit = bright_in(shot, origin, offer) if offer else 0
    r.check(words.startswith("Checking Horizontal against a piece of 1,001 curves"), f"the status bar says the check runs ('{words}')")
    r.check(label == "Cancel" and lit >= 40, f"Cancel is drawn beside it ('{label}', {lit} light pixels in its box {offer})")
    # the window answers while the check runs: a wheel turn zooms in on the long line and the view redraws it
    near, far = run.at(sx, sy), run.at(ex, ey)
    run.wheel(2, at=run.at(*middle))
    time.sleep(0.5)
    near2, far2 = run.at(sx, sy), run.at(ex, ey)
    still = run.app.read().get("status_full", "").startswith("Checking")
    # two notches of 1.15 each: about 1.32 times as large, read as a ratio, so it holds whatever the view's first scale
    r.check(math.dist(near2, far2) > 1.2 * math.dist(near, far), f"the wheel zoomed the view while the check ran ({math.dist(near, far):.0f} px to {math.dist(near2, far2):.0f} px)")
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.5)
    data = run.app.read()
    held = data.get("status_full", "")
    r.check(
        still and held.startswith("Wait for the check of Horizontal to finish, or Cancel it") and data.get("status_offer_text") == "Cancel",
        f"Ctrl+Z refused while the check runs, Cancel still offered ('{held}', '{data.get('status_offer_text')}')",
    )
    run.park()
    run.view(
        r,
        "step_16_held",
        "While the check runs: the view zoomed in round the long line, which is still sloped; Ctrl+Z refused, the status bar 'Wait for the check of "
        "Horizontal to finish, or Cancel it: the sketch takes no other edit while it runs.' with Cancel still beside it.",
        settle=0.3,
        mask_status_message=True,
    )
    level = False
    while time.perf_counter() - clicked < CHECK_LIMIT_S:
        line = ((mm_lines(run).get(LONG_LINE) or {}).get("points")) or {}
        if line and abs(line["start"][1] - line["end"][1]) < 1e-6:
            level = True
            break
        time.sleep(0.5)
    elapsed = time.perf_counter() - clicked
    print(f"step 16: Horizontal checked on 1,001 curves in a worker, the click to the line level {elapsed:.1f} s (limit {CHECK_LIMIT_S:.0f} s)", flush=True)
    r.check(level, f"the check's answer made the long line level ({elapsed:.1f} s from the click)")
    time.sleep(0.5)
    data = run.app.read()
    r.check(
        not data.get("status_full", "").startswith("Checking") and data.get("status_offer_text") != "Cancel",
        f"the checking words and Cancel are gone ('{data.get('status_full', '')}', '{data.get('status_offer_text')}')",
    )
    press("esc")
    run.park()
    run.view(
        r,
        "step_16_level",
        "The check's answer: the long line level, out to the right of the outline's first point, in the free colour; the outline as it was; the "
        "checking words and Cancel gone.",
        settle=0.6,
        mask_status_message=True,
    )
    p2c5.finish_sketch(run, r)
    r.note(
        "Item E14 (decisions 481 and 514): on a piece past COUNT_LIMIT a new constraint, a new dimension, Toggle Driving, Fix and a refusal's fix are "
        "judged by the piece's own count in a worker (jjcad/core/sketch/judgement.py, jjcad/plugins/sketch/judging.py); tests/ui/sketch/"
        "test_judged_in_a_worker.py and tests/unit/sketch/test_judged_past_the_bound.py hold it on the bound set low."
    )


MOVE_DIALOG = "move_dialog"
MOVE_LIMIT_S = 180.0  # the worker's held solve of 2,001 curves: about 16 s alone here, with the worker's start and the PC's load
# step 17's design (S251): at 1,000 segments the Move's check ended about 3 s after OK, before the step's Ctrl+Z, which the window then took
# as an undo of the move it had just made (`.gate/pp48-e14d-step17-timing.log`); at 2,000 the worker's run is about 16 s
# (`.gate/pp48-e14d-step17-scaling.log`), long enough for the views, the wheel, Ctrl+Z and Cancel
FREE_OUTLINE_2000 = REPO / "tests" / "data" / "free_outline_2000.jjcad"  # tests/data/make_free_outline.py --long
LONG_LINE_2000 = "L1001"  # its free line from the chain's first point, 80 mm out and 30 up


def translate_long_line(run: Run, r: Result, middle: tuple[float, float]) -> bool:
    """M, a click on the long line at ``middle``, Move Type Translate, X Distance 5, OK."""
    run.key_tool("m", "move")
    if run.wait_dialog(MOVE_DIALOG) is None:
        run.fail(r, "no_move_dialog", "the Move/Copy dialog did not open")
        return False
    time.sleep(0.4)
    run.click_mm(*middle)
    time.sleep(0.4)
    if not p2c5.pick_combo(run, r, MOVE_DIALOG, "type", 1, "Translate"):
        return False
    if not p2c5.type_field(run, r, MOVE_DIALOG, "dx", "5"):
        return False
    time.sleep(0.4)
    return p2c5.ok_dialog(run, r, MOVE_DIALOG)


def step_17(run: Run) -> None:
    r = run.begin("17", "Ctrl+N; Ctrl+O free_outline_2000.jjcad; Sketch1; M, the long line, Translate 5, OK; its check: the words, Cancel, the wheel, Ctrl+Z; Cancel; the move again, its answer", STEP_TEXT[17])
    if not FREE_OUTLINE_2000.is_file():
        r.check(False, f"{FREE_OUTLINE_2000} is missing (run tests/data/make_free_outline.py --long)")
        return
    if not new_document(run, r) or not open_by_dialog(run, r, FREE_OUTLINE_2000):
        return
    deadline = time.time() + 20
    while time.time() < deadline and not (run.app.read().get("browser_sketches") or {}).get("Sketch1"):
        time.sleep(0.3)
    run.app.activate()
    time.sleep(0.8)
    if not open_from_browser(run, r, "Sketch1"):
        return
    # a line of its own, apart from the outline (a piece below the bound, committed at once), as in step 16: the undo step
    # Ctrl+Z is held from while the move is checked; with none, Undo says "Nothing to undo" first (S251)
    draw_line(run, [(-60.0, -40.0), (-30.0, -40.0)])
    points = ((mm_lines(run).get(LONG_LINE_2000) or {}).get("points")) or {}
    if "start" not in points or "end" not in points:
        r.check(False, f"no {LONG_LINE_2000} in the sketch")
        return
    (sx, sy), (ex, ey) = points["start"], points["end"]
    middle = ((sx + ex) / 2, (sy + ey) / 2)
    if not translate_long_line(run, r, middle):
        return
    clicked = time.perf_counter()
    while time.perf_counter() - clicked < 10.0 and not run.app.read().get("status_full", "").startswith("Checking the move"):
        time.sleep(0.1)
    run.park()
    shot, origin = run.view(
        r,
        "step_17_checking",
        "The Move's OK on the long line: the status bar 'Checking the move against a piece of 2,001 curves' and a Cancel button right after it; "
        "the Move/Copy dialog closed; the long line still where it was drawn, the outline as it was.",
        settle=0.3,
        mask_status_message=True,
    )
    data = run.app.read()
    words, offer, label = data.get("status_full", ""), data.get("status_offer"), data.get("status_offer_text", "")
    lit = bright_in(shot, origin, offer) if offer else 0
    r.check(words.startswith("Checking the move against a piece of 2,001 curves"), f"the status bar says the move is checked ('{words}')")
    r.check(label == "Cancel" and lit >= 40, f"Cancel is drawn beside it ('{label}', {lit} light pixels in its box {offer})")
    # the window answers while the check runs: a wheel turn zooms in on the long line and the view redraws it
    near, far = run.at(sx, sy), run.at(ex, ey)
    run.wheel(2, at=run.at(*middle))
    time.sleep(0.5)
    near2, far2 = run.at(sx, sy), run.at(ex, ey)
    r.check(math.dist(near2, far2) > 1.2 * math.dist(near, far), f"the wheel zoomed the view while the move was checked ({math.dist(near, far):.0f} px to {math.dist(near2, far2):.0f} px)")
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.5)
    data = run.app.read()
    held = data.get("status_full", "")
    r.check(
        held.startswith("Wait for the check of the move to finish, or Cancel it") and data.get("status_offer_text") == "Cancel",
        f"Ctrl+Z refused while the move is checked, Cancel still offered ('{held}', '{data.get('status_offer_text')}')",
    )
    run.park()
    run.view(
        r,
        "step_17_held",
        "While the move is checked: the view zoomed in round the long line, which is still where it was drawn; Ctrl+Z refused, the status bar 'Wait "
        "for the check of the move to finish, or Cancel it: the sketch takes no other edit while it runs.' with Cancel still beside it.",
        settle=0.3,
        mask_status_message=True,
    )
    offer = run.app.read().get("status_offer")
    if not offer:
        r.check(False, "no Cancel to click on the status bar")
        return
    pyautogui.moveTo(offer[0] + offer[2] // 2, offer[1] + offer[3] // 2, duration=0.25)
    pyautogui.click()
    deadline = time.time() + 5.0
    while time.time() < deadline and "check was cancelled" not in run.app.read().get("status_full", ""):
        time.sleep(0.1)
    data = run.app.read()
    still = ((mm_lines(run).get(LONG_LINE_2000) or {}).get("points")) or {}
    r.check(
        data.get("status_full", "") == "The move was not made: its check was cancelled, so the sketch is as it was.",
        f"Cancel: the status bar says the move was not made ('{data.get('status_full', '')}')",
    )
    r.check(still.get("start") == [sx, sy] or tuple(still.get("start") or ()) == (sx, sy), f"Cancel left the long line where it was ({still.get('start')} against {(sx, sy)})")
    run.park()
    run.view(
        r,
        "step_17_cancelled",
        "Cancel clicked: the status bar 'The move was not made: its check was cancelled, so the sketch is as it was.', no Cancel button; the long "
        "line where it was drawn, the outline as it was.",
        settle=0.4,
        mask_status_message=True,
    )
    if not translate_long_line(run, r, middle):
        return
    clicked = time.perf_counter()
    moved = False
    while time.perf_counter() - clicked < MOVE_LIMIT_S:
        line = ((mm_lines(run).get(LONG_LINE_2000) or {}).get("points")) or {}
        if line and abs(line["start"][0] - (sx + 5.0)) < 1e-6 and abs(line["start"][1] - sy) < 1e-6:
            moved = True
            break
        time.sleep(0.5)
    elapsed = time.perf_counter() - clicked
    print(f"step 17: a Move of the long line checked on 2,001 curves in a worker, OK to the line moved {elapsed:.1f} s (limit {MOVE_LIMIT_S:.0f} s)", flush=True)
    r.check(moved, f"the check's answer moved the long line 5 mm along X ({elapsed:.1f} s from OK)")
    time.sleep(0.5)
    data = run.app.read()
    r.check(
        data.get("status_full", "").startswith("Moved this line 5 mm along X and 0 mm along Y") and data.get("status_offer_text") != "Cancel",
        f"the status bar names the move, as within the bound, and Cancel is gone ('{data.get('status_full', '')}', '{data.get('status_offer_text')}')",
    )
    run.park()
    run.view(
        r,
        "step_17_moved",
        "The check's answer: the long line 5 mm to the right of where it was, in the free colour, the outline's first point following its start, the "
        "short line inside the outline as drawn; the "
        "status bar 'Moved this line 5 mm along X and 0 mm along Y', no Cancel button.",
        settle=0.6,
        mask_status_message=True,
    )
    p2c5.finish_sketch(run, r)
    r.note(
        "Item E14d (decision 534): a Move or a Scale whose held pieces include one past COUNT_LIMIT runs whole in the sketch.judge worker "
        "(jjcad/core/sketch/judgement.py, relocation and relocate; jjcad/core/sketch/editor.py, _take_relocation); tests/ui/sketch/"
        "test_relocation_in_a_worker.py and tests/unit/sketch/test_relocation_past_the_bound.py hold it on the bound set low."
    )


FREE_OUTLINE_2000_D1 = REPO / "tests" / "data" / "free_outline_2000_d1.jjcad"  # tests/data/make_free_outline.py --dimensioned
PARAMETER_LIMIT_S = 180.0  # the worker's solve of 2,001 curves with the new length: about 16 s alone here


def d1_row(run: Run) -> dict:
    """d1's row of the Change Parameters table as the probe reads it: each cell's box and its text."""
    return ((run.parameters() or {}).get("rows") or {}).get("model:d1") or {}


def type_d1(run: Run, r: Result, text: str) -> bool:
    """A double-click on d1's Expression cell, ``text`` typed over what it holds, Enter."""
    row = run.show_row("model:d1")
    if not row or not row.get("expression"):
        r.check(False, f"no d1 row with an Expression cell on screen ({list(((run.parameters() or {}).get('rows') or {}))})")
        return False
    cell = row["expression"]
    pyautogui.moveTo(cell[0] + cell[2] // 2, cell[1] + cell[3] // 2, duration=0.25)
    pyautogui.click(clicks=2, interval=0.12)
    time.sleep(0.4)
    pyautogui.hotkey("ctrl", "a")
    typed(text)
    press("enter")
    return True


def step_18(run: Run) -> None:
    r = run.begin("18", "Ctrl+N; Ctrl+O free_outline_2000_d1.jjcad; Change Parameters; d1 = 2.01: its check's words and Cancel in the dialog; Cancel; 2.01 again, its answer; OK", STEP_TEXT[18])
    if not FREE_OUTLINE_2000_D1.is_file():
        r.check(False, f"{FREE_OUTLINE_2000_D1} is missing (run tests/data/make_free_outline.py --dimensioned)")
        return
    if not new_document(run, r) or not open_by_dialog(run, r, FREE_OUTLINE_2000_D1):
        return
    deadline = time.time() + 20
    while time.time() < deadline and not (run.app.read().get("browser_sketches") or {}).get("Sketch1"):
        time.sleep(0.3)
    run.app.activate()
    time.sleep(0.8)
    if not run.click_toolbar_button("parameters.change") or run.app.wait_for("parameters", True, timeout=4.0) is None:
        r.check(False, "Change Parameters did not open")
        return
    before = dict((d1_row(run).get("text")) or {})
    r.check(before.get("value", "") == "2", f"d1's row reads the first line's length as drawn ({before})")
    if not type_d1(run, r, "2.01"):
        return
    entered = time.perf_counter()
    checking = "Checking d1 = 2.01 against a piece of 2,000 curves"
    while time.perf_counter() - entered < 10.0 and not ((run.parameters() or {}).get("message") or "").startswith(checking):
        time.sleep(0.1)
    run.park()
    shot, origin = run.view(
        r,
        "step_18_checking",
        "The Change Parameters dialog over the design, d1's row in its Model Parameters; under the table the line 'Checking d1 = 2.01 against a piece "
        "of 2,000 curves' and a Cancel button right of it; d1's Expression and Value still read 2 (the "
        "Expression in full, 1.99999917...); the status bar says the same words with its own Cancel beside them. The dialog stands over the outline.",
        settle=0.3,
        mask_status_message=True,
    )
    panel, data = run.parameters() or {}, run.app.read()
    message, words = panel.get("message") or "", data.get("status_full", "")
    cancel = run.control("parameters_cancel", timeout=2.0)
    lit = bright_in(shot, origin, list(cancel.rect)) if cancel is not None else 0
    r.check(message.startswith(checking), f"the dialog's line says the value is checked ('{message}')")
    r.check(words.startswith(checking), f"the status bar says the same ('{words}')")
    r.check(cancel is not None and cancel.name == "Cancel" and lit >= 30, f"Cancel is drawn beside the dialog's line ({cancel and cancel.name!r}, {lit} light pixels in its box {cancel and cancel.rect})")
    r.check(((d1_row(run).get("text")) or {}).get("value") == before.get("value"), f"d1's row still reads its old value while it is checked ({(d1_row(run).get('text'))})")
    if cancel is None:
        return
    run.click_control(cancel)
    cancelled = "d1 was not changed: its check was cancelled, so the design is as it was."
    deadline = time.time() + 5.0
    while time.time() < deadline and ((run.parameters() or {}).get("message") or "") != cancelled:
        time.sleep(0.1)
    run.park()
    panel, data = run.parameters() or {}, run.app.read()
    r.check((panel.get("message") or "") == cancelled, f"Cancel: the dialog's line says the value was not changed ('{panel.get('message')}')")
    r.check(data.get("status_full", "") == cancelled, f"the status bar says the same ('{data.get('status_full', '')}')")
    r.check(run.control("parameters_cancel", timeout=0.5) is None, "the dialog's Cancel is gone once the check has ended")
    r.check(((d1_row(run).get("text")) or {}) == before, f"Cancel left d1's row as it was ({(d1_row(run).get('text'))} against {before})")
    run.view(
        r,
        "step_18_cancelled",
        "Cancel clicked: under the table 'd1 was not changed: its check was cancelled, so the design is as it was.', no Cancel button; d1's row "
        "reads 2 as before; the status bar says the same sentence, with no Cancel.",
        settle=0.4,
        mask_status_message=True,
    )
    if not type_d1(run, r, "2.01"):
        return
    entered = time.perf_counter()
    done = False
    while time.perf_counter() - entered < PARAMETER_LIMIT_S:
        if ((d1_row(run).get("text")) or {}).get("value") == "2.01":
            done = True
            break
        time.sleep(0.5)
    elapsed = time.perf_counter() - entered
    print(f"step 18: d1 = 2.01 checked on 2,000 curves in a worker, Enter to the row reading 2.01 in {elapsed:.1f} s (limit {PARAMETER_LIMIT_S:.0f} s)", flush=True)
    r.check(done, f"the check's answer set d1 to 2.01 ({elapsed:.1f} s from Enter; the row {(d1_row(run).get('text'))})")
    time.sleep(0.5)
    panel = run.parameters() or {}
    r.check(not (panel.get("message") or "") and run.control("parameters_cancel", timeout=0.5) is None, f"the checking words and Cancel are gone ('{panel.get('message')}')")
    run.park()
    run.view(
        r,
        "step_18_set",
        "The check's answer: d1's Expression and Value read 2.01, the line under the table empty, no Cancel button; the status "
        "bar holds no checking words and no Cancel.",
        settle=0.6,
        mask_status_message=True,
    )
    close_parameters(run)
    r.check(run.app.wait_for("parameters", False, timeout=3.0) is None or not run.parameters(), "OK closed the Change Parameters dialog")
    run.park()
    run.view(
        r,
        "step_18_closed",
        "The dialog closed: the outline, a ring of 2,000 small lines and arcs, in the finished sketch's "
        "colours; no checking words and no Cancel on the status bar.",
        settle=0.6,
        mask_status_message=True,
    )
    r.note(
        "Item E14e (decision 541 (b)): a parameter command the window runs is handed GivenPieces; its regeneration stops where it would solve a piece "
        "past COUNT_LIMIT, the sketch.judge worker solves it and the command runs again with the answer given (jjcad/core/sketch/solve.py, "
        "jjcad/plugins/sketch/parameter_check.py); tests/ui/sketch/test_parameters_checked_in_a_worker.py and tests/unit/sketch/test_given_pieces.py "
        "hold it on the bound set low."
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


def open_by_dialog(run: Run, r: Result, path: Path) -> bool:
    """Ctrl+O and the path typed into the Open dialog."""
    pyautogui.hotkey("ctrl", "o")
    if _find_dialog("Open", timeout=5.0) is None:
        run.fail(r, "no_open", "the Open dialog did not appear")
        return False
    time.sleep(0.5)
    pyautogui.typewrite(str(path), interval=0.01)
    pyautogui.press("enter")
    return True


def design_unit(run: Run) -> str | None:
    return (run.app.state().get("document") or {}).get("display_unit")


def step_12(run: Run) -> None:
    import shutil

    from handson.p2c1 import is_sketch_blue
    from handson.p2c6b import INCH_BOX, model_drawn

    r = run.begin(
        "12",
        "Ctrl+N; Ctrl+O bracket.step; Create Sketch, the top face; L, two clicks; Finish Sketch; Ctrl+S, Enter; the STEP file deleted; Ctrl+N; Ctrl+O bracket.jjcad",
        STEP_TEXT[12],
    )
    place = run.app.data_dir / "models"
    place.mkdir(exist_ok=True)
    source, saved = place / "bracket.step", place / "bracket.jjcad"
    saved.unlink(missing_ok=True)
    shutil.copy(INCH_BOX, source)
    if not new_document(run, r) or not open_by_dialog(run, r, source):
        return
    run.app.wait_bodies(1, timeout=60.0)
    time.sleep(1.0)
    run.app.activate()
    run.park()
    shot, origin = run.view(
        r,
        "step_12_opened",
        "bracket.step opened: the 1 x 2 x 0.5 inch block fitted in the canvas; the document name reads bracket.step, with no star and no 'view only'; "
        "Body1 in the Browser; the Save button live.",
        settle=0.5,
        mask_status_message=True,
    )
    seen, said = model_drawn(run, shot, origin)
    _pid, title = foreground_owner()
    r.check(seen, f"the model is drawn ({said})")
    r.check(title.startswith("bracket.step") and "view only" not in title and design_of(run) == ([], False), f"the model is a design with no file yet, unchanged (title '{title}', {design_of(run)})")
    r.check(design_unit(run) == "in", f"the design is in the STEP file's own unit, inches ({design_unit(run)})")
    model_only = canvas_count(run, shot, origin, is_sketch_blue)
    if not run.click_toolbar_button("sketch.create"):
        return
    run.app.wait_for("origin_planes", True, timeout=4.0)
    top = None
    for _ in range(12):  # the camera turns to show the planes: the face's centre read again once it has held still
        time.sleep(0.25)
        again = ((run.app.read().get("projected") or {}).get("Body1") or {}).get("top_centre")
        if again is not None and again == top:
            break
        top = again
    cx, cy, cw, ch = run.canvas()
    if top is None or not (cx < top[0] < cx + cw and cy < top[1] < cy + ch):
        run.fail(r, "face_off_canvas", f"the model's top face is not on the canvas while the plane is picked (its centre at {top}; the canvas {(cx, cy, cw, ch)})")
        return
    run.click_at(top)
    if run.wait_sketch(True) is None:
        run.fail(r, "no_sketch", f"no sketch started on the top face (clicked at {top})")
        return
    # The line across the face's middle, by screen places round the face's centre once the view has turned square on
    # to it and holds still (the sketch's origin is the model's, at a corner of the face: a place given in the
    # sketch's millimetres round it fell off the canvas in the first run, where the input guard refused the click).
    middle = None
    for _ in range(16):
        time.sleep(0.25)
        again = ((run.app.read().get("projected") or {}).get("Body1") or {}).get("top_centre")
        if again is not None and again == middle:
            break
        middle = again
    ends = [(middle[0] - 50, middle[1] - 70), (middle[0] + 50, middle[1] + 70)] if middle is not None else []
    if not ends or not all(cx + 20 < x < cx + cw - 20 and cy + 20 < y < cy + ch - 60 for x, y in ends):
        run.fail(r, "line_off_canvas", f"the line's ends are not on the canvas (the face's centre at {middle}; the canvas {(cx, cy, cw, ch)})")
        return
    press("l")
    time.sleep(0.4)
    for end in ends:
        run.click_at(end)
    press("esc")
    time.sleep(0.4)
    lines = mm_lines(run)
    finish = run.toolbar().get("finish")
    if not finish:
        r.check(False, "no Finish Sketch button")
        return
    run.click_rect(finish)
    run.wait_sketch(False)
    time.sleep(0.8)
    run.park()
    shot, origin = run.view(
        r,
        "step_12_sketched",
        "Finish Sketch: the model as it stood, one sketch line across its top face; Body1 and Sketch1 in the Browser; the document name reads bracket.step*.",
        settle=0.5,
        mask_status_message=True,
    )
    with_line = canvas_count(run, shot, origin, is_sketch_blue)
    _pid, title = foreground_owner()
    r.check(len(lines) == 1 and design_of(run) == (["Sketch1"], True) and title.startswith("bracket.step*"), f"the sketch holds one line and the design is marked changed ({len(lines)} line(s), {design_of(run)}, title '{title}')")
    r.check(with_line > model_only + 30, f"the line is drawn on the model ({with_line} sketch-blue pixels sampled; {model_only} before the sketch)")
    run.canvas_keyboard()
    pyautogui.hotkey("ctrl", "s")
    if _find_dialog("Save project as", timeout=5.0) is None:
        run.fail(r, "no_save_as", "Ctrl+S did not ask for a name (before E19: a box saying the model was opened for viewing)")
        return
    time.sleep(0.6)
    pyautogui.press("enter")  # the name the dialog offers: bracket.jjcad, beside the STEP file
    deadline = time.time() + 8
    while time.time() < deadline and design_of(run) != (["Sketch1"], False):
        time.sleep(0.1)
    time.sleep(0.5)
    run.app.activate()
    run.park()
    run.view(
        r,
        "step_12_saved",
        "After Ctrl+S and Enter on the offered name: the same view; the document name reads bracket.jjcad, no star; Body1 and Sketch1 still in the Browser, "
        "its first row bracket.jjcad; the status bar says Saved bracket.jjcad.",
        settle=0.4,
    )
    _pid, title = foreground_owner()
    r.check(files_in(place, "*") == ["bracket.jjcad", "bracket.step"], f"the design was saved under the offered name beside the STEP file, and nothing else was written ({files_in(place, '*')})")
    r.check(design_of(run) == (["Sketch1"], False) and title.startswith("bracket.jjcad"), f"the design is saved and named after its file ({design_of(run)}, title '{title}')")
    source.unlink()
    if not new_document(run, r):
        return
    time.sleep(0.6)
    run.park()
    shot, origin = run.view(r, "step_12_new", "Ctrl+N: an empty design: the document name reads Untitled; no model and no line in the view; the Browser lists Bodies (0) and Sketches (0).", settle=0.4, mask_status_message=True)
    r.check(canvas_count(run, shot, origin, is_sketch_blue) < model_only + 30 and design_of(run) == ([], False), f"the view holds no sketch line and the design is empty ({design_of(run)})")
    if not open_by_dialog(run, r, saved):
        return
    run.app.wait_bodies(1, timeout=30.0)
    time.sleep(1.0)
    run.app.activate()
    run.park()
    shot, origin = run.view(
        r,
        "step_12_reopened",
        "bracket.jjcad opened with the STEP file gone: the model back, fitted in the canvas, the sketch's line across its top face; Body1 and Sketch1 in "
        "the Browser; the document name reads bracket.jjcad.",
        settle=0.5,
        mask_status_message=True,
    )
    seen, said = model_drawn(run, shot, origin)
    back = canvas_count(run, shot, origin, is_sketch_blue)
    _pid, title = foreground_owner()
    r.check(not source.exists() and seen, f"the model is drawn again, its STEP file gone ({said})")
    r.check(back > model_only + 30, f"the sketch's line is drawn again ({back} sketch-blue pixels sampled; {model_only} with the model alone)")
    r.check(design_of(run) == (["Sketch1"], False) and title.startswith("bracket.jjcad") and "Sketch1" in (run.app.read().get("browser_sketches") or {}), f"the design holds Sketch1, unchanged, under its file's name ({design_of(run)}, title '{title}')")
    r.check(design_unit(run) == "in", f"the reopened design is still in inches ({design_unit(run)})")
    r.note(
        "Item E19: an opened STEP model's bodies are the design's base bodies, saved as members of their own (base/<id>.brep, file schema 13) with their "
        "record in the history; tests/unit/sketch/test_step_design.py holds the save and the reload, the names of the faces, the migration and the units "
        "of STEP, DXF and SVG files; tests/ui/sketch/test_step_design_window.py the name Save's dialog offers and the question asked again when a design "
        "is changed while a STEP file is read (decision 394). Fusion converts an opened STEP file to its own format (backlog P61) and an inch STEP file "
        "opens in inches (decision 298); a STEP file with several bodies as one base group and a DXF's or SVG's own unit are Confirm rows U123 and U124."
    )


LARGE_TEXT = 10_000  # characters (item E28's SPEC)
LARGE_TEXT_LIMIT_S = 480.0  # the whole insert: 172 s alone on this PC
INSERT_CANCELLED = "Insert of page.svg cancelled: the design is as it was."
ZOOM_TO_LETTERS = 20  # wheel notches from the whole page in view to letters some 30 pixels high


def insert_button(run: Run) -> list[int] | None:
    """The status bar's Cancel for a running insert (``insert_tools.CANCEL_BUTTON``); None when there is none."""
    return (run.app.read().get("status_buttons") or {}).get("insert_cancel")


def step_19(run: Run) -> None:
    import subprocess

    from handson.driver import PYTHON

    r = run.begin("19", "Ctrl+N; Insert SVG; page.svg (10,000 characters); XY; OK; a wheel notch; Cancel in the status bar; the same again left to finish", STEP_TEXT[19])
    page = run.out_dir / "page.svg"
    made = subprocess.run([PYTHON, str(GLYPH_TEXT_MAKER), str(page), str(LARGE_TEXT)], capture_output=True, text=True, timeout=60)
    if made.returncode != 0 or not page.is_file():
        r.check(False, f"the step's SVG file was written ({made.stderr.strip().splitlines()[-1:] or made.returncode})")
        return
    curves = int(made.stdout.split()[-2])
    r.note(f"page.svg: {LARGE_TEXT:,} characters drawn glyph by glyph, {curves:,} curves, {page.stat().st_size / 1e6:.1f} MB")
    if not new_document(run, r):
        return

    def chosen(view: str) -> bool:
        """Insert SVG with the large text on XY, its preview up and OK clicked: the insert running in the status bar."""
        if not run.click_toolbar_button("sketch.insert_svg") or not insert_file(run, r, "Select SVG File", page):
            return False
        message = p2c5.dialog_control(run, "insert_svg_dialog", "message")
        reading = message.text if message is not None else ""
        if not pick_xy(run, r):
            return False
        if run.app.wait_for("sketch", True, timeout=120.0) is None:
            run.fail(r, "no_preview", "the large text was not read and shown within two minutes")
            return False
        time.sleep(1.0)
        if view:
            r.check(reading.startswith("Reading page.svg"), f"the dialog's message line names the file it reads (UI Automation '{reading}')")
            run.rest()
            run.view(
                r,
                view,
                "The large text read and XY picked: a page of small letters in lines, in the sketch blue, the whole of it fitted to the canvas, the manipulator (an X and "
                "a Y arrow, a ring, a scale grip) on its middle; the message line empty, the SVG File row reading page.svg.",
                settle=0.6,
            )
        return p2c5.click_widget(run, r, "insert_svg_dialog", "ok")

    def inserting() -> str:
        """The status bar's line once the insert's button is there."""
        deadline = time.time() + 20
        while time.time() < deadline and insert_button(run) is None:
            time.sleep(0.05)
        said = ""
        while time.time() < deadline and not said.startswith("Inserting page.svg: "):
            said = run.app.read().get("status_full") or ""
            time.sleep(0.05)
        return said

    if not chosen("step_19_preview"):
        return
    said = inserting()
    if insert_button(run) is None:
        run.fail(r, "no_cancel", "no Cancel button came to the status bar after OK")
        return
    run.park()
    run.view(
        r,
        "step_19_inserting",
        "OK clicked: the dialog closed, the empty design in the view; in the status bar, left, a sentence that starts 'Inserting page.svg:' and names the stage (its words "
        "change as the work goes on, so they are not compared), and beside the renderer's name a Cancel button.",
        settle=0.3,
        mask_status_message=True,
    )
    r.check(said.startswith("Inserting page.svg: ") and (said.endswith("%)") or said.endswith("(no progress figure for this stage)")), f"the status bar names the insert's stage ('{said}')")
    cx, cy, cw, ch = run.canvas()
    region = (cx + cw - CUBE_CORNER[0], cy, CUBE_CORNER[0], CUBE_CORNER[1])
    corner = pyautogui.screenshot(region=region).convert("RGB")
    cube = bbox_of(corner, is_model)
    if cube is None:
        r.check(False, "the ViewCube is in the canvas's corner")
        return
    face = (region[0] + (cube[0] + cube[2]) // 2, region[1] + cube[1] + round(0.25 * (cube[3] - cube[1])))
    pyautogui.moveTo(*face, duration=0.2)
    time.sleep(0.4)
    still = pyautogui.screenshot(region=region)
    clicked, answered = time.perf_counter(), None
    pyautogui.click()
    while time.perf_counter() - clicked < 3.0:
        if changed_pixels(still, pyautogui.screenshot(region=region)) > 200:
            answered = time.perf_counter() - clicked
            break
    running = insert_button(run) is not None
    r.check(
        answered is not None and answered < 1.0 and running,
        f"the ViewCube began to turn {'never' if answered is None else f'{answered * 1000:.0f} ms'} after a click on it, the insert "
        f"{'still running' if running else 'no longer running'} (one second allowed)",
    )
    time.sleep(1.0)
    button = insert_button(run)
    if button is None:
        run.fail(r, "insert_over", "the insert ended before Cancel could be clicked")
        return
    pyautogui.moveTo(button[0] + button[2] // 2, button[1] + button[3] // 2, duration=0.2)
    clicked, words = time.perf_counter(), ""
    pyautogui.click()
    while time.perf_counter() - clicked < 5.0 and words != INSERT_CANCELLED:
        words = run.app.read().get("status_full") or ""
        time.sleep(0.05)
    took = time.perf_counter() - clicked
    r.check(words == INSERT_CANCELLED and took < 1.5, f"the status bar says the insert was cancelled {took * 1000:.0f} ms after the click ('{words}')")
    r.check(design_of(run) == ([], False) and insert_button(run) is None, f"the design is as it was ({design_of(run)})")
    if not chosen(""):
        return
    began = time.perf_counter()
    if not inserting():
        run.fail(r, "no_insert", "the second insert did not start")
        return
    while time.perf_counter() - began < LARGE_TEXT_LIMIT_S and insert_button(run) is not None:
        time.sleep(0.5)
    took = time.perf_counter() - began
    time.sleep(1.5)
    run.park()
    run.view(
        r,
        "step_19_inserted",
        "The insert done: the page of small letters in lines, the whole of it fitted to the canvas, in the Fix green (its letters a pixel or two each, so a grain of green); "
        "Sketch1 in the Browser; no Cancel button in the status bar.",
        settle=0.6,
        mask_status_message=True,
    )
    words = run.app.read().get("status_full") or ""
    r.check(words.startswith(f"Inserted {curves} entities from page.svg."), f"the status bar gives the count ('{words}')")
    r.check(design_of(run) == (["Sketch1"], True), f"one sketch is in the design ({design_of(run)})")
    undo = run.app.state().get("undo") or {}
    r.check(undo.get("labels") == ["Insert SVG"] and not undo.get("redo_labels"), f"the insert is one undo step ({undo.get('labels')})")
    for _turn in range(4):
        run.wheel(ZOOM_TO_LETTERS // 4, at=run.canvas_point(0.5, 0.5))
    run.park()
    run.view(
        r,
        "step_19_letters",
        "The wheel turned over the middle of the page: its letters near enough to tell apart, in even rows and columns, each two closed outlines, one inside the other (some "
        "inner ones four- to six-sided, as the file draws them), in the Fix green and filled in the profile's translucent fill, the dark background between them.",
        settle=0.6,
        mask_status_message=True,
    )
    r.note(
        f"the whole insert took {took:.0f} s in its worker; tests/ui/sketch/test_insert_large.py times the window's waits while it runs. Item E28: the file is read, placed, solved, split "
        "and built by jobs (jjcad/core/sketch/read_job.py, insert_job.py) and shown by arrays made on their threads (jjcad/kernel/shown.py)."
    )


DAMAGED_SPLINE = REPO / "tests" / "data" / "fuzz" / "jjcad" / "f14f95eedfbc4bed.jjcad"
DAMAGED_WORDS = "damaged_spline.jjcad was not opened: the design in it is wrong inside. Sketch1: S1's curve is damaged: it has 5 multiplicities for its 4 knots."


def step_20(run: Run) -> None:
    r = run.begin("20", "Ctrl+N; S; box; Enter; Ctrl+O; Don't Save; the damaged design; Enter; Ctrl+Z", STEP_TEXT[20])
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
    r.check(design_of(run) == (["Box1"], True), f"the design holds Box1, unsaved, before the open ({design_of(run)})")
    damaged = run.out_dir / "damaged_spline.jjcad"
    damaged.write_bytes(DAMAGED_SPLINE.read_bytes())
    pyautogui.hotkey("ctrl", "o")
    if _find_dialog("Unsaved changes", timeout=4.0) is None:
        run.fail(r, "no_question", "Ctrl+O asked nothing, though the design has unsaved changes")
        return
    dont = run.control("unsaved_changes_dont_save", within="unsaved_changes")
    if dont is None:
        run.fail(r, "no_dont_save", "the question has no Don't Save button")
        return
    run.click_control(dont)
    if _find_dialog("Open", timeout=5.0) is None:
        run.fail(r, "no_open", "the Open dialog did not appear after Don't Save")
        return
    time.sleep(0.5)
    pyautogui.typewrite(str(damaged), interval=0.01)
    pyautogui.press("enter")
    if _find_dialog("Cannot open file", timeout=8.0) is None:
        run.fail(r, "no_refusal", "no box says that the file cannot be opened")
        return
    label = run.control("qt_msgbox_label")
    words = label.text if label is not None else ""
    run.view(
        r,
        "step_20_refused",
        "The damaged design refused: a box titled Cannot open file over the window, reading 'damaged_spline.jjcad was not opened: the design in it is wrong "
        "inside. Sketch1: S1's curve is damaged: it has 5 multiplicities for its 4 knots.' with one OK button; behind it the design as it was, the box body in the view.",
        settle=0.4,
        mask_status_message=True,
    )
    r.check(words == DAMAGED_WORDS, f"the box refuses the file in words that name the sketch and the curve ('{words}')")
    r.check(design_of(run) == (["Box1"], True), f"the open design is kept behind the box ({design_of(run)})")
    pyautogui.press("enter")
    time.sleep(0.8)
    run.park()
    run.view(
        r,
        "step_20_kept",
        "Enter: the refusal is gone and the open design is there: the box body in the view, the timeline holding Box1, the title Untitled*.",
        settle=0.5,
        mask_status_message=True,
    )
    _pid, title = foreground_owner()
    r.check(
        _find_dialog("Cannot open file", timeout=0.5) is None and design_of(run) == (["Box1"], True) and title.startswith("Untitled*"),
        f"the design and its unsaved change are as they were ({design_of(run)}, title '{title}')",
    )
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.8)
    r.check(design_of(run)[0] == [], f"its undo step is there: Ctrl+Z takes the Box back ({design_of(run)})")
    r.note(
        "Item E29 (S358 (1); Q31): a spline's knots, multiplicities, control points and fit points must fit one another (jjcad/core/sketch/splines.py, misfit), "
        "asked before anything is built from a file; tests/unit/test_damaged_designs.py opens this file and an arc of 683 million turns in a process of its own, "
        "tests/unit/sketch/test_damaged_curves.py holds each clause."
    )


SAMPLE_STEPS = {1: step_1, 3: step_3, 4: step_4, 5: step_5, 6: step_6, 7: step_7, 8: step_8, 9: step_9, 10: step_10, 11: step_11, 12: step_12, 13: step_13, 15: step_15, 16: step_16, 17: step_17, 18: step_18, 19: step_19, 20: step_20}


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
    # step 9 kills its app and launches another on its folder, so it has launches of its own; the rest share one, with
    # step 3's test add-on in the run's own plugins folder (item E12)
    launches = [({"tag": "new", "addons": (TEST_ADDON,)}, [n for n in wanted if n != 9]), (RECOVERY_LAUNCH, [n for n in wanted if n == 9])]
    try:
        for launch, numbers in launches:
            if not numbers:
                continue
            app = App([], **launch)
            run = Run(app, results)
            try:
                app.wait_ready()
                start_input(app, notes)  # the input guard on (KB B10)
                for number in numbers:
                    try:
                        SAMPLE_STEPS[number](run)
                    except pyautogui.FailSafeException:
                        raise
                    except Exception as exc:  # noqa: BLE001 - one broken step must not stop the report
                        r = run.current if run.current is not None and run.current.step == str(number) else run.begin(str(number), "", STEP_TEXT[number])
                        r.end_views()
                        r.check(False, f"the step could not be completed by the script: {exc!r} ({traceback.format_exc(limit=3).splitlines()[-3].strip()})")
                        if not guarded():  # step 9's next launch did not start: no key goes to whatever is in front
                            raise RuntimeError(f"step {number}: {exc}") from exc
                        pyautogui.press("esc")
            finally:
                run.app.close()  # step 9's is its second launch's
                unguard_input()
                notes.extend(RELAUNCH_NOTES)
                RELAUNCH_NOTES.clear()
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
