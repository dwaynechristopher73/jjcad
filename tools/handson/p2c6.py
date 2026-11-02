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

Run with ``python tools/handson_check.py --chunk p2c6`` (``--steps 1,2`` runs the first steps only: a later step
needs what the earlier ones leave; ``--no-countdown``). The report goes to ``handson_out/p2c6/REPORT.md``, each view
checked against its hands-on golden.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import math
import re
import subprocess
import sys
import time
from pathlib import Path

import pyautogui
from PIL import Image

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
    write_report,
)
from handson.p2c1 import SketchRun as _SketchRun, _find_dialog, coverage, is_sketch_blue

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
]
STEP_TEXT = dict(STEPS)
CONFIRM = [
    ("DX1", 3, "Insert DXF's Insert Mode starts at Single Sketch"),
    ("DX2", 3, "the inserted lines, arcs and circles arrive Fix-constrained (green), their ends joined without badges"),
    ("DX23", 3, "with no sketch active, Insert DXF's OK leaves the new sketch closed (decision 169)"),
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


class GateRun(_SketchRun):
    def __init__(self, app: App, results: list[Result]) -> None:
        super().__init__(app, results)
        self.out_dir = OUT_DIR
        self.icon_free: Image.Image | None = None

    def mm(self, x: float, y: float) -> tuple[int, int]:
        return to_screen(self.sketch() or {}, x, y)

    def click_mm(self, x: float, y: float) -> None:
        self.click_at(self.mm(x, y))

    def px_per_mm(self) -> float:
        sketch = self.sketch() or {}
        return math.dist(sketch["origin"], sketch["x100"]) / 100 if sketch.get("origin") else 0.0

    def dof(self) -> int | None:
        """The degrees of freedom the status bar's label reads (UI Automation); 0 when it reads Fully constrained."""
        text = self.control_text("status:sketch")
        if "fully constrained" in text.lower():
            return 0
        return self.dof_from_label(text)

    def away(self) -> None:
        cx, cy, cw, ch = self.canvas()
        pyautogui.moveTo(cx + 12, cy + ch - 12, duration=0.2)  # the canvas's lower left corner: nothing is drawn there
        time.sleep(0.4)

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


def frame(run: GateRun, r: Result, centre, span_mm: float) -> None:
    """Zoom with the wheel until about ``span_mm`` fills the canvas height, then pan ``centre`` to the canvas middle with a
    middle-button drag: where the script works, nothing judged."""
    cx, cy, cw, ch = run.canvas()
    middle = (cx + cw // 2, cy + ch // 2)
    target = ch / span_mm
    sign = 1
    for _ in range(16):
        scale = run.px_per_mm()
        if not scale or 0.8 * target <= scale <= 1.25 * target:
            break
        zoom_in = scale < target
        run.wheel(sign if zoom_in else -sign, at=middle)
        if (run.px_per_mm() > scale) != zoom_in:  # this wheel zooms the other way
            sign = -sign
    run.drag(run.mm(*centre), middle, button="middle", steps=10)
    time.sleep(0.4)
    r.note(f"framed: {run.px_per_mm():.2f} px a millimetre (aimed at {target:.2f}), the point {centre} mm dragged to the canvas middle")


def create_sketch_on_xy(run: GateRun, r: Result) -> bool:
    if not run.click_toolbar_button("sketch.create"):
        return False
    planes = run.app.wait_for("origin_planes", True, timeout=4.0) or {}
    if "XY" not in planes:
        r.check(False, f"no XY square to click ({sorted(planes)})")
        return False
    run.click_at(planes["XY"])
    if run.wait_sketch(True) is None:
        r.check(False, "the sketch did not start")
        return False
    time.sleep(0.6)
    return True


def dimension_all(run: GateRun, r: Result, plan, start: int) -> bool:
    """D, then each dimension of ``plan``; each must take one degree of freedom (the label read through UI Automation)."""
    pyautogui.press("d")
    time.sleep(0.3)
    seen, good = [], True
    for n, (what, picks, place, value) in enumerate(plan, start=1):
        typed = run.dimension(picks, place, value)
        dof = run.dof()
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
    run.away()
    shot, origin, path = run.shot("step_01_drawn", settle=0.6)
    r.screenshots.append(path)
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
    dof = run.dof()
    r.check(dof == BRACKET_FREEDOM, f"the label reads 'Sketch1: {BRACKET_FREEDOM} degrees of freedom' ('{label}')")
    if dof != BRACKET_FREEDOM:
        refs = (run.sketch() or {}).get("constraint_refs") or {}
        kinds = (run.sketch() or {}).get("constraint_types") or {}
        r.note("the constraints: " + "; ".join(f"{kinds.get(cid)} {refs[cid]}" for cid in sorted(refs) if kinds.get(cid) != "coincident"))
    run.icon_free = run.icon(shot, origin, "Sketch1")
    dimension_all(run, r, BRACKET_DIMENSIONS, BRACKET_FREEDOM)
    run.away()
    shot2, origin2, path2 = run.shot("step_01_constrained", settle=0.7)
    r.screenshots.append(path2)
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
    run.away()
    shot, origin, path = run.shot("step_02_wider", settle=0.6)
    r.screenshots.append(path)
    label = run.label_text(shot, origin)
    r.check(text_matches(label, "Sketch1: Fully constrained", 0.8), f"still 'Sketch1: Fully constrained' ('{label}')")
    bottom = coverage(shot, origin, run.mm(0, 0), run.mm(WIDER, 0), predicate=is_neutral)
    right = coverage(shot, origin, run.mm(WIDER, 0), run.mm(WIDER, 20), predicate=is_neutral)
    hole = sum(near(shot, origin, run.mm(WIDER - 15 + HOLE_R * math.cos(a), 10 + HOLE_R * math.sin(a)), is_neutral) for a in (0.0, 1.57, 3.14, 4.71)) / 4
    old = coverage(shot, origin, run.mm(80, 2), run.mm(80, 18), predicate=is_drawn)
    r.check(bottom >= 0.6 and right >= 0.6, f"the bottom reaches {WIDER} and the right side stands there (coverage {bottom:.2f}, {right:.2f})")
    r.check(hole >= 0.75, f"hole 2 moved with the right side, 15 mm from it ({hole:.2f} of its rim drawn there)")
    r.check(old <= 0.25, f"the old right side at 80 is gone ({old:.2f} of it still drawn)")
    rect = ((run.sketch() or {}).get("dimensions") or {}).get("d1") or rect  # the text moved with the longer side
    text = ocr_best(crop(shot, origin, rect, pad=4), str(WIDER))
    r.check(text_matches(text, str(WIDER), 0.6), f"the dimension reads {WIDER} (OCR '{text}')")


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
    shot0, origin0, path0 = run.shot("step_03_export_dialog", settle=0.4)
    r.screenshots.append(path0)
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
    shot1, origin1, path1 = run.shot("step_03_insert_dialog", settle=0.4)
    r.screenshots.append(path1)
    mode = run.control_text("insert_dxf_mode")
    r.check(text_matches(mode, "Single Sketch", 0.8), f"Insert Mode reads Single Sketch ('{mode}')")
    insert = run.control("insert_dxf_ok")
    if insert is None:
        r.check(False, "the Insert DXF dialog has no OK")
        return
    run.click_control(insert)
    time.sleep(1.5)
    r.check(run.app.read().get("sketch") is None, "OK left the new sketch closed: no sketch is being edited (DX23)")
    shot2, origin2, path2 = run.shot("step_03_inserted", settle=0.6)
    r.screenshots.append(path2)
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
    run.away()
    before = run.sketch() or {}
    shot3, origin3, path3 = run.shot("step_03_round_trip", settle=0.6)
    after = run.sketch() or {}
    if (before.get("origin"), before.get("x100")) != (after.get("origin"), after.get("x100")):
        r.note(f"the view still moved while the screenshot was taken (origin {before.get('origin')} then {after.get('origin')})")
    r.screenshots.append(path3)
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
    pyautogui.press("l")
    time.sleep(0.3)
    for point in CARD:
        run.click_mm(*point)
    # pressed on the last point and dragged: a tangent arc. The press waits out Windows' double-click time first: a press
    # on the point just clicked, sooner, is a double-click, which ends the chain (the first real run lost its notch so)
    time.sleep(ctypes.windll.user32.GetDoubleClickTime() / 1000 + 0.2)
    run.drag(run.mm(*CARD_ARC[0]), run.mm(*CARD_ARC[1]), steps=10)
    time.sleep(0.3)
    for point in CARD_AFTER_ARC:
        run.click_mm(*point)
    pyautogui.press("esc")
    time.sleep(0.3)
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
    run.away()
    shot, origin, path = run.shot("step_04_drawn", settle=0.6)
    r.screenshots.append(path)
    dof = run.dof()
    r.check(dof == CARD_FREEDOM, f"the outline, filleted, has {CARD_FREEDOM} degrees of freedom left ({dof})")
    entities = (run.sketch() or {}).get("entities") or {}
    kinds = {k: sum(1 for i in entities.values() if i["type"] == k) for k in ("line", "arc")}
    r.check(kinds == {"line": 7, "arc": 5}, f"seven lines, the notch's arc and four fillets ({kinds})")
    dimension_all(run, r, CARD_DIMENSIONS, CARD_FREEDOM)
    run.away()
    shot2, origin2, path2 = run.shot("step_04_constrained", settle=0.7)
    r.screenshots.append(path2)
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
    r.screenshots.append(str(picture))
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
    shot, origin, path = run.shot("step_06_new", settle=0.5)
    r.screenshots.append(path)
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
    shot2, origin2, path2 = run.shot("step_06_reopened", settle=0.6)
    r.screenshots.append(path2)
    rows = [c.name for c in run.controls_named("browser_tree", kind="TreeItem")]
    r.check("Sketch1" in rows and "Sketch2" in rows, f"the Browser lists both sketches (its rows: {rows})")
    canvas = run.canvas_crop(shot2, origin2).convert("RGB")
    drawn = sum(1 for x in range(0, canvas.width, 2) for y in range(0, canvas.height, 2) if is_drawn(canvas.getpixel((x, y))))
    r.check(drawn > 300, f"the two sketches are drawn on the canvas ({drawn} curve pixels sampled)")


SAMPLE_STEPS = {1: step_1, 2: step_2, 3: step_3, 4: step_4, 5: step_5, 6: step_6}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Phase 2 chunk 6 hands-on check (the Phase 2 gate)")
    parser.add_argument("--steps", default="", help="comma-separated steps to run (default: 1 to 6; each builds on the one before)")
    parser.add_argument("--no-countdown", action="store_true")
    args = parser.parse_args(argv)
    wanted = [int(s) for s in args.steps.split(",") if s.strip()] or list(SAMPLE_STEPS)
    fresh_out_dir(OUT_DIR)  # the report folder and this chunk's earlier hands-on candidates cleared
    results: list[Result] = []
    notes: list[str] = []
    screen = pyautogui.size()
    notes.append(f"Screen {screen.width} x {screen.height}; pyautogui fail-safe on (top-left corner aborts).")
    notes.append("Confirm rows are NEEDS-HUMAN by design: " + CONFIRM_TEXT + ".")
    try:
        app = App([], "new")
        try:
            app.wait_ready()
            start_input(app, notes, countdown_first=not args.no_countdown)  # the input guard on (KB B10)
            run = GateRun(app, results)
            for number in wanted:
                try:
                    SAMPLE_STEPS[number](run)
                except pyautogui.FailSafeException:
                    raise
                except Exception as exc:  # noqa: BLE001 - one broken step must not stop the report
                    r = run.current if run.current is not None and run.current.step == str(number) else run.begin(str(number), "", STEP_TEXT[number])
                    r.human(f"the step could not be completed by the script: {exc!r}")
                    pyautogui.press("esc")
        finally:
            app.close()
            unguard_input()
    except OutsideApp as exc:
        notes.append(f"STOPPED by the input guard: {exc}.")
    except pyautogui.FailSafeException:
        notes.append("ABORTED by the mouse fail-safe (top-left corner).")
    report = write_report(results, notes, OUT_DIR, "Phase 2 chunk 6 (p2c6, the Phase 2 gate)")
    print(f"report: {report}")
    for r in results:
        print(f"step {r.step}: {r.verdict}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
