"""Phase 2 chunk 4 hands-on steps (docs/PHASE2-PLAN.md, chunk 4, "Hands-on
steps (p2c4, replacing the list above)", with the session's approved
changes folded in), performed with real mouse and keyboard input and judged
from screenshot pixels and Windows OCR; the Confirm rows are reported as
NEEDS-HUMAN with "confirm against Fusion if available, else accept the
stated expectation". The probe (``JJCAD_HANDSON_RECTS``) only says where
things are; every verdict comes from the screenshots.

The app is launched without ``--sample``; step 0 makes a new document
(Ctrl+N), opens a sketch on XY and zooms in, and every later step draws its
own geometry and takes it back with Ctrl+Z at its end, so each step starts
on an empty sketch, except steps 13 to 15, whose geometry step 16 saves and
reopens.

Run with ``python tools/handson_check.py --chunk p2c4`` (``--steps 3,4`` for
some steps; step 0 always runs first; ``--no-countdown``). The report goes
to ``handson_out/p2c4/REPORT.md``.
"""

from __future__ import annotations

import argparse
import math
import re
import statistics
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pyautogui
from PIL import Image

from handson.driver import (
    ACCENT,
    App,
    CANVAS_BG,
    crop,
    fraction_near,
    fresh_out_dir,
    ocr,
    ocr_best,
    OUT_ROOT,
    OutsideApp,
    region_diff,
    Result,
    save_path,
    show_button,
    no_start_wait,
    start_input,
    text_matches,
    unguard_input,
    write_report,
)
from handson.p2c1 import _find_dialog, blue_near, coverage, is_sketch_blue, part_mask
from handson.p2c2 import circle_coverage, is_badge_grey, is_green, is_selected_fill, lattice_fraction, lattice_median, tick_state
from handson.p2c3 import SketchRun as _P3Run, click_lowest_word, soft_invert, text_only

OUT_DIR = OUT_ROOT / "p2c4"
REPO = Path(__file__).resolve().parents[2]

STEPS = [
    (0, "Ctrl+N for a new document (the app launched without --sample), Create Sketch on XY, Snap to grid off (the palette box clear); zoom in; the first line drawn leaves the view where it was: the origin's canvas position and the pixels per millimetre unchanged after each click (a canvas patch with the axes' crossing and the grid lines is the same pixels after each click, and each line lies between the clicks that placed it)."),
    (1, "Draw a line, then pick Tangent Arc from the Arc dropdown: a first click in empty canvas gives a plain message; a click on the line's end and a second point make an arc that continues the line (its first pixels continue the line's direction) with a tangent badge."),
    (2, "Line: hovering the arc's end shows the endpoint marker (none with Ctrl held); a line started on it, moved along the arc's direction, shows the tangent glyph and gets a tangent badge (U25). Shift over a line's middle: the midpoint marker and, on the click, a midpoint badge. Near two crossing lines: the intersection marker; none with Ctrl."),
    (3, "Line: rest the cursor on a line's endpoint (the 400 ms dwell), start a line elsewhere and move level with that endpoint: a dashed tracking line and the horizontal glyph; the click gives a horizontal badge. Rest on a line's body, start a line and move near-parallel to it: the parallel glyph and the click gives a parallel badge."),
    (4, "3-Point Arc: the bulge follows the cursor to both sides of the chord. Center Point Arc: the sweep follows the cursor both ways; started on a line's end and swept quickly to 210 degrees, the preview still shows 210 degrees after a 600 ms pause with the pointer still (session 4e); typed 90 gives a 90 degree arc with its dimension. Change Parameters: that sweep's row reads deg (90 deg); 60 deg typed in its Expression makes the arc 60 degrees on screen."),
    (5, "Center Rectangle from the Rectangle dropdown: dashed diagonals in the rubber band, and placed, construction diagonals with a centre point. 3-Point Rectangle: perpendicular and parallel badges only."),
    (6, "2-Point Circle with 20 typed: its dimension reads 20 with the diameter sign. 3-Point Circle through three clicks. 2-Tangent Circle on two lines with radius 8 typed: two tangent badges. 3-Tangent Circle picked inside a triangle: the incircle."),
    (7, "Slot (Center to Center): the slot is drawn and the status label's degrees of freedom rise by 5; D on an end arc, 5, Enter: both arcs take radius 5."),
    (8, "Polygon (Circumscribed) with Sides 6 typed: a hexagon with one polygon badge; the badge clicked and deleted: the six lines stay, free (the degrees of freedom rise)."),
    (9, "Ellipse: centre click, 30, Tab, 30, click, 15, Enter: an ellipse with semi-axes 30 and 15 at 30 degrees, its dashed half-axis lines and three dimensions."),
    (10, "Spline through four clicks ended by the green check; Enter ends the tool; the spline clicked shows its end handles and a clicked fit point shows its own handle; a second spline is dropped by Esc with nothing made (U16; departure 24 withdrawn); Close Spline from the right-click list closes the first."),
    (11, "Point: two clicks place two points, each marker a circle with both bars of its plus (chunk 6b item F14); Esc exits the tool (U16): a later click places nothing."),
    (12, "Text inside a rectangle: s typed in the Text dialog's String field is an s and opens nothing; JJ (height 12) read by OCR on the canvas; the outer profile clicked is filled with holes where the letters are (U18); the frame dashed with its corner points; a double-click on a letter opens Edit Text with String, Font and Height filled in, and OK with J2 changes the letters; the right-click list still has Edit Text; Explode Text gives green fixed curves with no free-end ring at any piece end (no sketch blue there) and leaves the selection label empty, and a double-click on them opens nothing. The window stays on the 1366 x 768 screen without View > Reset layout."),
    (13, "Snap to grid on (the palette box ticked), a line drawn by two off-grid clicks: both ends lie on grid lines."),
    (14, "View menu: Command line, with no tick before and a tick after; the strip sits above the timeline. L, 0,0, @40,0, @30<90, Esc: a 40 mm line and a 30 mm vertical one; the start typed at 0,0 joins the sketch origin, so no free-end ring there (session 4g fix 6). Enter on the empty strip repeats Line. s in the strip opens no search. An unknown alias reads a plain message. A rectangle typed back to 0,0 shades as a closed profile with no badge at the joint. L, 30<90 starts at (0, 30)."),
    (15, "Two dimensions, named by the sketch's count (d9 and d10 in this run), the second set to the first / 2; Change Parameters: rename the first to side in its Name cell: the row reads side and the second's expression reads side / 2. A row clicked (no cell editor), then L: nothing starts, the Parameters dialog holding the window until it closes (chunk 6b item F10, decision 230; before it Line started), and no cell editor opens (the chunk 3 known issue, with real OS input)."),
    (16, "Ctrl+S to a file; Ctrl+N; Ctrl+O the file and edit the sketch: every entity is back on screen. An edit, then Ctrl+N: the unsaved-changes prompt (Cancel). Finish Sketch."),
]
STEP_TEXT = dict(STEPS)
CONFIRM = [
    ("U34", 1, "a tool started from a toolbar button's dropdown (Tangent Arc, Center Point Arc, the Center and 3-Point Rectangles, the 2-Point and tangent circles) highlights no toolbar button; a button lights only while its own tool runs (session 4g fix 7: Fusion highlights the running tool's own icon; for a dropdown tool no source settles it)"),
    ("U25", 2, "tangent inference while continuing from an arc: the tangent glyph and constraint for a line leaving an arc's end along it"),
    ("U25", 3, "inference glyphs beside the cursor (tracking, parallel) from the badge pictograms"),
    ("Tracking writes H/V", 3, "JJ CAD reading: a tracking alignment writes a horizontal or vertical point constraint"),
    ("Grid yields, dwell", 3, "JJ CAD reading: grid snap yields to object snaps, and a point or curve joins the inference set after a 400 ms dwell (departure 5)"),
    ("U15", 4, "Center Point Arc sweep follows the cursor's travel; 3-Point Arc's bulge preview updates live"),
    ("U13", 5, "3-Point Rectangle writes perpendicular and parallel only; Center Rectangle has no symmetric constraint"),
    ("U12 (second half)", 6, "2-Tangent and 3-Tangent circles write tangent constraints"),
    ("Tangent circles", 6, "JJ CAD reading: 2-Tangent Circle takes lines only and 3-Tangent Circle takes the circle nearest the picks (departures 13, 14)"),
    ("Concentric", 6, "JJ CAD reading: a centre snap between circles writes Concentric"),
    ("U14", 8, "the polygon is one composite polygon constraint (one badge), and deleting it leaves free lines"),
    ("Polygon centre point", 8, "JJ CAD reading: the polygon's construction centre point (departure 7)"),
    ("Ellipse half-axes", 9, "JJ CAD reading: the ellipse's construction half-axis lines (departure 6)"),
    ("U16", 10, "Esc exits the Spline tool and drops the spline in progress (Fusion, departure 24 withdrawn)"),
    ("Curvature (G2)", 10, "JJ CAD reading: Curvature (G2) is built for spline to line and spline to arc only; spline to spline is not built (departure 19)"),
    ("U16", 11, "Esc exits the Point tool"),
    ("U18", 12, "text letters take part in profile detection with surrounding geometry"),
    ("Text readings", 12, "JJ CAD reading: text's literal string, the height as a model parameter, rotation by the dialog's Angle field, Explode giving fixed curves (departures 9, 10, 32)"),
    ("Grid yields", 13, "JJ CAD reading: grid snap yields to object snaps (departure 5)"),
    ("Typed points", 14, "JJ CAD reading: typed points are exact and join only a point they land on exactly; @ is from the last point placed and r<angle from the sketch origin (departures 33 and 34 as changed on 2026-10-21)"),
    ("Departure 38", 14, "JJ CAD reading: a point of the geometry lying on the sketch origin is snapped to before the origin itself (a curve's end there keeps its tangent, a chain closes on its start); one 2021 forum report has Fusion's origin winning over a circle's centre on the same spot (session 4g fix 6)"),
    ("Departure 36 as changed", 16, "the Sketch Palette minimizes like Fusion's: a minimize control in its title bar in place of a close X; minimized, only its title bar shows and stays so while tools start and end; a click on the title bar expands it; View > Reset layout restores it expanded; the View menu's Sketch Palette entry stays as a backup (it opens a minimized palette and minimizes an open one; ticked while open). A minimized palette stays minimized across a restart, as the other panels keep their layout (departure 37 dropped, Dwayne's decision of 2026-10-22)"),
]
CONFIRM_TEXT = "confirm against Fusion if available, else accept the stated expectation"
ZOOM_NOTCHES = 17  # a new document's sketch opens at about 0.3 px/mm on this screen; 17 notches give about 3.3 px/mm (measured)


# ---------------------------------------------------------------------------
# pixel predicates (theme colours from jjcad/ui/theme.py, as they land on screen)
# ---------------------------------------------------------------------------


def is_inference(c) -> bool:
    """The blue-cyan of snap markers, tracking lines and glyphs (80, 215, 235), antialiased edges included; not the
    sketch blue (green under 0.8 of blue), not the hover (170, 220, 255: red too high), not the selection (green too low)."""
    r, g, b = c[:3]
    return r <= 140 and b > r + 60 and g >= 0.8 * b and g >= 100


def is_handle_amber(c) -> bool:
    r, g, b = c[:3]
    return abs(r - 240) <= 30 and abs(g - 200) <= 30 and abs(b - 90) <= 40


def is_amber_line(c) -> bool:
    """The handle's 1.5 px line, antialiased to about three quarters amber on the dark canvas (the UI test's measure)."""
    r, g, b = c[:3]
    return r >= 150 and r >= g and r - b >= 80 and g - b >= 50


def is_frame_grey(c) -> bool:
    r, g, b = c[:3]
    return max(abs(r - 140), abs(g - 140), abs(b - 140)) <= 30


def is_fixed_green(c) -> bool:
    r, g, b = c[:3]
    return max(abs(r - 90), abs(g - 200), abs(b - 120)) <= 40


def is_drawn(c) -> bool:
    """Anything brighter than the canvas background and its grid (a point, a dot)."""
    return max(c[:3]) >= 110


def is_grid(c) -> bool:
    """A grid line (58, 58, 58), a major one, or an axis (104, 104, 104): neutral grey above the background."""
    r, g, b = c[:3]
    return max(r, g, b) - min(r, g, b) <= 8 and 50 <= r <= 115


def count_near(shot: Image.Image, origin, centre, radius: int, predicate=is_inference) -> int:
    rgb = shot.convert("RGB")
    ox, oy = origin
    n = 0
    for dx in range(-radius, radius + 1):
        for dy in range(-radius, radius + 1):
            x, y = centre[0] - ox + dx, centre[1] - oy + dy
            if 0 <= x < rgb.width and 0 <= y < rgb.height and predicate(rgb.getpixel((x, y))):
                n += 1
    return n


