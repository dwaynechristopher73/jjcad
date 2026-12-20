"""Phase 2 chunk 6 hands-on steps, the Phase 2 gate (docs/PHASE2-PLAN.md, "Hands-on steps (p2c6, the Phase 2
gate)"; chunk 6 item X9; ROADMAP's Phase 2 hands-on check), performed with real mouse and keyboard input under the
input guard and judged from screenshot pixels, the text of Qt controls read through UI Automation, and the files the
app writes; the Confirm rows are NEEDS-HUMAN with "confirm against Fusion if available, else accept the stated
expectation". The probe (``JJCAD_HANDSON_RECTS``) only says where things are, and gives the window's last solve time
as a figure for the report (the status bar shows none).

The steps build on each other, from a new document: the bracket of ``tests/ui/sketch/test_phase2_acceptance.py``
drawn and fully dimensioned (1) and widened (2), its DXF round trip into a new document (3), the card holder drawn
beside it, filleted and fully dimensioned (4), its SVG drawn by Qt's SVG renderer in a separate process (5), and the
document saved and reopened (6).

Steps 7 to 20 are chunk 6's hands-on checklist (``docs/status/phase-2-chunk-6-checklist.md``, its steps 1 to 7 and 9 to
15; item X18, decision 180: Claude Code runs it, not Dwayne): 7 to 13 build on each other in one document as the
checklist's 1 to 7 do (the notch's profile, Change Active Units, S120's millimetres, Insert DXF and Insert SVG with no
sketch open, Export DXF and SVG, Open a DXF), and 14 to 20 each start a new document (Trim, Fillet, Break, Scale, Move on
the phase-close pass's fixes; imports and dimensions; dialogs and Parameters). The Fusion questions the checklist asks
are Confirm rows (decision 180: the research assistant's, not steps).

Every check has a view (decision 47, X18: p2c5's run and report): a screenshot with the expected view written beside it,
the script's pixel, UI Automation and OCR verdicts its first pass only. A Claude Code session reads every view, writes
what it sees and PASS or FAIL into a ``seen.json``, and ``--finalize`` writes the final report from it.

Run with ``python tools/handson_check.py --chunk p2c6`` (``--steps 14,15`` re-runs some steps, keeping the other steps'
views and verdicts from the last run's ``views.json``: a step that builds on others is re-run with them; the idle-input wait first, decision 215),
then ``python tools/handson_check.py --chunk p2c6 --finalize <seen.json>`` (no app). The report goes to
``handson_out/p2c6/REPORT.md``, each view checked against its hands-on golden.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import math
import re
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

import numpy as np
import pyautogui
from PIL import Image

from handson import p2c5, views
from handson.driver import (
    App,
    crop,
    fresh_out_dir,
    ocr_best,
    OUT_ROOT,
    OutsideApp,
    region_diff,
    Result,
    start_input,
    text_matches,
    unguard_input,
)
from handson.p2c1 import _find_dialog, blue_near, coverage, is_sketch_blue
from handson.p2c4 import draw_line, press, typed
from handson.p2c5 import REPO, SketchRun as _P5Run

OUT_DIR = OUT_ROOT / "p2c6"

# The bracket (mm, the origin at its lower left corner) and its dimensions, as tests/ui/sketch/test_phase2_acceptance.py
# draws them: (what, the clicks that pick, where the text goes, the value typed)
OUTLINE = [(0, 0), (80, 0), (80, 20), (20, 20), (20, 60), (0, 60)]
HOLES = [(45, 10), (65, 10)]
HOLE_R = 4.0
SLOT = ((10, 32), (10, 48))
SLOT_R = 3.0
BRACKET_DIMENSIONS = [
    ("L1", [(40, 0)], (25, -10), "80"),
    ("L2", [(80, 10)], (92, 5), "20"),
    ("L3", [(60, 20)], (65, 30), "60"),
    ("L4", [(20, 45)], (30, 50), "40"),
    ("hole 1", [(HOLES[0][0] - HOLE_R, HOLES[0][1])], (40, 32), "8"),
    ("hole 1 above the bottom", [HOLES[0], (25, 0)], (52, 4), "10"),
    ("hole 1 from the upright", [HOLES[0], (20, 30)], (32, 14), "25"),
    ("hole 2", [(HOLES[1][0] + HOLE_R, HOLES[1][1])], (88, 32), "8"),
    ("hole 2 above the bottom", [HOLES[1], (72, 0)], (74, 4), "10"),
    ("hole 2 from the right", [HOLES[1], (80, 15)], (74, 16), "15"),
    ("slot width", [(SLOT[1][0], SLOT[1][1] + SLOT_R)], (-8, 52), "3"),
    ("slot length", [(10, 40)], (-8, 40), "16"),
    ("slot from the upright", [SLOT[0], (20, 25)], (15, 25), "10"),
    ("slot above the foot", [SLOT[0], (35, 20)], (30, 26), "12"),
]
BRACKET_FREEDOM = 14  # the outline 4 (the corner above the origin tied upright to it), each hole 3, the slot 4
WIDER = 100  # step 2's width: everything right of the origin's side moves 20 mm right, the foot's top keeping its 60

# The card holder, left of the origin (both sketches lie on XY; the bracket is right of it, and the ViewCube sits over the
# canvas's top right corner): 90 x 55 from (-100, 10), a thumb notch 10 deep with an R10 end, four R5 corners. The clicks
# before the press-drag tangent arc, the arc, the clicks after it; the two sides that take only a snap's constraint (the
# closing side, the side leaving the arc) get Horizontal/Vertical
CARD = [(-100, 10), (-10, 10), (-10, 65), (-45, 65), (-45, 55)]
CARD_ARC = ((-45, 55), (-65, 55))
CARD_AFTER_ARC = [(-65, 65), (-100, 65), (-100, 10)]
CARD_HV = [(-100, 35), (-65, 60)]
CARD_FILLETS = [((-90, 10), (-100, 20)), ((-20, 10), (-10, 20)), ((-10, 55), (-20, 65)), ((-90, 65), (-100, 55))]
CARD_DIMENSIONS = [
    ("height", [(-70, 10), (-70, 65)], (-80, 72), "55"),
    ("width", [(-100, 40), (-10, 40)], (-55, 76), "90"),
    ("above the origin", [(0, 0), (-70, 10)], (-35, 3), "10"),
    ("left of the origin", [(0, 0), (-10, 40)], (-5, 30), "10"),
    ("notch radius", [(-55, 45)], (-55, 30), "10"),
    ("notch side", [(-45, 60)], (-38, 60), "10"),
    ("notch from the left", [(-65, 60), (-100, 40)], (-80, 50), "35"),
    ("right top", [(-30, 10), (-30, 65)], (-25, 40), "55"),
]
CARD_FREEDOM = 8  # after the two Horizontal/Vertical and the fillets (each fillet carries its R5 dimension)

STEPS = [
    (
        1,
        'New document, Create Sketch on XY. The script draws the bracket profile (an L outline from the origin, two 8 mm holes, an upright slot) with real clicks and dimensions every length with D, typing each value, until the label reads "Sketch1: Fully constrained" (UI Automation), the curves are the neutral colour of determined geometry and the Browser icon shows the padlock. The window\'s solve time is printed.',
    ),
    (
        2,
        "Double-click the 80 dimension, type 100, Enter: the whole profile updates (the bottom and the foot reach 100, the right side and hole 2 move with it, the old right side is gone) and it stays fully constrained.",
    ),
    (
        3,
        "Right-click Sketch1 in the Browser, Export DXF, OK, save to a temporary file; Ctrl+N, Don't Save; Insert DXF on the Solid tab, click XY, choose the file, OK: the same profile appears (every curve where step 2 left it), in a new sketch left closed; the slot's centreline comes back as construction (decision 167).",
    ),
    (
        4,
        'Create Sketch on XY; draw the card-holder outline (lines with a press-drag Tangent Arc for the thumb notch), Horizontal/Vertical on its closing side and the side leaving the arc, Fillet R5 at the four corners, and dimension it until the label reads "Sketch2: Fully constrained".',
    ),
    (
        5,
        "File > Export SVG, OK, save to a temporary file: the file draws as the same outline (Qt's SVG renderer, in place of a browser) at its true size, 92 x 57 mm with its 1 mm margin.",
    ),
    (6, "Finish Sketch, Ctrl+S to a file, Ctrl+N: no prompt; Ctrl+O the file: the two sketches are there."),
    (
        7,
        "Checklist step 1 (X11, decision 170). Ctrl+N, Create Sketch, XY; L the card's corners (-100, 10), (-10, 10), (-10, 65), (-45, 65), (-45, 55), a press-drag from there to (-65, 55) (a half-circle arc dipping to y = 45), then (-65, 65), (-100, 65), (-100, 10); Esc: the card is shaded light grey; the notch is not: above the arc, between its two straight sides, the dark background and the grid, and the half circle below the arc's ends is background too.",
    ),
    (
        8,
        "Checklist step 2 (X2). In the Browser, rest on Units: mm: a ruler button at the row's right end; click it, Inch, OK: the row reads Units: in and nothing on the canvas moves. D on the card's bottom line, placed: it reads about 3.54 (90 mm). Ctrl+Z twice: the dimension goes, then the row reads Units: mm again.",
    ),
    (
        9,
        "Checklist step 3 (S120). Inch again; a new line, dimensioned with D and Enter without typing; Change Parameters: the dimension's expression reads its millimetres written out (about 40.0 mm), not a bare number in inches; back to mm afterwards.",
    ),
    (
        10,
        "Checklist step 4 (X4; DX1, DX2, DX23). Finish Sketch; Solid tab, Insert DXF, XY, Select DXF File..., tests\\data\\r12_bracket.dxf, OK: Insert Mode starts at Single Sketch; the bracket's curves arrive in the Fix green, their ends joined without badges; the new sketch is left closed, listed in the Browser; the status bar says how many curves came in and that the file has no units. Insert DXF again and Esc before OK: nothing added, no new sketch, no new timeline step.",
    ),
    (
        11,
        "Checklist step 5 (X7; DX24, DX25). Solid tab, Insert SVG: the file selection opens first; tests\\data\\insert_flag.svg, then XY: a manipulator on the flag. Horizontal Flip mirrors it about its own box centre and a Z Angle typed afterwards turns the mirrored flag; the Y arrow dragged up makes Y Distance smaller; OK: the curves arrive fixed in a new sketch, left closed.",
    ),
    (
        12,
        "Checklist step 6 (X5, X8). Right-click Sketch1 in the Browser, Export DXF..., OK, a file; with Sketch1 still selected, Export SVG on the Quick Access bar: its Sketch box shows Sketch1; OK, a file: both written, and the SVG draws the card holder's outline at its true size, 92 x 57 mm with its 1 mm margin (Qt's SVG renderer in place of a browser).",
    ),
    (
        13,
        "Checklist step 7 (X4). Ctrl+O (Don't Save), the DXF exported in step 12: a new document with one sketch on XY holding the same outline, fixed (green).",
    ),
    (
        14,
        "Checklist step 9 (X12, decision 174). Ctrl+N, Create Sketch, XY; L (-40, 0), (-10, 0), a press-drag down to (0, -10) (a quarter arc turning right); Esc; L (-5, 5), (-5, -15); Esc. T, rest on the arc right of the short line, about (-1.3, -5): only the piece from the line to the arc's end turns red, the rest stays blue; the click removes that piece and the arc from the corner to the line keeps its curve down to the right.",
    ),
    (
        15,
        "Checklist step 10 (X13, decision 177). Ctrl+N, Create Sketch, XY; L (0, 0), (40, 0), (40, 40), Esc; F, the bottom line at (35, 0), the right line at (40, 5), 20, Enter: an R20 arc rounds the corner, the bottom line ending at (20, 0) and the right line starting at (40, 20). Two lines that do not meet, (0, -20) to (20, -20) and (30, -15) to (30, 10); F, both: refused, 'The lines do not meet: the fillet would touch ... beyond its near end, and Fillet does not lengthen a line' (decision 178).",
    ),
    (
        16,
        "Checklist step 11 (X14). Ctrl+N, a sketch: a circle at (0, 0) of radius 10; a line from (-8, 10) to (8, 10) touching its top; a line from (0, -10) to (30, -10) leaving its bottom; a line from (5, -15) to (5, 15); a Tangent constraint between each level line and the circle. Break, the circle: 'Broke this circle into 3 pieces', cut where the upright line crosses it twice and at the bottom, not at the top where the short line only touches.",
    ),
    (
        17,
        "Checklist step 12 (X15). Ctrl+N, a sketch: L (-30, 10) to (10, 10) and a press-drag tangent arc curving down and round; Esc; O on the line (its chain of two), above it, 2, OK; Scale: the arc alone, Point the sketch origin, 0.5, OK: 'Scaled this arc by 0.5 about the sketch origin' and nothing removed; the line still meets the arc and follows it; the offset copies follow, 2 mm out.",
    ),
    (
        18,
        "Checklist step 13 (X15). Ctrl+N, a sketch: L (-45, 40) to (-25, 40); D from the sketch origin to the line's left end, a vertical 40; the line, M, Translate, Y Distance 10, OK: refused, 'This line cannot move that way: its constraints hold it where it is', nothing moves. With X Distance 10 instead the line moves 10 mm right, its length kept.",
    ),
    (
        19,
        "Checklist step 14 (X16, decision 176). Ctrl+N; Solid tab, Insert DXF, XY, tests\\data\\no_units.dxf, Units in, OK; double-click the new sketch: 'Sketch1: Fully constrained' (it holds an elliptical arc). A new sketch: two lines; D on the first, 40; D on the second, d1 (it reads fx: 40); d1's text and Del: 'd2 used d1 and now holds its value, 40 mm' and d2 reads 40 without fx:; Ctrl+Z: d1 back and d2 fx: 40 again. Fusion's own behaviour here (U78) is the research assistant's question, not a step (decision 180).",
    ),
    (
        20,
        "Checklist step 15 (X17). S, units, Enter; Inch; Esc; again with a click on the canvas; again inside a sketch; Export DXF on the app bar, a click inside its dialog, Esc; Export SVG, Esc: each dialog closes on the first Esc and nothing changes (Units: mm, no file asked for). With no sketch open: Insert SVG, insert_flag.svg, XY; Ctrl+Z: the dialog closes and the sketch is gone; Ctrl+Y: nothing comes back. Change Parameters, Add, w, Tab, 25, Enter: Unit mm, Value 25; Change Active Units to Inch: Unit mm still and Value 0.9843, the design's inches (F16, decision 278); a new parameter v typed 25 reads Unit in, Value 25 (N7, decision 179).",
    ),
]
STEP_TEXT = dict(STEPS)
STEP_TITLES = {
    1: "The bracket, fully dimensioned", 2: "The bracket widened", 3: "The DXF round trip", 4: "The card holder", 5: "Export SVG", 6: "Save and reopen",
    7: "Checklist 1: the notch's profile", 8: "Checklist 2: Change Active Units", 9: "Checklist 3: S120's millimetres", 10: "Checklist 4: Insert DXF with no sketch open",
    11: "Checklist 5: Insert SVG", 12: "Checklist 6: Export DXF and Export SVG", 13: "Checklist 7: Open a DXF", 14: "Checklist 9: Trim an arc turning right",
    15: "Checklist 10: Fillet keeps to the corner", 16: "Checklist 11: Break at a touch and a junction", 17: "Checklist 12: Scale an offset source alone",
    18: "Checklist 13: a held move", 19: "Checklist 14: imports and dimensions", 20: "Checklist 15: dialogs and Parameters",
}  # fmt: skip
TITLE = "Phase 2 chunk 6 (p2c6, the Phase 2 gate and chunk 6's checklist)"
CONFIRM = [
    ("DX1", 3, "Insert DXF's Insert Mode starts at Single Sketch"),
    ("DX2", 3, "the inserted lines, arcs and circles arrive Fix-constrained (green), their ends joined without badges"),
    ("DX23", 3, "with no sketch active, Insert DXF's OK leaves the new sketch closed (decision 169)"),
    (
        "S120",
        9,
        "a dimension created with Enter or Esc in an inch design writes its measured millimetres (40.0 mm), not the document's inches; whether Fusion writes the inch value is for the research assistant",
    ),
    (
        "DX24",
        11,
        "Insert SVG's flips mirror the geometry about its box centre before Z Angle's turn, and the Y arrow dragged up lowers Y Distance (decision 169)",
    ),
    ("DX25", 11, "Insert SVG opens the file selection first (the current help; decision 169)"),
    ("U79", 15, "Fillet refuses two lines that do not meet rather than lengthening them (decision 178; backlog row P35 if Fusion lengthens or trims them)"),
    (
        "U78",
        19,
        "a dimension another expression names, removed by Delete, leaves the dependent its value and the message names it (decision 176); Fusion's behaviour is the research assistant's question (decision 180)",
    ),
]
CONFIRM_TEXT = "confirm against Fusion if available, else accept the stated expectation"


def is_neutral(colour) -> bool:
    """The neutral colour of determined geometry (light grey, no hue)."""
    r, g, b = colour[:3]
    return min(r, g, b) >= 180 and max(r, g, b) - min(r, g, b) <= 20


def is_drawn(colour) -> bool:
    """Any curve's colour (blue, green, neutral, the selection), not the canvas background or its grid."""
    r, g, b = colour[:3]
    return max(r, g, b) >= 110 and (max(r, g, b) - min(r, g, b) >= 40 or min(r, g, b) >= 150)


