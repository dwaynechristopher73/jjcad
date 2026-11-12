"""Phase 2 chunk 3 hands-on steps (docs/PHASE2-PLAN.md, "Hands-on steps
(p2c3)", as amended by the chunk's decisions: step 2's duplicate dimension
is created driven after the dialog's Create driven and opens no box; step 6's Radius is
chosen by right-click after the circle is picked), performed with real
mouse and keyboard input and judged from screenshot pixels and OCR; the
Confirm (section 15) rows are reported as NEEDS-HUMAN with "confirm
against Fusion if available, else accept the stated expectation". The
probe (``JJCAD_HANDSON_RECTS``) only says where things are; every verdict
comes from the screenshots.

Run with ``python tools/handson_check.py --chunk p2c3`` (``--steps 1,2`` for
some steps; step 0 draws the rectangle and the circle the others use, so it
always runs first; the idle-input wait first, decision 215). The report goes to
``handson_out/p2c3/REPORT.md``.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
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
    Result,
    save_path,
    start_input,
    text_matches,
    unguard_input,
    write_report,
)
from handson.p2c1 import SketchRun as _SketchRun, _click_word, _find_dialog, blue_bbox, blue_near, coverage, is_sketch_blue, part_fill
from handson.p2c2 import circle_coverage, is_badge_grey

OUT_DIR = OUT_ROOT / "p2c3"
REPO = Path(__file__).resolve().parents[2]

STEPS = [
    (0, "Setup (the script draws the geometry): Create Sketch on XY (the sample document), zoom out three notches, press-drag a rectangle with R, two clicks for a circle with C, Esc."),
    (1, "Press D, click the top rectangle side, move the cursor straight up and click: a dimension appears with its text, and a text box opens over it with the value selected."),
    (2, "Type 60 and press Enter: the rectangle widens on screen, the text reads 60 (OCR of the dimension text). Press D, click the same side, move the cursor up and to the right at a slant and click: a horizontal extent would duplicate the length, so the over-constraint dialog asks; Create driven makes the new dimension in parentheses (driven), with no value box. Press Esc: the Dimension tool is gone."),
    (3, "Double-click the 60 dimension text, type s, l, d, x then Backspace four times: the letters appear in the box and vanish, no tool or search opened (toolbar unchanged, no search box). Press Esc: the box closes and the text still reads 60."),
    (4, "Click Change Parameters, click Add, type width, Tab, type 2 in, Enter: the row's Value shows 50.8, the design's millimetres (chunk 6b item F16). OK closes the Parameters dialog (it holds the window while open, chunk 6b item F10). Double-click the 60 dimension, type width / 2, Enter: the side is 25.4 mm (dimension text reads fx: 25.4); Change Parameters again: the Model Parameters row for d1 shows the expression."),
    (5, "Change width to 3 in in the table: its Value reads 76.2, the design's millimetres (chunk 6b item F16), and the driven d2 row reads (38.1) with it (chunk 6b item F13); OK: the rectangle has grown on screen without touching the sketch (the dimension reads fx: 38.1)."),
    (6, "Press D, click the circle, click to place: a diameter dimension; type 8, Enter. Press D, click the circle again, right-click, choose Radius, click to place: the over-constraint dialog asks (already sized); Create driven shows it in parentheses as a radius."),
    (7, "Press L, click a start point, type 30 (the digits appear in the length box with no click), press Tab (a padlock appears beside 30), move the cursor around (the length stays 30, the angle follows), click: a 30 mm line with a driving dimension. Press L again, click two points without typing: a line with no dimension. Esc."),
    (8, "Every chunk 1 drawing tool again with typed values: Line with 30, Tab, 45, Tab (length and angle both locked, a 30 mm line at 45 degrees with two dimensions); 2-Point Rectangle with 40, Tab, 25 (width and height dimensions, 40 x 25 by projected corners); Center Diameter Circle with 12 (a diameter dimension reading 12); the press-drag tangent arc from a line end with 10 typed during the drag (a radius dimension reading 10). After each, Esc exits the tool and the typed dimensions stay."),
    (9, "Right-click Sketch1 in the Browser, click Show Dimensions: the finished sketch's dimensions are drawn (reference 10.2: off until turned on, saved with the file). Press Ctrl+S then Ctrl+N: no prompt (nothing changed since save). Reopen the file, edit a dimension from outside the sketch, press Ctrl+N: the prompt appears; click Don't Save: a new document opens."),
    (10, "Confirm actions (section 15): drag the 60 text to a new place (U28); type 3/8 in into a dimension (U29, reads 9.525); type -5 into a dimension (refused, the box stays open); draw a second circle and dimension the two circles: centre to centre by default."),
]
STEP_TEXT = dict(STEPS)
CONFIRM = [
    ("U30", 1, "Sketch Dimension has no dialog: everything is on the canvas (the value box over the text, the overrides in the right-click list)"),
    ("U31", 1, "Edit dimension when created is on by default (the box opened at once); Scale entire sketch on first dimension is off and not built (the sketch did not rescale in step 2)"),
    ("U27", 1, "the dimension's value is pre-selected when the box opens; Esc keeps the measured value; letter keys type into the focused box (step 3); a point + line dimension is by the two picks"),
    ("U26", 2, "the over-constraint dialog's exact wording is JJ CAD's plain English (Fusion shows a dialog and creates the dimension driven on acceptance, reference 9.3)"),
    ("U9", 7, "the first value box is highlighted (focused, the value selected) as soon as the first point is placed; Esc with a typed uncommitted entry exits the tool and discards the rubber band (performed in step 7)"),
    ("U10", 7, "Shift+Tab goes back a box (performed in step 7); the spacebar does not repeat the last command (not built)"),
    ("U28", 10, "dragging a dimension's text repositions it"),
    ("U29", 10, "3/8 in reads as three eighths of an inch (9.525 mm); bare numbers are in the document unit"),
    ("Negative values", 10, "a negative or zero distance, radius or diameter is refused in plain English (a JJ CAD departure, no Fusion source either way)"),
    ("Two circles", 10, "two circles picked for a dimension measure centre to centre by default (Pick Circle/Arc Tangent gives edge to edge); reference 10.1 has no row for the pair"),
]
CONFIRM_TEXT = "confirm against Fusion if available, else accept the stated expectation"
OVERCONSTRAIN_WORDS = "would over-constrain the sketch"
OVER_CONSTRAINED_TITLE = "Over-constrained dimension"


def answer_over_constrained(run: SketchRun, r: Result, name: str, button: str = "Create") -> bool:
    """The over-constraint dialog (reference 9.3, Dwayne's finding 1): wait for it, read its question and its
    buttons through UI Automation (chunk 6 item T3), click the named button for real, see it close; its grab is
    compared with its hands-on golden (``Run.shot_region``)."""
    dialog = _find_dialog(OVER_CONSTRAINED_TITLE, timeout=5.0)
    if dialog is None:
        r.check(False, "the over-constraint dialog did not appear")
        return False
    region = (dialog.left, dialog.top, dialog.width, dialog.height)
    _dshot, _dorigin, dpath = run.shot_region(name, region, settle=0.4)
    r.screenshots.append(dpath)
    text = run.box_message("over_constrained")
    r.check(text_matches(text, OVERCONSTRAIN_WORDS, 0.6) and text_matches(text, "driven (reference) dimension instead", 0.6), f"the dialog asks in plain English ('{text[:120]}')")
    create = run.control("over_constrained_create_driven", within="over_constrained")
    cancel = run.control("over_constrained_cancel", within="over_constrained")
    create_name, cancel_name = (create.name if create is not None else ""), (cancel.name if cancel is not None else "")
    r.check(text_matches(create_name, "Create driven", 0.7) and text_matches(cancel_name, "Cancel", 0.7), f"the buttons read Create driven and Cancel ('{create_name}', '{cancel_name}')")
    target = cancel if button == "Cancel" else create
    if target is not None:
        run.click_control(target)
    clicked = target is not None
    r.check(clicked, f"clicked {button} (found through UI Automation)")
    time.sleep(0.6)
    r.check(_find_dialog(OVER_CONSTRAINED_TITLE, timeout=1.0) is None, "the dialog closed")
    return clicked


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


class SketchRun(_SketchRun):
    def __init__(self, app: App, results: list[Result]) -> None:
        super().__init__(app, results)
        self.out_dir = OUT_DIR
        self.rect: tuple[tuple[int, int], tuple[int, int]] | None = None  # the rectangle's drag corners (screen)
        self.circle: tuple[tuple[int, int], int] | None = None
        self.ppm: float | None = None  # screen pixels per sketch millimetre, from a typed value and the probe's positions
        self.saved: Path | None = None

    # -- the probe (positions only) -------------------------------------------------------------
    def dimensions(self) -> dict[str, list[int]]:
        return (self.sketch() or {}).get("dimensions") or {}

    def dimension_label(self, did: str) -> str:
        """What the app says it draws for a dimension (a note beside the pixel verdict, never the verdict)."""
        return ((self.sketch() or {}).get("dimension_texts") or {}).get(did, "")

    def entities(self) -> dict:
        return (self.sketch() or {}).get("entities") or {}

    def value_boxes(self) -> list[dict]:
        return self.app.read().get("value_boxes") or []

    def value_box(self, purpose_prefix: str = "") -> dict | None:
        for box in self.value_boxes():
            if box.get("purpose", "").startswith(purpose_prefix):
                return box
        return None

    def wait_box(self, purpose_prefix: str, present: bool = True, timeout: float = 4.0) -> dict | None:
        deadline = time.time() + timeout
        while time.time() < deadline:
            box = self.value_box(purpose_prefix)
            if (box is not None) == present:
                return box
            time.sleep(0.05)
        return self.value_box(purpose_prefix)

    def wait_dimension_count(self, count: int, timeout: float = 4.0) -> dict[str, list[int]]:
        deadline = time.time() + timeout
        while time.time() < deadline:
            dims = self.dimensions()
            if len(dims) >= count:
                return dims
            time.sleep(0.05)
        return self.dimensions()

    def parameters(self) -> dict | None:
        return self.app.read().get("parameters")

    def top_side(self) -> tuple[tuple[int, int], tuple[int, int]]:
        """The rectangle's top side on screen now (the line whose two ends share the smallest y), from the probe."""
        best = None
        for info in self.entities().values():
            if info.get("type") != "line":
                continue
            s, e = tuple(info["points"]["start"]), tuple(info["points"]["end"])
            if abs(s[1] - e[1]) <= 3 and abs(s[0] - e[0]) > 20 and (best is None or s[1] < best[0][1]):
                best = (s, e)
        if best is None:
            raise RuntimeError("the probe lists no horizontal rectangle side")
        return best

    def circle_now(self, index: int = 0) -> tuple[tuple[int, int], int]:
        circles = [info for info in self.entities().values() if info.get("type") == "circle"]
        info = circles[index]
        c, e = info["points"]["center"], info["points"]["east"]
        return (tuple(c), int(round(math.dist(c, e))))

    # -- readings -----------------------------------------------------------------------------------
    def dimension_text(self, shot: Image.Image, origin, rect, expected: str) -> str:
        """OCR of a 12 px dimension label: the plain crop and a soft-inverted one, several scales; the first match wins."""
        image = crop(shot, origin, rect, pad=10)
        readings: list[str] = []
        for candidate in (image, soft_invert(image)):
            for scale in (3, 4, 6, 8):
                text = ocr(candidate, scale)
                if expected and text_matches(text, expected, 0.6):
                    return text
                readings.append(text)
        return max(readings, key=len) if readings else ""

    def reads(self, r: Result, shot: Image.Image, origin, did: str, expected: str, what: str = "") -> bool:
        """The verdict on a label's text: OCR when it reads; else the glyph pixels are
        checked and the reading is left to the human (12 px digits defeat the OCR), with the
        app's own text as a note."""
        rect = self.dimensions().get(did)
        what = what or f"{did} reads {expected}"
        if rect is None:
            r.check(False, f"{what}: no text rectangle for {did}")
            return False
        reading = self.dimension_text(shot, origin, rect, expected)
        if text_matches(reading, expected, 0.6) or (expected.startswith("Ø") and any(text_matches(reading, p + expected[1:], 0.6) for p in ("O", "0"))):
            r.check(True, f"{what} (OCR '{reading}')")
            return True
        drawn = self.text_drawn(shot, origin, rect)
        r.check(drawn, f"{what}: glyphs are drawn in its text rectangle")
        r.human(f"{what}: the OCR could not read the 12 px label (got '{reading}'); the app draws '{self.dimension_label(did)}' there, see the screenshot")
        return drawn

    def text_drawn(self, shot: Image.Image, origin, rect) -> bool:
        """Glyph pixels inside a dimension's text rectangle: light grey, or the
        hover or selection colour when the dimension is highlighted (the lines
        stop at the text's backing, so nothing else is bright in there)."""
        image = crop(shot, origin, rect).convert("RGB")
        count = sum(1 for px in image.getdata() if max(px[:3]) >= 150)
        return count >= 12

    def show_row(self, key: str, tries: int = 10) -> dict | None:
        """Wheel over the table until the row's cells are wholly on screen, as a
        user scrolls a long table (the probe lists a cell only when it is)."""
        panel = self.parameters() or {}
        rect = panel.get("rect")
        if not rect:
            return None
        x, y = rect[0] + rect[2] // 2, rect[1] + int(rect[3] * 0.75)
        pyautogui.moveTo(x, y, duration=0.15)
        pyautogui.scroll(120 * 6)  # to the top first
        time.sleep(0.3)
        for _attempt in range(tries):
            row = ((self.parameters() or {}).get("rows") or {}).get(key)
            if row and row.get("name") and row.get("value") and row.get("expression"):
                return row
            pyautogui.scroll(-120)
            time.sleep(0.3)
        return None

    def cell_text(self, rect) -> str:
        """The Parameters table's cell over the probe's ``rect`` through UI Automation (chunk 6 item T3: every cell of
        ``parameters_tree`` is a TreeItem named by its text); "" when none lies there."""
        cell = self.control_at("parameters_tree", rect, kind="TreeItem")
        return cell.name if cell is not None else ""

    def box_text(self, shot: Image.Image, origin, box: dict, expected: str) -> str:
        """A value box's text through UI Automation (chunk 6 item T3: a field's value is read as Windows reports it, not
        by OCR): the ``value_box`` field over the probe's rectangle; ``shot``, ``origin`` and ``expected`` stay for the
        callers, whose views the hands-on goldens check."""
        field = self.control_at("value_box", box["rect"], kind="Edit")
        return field.text if field is not None else ""

    def button_highlighted(self, shot: Image.Image, origin, command_id: str) -> bool:
        rect = self.button(command_id)
        if not rect:
            return False
        return fraction_near(crop(shot, origin, rect).convert("RGB"), ACCENT, 30) > 0.15

    def lit_buttons(self, shot: Image.Image, origin) -> list[str]:
        """The commands whose icon on the row is drawn in the accent colour (a running tool's own icon; a tool run from
        a panel's drop-down lights none, U34)."""
        return [cid for cid, rect in (self.toolbar().get("buttons") or {}).items() if rect and fraction_near(crop(shot, origin, rect).convert("RGB"), ACCENT, 30) > 0.15]

    def toolbar_crop(self, shot: Image.Image, origin) -> Image.Image:
        rects = [r for r in (self.toolbar().get("buttons") or {}).values() if r]
        x0, y0 = min(r[0] for r in rects), min(r[1] for r in rects)
        x1, y1 = max(r[0] + r[2] for r in rects), max(r[1] + r[3] for r in rects)
        return crop(shot, origin, [x0, y0, x1 - x0, y1 - y0]).convert("RGB")

    def line_pixel_length(self, shot: Image.Image, origin, start, end) -> tuple[float, bool]:
        """How much of start-end is drawn in the sketch colour, and whether the colour stops just past the end."""
        cov = coverage(shot, origin, start, end)
        dx, dy = end[0] - start[0], end[1] - start[1]
        n = math.hypot(dx, dy) or 1.0
        beyond = (round(end[0] + dx / n * 10), round(end[1] + dy / n * 10))
        return cov, not blue_near(shot, origin, beyond, 1)


def soft_invert(image: Image.Image, low: int = 60, high: int = 216, pad: int = 14) -> Image.Image:
    """Dark text on white for the OCR: the canvas background goes white, the glyphs black, antialiasing kept."""
    arr = np.asarray(image.convert("RGB"), dtype=np.float32).min(axis=2)
    grey = 255 - np.clip((arr - low) * 255.0 / (high - low), 0, 255)
    out = Image.fromarray(grey.astype(np.uint8), "L")
    page = Image.new("L", (out.width + 2 * pad, out.height + 2 * pad), 255)
    page.paste(out, (pad, pad))
    return page


def text_only(image: Image.Image, lower: int = 185, pad: int = 10) -> Image.Image:
    """Only the light pixels (the glyphs), black on white, for the OCR of a value box."""
    arr = np.asarray(image.convert("RGB"), dtype=np.int16).min(axis=2)
    grey = np.where(arr >= lower, 0, 255).astype(np.uint8)
    out = Image.fromarray(grey, "L")
    page = Image.new("L", (out.width + 2 * pad, out.height + 2 * pad), 255)
    page.paste(out, (pad, pad))
    return page


def click_lowest_word(image: Image.Image, origin, word: str) -> bool:
    """Click the lowest OCR word equal to ``word`` (a button under a message that repeats the word)."""
    from handson.driver import ocr_words

    boxes = [(x, y, w, h) for text, (x, y, w, h) in ocr_words(image, 2) if _alnum_local(text) == _alnum_local(word)]
    if not boxes:
        return False
    x, y, w, h = max(boxes, key=lambda b: b[1])
    pyautogui.moveTo(origin[0] + x + w // 2, origin[1] + y + h // 2, duration=0.2)
    pyautogui.click()
    return True


def _alnum_local(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())




def confirm_rows(results: list[Result], step: int) -> None:
    for code, at_step, text in CONFIRM:
        if at_step == step:
            r = Result(f"Confirm {code}", f"after step {step}", text)
            r.human(CONFIRM_TEXT)
            results.append(r)


def mid(a, b) -> tuple[int, int]:
    return ((a[0] + b[0]) // 2, (a[1] + b[1]) // 2)


def clear_place_on(circle: dict, others_info: list[dict]) -> tuple[int, int]:
    """The place on a circle, of eight round it, farthest from every other entity's points the probe gives: a point
    picks before a curve (KB A11), so a pick where another entity's end touches the circle picks that end (the whole
    run after F12 put the 40 x 25 rectangle's corner on the 12 mm circle's east point, and the dimension went to it)."""
    c, e = circle["points"]["center"], circle["points"]["east"]
    radius = math.dist(c, e)
    others = [p for info in others_info for p in (info.get("points") or {}).values()]
    places = [(round(c[0] + radius * math.cos(math.radians(a))), round(c[1] - radius * math.sin(math.radians(a)))) for a in range(0, 360, 45)]
    return max(places, key=lambda place: min((math.dist(place, p) for p in others), default=0.0))


def typed(text: str) -> None:
    pyautogui.typewrite(text, interval=0.04)
    time.sleep(0.25)


def press(key: str, times: int = 1) -> None:
    for _ in range(times):
        pyautogui.press(key)
        time.sleep(0.2)


def dimension_rect_by_text(run: SketchRun, shot, origin, expected: str) -> tuple[str, list[int]] | None:
    """The dimension whose drawn text OCR-matches ``expected`` (positions from the probe, the reading from pixels)."""
    for did, rect in run.dimensions().items():
        if text_matches(run.dimension_text(shot, origin, rect, expected), expected, 0.6):
            return did, rect
    return None


# ---------------------------------------------------------------------------
# steps
# ---------------------------------------------------------------------------


def step_0(run: SketchRun) -> None:
    r = run.begin("0", "Create Sketch, XY; zoom out; R press-drag a rectangle; C a circle", STEP_TEXT[0])
    run.click_toolbar_button("sketch.create")
    planes = run.app.wait_for("origin_planes", True, timeout=4.0) or {}
    run.click_at(planes["XY"])
    run.wait_sketch(True)
    time.sleep(0.4)
    run.wheel(-3, at=run.canvas_point(0.5, 0.5))
    time.sleep(0.4)
    shot0, origin0, path0 = run.shot("step_00_sketch", settle=0.8)
    r.screenshots.append(path0)
    bbox, fill = part_fill(run.canvas_crop(shot0, origin0))
    r.check(bbox is not None and fill > 0.7, f"the view looks straight down (silhouette fill {fill:.2f})")
    r0, r1 = run.canvas_point(0.10, 0.34), run.canvas_point(0.36, 0.58)
    press("r")
    time.sleep(0.2)
    run.drag(r0, r1, steps=8)
    time.sleep(0.3)
    press("esc")
    centre, radius = run.canvas_point(0.20, 0.80), 30
    press("c")
    run.click_at(centre)
    run.click_at((centre[0] + radius, centre[1]))
    press("esc")
    time.sleep(0.3)
    pyautogui.moveTo(*run.canvas_point(0.60, 0.10), duration=0.2)
    shot, origin, path = run.shot("step_00_drawn", settle=0.6)
    r.screenshots.append(path)
    corners = [r0, (r1[0], r0[1]), r1, (r0[0], r1[1])]
    for p, q in zip(corners, corners[1:] + corners[:1]):
        r.check(coverage(shot, origin, p, q) >= 0.7, f"rectangle side {p}-{q} drawn")
    r.check(circle_coverage(shot, origin, centre, radius, 2) >= 0.8, "circle drawn")
    run.rect, run.circle = (r0, r1), (centre, radius)
    r.check(len(run.entities()) == 5, f"the probe lists 5 entities ({sorted(run.entities())}); positions only")
    r.check(not run.value_boxes(), "no value box is open with no tool running")


def step_1(run: SketchRun) -> None:
    r = run.begin("1", "D, click the top side, move straight up, click", STEP_TEXT[1])
    s, e = run.top_side()
    m = mid(s, e)
    press("d")
    time.sleep(0.2)
    run.click_at(m)
    target = (m[0], m[1] - 48)
    pyautogui.moveTo(*target, duration=0.3)
    time.sleep(0.3)
    run.click_at(target)
    dims = run.wait_dimension_count(1)
    box = run.wait_box("dimension:")
    shot, origin, path = run.shot("step_01_dimension_and_box", settle=0.7)
    r.screenshots.append(path)
    r.check(len(dims) == 1, f"one dimension is in the sketch ({list(dims)}; positions only)")
    if dims:
        rect = next(iter(dims.values()))
        r.check(run.text_drawn(shot, origin, rect) or box is not None, "the dimension's text is drawn (light-grey glyphs in its rectangle; the box may cover it)")
    if box is None:
        r.check(False, "no value box opened on placement")
        return
    r.check(box["purpose"].startswith("dimension:") and box["focused"], f"the box is the dimension's and holds the keyboard ({box['purpose']})")
    r.check(box["selected"] == box["text"] and box["text"] != "", f"the value is pre-selected ('{box['text']}')")
    field = crop(shot, origin, box["rect"]).convert("RGB")
    r.check(fraction_near(field, ACCENT, 40) > 0.04, "the selected value is highlighted in the box (selection-colour pixels)")
    reading = run.box_text(shot, origin, box, box["text"])
    r.check(text_matches(reading, box["text"], 0.6), f"the box on screen reads the measured width (UI Automation '{reading}', probe text '{box['text']}')")
    r.check(fraction_near(field, CANVAS_BG, 10) < 0.5, "the box is drawn over the canvas (not the canvas background)")
    if dims:
        did0 = next(iter(dims))
        r.check(abs((box["rect"][0] + box["rect"][2] // 2) - (dims[did0][0] + dims[did0][2] // 2)) <= 30 and abs((box["rect"][1] + box["rect"][3] // 2) - (dims[did0][1] + dims[did0][3] // 2)) <= 30, "the box opened over the dimension's text, not in the middle of the canvas")
    try:
        width_px = math.dist(s, e)
        run.ppm = width_px / float(box["text"])
        r.note(f"scale from the measured width: {run.ppm:.3f} px per mm ({width_px:.0f} px for {box['text']} mm)")
    except ValueError:
        pass
    confirm_rows(run.results, 1)


def step_2(run: SketchRun) -> None:
    r = run.begin("2", "type 60, Enter; D, the same side, a slanted placement; Esc", STEP_TEXT[2])
    s0, e0 = run.top_side()
    typed("60")
    press("enter")
    time.sleep(0.6)
    box = run.wait_box("dimension:", present=False)
    r.check(box is None, "the value box closed on Enter")
    pyautogui.moveTo(*run.canvas_point(0.60, 0.10), duration=0.2)
    shot, origin, path = run.shot("step_02_sixty", settle=0.7)
    r.screenshots.append(path)
    s1, e1 = run.top_side()
    r.check(math.dist(s1, e1) > math.dist(s0, e0) + 8, f"the rectangle widened on screen ({math.dist(s0, e0):.0f} px to {math.dist(s1, e1):.0f} px between the top corners)")
    r.check(coverage(shot, origin, s1, e1) >= 0.7, "the wider top side is drawn")
    run.ppm = math.dist(s1, e1) / 60.0
    r.note(f"scale: {run.ppm:.3f} px per mm")
    run.reads(r, shot, origin, "d1", "60", "the dimension text reads 60")
    # a second dimension on the same side: a horizontal extent duplicates the length (its text well clear of d1's)
    m = mid(s1, e1)
    press("d")
    time.sleep(0.2)
    run.click_at(m)
    target = (m[0] + 80, m[1] - 100)
    pyautogui.moveTo(*target, duration=0.3)
    time.sleep(0.3)
    run.click_at(target)
    answer_over_constrained(run, r, "step_02_dialog", "Create")
    dims = run.wait_dimension_count(2)
    shot2, origin2, path2 = run.shot("step_02_driven_duplicate", settle=0.6)
    r.screenshots.append(path2)
    r.check("over-constrain" not in run.status_text(shot2, origin2).lower(), "no status-bar warning any more (the dialog replaced it)")
    r.check(len(dims) == 2, f"a second dimension was created ({list(dims)})")
    r.check(run.value_box("dimension:") is None, "no value box opened for the driven dimension")
    new_id = [d for d in dims if d != "d1"]
    if new_id:
        run.driven_id = new_id[0]  # step 5 reads its row in the Parameters dialog (F13)
        run.reads(r, shot2, origin2, new_id[0], "(60)", "the new dimension is shown in parentheses (driven)")
    press("esc")
    time.sleep(0.4)
    shot3, origin3, path3 = run.shot("step_02_after_esc", settle=0.5)
    r.screenshots.append(path3)
    r.check((run.sketch() or {}).get("tool") in (None, ""), "the Dimension tool is gone (probe)")
    r.check(not run.button_highlighted(shot3, origin3, "sketch.dimension"), "the Sketch Dimension button is no longer highlighted")
    r.check(len(new_id) >= 1, "the duplicate was identified")
    confirm_rows(run.results, 2)


def step_3(run: SketchRun) -> None:
    r = run.begin("3", "double-click the 60 text; type s l d x; Backspace x4; Esc", STEP_TEXT[3])
    shot0, origin0 = run.app.screenshot()
    did, rect = "d1", run.dimensions().get("d1")
    if rect is None:
        r.check(False, "no d1 text rectangle to double-click")
        return
    run.reads(r, shot0, origin0, did, "60", "the text reads 60 before the edit")
    pyautogui.moveTo(rect[0] + rect[2] // 2, rect[1] + rect[3] // 2, duration=0.25)
    pyautogui.click(clicks=2, interval=0.12)
    box = run.wait_box("dimension:")
    if box is None:
        r.check(False, "the double-click did not open the value box")
        return
    before = run.toolbar_crop(shot0, origin0)
    typed("sldx")
    box2 = run.value_box("dimension:")
    shot1, origin1, path1 = run.shot("step_03_letters", settle=0.5)
    r.screenshots.append(path1)
    reading = run.box_text(shot1, origin1, box2 or box, "sldx")
    r.check(box2 is not None and box2["text"] == "sldx", f"the letters went into the box (probe text '{(box2 or {}).get('text')}', UI Automation '{reading}')")
    r.check(text_matches(reading, "sldx", 0.5), f"the box on screen shows the letters ('{reading}')")
    r.check(run.app.read().get("command_search") is None, "no command search opened")
    r.check((run.sketch() or {}).get("tool") in (None, ""), "no tool started")
    after = run.toolbar_crop(shot1, origin1)
    unchanged = before.size == after.size and fraction_near(Image.fromarray(np.abs(np.asarray(before, dtype="int16") - np.asarray(after, dtype="int16")).astype("uint8")), (0, 0, 0), 12) > 0.97
    r.check(unchanged, "the toolbar is unchanged (no tool letter taken as a command)")
    press("backspace", 4)
    box3 = run.value_box("dimension:")
    r.check(box3 is not None and box3["text"] == "", f"Backspace x4 emptied the box (probe text '{(box3 or {}).get('text')}')")
    press("esc")
    time.sleep(0.4)
    shot2, origin2, path2 = run.shot("step_03_after_esc", settle=0.5)
    r.screenshots.append(path2)
    r.check(run.value_box("dimension:") is None, "Esc closed the box")
    r.check((run.sketch() or {}) != {}, "the sketch is still open")
    run.reads(r, shot2, origin2, did, "60", "the text still reads 60")


def ok_parameters(run) -> bool:
    """OK on the Parameters dialog (chunk 6b item F10): it applies what waits and closes; the dialog holds the window
    while it is open, so a step closes it before it works on the canvas. False when it did not close."""
    ok = (run.app.read().get("parameters") or {}).get("ok")
    if not ok:
        return False
    run.click_rect(ok)
    return run.app.wait_for("parameters", False, timeout=3.0) is None


def step_4(run: SketchRun) -> None:
    r = run.begin("4", "Change Parameters; Add, width, Tab, 2 in, Enter; the 60 dimension = width / 2", STEP_TEXT[4])
    if not run.click_toolbar_button("parameters.change"):  # past the 1366 px window's scrolled Sketch row (T3D)
        return
    panel = run.app.wait_for("parameters", True, timeout=4.0)
    shot0, origin0, path0 = run.shot("step_04_panel", settle=0.7)
    r.screenshots.append(path0)
    if panel is None:
        r.check(False, "the Change Parameters dialog did not appear")
        return
    auto = run.control_text("parameters_auto")
    groups = [c.name for c in run.controls_named("parameters_tree", kind="TreeItem") if c.name]
    r.check(text_matches(auto, "Automatic Compute", 0.7) and "User Parameters" in groups, f"the table is on screen (its check box '{auto}', its rows {groups[:8]})")
    r.check((run.sketch() or {}) != {}, "the sketch stays open behind the Parameters dialog")
    run.click_rect(panel["add"])
    time.sleep(0.4)
    typed("width")
    press("tab")
    time.sleep(0.3)
    typed("2 in")
    press("enter")
    time.sleep(0.8)
    row = run.show_row("user:width")
    shot1, origin1, path1 = run.shot("step_04_width_row", settle=0.6)
    r.screenshots.append(path1)
    if not row or not row.get("value"):
        r.check(False, f"no width row wholly on screen in the table ({list(((run.parameters() or {}).get('rows') or {}))})")
    else:
        reading = run.cell_text(row["value"])
        r.check(text_matches(reading, "50.8", 0.6), f"the Value cell reads 50.8, the design's millimetres ('{reading}', F16)")
        expr = run.cell_text(row["expression"])
        r.note(f"expression cell '{expr}'")
    r.check(ok_parameters(run), "OK closed the Parameters dialog (it holds the window while open, F10)")
    did, rect = "d1", run.dimensions().get("d1")
    if rect is None:
        r.check(False, "no d1 text rectangle to edit")
        return
    pyautogui.moveTo(rect[0] + rect[2] // 2, rect[1] + rect[3] // 2, duration=0.25)
    pyautogui.click(clicks=2, interval=0.12)
    box = run.wait_box("dimension:")
    if box is None:
        r.check(False, "the double-click did not open the value box")
        return
    typed("width / 2")
    press("enter")
    time.sleep(0.8)
    s, e = run.top_side()
    pyautogui.moveTo(*run.canvas_point(0.60, 0.10), duration=0.2)
    shot2, origin2, path2 = run.shot("step_04_half_width", settle=0.7)
    r.screenshots.append(path2)
    r.check(run.value_box("dimension:") is None, "the box closed on Enter")
    if run.ppm:
        r.check(abs(math.dist(s, e) - 25.4 * run.ppm) <= 4, f"the side is 25.4 mm on screen ({math.dist(s, e):.0f} px against {25.4 * run.ppm:.0f} px expected; positions from the probe)")
    cov, ends = run.line_pixel_length(shot2, origin2, s, e)
    r.check(cov >= 0.7 and ends, f"the shorter side is drawn and stops at its end (coverage {cov:.2f})")
    run.reads(r, shot2, origin2, did, "fx: 25.4", "the dimension text reads fx: 25.4")
    if not run.click_toolbar_button("parameters.change") or run.app.wait_for("parameters", True, timeout=4.0) is None:
        r.check(False, "Change Parameters did not open again")
        return
    row = run.show_row(f"model:{did}")
    shot3, origin3, path3 = run.shot("step_04_model_row", settle=0.6)
    r.screenshots.append(path3)
    if row and row.get("expression"):
        reading = run.cell_text(row["expression"])
        r.check(text_matches(reading, "width/2", 0.6), f"the Model Parameters row for {did} shows the expression ('{reading}')")
    else:
        r.check(False, f"the Model Parameters row for {did} could not be scrolled onto the screen ({row})")


def step_5(run: SketchRun) -> None:
    r = run.begin("5", "width = 3 in in the table", STEP_TEXT[5])
    s0, e0 = run.top_side()
    row = run.show_row("user:width")
    if not row or not row.get("expression"):
        r.check(False, "no width row with an Expression cell on screen")
        return
    cell = row["expression"]
    pyautogui.moveTo(cell[0] + cell[2] // 2, cell[1] + cell[3] // 2, duration=0.25)
    pyautogui.click(clicks=2, interval=0.12)
    time.sleep(0.4)
    pyautogui.hotkey("ctrl", "a")
    typed("3 in")
    press("enter")
    time.sleep(0.8)
    row = run.show_row("user:width")
    shot_row, origin_row, path_row = run.shot("step_05_width_row", settle=0.5)
    r.screenshots.append(path_row)
    if row and row.get("value"):
        reading = run.cell_text(row["value"])
        r.check(text_matches(reading, "76.2", 0.6), f"the width row's Value reads 76.2 ('{reading}')")
    else:
        r.check(False, "the width row could not be scrolled onto the screen")
    did = getattr(run, "driven_id", "d2")  # step 2's driven duplicate of the same side, refreshed with the update (F13)
    driven = run.show_row(f"model:{did}")
    if driven and driven.get("value"):
        reading = run.cell_text(driven["value"])
        r.check(text_matches(reading, "(38.1)", 0.6), f"the driven {did} row's Value reads (38.1) with it ('{reading}', F13)")
    else:
        r.check(False, f"the driven {did} row could not be scrolled onto the screen")
    r.check(ok_parameters(run), "OK closed the Parameters dialog, the design behind it updated (F10)")
    s1, e1 = run.top_side()
    pyautogui.moveTo(*run.canvas_point(0.60, 0.10), duration=0.2)
    shot, origin, path = run.shot("step_05_three_inches", settle=0.7)
    r.screenshots.append(path)
    r.check(math.dist(s1, e1) > math.dist(s0, e0) + 8, f"the rectangle grew on screen ({math.dist(s0, e0):.0f} px to {math.dist(s1, e1):.0f} px)")
    if run.ppm:
        r.check(abs(math.dist(s1, e1) - 38.1 * run.ppm) <= 4, f"the side is 38.1 mm ({math.dist(s1, e1):.0f} px against {38.1 * run.ppm:.0f} px expected)")
    cov, ends = run.line_pixel_length(shot, origin, s1, e1)
    r.check(cov >= 0.7 and ends, f"the longer side is drawn and stops at its end (coverage {cov:.2f})")
    r.check((run.sketch() or {}) != {} and run.value_box() is None, "the sketch was not touched (still open, no box)")
    run.reads(r, shot, origin, "d1", "fx: 38.1", "the dimension text reads fx: 38.1")


def step_6(run: SketchRun) -> None:
    r = run.begin("6", "D, the circle, place; 8, Enter; D, the circle, right-click Radius, place", STEP_TEXT[6])
    centre, radius = run.circle_now()
    before = len(run.dimensions())
    press("d")
    time.sleep(0.2)
    run.click_at((centre[0] + radius, centre[1]))
    target = (centre[0] + radius + 40, centre[1] - radius - 30)
    pyautogui.moveTo(*target, duration=0.3)
    time.sleep(0.3)
    run.click_at(target)
    dims = run.wait_dimension_count(before + 1)
    box = run.wait_box("dimension:")
    r.check(len(dims) == before + 1, f"a dimension was placed on the circle ({list(dims)})")
    if box is None:
        r.check(False, "no value box opened")
        return
    typed("8")
    press("enter")
    time.sleep(0.8)
    centre2, radius2 = run.circle_now()
    pyautogui.moveTo(*run.canvas_point(0.60, 0.10), duration=0.2)
    shot, origin, path = run.shot("step_06_diameter_eight", settle=0.7)
    r.screenshots.append(path)
    if run.ppm:
        r.check(abs(radius2 - 4.0 * run.ppm) <= 3, f"the circle's radius is 4 mm on screen ({radius2} px against {4.0 * run.ppm:.0f} px; positions from the probe)")
    r.check(circle_coverage(shot, origin, centre2, radius2, 2) >= 0.7, "the smaller circle is drawn")
    diameter_id = [d for d in run.dimensions() if d not in ("d1", "d2")]
    if diameter_id:
        run.reads(r, shot, origin, diameter_id[0], "Ø8", "the diameter text reads Ø8")
    # a radius on the already sized circle: right-click after the pick, Radius, place
    press("d")
    time.sleep(0.2)
    run.click_at((centre2[0] + radius2, centre2[1]))
    time.sleep(0.3)
    menu = run.right_click((centre2[0] + radius2 + 50, centre2[1] + 40))
    shot1, origin1, path1 = run.shot("step_06_right_click", settle=0.5)
    r.screenshots.append(path1)
    if not menu:
        r.check(False, "the marking menu did not open")
        press("esc")
        return
    item = (menu.get("list") or {}).get("sketch.dimension.radius_diameter")
    if not item:
        r.check(False, f"Radius is not in the context list ({list((menu.get('list') or {}))})")
        press("esc")
        return
    label = ocr_best(crop(shot1, origin1, item, pad=4), "Radius")
    r.check(text_matches(label, "Radius", 0.6), f"the list offers Radius (OCR '{label}')")
    run.click_rect(item)
    time.sleep(0.4)
    target = (centre2[0] + radius2 + 50, centre2[1] + 40)
    pyautogui.moveTo(*target, duration=0.3)
    time.sleep(0.3)
    run.click_at(target)
    answer_over_constrained(run, r, "step_06_dialog", "Create")
    dims = run.wait_dimension_count(before + 2)
    shot2, origin2, path2 = run.shot("step_06_driven_radius", settle=0.7)
    r.screenshots.append(path2)
    r.check(run.value_box("dimension:") is None, "no value box for the driven radius")
    radius_id = [d for d in dims if d not in ("d1", "d2", *diameter_id)]
    if radius_id:
        run.reads(r, shot2, origin2, radius_id[0], "(R4)", "the radius text reads (R4) in parentheses")
    else:
        r.check(False, "no new dimension for the radius")
    press("esc")
    time.sleep(0.3)


def step_7(run: SketchRun) -> None:
    r = run.begin("7", "L, click; type 30; Tab; move; click. L, two clicks. Esc", STEP_TEXT[7])
    before = len(run.dimensions())
    start = run.canvas_point(0.04, 0.63)  # clear canvas under the rectangle's left end; the typed line runs up and right across it
    press("l")
    time.sleep(0.2)
    run.click_at(start)
    pyautogui.moveTo(start[0] + 60, start[1] - 20, duration=0.3)
    time.sleep(0.3)
    boxes = run.wait_box("tool:length")
    shot0, origin0, path0 = run.shot("step_07_boxes", settle=0.5)
    r.screenshots.append(path0)
    if boxes is None:
        r.check(False, "no Length box appeared after the first click")
        press("esc")
        return
    r.check(boxes["focused"] and boxes["selected"] == boxes["text"] != "", f"the Length box has the keyboard with its live value selected ('{boxes['text']}')")
    angle = run.value_box("tool:angle")
    r.check(angle is not None, "an Angle box stands under it")
    caption_label = run.control_at("value_box_caption", boxes["caption"], kind="Text") if boxes.get("caption") else None
    caption = caption_label.text if caption_label is not None else ""
    r.note(f"caption '{caption}'")
    typed("30")
    box = run.value_box("tool:length")
    shot1, origin1, path1 = run.shot("step_07_typed", settle=0.5)
    r.screenshots.append(path1)
    reading = run.box_text(shot1, origin1, box, "30") if box else ""
    r.check(box is not None and box["text"] == "30" and text_matches(reading, "30", 0.6), f"the digits went into the length box with no click (probe '{(box or {}).get('text')}', UI Automation '{reading}')")
    r.check(box is not None and not box["locked"], "not locked before Tab")
    press("tab")
    time.sleep(0.3)
    box = run.value_box("tool:length")
    shot2, origin2, path2 = run.shot("step_07_padlock", settle=0.5)
    r.screenshots.append(path2)
    padlock = (box or {}).get("padlock")
    if padlock:
        glyph = crop(shot2, origin2, padlock).convert("RGB")
        levels = {max(px[:3]) // 24 for px in glyph.getdata()}
        r.check(fraction_near(glyph, CANVAS_BG, 12) < 0.85 and len(levels) >= 3, f"a padlock is drawn beside 30 ({len(levels)} brightness levels in its square)")
    else:
        r.check(False, "no padlock beside the length box after Tab")
    angle = run.value_box("tool:angle")
    r.check(angle is not None and angle["focused"], "the Angle box has the keyboard after Tab")
    angles = []
    for dx, dy in ((80, -10), (40, -70), (90, -40)):
        pyautogui.moveTo(start[0] + dx, start[1] + dy, duration=0.3)
        time.sleep(0.3)
        angles.append((run.value_box("tool:angle") or {}).get("text"))
        length_now = (run.value_box("tool:length") or {}).get("text")
        r.check(length_now == "30", f"the length stays 30 while the cursor moves (probe '{length_now}')")
    r.check(len(set(angles)) >= 2, f"the angle follows the cursor ({angles})")
    shot3, origin3, path3 = run.shot("step_07_moving", settle=0.4)
    r.screenshots.append(path3)
    angle_box = run.value_box("tool:angle")
    reading = run.box_text(shot3, origin3, angle_box, angle_box["text"]) if angle_box else ""
    r.note(f"angle box UI Automation '{reading}' (probe '{(angle_box or {}).get('text')}')")
    end_target = (start[0] + 90, start[1] - 40)
    run.click_at(end_target)
    dims = run.wait_dimension_count(before + 1)
    time.sleep(0.3)
    shot4, origin4, path4 = run.shot("step_07_placed", settle=0.6)
    r.screenshots.append(path4)
    line = None
    for info in run.entities().values():
        if info.get("type") == "line" and math.dist(info["points"]["start"], start) <= 6:
            line = info
    r.check(line is not None, f"the line starts where the first click landed at {start} (probe line starts: {[tuple(i['points']['start']) for i in run.entities().values() if i.get('type') == 'line'][-3:]})")
    if line is not None:
        s, e = tuple(line["points"]["start"]), tuple(line["points"]["end"])
        cov, ends = run.line_pixel_length(shot4, origin4, s, e)
        r.check(cov >= 0.7 and ends, f"the line is drawn from start to end and stops there (coverage {cov:.2f})")
        if run.ppm:
            r.check(abs(math.dist(s, e) - 30 * run.ppm) <= 4, f"it is 30 mm long on screen ({math.dist(s, e):.0f} px against {30 * run.ppm:.0f} px)")
    r.check(len(dims) == before + 1, f"a driving dimension came with it ({list(dims)})")
    if len(dims) == before + 1:
        run.reads(r, shot4, origin4, list(dims)[-1], "30", "its text reads 30")
    fresh = run.value_box("tool:length")
    r.check(fresh is not None and fresh["focused"] and not fresh["locked"], "fresh boxes for the next segment, nothing locked")
    # U9: a typed uncommitted entry, then Esc: the tool exits and the rubber band goes
    typed("25")
    press("esc")
    time.sleep(0.4)
    r.check((run.sketch() or {}).get("tool") in (None, "") and run.value_box() is None, "Esc with a typed entry exits the tool and closes the boxes (U9)")
    r.check(len(run.entities()) == 6, f"no extra line was left ({len(run.entities())} entities)")
    # a line by clicks alone: no dimension (below the rectangle, left of the circle: clear canvas)
    a, b = run.canvas_point(0.03, 0.68), run.canvas_point(0.12, 0.68)
    press("l")
    time.sleep(0.2)
    run.click_at(a)
    # U10: Shift+Tab goes back a box
    typed("12")
    press("tab")
    pyautogui.hotkey("shift", "tab")
    time.sleep(0.3)
    back = run.value_box("tool:length")
    r.check(back is not None and back["focused"] and back["locked"], "Shift+Tab goes back to the Length box, which stays locked (U10)")
    pyautogui.hotkey("ctrl", "a")
    press("backspace")  # the typed value cleared: the cursor rules again
    time.sleep(0.3)
    cleared = run.value_box("tool:length")
    r.check(cleared is not None and not cleared["locked"], "clearing the typed value drops the lock")
    run.click_at(b)
    time.sleep(0.4)
    press("esc")
    time.sleep(0.3)
    shot5, origin5, path5 = run.shot("step_07_plain_line", settle=0.5)
    r.screenshots.append(path5)
    r.check(len(run.dimensions()) == before + 1, f"a line placed by clicks alone has no dimension ({len(run.dimensions())} dimensions, {len(run.entities())} entities)")
    r.check(coverage(shot5, origin5, a, b) >= 0.7, "the plain line is drawn")
    confirm_rows(run.results, 7)


def step_8(run: SketchRun) -> None:
    r = run.begin("8", "L 30 Tab 45 Tab click; R 40 Tab 25 click; C 12 Enter; the tangent arc with 10 typed", STEP_TEXT[8])
    ppm = run.ppm or 1.0
    before_dims, before_entities = len(run.dimensions()), len(run.entities())
    # Line at 45 degrees
    # From here the 30 mm line runs off the canvas's top edge at this zoom, as in every approved picture. Drawn low on
    # the right, where it fits whole, it lay along the canvas's foot in step 9's home view, its texts under the
    # navigation bar, and step 10's dimension between the circles came out level (chunk 6b item N22's third whole run):
    # the place stays until a script pass moves the step's geometry together.
    start = run.canvas_point(0.30, 0.26)
    press("l")
    time.sleep(0.2)
    run.click_at(start)
    pyautogui.moveTo(start[0] + 50, start[1] - 50, duration=0.3)
    time.sleep(0.2)
    typed("30")
    press("tab")
    typed("45")
    press("tab")
    time.sleep(0.3)
    boxes = {b["purpose"]: b for b in run.value_boxes()}
    r.check(boxes.get("tool:length", {}).get("locked") and boxes.get("tool:angle", {}).get("locked"), f"both boxes locked ({[(k, v['text'], v['locked']) for k, v in boxes.items()]})")
    shot0, origin0, path0 = run.shot("step_08_both_locked", settle=0.5)
    r.screenshots.append(path0)
    run.click_at((start[0] + 50, start[1] - 50))
    dims = run.wait_dimension_count(before_dims + 2)
    press("esc")
    time.sleep(0.4)
    shot1, origin1, path1 = run.shot("step_08_line_45", settle=0.6)
    r.screenshots.append(path1)
    expected_end = (round(start[0] + 30 * ppm * math.cos(math.radians(45))), round(start[1] - 30 * ppm * math.sin(math.radians(45))))
    # The part on the canvas is judged, the stop only where the end is on it; the length and the angle are the two
    # dimensions read below. (The canvas's height sets the scale: 7.45 px a millimetre since N22 made it 27 px taller.)
    _cx, cy, _cw, _ch = run.canvas()
    on_canvas = min(1.0, (start[1] - (cy + 6)) / max(1, start[1] - expected_end[1]))
    seen_end = (round(start[0] + (expected_end[0] - start[0]) * on_canvas), round(start[1] + (expected_end[1] - start[1]) * on_canvas))
    cov, ends = run.line_pixel_length(shot1, origin1, start, seen_end)
    if on_canvas < 1.0:
        r.note(f"the line's end {expected_end} lies past the canvas's top edge (y {cy}): {on_canvas:.2f} of the line is on the canvas and judged")
    r.check(cov >= 0.85 and (ends or on_canvas < 1.0), f"a 30 mm line at 45 degrees is drawn from {start} towards {expected_end}, as far as {seen_end} on the canvas, and stops at its end where that is in view (coverage {cov:.2f})")
    r.check(len(dims) == before_dims + 2, f"two dimensions came with it ({list(dims)})")
    if len(dims) == before_dims + 2:
        new_ids = list(dims)[-2:]
        run.reads(r, shot1, origin1, new_ids[0], "30", "the length text reads 30")
        run.reads(r, shot1, origin1, new_ids[1], "45", "the angle text reads 45")
    r.check((run.sketch() or {}).get("tool") in (None, "") and run.value_box() is None, "Esc exited the tool; the dimensions stay")
    # Rectangle 40 x 25
    known_entities = set(run.entities())
    corner = run.canvas_point(0.44, 0.34)
    press("r")
    time.sleep(0.2)
    run.click_at(corner)
    pyautogui.moveTo(corner[0] + 60, corner[1] + 40, duration=0.3)
    time.sleep(0.2)
    typed("40")
    press("tab")
    typed("25")
    time.sleep(0.2)
    run.click_at((corner[0] + 60, corner[1] + 40))
    dims = run.wait_dimension_count(before_dims + 4)
    press("esc")
    time.sleep(0.4)
    shot2, origin2, path2 = run.shot("step_08_rectangle", settle=0.6)
    r.screenshots.append(path2)
    new_lines = [info for eid, info in run.entities().items() if info.get("type") == "line" and eid not in known_entities]
    xs = sorted({p[0] for info in new_lines for p in (info["points"]["start"], info["points"]["end"])})
    ys = sorted({p[1] for info in new_lines for p in (info["points"]["start"], info["points"]["end"])})
    r.check(len(new_lines) == 4 and xs and ys, f"four new lines ({len(new_lines)})")
    if len(new_lines) == 4:
        for info in new_lines:
            p, q = tuple(info["points"]["start"]), tuple(info["points"]["end"])
            r.check(coverage(shot2, origin2, p, q) >= 0.7, f"rectangle side {p}-{q} drawn")
        r.check(abs((xs[-1] - xs[0]) - 40 * ppm) <= 4 and abs((ys[-1] - ys[0]) - 25 * ppm) <= 4, f"40 x 25 mm by projected corners ({xs[-1] - xs[0]} x {ys[-1] - ys[0]} px against {40 * ppm:.0f} x {25 * ppm:.0f})")
    r.check(len(dims) == before_dims + 4, f"width and height dimensions came with it ({list(dims)})")
    if len(dims) == before_dims + 4:
        new_ids = list(dims)[-2:]
        run.reads(r, shot2, origin2, new_ids[0], "40", "the width text reads 40")
        run.reads(r, shot2, origin2, new_ids[1], "25", "the height text reads 25")
    # Circle, diameter 12 by Enter
    centre = run.canvas_point(0.40, 0.74)
    press("c")
    time.sleep(0.2)
    run.click_at(centre)
    pyautogui.moveTo(centre[0] + 30, centre[1] - 10, duration=0.3)
    time.sleep(0.2)
    typed("12")
    press("enter")
    dims = run.wait_dimension_count(before_dims + 5)
    press("esc")
    time.sleep(0.4)
    shot3, origin3, path3 = run.shot("step_08_circle", settle=0.6)
    r.screenshots.append(path3)
    radius = 6 * ppm
    r.check(circle_coverage(shot3, origin3, centre, radius, 2) >= 0.7, f"a circle of radius 6 mm ({radius:.0f} px) is drawn round the centre clicked")
    r.check(not blue_near(shot3, origin3, (round(centre[0] + radius * 1.6), centre[1]), 1), "nothing drawn well outside the typed radius")
    r.check(len(dims) == before_dims + 5, f"a diameter dimension came with it ({list(dims)})")
    if len(dims) == before_dims + 5:
        run.reads(r, shot3, origin3, list(dims)[-1], "Ø12", "its text reads Ø12")
    # The tangent arc with 10 typed during the drag
    a, b = run.canvas_point(0.06, 0.66), run.canvas_point(0.06 + 0.0, 0.66)
    a = run.canvas_point(0.05, 0.64)
    b = (a[0] + round(20 * ppm), a[1])
    press("l")
    time.sleep(0.2)
    run.click_at(a)
    run.click_at(b)
    time.sleep(0.3)
    pyautogui.moveTo(*b, duration=0.2)
    pyautogui.mouseDown()
    end = (b[0] + round(14 * ppm), b[1] - round(14 * ppm))
    for i in range(1, 5):
        pyautogui.moveTo(round(b[0] + (end[0] - b[0]) * i / 8), round(b[1] + (end[1] - b[1]) * i / 8), duration=0.05)
    time.sleep(0.3)
    radius_box = run.wait_box("tool:radius")
    typed("10")
    shot4, origin4, path4 = run.shot("step_08_arc_drag", settle=0.4)
    r.screenshots.append(path4)
    r.check(radius_box is not None, "a Radius box opened during the drag")
    box_now = run.value_box("tool:radius")
    r.check(box_now is not None and box_now["text"] == "10", f"10 went into the Radius box during the drag (probe '{(box_now or {}).get('text')}')")
    for i in range(5, 9):
        pyautogui.moveTo(round(b[0] + (end[0] - b[0]) * i / 8), round(b[1] + (end[1] - b[1]) * i / 8), duration=0.05)
    pyautogui.mouseUp()
    dims = run.wait_dimension_count(before_dims + 6)
    time.sleep(0.3)
    press("esc")
    time.sleep(0.4)
    shot5, origin5, path5 = run.shot("step_08_arc", settle=0.6)
    r.screenshots.append(path5)
    arcs = [info for info in run.entities().values() if info.get("type") == "arc"]
    r.check(len(arcs) == 1, f"one arc was drawn ({len(arcs)})")
    if arcs:
        c = tuple(arcs[0]["points"]["center"])
        s = tuple(arcs[0]["points"]["start"])
        r.check(abs(math.dist(c, s) - 10 * ppm) <= 4, f"its radius is 10 mm on screen ({math.dist(c, s):.0f} px against {10 * ppm:.0f} px; positions from the probe)")
        r.check(blue_near(shot5, origin5, s, 2) and blue_near(shot5, origin5, tuple(arcs[0]["points"]["end"]), 3), "the arc's ends are drawn")
    r.check(len(dims) == before_dims + 6, f"a radius dimension came with it ({list(dims)})")
    if len(dims) == before_dims + 6:
        run.reads(r, shot5, origin5, list(dims)[-1], "R10", "its text reads R10")
    r.check(len(run.entities()) == before_entities + 1 + 4 + 1 + 2, f"the entities drawn in this step are all there ({len(run.entities()) - before_entities} new)")
    r.check(run.value_box() is None and (run.sketch() or {}).get("tool") in (None, ""), "every tool was left with Esc; the typed dimensions stay")


def show_dimensions(run: SketchRun, r: Result, name: str = "Sketch1") -> bool:
    """The Browser's right-click Show Dimensions on a finished sketch (reference 10.2: the dimensions are edited "from the
    model workspace" only "when the sketch's dimensions are shown (Browser right-click → Show Dimensions, saved with the
    file)"; off until turned on since chunk 4 session 4f's fix 3, `7211235`, after this script was written; T3D). The
    entry's label is read through UI Automation; the texts drawn outside the sketch are checked on the pixels."""
    row = (run.app.read().get("browser_sketches") or {}).get(name)
    if not row:
        r.check(False, f"no {name} row in the Browser to right-click")
        return False
    pyautogui.moveTo(row[0] + row[2] // 2, row[1] + row[3] // 2, duration=0.2)
    pyautogui.click(button="right")
    menu = run.app.wait_for("popup_menu", True, timeout=3.0)
    item = ((menu or {}).get("actions") or {}).get("action:sketch.show_dimensions")
    if not menu or not item:
        r.check(False, f"the Browser's right-click menu on {name} has no Show Dimensions ({list(((menu or {}).get('actions') or {}))})")
        press("esc")
        return False
    _image, _origin, path = run.shot_region("step_09_show_dimensions_menu", menu["rect"], settle=0.3)
    r.screenshots.append(path)
    control = run.control("action:sketch.show_dimensions", within="browser_sketch_menu")
    reading = control.name if control is not None else ""
    r.check(text_matches(reading, "Show Dimensions", 0.7) and not item["checked"], f"the Browser's right-click menu on {name} lists Show Dimensions, not ticked ('{reading}', checked {item['checked']})")
    if control is not None:
        run.click_control(control)
    else:
        run.click_rect(item["rect"])
    time.sleep(0.6)
    shot, origin, path = run.shot("step_09_dimensions_shown", settle=0.5)
    r.screenshots.append(path)
    external = run.app.read().get("external_dimensions") or {}
    drawn = sum(run.text_drawn(shot, origin, rect) for rect in external.values())
    r.check(drawn > 0, f"Show Dimensions: the finished sketch's dimension texts are drawn ({drawn} of {len(external)} rectangles hold glyphs)")
    return drawn > 0


def step_9(run: SketchRun) -> None:
    r = run.begin("9", "Show Dimensions; Ctrl+S, Ctrl+N (no prompt); reopen, edit a dimension, Ctrl+N (prompt), Don't Save", STEP_TEXT[9])
    run.click_rect(run.toolbar()["finish"])
    run.wait_sketch(False)
    time.sleep(0.5)
    # turned on before the save, so the reopened file shows them (saved with the file) and only the edit makes it dirty
    if not show_dimensions(run, r):
        return
    target = save_path("p2c3", parent=run.app.data_dir)
    pyautogui.hotkey("ctrl", "s")
    save_dialog = _find_dialog("Save project as")
    if save_dialog is None:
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
    time.sleep(0.6)
    pyautogui.hotkey("ctrl", "n")
    time.sleep(0.8)
    prompt = _find_dialog("Unsaved changes", timeout=1.0)
    r.check(prompt is None, "no prompt after saving: a new document opened")
    if prompt is not None:
        pyautogui.press("esc")
    shot0, origin0, path0 = run.shot("step_09_new_document", settle=0.6)
    r.screenshots.append(path0)
    _bb, count0 = blue_bbox(shot0, origin0, run.canvas())
    r.check(count0 < 100, f"the new document shows no sketch ({count0} sketch-blue pixels)")
    pyautogui.hotkey("ctrl", "o")
    open_dialog = _find_dialog("Open")
    if open_dialog is None:
        r.check(False, "the Open dialog did not appear")
        return
    time.sleep(0.5)
    pyautogui.typewrite(str(target), interval=0.01)
    pyautogui.press("enter")
    run.app.wait_bodies(1)
    time.sleep(0.8)
    run.app.activate()
    pyautogui.hotkey("ctrl", "7")  # the top view: the dimensions are drawn outside the sketch with Show Dimensions on
    time.sleep(0.8)
    run.wheel(-3, at=run.canvas_point(0.5, 0.5))
    time.sleep(0.5)
    shot1, origin1, path1 = run.shot("step_09_reopened", settle=0.8)
    r.screenshots.append(path1)
    # the dimension texts drawn outside the sketch (Show Dimensions on): positions from the probe, glyphs from the pixels
    external = run.app.read().get("external_dimensions") or {}
    drawn = {key: run.text_drawn(shot1, origin1, rect) for key, rect in external.items()}
    r.check(bool(external) and any(drawn.values()), f"dimension texts are drawn outside the sketch ({sum(drawn.values())} of {len(external)} rectangles hold glyphs)")
    if not external:
        return
    text, rect = next(((k, rect) for k, rect in external.items() if drawn[k]), next(iter(external.items())))
    point = (rect[0] + rect[2] // 2, rect[1] + rect[3] // 2)
    pyautogui.moveTo(*point, duration=0.25)
    pyautogui.click(clicks=2, interval=0.12)
    box = run.wait_box("dimension:")
    if box is None:
        r.check(False, f"a double-click on the '{text}' text did not open the value box")
        return
    current = box["text"]
    try:
        new_value = str(round(float(current) * 1.1, 2))
    except ValueError:
        new_value = "20"
    typed(new_value)
    press("enter")
    time.sleep(0.8)
    r.check(run.value_box("dimension:") is None, f"the dimension was set from outside the sketch ({current} to {new_value})")
    pyautogui.hotkey("ctrl", "n")
    dialog = _find_dialog("Unsaved changes")
    if dialog is None:
        r.check(False, "no unsaved-changes prompt appeared after the edit")
        return
    _dshot, _dorigin, dpath = run.shot_region("step_09_prompt", (dialog.left, dialog.top, dialog.width, dialog.height), settle=0.3)
    r.screenshots.append(dpath)
    text = run.box_message("unsaved_changes")
    r.check(text_matches(text, "Save changes to", 0.75), f"the prompt asks to save ('{text[:80]}')")
    dont = run.control("unsaved_changes_dont_save", within="unsaved_changes")
    if dont is not None:
        run.click_control(dont)
    r.check(dont is not None, "clicked Don't Save (found through UI Automation)")
    time.sleep(0.8)
    r.check(_find_dialog("Unsaved changes", timeout=1.0) is None, "the prompt closed")
    shot2, origin2, path2 = run.shot("step_09_after_dont_save", settle=0.6)
    r.screenshots.append(path2)
    _bb, count2 = blue_bbox(shot2, origin2, run.canvas())
    r.check(count2 < 100 and not (run.app.read().get("projected") or {}), f"a new document opened ({count2} sketch pixels, no bodies)")


def step_10(run: SketchRun) -> None:
    r = run.begin("10", "reopen the file, edit the sketch: drag a text; 3/8 in; -5; two circles centre to centre", STEP_TEXT[10])
    if run.saved is not None and run.saved.exists():
        pyautogui.hotkey("ctrl", "o")
        open_dialog = _find_dialog("Open")
        if open_dialog is not None:
            time.sleep(0.5)
            pyautogui.typewrite(str(run.saved), interval=0.01)
            pyautogui.press("enter")
            run.app.wait_bodies(1)
            time.sleep(0.8)
            run.app.activate()
        rows = run.app.wait_for("browser_sketches", True, timeout=6.0) or {}
        row = rows.get("Sketch1")
        if row:
            pyautogui.moveTo(row[0] + row[2] // 2, row[1] + row[3] // 2, duration=0.2)
            pyautogui.click(clicks=2, interval=0.12)
            run.wait_sketch(True)
            time.sleep(0.6)
            run.wheel(-3, at=run.canvas_point(0.5, 0.5))
            time.sleep(0.5)
    if not run.sketch():
        r.check(False, "no sketch is open for the confirm actions")
        return
    circles_now = [info for info in run.entities().values() if info.get("type") == "circle"]
    if len(circles_now) >= 2:
        _centre6, radius6 = run.circle_now(1)  # the step 8 circle: 12 mm diameter
        run.ppm = radius6 / 6.0
        r.note(f"scale after reopening: {run.ppm:.3f} px per mm (from the 12 mm circle)")
    shot0, origin0 = run.app.screenshot()
    # U28: drag a dimension's text
    dims = run.dimensions()
    did = next(iter(dims), None)
    if did is None:
        r.check(False, "no dimension to drag")
    else:
        rect = dims[did]
        start = (rect[0] + rect[2] // 2, rect[1] + rect[3] // 2)
        end = (start[0] + 45, start[1] - 25)
        run.drag(start, end, steps=6)
        time.sleep(0.5)
        shot1, origin1, path1 = run.shot("step_10_text_dragged", settle=0.6)
        r.screenshots.append(path1)
        moved = run.dimensions().get(did)
        r.check(moved is not None and math.dist((moved[0], moved[1]), (rect[0], rect[1])) >= 20, f"the text moved with the drag (rect {rect[:2]} to {(moved or [0, 0])[:2]})")
        if moved:
            r.check(run.text_drawn(shot1, origin1, moved), "the text is drawn at its new place")
    # U29 and negative values: on a driving distance dimension
    shot2, origin2 = run.app.screenshot()
    candidates = [(did2, rect2, run.dimension_label(did2)) for did2, rect2 in run.dimensions().items()]
    candidates = [c for c in candidates if len(c[2]) >= 2 and c[2].replace(".", "").isdigit()]  # plain lengths: the symbol labels sit by the circles' badges, which are picked before text
    found = None
    box = None
    for did2, rect2, reading in candidates[:3]:  # a label whose text lies under a badge or a line end is skipped for the next
        pyautogui.moveTo(rect2[0] + rect2[2] // 2, rect2[1] + rect2[3] // 2, duration=0.25)
        pyautogui.click(clicks=2, interval=0.12)
        box = run.wait_box("dimension:", timeout=2.0)
        if box is not None:
            found = (did2, rect2, reading)
            break
        r.note(f"the double-click on {did2} ('{reading}') opened no box (something else under the pointer); trying the next label")
        press("esc")
        time.sleep(0.3)
    if found is None:
        shot_no, origin_no, path_no = run.shot("step_10_no_box", settle=0.4)
        r.screenshots.append(path_no)
        r.check(False, f"no plain driving dimension opened its value box on a double-click ({[c[2] for c in candidates[:3]]})")
    else:
        did2, rect2, reading = found
        if False:
            pass
        else:
            typed("-5")
            press("enter")
            time.sleep(0.6)
            shot3, origin3, path3 = run.shot("step_10_negative_refused", settle=0.5)
            r.screenshots.append(path3)
            message = run.status_text(shot3, origin3)
            r.check(text_matches(message, "must be greater than zero", 0.6), f"a negative value is refused in plain English ('{message[:80]}')")
            r.check(run.value_box("dimension:") is not None, "the box stays open after the refusal")
            pyautogui.hotkey("ctrl", "a")
            typed("3/8 in")
            press("enter")
            time.sleep(0.8)
            shot4, origin4, path4 = run.shot("step_10_three_eighths", settle=0.6)
            r.screenshots.append(path4)
            run.reads(r, shot4, origin4, did2, "fx: 9.525", "3/8 in reads fx: 9.525")
    # two circles: centre to centre
    circles = [info for info in run.entities().values() if info.get("type") == "circle"]
    if len(circles) < 2:
        centre = run.canvas_point(0.30, 0.90)
        press("c")
        time.sleep(0.2)
        run.click_at(centre)
        run.click_at((centre[0] + 20, centre[1]))
        press("esc")
        time.sleep(0.3)
        circles = [info for info in run.entities().values() if info.get("type") == "circle"]
    if len(circles) >= 2:
        before = len(run.dimensions())
        entities = run.entities()
        c0, e0 = circles[0]["points"]["center"], clear_place_on(circles[0], [info for info in entities.values() if info != circles[0]])
        c1, e1 = circles[1]["points"]["center"], clear_place_on(circles[1], [info for info in entities.values() if info != circles[1]])
        press("d")
        time.sleep(0.3)
        r.note(f"after D: tool {(run.sketch() or {}).get('tool')!r}")
        run.click_at(tuple(e0))
        r.note(f"after the first circle pick at {tuple(e0)}: selection {(run.sketch() or {}).get('selection')}")
        run.click_at(tuple(e1))
        r.note(f"after the second circle pick at {tuple(e1)}: selection {(run.sketch() or {}).get('selection')}")
        shot_picks, origin_picks, path_picks = run.shot("step_10_two_circles_picked", settle=0.4)
        r.screenshots.append(path_picks)
        target = mid(c0, c1)
        target = (target[0], target[1] + 70)
        pyautogui.moveTo(*target, duration=0.3)
        time.sleep(0.3)
        run.click_at(target)
        dims = run.wait_dimension_count(before + 1)
        box = run.wait_box("dimension:")
        shot5, origin5, path5 = run.shot("step_10_two_circles", settle=0.6)
        r.screenshots.append(path5)
        r.note(f"after the placement click: {len(dims)} dimensions (was {before}), status '{run.status_text(shot5, origin5)[:90]}'")
        if box is not None and run.ppm:
            try:
                value = float(box["text"])
                expected = math.dist(c0, c1) / run.ppm
                r.check(abs(value - expected) <= 1.5, f"the value is the centre-to-centre distance ({value} against {expected:.1f} mm from the probe's centres)")
            except ValueError:
                r.check(False, f"the box text is not a number ('{box['text']}')")
            press("esc")
        else:
            r.check(False, "no value box opened for the two-circle dimension")
        press("esc")
        time.sleep(0.3)
    else:
        r.check(False, "two circles were not available")
    confirm_rows(run.results, 10)


ALL_STEPS = {0: step_0, 1: step_1, 2: step_2, 3: step_3, 4: step_4, 5: step_5, 6: step_6, 7: step_7, 8: step_8, 9: step_9, 10: step_10}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Phase 2 chunk 3 hands-on check")
    parser.add_argument("--steps", default="", help="comma-separated steps to run (default: 0 to 10; step 0 always runs first)")
    args = parser.parse_args(argv)
    wanted = [int(s) for s in args.steps.split(",") if s.strip()] or list(ALL_STEPS)
    if 0 not in wanted:
        wanted = [0, *wanted]
    fresh_out_dir(OUT_DIR)  # the report folder and this chunk's earlier hands-on candidates cleared
    results: list[Result] = []
    notes: list[str] = []
    screen = pyautogui.size()
    notes.append(f"Screen {screen.width} x {screen.height}; pyautogui fail-safe on (top-left corner aborts).")
    notes.append("Confirm (section 15) rows are NEEDS-HUMAN by design: " + CONFIRM_TEXT + ".")
    notes.append("Step 2's second dimension is placed in the horizontal-extent zone (up and to the right), which duplicates the aligned length of a horizontal side; step 6's Radius is chosen by right-click after the circle is picked (the overrides apply while placing).")
    try:
        app = App(["--sample"], "sample")
        try:
            app.wait_ready()
            start_input(app, notes)  # the input guard on (KB B10)
            run = SketchRun(app, results)
            for number in wanted:
                try:
                    ALL_STEPS[number](run)
                except pyautogui.FailSafeException:
                    raise
                except Exception as exc:  # noqa: BLE001 - one broken step must not stop the report
                    r = run.current if run.current is not None and run.current.step == str(number) else run.begin(str(number), "", STEP_TEXT[number])
                    r.human(f"the step could not be completed by the script: {exc!r}")
                    if run.app.read().get("marking_menu") or run.app.read().get("command_search"):
                        pyautogui.press("esc")
        finally:
            app.close()
            unguard_input()
    except OutsideApp as exc:
        notes.append(f"STOPPED by the input guard: {exc}.")
    except pyautogui.FailSafeException:
        notes.append("ABORTED by the mouse fail-safe (top-left corner).")
    report = write_report(results, notes, OUT_DIR, "Phase 2 chunk 3 (p2c3)")
    print(f"report: {report}")
    for r in results:
        print(f"step {r.step}: {r.verdict}")
    return 0


_ = (is_sketch_blue,)  # driver helpers kept importable for step authors


if __name__ == "__main__":
    sys.exit(main())