def count_in(shot: Image.Image, origin, rect, predicate) -> int:
    if not rect:
        return 0
    x, y, w, h = rect
    return count_near(shot, origin, (x + w // 2, y + h // 2), max(w, h) // 2, predicate) if w and h else 0


def samples_blue(shot, origin, points, radius: int = 2, predicate=is_sketch_blue) -> float:
    pts = [tuple(p) for p in points or []]
    if not pts:
        return 0.0
    return sum(1 for p in pts if blue_near(shot, origin, p, radius, predicate)) / len(pts)


def dashed_coverage(shot, origin, a, b, samples: int = 40, predicate=is_sketch_blue) -> float:
    """Coverage with no neighbourhood: a dashed line reads well under a solid one (the UI tests' measure)."""
    hits = 0
    rgb = shot.convert("RGB")
    for i in range(1, samples + 1):
        t = i / (samples + 1)
        x, y = round(a[0] + (b[0] - a[0]) * t) - origin[0], round(a[1] + (b[1] - a[1]) * t) - origin[1]
        if 0 <= x < rgb.width and 0 <= y < rgb.height and predicate(rgb.getpixel((x, y))):
            hits += 1
    return hits / samples


def dash_gaps(shot, origin, a, b, predicate=is_sketch_blue, halfwidth: int = 1) -> tuple[float, float]:
    """Walk a-b pixel by pixel; a step is 'on' when the colour is within ``halfwidth`` px across the line.
    Returns (gaps per 100 px, the fraction on): a solid line has no gaps, a dashed one many (measured on the
    first p2c4 run: a tracking line is 8 px on, 1 px of background, so about 11 gaps per 100 px)."""
    rgb = shot.convert("RGB")
    length = math.dist(a, b)
    n = max(2, int(length))
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    px, py = -uy, ux
    on = []
    for i in range(n + 1):
        x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
        hit = False
        for k in range(-halfwidth, halfwidth + 1):
            qx, qy = round(x + px * k) - origin[0], round(y + py * k) - origin[1]
            if 0 <= qx < rgb.width and 0 <= qy < rgb.height and predicate(rgb.getpixel((qx, qy))):
                hit = True
                break
        on.append(hit)
    gaps = 0
    seen_on = False
    in_gap = False
    for v in on:
        if v:
            if in_gap and seen_on:
                gaps += 1
            seen_on, in_gap = True, False
        else:
            in_gap = True
    return gaps * 100.0 / max(1.0, length), sum(on) / len(on)


def soft_grey(image: Image.Image, low: int = 60, high: int = 216, mode: str = "min") -> Image.Image:
    """Dark text on white, antialiasing kept (soft_invert without its page); ``mode`` picks the channel
    reduction (min, mean or max: ClearType's coloured fringes read differently in each)."""
    arr = np.asarray(image.convert("RGB"), dtype=np.float32)
    arr = arr.min(axis=2) if mode == "min" else arr.mean(axis=2) if mode == "mean" else arr.max(axis=2)
    grey = 255 - np.clip((arr - low) * 255.0 / (high - low), 0, 255)
    return Image.fromarray(grey.astype(np.uint8), "L")


def in_context(image: Image.Image, prefix: str = "Value", suffix: str = "mm", high: int = 216, mode: str = "min", up: int = 1) -> Image.Image:
    """The label's pixels (dark on white) between two plain words drawn in the same size: Windows OCR
    skips a lone two- or three-character token (measured on this PC: a clean 12 px 'R5' drawn alone
    reads as nothing, 'R5 mm' reads), so the words give it a line to read; they are stripped from the
    reading afterwards, and only what lies between them is the label's reading."""
    from PIL import ImageDraw, ImageFont

    g = soft_grey(image, 60, high, mode)
    if up > 1:
        g = g.resize((g.width * up, g.height * up), Image.LANCZOS)
    font = ImageFont.truetype("segoeui.ttf", 12 * up)
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    w_pre = int(probe.textlength(prefix + " ", font=font)) + 4
    w_suf = int(probe.textlength(" " + suffix, font=font)) + 4
    h = max(g.height, 18 * up)
    page = Image.new("L", (w_pre + g.width + w_suf + 20, h + 20), 255)
    draw = ImageDraw.Draw(page)
    y = 10 + (h - 16 * up) // 2
    draw.text((10, y), prefix, fill=0, font=font)
    page.paste(g, (10 + w_pre, 10 + (h - g.height) // 2))
    draw.text((10 + w_pre + g.width + 4, y), suffix, fill=0, font=font)
    return page


CONTEXT_VARIANTS = ((216, "min", 1), (180, "mean", 1), (180, "mean", 3), (216, "mean", 3), (150, "max", 3))  # tried on the first runs' labels: each reads some the others miss


def ocr_short(image: Image.Image, expected: str) -> str:
    """OCR of a short label (a dimension text, a value box): plain, soft-inverted, then framed by two
    words in several renderings; the first reading that matches ``expected`` wins, else the longest."""
    readings: list[str] = []
    for candidate in (image, soft_invert(image)):
        for scale in (3, 4, 6):
            text = ocr(candidate, scale)
            if expected and short_match(text, expected):
                return text
            readings.append(text)
    for high, mode, up in CONTEXT_VARIANTS:
        page = in_context(image, high=high, mode=mode, up=up)
        for scale in (2, 3):
            text = ocr(page, scale).strip()
            words = text.split()
            if words and _alnum_word(words[0]) == "value":
                words = words[1:]
            if words and _alnum_word(words[-1]) == "mm":
                words = words[:-1]
            text = " ".join(words)
            if expected and short_match(text, expected):
                return text
            readings.append(text)
    return max(readings, key=len) if readings else ""


def short_match(reading: str, expected: str) -> bool:
    """A short label's reading holds the expected characters in order (OCR's O for 0 and S for 5 and
    the diameter sign as O or 0 allowed); a fuzzy ratio is too loose for two characters ('5' against '15')."""
    def norm(t: str) -> str:
        return _alnum_word(t.replace("Ø", "o").replace("ø", "o")).translate(str.maketrans("osil", "0511"))
    a, b = norm(reading), norm(expected)
    return bool(b) and b in a


def _alnum_word(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())


def caption_check(run, r: Result, shot, origin, box: dict | None, caption: str) -> bool:
    """A tool's value box is on screen: its caption reads ``caption`` (through UI Automation, chunk 6 item T3: the
    ``value_box_caption`` label over the probe's caption rectangle) beside a field drawn over the canvas (pixels). The
    rectangle is read here: a box follows the cursor, so ``box``, read as it appeared, can stand over its neighbour's
    caption or over nothing, which failed a different step of a whole run each time (S38)."""
    if not box:
        r.check(False, f"no {caption} box is open (the probe lists none)")
        return False
    purpose, reading = box.get("purpose"), ""
    for attempt in range(3):  # S82: the probe's caption rectangle and UI Automation's labels can be a moment apart while
        # the box follows the cursor, so the label overlapping it most was once a neighbour's (Angle for Major); read both again
        if attempt:
            time.sleep(0.15)
        box = next((b for b in run.value_boxes() if b.get("purpose") == purpose), box)
        cap = box.get("caption")
        label = run.control_at("value_box_caption", cap, kind="Text") if cap else None
        reading = label.text if label is not None else ""
        if text_matches(reading, caption, 0.7):
            break
    field = fraction_near(crop(shot, origin, box["rect"]).convert("RGB"), CANVAS_BG, 10)
    ok = text_matches(reading, caption, 0.7) and field < 0.5
    r.check(ok, f"a {caption} box is on screen (caption '{reading}', its field drawn over the canvas)")
    return ok


def mid(a, b) -> tuple[int, int]:
    return ((a[0] + b[0]) // 2, (a[1] + b[1]) // 2)


def typed(text: str, interval: float = 0.05) -> None:
    pyautogui.typewrite(text, interval=interval)
    time.sleep(0.25)


def press(key: str, times: int = 1, pause: float = 0.2) -> None:
    for _ in range(times):
        pyautogui.press(key)
        time.sleep(pause)


def confirm_rows(results: list[Result], step: int) -> None:
    for code, at_step, text in CONFIRM:
        if at_step == step:
            r = Result(f"Confirm {code}", f"after step {step}", text)
            r.human(CONFIRM_TEXT)
            results.append(r)


# ---------------------------------------------------------------------------
# the run
# ---------------------------------------------------------------------------


class SketchRun(_P3Run):
    def __init__(self, app: App, results: list[Result]) -> None:
        super().__init__(app, results)
        self.out_dir = OUT_DIR
        self.saved: Path | None = None
        self.notes: list[str] = []

    # -- positions from the probe -----------------------------------------------------------------
    def at(self, x: float, y: float) -> tuple[int, int]:
        """A sketch point (mm) on screen, from the probe's origin and its (100, 0) and (0, 100) points."""
        s = self.sketch() or {}
        o, xa, ya = s["origin"], s["x100"], s["y100"]
        return (round(o[0] + (xa[0] - o[0]) * x / 100 + (ya[0] - o[0]) * y / 100), round(o[1] + (xa[1] - o[1]) * x / 100 + (ya[1] - o[1]) * y / 100))

    def to_mm(self, p) -> tuple[float, float]:
        """A screen point back to sketch mm (the inverse of ``at``)."""
        s = self.sketch() or {}
        o, xa, ya = s["origin"], s["x100"], s["y100"]
        ax, ay = (xa[0] - o[0]) / 100, (xa[1] - o[1]) / 100
        bx, by = (ya[0] - o[0]) / 100, (ya[1] - o[1]) / 100
        dx, dy = p[0] - o[0], p[1] - o[1]
        det = ax * by - bx * ay or 1e-9
        return ((dx * by - bx * dy) / det, (ax * dy - dx * ay) / det)

    def px_per_mm(self) -> float:
        s = self.sketch() or {}
        return math.dist(s["origin"], s["x100"]) / 100.0

    def entity_ids(self, kind: str | None = None) -> list[str]:
        return [eid for eid, info in self.entities().items() if kind is None or info.get("type") == kind]

    def entity(self, eid: str) -> dict:
        return self.entities().get(eid) or {}

    def new_ids(self, before, kind: str | None = None) -> list[str]:
        return [eid for eid in self.entity_ids(kind) if eid not in before]

    def constraints(self, kind: str | None = None) -> dict[str, list[str]]:
        s = self.sketch() or {}
        types = s.get("constraint_types") or {}
        refs = s.get("constraint_refs") or {}
        return {cid: refs.get(cid, []) for cid, t in types.items() if kind is None or t == kind}

    def badges_of(self, kind: str) -> dict[str, list[list[int]]]:
        """Badge rectangles of the constraints of one kind (which rectangle to crop)."""
        rects = self.badge_rects()
        return {cid: rects[cid] for cid in self.constraints(kind) if cid in rects}

    def badge_rects(self) -> dict[str, list[list[int]]]:
        return (self.sketch() or {}).get("badges") or {}

    def palette(self) -> dict | None:
        return self.app.read().get("palette")

    def palette_box(self, key: str) -> list[int] | None:
        """A palette check box's rectangle; wheel the palette down first when it is scrolled out of view (a short dock)."""
        rect = ((self.palette() or {}).get("boxes") or {}).get(key)
        if rect is None:
            dock = (self.app.read().get("docks") or {}).get("sketch_palette")
            if dock:
                self.wheel(-5, at=(dock[0] + dock[2] // 2, dock[1] + dock[3] // 2 + 20))
                time.sleep(0.4)
            rect = ((self.palette() or {}).get("boxes") or {}).get(key)
        return rect

    def undo_count(self) -> int:
        return len(((self.app.read().get("undo") or {}).get("undo")) or [])

    def tool(self) -> str:
        return (self.sketch() or {}).get("tool") or ""

    def wait_tool(self, tool: str, timeout: float = 3.0) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.tool() == tool:
                return True
            time.sleep(0.05)
        return self.tool() == tool

    def away(self) -> tuple[int, int]:
        """A resting place for the pointer, on the canvas whatever the view: its lower right corner, clear of
        the drawings, the ViewCube and the navigation bar."""
        return self.canvas_point(0.94, 0.88)

    def park(self) -> None:
        pyautogui.moveTo(*self.away(), duration=0.15)
        time.sleep(0.2)

    # -- input --------------------------------------------------------------------------------------
    def click_mm(self, x: float, y: float, hold: tuple[str, ...] = ()) -> tuple[int, int]:
        p = self.at(x, y)
        self.click_at(p, hold)
        return p

    def key_tool(self, key: str, tool: str) -> None:
        press(key)
        self.wait_tool(tool)

    def clear_to(self, count: int) -> None:
        """Esc out of any tool and selection, then Ctrl+Z back to ``count`` undo steps: an empty sketch for the next step."""
        press("esc")
        press("esc")
        if count is None or not self.sketch():
            return
        for _ in range(60):
            if self.undo_count() <= count:
                break
            pyautogui.hotkey("ctrl", "z")
            time.sleep(0.25)
        time.sleep(0.3)

    def pick_dropdown(self, r: Result, button: str, entry: str, label: str, name: str) -> bool:
        """Open a Create button's dropdown with a real click on its arrow, read the entry's label through UI Automation
        (chunk 6 item T3), click it; the menu's grab is compared with its hands-on golden (``Run.shot_region``)."""
        if show_button(self, r, button) is None:  # the row scrolled to show the button whole first (T3D)
            return False
        arrow = (self.toolbar().get("arrows") or {}).get(button)
        if not arrow:
            r.check(False, f"no dropdown arrow on {button}")
            return False
        self.click_rect(arrow)
        menu = self.app.wait_for("popup_menu", True, timeout=3.0)
        if not menu:
            r.check(False, f"the {button} dropdown did not open")
            return False
        time.sleep(0.35)
        item = (menu.get("actions") or {}).get(f"action:{entry}")
        if not item:
            r.check(False, f"{label} is not in the dropdown ({list((menu.get('actions') or {}))})")
            press("esc")
            return False
        _image, _origin, path = self.shot_region(name, menu["rect"])
        r.screenshots.append(path)
        control = self.control(f"action:{entry}", within=f"menu:{button}")
        if control is not None:
            reading = control.name
            r.check(text_matches(reading, label, 0.7), f"the dropdown lists {label} ('{reading}')")
            self.click_control(control)
        else:
            r.check(False, f"the dropdown lists {label}: UI Automation found no {entry} entry in it (the probe's rectangle clicked instead)")
            x, y, w, h = item["rect"]
            pyautogui.moveTo(x + w // 2, y + h // 2, duration=0.2)
            time.sleep(0.15)
            pyautogui.click()
        self.app.wait_for("popup_menu", False, timeout=3.0)
        time.sleep(0.35)
        return True

    def ocr_status(self, shot, origin, expected: str = "") -> str:
        """The status bar's message through UI Automation (``Run.status_text``, chunk 6 item T3; the name stays for the
        callers, and ``expected`` is no longer needed)."""
        return self.status_text(shot, origin)

    def dof(self, shot, origin) -> tuple[int | None, str]:
        text = self.label_text(shot, origin)
        if text_matches(text, "Fully constrained", 0.75):
            return 0, text
        return self.dof_from_label(text), text

    def dimension_text(self, shot: Image.Image, origin, rect, expected: str) -> str:
        """OCR of a 12 px dimension label (see ``ocr_short``)."""
        return ocr_short(crop(shot, origin, rect, pad=2), expected)

    def box_text(self, shot: Image.Image, origin, box: dict, expected: str) -> str:
        """A value box's text through UI Automation, as p2c3's (chunk 6 item T3)."""
        field = self.control_at("value_box", box["rect"], kind="Edit")
        return field.text if field is not None else ""

    def reads(self, r: Result, shot: Image.Image, origin, did: str, expected: str, what: str = "") -> bool:
        """A dimension label's verdict: OCR when it reads (``short_match``); else its glyph pixels are
        checked and the reading is left to the human, with the app's own text as a note."""
        rect = self.dimensions().get(did)
        what = what or f"{did} reads {expected}"
        if rect is None:
            r.check(False, f"{what}: no text rectangle for {did}")
            return False
        reading = self.dimension_text(shot, origin, rect, expected)
        if short_match(reading, expected):
            r.check(True, f"{what} (OCR '{reading}')")
            return True
        drawn = self.text_drawn(shot, origin, rect)
        r.check(drawn, f"{what}: glyphs are drawn in its text rectangle")
        r.human(f"{what}: the OCR could not read the 12 px label (got '{reading}'); the app draws '{self.dimension_label(did)}' there, see the screenshot")
        return drawn

    def window_on_screen(self) -> tuple[bool, list[int]]:
        x, y, w, h = self.app.read()["window_frame"]
        sw, sh = pyautogui.size()
        return (x >= -8 and y >= -8 and x + w <= sw + 8 and y + h <= sh + 8), [x, y, w, h]


# ---------------------------------------------------------------------------
# steps
# ---------------------------------------------------------------------------


def step_0(run: SketchRun) -> None:
    r = run.begin("0", "Ctrl+N; Create Sketch on XY; zoom in; L and three clicks", STEP_TEXT[0])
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
    title = run.control_text("MainWindow")
    r.note(f"title bar '{title}'")
    run.click_toolbar_button("sketch.create")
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
    r.check(text_matches(label, "Sketch1", 0.7), f"a sketch is open (status label '{label}')")
    # the patch that must not change: the axes' crossing and the grid round the origin, clear of the lines drawn below
    o = run.at(0, 0)
    patch = [o[0] - round(30 * ppm), o[1] - round(8 * ppm), round(36 * ppm), round(36 * ppm)]
    before = crop(shot1, origin1, patch)
    axes = count_near(shot1, origin1, o, 3, lambda c: abs(c[0] - 104) <= 12 and abs(c[1] - 104) <= 12 and abs(c[2] - 104) <= 12)
    r.check(axes >= 10, f"the axes cross at the origin on screen ({axes} axis-grey pixels within 3 px of it)")
    clicks = [(15.0, 12.0), (52.0, 18.0), (40.0, 42.0)]
    points = []
    press("l")
    run.wait_tool("line")
    diffs = []
    for i, (x, y) in enumerate(clicks):
        p = run.at(x, y)
        points.append(p)
        run.click_at(p)
        shot, origin, path = run.shot(f"step_00_click_{i + 1}", settle=0.5)
        r.screenshots.append(path)
        diff = region_diff(before, crop(shot, origin, patch))
        diffs.append(diff)
        r.check(diff <= 1.0, f"after click {i + 1}: the patch round the origin is unchanged (mean difference {diff:.2f}; the view did not move or zoom)")
        r.note(f"after click {i + 1}: probe origin {run.at(0, 0)}, {run.px_per_mm():.3f} px per mm (positions only)")
    press("esc")
    run.park()
    shot2, origin2, path2 = run.shot("step_00_lines", settle=0.6)
    r.screenshots.append(path2)
    diff = region_diff(before, crop(shot2, origin2, patch))
    r.check(diff <= 1.0, f"after Esc: the patch is still unchanged (mean difference {diff:.2f})")
    for a, b in zip(points, points[1:]):
        cov = coverage(shot2, origin2, a, b)
        r.check(cov >= 0.9, f"a line lies between the clicks {a} and {b} that placed it (coverage {cov:.2f})")
    run.clear_to(run.base_undo)
    shot3, origin3, path3 = run.shot("step_00_cleared", settle=0.5)
    r.screenshots.append(path3)
    r.check(coverage(shot3, origin3, points[0], points[1]) <= 0.2, "Ctrl+Z twice: the two lines are gone (an empty sketch for step 1)")


def draw_line(run: SketchRun, points_mm, esc: bool = True) -> list[tuple[int, int]]:
    press("l")
    run.wait_tool("line")
    pts = []
    for x, y in points_mm:
        pts.append(run.click_mm(x, y))
    if esc:
        press("esc")
    return pts


def lines_between(run: SketchRun, a, b, tol: float = 6.0) -> str | None:
    for eid, info in run.entities().items():
        if info.get("type") != "line":
            continue
        s, e = info["points"]["start"], info["points"]["end"]
        if (math.dist(s, a) <= tol and math.dist(e, b) <= tol) or (math.dist(s, b) <= tol and math.dist(e, a) <= tol):
            return eid
    return None


def badge_drawn(shot, origin, rects, minimum: int = 6) -> tuple[bool, list[int]]:
    counts = [count_in(shot, origin, rect, is_badge_grey) for rect in rects or []]
    return (bool(counts) and all(c >= minimum for c in counts)), counts


def step_1(run: SketchRun) -> None:
    r = run.begin("1", "L two clicks, Esc; Arc dropdown, Tangent Arc; click empty canvas; click the line's end; click a second point; Esc", STEP_TEXT[1])
    run.clear_to(run.base_undo)
    a, b = draw_line(run, [(-75.0, -22.0), (-40.0, -10.0)])
    line = lines_between(run, a, b)
    if not run.pick_dropdown(r, "sketch.arc", "sketch.arc.tangent", "Tangent Arc", "step_01_arc_dropdown"):
        return
    run.wait_tool("arc.tangent")
    r.note(f"probe tool after the pick: '{run.tool()}' (a note)")
    run.click_mm(10.0, 35.0)
    time.sleep(0.4)
    shot0, origin0, path0 = run.shot("step_01_empty_click", settle=0.4)
    r.screenshots.append(path0)
    message = run.ocr_status(shot0, origin0, "Tangent Arc starts on the end of a line or an arc")
    r.check(text_matches(message, "Tangent Arc starts on the end of a line or an arc", 0.7), f"a first click in empty canvas reads a plain message (status bar '{message}')")
    r.note(f"U34 reading (session 4g fix 7): while Tangent Arc, picked from the dropdown, runs, the Arc button is drawn highlighted: {run.button_highlighted(shot0, origin0, 'sketch.arc')} (JJ CAD lights none)")
    end = tuple(run.entity(line)["points"]["end"]) if line else b
    run.click_at((end[0] + 2, end[1] + 1))
    target = run.at(-24.0, 2.0)  # the arc ends at about 55 degrees: its tangent is clear of the vertical and horizontal inference
    pyautogui.moveTo(*target, duration=0.3)
    time.sleep(0.3)
    run.click_at(target)
    press("esc")
    run.park()
    shot, origin, path = run.shot("step_01_tangent_arc", settle=0.6)
    r.screenshots.append(path)
    arcs = run.entity_ids("arc")
    r.note(f"arcs in the sketch (probe, where to look): {arcs}")
    if not arcs:
        r.check(False, "no arc to look at (the probe lists none)")
        return
    arc = run.entity(arcs[0])
    cov = samples_blue(shot, origin, arc.get("samples"))
    r.check(cov >= 0.85, f"the arc is drawn ({cov:.2f} of the points along it are sketch blue)")
    joint = min((tuple(arc["points"]["start"]), tuple(arc["points"]["end"])), key=lambda p: math.dist(p, end))
    r.note(f"the arc's end at the joint {joint}, the line's end {end} (probe positions)")
    d = (end[0] - a[0], end[1] - a[1])
    n = math.hypot(*d) or 1.0
    ahead = (round(end[0] + 5 * d[0] / n), round(end[1] + 5 * d[1] / n))
    r.check(blue_near(shot, origin, ahead, 1), f"the arc's first pixels continue the line's direction (sketch blue 5 px past the joint along the line, at {ahead})")
    tangents = run.badges_of("tangent")
    ok, counts = badge_drawn(shot, origin, [rect for rects in tangents.values() for rect in rects])
    r.check(len(tangents) == 1 and ok, f"a tangent badge is drawn (badge-grey pixels {counts} in its rectangles)")
    run.step1 = {"line": line, "arc": arcs[0], "line_start": a}
    confirm_rows(run.results, 1)


def step_2(run: SketchRun) -> None:
    r = run.begin("2", "L: hover the arc's end (and with Ctrl); click it, move along the arc, click; Shift over a line's middle, click; hover two lines' crossing (and with Ctrl)", STEP_TEXT[2])
    info = getattr(run, "step1", None)
    if not info or info["arc"] not in run.entities():  # step 1 did not run: draw its line and tangent arc without verdicts
        run.clear_to(run.base_undo)
        a, b = draw_line(run, [(-75.0, -22.0), (-40.0, -10.0)])
        line = lines_between(run, a, b)
        tmp = Result("", "", "")
        run.pick_dropdown(tmp, "sketch.arc", "sketch.arc.tangent", "Tangent Arc", "step_02_setup_dropdown")
        run.click_at((b[0] + 2, b[1] + 1))
        run.click_mm(-24.0, 2.0)
        press("esc")
        info = {"line": line, "arc": run.entity_ids("arc")[0], "line_start": a}
    arc = run.entity(info["arc"])
    line = run.entity(info["line"])
    joint = tuple(line["points"]["end"])
    arc_end = max((tuple(arc["points"]["start"]), tuple(arc["points"]["end"])), key=lambda p: math.dist(p, joint))
    near = (arc_end[0] + 3, arc_end[1] - 2)
    press("l")
    run.wait_tool("line")
    pyautogui.moveTo(near[0] + 20, near[1] + 20, duration=0.2)
    pyautogui.moveTo(*near, duration=0.2)
    shot0, origin0, path0 = run.shot("step_02_endpoint_marker", settle=0.5)
    r.screenshots.append(path0)
    marker = count_near(shot0, origin0, arc_end, 7)
    glyph = (run.sketch() or {}).get("glyph")
    glyph_px = count_in(shot0, origin0, glyph, is_inference)
    r.check(marker >= 8, f"the endpoint marker at the arc's end ({marker} blue-cyan pixels within 7 px)")
    r.check(glyph_px >= 6, f"the coincident glyph beside the cursor ({glyph_px} blue-cyan pixels in its box)")
    pyautogui.keyDown("ctrl")
    try:
        pyautogui.moveTo(near[0] + 1, near[1], duration=0.15)
        pyautogui.moveTo(*near, duration=0.15)
        shot1, origin1, path1 = run.shot("step_02_endpoint_ctrl", settle=0.5)
    finally:
        pyautogui.keyUp("ctrl")
    r.screenshots.append(path1)
    marker_ctrl = count_near(shot1, origin1, arc_end, 7)
    glyph_ctrl = count_in(shot1, origin1, glyph, is_inference)
    r.check(marker_ctrl <= 2 and glyph_ctrl <= 2, f"with Ctrl held: no marker and no glyph ({marker_ctrl} and {glyph_ctrl} blue-cyan pixels)")
    pyautogui.moveTo(near[0] + 1, near[1] + 1, duration=0.15)
    pyautogui.moveTo(*near, duration=0.15)
    time.sleep(0.3)
    before = set(run.entity_ids("line"))
    run.click_at(near)
    # along the arc's direction at its end: perpendicular to the radius, away from the arc
    c = arc["points"]["center"]
    rx, ry = arc_end[0] - c[0], arc_end[1] - c[1]
    t1 = (-ry, rx)
    m = arc["points"]["mid"]
    if (m[0] - arc_end[0]) * t1[0] + (m[1] - arc_end[1]) * t1[1] > 0:
        t1 = (ry, -rx)
    n = math.hypot(*t1) or 1.0
    reach = 25.0 * run.px_per_mm()
    target = (round(arc_end[0] + t1[0] / n * reach + 2), round(arc_end[1] + t1[1] / n * reach + 2))
    pyautogui.moveTo(*target, duration=0.3)
    time.sleep(0.2)
    pyautogui.moveTo(target[0] + 1, target[1], duration=0.1)
    shot2, origin2, path2 = run.shot("step_02_tangent_glyph", settle=0.5)
    r.screenshots.append(path2)
    glyph2 = (run.sketch() or {}).get("glyph")
    tangent_glyph = count_in(shot2, origin2, glyph2, is_inference)
    r.check(glyph2 is not None and tangent_glyph >= 6, f"moving along the arc's direction: a glyph beside the cursor ({tangent_glyph} blue-cyan pixels; the tangent pictogram, see the screenshot)")
    run.click_at((target[0] + 1, target[1]))
    press("esc")
    run.park()
    shot3, origin3, path3 = run.shot("step_02_tangent_line", settle=0.6)
    r.screenshots.append(path3)
    new = [eid for eid in run.entity_ids("line") if eid not in before]
    if new:
        s = tuple(run.entity(new[0])["points"]["start"])
        r.note(f"the new line starts at {s}, the arc's end is at {arc_end} (probe positions)")
        e = tuple(run.entity(new[0])["points"]["end"])
        r.check(coverage(shot3, origin3, s, e) >= 0.9, "the line is drawn from the arc's end")
    else:
        r.check(False, "no new line was made")
    tangents = {cid: refs for cid, refs in run.constraints("tangent").items() if new and new[0] in refs and info["arc"] in refs}
    rects = [rect for cid in tangents for rect in run.badge_rects().get(cid, [])]
    ok, counts = badge_drawn(shot3, origin3, rects)
    r.check(bool(tangents) and ok, f"a tangent badge between the arc and the new line is drawn (badge-grey pixels {counts})")
    if not tangents:  # supplementary, for the report: the same move inside one Line chain (the press-drag tangent arc of chunk 1)
        press("l")
        run.wait_tool("line")
        q0 = run.click_mm(35.0, -40.0)
        q1 = run.click_mm(60.0, -32.0)
        arcs_before = set(run.entity_ids("arc"))
        run.drag(q1, run.at(70.0, -20.0), steps=6)
        time.sleep(0.4)
        chain_arc = [eid for eid in run.entity_ids("arc") if eid not in arcs_before]
        if chain_arc:
            ca = run.entity(chain_arc[0])
            cc = ca["points"]["center"]
            tip = max((tuple(ca["points"]["start"]), tuple(ca["points"]["end"])), key=lambda p: math.dist(p, q1))
            tx, ty = -(tip[1] - cc[1]), tip[0] - cc[0]
            if (ca["points"]["mid"][0] - tip[0]) * tx + (ca["points"]["mid"][1] - tip[1]) * ty > 0:
                tx, ty = -tx, -ty
            nn = math.hypot(tx, ty) or 1.0
            aim = (round(tip[0] + tx / nn * reach + 2), round(tip[1] + ty / nn * reach + 2))
            pyautogui.moveTo(*aim, duration=0.3)
            pyautogui.moveTo(aim[0] + 1, aim[1], duration=0.1)
            shot_c, origin_c, path_c = run.shot("step_02_chain_supplement", settle=0.5)
            r.screenshots.append(path_c)
            glyph_c = (run.sketch() or {}).get("glyph")
            r.note(f"supplementary (not this step's expectation): inside one Line chain, after the press-drag tangent arc, the same move along the arc shows a glyph with {count_in(shot_c, origin_c, glyph_c, is_inference)} blue-cyan pixels (screenshot step_02_chain_supplement)")
        press("esc")
        _ = q0
    # Shift over a line's middle
    ls, le = tuple(line["points"]["start"]), tuple(line["points"]["end"])
    quarter = (round(ls[0] + (le[0] - ls[0]) * 0.25), round(ls[1] + (le[1] - ls[1]) * 0.25) + 2)
    middle = mid(ls, le)
    press("l")
    run.wait_tool("line")
    pyautogui.moveTo(quarter[0], quarter[1] + 15, duration=0.15)
    pyautogui.keyDown("shift")
    try:
        pyautogui.moveTo(*quarter, duration=0.2)
        pyautogui.moveTo(quarter[0] + 1, quarter[1], duration=0.1)
        shot4, origin4, path4 = run.shot("step_02_midpoint_marker", settle=0.5)
        marker_mid = count_near(shot4, origin4, middle, 7)
        glyph4 = (run.sketch() or {}).get("glyph")
        glyph_mid = count_in(shot4, origin4, glyph4, is_inference)
        before = set(run.entity_ids("line"))
        pyautogui.click()
        time.sleep(0.3)
    finally:
        pyautogui.keyUp("shift")
    r.screenshots.append(path4)
    r.check(marker_mid >= 8, f"Shift over the line: the midpoint marker on its middle {middle}, away from the cursor at {quarter} ({marker_mid} blue-cyan pixels within 7 px)")
    r.check(glyph_mid >= 6, f"the midpoint glyph beside the cursor ({glyph_mid} blue-cyan pixels)")
    run.click_mm(-50.0, 25.0)
    press("esc")
    run.park()
    shot5, origin5, path5 = run.shot("step_02_midpoint_badge", settle=0.6)
    r.screenshots.append(path5)
    new = [eid for eid in run.entity_ids("line") if eid not in before]
    mids = {cid: refs for cid, refs in run.constraints("midpoint").items() if new and any(ref.startswith(new[0]) for ref in refs)}
    rects = [rect for cid in mids for rect in run.badge_rects().get(cid, [])]
    ok, counts = badge_drawn(shot5, origin5, rects)
    r.check(bool(mids) and ok, f"the click wrote a midpoint with its badge drawn (badge-grey pixels {counts})")
    if new:
        s = tuple(run.entity(new[0])["points"]["start"])
        r.note(f"the new line starts at {s}, the middle is at {middle} (probe positions)")
        r.check(coverage(shot5, origin5, middle, tuple(run.entity(new[0])["points"]["end"])) >= 0.9, "the new line is drawn from the line's middle")
    # the intersection marker: a line crossing the first line well away from its middle and ends
    p = (ls[0] + (le[0] - ls[0]) * 0.75, ls[1] + (le[1] - ls[1]) * 0.75)
    ppm = run.px_per_mm()
    cross_a = (round(p[0] - 8 * ppm), round(p[1] - 14 * ppm))
    cross_b = (round(p[0] + 6 * ppm), round(p[1] + 10 * ppm))
    press("l")
    run.wait_tool("line")
    run.click_at(cross_a)
    run.click_at(cross_b)
    press("esc")
    press("l")
    run.wait_tool("line")
    crossing = (round(p[0]), round(p[1]))
    hover = (crossing[0] + 2, crossing[1] + 3)
    pyautogui.moveTo(hover[0] + 15, hover[1] + 15, duration=0.15)
    pyautogui.moveTo(*hover, duration=0.2)
    shot6, origin6, path6 = run.shot("step_02_intersection_marker", settle=0.5)
    r.screenshots.append(path6)
    marker_x = count_near(shot6, origin6, crossing, 7)
    r.check(marker_x >= 8, f"the intersection marker on the crossing {crossing} ({marker_x} blue-cyan pixels within 7 px)")
    pyautogui.keyDown("ctrl")
    try:
        pyautogui.moveTo(hover[0] + 1, hover[1], duration=0.15)
        pyautogui.moveTo(*hover, duration=0.15)
        shot7, origin7, path7 = run.shot("step_02_intersection_ctrl", settle=0.5)
    finally:
        pyautogui.keyUp("ctrl")
    r.screenshots.append(path7)
    marker_xc = count_near(shot7, origin7, crossing, 7)
    r.check(marker_xc <= 2, f"with Ctrl held: no intersection marker ({marker_xc} blue-cyan pixels)")
    press("esc")
    confirm_rows(run.results, 2)


def step_3(run: SketchRun) -> None:
    r = run.begin("3", "L: dwell on an endpoint, start elsewhere, move level, click; dwell on a line, start, move near-parallel, click", STEP_TEXT[3])
    run.clear_to(run.base_undo)
    a, b = draw_line(run, [(-80.0, 22.0), (-50.0, 32.0)])
    press("l")
    run.wait_tool("line")
    pyautogui.moveTo(b[0] + 25, b[1] + 25, duration=0.2)
    pyautogui.moveTo(b[0] + 2, b[1] + 1, duration=0.2)
    time.sleep(0.75)  # the 400 ms dwell, with room
    start = run.at(-30.0, -15.0)
    pyautogui.moveTo(*start, duration=0.3)
    run.click_at(start)
    level = (run.at(10.0, 32.0)[0], b[1] + 3)
    pyautogui.moveTo(level[0], level[1] + 20, duration=0.2)
    pyautogui.moveTo(*level, duration=0.2)
    shot0, origin0, path0 = run.shot("step_03_tracking", settle=0.5)
    r.screenshots.append(path0)
    track_nb = coverage(shot0, origin0, (b[0] + 10, b[1]), (level[0] - 10, b[1]), samples=16, predicate=is_inference)
    gaps, on = dash_gaps(shot0, origin0, (b[0] + 10, b[1]), (level[0] - 10, b[1]), predicate=is_inference)
    glyph = (run.sketch() or {}).get("glyph")
    glyph_px = count_in(shot0, origin0, glyph, is_inference)
    r.check(track_nb >= 0.3, f"a tracking line runs level from the rested endpoint to the cursor (blue-cyan along it: {track_nb:.2f} of 16 samples)")
    r.check(gaps >= 5 and on >= 0.5, f"the tracking line is dashed ({gaps:.1f} gaps per 100 px, {on:.2f} of its length drawn)")
    r.check(glyph_px >= 6, f"the horizontal glyph beside the cursor ({glyph_px} blue-cyan pixels)")
    before = set(run.entity_ids("line"))
    run.click_at(level)
    press("esc")
    run.park()
    shot1, origin1, path1 = run.shot("step_03_horizontal_badge", settle=0.6)
    r.screenshots.append(path1)
    new = [eid for eid in run.entity_ids("line") if eid not in before]
    if new:
        e = tuple(run.entity(new[0])["points"]["end"])
        r.check(blue_near(shot1, origin1, (e[0], b[1]), 4) and coverage(shot1, origin1, start, (e[0], b[1])) >= 0.9, f"the new line ends on the rested endpoint's row y = {b[1]} (sketch blue there, drawn from its start)")
    horizontals = {cid: refs for cid, refs in run.constraints("horizontal").items() if new and any(ref.startswith(new[0]) for ref in refs)}
    rects = [rect for cid in horizontals for rect in run.badge_rects().get(cid, [])]
    ok, counts = badge_drawn(shot1, origin1, rects)
    r.check(bool(horizontals) and ok, f"a horizontal badge is drawn for the level point ({counts} badge-grey pixels; refs {list(horizontals.values())})")
    # parallel: rest on a line's body, start a line, move near-parallel
    c, d = draw_line(run, [(-85.0, -40.0), (-55.0, -25.0)])
    press("l")
    run.wait_tool("line")
    body = (round(c[0] + (d[0] - c[0]) * 0.3), round(c[1] + (d[1] - c[1]) * 0.3) + 2)
    pyautogui.moveTo(body[0], body[1] + 25, duration=0.2)
    pyautogui.moveTo(*body, duration=0.2)
    time.sleep(0.75)
    start2 = run.at(5.0, -5.0)
    pyautogui.moveTo(*start2, duration=0.3)
    run.click_at(start2)
    ux, uy = d[0] - c[0], d[1] - c[1]
    n = math.hypot(ux, uy) or 1.0
    reach = 30.0 * run.px_per_mm()
    aim = (round(start2[0] + ux / n * reach + 1), round(start2[1] + uy / n * reach - 2))
    pyautogui.moveTo(aim[0], aim[1] + 12, duration=0.2)
    pyautogui.moveTo(*aim, duration=0.2)
    shot2, origin2, path2 = run.shot("step_03_parallel_glyph", settle=0.5)
    r.screenshots.append(path2)
    glyph2 = (run.sketch() or {}).get("glyph")
    glyph2_px = count_in(shot2, origin2, glyph2, is_inference)
    r.check(glyph2 is not None and glyph2_px >= 6, f"the parallel glyph beside the cursor ({glyph2_px} blue-cyan pixels)")
    before = set(run.entity_ids("line"))
    run.click_at(aim)
    press("esc")
    run.park()
    shot3, origin3, path3 = run.shot("step_03_parallel_badge", settle=0.6)
    r.screenshots.append(path3)
    new = [eid for eid in run.entity_ids("line") if eid not in before]
    parallels = {cid: refs for cid, refs in run.constraints("parallel").items() if new and new[0] in refs}
    rects = [rect for cid in parallels for rect in run.badge_rects().get(cid, [])]
    ok, counts = badge_drawn(shot3, origin3, rects)
    r.check(bool(parallels) and ok, f"a parallel badge pair is drawn ({counts} badge-grey pixels)")
    if new:
        s, e = run.entity(new[0])["points"]["start"], run.entity(new[0])["points"]["end"]
        length = math.dist(s, e)
        along = (round(start2[0] + ux / n * length), round(start2[1] + uy / n * length))
        r.check(coverage(shot3, origin3, start2, along) >= 0.9, f"the new line is drawn from its start along the rested line's direction (sketch blue from {start2} to {along})")
    confirm_rows(run.results, 3)


def walk(run: SketchRun, centre_mm, radius_mm: float, a_from: float, a_to: float, steps: int = 12) -> None:
    """Move the pointer round a centre from one angle to another (degrees), as a hand would."""
    for i in range(1, steps + 1):
        a = math.radians(a_from + (a_to - a_from) * i / steps)
        pyautogui.moveTo(*run.at(centre_mm[0] + radius_mm * math.cos(a), centre_mm[1] + radius_mm * math.sin(a)), duration=0.04)
    time.sleep(0.3)


def on_circle(run: SketchRun, centre_mm, radius_mm: float, degrees: float) -> tuple[int, int]:
    return run.at(centre_mm[0] + radius_mm * math.cos(math.radians(degrees)), centre_mm[1] + radius_mm * math.sin(math.radians(degrees)))


def arc_px(run: SketchRun, eid: str) -> tuple[tuple[int, int], float]:
    info = run.entity(eid)
    c = tuple(info["points"]["center"])
    return c, math.dist(c, info["points"]["start"])


def sweep_on_screen(run: SketchRun, shot, origin, eid: str, degrees: float) -> tuple[float, float]:
    """Pixels along an arc of ``degrees`` counter-clockwise (in the sketch) from the arc's start, and
    past it: (fraction drawn inside the sweep, fraction drawn from 15 to 40 degrees past its end). The
    centre and start come from the probe (where to look); drawn or not comes from the pixels."""
    (cx, cy), radius = arc_px(run, eid)
    s = run.entity(eid)["points"]["start"]
    a0 = math.atan2(-(s[1] - cy), s[0] - cx)

    def at(deg: float) -> tuple[int, int]:
        a = a0 + math.radians(deg)
        return (round(cx + radius * math.cos(a)), round(cy - radius * math.sin(a)))

    inside = [at(degrees * k / 10) for k in range(1, 10)]
    past = [at(degrees + d) for d in (15, 20, 25, 30, 35, 40)]
    return samples_blue(shot, origin, inside, 2), samples_blue(shot, origin, past, 1)


def wait_sweep(run: SketchRun, degrees: float, timeout: float = 1.5) -> tuple[str, float]:
    """Wait until the Angle box reads within 3 degrees of ``degrees`` (the app has taken the pointer's last
    move), at most ``timeout`` seconds: the box's text and the seconds waited (a timing aid, never a verdict)."""
    start = time.time()
    text = ""
    while time.time() - start < timeout:
        text = (run.value_box("tool:angle") or {}).get("text", "")
        if near_degrees(text, degrees):
            break
        time.sleep(0.02)
    return text, time.time() - start


def near_degrees(text: str, degrees: float, within: float = 3.0) -> bool:
    match = re.search(r"-?\d+(?:\.\d+)?", text or "")
    return match is not None and abs(float(match.group()) - degrees) <= within


def clear_of_boxes(run: SketchRun, point, margin: int = 4) -> bool:
    """The screen point lies outside every open value box, its caption and its padlock (with a margin): their
    text and edges can read as sketch blue."""
    for box in run.value_boxes():
        for rect in (box.get("rect"), box.get("caption"), box.get("padlock")):
            if rect and rect[0] - margin <= point[0] <= rect[0] + rect[2] + margin and rect[1] - margin <= point[1] <= rect[1] + rect[3] + margin:
                return False
    return True


def step_4(run: SketchRun) -> None:
    r = run.begin("4", "3-Point Arc both bulges; Center Point Arc both sweeps and a typed 90; Change Parameters: deg, 60 deg", STEP_TEXT[4])
    run.clear_to(run.base_undo)
    # 3-Point Arc: the Arc button itself
    run.click_toolbar_button("sketch.arc")
    run.wait_tool("arc.3point")
    r.note(f"the Arc button started '{run.tool()}' (probe, a note)")
    run.click_mm(-85.0, 12.0)
    run.click_mm(-55.0, 12.0)
    above, below = run.at(-70.0, 22.0), run.at(-70.0, 2.0)
    pyautogui.moveTo(*above, duration=0.3)
    shot0, origin0, path0 = run.shot("step_04_bulge_up", settle=0.5)
    r.screenshots.append(path0)
    pyautogui.moveTo(*below, duration=0.3)
    shot1, origin1, path1 = run.shot("step_04_bulge_down", settle=0.5)
    r.screenshots.append(path1)
    up_then, down_then = blue_near(shot0, origin0, above, 2), blue_near(shot0, origin0, below, 2)
    up_now, down_now = blue_near(shot1, origin1, above, 2), blue_near(shot1, origin1, below, 2)
    side_up = blue_near(shot0, origin0, run.at(-81.0, 18.0), 3)
    side_down = blue_near(shot1, origin1, run.at(-81.0, 6.0), 3)
    r.check(up_then and side_up and not down_then, f"cursor above the chord: the rubber band bulges up through it (apex {up_then}, flank {side_up}, nothing below {not down_then})")
    r.check(down_now and side_down and not up_now, f"cursor below: it bulges down (apex {down_now}, flank {side_down}, nothing above {not up_now})")
    run.click_at(below)
    press("esc")
    run.park()
    shot2, origin2, path2 = run.shot("step_04_three_point_arc", settle=0.5)
    r.screenshots.append(path2)
    r.check(blue_near(shot2, origin2, below, 2) and not blue_near(shot2, origin2, above, 2) and blue_near(shot2, origin2, run.at(-81.0, 6.0), 3), "the placed arc passes the third click and bulges down")
    pause_centre, pause_r = (50.0, -25.0), 13.0
    draw_line(run, [(pause_centre[0] + pause_r, pause_centre[1]), (pause_centre[0] + pause_r, pause_centre[1] + 20.0)])  # for the pause check: its start is an arc's first point
    # Center Point Arc: the sweep follows the cursor both ways
    if not run.pick_dropdown(r, "sketch.arc", "sketch.arc.center", "Center Point Arc", "step_04_dropdown_center"):
        return
    c1, rad = (-30.0, 15.0), 13.0
    run.click_mm(*c1)
    run.click_at(on_circle(run, c1, rad, 0))
    walk(run, c1, rad, 0, 120)
    shot3, origin3, path3 = run.shot("step_04_sweep_ccw", settle=0.4)
    r.screenshots.append(path3)
    ccw = blue_near(shot3, origin3, on_circle(run, c1, rad, 60), 2) and not blue_near(shot3, origin3, on_circle(run, c1, rad, -60), 2)
    r.check(ccw, "moved counter-clockwise: the sweep runs counter-clockwise (blue at 60 degrees, none at -60)")
    run.click_at(on_circle(run, c1, rad, 120))
    c2 = (15.0, 15.0)
    run.click_mm(*c2)
    run.click_at(on_circle(run, c2, rad, 0))
    walk(run, c2, rad, 0, -90)
    shot4, origin4, path4 = run.shot("step_04_sweep_cw", settle=0.4)
    r.screenshots.append(path4)
    cw = blue_near(shot4, origin4, on_circle(run, c2, rad, -45), 2) and not blue_near(shot4, origin4, on_circle(run, c2, rad, 45), 2)
    r.check(cw, "moved clockwise: the sweep runs clockwise (blue at -45 degrees, none at 45)")
    run.click_at(on_circle(run, c2, rad, -90))
    # the preview holds through a pause (session 4e step 0(b)): the first point on a line's end starts the
    # dwell's 400 ms; the click and a quick sweep come inside them, so the dwell fires during the pause
    run.click_mm(*pause_centre)
    pyautogui.moveTo(*on_circle(run, pause_centre, pause_r, 0), duration=0.15)
    saved_pause, pyautogui.PAUSE = pyautogui.PAUSE, 0.0
    try:
        pyautogui.click()
        # 30 degree steps, up and left round the centre and on to 210 degrees: the Angle box sits below right of
        # the cursor, and a step down or right onto it would take the move from the canvas (the first rerun's 45
        # degree jump to 270 landed on it); any sweep past 180 shows the defect as a near-full circle
        for d in (30, 60, 90, 120, 150, 180, 210):
            time.sleep(0.02)
            pyautogui.moveTo(*on_circle(run, pause_centre, pause_r, d))
    finally:
        pyautogui.PAUSE = saved_pause
    # the app takes the quick moves a little after the pointer made them: session 4e's before-shot, taken at
    # once, showed 149.93 in the Angle box (a false pass, its "blue at 180" the box's caption): wait until the
    # box reads the last move's sweep, then a short settle for the frame, and judge only samples clear of the box
    reading, waited = wait_sweep(run, 210.0)
    r.note(f"the Angle box read '{reading}' {waited * 1000:.0f} ms after the last move (probe, when to shoot)")
    held = []
    for name in ("step_04_sweep_210", "step_04_sweep_210_paused"):
        shot_p, origin_p, path_p = run.shot(name, settle=0.1 if name.endswith("210") else 0.6)
        r.screenshots.append(path_p)
        box = run.value_box("tool:angle")
        shown = run.box_text(shot_p, origin_p, box, box["text"]) if box else ""
        r.check(box is not None and short_match(shown, box["text"]) and near_degrees(box["text"], 210.0),
                f"{name}: the Angle box on screen reads the sweep at the pointer, about 210 degrees (UI Automation '{shown}', the box holds '{(box or {}).get('text', '')}')")
        # 90 degrees, and 180 or the nearest 10 degrees to it clear of the box; 345 degrees: inside the
        # near-full circle the defect drew, above the Angle box (its blue text highlight covers the lower part)
        half = next((d for d in (180, 170, 190, 160, 200) if clear_of_boxes(run, on_circle(run, pause_centre, pause_r, d))), None)
        drawn = half is not None and all(blue_near(shot_p, origin_p, on_circle(run, pause_centre, pause_r, d), 2) for d in (90, half))
        empty = clear_of_boxes(run, on_circle(run, pause_centre, pause_r, 345)) and not blue_near(shot_p, origin_p, on_circle(run, pause_centre, pause_r, 345), 2)
        held.append((drawn, empty, half))
    r.check(held[0][0] and held[0][1], f"Center Point Arc from a line's end swept to 210 degrees: blue at 90 and {held[0][2]} degrees, none at 345, every sample clear of the Angle box ({held[0]})")
    r.check(held[1][0] and held[1][1], f"after a 600 ms pause with the pointer still, the preview still shows 210 degrees, not a near-full circle (blue at 90 and {held[1][2]} {held[1][0]}, none at 345 {held[1][1]})")
    run.click_at(on_circle(run, pause_centre, pause_r, 210))
    time.sleep(0.6)  # the probe lists the placed arc before the next part reads the arcs there are
    # typed 90
    c3, rad3 = (-60.0, -28.0), 12.0
    before = set(run.entity_ids("arc"))
    run.click_mm(*c3)
    run.click_at(on_circle(run, c3, rad3, 0))
    walk(run, c3, rad3, 0, 40, steps=6)
    box = run.wait_box("tool:angle")
    shot_box, origin_box, path_box = run.shot("step_04_angle_box", settle=0.3)
    r.screenshots.append(path_box)
    caption_check(run, r, shot_box, origin_box, box, "Angle")
    typed("90")
    press("enter")
    time.sleep(0.4)
    press("esc")
    run.park()
    shot5, origin5, path5 = run.shot("step_04_typed_90", settle=0.6)
    r.screenshots.append(path5)
    new = [eid for eid in run.entity_ids("arc") if eid not in before]
    r.note(f"the new arc (probe, where to look): {new}")
    if not new:
        r.check(False, "no new arc to look at")
        return
    arc = new[0]
    inside, past = sweep_on_screen(run, shot5, origin5, arc, 90)
    r.check(inside >= 0.85 and past <= 0.2, f"a 90 degree arc on screen: drawn through 90 degrees from its start ({inside:.2f} of 9 points) and not past them ({past:.2f} of 6 points 15 to 40 degrees on)")
    r.check(samples_blue(shot5, origin5, run.entity(arc).get("samples")) >= 0.85, "the arc is drawn along its whole sweep")
    dims = run.dimensions()
    sweep_dim = next(iter(d for d in dims), None)
    if sweep_dim:
        run.reads(r, shot5, origin5, sweep_dim, "90", "its dimension reads 90")
    else:
        r.check(False, "no dimension came with the typed 90")
        return
    # the Parameters table: deg, then 60 deg
    old_samples = [tuple(p) for p in run.entity(arc).get("samples") or []]
    run.click_toolbar_button("parameters.change")  # past the 1366 px window's scrolled Sketch row (T3D)
    panel = run.app.wait_for("parameters", True, timeout=4.0)
    if panel is None:
        r.check(False, "the Change Parameters table did not open")
        return
    key = f"model:{sweep_dim}"
    row = run.show_row(key)
    shot6, origin6, path6 = run.shot("step_04_parameters_deg", settle=0.6)
    r.screenshots.append(path6)
    if not row:
        r.check(False, f"no row {key} wholly on screen in the table ({list(((run.parameters() or {}).get('rows') or {}))})")
        return
    unit = run.cell_text(row["unit"])
    value = run.cell_text(row["value"])
    r.check(text_matches(unit, "deg", 0.6), f"the sweep's row reads deg in its Unit cell ('{unit}')")
    r.check(text_matches(value, "90 deg", 0.6), f"its Value reads 90 deg ('{value}')")
    cell = row["expression"]
    pyautogui.moveTo(cell[0] + cell[2] // 2, cell[1] + cell[3] // 2, duration=0.25)
    pyautogui.click(clicks=2, interval=0.12)
    time.sleep(0.4)
    pyautogui.hotkey("ctrl", "a")
    typed("60 deg")
    press("enter")
    time.sleep(0.8)
    row = run.show_row(key)
    shot8, origin8, path8 = run.shot("step_04_parameters_sixty", settle=0.5)
    r.screenshots.append(path8)
    if row:
        value = run.cell_text(row["value"])
        r.check(text_matches(value, "60 deg", 0.6), f"the row's Value reads 60 deg ('{value}')")
    close = (run.app.read().get("parameters") or {}).get("ok")  # OK closes the Parameters dialog, which stands over the arc (F10)
    if close:
        run.click_rect(close)
        run.app.wait_for("parameters", False, timeout=3.0)
    run.park()
    shot7, origin7, path7 = run.shot("step_04_sixty", settle=0.6)
    r.screenshots.append(path7)
    message = run.ocr_status(shot7, origin7)
    r.check(not text_matches(message, "needs a length", 0.7), f"no refusal in the status bar ('{message[:80]}')")
    inside, past = sweep_on_screen(run, shot7, origin7, arc, 60)
    r.check(inside >= 0.85 and past <= 0.2, f"the arc is 60 degrees on screen: drawn through 60 degrees from its start ({inside:.2f}) and not past them ({past:.2f})")
    new_samples = [tuple(p) for p in run.entity(arc).get("samples") or []]
    gone = [p for p in old_samples if min((math.dist(p, q) for q in new_samples), default=99) > 4]
    r.check(samples_blue(shot7, origin7, new_samples) >= 0.85 and gone and samples_blue(shot7, origin7, gone, radius=1) <= 0.15, f"the 60 degree arc is drawn and the part of the 90 degree arc beyond it is gone ({len(gone)} points checked)")
    run.reads(r, shot7, origin7, sweep_dim, "60", "the dimension reads 60")
    confirm_rows(run.results, 4)


def stray_badge_pixels(shot, origin, area, rects) -> int:
    """Badge-grey pixels in ``area`` outside the listed badge rectangles."""
    x, y, w, h = area
    rgb = shot.convert("RGB")
    n = 0
    for px in range(x, x + w):
        for py in range(y, y + h):
            if any(rx - 1 <= px <= rx + rw + 1 and ry - 1 <= py <= ry + rh + 1 for rx, ry, rw, rh in rects):
                continue
            qx, qy = px - origin[0], py - origin[1]
            if 0 <= qx < rgb.width and 0 <= qy < rgb.height and is_badge_grey(rgb.getpixel((qx, qy))):
                n += 1
    return n


def step_5(run: SketchRun) -> None:
    r = run.begin("5", "Center Rectangle: centre, corner; 3-Point Rectangle: three clicks", STEP_TEXT[5])
    run.clear_to(run.base_undo)
    if not run.pick_dropdown(r, "sketch.rectangle", "sketch.rectangle.center", "Center Rectangle", "step_05_dropdown_center"):
        return
    c = run.click_mm(-55.0, 12.0)
    k = run.at(-30.0, 30.0)
    pyautogui.moveTo(*k, duration=0.3)
    shot0, origin0, path0 = run.shot("step_05_center_rubber_band", settle=0.5)
    r.screenshots.append(path0)
    opp = (2 * c[0] - k[0], 2 * c[1] - k[1])
    corners = [k, (opp[0], k[1]), opp, (k[0], opp[1])]
    def clear_of_cursor(a, b, keep: float = 45.0):
        """The side less its last 45 px at the cursor (the value boxes stand there, below right of it)."""
        if a == k:
            a, b = b, a
        if b != k:
            return a, b
        n = math.dist(a, b) or 1.0
        return a, (round(b[0] + (a[0] - b[0]) * keep / n), round(b[1] + (a[1] - b[1]) * keep / n))

    diag_gaps = [dash_gaps(shot0, origin0, *clear_of_cursor(a, b))[0] for a, b in ((corners[0], corners[2]), (corners[1], corners[3]))]
    sides0 = [clear_of_cursor(a, b) for a, b in zip(corners, corners[1:] + corners[:1])]
    side_gaps = [dash_gaps(shot0, origin0, a, b)[0] for a, b in sides0]
    side_cov = [coverage(shot0, origin0, a, b) for a, b in sides0]
    r.check(all(g >= 5 for g in diag_gaps), f"the rubber band's diagonals are dashed ({[round(g, 1) for g in diag_gaps]} gaps per 100 px)")
    r.check(all(g == 0 for g in side_gaps) and min(side_cov) >= 0.9, f"its sides are solid ({[round(g, 1) for g in side_gaps]} gaps per 100 px, coverage {[round(v, 2) for v in side_cov]})")
    run.click_at(k)
    press("esc")
    run.park()
    shot1, origin1, path1 = run.shot("step_05_center_rectangle", settle=0.6)
    r.screenshots.append(path1)
    diagonals = [eid for eid, info in run.entities().items() if info.get("type") == "line" and info.get("linetype") == "construction"]
    points = [eid for eid, info in run.entities().items() if info.get("type") == "point"]
    r.note(f"construction diagonals {diagonals} and centre point {points} (probe, where to look)")
    for eid in diagonals:
        s, e = run.entity(eid)["points"]["start"], run.entity(eid)["points"]["end"]
        g, on = dash_gaps(shot1, origin1, s, e)
        r.check(g >= 5 and on >= 0.4, f"placed: diagonal {eid} is drawn dashed ({g:.1f} gaps per 100 px, {on:.2f} drawn)")
    if points:
        p = run.entity(points[0])["points"]["at"]
        r.check(count_near(shot1, origin1, c, 3, is_drawn) >= 4, f"the centre point is drawn at the centre click ({count_near(shot1, origin1, c, 3, is_drawn)} bright pixels at {c}; the probe puts it at {p})")
    sides = [eid for eid, info in run.entities().items() if info.get("type") == "line" and info.get("linetype") == "normal"]
    for eid in sides:
        s, e = run.entity(eid)["points"]["start"], run.entity(eid)["points"]["end"]
        r.check(dash_gaps(shot1, origin1, s, e)[0] == 0 and coverage(shot1, origin1, s, e) >= 0.9, f"side {eid} is solid")
    kinds = sorted(t for t in ((run.sketch() or {}).get("constraint_types") or {}).values() if t != "coincident")
    r.note(f"Center Rectangle constraints (probe, a note): {kinds}")
    r.note(f"no symmetric constraint among them (probe, a note for the U13 Confirm row): {'symmetric' not in kinds}")
    # 3-Point Rectangle
    before = set(run.entity_ids("line"))
    known = set(run.constraints())
    if not run.pick_dropdown(r, "sketch.rectangle", "sketch.rectangle.3point", "3-Point Rectangle", "step_05_dropdown_3point"):
        return
    p0 = run.click_mm(5.0, -32.0)
    p1 = run.click_mm(40.0, -20.0)
    p2 = run.click_mm(34.0, -2.0)
    press("esc")
    run.park()
    shot2, origin2, path2 = run.shot("step_05_three_point_rectangle", settle=0.6)
    r.screenshots.append(path2)
    new = [eid for eid in run.entity_ids("line") if eid not in before]
    r.note(f"the new sides (probe, where to look): {new}")
    r.check(len(new) == 4 or coverage(shot2, origin2, p0, p1) >= 0.85, "the first side runs between the first two clicks")
    for eid in new:
        s, e = run.entity(eid)["points"]["start"], run.entity(eid)["points"]["end"]
        r.check(coverage(shot2, origin2, s, e) >= 0.85, f"side {eid} drawn")
    r.check(coverage(shot2, origin2, p0, p1) >= 0.85 and abs(p0[1] - p1[1]) > 10, f"the rectangle turned with its first side: drawn from {p0} to {p1}, not level")
    added = {cid: t for cid, t in ((run.sketch() or {}).get("constraint_types") or {}).items() if cid not in known and t != "coincident"}
    r.note(f"3-Point Rectangle constraints besides coincidents (probe, a lookup): {sorted(added.values())}")
    r.note(f"constraint kinds (probe, which badges to crop): {sorted(added.values())}")
    r.check(len(added) >= 1, "the rectangle carries badges to look at")
    rects = [rect for cid in added for rect in run.badge_rects().get(cid, [])]
    ok, counts = badge_drawn(shot2, origin2, rects)
    r.check(ok, f"their badges are drawn ({counts} badge-grey pixels)")
    xs = [p[0] for eid in new for p in (run.entity(eid)["points"]["start"], run.entity(eid)["points"]["end"])]
    ys = [p[1] for eid in new for p in (run.entity(eid)["points"]["start"], run.entity(eid)["points"]["end"])]
    if xs:
        area = [min(xs) - 30, min(ys) - 30, max(xs) - min(xs) + 60, max(ys) - min(ys) + 60]
        stray = stray_badge_pixels(shot2, origin2, area, rects)
        r.check(stray <= 12, f"no other badge round the rectangle ({stray} badge-grey pixels outside those badges)")
    _ = (p0, p1, p2)
    confirm_rows(run.results, 5)


def line_distance(p, a, b) -> float:
    return abs((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) / (math.dist(a, b) or 1.0)


def step_6(run: SketchRun) -> None:
    r = run.begin("6", "2-Point Circle, 20; 3-Point Circle; 2-Tangent Circle on two lines, 8; 3-Tangent Circle in a triangle", STEP_TEXT[6])
    run.clear_to(run.base_undo)
    ppm = run.px_per_mm()
    if not run.pick_dropdown(r, "sketch.circle", "sketch.circle.2point", "2-Point Circle", "step_06_dropdown_2point"):
        return
    a = run.click_mm(-95.0, 10.0)
    pyautogui.moveTo(*run.at(-70.0, 14.0), duration=0.3)
    box = run.wait_box("tool:diameter")
    shot_box, origin_box, path_box = run.shot("step_06_diameter_box", settle=0.3)
    r.screenshots.append(path_box)
    caption_check(run, r, shot_box, origin_box, box, "Diameter")
    typed("20")
    run.click_mm(-70.0, 14.0)
    press("esc")
    run.park()
    shot0, origin0, path0 = run.shot("step_06_two_point", settle=0.6)
    r.screenshots.append(path0)
    circles = run.entity_ids("circle")
    if circles:
        c = run.entity(circles[0])["points"]
        radius = math.dist(c["center"], c["east"])
        cov = circle_coverage(shot0, origin0, c["center"], 10 * ppm, 2)
        r.check(cov >= 0.85, f"a circle of radius 10 mm ({10 * ppm:.1f} px) is drawn round its centre ({cov:.2f} of 48 points; the probe's radius {radius:.1f} px, a note)")
        r.check(blue_near(shot0, origin0, a, 2), "the first click lies on it (a diameter point)")
    dims = list(run.dimensions())
    if dims:
        run.reads(r, shot0, origin0, dims[0], "Ø20", "its dimension reads Ø20")
    else:
        r.check(False, "no dimension came with the typed 20")
    # 3-Point
    if not run.pick_dropdown(r, "sketch.circle", "sketch.circle.3point", "3-Point Circle", "step_06_dropdown_3point"):
        return
    centre, rad = (-50.0, -22.0), 12.0
    clicks = [run.at(centre[0] + rad * math.cos(t), centre[1] + rad * math.sin(t)) for t in (0.3, 2.0, 4.2)]
    for p in clicks:
        run.click_at(p)
    press("esc")
    run.park()
    shot1, origin1, path1 = run.shot("step_06_three_point", settle=0.6)
    r.screenshots.append(path1)
    new = [cid for cid in run.entity_ids("circle") if cid not in circles]
    if new:
        c = run.entity(new[0])["points"]
        radius = math.dist(c["center"], c["east"])
        r.check(circle_coverage(shot1, origin1, c["center"], radius, 2) >= 0.85, f"a circle is drawn ({radius:.1f} px radius)")
        r.check(all(blue_near(shot1, origin1, p, 2) for p in clicks), "it passes the three clicks (sketch blue at each)")
    else:
        r.check(False, "no 3-Point circle was made")
    # 2-Tangent
    l1a, l1b, l2b = draw_line(run, [(5.0, 35.0), (5.0, -8.0), (48.0, -8.0)])
    if not run.pick_dropdown(r, "sketch.circle", "sketch.circle.2tangent", "2-Tangent Circle", "step_06_dropdown_2tangent"):
        return
    known = set(run.entity_ids("circle"))
    run.click_mm(5.0, 20.0)
    run.click_mm(28.0, -8.0)
    pyautogui.moveTo(*run.at(18.0, 6.0), duration=0.3)
    box = run.wait_box("tool:radius")
    shot_box, origin_box, path_box = run.shot("step_06_radius_box", settle=0.3)
    r.screenshots.append(path_box)
    caption_check(run, r, shot_box, origin_box, box, "Radius")
    typed("8")
    run.click_mm(18.0, 6.0)
    press("esc")
    run.park()
    shot2, origin2, path2 = run.shot("step_06_two_tangent", settle=0.6)
    r.screenshots.append(path2)
    new = [cid for cid in run.entity_ids("circle") if cid not in known]
    if new:
        c = run.entity(new[0])["points"]
        radius = math.dist(c["center"], c["east"])
        cov = circle_coverage(shot2, origin2, c["center"], 8 * ppm, 2)
        r.check(cov >= 0.85, f"a circle of radius 8 mm ({8 * ppm:.1f} px) is drawn ({cov:.2f} of 48 points)")
        touch = [(round(c["center"][0] - 8 * ppm), c["center"][1]), (c["center"][0], round(c["center"][1] + 8 * ppm))]
        r.check(all(blue_near(shot2, origin2, t, 2) for t in touch) and abs(touch[0][0] - l1a[0]) <= 2 and abs(touch[1][1] - l1b[1]) <= 2, f"it touches both lines: its leftmost and lowest points {touch} lie on the vertical line x = {l1a[0]} and the horizontal line y = {l1b[1]}")
        r.note(f"centre to the lines {line_distance(c['center'], l1a, l1b):.1f} and {line_distance(c['center'], l1b, l2b):.1f} px, radius {radius:.1f} px (probe positions)")
        tangents = {cid: refs for cid, refs in run.constraints("tangent").items() if new[0] in refs}
        rects = [rect for cid in tangents for rect in run.badge_rects().get(cid, [])]
        ok, counts = badge_drawn(shot2, origin2, rects)
        r.check(len(tangents) == 2 and ok, f"two tangent badges are drawn ({len(tangents)} tangents; badge-grey pixels {counts})")
    else:
        r.check(False, "no 2-Tangent circle was made")
    # 3-Tangent in a triangle
    t0, t1, t2, _t3 = draw_line(run, [(50.0, -42.0), (92.0, -42.0), (50.0, -12.0), (50.0, -42.0)])
    if not run.pick_dropdown(r, "sketch.circle", "sketch.circle.3tangent", "3-Tangent Circle", "step_06_dropdown_3tangent"):
        return
    known = set(run.entity_ids("circle"))
    for p, q in ((t0, t1), (t1, t2), (t2, t0)):
        run.click_at(mid(p, q))
    press("esc")
    run.park()
    shot3, origin3, path3 = run.shot("step_06_three_tangent", settle=0.6)
    r.screenshots.append(path3)
    new = [cid for cid in run.entity_ids("circle") if cid not in known]
    if new:
        c = run.entity(new[0])["points"]
        radius = math.dist(c["center"], c["east"])
        dists = [line_distance(c["center"], p, q) for p, q in ((t0, t1), (t1, t2), (t2, t0))]
        r.note(f"centre to the three sides {[round(d, 1) for d in dists]} px, radius {radius:.1f} px (probe positions)")
        r.check(circle_coverage(shot3, origin3, c["center"], radius, 2) >= 0.85, "the incircle is drawn")
        feet = []
        for p, q in ((t0, t1), (t1, t2), (t2, t0)):
            dx, dy = q[0] - p[0], q[1] - p[1]
            t = ((c["center"][0] - p[0]) * dx + (c["center"][1] - p[1]) * dy) / (dx * dx + dy * dy or 1)
            feet.append((round(p[0] + t * dx), round(p[1] + t * dy)))
        on_circle_px = [abs(math.dist(f, c["center"]) - radius) <= 2 for f in feet]
        r.check(all(on_circle_px) and all(blue_near(shot3, origin3, f, 1) for f in feet), f"it touches the three sides: the foot of the centre on each side {feet} is a radius from it and drawn")
        tangents = {cid: refs for cid, refs in run.constraints("tangent").items() if new[0] in refs}
        r.note(f"tangent constraints on the circle (probe, a note): {len(tangents)}")
    else:
        r.check(False, "no 3-Tangent circle was made")
    confirm_rows(run.results, 6)


def step_7(run: SketchRun) -> None:
    r = run.begin("7", "Slot: two centres and a width point; D on an end arc, 5, Enter", STEP_TEXT[7])
    run.clear_to(run.base_undo)
    run.park()
    shot0, origin0 = run.app.screenshot()
    dof0, text0 = run.dof(shot0, origin0)
    run.click_toolbar_button("sketch.slot")
    run.wait_tool("slot.center_to_center")
    r.note(f"the Slot button started '{run.tool()}' (probe, a note)")
    run.click_mm(-45.0, 5.0)
    run.click_mm(-5.0, 9.0)
    run.click_mm(-25.0, 14.0)
    press("esc")
    run.park()
    shot1, origin1, path1 = run.shot("step_07_slot", settle=0.6)
    r.screenshots.append(path1)
    arcs = [eid for eid in run.entity_ids("arc") if run.entity(eid).get("linetype") == "normal"]
    sides = [eid for eid in run.entity_ids("line") if run.entity(eid).get("linetype") == "normal"]
    r.note(f"slot arcs {arcs} and sides {sides} (probe, where to look)")
    for eid in arcs:
        r.check(samples_blue(shot1, origin1, run.entity(eid).get("samples")) >= 0.85, f"arc {eid} drawn")
    for eid in sides:
        s, e = run.entity(eid)["points"]["start"], run.entity(eid)["points"]["end"]
        r.check(coverage(shot1, origin1, s, e) >= 0.85, f"side {eid} drawn")
    dof1, text1 = run.dof(shot1, origin1)
    r.check(dof0 is not None and dof1 is not None and dof1 - dof0 == 5, f"the label's degrees of freedom rose by 5 ('{text0}' to '{text1}')")
    if not arcs:
        return
    before = [arc_px(run, eid) for eid in arcs]
    m = run.entity(arcs[0])["points"]["mid"]
    press("d")
    run.wait_tool("dimension")
    run.click_at(m)
    c = run.entity(arcs[0])["points"]["center"]
    out = (m[0] - c[0], m[1] - c[1])
    n = math.hypot(*out) or 1.0
    place = (round(m[0] + out[0] / n * 45), round(m[1] + out[1] / n * 45))
    pyautogui.moveTo(*place, duration=0.3)
    run.click_at(place)
    box = run.wait_box("dimension:")
    shot_box, origin_box, path_box = run.shot("step_07_value_box", settle=0.3)
    r.screenshots.append(path_box)
    r.check(box is not None and fraction_near(crop(shot_box, origin_box, box["rect"]).convert("RGB"), CANVAS_BG, 10) < 0.5, "a value box is drawn over the arc's new dimension")
    said = run.status_text(shot_box, origin_box)
    r.check("Pick a line, point, circle or arc to dimension" in said, f"the dimension placed, the tool says its first prompt ('{said[:120]}')")
    typed("5")
    press("enter")
    time.sleep(0.6)
    press("esc")
    run.park()
    shot2, origin2, path2 = run.shot("step_07_radius_five", settle=0.6)
    r.screenshots.append(path2)
    ppm = run.px_per_mm()
    after = [arc_px(run, eid) for eid in arcs]
    for eid, (cb, rb), (ca, ra) in zip(arcs, before, after):
        m2 = run.entity(eid)["points"]["mid"]
        dirx, diry = (m2[0] - ca[0]), (m2[1] - ca[1])
        nn = math.hypot(dirx, diry) or 1.0
        old = (round(ca[0] + dirx / nn * rb), round(ca[1] + diry / nn * rb))
        r.check(abs(rb - 5 * ppm) < 3 or not blue_near(shot2, origin2, old, 1), f"arc {eid} is no longer drawn at its old {rb / ppm:.1f} mm from its centre")
        r.note(f"arc {eid}: the probe's radius {ra:.1f} px against {5 * ppm:.1f} px for 5 mm")
        r.check(samples_blue(shot2, origin2, run.entity(eid).get("samples")) >= 0.85, f"arc {eid} is drawn at its new radius")
    dims = list(run.dimensions())
    if dims:
        run.reads(r, shot2, origin2, dims[-1], "R5", "the dimension reads R5")
    dof2, text2 = run.dof(shot2, origin2)
    r.check(dof2 is not None and dof1 is not None and dof2 == dof1 - 1, f"one degree of freedom fewer ('{text2}')")


def step_8(run: SketchRun) -> None:
    r = run.begin("8", "Polygon: centre, Tab, 6, click; click the polygon badge, Delete", STEP_TEXT[8])
    run.clear_to(run.base_undo)
    run.park()
    shot0, origin0 = run.app.screenshot()
    dof0, text0 = run.dof(shot0, origin0)
    run.click_toolbar_button("sketch.polygon")
    run.wait_tool("polygon.circumscribed")
    r.note(f"the Polygon button started '{run.tool()}' (probe, a note)")
    run.click_mm(-35.0, 6.0)
    pyautogui.moveTo(*run.at(-15.0, 6.0), duration=0.3)
    sides_box = run.wait_box("tool:sides")
    shot_sides, origin_sides = run.app.screenshot()
    first_reading = run.box_text(shot_sides, origin_sides, sides_box, "6") if sides_box else ""
    r.check(sides_box is not None and short_match(first_reading, "6"), f"a Sides box starts at 6 (departure 20; '{first_reading}')")
    press("tab")
    typed("6")
    pyautogui.moveTo(*run.at(-15.0, 8.0), duration=0.3)
    shot1, origin1, path1 = run.shot("step_08_sides_typed", settle=0.4)
    r.screenshots.append(path1)
    box = run.value_box("tool:sides")
    if box:
        reading = run.box_text(shot1, origin1, box, "6")
        r.check(short_match(reading, "6"), f"the Sides box shows 6 ('{reading}')")
    run.click_mm(-15.0, 8.0)
    press("esc")
    run.park()
    shot2, origin2, path2 = run.shot("step_08_hexagon", settle=0.6)
    r.screenshots.append(path2)
    lines = [eid for eid in run.entity_ids("line") if run.entity(eid).get("linetype") == "normal"]
    r.note(f"the sides (probe, where to look): {lines}")
    for eid in lines:
        s, e = run.entity(eid)["points"]["start"], run.entity(eid)["points"]["end"]
        r.check(coverage(shot2, origin2, s, e) >= 0.85, f"side {eid} drawn")
    composite = run.badges_of("polygon")
    rects = [rect for rs in composite.values() for rect in rs]
    ok, counts = badge_drawn(shot2, origin2, rects, 8)
    xs = [p[0] for eid in lines for p in (run.entity(eid)["points"]["start"], run.entity(eid)["points"]["end"])]
    ys = [p[1] for eid in lines for p in (run.entity(eid)["points"]["start"], run.entity(eid)["points"]["end"])]
    stray = stray_badge_pixels(shot2, origin2, [min(xs) - 30, min(ys) - 30, max(xs) - min(xs) + 60, max(ys) - min(ys) + 60], rects) if xs else 99
    r.check(len(rects) == 1 and ok and stray <= 12, f"one polygon badge is drawn and no other badge round the hexagon (badge-grey pixels {counts} in it, {stray} outside it)")
    dof1, text1 = run.dof(shot2, origin2)
    r.check(dof0 is not None and dof1 is not None and dof1 - dof0 == 4, f"the hexagon adds 4 degrees of freedom (centre free; '{text0}' to '{text1}')")
    if not rects:
        return
    badge = rects[0]
    run.click_rect(badge)
    time.sleep(0.3)
    shot3, origin3, path3 = run.shot("step_08_badge_selected", settle=0.4)
    r.screenshots.append(path3)
    press("delete")
    time.sleep(0.5)
    run.park()
    shot4, origin4, path4 = run.shot("step_08_badge_deleted", settle=0.6)
    r.screenshots.append(path4)
    left = count_in(shot4, origin4, badge, is_badge_grey)
    r.check(left <= 4, f"the polygon badge is gone ({left} badge-grey pixels where it was)")
    lines_after = [eid for eid in run.entity_ids("line") if run.entity(eid).get("linetype") == "normal"]
    r.check(len(lines_after) == 6 and all(coverage(shot4, origin4, run.entity(eid)["points"]["start"], run.entity(eid)["points"]["end"]) >= 0.85 for eid in lines_after), "the six lines stay on screen")
    dof2, text2 = run.dof(shot4, origin4)
    r.check(dof2 is not None and dof1 is not None and dof2 == dof0 + 6 * 2 + 2, f"the lines are free: the degrees of freedom rise ('{text1}' to '{text2}'; six chained lines and the centre point give {dof0 + 14 if dof0 is not None else '?'})")
    confirm_rows(run.results, 8)


def step_9(run: SketchRun) -> None:
    r = run.begin("9", "Ellipse: centre, 30, Tab, 30, click, 15, Enter", STEP_TEXT[9])
    run.clear_to(run.base_undo)
    run.click_toolbar_button("sketch.ellipse")
    run.wait_tool("ellipse")
    r.note(f"probe tool '{run.tool()}' (a note)")
    centre = (-30.0, -5.0)
    run.click_mm(*centre)
    pyautogui.moveTo(*run.at(-10.0, 5.0), duration=0.3)
    major_box = run.wait_box("tool:major")
    shot_box, origin_box, path_box = run.shot("step_09_major_box", settle=0.3)
    r.screenshots.append(path_box)
    caption_check(run, r, shot_box, origin_box, major_box, "Major")
    caption_check(run, r, shot_box, origin_box, run.value_box("tool:angle"), "Angle")
    typed("30")
    press("tab")
    typed("30")
    run.click_mm(-8.0, 10.0)
    minor_box = run.wait_box("tool:minor")
    shot_box, origin_box, path_box = run.shot("step_09_minor_box", settle=0.3)
    r.screenshots.append(path_box)
    caption_check(run, r, shot_box, origin_box, minor_box, "Minor")
    typed("15")
    press("enter")
    time.sleep(0.5)
    shot0, origin0, path0 = run.shot("step_09_after_enter", settle=0.4)
    r.screenshots.append(path0)
    r.check(run.button_highlighted(shot0, origin0, "sketch.ellipse"), "the tool runs on for the next ellipse (5.6; the Ellipse button still highlighted)")
    press("esc")
    run.park()
    shot1, origin1, path1 = run.shot("step_09_ellipse", settle=0.6)
    r.screenshots.append(path1)
    ellipses = run.entity_ids("ellipse")
    r.note(f"ellipses (probe, where to look): {ellipses}")
    if not ellipses:
        r.check(False, "no ellipse to look at")
        return
    r.check(samples_blue(shot1, origin1, run.entity(ellipses[0]).get("samples")) >= 0.85, "the ellipse is drawn")
    t = math.radians(30)
    ends = {
        "major": (centre[0] + 30 * math.cos(t), centre[1] + 30 * math.sin(t)),
        "major_neg": (centre[0] - 30 * math.cos(t), centre[1] - 30 * math.sin(t)),
        "minor": (centre[0] - 15 * math.sin(t), centre[1] + 15 * math.cos(t)),
        "minor_neg": (centre[0] + 15 * math.sin(t), centre[1] - 15 * math.cos(t)),
    }
    clicked_centre = run.entity(ellipses[0])["points"]["center"]
    offset = (clicked_centre[0] - run.at(*centre)[0], clicked_centre[1] - run.at(*centre)[1])  # the centre is where the whole-pixel click fell
    for name, (x, y) in ends.items():
        p = run.at(x, y)
        p = (p[0] + offset[0], p[1] + offset[1])
        r.check(blue_near(shot1, origin1, p, 2), f"the {name.replace('_neg', ' (far side)')} axis end lies on the ellipse at {p} (semi-axes 30 and 15 at 30 degrees, from the typed values)")
    axes = [eid for eid in run.entity_ids("line") if run.entity(eid).get("linetype") == "construction"]
    r.note(f"half-axis lines (probe, where to look): {axes}")
    for eid in axes:
        s, e = run.entity(eid)["points"]["start"], run.entity(eid)["points"]["end"]
        g, on = dash_gaps(shot1, origin1, s, e)
        r.check(g >= 2.5 and on >= 0.4, f"half-axis line {eid} is dashed ({g:.1f} gaps per 100 px; measured: a solid side 0, a dashed half-axis under its dimension label 4.0, an open dashed line about 11)")
    for kind in ("ellipse_major", "ellipse_minor"):
        rects = [rect for rs in run.badges_of(kind).values() for rect in rs]
        ok, counts = badge_drawn(shot1, origin1, rects)
        r.check(ok, f"the {kind} point-on-curve badge is drawn (departure 22; {counts})")
    dims = run.dimensions()
    r.note(f"dimensions (probe, where to look): {list(dims)}")
    found = {}
    for did, rect in dims.items():
        for expected in ("30", "15"):
            reading = run.dimension_text(shot1, origin1, rect, expected)
            if short_match(reading, expected):
                found[did] = (expected, reading)
                break
    angle = next((did for did in dims if "°" in run.dimension_label(did)), None)  # which label is the angle (a lookup)
    lengths = [found[d][0] for d in dims if d != angle and d in found]
    r.check(sorted(lengths) == ["15", "30"], f"the half-axis dimensions read 30 and 15 (OCR {[found[d][1] for d in dims if d != angle and d in found]})")
    if angle in found:
        r.check(found[angle][0] == "30", f"the angle dimension reads 30 (OCR '{found[angle][1]}')")
    elif angle is not None:
        r.check(run.text_drawn(shot1, origin1, dims[angle]), "the angle dimension's glyphs are drawn")
        r.note(f"the angle label is crossed by its own dimension line at this zoom and the OCR could not read it; the app draws '{run.dimension_label(angle)}' there (the 30 degree axis itself is checked on pixels above)")
    r.note(f"the dimension texts the app draws (a note): {[run.dimension_label(d) for d in dims]}")
    confirm_rows(run.results, 9)


def body_point(info: dict) -> tuple[int, int]:
    """A point on a spline's curve far from its fit points and poles: a click there picks the spline itself."""
    marks = [tuple(p) for p in info["points"].values()] + [tuple(p) for p in info.get("poles") or []]
    samples = [tuple(p) for p in info.get("samples") or []]
    return max(samples, key=lambda p: min(math.dist(p, q) for q in marks))


def choose_from_list(run: SketchRun, r: Result, at_point, command_id: str, label: str, name: str) -> bool:
    """Right-click, read the context list entry's label off the screen, click it."""
    menu = run.right_click(at_point)
    shot, origin, path = run.shot(name, settle=0.4)
    r.screenshots.append(path)
    if not menu:
        r.check(False, "the right-click menu did not open")
        return False
    item = (menu.get("list") or {}).get(command_id)
    if not item:
        r.check(False, f"{label} is not in the right-click list ({list((menu.get('list') or {}))})")
        press("esc")
        return False
    reading = ocr_best(crop(shot, origin, item, pad=3), label, scales=(2, 3, 4), threshold=0.7)
    r.check(text_matches(reading, label, 0.7), f"the right-click list offers {label} (OCR '{reading}')")
    run.click_rect(item)
    time.sleep(0.5)
    return True


def step_10(run: SketchRun) -> None:
    r = run.begin("10", "Spline: four clicks, the green check; Enter; click the spline, click a fit point; a second spline, Esc; right-click Close Spline", STEP_TEXT[10])
    run.clear_to(run.base_undo)
    run.click_toolbar_button("sketch.spline")
    run.wait_tool("spline")
    r.note(f"probe tool '{run.tool()}' (a note)")
    fit = [(-85.0, -12.0), (-62.0, 14.0), (-38.0, -6.0), (-14.0, 12.0)]
    clicks = [run.click_mm(x, y) for x, y in fit]
    time.sleep(0.3)
    check = (run.sketch() or {}).get("check")
    shot0, origin0, path0 = run.shot("step_10_check_shown", settle=0.4)
    r.screenshots.append(path0)
    green = count_in(shot0, origin0, check, is_green) if check else 0
    r.check(check is not None and green >= 8, f"the green check is drawn beside the last point ({green} green pixels in its box)")
    if check:
        run.click_rect(check)
    else:
        run.click_at(clicks[-1])
    time.sleep(0.4)
    pyautogui.moveTo(*run.away(), duration=0.2)
    shot1, origin1, path1 = run.shot("step_10_finished", settle=0.5)
    r.screenshots.append(path1)
    splines = run.entity_ids("spline")
    r.note(f"splines (probe, where to look): {splines}")
    if not splines:
        r.check(False, "no spline to look at")
        return
    sid = splines[0]
    info = run.entity(sid)
    r.check(all(blue_near(shot1, origin1, p, 3) for p in clicks), "the spline passes the four clicks (sketch blue at each)")
    r.check(samples_blue(shot1, origin1, info.get("samples")) >= 0.9, "the spline is drawn along its length")
    lit = run.button_highlighted(shot1, origin1, "sketch.spline")
    r.check(lit, "the Spline tool still runs after the check (its button highlighted)")
    press("enter")
    time.sleep(0.4)
    shot2, origin2, path2 = run.shot("step_10_enter", settle=0.4)
    r.screenshots.append(path2)
    r.check(not run.button_highlighted(shot2, origin2, "sketch.spline"), "Enter ended the tool (the Spline button no longer highlighted)")
    r.check(samples_blue(shot2, origin2, info.get("samples")) >= 0.9, "the spline stays after Enter")
    r.note(f"splines after Enter (probe, a note): {run.entity_ids('spline')}")
    # handles on selection
    info = run.entity(sid)
    poles = [tuple(p) for p in info.get("poles") or []]
    before_amber = [count_near(shot2, origin2, p, 3, is_handle_amber) for p in (poles[1], poles[-2])] if len(poles) >= 3 else []
    pick = body_point(info)
    run.click_at(pick)
    run.park()
    shot3, origin3, path3 = run.shot("step_10_selected", settle=0.6)
    r.screenshots.append(path3)
    handles = (run.sketch() or {}).get("handles") or []
    ends = [h["to"] for h in handles]
    amber = [count_near(shot3, origin3, p, 3, is_handle_amber) for p in ends]
    r.check(len(handles) == 2 and all(a >= 6 for a in amber) and all(b <= 1 for b in before_amber), f"the selected spline shows its two end handles (amber pixels at their ends {amber}; before the click {before_amber})")
    lines = [amber_along(shot3, origin3, h["from"], h["to"]) for h in handles]
    r.check(all(v >= 0.6 for v in lines), f"each handle's line runs from the end fit point ({[round(v, 2) for v in lines]} of the way amber)")
    # a clicked fit point's own handle
    p2 = tuple(info["points"]["p2"])
    run.click_at(p2)
    run.park()
    shot4, origin4, path4 = run.shot("step_10_fit_point_handle", settle=0.6)
    r.screenshots.append(path4)
    handles = (run.sketch() or {}).get("handles") or []
    fit_handles = [h for h in handles if not h["name"].startswith("t")] or handles
    amber = [count_near(shot4, origin4, h["to"], 3, is_handle_amber) for h in fit_handles]
    through = [math.dist(h["from"], p2) <= 3 or math.dist(h["to"], p2) <= 3 or line_distance(p2, h["from"], h["to"]) <= 2 for h in fit_handles]
    r.check(bool(fit_handles) and all(a >= 6 for a in amber), f"the clicked fit point shows its own tangent handle (amber pixels at its ends {amber}; handles {[h['name'] for h in handles]})")
    r.check(all(through), "the handle runs through the clicked fit point (departure 31)")
    run.click_at(run.away())
    # a second spline dropped by Esc
    count = len(run.entities())
    run.click_toolbar_button("sketch.spline")
    run.wait_tool("spline")
    second = [run.click_mm(x, y) for x, y in ((25.0, -38.0), (45.0, -18.0), (65.0, -36.0))]
    pyautogui.moveTo(*second[-1], duration=0.2)
    shot5, origin5, path5 = run.shot("step_10_second_preview", settle=0.5)
    r.screenshots.append(path5)
    middle_pts = [mid(second[0], second[1]), mid(second[1], second[2])]
    r.check(samples_blue(shot5, origin5, second, 3) >= 0.66, "the second spline's preview runs through its clicks")
    press("esc")
    time.sleep(0.4)
    run.park()
    shot6, origin6, path6 = run.shot("step_10_second_dropped", settle=0.6)
    r.screenshots.append(path6)
    left = samples_blue(shot6, origin6, second + middle_pts, 2)
    r.check(left == 0, f"Esc dropped it: no spline pixels where it was ({left:.2f} of its points blue)")
    r.check(not run.button_highlighted(shot6, origin6, "sketch.spline"), "Esc exited the tool (U16; the Spline button no longer highlighted)")
    r.note(f"entities after Esc {len(run.entities())}, before the second spline {count} (probe, a note)")
    # Close Spline from the right-click list
    info = run.entity(sid)
    old = [tuple(p) for p in info.get("samples") or []]
    pick = body_point(info)
    run.click_at(pick)
    if not choose_from_list(run, r, pick, "sketch.spline.open_close", "Close Spline", "step_10_right_click"):
        return
    run.park()
    shot7, origin7, path7 = run.shot("step_10_closed", settle=0.6)
    r.screenshots.append(path7)
    info = run.entity(sid)
    new = [tuple(p) for p in info.get("samples") or []]
    closing = [p for p in new if min((math.dist(p, q) for q in old), default=99) > 8]
    r.check(bool(closing) and samples_blue(shot7, origin7, closing) >= 0.8 and samples_blue(shot6, origin6, closing, 1) <= 0.2, f"the spline is closed: a span from the last fit point back to the first is drawn where there was none ({len(closing)} points)")
    r.check(samples_blue(shot7, origin7, new) >= 0.9, "the whole closed spline is drawn")
    confirm_rows(run.results, 10)


def amber_along(shot, origin, a, b, samples: int = 8) -> float:
    pts = [(round(a[0] + (b[0] - a[0]) * k / samples), round(a[1] + (b[1] - a[1]) * k / samples)) for k in range(1, samples)]
    return sum(1 for p in pts if blue_near(shot, origin, p, 2, is_amber_line)) / len(pts)


def step_11(run: SketchRun) -> None:
    r = run.begin("11", "Point: two clicks; Esc; a click", STEP_TEXT[11])
    run.clear_to(run.base_undo)
    run.click_toolbar_button("sketch.point")
    run.wait_tool("point")
    r.note(f"probe tool '{run.tool()}' (a note)")
    a = run.click_mm(-35.0, 15.0)
    b = run.click_mm(12.0, -18.0)
    press("esc")
    run.park()
    shot0, origin0, path0 = run.shot("step_11_points", settle=0.6)
    r.screenshots.append(path0)
    counts = [count_near(shot0, origin0, p, 3, is_drawn) for p in (a, b)]
    r.check(all(c >= 4 for c in counts), f"two points are drawn at the clicks ({counts} bright pixels)")
    faults = [marker_fault(shot0, origin0, p) for p in (a, b)]
    r.check(not any(faults), f"each point's marker is whole, a circle with both bars of its plus (F14) ({faults})")
    r.check(not run.button_highlighted(shot0, origin0, "sketch.point"), "Esc exited the Point tool (its button no longer highlighted)")
    c = run.click_mm(40.0, 18.0)
    run.park()
    shot1, origin1, path1 = run.shot("step_11_after_esc_click", settle=0.5)
    r.screenshots.append(path1)
    n = count_near(shot1, origin1, c, 3, is_drawn)
    r.check(n <= 1, f"a click after Esc places nothing ({n} bright pixels there)")
    r.note(f"points in the sketch (probe, a note): {len(run.entity_ids('point'))}")
    confirm_rows(run.results, 11)


def marker_fault(shot, origin, p) -> str:
    """'' when the point marker at screen point ``p`` is whole (chunk 6b item F14): 11 x 11 px and 45 px of the sketch
    blue, both bars of its plus 11 px long, the same upside down and mirrored; else what is wrong."""
    image = crop(shot, origin, [int(p[0]) - 8, int(p[1]) - 8, 17, 17]).convert("RGB")
    lit = {(x, y) for y in range(image.height) for x in range(image.width) if is_letter_blue(image.getpixel((x, y)))}
    if not lit:
        return "nothing drawn"
    xs, ys = [q[0] for q in lit], [q[1] for q in lit]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    rows = [sum(1 for q in lit if q[1] == y) for y in range(y0, y1 + 1)]
    cols = [sum(1 for q in lit if q[0] == x) for x in range(x0, x1 + 1)]
    if (x1 - x0 + 1, y1 - y0 + 1) != (11, 11) or max(rows) != 11 or max(cols) != 11 or len(lit) != 45:
        return f"{x1 - x0 + 1} x {y1 - y0 + 1} px, {len(lit)} lit of a whole marker's 45, the longest row {max(rows)} and column {max(cols)}"
    if {(x, y1 + y0 - y) for x, y in lit} != lit or {(x1 + x0 - x, y) for x, y in lit} != lit:
        return f"rows {rows} not symmetric"
    return ""


def is_letter_blue(c) -> bool:
    """A letter's outline: the sketch blue or the selection blue."""
    r, g, b = c[:3]
    return b >= 120 and b > r + 40


def is_frame_line(c) -> bool:
    """The frame's 1 px dashed line between two pixel rows (measured (98, 98, 98) over the fill) up to its
    corner dots (140, 140, 140): a neutral grey brighter than the grid and the fill."""
    r, g, b = c[:3]
    return max(r, g, b) - min(r, g, b) <= 8 and 85 <= r <= 175


def read_letters(shot, origin, frame_pts, expected: str) -> str:
    """OCR of the letters inside a text's frame: their outline pixels (the sketch blue; the text is not
    selected, so its frame is grey and drops out) as black on white, cropped to the letters (they start at
    the frame's corner, so the crop takes the frame and a little more)."""
    xs = [p[0] for p in frame_pts]
    ys = [p[1] for p in frame_pts]
    inner = [min(xs) - 4, min(ys) - 4, max(xs) - min(xs) + 8, max(ys) - min(ys) + 8]
    image = crop(shot, origin, inner).convert("RGB")
    arr = np.asarray(image, dtype=np.int16)
    mask = (arr[:, :, 2] >= 120) & (arr[:, :, 2] > arr[:, :, 0] + 40)
    ys_, xs_ = np.nonzero(mask)
    if len(xs_) == 0:
        return ""
    x0, y0, x1, y1 = max(0, xs_.min() - 1), max(0, ys_.min() - 1), xs_.max() + 2, ys_.max() + 2
    letters = Image.fromarray(np.where(mask[y0:y1, x0:x1], 0, 255).astype(np.uint8), "L")
    page = Image.new("L", (letters.width + 40, letters.height + 40), 255)
    page.paste(letters, (20, 20))
    solid = page.copy()  # the outlines filled: everything the border's flood fill does not reach
    from PIL import ImageDraw

    ImageDraw.floodfill(solid, (0, 0), 128)
    solid = Image.fromarray(np.where(np.asarray(solid) == 128, 255, 0).astype(np.uint8), "L")
    readings = []
    for candidate in (page, solid, image.crop((x0, y0, x1, y1))):  # measured on the first runs: the outlines read at scale 5 or 6
        for scale in (1, 2, 3, 4, 5, 6, 8):
            text = ocr(candidate, scale)
            if short_match(text, expected):
                return text
            readings.append(text)
    return max(readings, key=len) if readings else ""


def in_command_panel(run: SketchRun, r: Result, key: str, what: str) -> list[int] | None:
    """The Text dialog's ``key`` rectangle once it lies in view in the Command panel. A dialog the panel
    shows only in part is scrolled with the wheel over its labels, as a user would, and that is a FAIL of
    the step (session 4e rerun: Fusion shows a command dialog whole, OK and Cancel in view)."""
    def where():
        data = run.app.read()
        return (data.get("text_dialog") or {}).get(key), (data.get("docks") or {}).get("command_dialogs")

    rect, dock = where()
    if not rect or not dock:
        return rect
    top, bottom = dock[1] + 24, dock[1] + dock[3]  # under the dock's title bar
    if top <= rect[1] and rect[1] + rect[3] <= bottom:
        return rect
    r.check(False, f"the Text dialog's {what} is out of view in the Command panel (y {rect[1]} to {rect[1] + rect[3]}; the panel shows {top} to {bottom}), so the script scrolled the panel to reach it")
    pyautogui.moveTo(dock[0] + 24, (top + bottom) // 2, duration=0.2)
    for _ in range(12):
        pyautogui.scroll(-120 if rect[1] + rect[3] > bottom else 120)
        time.sleep(0.25)
        rect, dock = where()
        if top <= rect[1] and rect[1] + rect[3] <= bottom:
            break
    return rect


def step_12(run: SketchRun) -> None:
    r = run.begin("12", "R around; Text: two corners; s; JJ, height 12, OK; click the outer profile; double-click a letter (Edit Text), J2, OK; right-click: Edit Text, Explode Text; double-click an exploded letter", STEP_TEXT[12])
    run.clear_to(run.base_undo)
    press("r")
    run.wait_tool("rectangle")
    run.click_mm(-85.0, -30.0)
    run.click_mm(45.0, 28.0)
    press("esc")
    run.click_toolbar_button("sketch.text")
    run.wait_tool("text")
    r.note(f"probe tool '{run.tool()}' (a note)")
    frame = ((-68.0, -14.0), (22.0, 14.0))
    run.click_mm(*frame[0])
    run.click_mm(*frame[1])
    dialog = run.app.wait_for("text_dialog", True, timeout=4.0)
    time.sleep(0.8)
    fits, rect, status = window_fits(run)
    shot0, origin0, path0 = run.shot("step_12_dialog", settle=0.4)
    r.screenshots.append(path0)
    _full, _forigin, full_path = run.shot_region("step_12_dialog_full_screen")  # the whole screen, the taskbar masked
    r.screenshots.append(full_path)
    sw, sh = pyautogui.size()
    r.check(fits, f"the window stays on the {sw} x {sh} screen with the Text dialog open (window frame {rect}; status bar {status}; the taskbar covers the bottom 48 px; see {Path(full_path).name})")
    if dialog is None:
        r.check(False, "the Text dialog did not open in the Command panel")
        return
    dialog = run.app.read().get("text_dialog") or dialog
    shown = run.control("text_dialog", within="dock:command_dialogs") is not None
    title = run.control_text("dock_title_label", within="dock:command_dialogs")
    row_labels = [c.name for c in run.controls_named("QLabel", within="text_dialog", kind="Text")]
    r.check(shown and title == "Text" and "String" in row_labels and "Height" in row_labels, f"the Text dialog is on screen in the Command panel (the panel's title '{title}', its row labels {row_labels}; UI Automation)")
    # s types an s
    s_rect = dialog["string"]
    first_line = [s_rect[0], s_rect[1], s_rect[2], min(s_rect[3], 24)]
    field0 = crop(shot0, origin0, first_line)
    canvas0 = run.canvas_crop(shot0, origin0)
    toolbar0 = run.toolbar_crop(shot0, origin0)
    typed("s")
    shot1, origin1, path1 = run.shot("step_12_s_typed", settle=0.5)
    r.screenshots.append(path1)
    field1 = crop(shot1, origin1, first_line)
    reading = run.control_text("text_string", within="dock:command_dialogs")
    change = region_diff(field0, field1)
    r.check(change > 0.3 and short_match(reading, "s"), f"the s is drawn in the String field ('{reading}', the field's first line changed by {change:.2f})")
    cd, td = region_diff(canvas0, run.canvas_crop(shot1, origin1)), region_diff(toolbar0, run.toolbar_crop(shot1, origin1))
    r.check(cd <= 0.5, f"the canvas is unchanged: no search box, no letters per keystroke (difference {cd:.2f})")
    r.check(td <= 0.5, f"the toolbar is unchanged: no tool started (difference {td:.2f})")
    press("backspace")
    typed("JJ")
    h = in_command_panel(run, r, "height", "Height field")
    pyautogui.click(h[0] + 8, h[1] + h[3] // 2)
    time.sleep(0.2)
    pyautogui.hotkey("ctrl", "a")
    typed("12")
    run.click_rect(in_command_panel(run, r, "ok", "OK button"))
    run.app.wait_for("text_dialog", False, timeout=4.0)
    time.sleep(0.5)
    restore_window(run, r, "step 12, after the Text dialog's OK")
    run.park()
    shot2, origin2, path2 = run.shot("step_12_jj", settle=0.8)
    r.screenshots.append(path2)
    texts = run.entity_ids("text")
    if not texts:
        r.check(False, "no text was made")
        return
    tid = texts[0]
    info = run.entity(tid)
    jj = read_letters(shot2, origin2, info["frame"], "JJ")
    r.check(short_match(jj, "JJ"), f"the canvas reads JJ (OCR '{jj}')")
    corners = [count_near(shot2, origin2, p, 3, is_frame_grey) for p in (info["points"]["corner"], info["points"]["opposite"])]
    r.check(all(c >= 4 for c in corners), f"the frame's two corner points are drawn ({corners} grey pixels)")
    top = (info["frame"][2], info["frame"][3])
    gaps, on = dash_gaps(shot2, origin2, top[0], top[1], predicate=is_frame_line)
    r.check(gaps >= 5 and on >= 0.3, f"the frame is drawn dashed ({gaps:.1f} gaps per 100 px along its top side, {on:.2f} drawn)")
    # U18: the outer profile clicked: filled, with holes where the letters are
    insides = [tuple(p) for p in info.get("inside") or []]
    insides_mm = [run.to_mm(p) for p in insides]  # the window may be fitted again below: keep them in sketch mm
    outer = run.at(35.0, -22.0)
    run.click_at(outer)
    run.park()
    shot3, origin3, path3 = run.shot("step_12_outer_profile", settle=0.6)
    r.screenshots.append(path3)
    sel_outer = lattice_fraction(shot3, origin3, [outer[0] - 10, outer[1] - 10, 20, 20], is_selected_fill, 2)
    rgb3 = shot3.convert("RGB")
    centres = [rgb3.getpixel((p[0] - origin3[0], p[1] - origin3[1])) for p in insides]  # the pixel deepest inside each letter (2 to 3 px from its outline at this zoom)
    sel_letters = [is_selected_fill(c) or is_sketch_blue(c) for c in centres]
    fill_letters = [sum(c[:3]) / 3 for c in centres]
    r.check(sel_outer >= 0.8, f"the clicked outer profile is filled in the selection colour ({sel_outer:.2f} of a lattice round the click)")
    r.check(bool(insides) and not any(sel_letters) and all(48 <= f <= 75 for f in fill_letters), f"holes in that fill where the letters are: inside each letter the plain profile fill (about 57), not the selection colour (the pixel deepest inside each letter: {[c[:3] for c in centres]}; U18)")
    run.click_at(run.away())
    # double-click a letter: Edit Text
    if insides:
        info = run.entity(tid)
        target = tuple((info.get("inside") or insides)[0])
        pyautogui.moveTo(*target, duration=0.25)
        pyautogui.click(clicks=2, interval=0.12)
        edit = run.app.wait_for("text_dialog", True, timeout=4.0)
        time.sleep(0.6)
        edit = run.app.read().get("text_dialog") or edit
        shot4, origin4, path4 = run.shot("step_12_edit_text", settle=0.4)
        r.screenshots.append(path4)
        if edit is None:
            r.check(False, "a double-click on a letter opened no dialog")
        else:
            # decision 69 (chunk 6 item T3): the dialog's name is read from the Command panel's dock title by name, and
            # the fields' values through UI Automation, wherever each row lies in the panel's scroll
            title = run.control_text("dock_title_label", within="dock:command_dialogs")
            fields = {key: run.control_text(f"text_{key}", within="dock:command_dialogs") for key in ("string", "font", "height")}
            r.check("Text" in title, f"a double-click on a letter opens the Text dialog: the Command panel's title reads '{title}' (UI Automation; mode {edit.get('mode')!r} from the probe, a note)")
            r.check(fields == {"string": "JJ", "font": "Arial", "height": "12"}, f"filled in: String JJ, Font Arial, Height 12 (UI Automation {fields})")
            s_rect = in_command_panel(run, r, "string", "String field")
            pyautogui.click(s_rect[0] + 10, s_rect[1] + 12)
            time.sleep(0.2)
            pyautogui.hotkey("ctrl", "a")
            typed("J2")
            run.click_rect(in_command_panel(run, r, "ok", "OK button"))
            run.app.wait_for("text_dialog", False, timeout=4.0)
            time.sleep(0.5)
            restore_window(run, r, "step 12, after the Edit Text dialog's OK")
            run.click_at(run.away())  # nothing selected: the letters in the sketch colour
            run.park()
            shot5, origin5, path5 = run.shot("step_12_j2", settle=0.8)
            r.screenshots.append(path5)
            j2 = read_letters(shot5, origin5, run.entity(tid)["frame"], "J2")
            r.check(short_match(j2, "J2"), f"OK changed the letters: the canvas reads J2 (OCR '{j2}')")
    # the right-click list: Edit Text still there; Explode Text
    info = run.entity(tid)
    bottom = mid(info["frame"][0], info["frame"][1])
    run.click_at(bottom)
    menu = run.right_click(bottom)
    time.sleep(0.3)
    menu = run.app.read().get("marking_menu") or menu
    shot6, origin6, path6 = run.shot("step_12_right_click", settle=0.4)
    r.screenshots.append(path6)
    items = (menu or {}).get("list") or {}
    edit_item = items.get("sketch.text.edit")
    reading = ocr_best(crop(shot6, origin6, edit_item, pad=3), "Edit Text", scales=(2, 3, 4), threshold=0.7) if edit_item else ""
    r.check(edit_item is not None and text_matches(reading, "Edit Text", 0.7), f"the right-click list still has Edit Text (OCR '{reading}')")
    explode = items.get("sketch.text.explode")
    if not explode:
        r.check(False, f"no Explode Text in the list ({list(items)})")
        press("esc")
        return
    reading = ocr_best(crop(shot6, origin6, explode, pad=3), "Explode Text", scales=(2, 3, 4), threshold=0.7)
    r.check(text_matches(reading, "Explode Text", 0.7), f"and Explode Text (OCR '{reading}')")
    known = set(run.entities())
    run.click_rect(explode)
    # the selection label straight after Explode Text, before any other click (a click on empty canvas would clear it anyway)
    shot_l, origin_l, path_l = run.shot("step_12_explode_label", settle=0.8)
    r.screenshots.append(path_l)
    label_rect = (run.app.read().get("status_labels") or {}).get("selection")
    label = run.selection_text(shot_l, origin_l)
    label_lit = int((np.asarray(crop(shot_l, origin_l, label_rect).convert("L")) > 150).sum()) if label_rect else 0
    r.check(label.strip() == "" and label_lit == 0, f"the selection label is empty straight after Explode Text ('{label}', {label_lit} light pixels where it is drawn)")
    run.click_at(run.away())
    run.park()
    shot7, origin7, path7 = run.shot("step_12_exploded", settle=0.8)
    r.screenshots.append(path7)
    pieces = [eid for eid in run.entities() if eid not in known]
    pts = [tuple(p) for eid in pieces for p in (run.entity(eid).get("samples") or list(run.entity(eid)["points"].values()))]
    green = samples_blue(shot7, origin7, pts, 2, is_fixed_green)
    r.check(green >= 0.85 and len(pts) >= 8, f"Explode Text: the letters are green fixed curves ({green:.2f} of {len(pts)} points along the {len(pieces)} new pieces green)")
    ends = [tuple(run.entity(eid)["points"][role]) for eid in pieces for role in ("start", "end") if role in run.entity(eid)["points"]]
    ringed = [p for p in ends if blue_near(shot7, origin7, p, 4)]
    r.check(bool(ends) and not ringed, f"no free-end ring at any piece end: no sketch blue within 4 px of {len(ends) - len(ringed)} of the {len(ends)} piece ends ({len(ringed)} ringed; the pieces are joined, backlog P18)")
    # a double-click on them opens nothing
    if insides:
        panel_rect = run.app.read().get("command_panel")
        target = run.at(*insides_mm[0])
        before = crop(shot7, origin7, panel_rect) if panel_rect else None
        pyautogui.moveTo(*target, duration=0.25)
        pyautogui.click(clicks=2, interval=0.12)
        time.sleep(0.8)
        shot8, origin8, path8 = run.shot("step_12_exploded_double_click", settle=0.5)
        r.screenshots.append(path8)
        after = crop(shot8, origin8, panel_rect) if panel_rect else None
        diff = region_diff(before, after) if before is not None and after is not None else 99
        string_field = run.control("text_string", within="dock:command_dialogs", timeout=0.5)
        r.check(diff <= 1.0 and string_field is None, f"a double-click on an exploded letter opens nothing (the Command panel's pixels unchanged, difference {diff:.2f}; {'no String field in it' if string_field is None else 'a String field in it'}, UI Automation)")
    press("esc")
    confirm_rows(run.results, 12)


def window_fits(run: SketchRun) -> tuple[bool, list[int], list[int] | None]:
    """The window frame inside the screen and its status bar above the taskbar (the bottom 48 px)."""
    fits, rect = run.window_on_screen()
    status = run.app.read().get("status_bar")
    _sw, sh = pyautogui.size()
    return fits and status is not None and status[1] + status[3] <= sh - 40, rect, status


def restore_window(run: SketchRun, r: Result, where: str) -> bool:
    """If the window has grown off the screen, View > Reset layout fits it again so the later checks can
    be judged; any use of it is a FAIL of the step (session 4e: the window must stay on the screen by
    itself), and a note in the report. True if it did."""
    fits, rect, _status = window_fits(run)
    if fits:
        return False
    r.check(False, f"{where}: the window was off the screen (frame {rect}), so the script had to use View > Reset layout")
    sw, sh = pyautogui.size()
    view = (run.app.read().get("app_bar") or {}).get("view.layout_menu")
    if not view:
        return False
    run.click_rect(view)
    menu = run.app.wait_for("popup_menu", True, timeout=3.0)
    item = ((menu or {}).get("actions") or {}).get("action:view.reset_layout")
    if not item:
        press("esc")
        return False
    run.click_rect(item["rect"])
    time.sleep(1.5)
    run.notes.append(f"{where}: the window frame was {rect}, off the {sw} x {sh} screen (the status bar under the taskbar or beyond the screen); the script chose View > Reset layout to fit it again; frame now {run.app.read().get('window_frame')}.")
    return True


def fit_check(run: SketchRun, r: Result, step: str) -> None:
    """After a step: the window must still fit the screen (CLAUDE.md: never assume a larger screen)."""
    fits, rect, status = window_fits(run)
    if fits:
        return
    sw, sh = pyautogui.size()
    _image, _origin, path = run.shot_region(f"step_{int(step):02d}_window_off_screen")  # the whole screen, the taskbar masked
    r.screenshots.append(path)
    r.check(False, f"the window grew past the {sw} x {sh} screen during this step (frame {rect}, status bar {status}; the full screen in {Path(path).name})")
    restore_window(run, r, f"after step {step}")


def grid_lines(shot, origin, start, length: int, horizontal: bool) -> list[int]:
    """Screen coordinates of the grid lines crossed by a scan from ``start`` (columns for a horizontal scan)."""
    rgb = shot.convert("RGB")
    out = []
    for i in range(length):
        x, y = (start[0] + i, start[1]) if horizontal else (start[0], start[1] + i)
        qx, qy = x - origin[0], y - origin[1]
        if 0 <= qx < rgb.width and 0 <= qy < rgb.height and is_grid(rgb.getpixel((qx, qy))):
            out.append(x if horizontal else y)
    merged: list[int] = []
    for v in out:
        if merged and v - merged[-1] <= 1:
            continue
        merged.append(v)
    return merged


def step_13(run: SketchRun) -> None:
    r = run.begin("13", "Snap to grid on; L, two off-grid clicks, Esc", STEP_TEXT[13])
    run.clear_to(run.base_undo)
    run.base_undo = run.undo_count()
    run.park()
    box = run.palette_box("snap_grid")
    if box is None:
        r.check(False, "the Snap to grid box is not on screen in the palette (wheeled down to it, still out of view)")
        return
    pyautogui.moveTo(box[0] + 9, box[1] + box[3] // 2, duration=0.2)
    pyautogui.click()
    time.sleep(0.5)
    run.park()
    shot0, origin0, path0 = run.shot("step_13_snap_on", settle=0.5)
    r.screenshots.append(path0)
    state = tick_state(shot0, origin0, (run.palette() or {}).get("boxes", {}).get("snap_grid") or box)
    r.check(state == "ticked", f"the Snap to grid box is drawn ticked ({state})")
    a, b = draw_line(run, [(-63.3, 17.2), (-21.7, 31.9)])
    run.park()
    shot1, origin1, path1 = run.shot("step_13_line", settle=0.6)
    r.screenshots.append(path1)
    line = [eid for eid in run.entity_ids("line")]
    if not line:
        r.check(False, "no line was made")
        return
    s, e = tuple(run.entity(line[0])["points"]["start"]), tuple(run.entity(line[0])["points"]["end"])
    r.check(coverage(shot1, origin1, s, e) >= 0.9, "the line is drawn")
    r.note(f"clicked at {a} and {b}; the line's ends are at {s} and {e} (probe)")
    cx, cy, cw, ch = run.canvas()
    probe_y = run.at(0, -35)[1]
    cols = grid_lines(shot1, origin1, (cx + 5, probe_y), cw - 240, True)
    probe_x = run.at(-100, 0)[0]
    rows = grid_lines(shot1, origin1, (probe_x, cy + 5), ch - 70, False)
    spacing = statistics.median([q - p for p, q in zip(cols, cols[1:])]) if len(cols) > 3 else 0
    r.note(f"grid lines on screen: {len(cols)} columns {spacing:.1f} px apart along y = {probe_y}, {len(rows)} rows along x = {probe_x}")
    for name, p in (("start", s), ("end", e)):
        dx = min((abs(p[0] - c) for c in cols), default=99)
        dy = min((abs(p[1] - w) for w in rows), default=99)
        r.check(dx <= 1 and dy <= 1, f"the line's {name} {p} lies on a grid column and a grid row ({dx} and {dy} px off)")
    for name, p in (("first", a), ("second", b)):
        dx = min((abs(p[0] - c) for c in cols), default=99)
        dy = min((abs(p[1] - w) for w in rows), default=99)
        r.note(f"the {name} click itself was {dx} and {dy} px off the grid")
    box = run.palette_box("snap_grid")  # back to the default for the later steps
    if box:
        pyautogui.moveTo(box[0] + 9, box[1] + box[3] // 2, duration=0.2)
        pyautogui.click()
        time.sleep(0.4)
        run.park()
    confirm_rows(run.results, 13)


def menu_tick(run: SketchRun, menu: dict, entry: str, name: str) -> tuple[int, str]:
    """Pixels drawn in an open menu row's indicator column (the tick), from a screen grab of the menu."""
    mx, my, mw, mh = menu["rect"]
    image, _origin, path = run.shot_region(name, (mx, my, mw, mh))  # compared with its hands-on golden
    image = image.convert("RGB")
    x, y, w, h = menu["actions"][entry]["rect"]
    bg = image.getpixel((x - mx + w - 4, y - my + h // 2))
    count = 0
    for py in range(y - my + 2, y - my + h - 2):
        for px in range(x - mx + 2, x - mx + 30):
            c = image.getpixel((px, py))
            if max(abs(c[i] - bg[i]) for i in range(3)) > 60:
                count += 1
    return count, path


def strip(run: SketchRun) -> dict:
    return run.app.read().get("command_line") or {}


def enter_line(text: str) -> None:
    if text:
        pyautogui.typewrite(text, interval=0.05)
    time.sleep(0.15)
    pyautogui.press("enter")
    time.sleep(0.45)


def prompt_text(run: SketchRun, shot, origin, expected: str) -> str:
    """The command line strip's prompt through UI Automation (chunk 6 item T3: ``command_line_prompt``, a Qt label, as
    it shows); ``shot``, ``origin`` and ``expected`` stay for the callers, whose views the hands-on goldens check."""
    return run.control_text("command_line_prompt")


def step_14(run: SketchRun) -> None:
    r = run.begin("14", "View menu, Command line; L, 0,0, @40,0, @30<90, Esc; Enter; s; XYZ; a rectangle typed back to 0,0; L, 30<90, @-15,0", STEP_TEXT[14])
    press("esc")
    run.park()
    shot_empty, origin_empty = run.app.screenshot()
    view = (run.app.read().get("app_bar") or {}).get("view.layout_menu")
    if not view:
        r.check(False, "no View button on the app bar")
        return
    run.click_rect(view)
    menu = run.app.wait_for("popup_menu", True, timeout=3.0)
    time.sleep(0.4)
    if not menu or "action:view.command_line" not in (menu.get("actions") or {}):
        r.check(False, f"the View menu has no Command line entry ({list(((menu or {}).get('actions') or {}))})")
        press("esc")
        return
    off, path0 = menu_tick(run, menu, "action:view.command_line", "step_14_view_menu_before")
    r.screenshots.append(path0)
    entry_control = run.control("action:view.command_line", within="menu:view.layout_menu")
    label = entry_control.name if entry_control is not None else ""
    r.check(text_matches(label, "Command line", 0.7) and off <= 2, f"the View menu lists Command line with no tick ({off} pixels in its indicator column; '{label}')")
    run.click_rect(menu["actions"]["action:view.command_line"]["rect"])
    time.sleep(0.8)
    bar = strip(run)
    shot1, origin1, path1 = run.shot("step_14_strip", settle=0.5)
    r.screenshots.append(path1)
    docks = run.app.read().get("docks") or {}
    line_dock = docks.get("command_line")
    if not bar or line_dock is None:
        r.check(False, f"the strip did not appear (docks {docks})")
        return
    title_label = run.control("dock_title_label", within="dock:command_line")
    below_label = run.control("dock_title_label", within="dock:timeline")
    title = title_label.text if title_label is not None else ""
    below = below_label.text if below_label is not None else ""
    drop = below_label.rect[1] - title_label.rect[1] if title_label is not None and below_label is not None else None
    words = prompt_text(run, shot1, origin1, "Command:")
    r.check(text_matches(title, "Command line", 0.7) and text_matches(words, "Command", 0.7), f"a Command line strip is on screen with its prompt (title '{title}', prompt '{words}')")
    r.check(text_matches(below, "Timeline", 0.7) and drop is not None and 0 < drop <= line_dock[3] + 22, f"right under it the timeline (its title '{below}', {drop} px below the strip's title; the strip {line_dock[3]} px tall)")
    run.click_rect(view)
    menu = run.app.wait_for("popup_menu", True, timeout=3.0)
    time.sleep(0.4)
    if menu:
        on, path2 = menu_tick(run, menu, "action:view.command_line", "step_14_view_menu_after")
        r.screenshots.append(path2)
        r.check(on >= 12, f"the View menu's Command line entry carries its tick now ({on} pixels in its indicator column)")
    press("esc")
    time.sleep(0.3)
    bar = strip(run)
    field = bar.get("field")
    if not field:
        r.check(False, "the strip's field is not on screen")
        return
    run.click_rect(field)
    time.sleep(0.3)
    lines_before = set(run.entity_ids("line"))
    for text in ("L", "0,0", "@40,0", "@30<90"):
        enter_line(text)
    pyautogui.press("esc")
    time.sleep(0.4)
    run.park()
    shot3, origin3, path3 = run.shot("step_14_two_lines", settle=0.6)
    r.screenshots.append(path3)
    ppm = run.px_per_mm()
    first = coverage(shot3, origin3, run.at(1, 0), run.at(39, 0))
    second = coverage(shot3, origin3, run.at(40, 1), run.at(40, 29))
    beyond = [blue_near(shot3, origin3, run.at(x, y), 1) for x, y in ((-8 / ppm, 0), (40 + 8 / ppm, 0), (40, 30 + 8 / ppm))]
    r.check(first >= 0.9 and second >= 0.9 and not any(beyond), f"a 40 mm line from (0, 0) and a vertical 30 mm one from (40, 0) are drawn, nothing past their ends (coverage {first:.2f}, {second:.2f}; past the ends {beyond})")
    # session 4g fix 6: the start typed at 0,0 joined the sketch origin, so no free-end ring there (4 px beyond
    # the start, where only a ring is drawn); the vertical line's free end keeps its ring 4 px above it
    o, top = run.at(0, 0), run.at(40, 30)
    ring_origin, ring_free = blue_near(shot3, origin3, (o[0] - 4, o[1]), 1), blue_near(shot3, origin3, (top[0], top[1] - 4), 1)
    r.check(not ring_origin and ring_free, f"the line typed from 0,0 joined the sketch origin: no free-end ring at the origin ({ring_origin}), the ring at the free end (40, 30) ({ring_free})")
    r.note(f"new lines {[e for e in run.entity_ids('line') if e not in lines_before]}, dimensions {list(run.dimensions())} (probe, a note: typed points add no dimension)")
    # Enter on the empty strip repeats Line
    run.click_rect(field)
    enter_line("")
    shot4, origin4, path4 = run.shot("step_14_repeat", settle=0.5)
    r.screenshots.append(path4)
    words = prompt_text(run, shot4, origin4, "Line:")
    r.check(text_matches(words, "Line", 0.7) and run.button_highlighted(shot4, origin4, "sketch.line"), f"Enter on the empty strip repeats Line (prompt '{words}'; the Line button highlighted)")
    pyautogui.press("esc")
    time.sleep(0.4)
    # s in the strip
    shot5, origin5 = run.app.screenshot()
    canvas5, toolbar5 = run.canvas_crop(shot5, origin5), run.toolbar_crop(shot5, origin5)
    typed("s")
    shot6, origin6, path6 = run.shot("step_14_s", settle=0.5)
    r.screenshots.append(path6)
    reading = run.control_text("command_line_input")
    r.check(short_match(reading, "s"), f"s typed in the strip shows an s ('{reading}')")
    cd, td = region_diff(canvas5, run.canvas_crop(shot6, origin6)), region_diff(toolbar5, run.toolbar_crop(shot6, origin6))
    r.check(cd <= 0.5 and td <= 0.5, f"no search box opened and no tool started (canvas difference {cd:.2f}, toolbar {td:.2f})")
    pyautogui.press("backspace")
    time.sleep(0.2)
    enter_line("XYZ")
    shot7, origin7, path7 = run.shot("step_14_unknown", settle=0.5)
    r.screenshots.append(path7)
    words = prompt_text(run, shot7, origin7, "There is no command 'XYZ'")
    status = run.ocr_status(shot7, origin7, "There is no command")
    r.check(text_matches(words, "There is no command", 0.7) or text_matches(status, "There is no command", 0.7), f"an unknown alias reads a plain message (strip '{words}', status bar '{status[:80]}')")
    # a rectangle typed back to 0,0
    run.park()
    shot8, origin8 = run.app.screenshot()
    run.click_rect(field)
    corner = run.at(0, 0)
    near_corner = [corner[0] - 30, corner[1] - 30, 60, 60]
    grey_before = count_in(shot8, origin8, near_corner, is_badge_grey)
    for text in ("L", "0,0", "@-40,0", "@0,-25", "@40,0", "0,0"):
        enter_line(text)
    run.park()
    shot9, origin9, path9 = run.shot("step_14_rectangle", settle=0.6)
    r.screenshots.append(path9)
    sides = [((0, 0), (-40, 0)), ((-40, 0), (-40, -25)), ((-40, -25), (0, -25)), ((0, -25), (0, 0))]
    covs = [coverage(shot9, origin9, run.at(*p), run.at(*q)) for p, q in sides]
    r.check(min(covs) >= 0.9, f"the typed rectangle's four sides are drawn ({[round(c, 2) for c in covs]})")
    inside = [run.at(-35, -20)[0], run.at(-35, -20)[1] - round(15 * ppm), round(30 * ppm), round(15 * ppm)]
    fill_before, fill_after = lattice_median(shot_empty, origin_empty, inside), lattice_median(shot9, origin9, inside)
    r.check(fill_after >= fill_before + 10, f"it shades as a closed profile (median brightness inside {fill_before:.0f} before, {fill_after:.0f} after)")
    grey_after = count_in(shot9, origin9, near_corner, is_badge_grey)
    r.check(grey_after <= grey_before + 3, f"no badge at the joint (badge-grey pixels within 30 px of (0, 0): {grey_before} before, {grey_after} after)")
    words = prompt_text(run, shot9, origin9, "Line:")
    r.check(text_matches(words, "Line", 0.7), f"Line still runs after the chain closed (prompt '{words}')")
    # 30<90 from the origin
    for text in ("L", "30<90", "@-15,0"):  # -15: clear of step 13's line, whose grid-snapped end is (-20, 30)
        enter_line(text)
    pyautogui.press("esc")
    time.sleep(0.4)
    run.park()
    shot10, origin10, path10 = run.shot("step_14_polar", settle=0.6)
    r.screenshots.append(path10)
    polar = coverage(shot10, origin10, run.at(0, 30), run.at(-15, 30))
    stray = [blue_near(shot10, origin10, run.at(*p), 1) for p in ((20, 30), (0, 15), (-10, 15))]
    r.check(polar >= 0.9 and not any(stray), f"30<90 lands at (0, 30): the line runs from there to (-15, 30) ({polar:.2f}), not from the last point or the origin ({stray})")
    confirm_rows(run.results, 14)


def step_15(run: SketchRun) -> None:
    r = run.begin("15", "D on two lines (d1, then d1 / 2); Change Parameters: rename d1 to side; a row clicked, then L", STEP_TEXT[15])
    run.click_at(run.away())
    press("esc")
    if len(run.entity_ids("line")) < 2:  # step 14 did not run: two lines to dimension
        draw_line(run, [(0.0, 0.0), (40.0, 0.0), (40.0, 30.0)])
    dims0 = set(run.dimensions())
    lines = sorted(run.entity_ids("line"), key=lambda e: int(e[1:]) if e[1:].isdigit() else 0)
    first = lines_between(run, run.at(0, 0), run.at(40, 0), 3) or lines[0]  # step 14's typed lines
    second = lines_between(run, run.at(40, 0), run.at(40, 30), 3) or next(e for e in lines if e != first)
    pyautogui.moveTo(*run.away(), duration=0.2)
    s, e = run.entity(first)["points"]["start"], run.entity(first)["points"]["end"]
    press("d")
    run.wait_tool("dimension")
    run.click_at(mid(s, e))
    place = (mid(s, e)[0] + 30, mid(s, e)[1] + 30)
    pyautogui.moveTo(*place, duration=0.3)
    run.click_at(place)
    box = run.wait_box("dimension:")
    if box is None:
        r.check(False, "no value box for the first dimension")
        press("esc")
        return
    press("enter")
    time.sleep(0.5)
    a_id = [d for d in run.dimensions() if d not in dims0]
    s2, e2 = run.entity(second)["points"]["start"], run.entity(second)["points"]["end"]
    run.click_at(mid(s2, e2))
    place2 = (mid(s2, e2)[0] + 40, mid(s2, e2)[1])
    pyautogui.moveTo(*place2, duration=0.3)
    run.click_at(place2)
    box = run.wait_box("dimension:")
    if box is None or not a_id:
        r.check(False, f"no value box for the second dimension (first {a_id})")
        press("esc")
        return
    a_id = a_id[0]
    typed(f"{a_id} / 2")
    press("enter")
    time.sleep(0.5)
    press("esc")
    b_id = [d for d in run.dimensions() if d not in dims0 and d != a_id]
    run.park()
    shot0, origin0, path0 = run.shot("step_15_dimensions", settle=0.6)
    r.screenshots.append(path0)
    if not b_id:
        r.check(False, "the second dimension was not made")
        return
    b_id = b_id[0]
    r.note(f"dimensions {a_id} and {b_id} = {a_id} / 2 (probe ids)")
    run.reads(r, shot0, origin0, b_id, "fx: 20", f"{b_id} reads fx: 20 on the canvas")
    run.click_toolbar_button("parameters.change")  # past the 1366 px window's scrolled Sketch row (T3D)
    panel = run.app.wait_for("parameters", True, timeout=4.0)
    if panel is None:
        r.check(False, "the Change Parameters table did not open")
        return
    row_b = run.show_row(f"model:{b_id}")
    shot1, origin1, path1 = run.shot("step_15_table_before", settle=0.5)
    r.screenshots.append(path1)
    if row_b:
        expr = run.cell_text(row_b["expression"])
        r.check(text_matches(expr, f"{a_id}/2", 0.6), f"before: {b_id}'s Expression reads {a_id} / 2 ('{expr}')")
    row_a = run.show_row(f"model:{a_id}")
    if not row_a:
        r.check(False, f"no row for {a_id} on screen")
        return
    cell = row_a["name"]
    pyautogui.moveTo(cell[0] + cell[2] // 2, cell[1] + cell[3] // 2, duration=0.25)
    pyautogui.click(clicks=2, interval=0.12)
    time.sleep(0.5)
    pyautogui.hotkey("ctrl", "a")
    time.sleep(0.3)
    shot_edit, origin_edit = run.app.screenshot()
    picked = fraction_near(crop(shot_edit, origin_edit, cell).convert("RGB"), ACCENT, 40)
    r.check(picked >= 0.05, f"a double-click opened the Name cell's editor and Ctrl+A selected its text (selection colour over {picked:.2f} of the cell)")
    typed("side")
    press("tab")
    time.sleep(0.4)
    press("esc")
    time.sleep(0.6)
    row_side = run.show_row("model:side")
    shot2, origin2, path2 = run.shot("step_15_renamed", settle=0.5)
    r.screenshots.append(path2)
    if row_side:
        name = run.cell_text(row_side["name"])
        r.check(text_matches(name, "side", 0.7), f"the row's Name reads side ('{name}')")
    else:
        r.check(False, f"no row named side ({list(((run.parameters() or {}).get('rows') or {}))})")
    row_b = run.show_row(f"model:{b_id}")
    shot3, origin3, path3 = run.shot("step_15_expression_follows", settle=0.5)
    r.screenshots.append(path3)
    if row_b:
        expr = run.cell_text(row_b["expression"])
        r.check(text_matches(expr, "side/2", 0.7), f"{b_id}'s Expression now reads side / 2 ('{expr}')")
    else:
        r.check(False, f"no row for {b_id} on screen")
    # a row clicked, then L
    row_side = run.show_row("model:side")
    if not row_side:
        return
    cell = row_side["name"]
    pyautogui.moveTo(cell[0] + cell[2] // 2, cell[1] + cell[3] // 2, duration=0.25)
    pyautogui.click()
    time.sleep(0.5)
    panel = run.parameters() or {}
    shot4, origin4, path4 = run.shot("step_15_row_clicked", settle=0.4)
    r.screenshots.append(path4)
    table_before = crop(shot4, origin4, panel["rect"])
    r.note(f"after one click the probe lists the cell editor as {panel.get('editing')} (a note)")
    pyautogui.press("l")
    time.sleep(0.6)
    shot5, origin5, path5 = run.shot("step_15_l_pressed", settle=0.4)
    r.screenshots.append(path5)
    table_after = crop(shot5, origin5, (run.parameters() or {}).get("rect") or panel["rect"])
    diff = region_diff(table_before, table_after)
    r.check(not run.button_highlighted(shot5, origin5, "sketch.line") and not run.tool(), f"L started nothing: the dialog holds the window (F10; the Line button unlit, probe tool '{run.tool()}')")
    r.check(diff <= 0.5, f"no cell editor opened and no letter went into a cell (the table's pixels unchanged, difference {diff:.3f})")
    close = (run.app.read().get("parameters") or {}).get("ok")  # OK closes the Parameters dialog (F10)
    if close:
        run.click_rect(close)


def step_16(run: SketchRun) -> None:
    r = run.begin("16", "Ctrl+S; Ctrl+N; Ctrl+O; edit the sketch; an edit; Ctrl+N (prompt, Cancel); Finish Sketch", STEP_TEXT[16])
    run.click_at(run.away())  # the canvas takes the keyboard back from the command line strip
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
    run.park()
    shot0, origin0, path0 = run.shot("step_16_before_save", settle=0.5)
    r.screenshots.append(path0)
    target = save_path("p2c4", parent=run.app.data_dir)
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
    time.sleep(0.8)
    pyautogui.hotkey("ctrl", "n")
    time.sleep(1.0)
    prompt = _find_dialog("Unsaved changes", timeout=1.0)
    r.check(prompt is None, "no prompt after saving: a new document")
    if prompt is not None:
        press("esc")
    shot1, origin1, path1 = run.shot("step_16_new_document", settle=0.6)
    r.screenshots.append(path1)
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
    shot2, origin2, path2 = run.shot("step_16_reopened", settle=0.8)
    r.screenshots.append(path2)
    after = run.entities()
    r.note(f"entities before saving {len(before)}, after reopening {len(after)} (probe, a note)")

    def drawn_colour(c) -> bool:  # under-constrained blue, fully constrained white, a badge or a dimension on top
        return is_sketch_blue(c) or max(c[:3]) >= 150

    drawn = {}
    for eid, (kind, pts) in shapes_mm.items():
        screen = [run.at(*q) for q in pts]
        if kind == "line":
            drawn[eid] = coverage(shot2, origin2, screen[0], screen[1], predicate=drawn_colour)
        else:
            drawn[eid] = samples_blue(shot2, origin2, screen, 2, drawn_colour)
    poor = {eid: round(v, 2) for eid, v in drawn.items() if v < 0.8}
    r.check(bool(drawn) and not poor, f"every entity of the saved sketch is drawn where it was in the sketch after reopening ({len(drawn)} entities looked for at their saved positions in mm; under 0.8 of their points drawn: {poor})")
    # an edit, then Ctrl+N: the prompt
    run.click_at(run.away())  # the canvas takes the keyboard (the command line strip had it)
    press("l")
    run.wait_tool("line")
    edit_a, edit_b = run.canvas_point(0.06, 0.14), run.canvas_point(0.18, 0.08)  # the camera of the reopened sketch is its own: a free corner of the canvas
    edit_box = [min(edit_a[0], edit_b[0]) - 12, min(edit_a[1], edit_b[1]) - 12, abs(edit_a[0] - edit_b[0]) + 24, abs(edit_a[1] - edit_b[1]) + 24]
    shot_e, origin_e = run.app.screenshot()
    blue_before = lattice_fraction(shot_e, origin_e, edit_box, is_sketch_blue, 1)
    run.click_at(edit_a)
    run.click_at(edit_b)
    press("esc")
    pyautogui.hotkey("ctrl", "n")
    prompt = _find_dialog("Unsaved changes", timeout=4.0)
    if prompt is None:
        r.check(False, "no unsaved-changes prompt after the edit")
    else:
        region = (prompt.left, prompt.top, prompt.width, prompt.height)
        _image, _iorigin, path = run.shot_region("step_16_prompt", region, settle=0.3)
        r.screenshots.append(path)
        text = run.box_message("unsaved_changes")
        r.check(text_matches(text, "Save changes to", 0.75), f"the unsaved-changes prompt asks ('{text[:80]}')")
        cancel = run.control("unsaved_changes_cancel", within="unsaved_changes")
        if cancel is not None:
            run.click_control(cancel)
        r.check(cancel is not None, "clicked Cancel (found through UI Automation)")
        time.sleep(0.8)
        shot_c, origin_c, path_c = run.shot("step_16_after_cancel", settle=0.5)
        r.screenshots.append(path_c)
        blue_after = lattice_fraction(shot_c, origin_c, edit_box, is_sketch_blue, 1)
        finish_lit = fraction_near(crop(shot_c, origin_c, run.toolbar().get("finish") or [0, 0, 1, 1]).convert("RGB"), ACCENT, 30)
        r.check(_find_dialog("Unsaved changes", timeout=1.0) is None and blue_after >= blue_before + 0.01 and finish_lit > 0.15, f"Cancel kept the document: the sketch is still open (Finish Sketch showing, {finish_lit:.2f} accent) with the new line (sketch blue over {blue_before:.3f} of the edit's area before, {blue_after:.3f} after)")
    finish = run.toolbar().get("finish")
    if not finish:
        r.check(False, "no Finish Sketch button")
        return
    run.click_rect(finish)
    run.wait_sketch(False)
    time.sleep(0.8)
    shot3, origin3, path3 = run.shot("step_16_finished", settle=0.6)
    r.screenshots.append(path3)
    accent = fraction_near(crop(shot3, origin3, finish).convert("RGB"), ACCENT, 30)
    tabs = run.tab_names()
    r.check(accent < 0.15 and "Solid" in tabs, f"Finish Sketch: the button is gone and the Solid tab is back (accent fraction {accent:.2f} where it was; its tabs: {tabs})")
    confirm_rows(run.results, 16)


ALL_STEPS ={0: step_0, 1: step_1, 2: step_2, 3: step_3, 4: step_4, 5: step_5, 6: step_6, 7: step_7, 8: step_8, 9: step_9, 10: step_10, 11: step_11, 12: step_12, 13: step_13, 14: step_14, 15: step_15, 16: step_16}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Phase 2 chunk 4 hands-on check")
    parser.add_argument("--steps", default="", help="comma-separated steps to run (default: 0 to 16; step 0 always runs first)")
    parser.add_argument("--no-countdown", action="store_true")
    args = parser.parse_args(argv)
    if args.no_countdown:
        no_start_wait()  # the idle-input wait skipped: its caller waited (--all) or a test (decision 215, M-H)
    wanted = [int(s) for s in args.steps.split(",") if s.strip()] or list(ALL_STEPS)
    if 0 not in wanted:
        wanted = [0, *wanted]
    wanted = [n for n in wanted if n in ALL_STEPS]
    fresh_out_dir(OUT_DIR)  # the report folder and this chunk's earlier hands-on candidates cleared
    results: list[Result] = []
    notes: list[str] = []
    screen = pyautogui.size()
    notes.append(f"Screen {screen.width} x {screen.height}; pyautogui fail-safe on (top-left corner aborts).")
    notes.append("Confirm rows are NEEDS-HUMAN by design: " + CONFIRM_TEXT + ".")
    notes.append("The app is launched without --sample; step 0 opens the sketch and zooms in, and each step takes its own geometry back with Ctrl+Z at the start of the next, except steps 13 to 15, whose geometry step 16 saves and reopens.")
    try:
        app = App([], "plain")
        try:
            app.wait_ready()
            start_input(app, notes)  # the input guard on (KB B10)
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
            unguard_input()
    except OutsideApp as exc:
        notes.append(f"STOPPED by the input guard: {exc}.")
    except pyautogui.FailSafeException:
        notes.append("ABORTED by the mouse fail-safe (top-left corner).")
    report = write_report(results, notes, OUT_DIR, "Phase 2 chunk 4 (p2c4)")
    print(f"report: {report}")
    for r in results:
        print(f"step {r.step}: {r.verdict}")
    return 0


_ = (ACCENT, CANVAS_BG, fraction_near, statistics, tempfile, np, circle_coverage, is_green, is_selected_fill, lattice_fraction, lattice_median, click_lowest_word, soft_invert, text_only)  # kept importable for the later steps


if __name__ == "__main__":
    sys.exit(main())