def to_screen(sketch: dict, x: float, y: float) -> tuple[int, int]:
    """Sketch millimetres to a screen point, from the probe's origin and its 100 mm points (the plane seen straight on)."""
    o, ex, ey = sketch["origin"], sketch["x100"], sketch["y100"]
    return (round(o[0] + (ex[0] - o[0]) * x / 100 + (ey[0] - o[0]) * y / 100), round(o[1] + (ex[1] - o[1]) * x / 100 + (ey[1] - o[1]) * y / 100))


def near(shot, origin, point, predicate, radius: int = 2) -> bool:
    image = shot.convert("RGB")
    for dx in range(-radius, radius + 1):
        for dy in range(-radius, radius + 1):
            x, y = point[0] - origin[0] + dx, point[1] - origin[1] + dy
            if 0 <= x < image.width and 0 <= y < image.height and predicate(image.getpixel((x, y))):
                return True
    return False


def curve_share(run, shot, origin, info: dict, predicate) -> float:
    """The share of an entity's drawn path (the probe's points: a line's ends, a curve's samples) in ``predicate``'s colour."""
    points = info.get("points") or {}
    if info.get("type") == "line":
        return coverage(shot, origin, points["start"], points["end"], predicate=predicate)
    samples = info.get("samples") or []
    return sum(near(shot, origin, p, predicate) for p in samples) / len(samples) if samples else 0.0


def segments(pieces) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Lines as they are and circles or arcs ``(centre, r, a0, a1)`` as short chords, in sketch millimetres."""
    out = []
    for piece in pieces:
        if len(piece) == 2:
            out.append(piece)
            continue
        (cx, cy), radius, a0, a1 = piece
        pts = [(cx + radius * math.cos(a0 + (a1 - a0) * i / 8), cy + radius * math.sin(a0 + (a1 - a0) * i / 8)) for i in range(9)]
        out += list(zip(pts, pts[1:]))
    return out


def bracket_pieces(width: float) -> list:
    """The bracket's curves once its bottom is ``width`` long (step 2), as ``segments`` takes them: the foot's top keeps
    its 60, so the upright's inner side stands at ``width - 60`` and hole 1 (25 from it) and the slot (10 inside it) move
    with it; hole 2 keeps its 15 from the right side."""
    inner = width - 60
    outline = [(0, 0), (width, 0), (width, 20), (inner, 20), (inner, 60), (0, 60)]
    sides = list(zip(outline, outline[1:] + outline[:1]))
    holes = [((inner + 25, 10), HOLE_R, 0.0, 2 * math.pi), ((width - 15, 10), HOLE_R, 0.0, 2 * math.pi)]
    x = inner - 10
    slot = [
        ((x - SLOT_R, 32), (x - SLOT_R, 48)),
        ((x + SLOT_R, 32), (x + SLOT_R, 48)),
        ((x, 32), SLOT_R, math.pi, 2 * math.pi),
        ((x, 48), SLOT_R, 0.0, math.pi),
    ]
    return sides + holes + slot


def card_pieces() -> list:
    """The card holder as it is dimensioned: its lines between the fillets, the notch and the four R5 corners."""
    h = math.pi / 2
    return [
        ((-95, 10), (-15, 10)),
        ((-10, 15), (-10, 60)),
        ((-15, 65), (-45, 65)),
        ((-45, 65), (-45, 55)),
        ((-55, 55), 10.0, math.pi, 2 * math.pi),
        ((-65, 55), (-65, 65)),
        ((-65, 65), (-95, 65)),
        ((-100, 60), (-100, 15)),
        ((-15, 15), 5.0, -h, 0.0),
        ((-15, 60), 5.0, 0.0, h),
        ((-95, 60), 5.0, h, math.pi),
        ((-95, 15), 5.0, math.pi, 3 * h),
    ]


class GateRun(_P5Run):
    """p2c5's run (decision 47: a view per check, its expected view beside it, read by the session; X18) with the gate's
    own helpers."""

    def __init__(self, app: App, results: list[Result]) -> None:
        super().__init__(app, results)
        self.out_dir = OUT_DIR
        self.icon_free: Image.Image | None = None

    def mm(self, x: float, y: float) -> tuple[int, int]:
        return to_screen(self.sketch() or {}, x, y)

    def px_per_mm(self) -> float:
        sketch = self.sketch() or {}
        return math.dist(sketch["origin"], sketch["x100"]) / 100 if sketch.get("origin") else 0.0

    def dof_now(self) -> int | None:
        """The degrees of freedom the status bar's label reads (UI Automation); 0 when it reads Fully constrained."""
        text = self.control_text("status:sketch")
        if "fully constrained" in text.lower():
            return 0
        return self.dof_from_label(text)

    def rest(self) -> None:
        cx, cy, cw, ch = self.canvas()
        pyautogui.moveTo(cx + 12, cy + ch - 12, duration=0.2)  # the canvas's lower left corner: nothing is drawn there
        time.sleep(0.4)

    def file_view(self, r: Result, name: str, path: Path, expected: str) -> None:
        """A picture the script made itself (the SVG drawn by Qt), as a view to read; no golden holds it."""
        self._add_view(r, name, str(path.relative_to(REPO)), expected)

    def icon(self, shot, origin, name: str) -> Image.Image | None:
        row = (self.app.read().get("browser_sketches") or {}).get(name)
        return crop(shot, origin, [row[0], row[1], 22, row[3]]) if row else None

    def type_value(self, value: str) -> bool:
        """Type into the value box that opened (no click: it has the keyboard) and press Enter."""
        if self.app.wait_for("value_box", True, timeout=3.0) is None:
            return False
        time.sleep(0.2)
        pyautogui.typewrite(value, interval=0.03)
        pyautogui.press("enter")
        time.sleep(0.5)
        return True

    def dimension(self, picks, place, value: str) -> bool:
        """With the Dimension tool running: click the picks, then the text's place, and type the value."""
        for p in picks:
            self.click_mm(*p)
        target = self.clear_place(self.mm(*place))
        pyautogui.moveTo(*target, duration=0.2)
        time.sleep(0.3)
        pyautogui.click()
        return self.type_value(value)

    def clear_place(self, point: tuple[int, int]) -> tuple[int, int]:
        """A dimension text's place moved off the constraint badges and the dimension texts already placed (a badge is
        picked before a curve, a text before a point), in 8 px steps away from the nearest one."""
        sketch = self.sketch() or {}
        rects = [rect for rects in (sketch.get("badges") or {}).values() for rect in rects] + list((sketch.get("dimensions") or {}).values())
        x, y = point
        for _ in range(12):
            hit = [(rx + rw / 2, ry + rh / 2) for rx, ry, rw, rh in rects if rx - 8 <= x <= rx + rw + 8 and ry - 8 <= y <= ry + rh + 8]
            if not hit:
                break
            cx, cy = min(hit, key=lambda c: math.dist(c, (x, y)))
            length = math.dist((cx, cy), (x, y)) or 1.0
            dx, dy = ((x - cx) / length, (y - cy) / length) if math.dist((cx, cy), (x, y)) > 0 else (0.0, -1.0)
            x, y = round(x + 8 * dx), round(y + 8 * dy)
        if (x, y) != tuple(point):
            self.current.note(f"a dimension text's place moved from {tuple(point)} to {(x, y)}, clear of a badge or a text")
        return (x, y)

    def save_as(self, title: str, target: Path) -> bool:
        """The native file dialog named ``title``: the full path typed, Enter, the file awaited."""
        if _find_dialog(title, timeout=5.0) is None:
            return False
        time.sleep(0.5)
        pyautogui.typewrite(str(target), interval=0.01)
        pyautogui.press("enter")
        deadline = time.time() + 10
        while time.time() < deadline and not target.exists():
            time.sleep(0.2)
        time.sleep(0.5)
        return target.exists()


WHEEL_NOTCH = 1.15  # the app's zoom factor a wheel notch (jjcad.ui.viewer.scene.WHEEL_ZOOM_STEP)


def _probe_moved(read, before, timeout: float = 1.5):
    """What ``read()`` gives once it differs from ``before``, the probe having caught up with the input just sent, or
    its last reading after ``timeout`` seconds (the input changed nothing)."""
    deadline = time.monotonic() + timeout
    now = read()
    while now == before and time.monotonic() < deadline:
        time.sleep(0.1)
        now = read()
    return now


