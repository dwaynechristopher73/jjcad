"""Phase 2 chunk 5 hands-on steps (docs/PHASE2-PLAN.md, chunk 5, "Hands-on
steps (p2c5, replacing the list above)", with decision 40 of 2026-10-25
folded into step 10), performed with real mouse and keyboard input and
judged from screenshot pixels and Windows OCR; the Confirm rows U19 to U22
and U35 to U70 are reported as NEEDS-HUMAN with "confirm against Fusion if
available, else accept the stated expectation". The probe
(``JJCAD_HANDSON_RECTS``) only says where things are (the dialogs' widgets,
the grips, the highlight pieces, the manipulator, the pattern check boxes,
the origin's cross); every verdict comes from the screenshots.

The app is launched without ``--sample``; step 0 makes a new document
(Ctrl+N), opens a sketch on XY and zooms in, and every later step draws its
own geometry and takes it back with Ctrl+Z at its start, so each step
starts on an empty sketch; step 12 saves whatever step 11 left and reopens
it.

Run with ``python tools/handson_check.py --chunk p2c5`` (``--steps 4,5`` for
some steps; step 0 always runs first; ``--no-countdown``). The report goes
to ``handson_out/p2c5/REPORT.md``.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import math
import re
import shutil
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import pyautogui
from PIL import Image

from handson.driver import ACCENT, OUT_ROOT, App, Result, countdown, crop, fraction_near, ocr, ocr_best, region_diff, text_matches, write_report
from handson.p2c1 import _find_dialog, blue_near, coverage, is_sketch_blue, part_mask
from handson.p2c2 import circle_coverage, is_badge_grey, is_hover, tick_state
from handson.p2c3 import answer_over_constrained, caps_lock_on
from handson.p2c4 import (
    ZOOM_NOTCHES,
    SketchRun as _P4Run,
    badge_drawn,
    count_in,
    count_near,
    dashed_coverage,
    draw_line,
    fit_check,
    is_amber_line,
    is_handle_amber,
    lines_between,
    mid,
    ocr_short,
    press,
    restore_window,
    samples_blue,
    short_match,
    typed,
    window_fits,
)

OUT_DIR = OUT_ROOT / "p2c5"
REPO = Path(__file__).resolve().parents[2]

STEPS = [
    (0, "Ctrl+N for a new document (the app launched without --sample), Create Sketch on XY, Snap to grid off (the palette box clear); zoom in 17 notches; a sketch is open (the status label reads Sketch1)."),
    (1, "Trim: two crossing lines drawn; T; hovering the piece of one line past the crossing shows it in the highlight red while the rest stays sketch blue; the click removes that piece and the rest stays, the tool still running; two more crossing lines and a press-drag stroke across both: both pieces go; Esc ends Trim (U20)."),
    (2, "Extend: a line short of another; hovering its end previews the extension in red; the click reaches the other line (sketch blue up to it); a second click reaches a third line beyond (U20); a line with nothing ahead gives a plain message."),
    (3, "Break: a circle crossed by a line; Break, click the circle: two arcs (the entity count rises by one, a note) with the circle's pixels still drawn and the message; Break on a line that crosses nothing: refused with a message (U20)."),
    (4, "Fillet two corner lines, type 5, Enter: a 5 mm arc with two tangent badges and a radius dimension reading R5, the corner trimmed, the tool still running; click the next corner's two lines: that corner rounds at 5 mm at once; Enter ends the tool (U35); Fillet on two parallel lines: refused (U19); a click on a corner vertex: refused (U19)."),
    (5, "Click a rectangle's side, press O (the loop is the chain), One Side, cursor outside, type 3, OK: a loop 3 mm out, an offset dimension reading 3, one offset badge; double-click the dimension, type 4, Enter: it moves out; delete the badge: the dimension is gone, the loop stays; a construction line offsets too (U21)."),
    (6, "Draw a vertical construction line, select two circles, Mirror, click the line, OK: mirrored circles with symmetry badges; drag an original: its mirror follows."),
    (7, "Select a circle, Rectangular Pattern, Spacing 20 and 15, 3 and 2, OK: six circles, one badge; untick one copy through the badge's dialog: five circles; Ctrl+Z twice removes the pattern; Ctrl+Y brings it back (U38); D on the seed changes every copy; D on a copy is created driven after the warning (U55)."),
    (8, "Select a circle, Circular Pattern, click the sketch origin as the centre (its cross shows on hover, P20), Full, 6, OK: six circles round the origin, the badge at the origin."),
    (9, "Select a square, Scale, click its corner, 2, OK: twice the size about that corner; the dialog's fields read Entities, Point, Scale Factor (U21)."),
    (10, "Select a rectangle, press M, Rotate, drag the ring about 30 degrees, OK: the rectangle turned, the status bar names the dropped constraints (U40); Ctrl+Z; M, Free Move, Angle 30 and X Distance 10, OK: turned and shifted, the message naming the removed constraints (decision 40, U65); Ctrl+Z; M, Translate, X Distance 10, OK: moved 10 mm, the DOF label unchanged; Ctrl+Z; M, Translate, tick Create Copy, drag the X arrow: a copy, the original in place."),
    (11, "Dimension a line, select the line, Del: the line, its dimension and its constraints are gone (U22); delete one copy of a pattern: the pattern badge goes and the other copies stay as free geometry (U36)."),
    (12, "Finish Sketch, Ctrl+S, Ctrl+N, Ctrl+O the file and edit the sketch: everything is there (the file's schema is 8, a note)."),
]
STEP_TEXT = dict(STEPS)
CONFIRM = [
    ("U20", 1, "Esc exits Trim; Extend chains on repeated clicks; Break needs crossing geometry"),
    ("U42", 1, "a trimmed or extended end is joined to the curve it stopped at by a point-on-curve coincident, drawn with its badge as any point-on-curve coincident is"),
    ("U46", 1, "an end held on a curve by a point-on-curve coincident shows that coincident's badge and keeps its hollow free-end dot"),
    ("U20", 2, "Esc exits Trim; Extend chains on repeated clicks; Break needs crossing geometry"),
    ("U43", 2, "Extend reaches a line's infinite extension (a virtual intersection), never an arc's, a circle's, an ellipse's or a spline's"),
    ("U45", 2, "Extend refuses an end joined point-to-point to anything (another curve's end, a point, a centre, the origin) and any end of a fixed curve, with a plain message; an end whose holds are only point-on-curve coincidents is extended, each of them replaced by one to the new target and named in the status bar"),
    ("U20", 3, "Esc exits Trim; Extend chains on repeated clicks; Break needs crossing geometry"),
    ("U44", 3, "a broken circle's arcs are joined end to end and each carries the circle's own constraints (Concentric, Equal, Fix), its diameter on the first, nothing added between them"),
    ("U47", 3, "Break's Shift-click set is broken by the next plain click together with the curve clicked, or by Enter, which then ends the tool"),
    ("U19", 4, "Fillet on two parallel lines is refused; a click on a corner vertex is refused"),
    ("U35", 4, "Fillet stays active; the radius carries to the next pair; Enter or Esc ends it; no titled dialog: the Radius box is on the canvas"),
    ("U48", 4, "the first radius Fillet offers is a fifth of the smaller curve, halved while it does not fit"),
    ("U49", 4, "while a fillet pair is pending, a click that is not on the radius grip does nothing; Enter makes the fillet, Esc drops it"),
    ("U50", 4, "the radius dimension's text sits just outside the arc on the line from the centre through the arc's middle"),
    ("U51", 4, "Fillet refuses a fixed curve with a plain message and changes nothing"),
    ("U21", 5, "a construction chain offsets too (first half)"),
    ("U41", 5, "the offset of an ellipse or a spline is a fit-point spline through equidistant points"),
    ("U52", 5, "an ellipse's or a spline's offset copy follows its source exactly and cannot be dragged on its own"),
    ("U53", 5, "an offset chain stops at a branch (three curve ends in one joint) and at a free end; a circle, an ellipse or a closed spline is a chain of one"),
    ("U54", 5, "the offset dimension runs between the first measurable source's middle and its copy, its text on that line; the offset badge sits midway between the chains at the chain's middle source (a quarter along a lone curve)"),
    ("U37", 6, "Mirror of a fit-point spline mirrors its fit points and handles as a spline; of a text, as a text with Flip H"),
    ("U58", 6, "an original's end lying on the mirror line gets no joint to its copy's end there; both stay hollow free ends"),
    ("U59", 6, "Mirror copies only the joints among the objects (badge-less), no other constraint or dimension: the Symmetry holds each copy whole"),
    ("U36", 7, "deleting any member of a pattern or offset group, copy or seed, removes that group's constraint and leaves the other copies as free geometry; one copy is hidden only through the pattern dialog's check boxes (U38); deleting a mirror copy removes its own symmetry constraint only"),
    ("U38", 7, "a pattern copy is suppressed by a check box drawn at the copy while the dialog is open, and the badge's double-click reopens the dialog with the values"),
    ("U55", 7, "a dimension whose references include a pattern copy's geometry is created driven, always, through the over-constraint warning; a constraint put on a copy is allowed and goes through the conflict and redundancy refusal like any other"),
    ("U56", 7, "dragging a pattern copy drags the seed and the whole pattern follows; the pattern's Distance, Quantity and angle stay as set"),
    ("U57", 7, "Symmetric counts every instance including the original in the Quantity, centred on the original, an even Quantity putting the extra copy on the positive side; Extent is the whole span, Spacing the gap between neighbours"),
    ("U60", 7, "the pattern dialogs open with Quantity 3 and Distance 10 mm in each direction, Distance Type Extent and Direction Type One Direction; the Circular Pattern with Angular Spacing Full, Quantity 3, and a Total Angle of 90 degrees once Angle or Symmetric is chosen"),
    ("U62", 7, "a negative Distance puts the copies the other way along that direction"),
    ("U63", 7, "the Rectangular Pattern badge sits beside the seed, the Circular Pattern badge at the centre point"),
    ("U60", 8, "the pattern dialogs open with Quantity 3 and Distance 10 mm in each direction, Distance Type Extent and Direction Type One Direction; the Circular Pattern with Angular Spacing Full, Quantity 3, and a Total Angle of 90 degrees once Angle or Symmetric is chosen"),
    ("U61", 8, "a seed point lying on the circular pattern's centre has each copy's point joined to it there by a badge-less point-to-point coincident in place of the distance-and-angle tie; the pattern is made, not refused"),
    ("U63", 8, "the Rectangular Pattern badge sits beside the seed, the Circular Pattern badge at the centre point"),
    ("U21", 9, "Scale's fields read Entities, Point, Scale Factor (second half)"),
    ("U39", 9, "Scale rescales the plain-number dimensions among the selection with the geometry and refuses when an expression-driven one is among them, naming it"),
    ("U64", 9, "a Fix among a scaled or moved selection is kept: the fixed entity moves with the selection and holds its new place; a Fix on an entity outside the selection belongs to the rest and follows the drop rules"),
    ("U40", 10, "Rotate names the dropped constraints in the status bar; Translate drops none"),
    ("U64", 10, "a Fix among a scaled or moved selection is kept: the fixed entity moves with the selection and holds its new place (Scale, and Move/Copy's Translate, Free Move, Rotate, Point to Point and Point to Position; a Create Copy's copy keeps the Fix)"),
    ("U65", 10, "a Free Move whose angle is not zero drops the constraints that forbid the turn and keeps those among the selection, as Rotate does, the status bar naming what was removed; a Free Move with no turn honours the constraints and slides as Translate does"),
    ("U66", 10, "Point to Point and Point to Position honour the constraints and slide as Translate does: pure moves with no turn"),
    ("U67", 10, "the Move/Copy dialog's rows by move type: Free Move Set Pivot, X Distance, Y Distance and Angle; Translate X Distance and Y Distance; Rotate Set Pivot and Angle; Point to Point Origin Point and Target Point; Point to Position Origin Point, X Position and Y Position; Move Object, Move Type and Create Copy always"),
    ("U68", 10, "the default pivot is the centre of the box round the selection's points, and the manipulator sits at the pivot's image under the move, moving with the preview"),
    ("U69", 10, "a move that moves nothing is refused in plain English and commits no empty step"),
    ("U70", 10, "Create Copy copies the constraints and plain-number dimensions whose references are all among the selection, an offset link or a pattern only when everything it names is among the selection, and never the links to the rest; an expression-driven dimension stays on the original only and is named"),
    ("U22", 11, "deleting an entity removes its constraints and dimensions (first half)"),
    ("U36", 11, "deleting any member of a pattern or offset group, copy or seed, removes that group's constraint and leaves the other copies as free geometry; one copy is hidden only through the pattern dialog's check boxes (U38); deleting a mirror copy removes its own symmetry constraint only"),
    ("U38", 11, "a pattern copy is suppressed by a check box drawn at the copy while the dialog is open, and the badge's double-click reopens the dialog with the values"),
]
CONFIRM_TEXT = "confirm against Fusion if available, else accept the stated expectation"

# the status bar messages, read from the unit tests (tests/unit/sketch/test_*.py), never guessed
MSG_TRIMMED_ONE = "Trimmed this line"
MSG_TRIMMED_TWO = "Trimmed 2 curves"
MSG_EXTENDED = "Extended this line"
MSG_NOTHING_AHEAD = "The line's extension meets no other curve, so there is nothing to extend to"
MSG_BROKE = "Broke this circle into 2 pieces"
MSG_NOWHERE_TO_BREAK = "This line crosses no other curve, so there is nowhere to break it"
MSG_PARALLEL = "Two parallel lines cannot be filleted"
MSG_CORNER = "Fillet rounds the corner between two curves: click each of the two curves, not the corner point"
MSG_FILLETED = "with a 5 mm radius"
MSG_OFFSET_LOOP = "Offset this line's chain of 4 curves by 3 mm"
MSG_OFFSET_LINE = "Offset this line by 3 mm"
MSG_MIRRORED = "Mirrored 2 objects about the mirror line"
MSG_PATTERN = "Made 5 copies of this circle"
MSG_PATTERN_DRIVEN = "measures a pattern copy"
MSG_SCALED = "Scaled 4 objects by 2 about this line"
MSG_ROTATED = "Rotated 4 objects"
MSG_FREE_MOVE = "Moved 4 objects 10 mm along X and 0 mm along Y, turned 30 degrees about the centre of the selection"
MSG_REMOVED = "removed the Horizontal constraints"
MSG_TRANSLATED = "Moved 4 objects 10 mm along X and 0 mm along Y"
MSG_COPIED = "Copied 4 objects"


# ---------------------------------------------------------------------------
# pixel predicates (theme colours from jjcad/ui/theme.py, as they land on screen)
# ---------------------------------------------------------------------------


def is_text_white(c) -> bool:
    """A dimension label's glyph pixels (SKETCH_DIMENSION_TEXT (216, 216, 216)), apart from a badge's grey (190)."""
    return min(c[:3]) >= 200


def is_trim_red(c) -> bool:
    """The trim and extend highlight (SKETCH_TRIM_HIGHLIGHT, (230, 80, 80)), drawn 3 px wide (the UI test's measure)."""
    r, g, b = c[:3]
    return r >= 170 and r > g + 70 and r > b + 70


def blue_or_red(c) -> bool:
    return is_sketch_blue(c) or is_trim_red(c)


def red_near(shot, origin, point, radius: int = 2) -> bool:
    return blue_near(shot, origin, point, radius, is_trim_red)


def confirm_rows(results: list[Result], step: int) -> None:
    for code, at_step, text in CONFIRM:
        if at_step == step:
            r = Result(f"Confirm {code}", f"after step {step}", text)
            r.human(CONFIRM_TEXT)
            results.append(r)


# ---------------------------------------------------------------------------
# the run
# ---------------------------------------------------------------------------


class SketchRun(_P4Run):
    def __init__(self, app: App, results: list[Result]) -> None:
        super().__init__(app, results)
        self.out_dir = OUT_DIR
        self.hscroll_sign = 1  # the sign of a horizontal wheel notch that reveals the toolbar row's right side (measured on the first use)

    # -- the probe (positions only) -----------------------------------------------------------------
    def modify_dialog(self) -> dict | None:
        return self.app.read().get("modify_dialog")

    def wait_dialog(self, name: str, timeout: float = 4.0) -> dict | None:
        deadline = time.time() + timeout
        while time.time() < deadline:
            dialog = self.modify_dialog()
            if dialog and dialog.get("name") == name:
                return dialog
            time.sleep(0.05)
        dialog = self.modify_dialog()
        return dialog if dialog and dialog.get("name") == name else None

    def wait_dialog_gone(self, timeout: float = 4.0) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.modify_dialog() is None:
                return True
            time.sleep(0.05)
        return self.modify_dialog() is None

    def widget(self, name: str, key: str) -> dict | None:
        dialog = self.modify_dialog()
        if not dialog or dialog.get("name") != name:
            return None
        return (dialog.get("widgets") or {}).get(f"{name[: -len('_dialog')]}_{key}")

    def grips(self) -> dict[str, list[int]]:
        return (self.sketch() or {}).get("grips") or {}

    def highlights(self) -> list[list[int]]:
        return (self.sketch() or {}).get("highlights") or []

    def manipulator(self) -> dict | None:
        return (self.sketch() or {}).get("manipulator")

    def pattern_checks(self) -> dict[str, dict]:
        return (self.sketch() or {}).get("pattern_checks") or {}

    def selection(self) -> list[str]:
        return list((self.sketch() or {}).get("selection") or [])

    def visible_button(self, command_id: str) -> list[int] | None:
        return (self.toolbar().get("visible") or {}).get(command_id)

    # -- readings ----------------------------------------------------------------------------------------
    def status_check(self, r: Result, shot, origin, expected: str, what: str, threshold: float = 0.6) -> tuple[bool, str]:
        reading = self.ocr_status(shot, origin, expected)
        ok = text_matches(reading, expected, threshold)
        r.check(ok, f"{what} (status OCR '{reading[:110]}')")
        return ok, reading

    def status_note(self, r: Result, shot, origin, expected: str, what: str, threshold: float = 0.6) -> bool:
        """A long message the 1366 px status bar shortens (KB B15): a note and a NEEDS-HUMAN line unless the OCR reads it."""
        reading = self.ocr_status(shot, origin, expected)
        ok = text_matches(reading, expected, threshold)
        if ok:
            r.check(True, f"{what} (status OCR '{reading[:110]}')")
        else:
            r.note(f"status OCR '{reading[:110]}'")
            r.human(f"{what}: the status bar shortens a long message at the window's width, so the OCR could not read that part; the whole text is the label's tooltip, see the screenshot")
        return ok

    def tool_lit(self, shot, origin, command_id: str) -> bool | None:
        """Is the button drawn in the accent (its tool running)? None when the button is not wholly in view."""
        full, visible = self.button(command_id), self.visible_button(command_id)
        if not full or not visible or visible[2] < full[2] - 2:
            return None
        return fraction_near(crop(shot, origin, visible).convert("RGB"), ACCENT, 30) > 0.15

    def circle_at(self, shot, origin, centre_mm, radius_mm: float, neighbourhood: int = 2) -> float:
        return circle_coverage(shot, origin, self.at(*centre_mm), radius_mm * self.px_per_mm(), neighbourhood)


# ---------------------------------------------------------------------------
# helpers: the toolbar, the dialogs, drawing
# ---------------------------------------------------------------------------


def hwheel(delta: int) -> None:
    """A real horizontal wheel tilt (WM_MOUSEHWHEEL) at the pointer, one notch 120: pyautogui's ``hscroll`` sends a
    vertical wheel on Windows (its ``_hscroll`` calls ``_scroll``, read in .venv), so the tilt goes through ``mouse_event``
    itself, the same call pyautogui makes for the vertical wheel."""
    ctypes.windll.user32.mouse_event(0x01000, 0, 0, int(delta), 0)  # MOUSEEVENTF_HWHEEL
    time.sleep(0.05)


def show_button(run: SketchRun, r: Result, command_id: str) -> list[int] | None:
    """The button's on-screen rectangle, the Sketch tab's row scrolled with the horizontal wheel over it when the
    button is clipped (KB B6: the row scrolls on a small screen; the probe gives the clipped part as None)."""
    for _attempt in range(40):
        toolbar = run.toolbar()
        full = (toolbar.get("buttons") or {}).get(command_id)
        visible = (toolbar.get("visible") or {}).get(command_id)
        if full is None:
            r.check(False, f"{command_id} is not on the Sketch tab's row (the probe lists no button)")
            return None
        if visible is not None and visible[2] >= full[2] - 2:
            return visible
        anchors = [v for v in (toolbar.get("visible") or {}).values() if v and v[2] >= 24]
        if not anchors:
            r.check(False, "no toolbar button is in view to put the wheel over")
            return None
        anchor = anchors[len(anchors) // 2]
        ax, ay = anchor[0] + anchor[2] // 2, anchor[1] + anchor[3] // 2
        want_right = full[0] + full[2] / 2 > ax
        before = full[0]
        # the horizontal wheel tilt over the row: 60 px a notch (measured offscreen on the app's PanelRow: a vertical wheel
        # moves a horizontal-only scroll area not at all, a tilt notch moves it three single steps of 20 px)
        pyautogui.moveTo(ax, ay, duration=0.15)
        hwheel(run.hscroll_sign * 120 * (1 if want_right else -1))
        time.sleep(0.35)
        after = ((run.toolbar().get("buttons") or {}).get(command_id) or full)[0]
        if after == before:
            bar = toolbar.get("scroll_bar")
            if bar:  # a real click near the bar's end pages the row a viewport's width that way (the UI tests' way, run 152)
                r.note(f"the horizontal wheel tilt did not move the toolbar row; a click on its scroll bar is tried (bar {bar})")
                pyautogui.moveTo(bar[0] + bar[2] - 3 if want_right else bar[0] + 3, bar[1] + bar[3] // 2, duration=0.15)
                pyautogui.click()
                time.sleep(0.35)
                after = ((run.toolbar().get("buttons") or {}).get(command_id) or full)[0]
            if after == before:
                r.check(False, f"the toolbar row could not be scrolled to show {command_id} (neither the horizontal wheel tilt nor a click on its scroll bar moved it)")
                return None
        elif (after > before) == want_right:  # the tilt went the wrong way: the other sign from now on
            run.hscroll_sign = -run.hscroll_sign
    r.check(False, f"{command_id} could not be scrolled wholly into view")
    return None


def click_button(run: SketchRun, r: Result, command_id: str, tool: str) -> bool:
    rect = show_button(run, r, command_id)
    if rect is None:
        return False
    run.click_rect(rect)
    ok = run.wait_tool(tool)
    if not ok:
        r.check(False, f"the {command_id} button did not start its tool (probe tool '{run.tool()}')")
    return ok


def widget_rect(run: SketchRun, r: Result, name: str, key: str, what: str = "") -> list[int] | None:
    """A modify dialog widget's rectangle in view in the Command panel. A widget the panel shows only after scrolling is
    scrolled to with the wheel over the panel, as a user would, and that is a FAIL of the step (the p2c4 verdict rule)."""
    widget = run.widget(name, key)
    if widget is None:
        r.check(False, f"the {name} has no widget {name[: -len('_dialog')]}_{key} on screen (the probe lists none)")
        return None
    rect = widget.get("rect")
    if rect is not None:
        return rect
    r.check(False, f"the dialog had to be scrolled: {what or key} is out of view in the Command panel")
    dock = (run.app.read().get("docks") or {}).get("command_dialogs")
    if not dock:
        return None
    pyautogui.moveTo(dock[0] + 24, dock[1] + dock[3] // 2, duration=0.2)
    for notches in (-1,) * 12 + (1,) * 24:
        pyautogui.scroll(notches * 120)
        time.sleep(0.25)
        widget = run.widget(name, key) or {}
        if widget.get("rect") is not None:
            return widget["rect"]
    return None


def dialog_in_view(run: SketchRun, r: Result, name: str, keys: tuple[str, ...]) -> bool:
    """Every widget the step uses, and OK, lies in view without scrolling (else a FAIL of the step)."""
    out = []
    for key in (*keys, "ok"):
        widget = run.widget(name, key)
        out.append((key, widget is not None and widget.get("rect") is not None))
    missing = [k for k, ok in out if not ok]
    r.check(not missing, f"the {name.replace('_', ' ')} shows its rows and OK in the Command panel without scrolling" + (f" (out of view: {missing})" if missing else ""))
    return not missing


def click_widget(run: SketchRun, r: Result, name: str, key: str, dx: int | None = None) -> bool:
    rect = widget_rect(run, r, name, key)
    if rect is None:
        return False
    x = rect[0] + (dx if dx is not None else rect[2] // 2)
    pyautogui.moveTo(x, rect[1] + rect[3] // 2, duration=0.2)
    pyautogui.click()
    time.sleep(0.3)
    return True


def type_field(run: SketchRun, r: Result, name: str, key: str, text: str) -> bool:
    """Click a dialog field, select its text, type the value."""
    rect = widget_rect(run, r, name, key)
    if rect is None:
        return False
    pyautogui.moveTo(rect[0] + min(12, rect[2] // 2), rect[1] + rect[3] // 2, duration=0.2)
    pyautogui.click()
    time.sleep(0.2)
    pyautogui.hotkey("ctrl", "a")
    time.sleep(0.1)
    typed(text)
    return True


def pick_combo(run: SketchRun, r: Result, name: str, key: str, downs: int, label: str) -> bool:
    """A dialog list: a real click opens it, the arrow keys move, Return picks (KB B17); the entry read back by OCR."""
    rect = widget_rect(run, r, name, key)
    if rect is None:
        return False
    run.click_rect(rect)
    time.sleep(0.4)
    press("down", downs)
    press("enter")
    time.sleep(0.4)
    rect = (run.widget(name, key) or {}).get("rect") or rect
    shot, origin = run.app.screenshot()
    reading = ocr_best(crop(shot, origin, rect, pad=2), label, scales=(2, 3, 4), threshold=0.7)
    ok = text_matches(reading, label, 0.7)
    r.check(ok, f"the {key.replace('_', ' ')} list reads {label} (OCR '{reading}')")
    return ok


def combo_reads(run: SketchRun, r: Result, shot, origin, name: str, key: str, label: str) -> bool:
    rect = (run.widget(name, key) or {}).get("rect")
    if rect is None:
        r.check(False, f"the {key} list is not in view")
        return False
    reading = ocr_best(crop(shot, origin, rect, pad=2), label, scales=(2, 3, 4), threshold=0.7)
    ok = text_matches(reading, label, 0.7)
    r.check(ok, f"the {key.replace('_', ' ')} list reads {label} (OCR '{reading}')")
    return ok


def ok_dialog(run: SketchRun, r: Result, name: str) -> bool:
    if not click_widget(run, r, name, "ok"):
        return False
    gone = run.wait_dialog_gone()
    time.sleep(0.4)
    return gone


def draw_rect(run: SketchRun, a_mm, b_mm) -> list[str]:
    before = set(run.entity_ids("line"))
    press("r")
    run.wait_tool("rectangle")
    run.click_mm(*a_mm)
    run.click_mm(*b_mm)
    press("esc")
    time.sleep(0.3)
    return run.new_ids(before, "line")


def draw_circle(run: SketchRun, centre_mm, radius_mm: float) -> str | None:
    before = set(run.entity_ids("circle"))
    press("c")
    run.wait_tool("circle")
    run.click_mm(*centre_mm)
    run.click_mm(centre_mm[0] + radius_mm, centre_mm[1])
    press("esc")
    time.sleep(0.3)
    new = run.new_ids(before, "circle")
    return new[0] if new else None


def side_mids(x: float, y: float, w: float, h: float) -> list[tuple[float, float]]:
    """The midpoints of a rectangle's four sides, 2.5 mm off the grid lines (KB B6)."""
    return [(x + w / 2 + 2.5, y), (x + w, y + h / 2 + 2.5), (x + w / 2 + 2.5, y + h), (x, y + h / 2 + 2.5)]


def make_construction(run: SketchRun, point_mm) -> None:
    """Select the curve under the point and press X (Normal / Construction), then Esc."""
    run.click_mm(*point_mm)
    time.sleep(0.2)
    press("x")
    time.sleep(0.4)
    press("esc")
    time.sleep(0.2)


def line_coverage(run: SketchRun, shot, origin, eid: str, predicate=is_sketch_blue) -> float:
    info = run.entity(eid)
    if not info or info.get("type") != "line":
        return 0.0
    return coverage(shot, origin, info["points"]["start"], info["points"]["end"], predicate=predicate)


def badges_referring(run: SketchRun, eid: str) -> list[list[int]]:
    """The badge rectangles of every constraint that names the entity (or one of its points)."""
    rects = run.badge_rects()
    out = []
    for cid, refs in run.constraints().items():
        if any(ref == eid or ref.startswith(eid + ".") for ref in refs):
            out.extend(rects.get(cid, []))
    return out


def over_constraint_answer(run: SketchRun, r: Result, name: str) -> bool:
    """The over-constraint warning (chunk 3; decision 18 for a pattern copy): answered with Create driven when it shows."""
    if _find_dialog("Over-constrained dimension", timeout=3.0) is None:
        r.note("no over-constraint warning appeared (a note)")
        return False
    return answer_over_constrained(run, r, name, "Create")


def place_dimension(run: SketchRun, r: Result, pick_mm, place_mm, value: str | None, name: str = "") -> str | None:
    """D, a click on the entity, a click where the text goes, the value typed (or Enter for the measured one), Esc."""
    dims0 = set(run.dimensions())
    press("d")
    run.wait_tool("dimension")
    run.click_mm(*pick_mm)
    place = run.at(*place_mm)
    pyautogui.moveTo(*place, duration=0.3)
    run.click_at(place)
    if name and _find_dialog("Over-constrained dimension", timeout=1.5) is not None:
        answer_over_constrained(run, r, name, "Create")
    box = run.wait_box("dimension:", timeout=3.0)
    if box is not None:
        if value:
            typed(value)
        press("enter")
        time.sleep(0.5)
    press("esc")
    time.sleep(0.3)
    new = [d for d in run.dimensions() if d not in dims0]
    return new[0] if new else None


# ---------------------------------------------------------------------------
# steps
# ---------------------------------------------------------------------------


def step_0(run: SketchRun) -> None:
    r = run.begin("0", "Ctrl+N; Create Sketch on XY; zoom in", STEP_TEXT[0])
    pyautogui.hotkey("ctrl", "n")
    time.sleep(1.0)
    prompt = _find_dialog("Unsaved changes", timeout=1.0)
    if prompt is not None:  # nothing was changed since the launch, so there should be none
        r.note("an unsaved-changes prompt appeared after Ctrl+N; answered with the keyboard (Don't Save is not expected here)")
        press("esc")
    shot0, origin0, path0 = run.shot("step_00_new_document", settle=0.8)
    r.screenshots.append(path0)
    cx, cy, cw, ch = run.canvas()
    mask = part_mask(crop(shot0, origin0, [cx, cy, cw - 230, ch - 70]))  # the canvas less the ViewCube's column and the navigation bar's strip
    r.check(int(mask.sum()) < 50, f"a new document: no body on the canvas ({int(mask.sum())} part-grey pixels outside the ViewCube and the navigation bar)")
    title = ocr(crop(shot0, origin0, [run.app.read()["window_frame"][0], run.app.read()["window_frame"][1], 400, 30]))
    r.note(f"title bar OCR '{title}'")
    run.click_rect(run.button("sketch.create"))
    planes = run.app.wait_for("origin_planes", True, timeout=4.0) or {}
    run.click_at(planes["XY"])
    run.wait_sketch(True)
    time.sleep(0.8)
    run.base_undo = run.undo_count()  # an empty sketch: every later step goes back to this many undo steps
    centre = run.canvas_point(0.5, 0.5)
    for _ in range(ZOOM_NOTCHES):
        pyautogui.moveTo(*centre)
        pyautogui.scroll(120)
        time.sleep(0.12)
    time.sleep(0.8)
    ppm = run.px_per_mm()
    r.note(f"zoomed in {ZOOM_NOTCHES} notches at the canvas centre: {ppm:.2f} px per mm (probe)")
    run.park()
    shot1, origin1, path1 = run.shot("step_00_sketch", settle=0.6)
    r.screenshots.append(path1)
    box = ((run.palette() or {}).get("boxes") or {}).get("snap_grid")
    r.check(box is not None and tick_state(shot1, origin1, box) == "clear", f"Snap to grid is off: its palette box is drawn clear ({tick_state(shot1, origin1, box) if box else 'not on screen'})")
    label = run.label_text(shot1, origin1)
    r.check(text_matches(label, "Sketch1", 0.7), f"a sketch is open (status label OCR '{label}')")
    o = run.at(0, 0)
    axes = count_near(shot1, origin1, o, 3, lambda c: abs(c[0] - 104) <= 12 and abs(c[1] - 104) <= 12 and abs(c[2] - 104) <= 12)
    r.check(axes >= 10, f"the axes cross at the origin on screen ({axes} axis-grey pixels within 3 px of it)")
    r.note(f"the Sketch tab's row: {sum(1 for v in (run.toolbar().get('visible') or {}).values() if v)} of {len(run.toolbar().get('buttons') or {})} buttons in view on this screen (probe, a note)")


def step_1(run: SketchRun) -> None:
    r = run.begin("1", "L: a long line crossed by two; T; hover the middle piece; click; two lines crossed by one; press-drag across both; Esc", STEP_TEXT[1])
    run.clear_to(run.base_undo)
    draw_line(run, [(-40.0, 2.5), (40.0, 2.5)])
    draw_line(run, [(2.5, -17.5), (2.5, 22.5)])
    draw_line(run, [(22.5, -17.5), (22.5, 22.5)])
    run.key_tool("t", "trim")
    r.note(f"T started '{run.tool()}' (probe, a note)")
    hover = run.at(12.5, 2.5)
    pyautogui.moveTo(hover[0], hover[1] + 25, duration=0.2)
    pyautogui.moveTo(*hover, duration=0.2)
    shot0, origin0, path0 = run.shot("step_01_highlight", settle=0.6)
    r.screenshots.append(path0)
    highlights = run.highlights()
    r.note(f"the probe lists {len(highlights)} highlight piece(s): {highlights} (where to look)")
    red_on = [red_near(shot0, origin0, run.at(x, 2.5), 2) for x in (7.5, 17.5)]
    red_off = [red_near(shot0, origin0, run.at(x, 2.5), 2) for x in (-20.0, 32.5)]
    blue_rest = [blue_near(shot0, origin0, run.at(x, 2.5), 2) for x in (-20.0, 32.5)]
    r.check(all(red_on) and not any(red_off), f"the piece between the crossings is drawn in the highlight red ({red_on}), the rest of the line not ({red_off})")
    r.check(all(blue_rest), f"the rest of the line stays sketch blue ({blue_rest})")
    in_box = count_in(shot0, origin0, highlights[0], is_trim_red) if highlights else 0
    r.check(len(highlights) == 1 and in_box >= 10, f"one highlight piece, red pixels filling the probe's rectangle for it ({in_box})")
    run.click_at(hover)
    run.park()
    shot1, origin1, path1 = run.shot("step_01_trimmed", settle=0.6)
    r.screenshots.append(path1)
    gone = [blue_near(shot1, origin1, run.at(x, 2.5), 1, blue_or_red) for x in (7.5, 12.5, 17.5)]
    kept = [blue_near(shot1, origin1, run.at(x, 2.5), 2) for x in (-20.0, -7.5, 32.5)]
    r.check(not any(gone), f"the clicked piece is gone (sketch blue or red there: {gone})")
    r.check(all(kept), f"the rest of the line stays ({kept})")
    run.status_check(r, shot1, origin1, MSG_TRIMMED_ONE, "the status bar reads the trim", 0.7)
    lit = run.tool_lit(shot1, origin1, "sketch.trim")
    r.check(lit is not False and run.tool() == "trim", f"Trim still runs after the click (the Trim button lit: {lit}; probe tool '{run.tool()}')")
    # the stroke: two level lines crossed by one, a press-drag up across both right-hand pieces (left of the navigation
    # bar and above the canvas's bottom edge: the first run drew this geometry 57 to 67 mm below the origin, off the canvas)
    draw_line(run, [(-80.0, -27.5), (-30.0, -27.5)])
    draw_line(run, [(-80.0, -45.0), (-30.0, -45.0)])
    draw_line(run, [(-60.0, -55.0), (-60.0, -17.5)])
    run.key_tool("t", "trim")
    run.drag(run.at(-45.0, -52.0), run.at(-45.0, -20.0), steps=6)
    time.sleep(0.5)
    run.park()
    shot2, origin2, path2 = run.shot("step_01_stroke", settle=0.6)
    r.screenshots.append(path2)
    gone2 = [blue_near(shot2, origin2, run.at(-40.0, y), 1, blue_or_red) for y in (-27.5, -45.0)]
    kept2 = [blue_near(shot2, origin2, run.at(-70.0, y), 2) for y in (-27.5, -45.0)]
    r.check(not any(gone2), f"the stroke removed both right-hand pieces (blue or red at x = -40: {gone2})")
    r.check(all(kept2), f"the left-hand pieces stay ({kept2})")
    run.status_check(r, shot2, origin2, MSG_TRIMMED_TWO, "the status bar reads the stroke's trim", 0.7)
    press("esc")
    time.sleep(0.4)
    shot3, origin3, path3 = run.shot("step_01_esc", settle=0.4)
    r.screenshots.append(path3)
    lit = run.tool_lit(shot3, origin3, "sketch.trim")
    r.check(lit is not True and run.tool() == "", f"Esc ends Trim (U20; the Trim button lit: {lit}; probe tool '{run.tool()}')")
    confirm_rows(run.results, 1)


def step_2(run: SketchRun) -> None:
    r = run.begin("2", "L two lines; Extend: hover the parallel line's end, click (nothing ahead); L two crossing lines; Extend: hover the short line's end, click, click again", STEP_TEXT[2])
    run.clear_to(run.base_undo)
    a, b = draw_line(run, [(-40.0, 2.5), (-10.0, 2.5)])
    short = lines_between(run, a, b)
    draw_line(run, [(-40.0, -22.5), (-10.0, -22.5)])  # parallel to the first: its extension meets nothing
    if not click_button(run, r, "sketch.extend", "extend"):
        return
    near = run.at(-14.0, -22.5)
    pyautogui.moveTo(near[0], near[1] + 25, duration=0.2)
    pyautogui.moveTo(*near, duration=0.2)
    shot0, origin0, path0 = run.shot("step_02_nothing_ahead_hover", settle=0.6)
    r.screenshots.append(path0)
    ahead = [red_near(shot0, origin0, run.at(x, -22.5), 2) for x in (-5.0, 10.0)]
    r.check(not any(ahead) and not run.highlights(), f"a line with nothing ahead previews no extension (red beyond its end: {ahead}; the probe lists {len(run.highlights())} highlight pieces)")
    run.click_at(near)
    shot1, origin1, path1 = run.shot("step_02_nothing_ahead", settle=0.6)
    r.screenshots.append(path1)
    run.status_check(r, shot1, origin1, MSG_NOTHING_AHEAD, "the status bar reads the plain message", 0.6)
    r.check(not blue_near(shot1, origin1, run.at(-5.0, -22.5), 2), "and the line did not grow")
    # two lines across the first line's way
    draw_line(run, [(20.0, -17.5), (20.0, 22.5)])
    draw_line(run, [(45.0, -17.5), (45.0, 22.5)])
    if not click_button(run, r, "sketch.extend", "extend"):
        return
    near = run.at(-14.0, 2.5)
    pyautogui.moveTo(near[0], near[1] + 25, duration=0.2)
    pyautogui.moveTo(*near, duration=0.2)
    shot2, origin2, path2 = run.shot("step_02_preview", settle=0.6)
    r.screenshots.append(path2)
    highlights = run.highlights()
    r.note(f"the probe lists {len(highlights)} highlight piece(s): {highlights} (where to look)")
    red = [red_near(shot2, origin2, run.at(x, 2.5), 2) for x in (-2.5, 5.0, 12.5)]
    stop = blue_near(shot2, origin2, run.at(27.5, 2.5), 1, blue_or_red)
    r.check(all(red) and not stop, f"the extension previews in red up to the crossing ({red}) and stops there (drawn past it: {stop})")
    run.click_at(near)
    run.park()
    shot3, origin3, path3 = run.shot("step_02_extended", settle=0.6)
    r.screenshots.append(path3)
    reach = coverage(shot3, origin3, run.at(-10.0, 2.5), run.at(20.0, 2.5))
    r.check(reach >= 0.9 and not blue_near(shot3, origin3, run.at(27.5, 2.5), 1), f"the click lengthened the line to the second line (sketch blue along the extension {reach:.2f}, nothing past it)")
    run.status_check(r, shot3, origin3, MSG_EXTENDED, "the status bar reads the extension", 0.7)
    if short:
        e = run.entity(short)["points"]["end"]
        r.note(f"the line's end now at {tuple(e)}, the second line at {run.at(20.0, 2.5)} (probe positions)")
    again = run.at(16.0, 2.5)
    pyautogui.moveTo(again[0], again[1] + 25, duration=0.2)
    pyautogui.moveTo(*again, duration=0.2)
    shot4, origin4, path4 = run.shot("step_02_second_preview", settle=0.6)
    r.screenshots.append(path4)
    red2 = [red_near(shot4, origin4, run.at(x, 2.5), 2) for x in (27.5, 37.5)]
    r.check(all(red2), f"hovered again, the extension to the third line previews ({red2})")
    run.click_at(again)
    run.park()
    shot5, origin5, path5 = run.shot("step_02_chained", settle=0.6)
    r.screenshots.append(path5)
    reach2 = coverage(shot5, origin5, run.at(20.0, 2.5), run.at(45.0, 2.5))
    r.check(reach2 >= 0.9 and not blue_near(shot5, origin5, run.at(52.5, 2.5), 1), f"a second click reaches the third line (U20; sketch blue along it {reach2:.2f}, nothing past it)")
    run.status_check(r, shot5, origin5, MSG_EXTENDED, "the status bar reads the second extension", 0.7)
    run.status_note(r, shot5, origin5, "replaced the Coincident constraint", "and names the point-on-curve coincident it replaced (decision 11, U45)")
    press("esc")
    confirm_rows(run.results, 2)


def step_3(run: SketchRun) -> None:
    r = run.begin("3", "C a circle, L a line across it; Break: hover the circle, click; L a line that crosses nothing; Break: click it", STEP_TEXT[3])
    run.clear_to(run.base_undo)
    centre, radius = (2.5, 2.5), 15.0
    draw_circle(run, centre, radius)
    draw_line(run, [(-27.5, 2.5), (32.5, 2.5)])
    draw_line(run, [(-60.0, -40.0), (-30.0, -40.0)])  # crosses nothing
    if not click_button(run, r, "sketch.break", "break"):
        return
    count0 = len(run.entities())
    top = run.at(2.5, 17.5)
    pyautogui.moveTo(top[0], top[1] - 25, duration=0.2)
    pyautogui.moveTo(*top, duration=0.2)
    shot0, origin0, path0 = run.shot("step_03_hover", settle=0.6)
    r.screenshots.append(path0)
    markers = [count_near(shot0, origin0, run.at(x, 2.5), 7) for x in (-12.5, 17.5)]
    r.check(all(m >= 6 for m in markers), f"hovered, the circle shows its split points where the line crosses it ({markers} blue-cyan marker pixels within 7 px of each crossing)")
    run.click_at(top)
    run.park()
    shot1, origin1, path1 = run.shot("step_03_broken", settle=0.6)
    r.screenshots.append(path1)
    count1 = len(run.entities())
    r.note(f"entities before the break {count0}, after {count1}; arcs now {run.entity_ids('arc')} (probe, a note)")
    r.check(count1 == count0 + 1, f"the entity count rose by one: the circle is two arcs ({count0} to {count1}, probe)")
    cov = run.circle_at(shot1, origin1, centre, radius, 2)
    r.check(cov >= 0.85, f"the circle's pixels are all still drawn ({cov:.2f} of 48 points round it)")
    run.status_check(r, shot1, origin1, MSG_BROKE, "the status bar reads the break", 0.7)
    lone = run.at(-45.0, -40.0)
    pyautogui.moveTo(lone[0], lone[1] + 25, duration=0.2)
    pyautogui.moveTo(*lone, duration=0.2)
    time.sleep(0.3)
    run.click_at(lone)
    shot2, origin2, path2 = run.shot("step_03_refused", settle=0.6)
    r.screenshots.append(path2)
    run.status_check(r, shot2, origin2, MSG_NOWHERE_TO_BREAK, "Break on a line that crosses nothing is refused with the message", 0.6)
    r.check(len(run.entities()) == count1 and coverage(shot2, origin2, run.at(-60.0, -40.0), run.at(-30.0, -40.0)) >= 0.9, "and nothing changed (the line still drawn whole, the entity count the same)")
    press("esc")
    confirm_rows(run.results, 3)


def arc_drawn(run: SketchRun, shot, origin, centre_mm, radius_mm: float, angles) -> list[bool]:
    return [blue_near(shot, origin, run.at(centre_mm[0] + radius_mm * math.cos(math.radians(a)), centre_mm[1] + radius_mm * math.sin(math.radians(a))), 1) for a in angles]


def step_4(run: SketchRun) -> None:
    r = run.begin("4", "R a 60 x 30 rectangle; Fillet: bottom line, right line, 5, Enter; right line, top line; Enter; Fillet: bottom line, top line; Fillet: a corner point", STEP_TEXT[4])
    run.clear_to(run.base_undo)
    draw_rect(run, (-30.0, -12.5), (30.0, 17.5))
    if not click_button(run, r, "sketch.fillet", "fillet"):
        return
    run.click_mm(15.0, -12.5)  # the bottom line
    run.click_mm(30.0, 2.5)  # the right line: the fillet waits with the Radius box open
    box = run.wait_box("tool:radius")
    pyautogui.moveTo(*run.at(-45.0, 30.0), duration=0.3)
    shot0, origin0, path0 = run.shot("step_04_pending", settle=0.6)
    r.screenshots.append(path0)
    r.check(box is not None, f"a Radius box opens on the canvas with the pair pending (probe purpose '{(box or {}).get('purpose')}', caption '{(box or {}).get('caption_text')}'; U35: no titled dialog)")
    grip = run.grips().get("radius")
    amber = count_in(shot0, origin0, grip, is_handle_amber) if grip else 0
    r.check(grip is not None and amber >= 6, f"the radius grip is drawn on the pending arc ({amber} amber pixels in its box)")
    typed("5")
    press("enter")
    time.sleep(0.6)
    run.park()
    shot1, origin1, path1 = run.shot("step_04_first_fillet", settle=0.6)
    r.screenshots.append(path1)
    arc1 = arc_drawn(run, shot1, origin1, (25.0, -7.5), 5.0, (-80, -65, -25, -10))
    r.check(all(arc1), f"a 5 mm arc is drawn at the bottom right corner ({arc1})")
    r.check(not blue_near(shot1, origin1, run.at(30.0, -12.5), 1), "the corner itself is gone")
    tangents = run.badges_of("tangent")
    ok, counts = badge_drawn(shot1, origin1, [rect for rects in tangents.values() for rect in rects])
    r.check(len(tangents) == 2 and ok, f"two tangent badges are drawn ({len(tangents)} tangents; badge-grey pixels {counts})")
    dims = list(run.dimensions())
    if dims:
        run.reads(r, shot1, origin1, dims[-1], "R5", "the radius dimension reads R5")
    else:
        r.check(False, "no radius dimension came with the fillet")
    run.status_check(r, shot1, origin1, MSG_FILLETED, "the status bar names the fillet and its 5 mm radius", 0.6)
    lit = run.tool_lit(shot1, origin1, "sketch.fillet")
    r.check(lit is not False and run.tool() == "fillet", f"the tool still runs (U35; the Fillet button lit: {lit}; probe tool '{run.tool()}')")
    run.click_mm(30.0, 7.5)  # the right line again, near the top corner
    run.click_mm(15.0, 17.5)  # the top line: filleted at once with the carried 5 mm
    time.sleep(0.6)
    run.park()
    shot2, origin2, path2 = run.shot("step_04_second_fillet", settle=0.6)
    r.screenshots.append(path2)
    arc2 = arc_drawn(run, shot2, origin2, (25.0, 12.5), 5.0, (10, 25, 65, 80))
    r.check(all(arc2) and not blue_near(shot2, origin2, run.at(30.0, 17.5), 1), f"the next corner rounds at 5 mm at once, no box ({arc2}; the corner gone)")
    r.check(run.value_box("tool:radius") is None, "no Radius box waited for the second pair (probe, where a box would be)")
    dims2 = list(run.dimensions())
    r.note(f"dimensions now {dims2}, the app draws {[run.dimension_label(d) for d in dims2]} (a note)")
    press("enter")
    time.sleep(0.5)
    shot3, origin3, path3 = run.shot("step_04_enter_ends", settle=0.4)
    r.screenshots.append(path3)
    lit = run.tool_lit(shot3, origin3, "sketch.fillet")
    r.check(lit is not True and run.tool() == "", f"Enter with nothing pending ends the tool (U35; the Fillet button lit: {lit}; probe tool '{run.tool()}')")
    # parallel lines: refused
    if not click_button(run, r, "sketch.fillet", "fillet"):
        return
    entities = len(run.entities())
    run.click_mm(-15.0, -12.5)  # the bottom line
    run.click_mm(-15.0, 17.5)  # the top line, parallel to it
    shot4, origin4, path4 = run.shot("step_04_parallel", settle=0.6)
    r.screenshots.append(path4)
    run.status_check(r, shot4, origin4, MSG_PARALLEL, "Fillet on two parallel lines is refused (U19)", 0.6)
    r.check(len(run.entities()) == entities and run.value_box("tool:radius") is None, "nothing was made and no Radius box opened")
    press("esc")
    time.sleep(0.3)
    # a corner vertex: refused
    if not click_button(run, r, "sketch.fillet", "fillet"):
        return
    run.click_mm(-30.0, -12.5)  # the bottom left corner point
    shot5, origin5, path5 = run.shot("step_04_corner", settle=0.6)
    r.screenshots.append(path5)
    run.status_check(r, shot5, origin5, "Fillet rounds the corner between two curves", "a click on a corner vertex is refused (U19)", 0.6)
    r.note(f"the full message is '{MSG_CORNER}' (from the unit test; the status bar may shorten it)")
    r.check(len(run.entities()) == entities, "nothing was made")
    press("esc")
    confirm_rows(run.results, 4)


def step_5(run: SketchRun) -> None:
    r = run.begin("5", "R a rectangle; click a side; O; cursor outside; 3 in Offset position; OK; double-click the dimension, 4, Enter; click the badge, Del; L a line, X; click it, O, 3, OK", STEP_TEXT[5])
    run.clear_to(run.base_undo)
    draw_rect(run, (-30.0, -12.5), (30.0, 17.5))
    corners = ((-30.0, -12.5), (30.0, -12.5), (30.0, 17.5), (-30.0, 17.5))
    run.click_mm(2.5, -12.5)  # the bottom side
    time.sleep(0.3)
    run.key_tool("o", "offset")
    dialog = run.wait_dialog("offset_dialog")
    if dialog is None:
        r.check(False, "the Offset dialog did not open in the Command panel")
        return
    time.sleep(0.5)
    restore_window(run, r, "step 5, the Offset dialog open")
    outside = run.at(2.5, -30.0)
    pyautogui.moveTo(*outside, duration=0.3)
    time.sleep(0.4)
    shot0, origin0, path0 = run.shot("step_05_dialog", settle=0.4)
    r.screenshots.append(path0)
    dialog_in_view(run, r, "offset_dialog", ("curves", "distance", "direction", "flip"))
    combo_reads(run, r, shot0, origin0, "offset_dialog", "direction", "One Side")
    curves = run.widget("offset_dialog", "curves") or {}
    reading = ocr_best(crop(shot0, origin0, curves["rect"], pad=2), "4 curves", scales=(2, 3, 4), threshold=0.6) if curves.get("rect") else ""
    r.check(text_matches(reading, "4 curves", 0.6), f"Sketch curves reads the whole loop, 4 curves (OCR '{reading}'; the probe text '{curves.get('text')}')")
    preview = [blue_near(shot0, origin0, run.at(x, y), 3, lambda c: max(c[:3]) >= 90 and not is_sketch_blue(c)) for x, y in ((2.5, -30.0),)]
    r.note(f"a preview under the cursor outside the rectangle (bright, not sketch blue, within 3 px: {preview}; a note)")
    grip = run.grips().get("distance")
    r.check(grip is not None and count_in(shot0, origin0, grip, is_handle_amber) >= 6, f"the distance grip is drawn on the preview ({count_in(shot0, origin0, grip, is_handle_amber) if grip else 0} amber pixels)")
    if not type_field(run, r, "offset_dialog", "distance", "3"):
        return
    dims0 = set(run.dimensions())
    if not ok_dialog(run, r, "offset_dialog"):
        r.check(False, "OK did not close the Offset dialog")
        return
    run.park()
    shot1, origin1, path1 = run.shot("step_05_offset", settle=0.6)
    r.screenshots.append(path1)

    def corner_pixels(shot, origin, d: float) -> list[bool]:
        return [blue_near(shot, origin, run.at(x + (1 if x > 0 else -1) * d, y + (1 if y > 0 else -1) * d), 1) for x, y in corners]

    out3 = corner_pixels(shot1, origin1, 3.0)
    r.check(all(out3), f"a loop 3 mm out: sketch blue at each projected corner ({out3})")
    r.check(all(corner_pixels(shot1, origin1, 0.0)), "the rectangle itself stays")
    run.status_check(r, shot1, origin1, MSG_OFFSET_LOOP, "the status bar reads the offset", 0.6)
    dims = [d for d in run.dimensions() if d not in dims0]
    if dims:
        run.reads(r, shot1, origin1, dims[0], "3", "the offset dimension reads 3")
    else:
        r.check(False, "no offset dimension came with the loop")
    links = run.badges_of("offset")
    ok, counts = badge_drawn(shot1, origin1, [rect for rects in links.values() for rect in rects])
    r.check(len(links) == 1 and ok, f"one offset badge is drawn ({len(links)} offset links; badge-grey pixels {counts})")
    if not dims:
        return
    rect = run.dimensions().get(dims[0])
    pyautogui.moveTo(rect[0] + rect[2] // 2, rect[1] + rect[3] // 2, duration=0.25)
    pyautogui.click(clicks=2, interval=0.12)
    box = run.wait_box("dimension:")
    if box is None:
        r.check(False, "the double-click on the dimension opened no value box")
    else:
        typed("4")
        press("enter")
        time.sleep(0.6)
    press("esc")
    run.park()
    shot2, origin2, path2 = run.shot("step_05_four", settle=0.6)
    r.screenshots.append(path2)
    out4 = corner_pixels(shot2, origin2, 4.0)
    r.check(all(out4) and not any(corner_pixels(shot2, origin2, 3.0)), f"4 typed: the loop moved out to 4 mm (corners at 4 mm {out4}; at 3 mm {corner_pixels(shot2, origin2, 3.0)})")
    run.reads(r, shot2, origin2, dims[0], "4", "the dimension reads 4")
    badge = next(iter(run.badges_of("offset").values()), [None])[0]
    if badge is None:
        r.check(False, "no offset badge to click")
        return
    dim_rect = run.dimensions().get(dims[0])
    badge_before = crop(shot2, origin2, badge)
    text_before = count_in(shot2, origin2, dim_rect, is_text_white) if dim_rect else 0
    run.click_rect(badge)
    time.sleep(0.3)
    press("delete")
    time.sleep(0.6)
    run.park()
    shot3, origin3, path3 = run.shot("step_05_badge_deleted", settle=0.6)
    r.screenshots.append(path3)
    # the rectangle's own Horizontal and Vertical badges sit at the same anchors (the first run read one of them as the
    # offset badge still there), so the verdict is the drawing in the badge's box changing and the probe listing no link
    changed = region_diff(badge_before, crop(shot3, origin3, badge))
    r.check(changed > 3.0 and not run.badges_of("offset"), f"the offset badge is gone: the drawing in its box changed (mean difference {changed:.1f}) and the probe lists no offset link")
    text_after = count_in(shot3, origin3, dim_rect, is_text_white) if dim_rect else 0
    r.check(dim_rect is not None and text_before >= 3 and text_after <= text_before * 0.3 and dims[0] not in run.dimensions(), f"the offset dimension went with it (text-white pixels in its box {text_before} before, {text_after} after; a 12 px '4' has only a few)")
    r.check(all(corner_pixels(shot3, origin3, 4.0)), "the loop stays as free geometry")
    r.note(f"the DOF label now '{run.dof(shot3, origin3)[1]}' (a note)")
    # a construction line offsets too (U21)
    draw_line(run, [(-85.0, -45.0), (-55.0, -45.0)])
    make_construction(run, (-70.0, -45.0))
    run.park()
    shot4, origin4 = run.app.screenshot()
    bare, on = dashed_coverage(shot4, origin4, run.at(-83.0, -45.0), run.at(-57.0, -45.0)), coverage(shot4, origin4, run.at(-83.0, -45.0), run.at(-57.0, -45.0))
    r.note(f"the line after X: bare coverage {bare:.2f}, neighbourhood coverage {on:.2f} (a dashed line reads low bare; a note)")
    run.click_mm(-70.0, -45.0)
    time.sleep(0.3)
    run.key_tool("o", "offset")
    if run.wait_dialog("offset_dialog") is None:
        r.check(False, "the Offset dialog did not open for the construction line")
        return
    below = run.at(-70.0, -55.0)
    pyautogui.moveTo(*below, duration=0.3)
    time.sleep(0.4)
    cx, cy, cw, ch = run.canvas()
    pyautogui.moveTo(cx + cw - 6, below[1], duration=0.3)  # leave the canvas level with the cursor, still below the line: the preview keeps that side (the first run's straight move to the field crossed the line's level on the canvas and the copy went above)
    time.sleep(0.2)
    dims1 = set(run.dimensions())
    if not type_field(run, r, "offset_dialog", "distance", "3"):
        return
    ok_dialog(run, r, "offset_dialog")
    run.park()
    shot5, origin5, path5 = run.shot("step_05_construction", settle=0.6)
    r.screenshots.append(path5)
    copy = coverage(shot5, origin5, run.at(-83.0, -48.0), run.at(-57.0, -48.0))
    r.check(copy >= 0.4, f"the construction line offsets too: a copy 3 mm below it ({copy:.2f} of 12 samples sketch blue within 2 px; dashed) (U21)")
    run.status_check(r, shot5, origin5, MSG_OFFSET_LINE, "the status bar reads the offset", 0.6)
    new_dims = [d for d in run.dimensions() if d not in dims1]
    if new_dims:
        run.reads(r, shot5, origin5, new_dims[0], "3", "its offset dimension reads 3")
    confirm_rows(run.results, 5)


def step_6(run: SketchRun) -> None:
    r = run.begin("6", "L a vertical line, X; C two circles; click one, Ctrl+click the other; Mirror; click the line; OK; drag a circle's centre", STEP_TEXT[6])
    run.clear_to(run.base_undo)
    draw_line(run, [(2.5, -30.0), (2.5, 30.0)])
    make_construction(run, (2.5, 12.5))
    c1, r1 = (-20.0, -10.0), 5.0
    c2, r2 = (-25.0, 12.0), 4.0
    id1, id2 = draw_circle(run, c1, r1), draw_circle(run, c2, r2)
    run.click_mm(c1[0] + r1, c1[1])
    run.click_mm(c2[0] + r2, c2[1], hold=("ctrl",))
    time.sleep(0.3)
    r.note(f"selected before Mirror (probe, a note): {run.selection()}")
    if not click_button(run, r, "sketch.mirror", "mirror"):
        return
    if run.wait_dialog("mirror_dialog") is None:
        r.check(False, "the Mirror dialog did not open in the Command panel")
        return
    time.sleep(0.4)
    restore_window(run, r, "step 6, the Mirror dialog open")
    objects = run.widget("mirror_dialog", "objects") or {}
    if objects.get("text") != "2 selected":  # the selection did not carry: pick the circles through the Objects selector
        r.note(f"the Objects selector read '{objects.get('text')}' after the pre-selection; the circles are picked through the selector")
        click_widget(run, r, "mirror_dialog", "objects")
        for c, rad, cid in ((c1, r1, id1), (c2, r2, id2)):
            if cid not in run.selection():
                run.click_mm(c[0] + rad, c[1])
        click_widget(run, r, "mirror_dialog", "line")
    shot0, origin0, path0 = run.shot("step_06_dialog", settle=0.4)
    r.screenshots.append(path0)
    dialog_in_view(run, r, "mirror_dialog", ("objects", "line"))
    objects = run.widget("mirror_dialog", "objects") or {}
    reading = ocr_best(crop(shot0, origin0, objects["rect"], pad=2), "2 selected", scales=(2, 3, 4), threshold=0.6) if objects.get("rect") else ""
    r.check(text_matches(reading, "2 selected", 0.6), f"Objects reads 2 selected (OCR '{reading}')")
    run.click_mm(2.5, -20.0)  # the mirror line
    time.sleep(0.4)
    m1, m2 = (2 * 2.5 - c1[0], c1[1]), (2 * 2.5 - c2[0], c2[1])
    if not ok_dialog(run, r, "mirror_dialog"):
        r.check(False, "OK did not close the Mirror dialog")
        return
    run.park()
    shot1, origin1, path1 = run.shot("step_06_mirrored", settle=0.6)
    r.screenshots.append(path1)
    cov = [run.circle_at(shot1, origin1, m1, r1), run.circle_at(shot1, origin1, m2, r2)]
    r.check(all(c >= 0.85 for c in cov), f"two mirrored circles are drawn at the mirrored centres ({[round(c, 2) for c in cov]} of 48 points each)")
    r.check(run.circle_at(shot1, origin1, c1, r1) >= 0.85 and run.circle_at(shot1, origin1, c2, r2) >= 0.85, "the originals stay")
    symmetries = run.badges_of("symmetric")
    ok, counts = badge_drawn(shot1, origin1, [rect for rects in symmetries.values() for rect in rects])
    r.check(len(symmetries) == 2 and ok, f"a symmetry badge per pair is drawn ({len(symmetries)} Symmetry constraints; badge-grey pixels {counts})")
    run.status_check(r, shot1, origin1, MSG_MIRRORED, "the status bar reads the mirror", 0.6)
    # drag an original's centre: its mirror follows
    pairs = {refs[0]: refs[1] for refs in run.constraints("symmetric").values() if len(refs) >= 2}
    copy = pairs.get(id1)
    start = run.at(*c1)
    target = run.at(c1[0] + 8.0, c1[1])
    run.drag(start, target, steps=8)
    time.sleep(0.5)
    run.park()
    shot2, origin2, path2 = run.shot("step_06_dragged", settle=0.6)
    r.screenshots.append(path2)
    if copy and copy in run.entities():
        # the construction mirror line is free, so the solve may move it with the drag (the first run: the line 3 mm, the
        # copy 1.5 mm); the Symmetry holds when the copy is drawn at the original's image about the line as it lies now
        line_pts = run.entity("L1")["points"] if "L1" in run.entities() else None
        pts = run.entity(copy)["points"]
        radius_px = math.dist(pts["center"], pts["east"])
        original_now = run.to_mm(run.entity(id1)["points"]["center"])
        if line_pts:
            a, b = run.to_mm(line_pts["start"]), run.to_mm(line_pts["end"])
            ux, uy = b[0] - a[0], b[1] - a[1]
            norm = math.hypot(ux, uy) or 1.0
            ux, uy = ux / norm, uy / norm
            dx, dy = original_now[0] - a[0], original_now[1] - a[1]
            along = dx * ux + dy * uy
            foot = (a[0] + along * ux, a[1] + along * uy)
            image = (2 * foot[0] - original_now[0], 2 * foot[1] - original_now[1])
        else:
            image = (2 * 2.5 - original_now[0], original_now[1])
        at_image = circle_coverage(shot2, origin2, run.at(*image), radius_px, 2)
        off = math.dist(pts["center"], run.at(*image)) / run.px_per_mm()
        moved_original = math.dist(original_now, c1)
        moved_copy = math.dist(pts["center"], run.at(*m1)) / run.px_per_mm()
        r.check(at_image >= 0.85 and off <= 1.0 and moved_original >= 4.0, f"the mirror follows the drag: the original moved {moved_original:.1f} mm and its copy is drawn at the original's image about the mirror line as it now lies ({at_image:.2f} of 48 points round that place; the probe's copy centre {off:.1f} mm from it)")
        r.note(f"the copy moved {moved_copy:.1f} mm from where it was; the mirror line is free construction geometry, so the solve may move it with the drag (a note)")
        r.check(not blue_near(shot2, origin2, run.at(m1[0] + r1, m1[1]), 1) or moved_copy >= 2.0, "and the copy is no longer where it was")
    else:
        r.check(False, f"no Symmetry copy of {id1} to look at ({pairs})")
    confirm_rows(run.results, 6)


def step_7(run: SketchRun) -> None:
    r = run.begin("7", "C a circle; Rectangular Pattern; click it; Spacing, 20, 2, 15; OK; double-click the badge, untick a copy, OK; Ctrl+Z twice; Ctrl+Y; D on the seed, 12; D on a copy", STEP_TEXT[7])
    run.clear_to(run.base_undo)
    seed, radius = (-25.0, -10.0), 4.0
    draw_circle(run, seed, radius)
    copies = [(seed[0] + i * 20.0, seed[1] + j * 15.0) for j in (0, 1) for i in (0, 1, 2) if (i, j) != (0, 0)]
    far = (seed[0] + 40.0, seed[1] + 15.0)
    name = "pattern_rectangular_dialog"
    if not click_button(run, r, "sketch.pattern.rectangular", "pattern.rectangular"):
        return
    if run.wait_dialog(name) is None:
        r.check(False, "the Rectangular Pattern dialog did not open in the Command panel")
        return
    time.sleep(0.4)
    restore_window(run, r, "step 7, the Rectangular Pattern dialog open")
    shot0, origin0, path0 = run.shot("step_07_dialog", settle=0.4)
    r.screenshots.append(path0)
    dialog_in_view(run, r, name, ("objects", "distance_type", "quantity1", "distance1", "quantity2", "distance2"))
    for key, expected in (("quantity1", "3"), ("distance1", "10"), ("quantity2", "3"), ("distance2", "10")):
        rect = (run.widget(name, key) or {}).get("rect")
        reading = ocr_short(crop(shot0, origin0, rect, pad=1), expected) if rect else ""
        r.check(short_match(reading, expected), f"the dialog opens with {key.replace('quantity', 'Quantity ').replace('distance', 'Distance ')} {expected} (U60; OCR '{reading}')")
    combo_reads(run, r, shot0, origin0, name, "distance_type", "Extent")
    run.click_mm(seed[0] + radius, seed[1])  # the circle: the Objects selector is active first
    time.sleep(0.3)
    if not pick_combo(run, r, name, "distance_type", 1, "Spacing"):
        return
    type_field(run, r, name, "distance1", "20")
    type_field(run, r, name, "quantity2", "2")
    type_field(run, r, name, "distance2", "15")
    time.sleep(0.5)
    shot1, origin1, path1 = run.shot("step_07_preview", settle=0.5)
    r.screenshots.append(path1)
    checks = run.pattern_checks()
    r.note(f"the probe lists {len(checks)} copy check boxes: {sorted(checks)} (where to look)")
    drawn_boxes = [count_in(shot1, origin1, c["rect"], lambda px: max(px[:3]) >= 150) for c in checks.values()]
    r.check(len(checks) == 5 and all(n >= 4 for n in drawn_boxes), f"a check box is drawn at each of the five previewed copies ({drawn_boxes} light pixels in each)")
    previews = [blue_near(shot1, origin1, run.at(c[0] + radius, c[1]), 2, lambda px: max(px[:3]) >= 90 and not is_sketch_blue(px)) for c in copies]
    r.note(f"a faint preview at each copy's rim (bright, not sketch blue: {previews}; a note)")
    if not ok_dialog(run, r, name):
        r.check(False, "OK did not close the dialog")
        return
    run.park()
    shot2, origin2, path2 = run.shot("step_07_pattern", settle=0.6)
    r.screenshots.append(path2)
    cov = [run.circle_at(shot2, origin2, c, radius) for c in (seed, *copies)]
    r.check(all(c >= 0.85 for c in cov), f"six circles are drawn, the seed and five copies ({[round(c, 2) for c in cov]})")
    patterns = run.badges_of("pattern")
    rects = [rect for rs in patterns.values() for rect in rs]
    ok, counts = badge_drawn(shot2, origin2, rects)
    r.check(len(patterns) == 1 and len(rects) == 1 and ok, f"one pattern badge is drawn ({len(patterns)} pattern constraints, {len(rects)} badge rectangles; badge-grey pixels {counts})")
    if rects:
        beside = math.dist(mid((rects[0][0], rects[0][1]), (rects[0][0] + rects[0][2], rects[0][1] + rects[0][3])), run.at(*seed)) / run.px_per_mm()
        r.note(f"the badge sits {beside:.1f} mm from the seed's centre (U63, a note)")
    run.status_check(r, shot2, origin2, MSG_PATTERN, "the status bar reads the pattern", 0.6)
    dof_pattern, text_pattern = run.dof(shot2, origin2)
    # the badge's double-click: the dialog with the values; untick the far copy
    if not rects:
        return
    badge = rects[0]
    pyautogui.moveTo(badge[0] + badge[2] // 2, badge[1] + badge[3] // 2, duration=0.25)
    pyautogui.click(clicks=2, interval=0.12)
    if run.wait_dialog(name) is None:
        r.check(False, "a double-click on the pattern badge opened no dialog (U38)")
        return
    time.sleep(0.6)
    shot3, origin3, path3 = run.shot("step_07_edit_dialog", settle=0.4)
    r.screenshots.append(path3)
    for key, expected in (("quantity1", "3"), ("distance1", "20"), ("quantity2", "2"), ("distance2", "15")):
        rect = (run.widget(name, key) or {}).get("rect")
        reading = ocr_short(crop(shot3, origin3, rect, pad=1), expected) if rect else ""
        r.check(short_match(reading, expected), f"the reopened dialog shows {key.replace('quantity', 'Quantity ').replace('distance', 'Distance ')} {expected} (U38; OCR '{reading}')")
    checks = run.pattern_checks()
    far_box = (checks.get("2/1") or {}).get("rect")
    if far_box is None:
        r.check(False, f"no check box at the far copy ({sorted(checks)})")
        press("esc")
        return
    pyautogui.moveTo(far_box[0] + 7, far_box[1] + far_box[3] // 2, duration=0.25)
    pyautogui.click()
    time.sleep(0.5)
    shot4, origin4, path4 = run.shot("step_07_unticked", settle=0.4)
    r.screenshots.append(path4)
    r.check(tick_state(shot4, origin4, far_box) == "clear", f"the far copy's check box is drawn unticked ({tick_state(shot4, origin4, far_box)})")
    r.note("in the badge's dialog the copy is made geometry already, so it stays drawn until OK takes it out (a note; the first run read that as a failed preview)")
    if not ok_dialog(run, r, name):
        r.check(False, "OK did not close the dialog")
        return
    run.park()
    shot5, origin5, path5 = run.shot("step_07_five", settle=0.6)
    r.screenshots.append(path5)
    five = [run.circle_at(shot5, origin5, c, radius) for c in (seed, *copies) if c != far]
    r.check(all(c >= 0.85 for c in five) and run.circle_at(shot5, origin5, far, radius, 1) <= 0.2, f"five circles: the unticked copy is gone ({run.circle_at(shot5, origin5, far, radius, 1):.2f} round it), the others stay ({[round(c, 2) for c in five]})")
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.4)
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.6)
    run.park()
    shot6, origin6, path6 = run.shot("step_07_undone", settle=0.6)
    r.screenshots.append(path6)
    left = [run.circle_at(shot6, origin6, c, radius, 1) for c in copies]
    r.check(all(c <= 0.2 for c in left) and run.circle_at(shot6, origin6, seed, radius) >= 0.85, f"Ctrl+Z twice removes the pattern: the copies are gone ({[round(c, 2) for c in left]}), the seed stays")
    pyautogui.hotkey("ctrl", "y")
    time.sleep(0.6)
    run.park()
    shot7, origin7, path7 = run.shot("step_07_redone", settle=0.6)
    r.screenshots.append(path7)
    back = [run.circle_at(shot7, origin7, c, radius) for c in copies]
    r.check(all(c >= 0.85 for c in back), f"Ctrl+Y brings it back: all five copies drawn ({[round(c, 2) for c in back]}) (U38)")
    dof_back, text_back = run.dof(shot7, origin7)
    r.check(dof_back is not None and dof_back == dof_pattern, f"the DOF label is as it was after the pattern ('{text_pattern}' then '{text_back}'; a pattern adds no freedom)")
    # D on the seed changes every copy
    did = place_dimension(run, r, (seed[0] + radius, seed[1]), (seed[0] - 6.0, seed[1] - 22.0), "12")
    run.park()
    shot8, origin8, path8 = run.shot("step_07_seed_dimension", settle=0.6)
    r.screenshots.append(path8)
    grown = [run.circle_at(shot8, origin8, c, 6.0) for c in (seed, *copies)]
    old = [run.circle_at(shot8, origin8, c, radius, 1) for c in copies]
    r.check(all(c >= 0.85 for c in grown) and all(c <= 0.25 for c in old), f"the seed's diameter typed 12: every copy follows to radius 6 ({[round(c, 2) for c in grown]} round the new rims; {[round(c, 2) for c in old]} round the old)")
    if did:
        run.reads(r, shot8, origin8, did, "12", "the seed's dimension reads 12")
    # D on a copy: created driven after the warning (U55)
    copy = copies[0]
    dims0 = set(run.dimensions())
    press("d")
    run.wait_tool("dimension")
    run.click_mm(copy[0] + 6.0, copy[1])
    place = run.at(copy[0] + 2.0, copy[1] - 22.0)
    pyautogui.moveTo(*place, duration=0.3)
    run.click_at(place)
    answered = over_constraint_answer(run, r, "step_07_warning")
    box = run.wait_box("dimension:", timeout=2.0)
    if box is not None:
        press("enter")
        time.sleep(0.5)
    press("esc")
    run.park()
    shot9, origin9, path9 = run.shot("step_07_copy_dimension", settle=0.6)
    r.screenshots.append(path9)
    new = [d for d in run.dimensions() if d not in dims0]
    if new:
        label = run.dimension_label(new[0])
        rect = run.dimensions()[new[0]]
        reading = ocr_short(crop(shot9, origin9, rect, pad=2), label.strip("()"))
        r.note(f"the app draws '{label}' for the copy's dimension (a note); OCR '{reading}'")
        if "(" in reading or ")" in reading:
            r.check(True, f"the copy's dimension is drawn in parentheses, driven (U55; OCR '{reading}')")
        else:
            r.check(run.text_drawn(shot9, origin9, rect), "the copy's dimension's glyphs are drawn")
            r.human(f"the copy's dimension should read in parentheses (driven, U55): the OCR could not make out the brackets of the 12 px label (got '{reading}'); the app draws '{label}', see the screenshot")
        r.check(answered, "the over-constraint warning appeared for the copy and was answered Create driven (U55)")
        run.status_note(r, shot9, origin9, MSG_PATTERN_DRIVEN, "the status bar says the dimension measures a pattern copy")
    else:
        r.check(False, "no dimension was made on the copy")
    confirm_rows(run.results, 7)


def step_8(run: SketchRun) -> None:
    r = run.begin("8", "C a circle; Circular Pattern; click it; Center Point; hover the sketch origin, click it; Quantity 6; OK", STEP_TEXT[8])
    run.clear_to(run.base_undo)
    centre0, radius = (22.5, 2.5), 4.0
    draw_circle(run, centre0, radius)
    name = "pattern_circular_dialog"
    if not click_button(run, r, "sketch.pattern.circular", "pattern.circular"):
        return
    if run.wait_dialog(name) is None:
        r.check(False, "the Circular Pattern dialog did not open in the Command panel")
        return
    time.sleep(0.4)
    restore_window(run, r, "step 8, the Circular Pattern dialog open")
    shot0, origin0, path0 = run.shot("step_08_dialog", settle=0.4)
    r.screenshots.append(path0)
    dialog_in_view(run, r, name, ("objects", "center", "spacing", "quantity"))
    combo_reads(run, r, shot0, origin0, name, "spacing", "Full")
    rect = (run.widget(name, "quantity") or {}).get("rect")
    reading = ocr_short(crop(shot0, origin0, rect, pad=1), "3") if rect else ""
    r.check(short_match(reading, "3"), f"the dialog opens with Quantity 3 (U60; OCR '{reading}')")
    angle = run.widget(name, "angle")
    r.check(angle is None or angle.get("rect") is None, f"no Total Angle row while Angular Spacing is Full (U60; the probe lists its field as {'absent' if angle is None else 'out of view'})")
    run.click_mm(centre0[0] + radius, centre0[1])  # the circle: Objects first
    time.sleep(0.3)
    if not click_widget(run, r, name, "center"):
        return
    origin_pt = run.at(0.0, 0.0)
    pyautogui.moveTo(origin_pt[0] + 25, origin_pt[1] + 25, duration=0.2)
    pyautogui.moveTo(origin_pt[0] + 2, origin_pt[1] + 1, duration=0.25)
    shot1, origin1, path1 = run.shot("step_08_origin_hover", settle=0.6)
    r.screenshots.append(path1)
    cross = (run.sketch() or {}).get("origin_cross")
    arms = [blue_near(shot1, origin1, (origin_pt[0] + dx, origin_pt[1] + dy), 1, is_hover) for dx, dy in ((4, 0), (-4, 0), (0, 4), (0, -4))]
    r.check(cross is not None and all(arms), f"hovered, the sketch origin shows its cross in the hover colour (P20; the four arms {arms}; the probe's cross {cross})")
    run.click_at((origin_pt[0] + 2, origin_pt[1] + 1))
    time.sleep(0.4)
    shot2, origin2, path2 = run.shot("step_08_centre_picked", settle=0.4)
    r.screenshots.append(path2)
    centre_widget = run.widget(name, "center") or {}
    reading = ocr_best(crop(shot2, origin2, centre_widget["rect"], pad=2), "The sketch origin", scales=(2, 3), threshold=0.6) if centre_widget.get("rect") else ""
    r.check(text_matches(reading, "sketch origin", 0.6), f"the Center Point selector reads The sketch origin (OCR '{reading}')")
    type_field(run, r, name, "quantity", "6")
    time.sleep(0.4)
    if not ok_dialog(run, r, name):
        r.check(False, "OK did not close the dialog")
        return
    run.park()
    shot3, origin3, path3 = run.shot("step_08_pattern", settle=0.6)
    r.screenshots.append(path3)
    rad0, a0 = math.hypot(*centre0), math.atan2(centre0[1], centre0[0])
    copies = [(rad0 * math.cos(a0 + k * math.pi / 3), rad0 * math.sin(a0 + k * math.pi / 3)) for k in range(1, 6)]
    cov = [run.circle_at(shot3, origin3, c, radius) for c in (centre0, *copies)]
    r.check(all(c >= 0.85 for c in cov), f"six circles round the origin at 60 degrees ({[round(c, 2) for c in cov]})")
    patterns = run.badges_of("pattern")
    rects = [rect for rs in patterns.values() for rect in rs]
    ok, counts = badge_drawn(shot3, origin3, rects)
    at_origin = [math.dist(mid((x, y), (x + w, y + h)), origin_pt) / run.px_per_mm() for x, y, w, h in rects]
    r.check(len(rects) == 1 and ok and all(d <= 6.0 for d in at_origin), f"the pattern badge is drawn at the origin (U63; badge-grey pixels {counts}; {[round(d, 1) for d in at_origin]} mm from it)")
    run.status_check(r, shot3, origin3, MSG_PATTERN, "the status bar reads the pattern", 0.6)
    confirm_rows(run.results, 8)


def step_9(run: SketchRun) -> None:
    r = run.begin("9", "R a 20 x 20 square; Scale; click the four sides; Point; click the bottom left corner; 2; OK", STEP_TEXT[9])
    run.clear_to(run.base_undo)
    corner, side = (-30.0, -20.0), 20.0
    draw_rect(run, corner, (corner[0] + side, corner[1] + side))
    name = "scale_dialog"
    if not click_button(run, r, "sketch.scale", "scale"):
        return
    if run.wait_dialog(name) is None:
        r.check(False, "the Scale dialog did not open in the Command panel")
        return
    time.sleep(0.4)
    restore_window(run, r, "step 9, the Scale dialog open")
    shot0, origin0, path0 = run.shot("step_09_dialog", settle=0.4)
    r.screenshots.append(path0)
    dialog_in_view(run, r, name, ("entities", "point", "factor"))
    labels = (run.modify_dialog() or {}).get("labels") or {}
    readings = {}
    for label in ("Entities", "Point", "Scale Factor"):
        rect = labels.get(label)
        readings[label] = ocr_best(crop(shot0, origin0, rect, pad=3), label, scales=(2, 3, 4), threshold=0.7) if rect else ""
    r.check(all(text_matches(readings[k], k, 0.7) for k in readings), f"the dialog's rows read Entities, Point, Scale Factor (U21; OCR {readings})")
    factor = (run.widget(name, "factor") or {}).get("rect")
    reading = ocr_short(crop(shot0, origin0, factor, pad=1), "1") if factor else ""
    r.check(short_match(reading, "1"), f"Scale Factor starts at 1 (OCR '{reading}')")
    for m in side_mids(corner[0], corner[1], side, side):
        run.click_mm(*m)
    time.sleep(0.3)
    shot1, origin1 = run.app.screenshot()
    entities = run.widget(name, "entities") or {}
    reading = ocr_best(crop(shot1, origin1, entities["rect"], pad=2), "4 selected", scales=(2, 3, 4), threshold=0.6) if entities.get("rect") else ""
    r.check(text_matches(reading, "4 selected", 0.6), f"Entities reads 4 selected (OCR '{reading}')")
    if not click_widget(run, r, name, "point"):
        return
    run.click_mm(*corner)
    time.sleep(0.4)
    shot2, origin2, path2 = run.shot("step_09_point", settle=0.4)
    r.screenshots.append(path2)
    point = run.widget(name, "point") or {}
    reading = ocr_best(crop(shot2, origin2, point["rect"], pad=2), "This line's", scales=(2, 3), threshold=0.6) if point.get("rect") else ""
    r.check(text_matches(reading, "This line", 0.6), f"the Point selector names the corner (OCR '{reading}')")
    type_field(run, r, name, "factor", "2")
    time.sleep(0.5)
    shot3, origin3, path3 = run.shot("step_09_preview", settle=0.4)
    r.screenshots.append(path3)
    grip = run.grips().get("factor")
    r.check(grip is not None and count_in(shot3, origin3, grip, is_handle_amber) >= 6, f"the scale grip is drawn on the preview's far corner ({count_in(shot3, origin3, grip, is_handle_amber) if grip else 0} amber pixels)")
    dof0, text0 = run.dof(shot3, origin3)
    if not ok_dialog(run, r, name):
        r.check(False, "OK did not close the dialog")
        return
    run.park()
    shot4, origin4, path4 = run.shot("step_09_scaled", settle=0.6)
    r.screenshots.append(path4)
    big = [blue_near(shot4, origin4, run.at(*m), 1) for m in side_mids(corner[0], corner[1], 2 * side, 2 * side)]
    old_top = blue_near(shot4, origin4, run.at(corner[0] + side / 2 + 2.5, corner[1] + side), 1)
    r.check(all(big) and not old_top, f"the square is twice the size about the corner (sides at 40 mm {big}; the old top side gone: {not old_top})")
    r.check(blue_near(shot4, origin4, run.at(corner[0] + 2.5, corner[1]), 1) and blue_near(shot4, origin4, run.at(corner[0], corner[1] + 2.5), 1), "the corner stays in place")
    run.status_check(r, shot4, origin4, MSG_SCALED, "the status bar reads the scale", 0.6)
    dof1, text1 = run.dof(shot4, origin4)
    r.check(dof0 is not None and dof1 == dof0, f"the DOF label is unchanged ('{text0}' then '{text1}')")
    confirm_rows(run.results, 9)


def ring_path(run: SketchRun, hub, ring_px: float, degrees) -> list[tuple[int, int]]:
    hub_mm = run.to_mm(hub)
    rad_mm = ring_px / run.px_per_mm()
    return [run.at(hub_mm[0] + rad_mm * math.cos(math.radians(d)), hub_mm[1] + rad_mm * math.sin(math.radians(d))) for d in degrees]


def select_sides(run: SketchRun, rect_mm) -> None:
    for m in side_mids(*rect_mm):
        run.click_mm(*m)
    time.sleep(0.3)


def step_10(run: SketchRun) -> None:
    r = run.begin("10", "R a 20 x 15 rectangle; M, the four sides, Rotate, drag the ring 30 degrees, OK; Ctrl+Z; M, sides, Angle 30, X Distance 10, OK; Ctrl+Z; M, sides, Translate, 10, OK; Ctrl+Z; M, sides, Translate, Create Copy, drag the X arrow, OK", STEP_TEXT[10])
    run.clear_to(run.base_undo)
    rect_mm = (-45.0, -12.0, 20.0, 15.0)
    draw_rect(run, (rect_mm[0], rect_mm[1]), (rect_mm[0] + rect_mm[2], rect_mm[1] + rect_mm[3]))
    sides = run.entity_ids("line")
    mids_mm = side_mids(*rect_mm)
    corners_mm = [(rect_mm[0], rect_mm[1]), (rect_mm[0] + rect_mm[2], rect_mm[1]), (rect_mm[0] + rect_mm[2], rect_mm[1] + rect_mm[3]), (rect_mm[0], rect_mm[1] + rect_mm[3])]
    name = "move_dialog"
    run.park()
    shot_start, origin_start = run.app.screenshot()
    dof_start, text_start = run.dof(shot_start, origin_start)
    # Rotate by the ring
    run.key_tool("m", "move")
    if run.wait_dialog(name) is None:
        r.check(False, "the Move/Copy dialog did not open in the Command panel")
        return
    time.sleep(0.4)
    restore_window(run, r, "step 10, the Move/Copy dialog open")
    shot0, origin0, path0 = run.shot("step_10_dialog", settle=0.4)
    r.screenshots.append(path0)
    dialog_in_view(run, r, name, ("objects", "type", "pivot", "dx", "dy", "angle", "copy"))
    combo_reads(run, r, shot0, origin0, name, "type", "Free Move")
    r.check(run.manipulator() is None and not run.grips(), "no manipulator before a selection (the probe lists none)")
    select_sides(run, rect_mm)
    shot1, origin1, path1 = run.shot("step_10_selected", settle=0.5)
    r.screenshots.append(path1)
    man = run.manipulator() or {}
    hub = man.get("hub")
    tips = man.get("tips") or []
    r.check(bool(hub) and len(tips) == 2 and man.get("ring", 0) > 0, f"the manipulator sits on the selection: two arrows and a ring (probe hub {hub}, tips {tips}, ring {man.get('ring')})")
    if hub:
        shaft = [blue_near(shot1, origin1, (hub[0] + (t[0] - hub[0]) // 3, hub[1] + (t[1] - hub[1]) // 3), 1, is_amber_line) for t in tips]
        ring_px = blue_near(shot1, origin1, (round(hub[0] - man["ring"]), hub[1]), 1, is_amber_line)
        grips = [count_in(shot1, origin1, g, is_handle_amber) for g in run.grips().values()]
        r.check(all(shaft) and ring_px and len(grips) == 3 and all(g >= 6 for g in grips), f"its arrows, ring and three grips are drawn in amber (shafts {shaft}, ring {ring_px}, grip pixels {grips})")
    if not pick_combo(run, r, name, "type", 2, "Rotate"):
        return
    time.sleep(0.4)
    shot2, origin2, path2 = run.shot("step_10_rotate", settle=0.5)
    r.screenshots.append(path2)
    man = run.manipulator() or {}
    hub = man.get("hub")
    r.check(bool(hub) and not man.get("tips") and man.get("ring", 0) > 0 and set(run.grips()) == {"ring"}, f"Rotate: the ring alone, no arrows (probe tips {man.get('tips')}, grips {sorted(run.grips())})")
    for key, shown in (("pivot", True), ("angle", True), ("dx", False), ("dy", False)):
        widget = run.widget(name, key)
        r.check((widget is not None) == shown, f"the {key.replace('dx', 'X Distance').replace('dy', 'Y Distance').replace('pivot', 'Set Pivot').replace('angle', 'Angle')} row is {'shown' if shown else 'hidden'} for Rotate (U67; the probe lists it: {widget is not None})")
    if not hub:
        return
    arrow_gone = blue_near(shot2, origin2, (hub[0] + 40, hub[1]), 1, is_amber_line)
    r.check(not arrow_gone and blue_near(shot2, origin2, (round(hub[0] - man["ring"]), hub[1]), 1, is_amber_line), "the ring is drawn and the X arrow's shaft is not")
    path = ring_path(run, hub, man["ring"], (-90, -86, -82, -78, -74, -70, -66, -62, -60))
    pyautogui.moveTo(*path[0], duration=0.25)
    pyautogui.mouseDown()
    for p in path[1:]:
        pyautogui.moveTo(*p, duration=0.06)
        time.sleep(0.03)
    time.sleep(0.2)
    shot3, origin3, path3 = run.shot("step_10_ring_drag", settle=0.3)
    r.screenshots.append(path3)
    pyautogui.mouseUp()
    time.sleep(0.4)
    angle_rect = (run.widget(name, "angle") or {}).get("rect")
    reading = ocr_short(crop(shot3, origin3, angle_rect, pad=1), "30") if angle_rect else ""
    number = re.search(r"-?\d+(?:\.\d+)?", reading.replace("O", "0").replace("o", "0"))
    turned = float(number.group()) if number else None
    r.check(turned is not None and 25.0 <= turned <= 35.0, f"the Angle field follows the ring, about 30 degrees (OCR '{reading}')")
    if not ok_dialog(run, r, name):
        r.check(False, "OK did not close the dialog")
        return
    run.park()
    shot4, origin4, path4 = run.shot("step_10_rotated", settle=0.6)
    r.screenshots.append(path4)
    drawn = [line_coverage(run, shot4, origin4, eid) for eid in sides]
    old = [blue_near(shot4, origin4, run.at(*c), 1) for c in corners_mm]
    r.check(all(c >= 0.85 for c in drawn) and not any(old), f"the rectangle turned: its sides are drawn where the probe puts them now ({[round(c, 2) for c in drawn]}) and nothing at its old corners ({old})")
    run.status_check(r, shot4, origin4, MSG_ROTATED, "the status bar reads the rotation", 0.7)
    run.status_note(r, shot4, origin4, MSG_REMOVED, "and names the dropped Horizontal and Vertical constraints (U40)")
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.6)
    # decision 40: a Free Move with a turn drops the blockers as Rotate does
    run.key_tool("m", "move")
    if run.wait_dialog(name) is None:
        r.check(False, "the Move/Copy dialog did not open for the Free Move")
        return
    time.sleep(0.4)
    select_sides(run, rect_mm)
    type_field(run, r, name, "angle", "30")
    type_field(run, r, name, "dx", "10")
    time.sleep(0.5)
    shot5, origin5, path5 = run.shot("step_10_free_move_preview", settle=0.4)
    r.screenshots.append(path5)
    if not ok_dialog(run, r, name):
        r.check(False, "OK did not close the dialog")
        return
    run.park()
    shot6, origin6, path6 = run.shot("step_10_free_move", settle=0.6)
    r.screenshots.append(path6)
    drawn = [line_coverage(run, shot6, origin6, eid) for eid in sides]
    old = [blue_near(shot6, origin6, run.at(*c), 1) for c in corners_mm[::3]]  # the two left corners, far from the shifted and turned sides
    r.check(all(c >= 0.85 for c in drawn) and not any(old), f"the Free Move turned and shifted the rectangle (sides drawn where the probe puts them {[round(c, 2) for c in drawn]}; nothing at the old left corners {old})")
    if sides:
        s, e = run.entity(sides[0])["points"]["start"], run.entity(sides[0])["points"]["end"]
        slope = abs(math.degrees(math.atan2(-(e[1] - s[1]), e[0] - s[0]))) % 180
        r.note(f"the first side now lies at {slope:.1f} degrees on screen (probe positions; 30 or 120 expected)")
    run.status_check(r, shot6, origin6, MSG_TRANSLATED, "the status bar starts with the move's distances", 0.6)
    run.status_note(r, shot6, origin6, MSG_FREE_MOVE, "and the turn (the whole first clause)")
    run.status_note(r, shot6, origin6, MSG_REMOVED, "and names the removed Horizontal constraints (decision 40, U65)")
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.6)
    # Translate honours the constraints
    run.key_tool("m", "move")
    if run.wait_dialog(name) is None:
        r.check(False, "the Move/Copy dialog did not open for the Translate")
        return
    time.sleep(0.4)
    select_sides(run, rect_mm)
    if not pick_combo(run, r, name, "type", 1, "Translate"):
        return
    for key, shown in (("dx", True), ("dy", True), ("pivot", False), ("angle", False)):
        widget = run.widget(name, key)
        r.check((widget is not None) == shown, f"the {key.replace('dx', 'X Distance').replace('dy', 'Y Distance').replace('pivot', 'Set Pivot').replace('angle', 'Angle')} row is {'shown' if shown else 'hidden'} for Translate (U67)")
    type_field(run, r, name, "dx", "10")
    time.sleep(0.4)
    if not ok_dialog(run, r, name):
        r.check(False, "OK did not close the dialog")
        return
    run.park()
    shot7, origin7, path7 = run.shot("step_10_translated", settle=0.6)
    r.screenshots.append(path7)
    moved = [blue_near(shot7, origin7, run.at(m[0] + 10.0, m[1]), 1) for m in mids_mm]
    r.check(all(moved) and not blue_near(shot7, origin7, run.at(rect_mm[0], rect_mm[1] + 5.0), 1), f"the rectangle moved 10 mm along X (sides at +10 mm {moved}; the old left side gone)")
    run.status_check(r, shot7, origin7, MSG_TRANSLATED, "the status bar reads the translation, nothing removed", 0.7)
    dof7, text7 = run.dof(shot7, origin7)
    r.check(dof_start is not None and dof7 == dof_start, f"the DOF label is unchanged ('{text_start}' then '{text7}')")
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.6)
    # Create Copy by a drag of the X arrow
    run.key_tool("m", "move")
    if run.wait_dialog(name) is None:
        r.check(False, "the Move/Copy dialog did not open for the copy")
        return
    time.sleep(0.4)
    select_sides(run, rect_mm)
    if not pick_combo(run, r, name, "type", 1, "Translate"):
        return
    click_widget(run, r, name, "copy", dx=8)
    time.sleep(0.4)
    shot8, origin8, path8 = run.shot("step_10_copy_ticked", settle=0.4)
    r.screenshots.append(path8)
    copy_rect = (run.widget(name, "copy") or {}).get("rect")
    r.check(copy_rect is not None and tick_state(shot8, origin8, copy_rect) == "ticked", f"Create Copy is drawn ticked ({tick_state(shot8, origin8, copy_rect) if copy_rect else 'not on screen'})")
    x_grip = run.grips().get("x")
    if x_grip is None:
        r.check(False, f"no X arrow grip to drag ({sorted(run.grips())})")
        return
    start = (x_grip[0] + x_grip[2] // 2, x_grip[1] + x_grip[3] // 2)
    before = set(run.entity_ids("line"))
    run.drag(start, (start[0] + 100, start[1]), steps=6)
    time.sleep(0.5)
    shot9, origin9, path9 = run.shot("step_10_arrow_dragged", settle=0.4)
    r.screenshots.append(path9)
    dx_rect = (run.widget(name, "dx") or {}).get("rect")
    expected_dx = 100 / run.px_per_mm()
    reading = ocr_short(crop(shot9, origin9, dx_rect, pad=1), f"{expected_dx:.0f}") if dx_rect else ""
    number = re.search(r"\d+(?:\.\d+)?", reading.replace("O", "0").replace("o", "0"))
    r.check(number is not None and abs(float(number.group()) - expected_dx) <= max(3.0, 0.15 * expected_dx), f"the X Distance field follows the drag (OCR '{reading}'; about {expected_dx:.0f} mm for 100 px)")
    if not ok_dialog(run, r, name):
        r.check(False, "OK did not close the dialog")
        return
    run.park()
    shot10, origin10, path10 = run.shot("step_10_copied", settle=0.6)
    r.screenshots.append(path10)
    new = run.new_ids(before, "line")
    original = [blue_near(shot10, origin10, run.at(*m), 1) for m in mids_mm]
    copy = [line_coverage(run, shot10, origin10, eid) for eid in new]
    r.check(all(original), f"the original stays in place ({original})")
    r.check(len(new) == 4 and all(c >= 0.85 for c in copy), f"a copy of four lines is drawn to the right ({len(new)} new lines, {[round(c, 2) for c in copy]})")
    run.status_check(r, shot10, origin10, MSG_COPIED, "the status bar reads the copy", 0.7)
    confirm_rows(run.results, 10)


def step_11(run: SketchRun) -> None:
    r = run.begin("11", "R a rectangle; D on its bottom side; click the side; Del; C a circle; Rectangular Pattern, 3 x 1; click a copy; Del", STEP_TEXT[11])
    run.clear_to(run.base_undo)
    rect_mm = (-50.0, -30.0, 25.0, 15.0)  # within 30 mm of the origin: step 12 looks for it after reopening at the file's own zoom (about 6.4 px per mm on this screen, the first run)
    draw_rect(run, (rect_mm[0], rect_mm[1]), (rect_mm[0] + rect_mm[2], rect_mm[1] + rect_mm[3]))
    bottom_mid = (rect_mm[0] + rect_mm[2] / 2 + 2.5, rect_mm[1])
    bottom = lines_between(run, run.at(rect_mm[0], rect_mm[1]), run.at(rect_mm[0] + rect_mm[2], rect_mm[1]), 6.0)
    did = place_dimension(run, r, bottom_mid, (bottom_mid[0], bottom_mid[1] - 15.0), None)
    run.park()
    shot0, origin0, path0 = run.shot("step_11_dimensioned", settle=0.6)
    r.screenshots.append(path0)
    dim_rect = run.dimensions().get(did) if did else None
    r.check(did is not None and dim_rect is not None and run.text_drawn(shot0, origin0, dim_rect), f"the bottom side carries a dimension ({did}, the app draws '{run.dimension_label(did) if did else ''}')")
    badges = badges_referring(run, bottom) if bottom else []
    r.note(f"constraints naming the side before Del: {[cid for cid, refs in run.constraints().items() if bottom and any(ref == bottom or ref.startswith(bottom + '.') for ref in refs)]}, badge rectangles {badges} (probe, where to look)")
    others = [eid for eid in run.entity_ids("line") if eid != bottom]
    run.click_mm(*bottom_mid)
    time.sleep(0.3)
    press("delete")
    time.sleep(0.6)
    run.park()
    shot1, origin1, path1 = run.shot("step_11_deleted", settle=0.6)
    r.screenshots.append(path1)
    gone = coverage(shot1, origin1, run.at(rect_mm[0] + 2.0, rect_mm[1]), run.at(rect_mm[0] + rect_mm[2] - 2.0, rect_mm[1]))
    r.check(gone <= 0.1 and bottom not in run.entities(), f"the line is gone ({gone:.2f} of its samples still sketch blue)")
    r.check(dim_rect is not None and not run.text_drawn(shot1, origin1, dim_rect) and did not in run.dimensions(), "its dimension is gone (no glyphs where its text was)")
    left = [count_in(shot1, origin1, rect, is_badge_grey) for rect in badges]
    r.check(bool(badges) and all(n <= 3 for n in left), f"its constraints are gone: no badge-grey pixels where its badges were ({left}) (U22)")
    kept = [line_coverage(run, shot1, origin1, eid) for eid in others]
    r.check(len(others) == 3 and all(c >= 0.85 for c in kept), f"the other three sides stay ({[round(c, 2) for c in kept]})")
    # one copy of a pattern deleted: the pattern goes, the other copy stays as free geometry (U36)
    seed, radius = (20.0, -22.0), 4.0
    draw_circle(run, seed, radius)
    name = "pattern_rectangular_dialog"
    if not click_button(run, r, "sketch.pattern.rectangular", "pattern.rectangular"):
        return
    if run.wait_dialog(name) is None:
        r.check(False, "the Rectangular Pattern dialog did not open")
        return
    time.sleep(0.4)
    run.click_mm(seed[0] + radius, seed[1])
    type_field(run, r, name, "distance1", "30")
    type_field(run, r, name, "quantity2", "1")
    time.sleep(0.4)
    if not ok_dialog(run, r, name):
        r.check(False, "OK did not close the dialog")
        return
    run.park()
    shot2, origin2, path2 = run.shot("step_11_pattern", settle=0.6)
    r.screenshots.append(path2)
    copies = [(seed[0] + 15.0, seed[1]), (seed[0] + 30.0, seed[1])]
    cov = [run.circle_at(shot2, origin2, c, radius) for c in (seed, *copies)]
    r.check(all(c >= 0.85 for c in cov), f"a pattern of three circles along X ({[round(c, 2) for c in cov]})")
    rects = [rect for rs in run.badges_of("pattern").values() for rect in rs]
    ok, counts = badge_drawn(shot2, origin2, rects)
    r.check(len(rects) == 1 and ok, f"its badge is drawn ({counts})")
    dof2, text2 = run.dof(shot2, origin2)
    run.click_mm(copies[0][0] + radius, copies[0][1])
    time.sleep(0.3)
    r.note(f"selected (probe, a note): {run.selection()}")
    press("delete")
    time.sleep(0.6)
    run.park()
    shot3, origin3, path3 = run.shot("step_11_copy_deleted", settle=0.6)
    r.screenshots.append(path3)
    left = [count_in(shot3, origin3, rect, is_badge_grey) for rect in rects]
    r.check(bool(rects) and all(n <= 3 for n in left) and not run.badges_of("pattern"), f"the pattern badge goes ({left} badge-grey pixels where it was) (U36)")
    r.check(run.circle_at(shot3, origin3, copies[0], radius, 1) <= 0.2, "the deleted copy is gone")
    r.check(run.circle_at(shot3, origin3, copies[1], radius) >= 0.85 and run.circle_at(shot3, origin3, seed, radius) >= 0.85, "the other copy and the seed stay")
    dof3, text3 = run.dof(shot3, origin3)
    r.check(dof2 is not None and dof3 is not None and dof3 > dof2, f"the other copy is free geometry: the degrees of freedom rose ('{text2}' to '{text3}')")
    confirm_rows(run.results, 11)


def step_12(run: SketchRun) -> None:
    r = run.begin("12", "Finish Sketch; Ctrl+S; Ctrl+N; Ctrl+O; double-click Sketch1 in the Browser", STEP_TEXT[12])
    run.click_at(run.away())
    press("esc")
    if not run.entities():
        draw_line(run, [(-30.0, 10.0), (20.0, 25.0)])
    before = {eid: info.get("type") for eid, info in run.entities().items()}
    shapes_mm = {}  # each entity's points in sketch mm: after reopening they are looked for wherever the camera puts them
    for eid, info in run.entities().items():
        if info.get("type") == "line":
            shapes_mm[eid] = ("line", [run.to_mm(info["points"]["start"]), run.to_mm(info["points"]["end"])])
        elif info.get("samples"):
            shapes_mm[eid] = ("curve", [run.to_mm(p) for p in info["samples"]])
        else:
            shapes_mm[eid] = ("point", [run.to_mm(p) for p in info["points"].values()])
    constraints_before = sorted(((run.sketch() or {}).get("constraint_types") or {}).values())
    run.park()
    shot0, origin0, path0 = run.shot("step_12_before_finish", settle=0.5)
    r.screenshots.append(path0)
    finish = run.toolbar().get("finish")
    if not finish:
        r.check(False, "no Finish Sketch button")
        return
    run.click_rect(finish)
    run.wait_sketch(False)
    time.sleep(0.8)
    shot1, origin1, path1 = run.shot("step_12_finished", settle=0.6)
    r.screenshots.append(path1)
    accent = fraction_near(crop(shot1, origin1, finish).convert("RGB"), ACCENT, 30)
    tabs = run.toolbar().get("tabs") or {}
    solid = tabs.get("Solid")
    reading = ocr_best(crop(shot1, origin1, solid, pad=2), "Solid", scales=(2, 3)) if solid else ""
    r.check(accent < 0.15 and text_matches(reading, "Solid", 0.7), f"Finish Sketch: the button is gone and the Solid tab is back (accent fraction {accent:.2f} where it was; tab OCR '{reading}')")
    target = Path(tempfile.gettempdir()) / f"jjcad_handson_p2c5_{int(time.time())}.jjcad"
    pyautogui.hotkey("ctrl", "s")
    dialog = _find_dialog("Save project as", timeout=5.0)
    if dialog is None:
        r.check(False, "the Save As dialog did not appear")
        return
    time.sleep(0.5)
    pyautogui.typewrite(str(target), interval=0.01)
    pyautogui.press("enter")
    deadline = time.time() + 10
    while time.time() < deadline and not target.exists():
        time.sleep(0.2)
    r.check(target.exists(), f"the file was written ({target.name})")
    run.saved = target
    if target.exists():
        try:
            with zipfile.ZipFile(target) as archive:
                manifest = json.loads(archive.read("manifest.json"))
            r.note(f"the file's manifest says schema_version {manifest.get('schema_version')} (a note; 8 expected)")
        except Exception as exc:  # noqa: BLE001 - a note, never a verdict
            r.note(f"the manifest could not be read: {exc!r}")
    time.sleep(0.8)
    pyautogui.hotkey("ctrl", "n")
    time.sleep(1.0)
    prompt = _find_dialog("Unsaved changes", timeout=1.0)
    r.check(prompt is None, "no prompt after saving: a new document")
    if prompt is not None:
        press("esc")
    shot2, origin2, path2 = run.shot("step_12_new_document", settle=0.6)
    r.screenshots.append(path2)
    pyautogui.hotkey("ctrl", "o")
    dialog = _find_dialog("Open", timeout=5.0)
    if dialog is None:
        r.check(False, "the Open dialog did not appear")
        return
    time.sleep(0.5)
    pyautogui.typewrite(str(target), interval=0.01)
    pyautogui.press("enter")
    rows = run.app.wait_for("browser_sketches", True, timeout=10.0) or {}
    time.sleep(1.0)
    run.app.activate()
    rows = run.app.read().get("browser_sketches") or {}
    row = rows.get("Sketch1")
    if not row:
        r.check(False, f"no Sketch1 in the Browser after opening ({list(rows)})")
        return
    pyautogui.moveTo(row[0] + row[2] // 2, row[1] + row[3] // 2, duration=0.2)
    pyautogui.click(clicks=2, interval=0.12)
    run.wait_sketch(True)
    time.sleep(1.0)
    run.park()
    shot3, origin3, path3 = run.shot("step_12_reopened", settle=0.8)
    r.screenshots.append(path3)
    after = run.entities()
    r.note(f"entities before saving {len(before)}, after reopening {len(after)}; constraints before {constraints_before}, after {sorted(((run.sketch() or {}).get('constraint_types') or {}).values())} (probe, a note)")

    def drawn_colour(c) -> bool:  # under-constrained blue, fully constrained white, a badge or a dimension on top
        return is_sketch_blue(c) or max(c[:3]) >= 150

    drawn = {}
    for eid, (kind, pts) in shapes_mm.items():
        screen = [run.at(*q) for q in pts]
        if kind == "line":
            drawn[eid] = coverage(shot3, origin3, screen[0], screen[1], predicate=drawn_colour)
        else:
            drawn[eid] = samples_blue(shot3, origin3, screen, 2, drawn_colour)
    poor = {eid: round(v, 2) for eid, v in drawn.items() if v < 0.8}
    r.check(bool(drawn) and not poor, f"every entity of the saved sketch is drawn where it was after reopening ({len(drawn)} entities looked for at their saved positions in mm; under 0.8 of their points drawn: {poor})")
    r.check(len(after) == len(before), f"the same number of entities is back ({len(before)} saved, {len(after)} reopened; probe)")


ALL_STEPS = {0: step_0, 1: step_1, 2: step_2, 3: step_3, 4: step_4, 5: step_5, 6: step_6, 7: step_7, 8: step_8, 9: step_9, 10: step_10, 11: step_11, 12: step_12}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Phase 2 chunk 5 hands-on check")
    parser.add_argument("--steps", default="", help="comma-separated steps to run (default: 0 to 12; step 0 always runs first)")
    parser.add_argument("--no-countdown", action="store_true")
    args = parser.parse_args(argv)
    wanted = [int(s) for s in args.steps.split(",") if s.strip()] or list(ALL_STEPS)
    if 0 not in wanted:
        wanted = [0, *wanted]
    wanted = [n for n in wanted if n in ALL_STEPS]
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True)
    results: list[Result] = []
    notes: list[str] = []
    screen = pyautogui.size()
    notes.append(f"Screen {screen.width} x {screen.height}; pyautogui fail-safe on (top-left corner aborts).")
    if caps_lock_on():
        pyautogui.press("capslock")
        time.sleep(0.2)
        notes.append("Caps Lock was on at the start and was switched off for the run.")
    notes.append("Confirm rows are NEEDS-HUMAN by design: " + CONFIRM_TEXT + ".")
    notes.append("The app is launched without --sample; step 0 opens the sketch and zooms in, and each step takes its own geometry back with Ctrl+Z at its start; step 12 saves what step 11 left and reopens it.")
    notes.append("Verdict rules (STATUS.md, the p2c4 rules): a modify dialog that must be scrolled in the Command panel is a FAIL of its step; any use of View > Reset layout is a FAIL of that step; the window must stay on the screen.")
    try:
        app = App([], "plain")
        try:
            app.wait_ready()
            app.activate()
            if not args.no_countdown:
                countdown(5)
                app.activate()  # a second click on the title bar straight after the first would be a double-click (maximize)
            time.sleep(0.6)
            run = SketchRun(app, results)
            run.base_undo = None
            for number in wanted:
                try:
                    ALL_STEPS[number](run)
                except pyautogui.FailSafeException:
                    raise
                except Exception as exc:  # noqa: BLE001 - one broken step must not stop the report
                    r = run.current if run.current is not None and run.current.step == str(number) else run.begin(str(number), "", STEP_TEXT[number])
                    r.human(f"the step could not be completed by the script: {exc!r}")
                    if run.app.read().get("marking_menu") or run.app.read().get("command_search") or run.app.read().get("popup_menu"):
                        pyautogui.press("esc")
                step_result = next((x for x in reversed(results) if x.step == str(number)), None)
                if step_result is not None:
                    fit_check(run, step_result, str(number))
            notes.extend(run.notes)
        finally:
            app.close()
    except pyautogui.FailSafeException:
        notes.append("ABORTED by the mouse fail-safe (top-left corner).")
    report = write_report(results, notes, OUT_DIR, "Phase 2 chunk 5 (p2c5)")
    print(f"report: {report}")
    for r in results:
        print(f"step {r.step}: {r.verdict}")
    return 0


_ = (Image, window_fits, is_amber_line, dashed_coverage)  # kept importable for the later steps


if __name__ == "__main__":
    sys.exit(main())