def _pan_to_middle(run: GateRun, centre, middle) -> None:
    """``centre`` (sketch millimetres) brought to the canvas middle by middle-button drags, each pressed and let go well
    inside the canvas, a third of it at most a drag: the point itself may stand off the canvas, where a press would be
    another program's (the input guard stopped S80's run there, S83)."""
    _cx, _cy, cw, ch = run.canvas()
    for _ in range(8):
        at = run.mm(*centre)
        dx, dy = middle[0] - at[0], middle[1] - at[1]
        if abs(dx) <= 2 and abs(dy) <= 2:
            return
        step = (max(-cw // 3, min(cw // 3, dx)), max(-ch // 3, min(ch // 3, dy)))
        start = (middle[0] - step[0] // 2, middle[1] - step[1] // 2)
        run.drag(start, (start[0] + step[0], start[1] + step[1]), button="middle", steps=10)
        _probe_moved(lambda: run.mm(*centre), at)
        time.sleep(0.2)


NAVIGATION_STRIP = 54  # px at the canvas's foot that the navigation bar stands in (driver.part_mask leaves the same out)


def frame(run: GateRun, r: Result, centre, span_mm: float) -> None:
    """Pan ``centre`` to the middle of the canvas's free part, the part above the navigation bar, then zoom there with
    the wheel, notch by notch, until about ``span_mm`` fills that part's height: where the script works, nothing judged.
    The whole canvas was framed until chunk 6b item N22's whole runs: once `frame` reached its aim, a dimension line, a
    badge and a click's place stood on the navigation bar (p2c6 steps 8 and 15, p2c6b step 23). The wheel over the middle keeps the point under it, and a
    last drag takes up what was left. Each notch waits for the probe to show its scale: read at once, the scale was the
    one before the notch, the wheel was taken to turn the wrong way and every frame fell short of its aim, at a cap of
    16 notches (S43, S55, S83; decision 209 mends it with chunk 6b item N22, where every view moves once)."""
    cx, cy, cw, ch = run.canvas()
    free = ch - NAVIGATION_STRIP
    middle = (cx + cw // 2, cy + free // 2)
    target = free / span_mm
    _pan_to_middle(run, centre, middle)
    sign = 1
    for _ in range(60):
        scale = run.px_per_mm()
        if not scale or abs(math.log(scale / target)) <= math.log(WHEEL_NOTCH) / 2:  # within half a notch of the aim
            break
        zoom_in = scale < target
        run.wheel(sign if zoom_in else -sign, at=middle)
        after = _probe_moved(run.px_per_mm, scale)
        if after == scale:  # the wheel moved nothing
            break
        if (after > scale) != zoom_in:  # this wheel zooms the other way
            sign = -sign
    _pan_to_middle(run, centre, middle)
    time.sleep(0.4)
    r.note(f"framed: {run.px_per_mm():.2f} px a millimetre (aimed at {target:.2f}), the point {centre} mm brought to the middle of the canvas above the navigation bar")


def create_sketch_on_xy(run: GateRun, r: Result) -> bool:
    if not run.click_toolbar_button("sketch.create"):
        return False
    planes = run.app.wait_for("origin_planes", True, timeout=4.0) or {}
    # the planes' squares move while the camera turns to show them (from a view turned face on, as a sketch's or a
    # standard view's): the probe's square read again once it has held still
    for _ in range(12):
        time.sleep(0.25)
        again = run.app.read().get("origin_planes") or {}
        if again.get("XY") == planes.get("XY"):
            break
        planes = again
    if "XY" not in planes:
        r.check(False, f"no XY square to click ({sorted(planes)})")
        return False
    run.click_at(planes["XY"])
    if run.wait_sketch(True) is None:
        run.fail(r, "no_sketch", f"the sketch did not start (the XY square clicked at {planes['XY']}; the probe's planes {planes})")
        return False
    time.sleep(0.6)
    return True


def press_drag_arc(run: GateRun, start, end) -> None:
    """With the Line tool's chain at ``start``: pressed there and dragged to ``end``, a tangent arc. The press waits out
    Windows' double-click time first: a press on the point just clicked, sooner, is a double-click, which ends the chain
    (the first real run lost its notch so)."""
    time.sleep(ctypes.windll.user32.GetDoubleClickTime() / 1000 + 0.2)
    run.drag(run.mm(*start), run.mm(*end), steps=10)
    time.sleep(0.3)


def draw_card(run: GateRun) -> None:
    """The card holder's outline with L: its lines and the press-drag tangent arc of the thumb notch, then Esc."""
    pyautogui.press("l")
    time.sleep(0.3)
    for point in CARD:
        run.click_mm(*point)
    press_drag_arc(run, *CARD_ARC)
    for point in CARD_AFTER_ARC:
        run.click_mm(*point)
    pyautogui.press("esc")
    time.sleep(0.3)


def dimension_all(run: GateRun, r: Result, plan, start: int) -> bool:
    """D, then each dimension of ``plan``; each must take one degree of freedom (the label read through UI Automation)."""
    pyautogui.press("d")
    time.sleep(0.3)
    seen, good = [], True
    for n, (what, picks, place, value) in enumerate(plan, start=1):
        typed = run.dimension(picks, place, value)
        dof = run.dof_now()
        seen.append(f"{what} {value}: {dof if dof is not None else '?'}")
        if not typed or dof != start - n:
            good = False
            r.check(False, f"the dimension '{what}' ({value}) {'opened no value box' if not typed else f'left {dof} degrees of freedom, not {start - n}'}")
    pyautogui.press("esc")
    time.sleep(0.3)
    r.note("degrees of freedom after each dimension: " + "; ".join(seen))
    return good


def confirm_rows(results: list[Result], step: int) -> None:
    for code, at_step, text in CONFIRM:
        if at_step == step:
            r = Result(f"Confirm {code}", f"after step {step}", text)
            r.human(CONFIRM_TEXT)
            results.append(r)


# ---------------------------------------------------------------------------
# steps
# ---------------------------------------------------------------------------


def step_1(run: GateRun) -> None:
    r = run.begin("1", "Create Sketch, XY; L, C and the slot; D and every value typed", STEP_TEXT[1])
    if not create_sketch_on_xy(run, r):
        return
    frame(run, r, (40, 30), 110)
    pyautogui.press("l")
    time.sleep(0.3)
    for n, corner in enumerate([*OUTLINE, OUTLINE[0]]):
        run.click_mm(*corner)
        if n == 0:
            time.sleep(0.8)  # resting on the origin, as a hand does: the dwell adds it to the inference set (400 ms)
    pyautogui.press("esc")
    time.sleep(0.3)
    pyautogui.press("c")
    time.sleep(0.3)
    for x, y in HOLES:
        run.click_mm(x, y)
        run.click_mm(x + HOLE_R, y)
    pyautogui.press("esc")
    time.sleep(0.3)
    if not run.click_toolbar_button("sketch.slot"):
        return
    time.sleep(0.3)
    for point in (SLOT[0], SLOT[1], (SLOT[1][0] + SLOT_R, SLOT[1][1])):
        run.click_mm(*point)
    pyautogui.press("esc")
    run.rest()
    shot, origin = run.view(
        r,
        "step_01_drawn",
        "Sketch1 on XY, framed: the bracket's L outline from the origin (a foot 80 long and 20 high, an upright 20 wide and 60 high), two small holes in the foot and an upright slot with round ends in the upright, every curve in the sketch blue of free geometry; the status bar's label reads 'Sketch1: 14 degrees of freedom'.",
        settle=0.6,
    )
    entities = (run.sketch() or {}).get("entities") or {}
    kinds = {k: sum(1 for i in entities.values() if i["type"] == k) for k in ("line", "circle", "arc")}
    r.check(
        kinds == {"line": 9, "circle": 2, "arc": 2},
        f"the outline, the holes and the slot are drawn: 9 lines (the slot's centreline among them), 2 circles, 2 arcs ({kinds})",
    )
    curves = {eid: info for eid, info in entities.items() if info.get("linetype") != "construction"}
    blue = {eid: curve_share(run, shot, origin, info, is_sketch_blue) for eid, info in curves.items()}
    r.check(blue and min(blue.values()) >= 0.6, f"every curve is free, drawn in the sketch blue (the least {min(blue.values(), default=0):.2f})")
    label = run.label_text(shot, origin)
    dof = run.dof_now()
    r.check(dof == BRACKET_FREEDOM, f"the label reads 'Sketch1: {BRACKET_FREEDOM} degrees of freedom' ('{label}')")
    if dof != BRACKET_FREEDOM:
        refs = (run.sketch() or {}).get("constraint_refs") or {}
        kinds = (run.sketch() or {}).get("constraint_types") or {}
        r.note("the constraints: " + "; ".join(f"{kinds.get(cid)} {refs[cid]}" for cid in sorted(refs) if kinds.get(cid) != "coincident"))
    run.icon_free = run.icon(shot, origin, "Sketch1")
    r.end_views()
    dimension_all(run, r, BRACKET_DIMENSIONS, BRACKET_FREEDOM)
    run.rest()
    shot2, origin2 = run.view(
        r,
        "step_01_constrained",
        "The bracket fully dimensioned: fourteen dimensions round it (80, 20, 60 and 40 on the outline; each hole's 8 and its 10 and 25 or 15 placing it; the slot's 3, 16, 10 and 12), every curve now the light grey of determined geometry; the label reads 'Sketch1: Fully constrained'; the Browser's Sketch1 icon shows the padlock.",
        settle=0.7,
    )
    label2 = run.label_text(shot2, origin2)
    r.check(text_matches(label2, "Sketch1: Fully constrained", 0.8), f"the label reads 'Sketch1: Fully constrained' ('{label2}')")
    entities = (run.sketch() or {}).get("entities") or {}
    neutral = {eid: curve_share(run, shot2, origin2, info, is_neutral) for eid, info in entities.items() if info.get("linetype") != "construction"}
    r.check(
        neutral and min(neutral.values()) >= 0.6, f"every curve is the neutral colour of determined geometry (the least {min(neutral.values(), default=0):.2f})"
    )
    locked = run.icon(shot2, origin2, "Sketch1")
    if run.icon_free is not None and locked is not None:
        r.check(
            region_diff(run.icon_free, locked) > 3.0, f"the Browser's icon changed to the padlock (mean difference {region_diff(run.icon_free, locked):.1f})"
        )
    else:
        r.check(False, "no Sketch1 row in the Browser to read the icon from")
    solve = (run.sketch() or {}).get("solve_ms")
    r.note(
        f"the window's last solve took {solve} ms (the probe's figure; the status bar shows no solve time; tests/ui/sketch/test_phase2_acceptance.py holds the 50 ms limit)"
    )
    confirm_rows(run.results, 1)


def step_2(run: GateRun) -> None:
    r = run.begin("2", "double-click the 80 dimension, type 100, Enter", STEP_TEXT[2])
    rect = ((run.sketch() or {}).get("dimensions") or {}).get("d1")
    if rect is None:
        r.check(False, "no d1 dimension text on screen to double-click")
        return
    x, y, w, h = rect
    pyautogui.moveTo(x + w // 2, y + h // 2, duration=0.2)
    pyautogui.click(clicks=2, interval=0.12)  # a zero-interval double-click is not seen as one by Windows
    if not run.type_value(str(WIDER)):
        r.check(False, "the double-click opened no value box")
        return
    run.rest()
    shot, origin = run.view(
        r,
        "step_02_wider",
        "The bottom dimension now reads 100: the bottom and the foot's top reach the new right side 20 mm further right, the upright, the slot and both holes moved right with it, nothing drawn where the old right side stood; still 'Sketch1: Fully constrained', every curve light grey.",
        settle=0.6,
    )
    label = run.label_text(shot, origin)
    r.check(text_matches(label, "Sketch1: Fully constrained", 0.8), f"still 'Sketch1: Fully constrained' ('{label}')")
    bottom = coverage(shot, origin, run.mm(0, 0), run.mm(WIDER, 0), predicate=is_neutral)
    right = coverage(shot, origin, run.mm(WIDER, 0), run.mm(WIDER, 20), predicate=is_neutral)
    hole = sum(near(shot, origin, run.mm(WIDER - 15 + HOLE_R * math.cos(a), 10 + HOLE_R * math.sin(a)), is_neutral) for a in (0.0, 1.57, 3.14, 4.71)) / 4
    old = coverage(shot, origin, run.mm(80, 2), run.mm(80, 18), predicate=is_drawn)
    r.check(bottom >= 0.6 and right >= 0.6, f"the bottom reaches {WIDER} and the right side stands there (coverage {bottom:.2f}, {right:.2f})")
    r.check(hole >= 0.75, f"hole 2 moved with the right side, 15 mm from it ({hole:.2f} of its rim drawn there)")
    r.check(old <= 0.25, f"the old right side at 80 is gone ({old:.2f} of it still drawn)")
    # the text moved with the longer side; read as every other dimension label is (the OCR where it reads, else the
    # glyph's pixels and the app's own text for the reader): the selected label stands on its dimension line, and the
    # OCR alone read '-noo-' for it in chunk 6b item N22's whole run
    run.reads(r, shot, origin, "d1", str(WIDER), f"the dimension reads {WIDER}")


def step_3(run: GateRun) -> None:
    r = run.begin("3", "Browser: right-click Sketch1, Export DXF, OK, a file; Ctrl+N, Don't Save; Insert DXF, XY, the file, OK", STEP_TEXT[3])
    target = run.app.data_dir / "p2c6_bracket.dxf"
    row = (run.app.read().get("browser_sketches") or {}).get("Sketch1")
    if not row:
        r.check(False, "no Sketch1 row in the Browser")
        return
    pyautogui.moveTo(row[0] + row[2] // 2, row[1] + row[3] // 2, duration=0.2)
    pyautogui.click(button="right")
    menu = run.app.wait_for("popup_menu", True, timeout=3.0) or {}
    action = (menu.get("actions") or {}).get("action:sketch.export_dxf")
    if action is None:
        r.check(False, f"the Browser's menu has no Export DXF ({sorted((menu.get('actions') or {}))})")
        pyautogui.press("esc")
        return
    x, y, w, h = action["rect"]
    pyautogui.moveTo(x + w // 2, y + h // 2, duration=0.2)
    pyautogui.click()
    ok = run.control("export_dxf_ok")
    if ok is None:
        r.check(False, "the Export DXF dialog did not open")
        return
    run.view(
        r,
        "step_03_export_dialog",
        "The Export DXF dialog open in the Command panel for Sketch1, right-clicked in the Browser: its settings and its OK and Cancel buttons, no sketch selector (the Browser's route exports the sketch right-clicked); the bracket still on the canvas.",
        settle=0.4,
    )
    r.end_views()
    run.click_control(ok)  # the Browser's route exports the sketch right-clicked: the dialog shows no sketch selector
    r.check(run.save_as("Export DXF", target), f"the DXF file was written ({target.name})")
    run.app.activate()
    shot0b, origin0b = run.app.screenshot()
    said = run.status_text(shot0b, origin0b)
    r.check(text_matches(said, f"Exported Sketch1 to {target.name}", 0.7), f"the status bar names Sketch1 and the file ('{said}')")
    pyautogui.hotkey("ctrl", "n")
    if _find_dialog("Unsaved changes", timeout=4.0) is None:
        r.check(False, "Ctrl+N asked nothing, though the bracket was never saved")
        return
    dont = run.control("unsaved_changes_dont_save", within="unsaved_changes")
    if dont is None:
        r.check(False, "the prompt has no Don't Save button")
        return
    run.click_control(dont)
    time.sleep(1.0)
    if not run.click_toolbar_button("sketch.insert_dxf"):
        return
    planes = run.app.wait_for("origin_planes", True, timeout=4.0) or {}
    if "XY" not in planes:
        r.check(False, f"Insert DXF with no sketch active shows no plane to pick ({sorted(planes)})")
        return
    run.click_at(planes["XY"])
    choose = run.control("insert_dxf_file")
    if choose is None:
        r.check(False, "the Insert DXF dialog has no file button")
        return
    run.click_control(choose)
    if _find_dialog("Select DXF File", timeout=5.0) is None:
        r.check(False, "the file selection did not open")
        return
    time.sleep(0.5)
    pyautogui.typewrite(str(target), interval=0.01)
    pyautogui.press("enter")
    time.sleep(1.0)
    run.app.activate()
    if run.app.wait_for("sketch", True, timeout=4.0) is None:
        r.check(False, "the file chosen on the picked plane made no sketch for the preview (chunk 6b item N30)")
        return
    time.sleep(1.2)  # the camera turns to look at the new sketch
    run.park()
    shot0c, origin0c = run.view(
        r,
        "step_03_insert_dialog",
        "A new document (the bracket gone); the Insert DXF dialog in the Command panel with the exported file chosen and the XY plane picked, Insert Mode reading Single Sketch (DX1); the exported bracket shown on XY in the preview blue before OK, in a new sketch that holds it, the camera turned square onto XY as for any sketch entered (chunk 6b item N30, Confirm row U108), the view fitted to it so the whole bracket fills the canvas's middle (F22).",
        settle=0.4,
    )
    shown = canvas_count(run, shot0c, origin0c, is_preview_blue)
    r.check(shown >= 40, f"the chosen drawing is shown on the canvas before OK ({shown} preview-blue pixels sampled on the canvas; N30)")
    mode = run.control_text("insert_dxf_mode")
    r.check(text_matches(mode, "Single Sketch", 0.8), f"Insert Mode reads Single Sketch ('{mode}')")
    insert = run.control("insert_dxf_ok")
    if insert is None:
        r.check(False, "the Insert DXF dialog has no OK")
        return
    run.click_control(insert)
    time.sleep(1.5)
    run.view(
        r,
        "step_03_inserted",
        "After OK: the bracket's curves drawn on XY, the new Sketch1 listed in the Browser and left closed (the Solid tab, no sketch being edited: DX23); the dialog gone.",
        settle=0.6,
    )
    r.check(run.app.read().get("sketch") is None, "OK left the new sketch closed: no sketch is being edited (DX23)")
    row = (run.app.read().get("browser_sketches") or {}).get("Sketch1")
    if not row:
        r.check(False, "the new document has no Sketch1 in the Browser")
        return
    pyautogui.moveTo(row[0] + row[2] // 2, row[1] + row[3] // 2, duration=0.2)
    pyautogui.click(clicks=2, interval=0.12)  # Edit Sketch: the camera turns to look at its plane
    if run.wait_sketch(True) is None:
        r.check(False, "a double-click on Sketch1 did not open it")
        return
    time.sleep(1.5)
    cx, cy, cw, ch = run.canvas()
    if run.right_click((cx + 12, cy + ch - 12)) is not None:  # Fit from the marking menu: the whole profile in view
        run.click_item("ne")
        time.sleep(1.5)
    run.rest()
    before = run.sketch() or {}
    shot3, origin3 = run.view(
        r,
        "step_03_round_trip",
        "Sketch1 opened and fitted: the same bracket as step 2 left it (100 wide, both holes and the slot in place), its curves in the Fix green with no joint badges, the slot's centreline dashed as construction (decision 167); the label reads 'Sketch1: Fully constrained'.",
        settle=0.6,
    )
    after = run.sketch() or {}
    if (before.get("origin"), before.get("x100")) != (after.get("origin"), after.get("x100")):
        r.note(f"the view still moved while the screenshot was taken (origin {before.get('origin')} then {after.get('origin')})")
    drawn = [coverage(shot3, origin3, run.mm(*a), run.mm(*b), samples=4, predicate=is_drawn) for a, b in segments(bracket_pieces(WIDER))]
    r.check(
        sum(d >= 0.5 for d in drawn) >= 0.9 * len(drawn),
        f"the same profile appears where step 2 left it: {sum(d >= 0.5 for d in drawn)} of {len(drawn)} pieces drawn",
    )
    entities = (run.sketch() or {}).get("entities") or {}
    construction = [eid for eid, info in entities.items() if info.get("linetype") == "construction"]
    r.check(
        len(entities) == 13 and len(construction) == 1,
        f"13 curves came back, one of them construction: the slot's centreline from the Construction layer (decision 167; {len(entities)} curves, construction {construction})",
    )
    label = run.label_text(shot3, origin3)
    r.check(text_matches(label, "Sketch1: Fully constrained", 0.8), f"the inserted geometry is fixed: 'Sketch1: Fully constrained' ('{label}')")
    finish = run.toolbar().get("finish")
    if finish:
        run.click_rect(finish)
        run.wait_sketch(False)
    confirm_rows(run.results, 3)


def step_4(run: GateRun) -> None:
    r = run.begin("4", "Create Sketch, XY; L with a press-drag tangent arc; H/V on two sides; Fillet R5 at four corners; D and every value typed", STEP_TEXT[4])
    if not create_sketch_on_xy(run, r):
        return
    frame(run, r, (-50, 35), 100)
    draw_card(run)
    for where in CARD_HV:
        run.click_mm(*where)
        if not run.click_toolbar_button("sketch.constraint.horizontal_vertical"):
            return
        pyautogui.press("esc")
        time.sleep(0.3)
    if not run.click_toolbar_button("sketch.fillet"):
        return
    time.sleep(0.3)
    for n, (a, b) in enumerate(CARD_FILLETS):
        run.click_mm(*a)
        run.click_mm(*b)
        if n == 0 and not run.type_value("5"):
            r.check(False, "the first fillet opened no Radius box")
            return
        time.sleep(0.3)
    pyautogui.press("enter")
    time.sleep(0.3)
    run.rest()
    run.view(
        r,
        "step_04_drawn",
        "Sketch2 on XY left of the origin: the card holder 90 x 55 with its thumb notch (two short sides joined by a half-circle arc dipping down) and its four corners rounded by small fillets, in the sketch blue; the card's profile shaded light grey, the notch not: between the notch's two sides, above the arc, the dark background and the grid (X11, decision 170); the label reads 'Sketch2: 8 degrees of freedom'.",
        settle=0.6,
    )
    dof = run.dof_now()
    r.check(dof == CARD_FREEDOM, f"the outline, filleted, has {CARD_FREEDOM} degrees of freedom left ({dof})")
    entities = (run.sketch() or {}).get("entities") or {}
    kinds = {k: sum(1 for i in entities.values() if i["type"] == k) for k in ("line", "arc")}
    r.check(kinds == {"line": 7, "arc": 5}, f"seven lines, the notch's arc and four fillets ({kinds})")
    r.end_views()
    dimension_all(run, r, CARD_DIMENSIONS, CARD_FREEDOM)
    run.rest()
    shot2, origin2 = run.view(
        r,
        "step_04_constrained",
        "The card holder fully dimensioned (55, 90, 10, 10, R10, 10, 35 and 55 placed round it, each fillet's R5), every curve the light grey of determined geometry, the notch still unshaded; the label reads 'Sketch2: Fully constrained'.",
        settle=0.7,
    )
    label = run.label_text(shot2, origin2)
    r.check(text_matches(label, "Sketch2: Fully constrained", 0.8), f"the label reads 'Sketch2: Fully constrained' ('{label}')")
    entities = (run.sketch() or {}).get("entities") or {}
    neutral = {eid: curve_share(run, shot2, origin2, info, is_neutral) for eid, info in entities.items()}
    r.check(
        neutral and min(neutral.values()) >= 0.6, f"every curve is the neutral colour of determined geometry (the least {min(neutral.values(), default=0):.2f})"
    )


RENDER = r"""
import json, sys
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
app = QGuiApplication(["render", "-platform", "offscreen"])
renderer = QSvgRenderer(sys.argv[1])
box = renderer.viewBoxF()
scale = float(sys.argv[3])
image = QImage(round(box.width() * scale), round(box.height() * scale), QImage.Format.Format_ARGB32)
image.fill(QColor("white"))
painter = QPainter(image)
renderer.render(painter, QRectF(0, 0, image.width(), image.height()))
painter.end()
image.save(sys.argv[2])
print(json.dumps({"valid": renderer.isValid(), "box": [box.x(), box.y(), box.width(), box.height()]}))
"""
SVG_PX_PER_MM = 4.0


def step_5(run: GateRun) -> None:
    r = run.begin("5", "File > Export SVG, OK, a file; the file drawn by Qt's SVG renderer", STEP_TEXT[5])
    target = run.app.data_dir / "p2c6_card_holder.svg"
    button = (run.app.read().get("app_bar") or {}).get("sketch.export_svg")
    if not button:
        r.check(False, "File > Export SVG is not on the app bar")
        return
    run.click_rect(button)
    ok = run.control("export_svg_ok")
    if ok is None:
        r.check(False, "the Export SVG dialog did not open")
        return
    chosen = run.control_text("export_svg_sketch")
    r.check(text_matches(chosen, "Sketch2", 0.8), f"the dialog exports the sketch being edited, Sketch2 ('{chosen}')")
    run.click_control(ok)
    r.check(run.save_as("Export SVG", target), f"the SVG file was written ({target.name})")
    run.app.activate()
    if not target.exists():
        return
    picture = OUT_DIR / "step_05_svg.png"
    done = subprocess.run([sys.executable, "-c", RENDER, str(target), str(picture), str(SVG_PX_PER_MM)], capture_output=True, text=True, timeout=60)
    if done.returncode != 0 or not picture.exists():
        r.check(False, f"Qt's SVG renderer could not draw the file: {done.stderr.strip()[-300:]}")
        return
    run.file_view(
        r,
        "step_05_svg",
        picture,
        "The exported SVG drawn by Qt's SVG renderer on white (not a window view): the card holder's outline in dark strokes, its thumb notch dipping down from the top side and its four rounded corners, filling the page but for a thin even margin.",
    )
    info = json.loads(done.stdout.strip().splitlines()[-1])
    bx, by, bw, bh = info["box"]
    r.check(
        info["valid"] and abs(bw - 92) <= 0.01 and abs(bh - 57) <= 0.01,
        f"the page is the card holder's true size with its 1 mm margin, 92 x 57 mm ({bw:.3f} x {bh:.3f})",
    )
    image = Image.open(picture).convert("RGB")

    def dark(x: float, y: float) -> bool:  # the sketch point drawn dark, its Y flipped back (the file's user units are millimetres)
        px, py = round((x - bx) * SVG_PX_PER_MM), round((-y - by) * SVG_PX_PER_MM)
        return any(
            sum(image.getpixel((px + dx, py + dy))) < 3 * 128
            for dx in range(-2, 3)
            for dy in range(-2, 3)
            if 0 <= px + dx < image.width and 0 <= py + dy < image.height
        )

    points = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in segments(card_pieces()) for t in (0.25, 0.5, 0.75)]
    hits = sum(dark(x, y) for x, y in points)
    r.check(hits >= 0.95 * len(points), f"the file draws as the same outline: {hits} of {len(points)} points along the card holder are drawn")
    size = re.search(r'<svg[^>]* width="([0-9.]+)mm" height="([0-9.]+)mm"', target.read_text(encoding="utf-8"))
    r.check(
        size is not None and abs(float(size[1]) - 92) <= 0.01 and abs(float(size[2]) - 57) <= 0.01,
        f"the file's width and height are in millimetres, so a browser draws it at its true size ({size.groups() if size else 'none'})",
    )


def step_6(run: GateRun) -> None:
    r = run.begin("6", "Finish Sketch, Ctrl+S to a file, Ctrl+N, Ctrl+O the file", STEP_TEXT[6])
    finish = run.toolbar().get("finish")
    if finish:
        run.click_rect(finish)
        run.wait_sketch(False)
    target = run.app.data_dir / "p2c6_gate.jjcad"
    pyautogui.hotkey("ctrl", "s")
    r.check(run.save_as("Save project as", target), f"the document was saved ({target.name})")
    run.app.activate()
    pyautogui.hotkey("ctrl", "n")
    time.sleep(0.8)
    prompt = _find_dialog("Unsaved changes", timeout=1.0)
    r.check(prompt is None, "no prompt after saving")
    if prompt is not None:
        pyautogui.press("esc")
    run.view(
        r,
        "step_06_new",
        "After Ctrl+S and Ctrl+N: a new empty document, no unsaved-changes prompt; the Browser lists no sketch and the canvas is empty.",
        settle=0.5,
    )
    r.check(not (run.app.read().get("browser_sketches") or {}), "the new document has no sketch")
    pyautogui.hotkey("ctrl", "o")
    if _find_dialog("Open", timeout=5.0) is None:
        r.check(False, "the Open dialog did not appear")
        return
    time.sleep(0.5)
    pyautogui.typewrite(str(target), interval=0.01)
    pyautogui.press("enter")
    deadline = time.time() + 15
    while time.time() < deadline and len(run.app.read().get("browser_sketches") or {}) < 2:
        time.sleep(0.3)
    run.app.activate()
    time.sleep(0.8)
    shot2, origin2 = run.view(
        r,
        "step_06_reopened",
        "The saved file reopened (its name in the title bar): the Browser lists Sketch1 and Sketch2, both drawn on the canvas, the bracket right of the origin and the card holder, notch unshaded, left of it.",
        settle=0.6,
    )
    rows = [c.name for c in run.controls_named("browser_tree", kind="TreeItem")]
    r.check("Sketch1" in rows and "Sketch2" in rows, f"the Browser lists both sketches (its rows: {rows})")
    canvas = run.canvas_crop(shot2, origin2).convert("RGB")
    drawn = sum(1 for x in range(0, canvas.width, 2) for y in range(0, canvas.height, 2) if is_drawn(canvas.getpixel((x, y))))
    r.check(drawn > 300, f"the two sketches are drawn on the canvas ({drawn} curve pixels sampled)")


# ---------------------------------------------------------------------------
# chunk 6's hands-on checklist by script (item X18, decision 180): steps 7 to 20 are the checklist's steps 1 to 7 and 9
# to 15 (docs/status/phase-2-chunk-6-checklist.md; its step 8, the golden batch, was approved by decision 173). Steps 7
# to 13 build on each other in one document, as the checklist's 1 to 7 do; steps 14 to 20 each start a new document.
# ---------------------------------------------------------------------------

DATA = REPO / "tests" / "data"
CARD_REFS = {
    "card": [(-85, 30), (-25, 30), (-55, 25), (-25, 55), (-85, 55)],
    "notch": [(-55, 61), (-55, 50), (-60, 58)],
    "outside": [(-112, 37), (-55, 76), (2, 37)],
}


def new_document(run: GateRun, r: Result) -> bool:
    """Esc out of any tool, Finish Sketch if one is open, Ctrl+N and Don't Save if asked: a new empty document."""
    press("esc")
    press("esc")
    if run.sketch():
        finish = run.toolbar().get("finish")
        if finish:
            run.click_rect(finish)
            run.wait_sketch(False)
            time.sleep(0.5)
    pyautogui.hotkey("ctrl", "n")
    if _find_dialog("Unsaved changes", timeout=2.0) is not None:
        dont = run.control("unsaved_changes_dont_save", within="unsaved_changes")
        if dont is None:
            r.check(False, "the unsaved-changes prompt has no Don't Save button")
            return False
        run.click_control(dont)
    time.sleep(1.0)
    cx, cy, cw, ch = run.canvas()
    if run.right_click((cx + cw // 2, cy + ch // 3)) is not None:  # Home: a new design opens on the default home view and an
        run.click_item("nw")  # empty design's Home keeps it (F12, N24); before them run 2's step 14 XY square stood under the navigation bar
        time.sleep(1.0)
    left = run.app.read().get("browser_sketches") or {}
    if left:
        run.fail(r, "not_new", f"Ctrl+N left the sketches {sorted(left)} in the Browser")
        return False
    return True


def sketch_on_xy(run: GateRun, r: Result, centre, span_mm: float) -> bool:
    if not create_sketch_on_xy(run, r):
        return False
    frame(run, r, centre, span_mm)
    return True


def on_circle(centre, radius: float, degrees: float) -> tuple[float, float]:
    return (centre[0] + radius * math.cos(math.radians(degrees)), centre[1] + radius * math.sin(math.radians(degrees)))


def patch_level(shot, origin, point, half: int = 4) -> float:
    """The median of the darkest channel over a small square: the canvas background about 40, a profile's 8 per cent
    white fill about 57 (jjcad/ui/theme.py, SKETCH_PROFILE_FILL_ALPHA); a grid line or a stray pixel does not move it."""
    x, y = point[0] - origin[0], point[1] - origin[1]
    arr = np.asarray(shot.convert("RGB").crop((x - half, y - half, x + half + 1, y + half + 1)), dtype=np.int16)
    return float(np.median(arr.min(axis=2))) if arr.size else 0.0


def dimension_at(run: GateRun, picks, place, value: str | None) -> tuple[str | None, str]:
    """D, the picks, a click where the text goes; the value box read through UI Automation; the value typed (None:
    Enter on the untouched box), Esc. Returns the new dimension's id and what the box read."""
    dims0 = set(run.dimensions())
    press("d")
    run.wait_tool("dimension")
    for p in picks:
        run.click_mm(*p)
    target = run.clear_place(run.mm(*place))
    pyautogui.moveTo(*target, duration=0.3)
    time.sleep(0.2)
    pyautogui.click()
    box = run.wait_box("dimension:", timeout=3.0)
    reading = run.box_text(None, None, box, "") if box else ""
    if box is not None:
        if value:
            typed(value)
        press("enter")
        time.sleep(0.5)
    press("esc")
    time.sleep(0.3)
    new = [d for d in run.dimensions() if d not in dims0]
    return (new[0] if new else None), reading


def open_units(run: GateRun, r: Result, route: str = "browser") -> bool:
    """Change Active Units: ``browser`` rests the pointer on the Browser's Units row and clicks the ruler button that
    appears at its right end; ``search`` presses S on the canvas, types units and Enter (the search's top row)."""
    if route == "search":
        run.canvas_keyboard()
        run.park()
        press("s")
        if run.app.wait_for("command_search", True, timeout=2.0) is None:
            run.fail(r, "no_search_box", "S did not open the command search box")
            return False
        typed("units")
        time.sleep(0.4)
        press("enter")
    else:
        rect = units_item(run)
        if rect is None:
            run.fail(r, "no_units_row", "the Browser lists no Units item under Document Settings")
            return False
        x, y, w, h = rect
        run.rest()
        before, origin = run.app.screenshot()
        pyautogui.moveTo(x + 24, y + h // 2, duration=0.25)
        time.sleep(0.6)
        after, origin2 = run.app.screenshot()
        a = np.asarray(crop(before, origin, rect).convert("RGB"), dtype=np.int16)
        b = np.asarray(crop(after, origin2, rect).convert("RGB"), dtype=np.int16)
        changed = np.abs(a - b).max(axis=2) > 40 if a.shape == b.shape else np.zeros((1, 1), bool)
        cols = np.nonzero(changed.any(axis=0))[0]
        cols = cols[cols >= w // 2]  # the button stands at the row's right end; the label at its left
        if cols.size < 4:
            run.fail(
                r,
                "no_units_button",
                f"resting on the Units row showed no ruler button at its right end ({int(changed.sum())} pixels changed in the row {rect})",
            )
            return False
        button = (x + int(cols.min() + cols.max()) // 2, y + h // 2)
        r.note(
            f"the ruler button appeared on the Units row at x {x + int(cols.min())} to {x + int(cols.max())} (the pixels that changed when the pointer came onto the row)"
        )
        pyautogui.moveTo(*button, duration=0.2)
        time.sleep(0.2)
        pyautogui.click()
    if run.wait_dialog("units_dialog") is None:
        run.fail(r, "no_units_dialog", "the Change Active Units dialog did not open")
        return False
    time.sleep(0.4)
    return True


def choose_unit(run: GateRun, r: Result, label: str) -> bool:
    """The dialog's Unit Type list: a real click opens it, the arrow keys move, Enter picks (KB B17)."""
    order = ["Centimeter", "Millimeter", "Meter", "Inch", "Foot"]  # Fusion's Unit Type list since chunk 6b item N26
    current = run.control_text("units_type", within="dock:command_dialogs")
    rect = p2c5.widget_rect(run, r, "units_dialog", "type")
    if rect is None or current not in order:
        r.check(False, f"the Unit Type list is not in view or reads '{current}'")
        return False
    run.click_rect(rect)
    time.sleep(0.4)
    delta = order.index(label) - order.index(current)
    if delta:
        press("down" if delta > 0 else "up", abs(delta))
    press("enter")
    time.sleep(0.4)
    now = run.control_text("units_type", within="dock:command_dialogs")
    r.check(now == label, f"Unit Type reads {label} (UI Automation '{now}')")
    return now == label


def change_units(run: GateRun, r: Result, label: str, route: str = "browser") -> bool:
    if not open_units(run, r, route) or not choose_unit(run, r, label):
        return False
    if not p2c5.ok_dialog(run, r, "units_dialog"):
        run.fail(r, "units_ok", "OK did not close the Change Active Units dialog")
        return False
    return True


def units_item(run: GateRun) -> list[int] | None:
    """The Browser's Units row: the tree item after Document Settings (UI Automation lists the tree's items, not the row
    widget the tree holds there, so the row's label and its ruler button are found on the screen), spanning to the
    tree's right edge."""
    items = sorted(run.controls_named("browser_tree", kind="TreeItem"), key=lambda c: c.rect[1])
    names = [c.name for c in items]
    if "Document Settings" not in names or names.index("Document Settings") + 1 >= len(items):
        return None
    x, y, _w, h = items[names.index("Document Settings") + 1].rect
    tree = run.control("browser_tree", timeout=1.0)
    right = tree.rect[0] + tree.rect[2] - 4 if tree is not None else x + 200
    return [x, y, max(40, right - x), h]


def units_row(run: GateRun) -> str:
    """What the Units row shows, by OCR of its label on the screen (UI Automation does not reach it)."""
    rect = units_item(run)
    if rect is None:
        return ""
    shot, origin = run.app.screenshot()
    return ocr_best(crop(shot, origin, rect, pad=2), "Units: mm").strip()


def units_are(run: GateRun, r: Result, unit: str, what: str) -> bool:
    """The Units row reads ``unit`` (OCR) and the document's unit is it (the state dump: a state check)."""
    reading = units_row(run)
    state = ((run.app.state() or {}).get("document") or {}).get("display_unit")
    ok = text_matches(reading, f"Units: {unit}", 0.85) and state == unit
    r.check(ok, f"{what}: the Browser's row reads Units: {unit} (OCR '{reading}'; the document's unit '{state}')")
    return ok


def open_parameters(run: GateRun, r: Result) -> dict | None:
    if not run.click_toolbar_button("parameters.change"):
        return None
    panel = run.app.wait_for("parameters", True, timeout=4.0)
    if panel is None:
        run.fail(r, "no_parameters", "Change Parameters did not open")
    time.sleep(0.5)
    return panel


def close_parameters(run: GateRun) -> None:
    """OK on the Parameters dialog (chunk 6b item F10): it applies what waits and closes the dialog."""
    close = (run.app.read().get("parameters") or {}).get("ok")
    if close:
        run.click_rect(close)
        run.app.wait_for("parameters", False, timeout=3.0)


def add_parameter(run: GateRun, r: Result, name: str, expression: str) -> dict | None:
    """Add, the name, Tab, the expression, Enter (the Name editor opens on the draft row; Tab skips Unit and Value)."""
    add = (run.parameters() or {}).get("add")
    if not add:
        r.check(False, "Change Parameters shows no Add button")
        return None
    run.click_rect(add)
    time.sleep(0.5)
    typed(name)
    press("tab")
    typed(expression)
    press("enter")
    time.sleep(0.8)
    return run.show_row(f"user:{name}")


def row_texts(run: GateRun, row: dict | None) -> dict[str, str]:
    """A Parameters row's cells as UI Automation reads them (``parameters_tree``'s TreeItems over the probe's rects)."""
    return {k: run.cell_text(row[k]) for k in ("name", "unit", "expression", "value") if row and row.get(k)}


def insert_file(run: GateRun, r: Result, title: str, path: Path) -> bool:
    """A native file selection named ``title``: the full path typed, Enter; the app brought back to the front."""
    if _find_dialog(title, timeout=5.0) is None:
        run.fail(r, "no_file_dialog", f"the '{title}' file selection did not open")
        return False
    time.sleep(0.5)
    pyautogui.typewrite(str(path), interval=0.01)
    pyautogui.press("enter")
    time.sleep(1.0)
    run.app.activate()
    return True


def pick_xy(run: GateRun, r: Result) -> bool:
    planes = run.app.wait_for("origin_planes", True, timeout=4.0) or {}
    if "XY" not in planes:
        run.fail(r, "no_planes", f"no XY plane to pick ({sorted(planes)})")
        return False
    run.click_at(planes["XY"])
    time.sleep(0.8)
    return True


def is_fix_green(c) -> bool:
    r_, g, b = c[:3]
    return g >= 120 and g > r_ + 40 and g > b + 20


def is_preview_blue(c) -> bool:
    """A tool's preview colour (theme.SKETCH_UNDER, 120 170 230): Insert DXF's drawing shown before OK (chunk 6b item N30)."""
    r_, g, b = c[:3]
    return b >= 170 and b > r_ + 60 and b > g + 20


def canvas_count(run: GateRun, shot, origin, predicate, step: int = 2) -> int:
    canvas = run.canvas_crop(shot, origin).convert("RGB")
    return sum(1 for x in range(0, canvas.width, step) for y in range(0, canvas.height, step) if predicate(canvas.getpixel((x, y))))


def sketch_names(run: GateRun) -> list[str]:
    return sorted((run.app.read().get("browser_sketches") or {}))


def status_reads(run: GateRun, r: Result, expected: str, what: str, threshold: float = 0.75) -> bool:
    """The status bar's message through UI Automation: like the expected text, and every number in it the same (the
    fuzzy match alone passed "into 2 pieces" for "into 3 pieces" in the first run)."""
    reading = run.status_text(None, None)
    ok = text_matches(reading, expected, threshold) and all(n in re.findall(r"\d+(?:\.\d+)?", reading) for n in re.findall(r"\d+(?:\.\d+)?", expected))
    r.check(ok, f"{what} (status bar '{reading[:140]}')")
    return ok


def render_svg(r: Result, svg: Path, picture: Path) -> dict | None:
    """The SVG drawn by Qt's SVG renderer in a separate process (step 5's way); its validity and view box."""
    done = subprocess.run([sys.executable, "-c", RENDER, str(svg), str(picture), str(SVG_PX_PER_MM)], capture_output=True, text=True, timeout=60)
    if done.returncode != 0 or not picture.exists():
        r.check(False, f"Qt's SVG renderer could not draw the file: {done.stderr.strip()[-300:]}")
        return None
    return json.loads(done.stdout.strip().splitlines()[-1])


def step_7(run: GateRun) -> None:
    r = run.begin("7", "Ctrl+N; Create Sketch, XY; L the card's corners, a press-drag half-circle arc for the notch, back to the start; Esc", STEP_TEXT[7])
    if not new_document(run, r) or not sketch_on_xy(run, r, (-55, 37), 80):
        return
    draw_card(run)
    run.rest()
    shot, origin = run.view(
        r,
        "step_07_notch",
        "The card holder's outline, 90 x 55, drawn in the sketch blue with a thumb notch in its top side: two short sides down from the top and a half-circle arc dipping between them. The card is shaded light grey; the notch is not: above the arc, between its two straight sides, the dark background and the grid, and the half circle below the arc's ends is background too (X11, decision 170; before the fix the whole circle was grey).",
        settle=0.7,
    )
    arcs = run.entity_ids("arc")
    r.check(
        len(arcs) == 1 and len(run.entity_ids("line")) == 7,
        f"seven lines and the notch's arc are drawn (probe: {len(run.entity_ids('line'))} lines, {len(arcs)} arcs)",
    )
    levels = {k: [round(patch_level(shot, origin, run.mm(*p)), 1) for p in pts] for k, pts in CARD_REFS.items()}
    background = max(levels["outside"])
    r.note(f"the canvas levels (median of the darkest channel): {levels}")
    r.check(
        min(levels["card"]) >= background + 8,
        f"the card is shaded: every card sample at least 8 levels above the background ({levels['card']} against {background})",
    )
    r.check(
        max(levels["notch"]) <= background + 4,
        f"the notch is not shaded: above the arc and inside its half circle the background ({levels['notch']} against {background})",
    )


def step_8(run: GateRun) -> None:
    r = run.begin("8", "Browser: rest on Units: mm, the ruler button, Inch, OK; D on the card's bottom line, Enter; Ctrl+Z twice", STEP_TEXT[8])
    if not run.sketch():
        run.fail(r, "no_sketch", "no sketch is open: this step works on step 7's card holder")
        return
    run.rest()
    before, before_origin = run.app.screenshot()
    if not change_units(run, r, "Inch"):
        return
    run.rest()
    shot, origin = run.view(
        r,
        "step_08_inch",
        "Change Active Units, Inch, OK: the Browser's row under Document Settings reads 'Units: in'; the dialog gone; nothing on the canvas moved.",
        settle=0.6,
    )
    units_are(run, r, "in", "Inch and OK")
    moved = p2c5.changed_pixels(crop(before, before_origin, run.canvas()), crop(shot, origin, run.canvas()))
    r.check(moved <= 60, f"nothing on the canvas moved ({moved} pixels differ from before the change)")
    did, reading = dimension_at(run, [(-80, 10)], (-80, 2), None)
    run.rest()
    shot, origin = run.view(
        r,
        "step_08_dimensioned",
        "D on the card's bottom line, its text placed below it, Enter: the dimension reads about 3.54 (the 90 mm side in inches).",
        settle=0.6,
    )
    try:
        inches = float(reading.strip().split()[0])
    except (ValueError, IndexError):
        inches = None
    # the side is clicked, not typed: at F12's launch-view scale it came out 89.84 mm, 3.5369 in (S96)
    r.check(inches is not None and abs(inches - 90 / 25.4) <= 0.02, f"the dimension's box read about 3.54 inches, the 90 mm side to half a millimetre (UI Automation '{reading}')")
    if did:
        # the side is clicked, so its value is not one text: the canvas text must be the box's own value (M-O: "3.54"
        # was the expectation while the OCR matched loosely; the app drew 3.5474 for the 90.1 mm this run drew)
        shown = reading.strip().split()[0] if reading.strip() else ""
        run.reads(r, shot, origin, did, shown, f"the dimension's text on the canvas is its box's value, {shown}")
    else:
        r.check(False, "no dimension was made")
    run.canvas_keyboard()
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.8)
    run.rest()
    run.view(r, "step_08_undo_dimension", "Ctrl+Z: the dimension gone; the row still reads 'Units: in'.", settle=0.5)
    r.check(did not in run.dimensions(), f"the dimension is gone ({sorted(run.dimensions())})")
    units_are(run, r, "in", "the first Ctrl+Z leaves the units")
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.8)
    run.rest()
    run.view(r, "step_08_undo_units", "Ctrl+Z again: the row reads 'Units: mm' again; the card holder unchanged.", settle=0.5)
    units_are(run, r, "mm", "the second Ctrl+Z gave the millimetres back")


def step_9(run: GateRun) -> None:
    r = run.begin("9", "Inch again; L a 40 mm line; D on it, Enter with nothing typed; Change Parameters; back to mm", STEP_TEXT[9])
    if not run.sketch():
        run.fail(r, "no_sketch", "no sketch is open: this step works in step 7's sketch")
        return
    if not change_units(run, r, "Inch"):
        return
    draw_line(run, [(-90, 20), (-50, 20)])  # inside the card, so step 12's SVG keeps the card's 92 x 57 page
    did, reading = dimension_at(run, [(-60, 20)], (-60, 27), None)
    run.rest()
    run.view(
        r,
        "step_09_dimensioned",
        "A new 40 mm level line inside the card, low on its left, in the inch design, dimensioned with Enter and nothing typed: its dimension reads its length in inches, about 1.57 (40 mm as real clicks drew it).",
        settle=0.6,
    )
    r.note(f"the box read '{reading}' before Enter")
    if did is None:
        r.check(False, "no dimension was made")
        return
    if open_parameters(run, r) is None:
        return
    row = run.show_row(f"model:{did}")
    cells = row_texts(run, row)
    run.view(
        r,
        "step_09_parameters",
        f"Change Parameters open: under Model Parameters the new dimension's row ({did}), its Expression its millimetres written out, about '40 mm', not a bare number in inches (S120; X16: Enter on the untouched box keeps the measured value).",
        settle=0.4,
    )
    expression = cells.get("expression", "")
    m = re.fullmatch(r"\s*([0-9]+(?:\.[0-9]+)?)\s*mm\s*", expression)
    r.check(m is not None and abs(float(m.group(1)) - 40.0) <= 0.5, f"the expression reads the millimetres written out (UI Automation: {cells})")
    close_parameters(run)
    if not change_units(run, r, "Millimeter"):
        return
    run.rest()
    run.view(
        r,
        "step_09_back_to_mm",
        "Change Parameters closed and the design back in millimetres: the row reads 'Units: mm'; the dimension now reads the line's length in millimetres, about 40 as real clicks drew it (S180).",
        settle=0.5,
    )
    units_are(run, r, "mm", "back in millimetres")
    confirm_rows(run.results, 9)


def step_10(run: GateRun) -> None:
    r = run.begin("10", "Finish Sketch; Solid tab: Insert DXF, XY, Select DXF File..., r12_bracket.dxf, OK; Insert DXF again, Esc", STEP_TEXT[10])
    if run.sketch():
        p2c5.finish_sketch(run, r)
    before = sketch_names(run)
    steps_before = len(run.app.read().get("timeline_markers") or {})
    if not run.click_toolbar_button("sketch.insert_dxf") or not pick_xy(run, r):
        return
    choose = run.control("insert_dxf_file")
    if choose is None:
        run.fail(r, "no_file_button", "the Insert DXF dialog has no Select DXF File button")
        return
    run.click_control(choose)
    if not insert_file(run, r, "Select DXF File", DATA / "r12_bracket.dxf"):
        return
    if run.app.wait_for("sketch", True, timeout=4.0) is None:
        run.fail(r, "no_preview", "the file chosen on the picked plane made no sketch for the preview (chunk 6b item N30)")
        return
    time.sleep(1.2)  # the camera turns to look at the new sketch
    run.park()
    shot0, origin0 = run.view(
        r,
        "step_10_dialog",
        "Insert DXF with no sketch open: the dialog in the Command panel, r12_bracket.dxf chosen and the XY plane picked, Insert Mode reading Single Sketch (DX1); the bracket shown on XY in the preview blue before OK, in a new sketch that holds it, the camera turned square onto XY as for any sketch entered, the planes hidden (chunk 6b item N30, Confirm row U108), the view fitted to it so the whole bracket fills the canvas's middle (F22).",
        settle=0.5,
    )
    shown = canvas_count(run, shot0, origin0, is_preview_blue)
    r.check(shown >= 40, f"the chosen drawing is shown on the canvas before OK ({shown} preview-blue pixels sampled on the canvas; N30)")
    mode = run.control_text("insert_dxf_mode")
    r.check(text_matches(mode, "Single Sketch", 0.8), f"Insert Mode reads Single Sketch (DX1; '{mode}')")
    ok = run.control("insert_dxf_ok")
    if ok is None:
        run.fail(r, "no_ok", "the Insert DXF dialog has no OK")
        return
    run.click_control(ok)
    time.sleep(1.5)
    shot, origin = run.view(
        r,
        "step_10_inserted",
        "OK: the bracket's curves on XY in the Fix green, their ends joined with no badges (DX2); the new sketch listed in the Browser and left closed, not being edited (DX23); the status bar says how many curves came in and that the file has no units.",
        settle=0.6,
    )
    after = sketch_names(run)
    r.check(run.app.read().get("sketch") is None and len(after) == len(before) + 1, f"one new sketch, left closed (DX23; the Browser {before} then {after})")
    said = run.status_text(shot, origin)
    r.check(
        text_matches(said, "Inserted", 0.9) and ("units" in said.lower()), f"the status bar names the curves inserted and the missing units ('{said[:160]}')"
    )
    green = canvas_count(run, shot, origin, is_fix_green)
    r.check(green >= 40, f"the inserted curves are drawn in the Fix green ({green} green pixels sampled on the canvas)")
    steps_mid = len(run.app.read().get("timeline_markers") or {})
    if not run.click_toolbar_button("sketch.insert_dxf"):
        return
    run.app.wait_for("origin_planes", True, timeout=4.0)
    time.sleep(0.4)
    press("esc")
    time.sleep(0.8)
    run.view(
        r,
        "step_10_cancelled",
        "Insert DXF again, Esc before OK: the dialog closed and the planes hidden; nothing added: the Browser lists the same sketches, the timeline the same steps (DX23).",
        settle=0.4,
    )
    r.check(
        run.modify_dialog() is None and sketch_names(run) == after and len(run.app.read().get("timeline_markers") or {}) == steps_mid,
        f"Esc added nothing (dialog {run.modify_dialog() and run.modify_dialog().get('name')}; sketches {sketch_names(run)}; timeline {steps_before} at the start, {steps_mid} after the insert, {len(run.app.read().get('timeline_markers') or {})} now)",
    )


def step_11(run: GateRun) -> None:
    r = run.begin("11", "Solid tab: Insert SVG; insert_flag.svg; XY; tick Horizontal Flip; Z Angle 30; drag the Y arrow up; OK", STEP_TEXT[11])
    before = sketch_names(run)
    if not run.click_toolbar_button("sketch.insert_svg"):
        return
    if _find_dialog("Select SVG File", timeout=5.0) is None:
        run.fail(r, "no_file_first", "the file selection did not open first (DX25)")
        return
    time.sleep(0.6)
    run.view_screen(
        r,
        "step_11_file_first",
        "Insert SVG clicked: the 'Select SVG File' window opens at once, before any plane is picked (DX25).",
        not_compared=p2c5.NATIVE_FILE_DIALOG,
    )
    r.end_views()
    if not insert_file(run, r, "Select SVG File", DATA / "insert_flag.svg") or not pick_xy(run, r):
        return
    if run.app.wait_for("sketch", True, timeout=4.0) is None:
        run.fail(r, "no_preview", "picking XY made no preview sketch")
        return
    time.sleep(0.8)
    frame(run, r, (0, 0), 60)
    run.rest()
    shot, origin = run.view(
        r,
        "step_11_preview",
        "The flag (a 40 x 20 rectangle, a short diagonal from its top left corner) previewed on XY in a new sketch, the manipulator on it: an X and a Y arrow, a ring and a scale grip; the Insert SVG dialog in the Command panel.",
        settle=0.5,
    )
    man = run.manipulator() or {}
    r.check(bool(man.get("hub")) and len(man.get("tips") or []) == 2, f"the manipulator is on the flag (probe {man})")
    # the flag lands centred on the origin, its box (-20, -10) to (20, 10), the diagonal from the top left corner (-20, 10)
    diagonal_before = [near(shot, origin, run.mm(-20 + d, 10 - d), is_drawn) for d in (5.0, 8.0)]
    if not p2c5.click_widget(run, r, "insert_svg_dialog", "h_flip", dx=8):  # the box's indicator: the row has no text of its own (run 2 missed it)
        return
    run.rest()
    shot, origin = run.view(
        r,
        "step_11_flipped",
        "Horizontal Flip ticked: the flag mirrored left to right about its own box centre: the box where it was, the diagonal now from its top right corner (DX24).",
        settle=0.6,
    )
    diagonal_after = [near(shot, origin, run.mm(20 - d, 10 - d), is_drawn) for d in (5.0, 8.0)]
    left_now = [near(shot, origin, run.mm(-20 + d, 10 - d), is_drawn) for d in (5.0, 8.0)]
    r.check(
        all(diagonal_before) and all(diagonal_after) and not any(left_now),
        f"the diagonal moved from the top left corner to the top right one (before {diagonal_before}; after {diagonal_after}; left now {left_now})",
    )
    if not p2c5.type_field(run, r, "insert_svg_dialog", "angle", "30"):
        return
    press("tab")
    time.sleep(0.6)
    run.rest()
    run.view(
        r,
        "step_11_turned",
        "Z Angle 30 typed: the mirrored flag turned 30 degrees, still mirrored (its diagonal still at the corner the flip moved it to) (DX24).",
        settle=0.6,
    )
    y_before = p2c5.dialog_control(run, "insert_svg_dialog", "y")
    y0 = y_before.text if y_before is not None else ""
    man = run.manipulator() or {}
    hub, tips = man.get("hub"), man.get("tips") or []
    if not hub or len(tips) != 2:
        run.fail(r, "no_manipulator", f"no Y arrow to drag (probe {man})")
        return
    tip = tips[1]
    length = math.dist(hub, tip) or 1.0
    ux, uy = (tip[0] - hub[0]) / length, (tip[1] - hub[1]) / length
    grip = run.grips().get("y")
    start = (grip[0] + grip[2] // 2, grip[1] + grip[3] // 2) if grip else (round(hub[0] + ux * length * 0.8), round(hub[1] + uy * length * 0.8))
    r.note(f"the Y arrow from {hub} to {tip}; dragged from {start} 40 px on along it (the probe's grip {grip})")
    run.drag(start, (round(start[0] + ux * 40), round(start[1] + uy * 40)), steps=8)
    time.sleep(0.6)
    y_after = p2c5.dialog_control(run, "insert_svg_dialog", "y")
    y1 = y_after.text if y_after is not None else ""
    run.rest()
    run.view(
        r,
        "step_11_y_dragged",
        "The Y arrow dragged up along itself: the flag moved that way on the canvas and Y Distance in the dialog got smaller (Autodesk's help: positive Y is down; DX24).",
        settle=0.5,
    )
    try:
        smaller = float(re.sub(r"[^0-9.\-]", "", y1)) < float(re.sub(r"[^0-9.\-]", "", y0))
    except ValueError:
        smaller = False
    r.check(smaller, f"Y Distance got smaller ('{y0}' then '{y1}')")
    ok = run.control("insert_svg_ok")
    if ok is None:
        run.fail(r, "no_ok", "the Insert SVG dialog has no OK")
        return
    run.click_control(ok)
    time.sleep(1.5)
    run.view(
        r,
        "step_11_inserted",
        "OK: the flag's curves fixed (the Fix green) in a new sketch, left closed (DX23); the dialog gone; the status bar reads 'Inserted ... entities from insert_flag.svg' and counts the text it skipped.",
        settle=0.6,
    )
    after = sketch_names(run)
    r.check(run.app.read().get("sketch") is None and len(after) == len(before) + 1, f"one new sketch, left closed (the Browser {before} then {after})")
    status_reads(run, r, "Inserted", "the status bar reads the insert", 0.9)
    confirm_rows(run.results, 11)


def step_12(run: GateRun) -> None:
    r = run.begin(
        "12", "Browser: right-click Sketch1, Export DXF..., OK, a file; Quick Access bar: Export SVG with Sketch1 selected, OK, a file", STEP_TEXT[12]
    )
    dxf, svg = run.app.data_dir / "p2c6_checklist.dxf", run.app.data_dir / "p2c6_checklist.svg"
    if run.sketch():
        p2c5.finish_sketch(run, r)
    row = (run.app.read().get("browser_sketches") or {}).get("Sketch1")
    if not row:
        run.fail(r, "no_sketch1", "no Sketch1 row in the Browser")
        return
    pyautogui.moveTo(row[0] + row[2] // 2, row[1] + row[3] // 2, duration=0.2)
    pyautogui.click(button="right")
    menu = run.app.wait_for("popup_menu", True, timeout=3.0) or {}
    action = (menu.get("actions") or {}).get("action:sketch.export_dxf")
    if action is None:
        press("esc")
        run.fail(r, "no_export_dxf", "the Browser's menu has no Export DXF")
        return
    run.click_rect(action["rect"])
    ok = run.control("export_dxf_ok")
    if ok is None:
        run.fail(r, "no_export_dxf_dialog", "the Export DXF dialog did not open")
        return
    run.view(
        r,
        "step_12_export_dxf",
        "Right-click Sketch1 in the Browser, Export DXF...: the Export DXF dialog in the Command panel (no sketch selector: the sketch right-clicked), OK and Cancel.",
        settle=0.4,
    )
    run.click_control(ok)
    r.check(run.save_as("Export DXF", dxf), f"the DXF file was written ({dxf.name})")
    run.app.activate()
    status_reads(run, r, f"Exported Sketch1 to {dxf.name}", "the status bar names Sketch1 and the file", 0.7)
    button = (run.app.read().get("app_bar") or {}).get("sketch.export_svg")
    if not button:
        run.fail(r, "no_export_svg", "Export SVG is not on the Quick Access bar")
        return
    run.click_rect(button)
    ok = run.control("export_svg_ok")
    if ok is None:
        run.fail(r, "no_export_svg_dialog", "the Export SVG dialog did not open")
        return
    run.view(
        r,
        "step_12_export_svg",
        "Export SVG on the Quick Access bar with Sketch1 still selected in the Browser: the Export SVG dialog's Sketch box reads Sketch1.",
        settle=0.4,
    )
    chosen = run.control_text("export_svg_sketch")
    r.check(text_matches(chosen, "Sketch1", 0.9), f"the Sketch box shows Sketch1 ('{chosen}')")
    run.click_control(ok)
    r.check(run.save_as("Export SVG", svg), f"the SVG file was written ({svg.name})")
    run.app.activate()
    if not svg.exists():
        return
    picture = OUT_DIR / "step_12_svg.png"
    info = render_svg(r, svg, picture)
    if info is None:
        return
    run.file_view(
        r,
        "step_12_svg",
        picture,
        "The exported SVG drawn by Qt's SVG renderer on white (not a window view): the card holder's outline of step 7 in dark strokes, square corners and the thumb notch dipping from the top side, step 9's 40 mm line inside it low on the left, a thin even margin round it.",
    )
    bx, by, bw, bh = info["box"]
    slack = 2.0 / max(run.px_per_mm(), 1.0) if run.sketch() else 0.3  # the card drawn by real clicks: within two screen pixels of 90 x 55
    r.check(
        info["valid"] and abs(bw - 92) <= max(slack, 0.3) and abs(bh - 57) <= max(slack, 0.3),
        f"the page is the card holder's size with its 1 mm margin, 92 x 57 mm within the clicks' {max(slack, 0.3):.2f} mm ({bw:.3f} x {bh:.3f})",
    )
    run.dxf_path = dxf


def step_13(run: GateRun) -> None:
    r = run.begin("13", "Ctrl+O, Don't Save, the DXF exported in step 12; Edit Sketch1", STEP_TEXT[13])
    dxf = getattr(run, "dxf_path", None)
    if dxf is None or not Path(dxf).exists():
        run.fail(r, "no_dxf", "no DXF from step 12 to open")
        return
    press("esc")
    pyautogui.hotkey("ctrl", "o")
    if _find_dialog("Unsaved changes", timeout=3.0) is not None:
        dont = run.control("unsaved_changes_dont_save", within="unsaved_changes")
        if dont is not None:
            run.click_control(dont)
    if not insert_file(run, r, "Open", Path(dxf)):
        return
    deadline = time.time() + 10
    while time.time() < deadline and sketch_names(run) != ["Sketch1"]:
        time.sleep(0.3)
    time.sleep(1.0)
    shot, origin = run.view(
        r,
        "step_13_opened",
        "The DXF opened as a new, untitled document (a DXF is read into a design, not opened as one): the Browser lists one sketch, Sketch1, not open, holding the card holder's outline.",
        settle=0.6,
    )
    r.check(sketch_names(run) == ["Sketch1"], f"one sketch in the new document ({sketch_names(run)})")
    r.note(f"the title bar reads '{run.control_text('MainWindow')}'")
    row = (run.app.read().get("browser_sketches") or {}).get("Sketch1")
    if not row:
        return
    pyautogui.moveTo(row[0] + row[2] // 2, row[1] + row[3] // 2, duration=0.2)
    pyautogui.click(clicks=2, interval=0.12)
    if run.wait_sketch(True) is None:
        run.fail(r, "not_opened", "a double-click on Sketch1 did not open it")
        return
    time.sleep(1.5)
    cx, cy, cw, ch = run.canvas()
    if run.right_click((cx + 12, cy + ch - 12)) is not None:  # Fit from the marking menu: the whole outline in view (step 3's way)
        run.click_item("ne")
        time.sleep(1.5)
    run.rest()
    shot, origin = run.view(
        r,
        "step_13_edited",
        "Sketch1 opened and fitted: on XY the same card holder outline with its notch and step 9's line inside it, every curve in the Fix green (fixed); the label reads 'Sketch1: Fully constrained'.",
        settle=0.6,
    )
    label = run.label_text(shot, origin)
    r.check(text_matches(label, "Sketch1: Fully constrained", 0.8), f"the opened curves are fixed ('{label}')")
    entities = run.entities()
    r.check(
        sum(1 for i in entities.values() if i.get("type") == "line") == 8 and sum(1 for i in entities.values() if i.get("type") == "arc") == 1,
        f"the same outline: the card's seven lines, step 9's line and the notch's arc (probe {len(entities)} curves)",
    )
    green = {eid: curve_share(run, shot, origin, info, is_fix_green) for eid, info in entities.items()}
    r.check(green and min(green.values()) >= 0.6, f"every curve in the Fix green (the least {min(green.values(), default=0):.2f})")
    p2c5.finish_sketch(run, r)


def step_14(run: GateRun) -> None:
    r = run.begin(
        "14",
        "Ctrl+N; Create Sketch, XY; L (-40, 0), (-10, 0), a press-drag arc down to (0, -10), Esc; L (-5, 5), (-5, -15), Esc; T, rest on the arc at about (-1.3, -5); click",
        STEP_TEXT[14],
    )
    if not new_document(run, r) or not sketch_on_xy(run, r, (-20, -5), 45):
        return
    pyautogui.press("l")
    run.wait_tool("line")
    run.click_mm(-40, 0)
    run.click_mm(-10, 0)
    press_drag_arc(run, (-10, 0), (0, -10))
    press("esc")
    draw_line(run, [(-5, 5), (-5, -15)])
    centre, radius = (-10.0, -10.0), 10.0
    run.rest()
    shot, origin = run.view(
        r,
        "step_14_drawn",
        "A level line from (-40, 0) to (-10, 0) running on into a quarter arc that turns right, curving down to (0, -10); a short upright line at x = -5 across the arc; all in the sketch blue.",
        settle=0.6,
    )
    r.check(
        len(run.entity_ids("arc")) == 1 and len(run.entity_ids("line")) == 2,
        f"two lines and one arc are drawn (probe {len(run.entity_ids('line'))} lines, {len(run.entity_ids('arc'))} arcs)",
    )
    on_arc = [blue_near(shot, origin, run.mm(*on_circle(centre, radius, a)), 2) for a in (15, 45, 75)]
    r.check(all(on_arc), f"the arc is drawn where it turns right ({on_arc})")
    run.key_tool("t", "trim")
    hover = run.mm(*on_circle(centre, radius, 30))
    pyautogui.moveTo(hover[0], hover[1] + 25, duration=0.2)
    pyautogui.moveTo(*hover, duration=0.2)
    shot, origin = run.view(
        r,
        "step_14_hover",
        "Trim running, the pointer resting on the arc right of the short line, about (-1.3, -5): only the arc's piece from the line to its end at (0, -10) is red; the arc from the corner to the line and both lines stay blue (X12, decision 174).",
        settle=0.6,
    )
    red_on = [p2c5.red_near(shot, origin, run.mm(*on_circle(centre, radius, a)), 2) for a in (10, 25, 45)]
    red_off = [p2c5.red_near(shot, origin, run.mm(*on_circle(centre, radius, a)), 2) for a in (72, 84)]
    r.check(all(red_on) and not any(red_off), f"only the piece from the line to the arc's end is red ({red_on}; beyond the line {red_off})")
    run.click_at(hover)
    run.rest()
    shot, origin = run.view(
        r,
        "step_14_trimmed",
        "After the click: that piece is gone; the arc from the corner to the short line keeps its curve down to the right; the status bar starts 'Trimmed this arc', not 'nothing to trim'.",
        settle=0.6,
    )
    gone = [blue_near(shot, origin, run.mm(*on_circle(centre, radius, a)), 1, p2c5.blue_or_red) for a in (10, 25, 45)]
    kept = [blue_near(shot, origin, run.mm(*on_circle(centre, radius, a)), 2) for a in (72, 84)]
    r.check(not any(gone) and all(kept), f"the clicked piece is gone ({gone}) and the rest of the arc kept ({kept})")
    said = run.status_text(shot, origin)
    r.check(text_matches(said, "Trimmed this arc", 0.8) and "nothing to trim" not in said.lower(), f"the status bar reads the trim ('{said[:140]}')")
    press("esc")


def step_15(run: GateRun) -> None:
    r = run.begin(
        "15",
        "Ctrl+N; Create Sketch, XY; L (0, 0), (40, 0), (40, 40), Esc; Fillet: the bottom line at (35, 0), the right line at (40, 5), 20, Enter; L two lines that do not meet; Fillet: both",
        STEP_TEXT[15],
    )
    if not new_document(run, r) or not sketch_on_xy(run, r, (20, 10), 80):
        return
    draw_line(run, [(0, 0), (40, 0), (40, 40)])
    # the checklist's "Press F": F is Fillet's command-line alias, not a key (the keys are L, R, C, D, X, T, O, M, S), so
    # Fillet is started from its button as p2c5 does (S177)
    if not p2c5.click_button(run, r, "sketch.fillet", "fillet"):
        return
    run.click_mm(35, 0)
    run.click_mm(40, 5)
    if run.wait_box("tool:radius", timeout=3.0) is None:
        run.fail(r, "no_radius_box", "the second click opened no Radius box")
        return
    time.sleep(0.2)
    typed("20")
    press("enter")
    time.sleep(0.6)
    run.rest()
    shot, origin = run.view(
        r,
        "step_15_filleted",
        "An R20 arc rounds the corner: the bottom line now ends at (20, 0), the arc sweeps up to (40, 20) and the right line starts there; an R20 dimension and the tangent badges; the status bar reads 'Filleted the first line and the second line with a 20 mm radius' (X13, decision 177).",
        settle=0.6,
    )
    arc = [blue_near(shot, origin, run.mm(*on_circle((20, 20), 20, a)), 2) for a in (-75, -45, -15)]
    corner = [blue_near(shot, origin, run.mm(x, y), 1) for x, y in ((37, 0), (40, 3))]
    lines = [blue_near(shot, origin, run.mm(x, y), 2) for x, y in ((8, 0), (40, 32))]
    r.check(
        all(arc) and not any(corner) and all(lines), f"the arc rounds the picked corner (arc {arc}; at the old corner {corner}; the lines' far parts {lines})"
    )
    status_reads(run, r, "Filleted", "the status bar reads the fillet", 0.9)
    said = run.status_text(shot, origin)
    r.check("20 mm" in said and "does not fit" not in said, f"with a 20 mm radius, not refused ('{said[:140]}')")
    press("esc")
    press("esc")
    draw_line(run, [(0, -20), (20, -20)])
    draw_line(run, [(30, -15), (30, 10)])
    count = len(run.entities())
    if not p2c5.click_button(run, r, "sketch.fillet", "fillet"):
        return
    run.click_mm(10, -20)
    run.click_mm(30, -5)
    if run.wait_box("tool:radius", timeout=1.5) is not None:
        r.note("the second click opened the Radius box: 5 typed and Enter (a radius whose touch point lies past the first line's near end)")
        typed("5")
        press("enter")
        time.sleep(0.6)
    run.rest()
    shot, origin = run.view(
        r,
        "step_15_not_meeting",
        "Two lines that do not meet, a level one from (0, -20) to (20, -20) and an upright one from (30, -15) to (30, 10): no fillet made, both unchanged; the status bar reads 'The lines do not meet: the fillet would touch ... beyond its near end, and Fillet does not lengthen a line' (decision 178).",
        settle=0.6,
    )
    status_reads(run, r, "The lines do not meet", "refused: the lines do not meet", 0.85)
    # the whole sentence: since item E6b its fix stands beside it, so the bar may show it cut (its tooltip whole)
    said = run.app.read().get("status_full") or run.status_text(shot, origin)
    r.check(
        "does not lengthen a line" in said and len(run.entities()) == count,
        f"refused, nothing made ('{said[:160]}'; {count} curves before, {len(run.entities())} now)",
    )
    press("esc")
    confirm_rows(run.results, 15)


def step_16(run: GateRun) -> None:
    r = run.begin(
        "16",
        "Ctrl+N; Create Sketch, XY; C a circle at the origin, radius 10; L a line touching its top, a line leaving its bottom, an upright line across it; Tangent on each level line and the circle; Break, click the circle",
        STEP_TEXT[16],
    )
    if not new_document(run, r) or not sketch_on_xy(run, r, (8, 0), 45):
        return
    cid = p2c5.draw_circle(run, (0, 0), 10)
    draw_line(run, [(-8, 10), (8, 10)])
    draw_line(run, [(0, -10), (30, -10)])
    draw_line(run, [(5, -15), (5, 15)])
    # Each level line is made tangent to the circle by its own constraint, as a user makes a line touch a circle. A click
    # lands within half a pixel of its place, 0.05 mm at this zoom: drawn by clicks alone the top line stood 0.03 mm off
    # the circle, touching nothing, and the bottom one, held on the circle where it starts, crossed it again 0.06 mm
    # on, so Break rightly made a fourth piece 0.06 mm long (chunk 6b item N22's whole run; until S118 the clicks'
    # whole-pixel places happened to agree to a micron).
    for on_line in ((-4, 10), (20, -10)):  # each picked clear of the upright line at x = 5
        if not run.click_toolbar_button("sketch.constraint.tangent"):
            return
        run.wait_tool("constraint.tangent")
        run.click_mm(*on_line)
        run.click_mm(*on_circle((0, 0), 10, 200))
        press("esc")
        time.sleep(0.4)
    sketch_state = (run.app.state() or {}).get("sketch") or {}
    tangents = [c for c in (sketch_state.get("constraints") or {}).values() if c.get("type") == "tangent"]
    r.check(len(tangents) == 2, f"each level line is tangent to the circle by a constraint ({len(tangents)} Tangent constraints)")
    r.note(
        "drawn (the state dump, mm): "
        + "; ".join(f"{eid} {e.get('type')} {e.get('params')}" for eid, e in (sketch_state.get("entities") or {}).items())
        + " | constraints: "
        + "; ".join(f"{c.get('type')} {c.get('refs')}" for c in (sketch_state.get("constraints") or {}).values())
    )
    if not p2c5.click_button(run, r, "sketch.break", "break"):
        return
    pick = run.mm(-10, 0)
    pyautogui.moveTo(pick[0] - 25, pick[1], duration=0.2)
    pyautogui.moveTo(*pick, duration=0.2)
    time.sleep(0.3)
    run.click_at(pick)
    run.rest()
    shot, origin = run.view(
        r,
        "step_16_broken",
        "A radius 10 circle at the origin, a short level line touching its top, a long level line leaving its bottom to the right, each with a Tangent badge where it touches the circle, an upright line at x = 5 crossing it twice. After Break and a click on its left side: the circle still drawn whole, now three pieces; the status bar reads 'Broke this circle into 3 pieces' (cut at the two crossings and at the bottom, not at the top, where the short line only touches; X14).",
        settle=0.6,
    )
    status_reads(run, r, "Broke this circle into 3 pieces", "the circle broke into 3 pieces", 0.9)
    r.check(cid not in run.entities() and len(run.entity_ids("arc")) == 3, f"the circle is now three arcs (probe arcs {run.entity_ids('arc')})")
    whole = [blue_near(shot, origin, run.mm(*on_circle((0, 0), 10, a)), 2) for a in range(15, 360, 30)]
    r.check(sum(whole) >= len(whole) - 1, f"the circle is still drawn all round ({whole})")
    press("esc")


def step_17(run: GateRun) -> None:
    r = run.begin(
        "17",
        "Ctrl+N; Create Sketch, XY; L (-30, 10) to (10, 10), a press-drag arc down and round; Esc; the line, O, above it, 2, OK; Scale: the arc, Point the origin, 0.5, OK",
        STEP_TEXT[17],
    )
    if not new_document(run, r) or not sketch_on_xy(run, r, (-5, 2), 60):
        return
    pyautogui.press("l")
    run.wait_tool("line")
    run.click_mm(-30, 10)
    run.click_mm(10, 10)
    press_drag_arc(run, (10, 10), (10, -10))
    press("esc")
    run.click_mm(-20, 10)
    time.sleep(0.3)
    run.key_tool("o", "offset")
    if run.wait_dialog("offset_dialog") is None:
        run.fail(r, "no_offset_dialog", "the Offset dialog did not open")
        return
    pyautogui.moveTo(*run.mm(-10, 22), duration=0.3)
    time.sleep(0.5)
    if not p2c5.type_field(run, r, "offset_dialog", "distance", "2") or not p2c5.ok_dialog(run, r, "offset_dialog"):
        run.fail(r, "offset_ok", "the offset could not be typed or OK did not close the dialog")
        return
    run.rest()
    shot, origin = run.view(
        r,
        "step_17_offset",
        "A level line and the half-circle arc it runs into (turning right, down and round), offset 2 mm out: a second line 2 mm above the first and a second arc 2 mm outside the first, an offset dimension reading 2.",
        settle=0.6,
    )
    count = len(run.entities())
    r.check(count == 4, f"the line and the arc and their two offset copies ({count} curves, probe)")
    if not p2c5.click_button(run, r, "sketch.scale", "scale") or run.wait_dialog("scale_dialog") is None:
        return
    run.click_mm(*on_circle((10, 0), 10, -30))
    time.sleep(0.3)
    if not p2c5.click_widget(run, r, "scale_dialog", "point"):
        return
    run.click_mm(0, 0)
    time.sleep(0.4)
    if not p2c5.type_field(run, r, "scale_dialog", "factor", "0.5"):
        return
    time.sleep(0.4)
    run.view(
        r,
        "step_17_scale_dialog",
        "The Scale dialog: Entities '1 selected' (the arc alone), Point the sketch origin, Scale Factor 0.5, a preview of the arc at half its size.",
        settle=0.4,
    )
    if not p2c5.ok_dialog(run, r, "scale_dialog"):
        run.fail(r, "scale_ok", "OK did not close the Scale dialog")
        return
    run.rest()
    shot, origin = run.view(
        r,
        "step_17_scaled",
        "OK: the arc halved about the origin (radius 5, centred at (5, 0)); the line still meets it and follows it, still tangent; the offset copies follow, 2 mm out; the status bar reads 'Scaled this arc by 0.5 about the sketch origin' and removes nothing (X15).",
        settle=0.6,
    )
    status_reads(run, r, "Scaled this arc by 0.5 about the sketch origin", "the status bar reads the scale", 0.9)
    said = run.status_text(shot, origin)
    r.check("removed" not in said.lower(), f"the scale removed nothing ('{said[:160]}')")
    r.check(len(run.entities()) == 4, f"no curve removed ({len(run.entities())} curves)")
    new_arc = [blue_near(shot, origin, run.mm(*on_circle((5, 0), 5, a)), 2) for a in (-60, 0, 60)]
    old_arc = [blue_near(shot, origin, run.mm(*on_circle((10, 0), 10, a)), 1) for a in (-30, 0, 30)]
    copy_arc = [blue_near(shot, origin, run.mm(*on_circle((5, 0), 7, a)), 2) for a in (-60, 0, 60)]
    r.check(
        all(new_arc) and not any(old_arc) and all(copy_arc),
        f"the arc at half size, the old one gone, its offset copy 2 mm out (new {new_arc}; old {old_arc}; copy {copy_arc})",
    )
    lines = [i for i in run.entities().values() if i.get("type") == "line"]
    arcs = [i for i in run.entities().values() if i.get("type") == "arc"]
    joined = any(
        math.dist(ln["points"][end], a["points"][arc_end]) <= 3 for ln in lines for a in arcs for end in ("start", "end") for arc_end in ("start", "end")
    )
    r.note(f"a line's end and an arc's end within 3 px of each other: {joined} (probe positions, where to look)")
    press("esc")


def step_18(run: GateRun) -> None:
    r = run.begin(
        "18",
        "Ctrl+N; Create Sketch, XY; L (-45, 40) to (-25, 40); D the origin, the line's left end, a vertical 40; M, the line, Translate, Y 10, OK; then Y 0, X 10, OK",
        STEP_TEXT[18],
    )
    if not new_document(run, r) or not sketch_on_xy(run, r, (-20, 22), 70):
        return
    draw_line(run, [(-45, 40), (-25, 40)])
    did, _reading = dimension_at(run, [(0, 0), (-45, 40)], (8, 20), "40")  # typed: a real click lands within a pixel of (-45, 40)
    run.rest()
    shot, origin = run.view(
        r,
        "step_18_dimensioned",
        "A level line from (-45, 40) to (-25, 40) and a vertical dimension reading 40 from the sketch origin to its left end.",
        settle=0.6,
    )
    if did is None:
        r.check(False, "no dimension was made")
        return
    run.reads(r, shot, origin, did, "40")
    name = "move_dialog"
    run.key_tool("m", "move")
    if run.wait_dialog(name) is None:
        run.fail(r, "no_move_dialog", "the Move/Copy dialog did not open")
        return
    time.sleep(0.4)
    run.click_mm(-30, 40)
    time.sleep(0.4)
    if not p2c5.pick_combo(
        run,
        r,
        name,
        "type",
        1,
        "Translate",
        "step_18_translate",
        "The line selected (Move Object '1 selected'); Move Type reads Translate: X Distance and Y Distance shown, the two arrows on the line.",
    ):
        return
    p2c5.type_field(run, r, name, "dy", "10")
    time.sleep(0.4)
    p2c5.click_widget(run, r, name, "ok")
    time.sleep(1.0)
    run.view(
        r,
        "step_18_refused",
        "Y Distance 10, OK: refused: 'This line cannot move that way: its constraints hold it where it is'; the line has not moved or stretched (X15), the manipulator on it, no preview above it (N4); the dialog still open, Y Distance 10.",
        settle=0.4,
    )
    said = run.status_text(None, None)
    message = p2c5.dialog_control(run, name, "message")
    words = said + " | " + (message.text if message is not None else "")
    r.check("cannot move that way" in words, f"refused with the plain message ('{words[:180]}')")
    left = run.entity(run.entity_ids("line")[0]) if run.entity_ids("line") else {}
    pts = left.get("points") or {}
    if pts:
        a, b = run.to_mm(pts["start"]), run.to_mm(pts["end"])
        r.check(
            abs(math.dist(a, b) - 20) <= 0.6 and abs(a[1] - 40) <= 0.6 and abs(b[1] - 40) <= 0.6, f"the line kept its place and its 20 mm (probe, mm: {a}, {b})"
        )
    p2c5.type_field(run, r, name, "dy", "0")
    p2c5.type_field(run, r, name, "dx", "10")
    time.sleep(0.4)
    if not p2c5.ok_dialog(run, r, name):
        run.fail(r, "move_ok", "OK did not close the Move/Copy dialog with X Distance 10")
        return
    run.rest()
    shot, origin = run.view(
        r,
        "step_18_moved",
        "X Distance 10 instead, OK: the line moved 10 mm right, now from (-35, 40) to (-15, 40), its length kept; the 40 dimension still on its left end; the status bar reads 'Moved this line ...'.",
        settle=0.6,
    )
    moved = coverage(shot, origin, run.mm(-34, 40), run.mm(-16, 40), predicate=is_drawn)
    old = coverage(shot, origin, run.mm(-44, 40), run.mm(-38, 40), predicate=is_drawn)
    r.check(
        moved >= 0.8 and old <= 0.2,
        f"the line stands 10 mm right, its old left part gone ({moved:.2f} drawn along (-34..-16, 40); {old:.2f} along (-44..-38, 40))",
    )
    status_reads(run, r, "Moved this line", "the status bar reads the move", 0.9)
    press("esc")


def step_19(run: GateRun) -> None:
    r = run.begin(
        "19",
        "Ctrl+N; Solid tab: Insert DXF, XY, no_units.dxf, Units in, OK; double-click the sketch; a new sketch: two lines, D 40, D d1; d1 selected, Del; Ctrl+Z",
        STEP_TEXT[19],
    )
    if not new_document(run, r):
        return
    if not run.click_toolbar_button("sketch.insert_dxf") or not pick_xy(run, r):
        return
    choose = run.control("insert_dxf_file")
    if choose is None:
        run.fail(r, "no_file_button", "the Insert DXF dialog has no Select DXF File button")
        return
    run.click_control(choose)
    if not insert_file(run, r, "Select DXF File", DATA / "no_units.dxf"):
        return
    if run.app.wait_for("sketch", True, timeout=4.0) is None:
        run.fail(r, "no_preview", "the file chosen on the picked plane made no sketch for the preview (chunk 6b item N30)")
        return
    time.sleep(1.2)  # the camera turns to look at the new sketch, and the column makes room for its palette
    current = p2c5.dialog_control(run, "insert_dxf_dialog", "units")
    order = ["mm", "cm", "m", "in", "ft"]
    downs = order.index("in") - order.index(current.text) if current is not None and current.text in order else 3
    if not p2c5.pick_combo(
        run,
        r,
        "insert_dxf_dialog",
        "units",
        downs,
        "in",
        "step_19_units_in",
        "The Insert DXF dialog with no_units.dxf chosen and Units set to in, the missing-units note under it; the drawing shown on XY in the preview blue before OK at its size in inches: the view is fitted to it again when Units makes it 25.4 times as large (decision 292, chunk 6b item F26), so the whole drawing is in sight above the navigation bar, as it was in millimetres: a line along the top, a wave under it, a short arc to the left, a U shape at the origin and a shallow arc to its right; in a new sketch with the camera square onto XY (chunk 6b item N30, Confirm row U108).",
    ):
        return
    ok = run.control("insert_dxf_ok")
    if ok is None:
        run.fail(r, "no_ok", "the Insert DXF dialog has no OK")
        return
    run.click_control(ok)
    time.sleep(1.5)
    row = (run.app.read().get("browser_sketches") or {}).get("Sketch1")
    if not row:
        run.fail(r, "no_sketch1", "the insert left no Sketch1 in the Browser")
        return
    pyautogui.moveTo(row[0] + row[2] // 2, row[1] + row[3] // 2, duration=0.2)
    pyautogui.click(clicks=2, interval=0.12)
    if run.wait_sketch(True) is None:
        run.fail(r, "not_opened", "a double-click on Sketch1 did not open it")
        return
    time.sleep(1.5)
    run.rest()
    shot, origin = run.view(
        r,
        "step_19_inserted",
        "The inserted drawing (no_units.dxf read in inches, an elliptical arc among its curves) opened for editing: every curve in the Fix green; the label reads 'Sketch1: Fully constrained' (X16; before the fix '1 degree of freedom').",
        settle=0.6,
    )
    label = run.label_text(shot, origin)
    r.check(text_matches(label, "Sketch1: Fully constrained", 0.85), f"the inserted sketch is fully constrained ('{label}')")
    p2c5.finish_sketch(run, r)
    r.end_views()
    if not sketch_on_xy(run, r, (-20, -35), 55):
        return
    draw_line(run, [(-40, -20), (0, -20)])
    draw_line(run, [(-40, -45), (-10, -45)])
    d1, _ = dimension_at(run, [(-30, -20)], (-30, -12), "40")
    d2, _ = dimension_at(run, [(-30, -45)], (-30, -53), d1 or "d1")
    run.rest()
    shot, origin = run.view(
        r,
        "step_19_dimensions",
        "Sketch2: two level lines; the upper one dimensioned 40 (d1); the lower one dimensioned d1, so its dimension reads fx: 40 and the line is now 40 long too.",
        settle=0.6,
    )
    if d1 is None or d2 is None:
        r.check(False, f"the two dimensions were not both made ({d1}, {d2})")
        return
    r.note(f"the app draws {d1} '{run.dimension_label(d1)}' and {d2} '{run.dimension_label(d2)}' (a note)")
    run.reads(r, shot, origin, d2, "fx: 40")
    rect = run.dimensions().get(d1)
    if not rect:
        run.fail(r, "no_d1_text", f"no text on screen for {d1}")
        return
    run.click_rect(rect)
    time.sleep(0.4)
    press("delete")
    time.sleep(0.8)
    run.rest()
    shot, origin = run.view(
        r,
        "step_19_deleted",
        f"{d1} clicked and Del: {d1} gone; {d2} now reads 40 with no fx:, the lower line still 40 long; the status bar reads '{d2} used {d1} and now holds its value, 40 mm' (decision 176).",
        settle=0.6,
    )
    status_reads(run, r, f"{d2} used {d1} and now holds its value, 40 mm", "the message names the dependent", 0.9)
    r.check(d1 not in run.dimensions() and d2 in run.dimensions(), f"{d1} is gone and {d2} stays ({sorted(run.dimensions())})")
    reading = run.dimension_text(shot, origin, run.dimensions().get(d2) or [0, 0, 0, 0], "40")
    if "fx" in reading.lower():
        r.check(False, f"{d2} still reads fx: (OCR '{reading}')")
    else:
        run.reads(r, shot, origin, d2, "40")
    run.canvas_keyboard()
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.8)
    run.rest()
    shot, origin = run.view(r, "step_19_undone", f"Ctrl+Z: {d1} is back on the upper line and {d2} reads fx: 40 again.", settle=0.6)
    r.check(d1 in run.dimensions(), f"{d1} is back ({sorted(run.dimensions())})")
    run.reads(r, shot, origin, d2, "fx: 40")
    press("esc")
    confirm_rows(run.results, 19)


def esc_closes(run: GateRun, r: Result, view: str, expected: str, dialog: str) -> None:
    press("esc")
    gone = run.wait_dialog_gone(timeout=2.0)
    run.rest()
    run.view(r, view, expected, settle=0.4)
    r.check(gone, f"the first Esc closed the {dialog} (the probe lists {run.modify_dialog() and run.modify_dialog().get('name')})")


def step_20(run: GateRun) -> None:
    r = run.begin(
        "20",
        "Ctrl+N; S, units, Enter, Inch, Esc; again with a click on the canvas; again in a sketch; Export DXF, a click in it, Esc; Export SVG, Esc; Insert SVG, XY, Ctrl+Z, Ctrl+Y; Change Parameters: Add w = 25, Inch, Add v = 25",
        STEP_TEXT[20],
    )
    if not new_document(run, r):
        return
    if not open_units(run, r, "search") or not choose_unit(run, r, "Inch"):
        return
    esc_closes(
        run,
        r,
        "step_20_units_esc",
        "S, units, Enter: Change Active Units; Inch chosen, then Esc: the dialog closed on the first Esc and nothing changed: the Browser still reads 'Units: mm' (X17).",
        "Change Active Units dialog",
    )
    units_are(run, r, "mm", "nothing changed")
    if not open_units(run, r, "search"):
        return
    run.canvas_keyboard()
    esc_closes(
        run,
        r,
        "step_20_units_canvas_esc",
        "Opened again, a click on the empty canvas, Esc: the dialog closed on the first Esc; 'Units: mm'.",
        "Change Active Units dialog",
    )
    if not create_sketch_on_xy(run, r):
        return
    draw_line(run, [(-20, 0), (20, 0)])  # something for Export DXF and Export SVG to offer
    if not open_units(run, r, "search"):
        return
    run.canvas_keyboard()
    esc_closes(
        run,
        r,
        "step_20_units_sketch_esc",
        "The same inside a sketch (Sketch1 open on XY): Esc closed the dialog at once, the sketch still open; 'Units: mm'.",
        "Change Active Units dialog",
    )
    r.check(run.sketch() is not None, "the sketch stays open")
    units_are(run, r, "mm", "the units unchanged")
    for command, dialog, label in (("sketch.export_dxf", "export_dxf_dialog", "Export DXF"), ("sketch.export_svg", "export_svg_dialog", "Export SVG")):
        button = (run.app.read().get("app_bar") or {}).get(command)
        if not button:
            run.fail(r, f"no_{dialog}", f"{label} is not on the Quick Access bar")
            return
        run.click_rect(button)
        opened = run.wait_dialog(dialog)
        if opened is None:
            run.fail(r, f"no_{dialog}", f"the {label} dialog did not open")
            return
        labels = list((opened.get("labels") or {}).values())
        if labels:
            run.click_rect(labels[0])
        tag = "dxf" if "dxf" in dialog else "svg"
        esc_closes(
            run,
            r,
            f"step_20_export_{tag}_esc",
            f"{label} on the Quick Access bar, a click inside its dialog, Esc: the dialog closed on the first Esc and no file was asked for.",
            f"{label} dialog",
        )
        r.check(_find_dialog(label, timeout=0.8) is None, f"no {label} file window was opened")
    p2c5.finish_sketch(run, r)
    before = sketch_names(run)
    if not run.click_toolbar_button("sketch.insert_svg") or not insert_file(run, r, "Select SVG File", DATA / "insert_flag.svg") or not pick_xy(run, r):
        return
    time.sleep(0.6)
    run.rest()
    run.view(
        r,
        "step_20_svg_preview",
        "No sketch was open: Insert SVG, insert_flag.svg, XY: a new sketch in the Browser, the manipulator on the flag at the origin, the dialog open; the view fitted to the 40 mm flag, which fills the canvas's middle with the manipulator's hub at its centre (F22), the grid at its adaptive step (X21).",
        settle=0.4,
    )
    pyautogui.hotkey("ctrl", "z")
    time.sleep(1.0)
    run.rest()
    run.view(r, "step_20_svg_undone", "Ctrl+Z: the Insert SVG dialog closed and the preview sketch is gone: the Browser lists only Sketch1.", settle=0.4)
    r.check(run.modify_dialog() is None and sketch_names(run) == before, f"the dialog closed and the sketch is gone ({sketch_names(run)}; before {before})")
    pyautogui.hotkey("ctrl", "y")
    time.sleep(1.0)
    run.rest()
    run.view(r, "step_20_svg_no_redo", "Ctrl+Y: nothing comes back, no empty sketch: the Browser still lists only Sketch1.", settle=0.4)
    r.check(sketch_names(run) == before, f"Ctrl+Y brought nothing back ({sketch_names(run)})")
    if open_parameters(run, r) is None:
        return
    row = add_parameter(run, r, "w", "25")
    cells = row_texts(run, row)
    run.view(r, "step_20_parameter_w", "Change Parameters, Add, w, Tab, 25, Enter: a user parameter w, its Unit mm, the table writing the unit after the number: Expression 25 mm, Value 25, the number alone in the design's unit (F2, decision 201; F16, decision 278).", settle=0.4)
    r.check(cells.get("unit") == "mm" and cells.get("value") == "25", f"w reads Unit mm, Value 25 ({cells})")
    close_parameters(run)  # the dialog holds the window while it is open (F10): Change Active Units with it closed
    if not change_units(run, r, "Inch", "search"):
        return
    if open_parameters(run, r) is None:
        return
    row = run.show_row("user:w")
    cells = row_texts(run, row)
    run.view(r, "step_20_parameter_w_inch", "Change Active Units to Inch: w's row still reads Unit mm and Expression 25 mm; its Value reads 0.9843, the same length in the design's inches (F16, decision 278; before it: 25 mm).", settle=0.4)
    r.check(cells.get("unit") == "mm" and cells.get("expression") == "25 mm" and cells.get("value") == "0.9843", f"w keeps Unit mm and 25 mm, its Value 0.9843 in the inch design ({cells})")
    row = add_parameter(run, r, "v", "25")
    cells = row_texts(run, row)
    run.view(
        r,
        "step_20_parameter_v_inch",
        "A new parameter v typed 25 in the inch design: 25 inches, a new one starting in the document's unit: its row reads Unit in, Expression 25 in, Value 25 (N7, decision 179; F2, decision 201).",
        settle=0.4,
    )
    r.check(cells.get("unit") == "in" and cells.get("value") == "25", f"v reads Unit in, Value 25 ({cells})")
    close_parameters(run)


SAMPLE_STEPS = {
    1: step_1,
    2: step_2,
    3: step_3,
    4: step_4,
    5: step_5,
    6: step_6,
    7: step_7,
    8: step_8,
    9: step_9,
    10: step_10,
    11: step_11,
    12: step_12,
    13: step_13,
    14: step_14,
    15: step_15,
    16: step_16,
    17: step_17,
    18: step_18,
    19: step_19,
    20: step_20,
}


def earlier_run(out_dir: Path) -> dict | None:
    """The views.json of the last run, which a ``--steps`` re-run keeps for the steps it does not run."""
    path = out_dir / "views.json"
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    except ValueError:
        return None


def clear_steps(out_dir: Path, steps: list[int]) -> None:
    """A re-run's own screenshots and hands-on candidates cleared, the other steps' kept (``fresh_out_dir`` clears all);
    a step's number stands in its views' names with a leading nought or with none (p25c1's ``step_8_refused``)."""
    for number in sorted({f"{step:02d}" for step in steps} | {str(step) for step in steps}):
        for path in out_dir.glob(f"step_{number}_*.png"):
            path.unlink()
        for folder in views.PENDING.glob(f"{out_dir.name}.step_{number}_*"):
            if folder.is_dir():
                shutil.rmtree(folder)


def merged(earlier: dict, data: dict, steps: list[int]) -> dict:
    """A ``--steps`` re-run's data with the earlier run's steps, views and golden comparisons for the steps it did not
    run, in step order, so REPORT.md and ``--finalize`` cover the whole checklist (X18)."""
    keep = [s for s in earlier.get("steps", []) if not (str(s["step"]).isdigit() and int(s["step"]) in steps)]
    files = {f for s in keep for f in s["views"]}
    out = dict(data)
    out["steps"] = sorted(keep + data["steps"], key=lambda s: int(s["step"]) if str(s["step"]).isdigit() else 0)
    out["views"] = [v for v in earlier.get("views", []) if v["file"] in files] + data["views"]
    out["goldens"] = [g for g in earlier.get("goldens", []) if g["name"].split(".", 1)[-1] + ".png" in files] + data["goldens"]
    out["not_compared"] = {**{k: v for k, v in (earlier.get("not_compared") or {}).items() if k + ".png" in files}, **data["not_compared"]}
    kept = sorted({int(s["step"]) for s in keep if str(s["step"]).isdigit()})
    out["notes"] = data["notes"] + [
        f"Steps {', '.join(map(str, steps))} re-run on {data['run_at']} (--steps); steps {', '.join(map(str, kept))} and their views are the run of {earlier.get('run_at')}, kept from views.json."
    ]
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Phase 2 chunk 6 hands-on check (the Phase 2 gate and chunk 6's checklist, X18)")
    parser.add_argument("--steps", default="", help="comma-separated steps to run (default: 1 to 20); a re-run keeps the other steps' views from the last run")
    parser.add_argument(
        "--finalize", default="", metavar="SEEN_JSON", help="no app: rewrite handson_out/p2c6/REPORT.md from views.json and the session's readings"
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
    notes.append("Confirm rows are NEEDS-HUMAN by design: " + CONFIRM_TEXT + ".")
    notes.append(
        "Steps 2 to 6 build on step 1, and 8 to 13 on step 7 (one document each, as the checklist's steps 1 to 7); steps 14 to 20 each start a new document. Steps 7 to 20 are chunk 6's hands-on checklist (decision 180), its step 8 (the golden batch) answered by decision 173."
    )
    try:
        app = App([], "new")
        try:
            app.wait_ready()
            start_input(app, notes)  # the input guard on (KB B10)
            run = GateRun(app, results)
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
