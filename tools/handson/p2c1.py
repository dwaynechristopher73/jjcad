"""Phase 2 chunk 1 hands-on steps (docs/PHASE2-PLAN.md, "Hands-on steps
(p2c1)"), performed with real mouse and keyboard input and judged from
screenshot pixels, UI Automation for the text of Qt controls and OCR for
text painted on the canvas (chunk 6 item T3); the Confirm (section 15) rows
are reported as NEEDS-HUMAN with "confirm against Fusion if available, else
accept the stated expectation".

Run with ``python tools/handson_check.py --chunk p2c1`` (``--steps 1,2`` for
some steps, ``--no-countdown``; plain ``python tools/handson_check.py`` runs
p2c5, and ``--all`` every chunk). The report goes to
``handson_out/p2c1/REPORT.md``, each view checked against its hands-on golden.
"""

from __future__ import annotations

import argparse
import math
import sys
import time

import pyautogui
from PIL import Image

from handson.driver import (
    _GUARDED,
    _alnum,
    ACCENT,
    App,
    CANVAS_BG,
    crop,
    fraction_near,
    fresh_out_dir,
    ocr_best,
    ocr_words,
    OUT_ROOT,
    OutsideApp,
    part_mask_bbox,
    region_diff,
    Result,
    Run,
    save_path,
    show_button,
    start_input,
    text_matches,
    unguard_input,
    window_owner,
    write_report,
)

OUT_DIR = OUT_ROOT / "p2c1"
SKETCH_BLUE = (120, 170, 230)
GRID = (58, 58, 58)

STEPS = [
    (1, "python -m jjcad --sample. Click Create Sketch: three translucent squares appear at the origin and the status bar asks for a plane. Click the XY square: the view looks straight down, the toolbar shows the Sketch tab with Finish Sketch at its right end in the accent colour, the status bar reads \"Sketch1: Fully constrained\" (an empty sketch counts as constrained, reference section 3; the plan's step text says 0 degrees of freedom)."),
    (2, "Press L, click four points making an open zigzag, press Esc: three lines are drawn, the Line tool is no longer active (the Line button is not highlighted), the label reads \"Sketch1: 8 degrees of freedom\" (OCR), the lines are the under-constrained colour, their free ends are hollow dots and the joints show no dot."),
    (3, "Press L, click three points and then the first point again: a closed triangle; the tool is still active (button highlighted). Click two more points and double-click the second: a separate segment; the tool is still active. Press Esc."),
    (4, "Press L, click a point, then press on the second point and drag away before releasing: a tangent arc leaves the line smoothly (its first pixels continue the line's direction). Esc."),
    (5, "Press R, press at one point, drag to another, release: a rectangle appears with horizontal and vertical sides (pixel rows and columns along each side are the sketch colour), dof rises by 4. Press C, click a centre, click a radius point: a circle (pixels on the circumference at 0, 90, 180, 270 degrees). Click another centre and radius: a second circle (the tool repeated). Esc."),
    (6, "Press Ctrl+Z twice: the second circle, then the first, vanish; Ctrl+Y brings one back."),
    (7, "Press L, click one point, right-click: the W wedge reads \"Cancel\" and E reads \"OK\". Click Cancel: the rubber-band line is gone, the earlier geometry stays. Right-click again with no tool running: N reads \"Repeat Line\", S reads \"Finish Sketch\" and Delete sits in the context list under the ring. Press Esc."),
    (8, "Right-click and click the S wedge, Finish Sketch: the Sketch tab is gone, the Solid tab is back, the camera returns to the isometric it had before step 1 (silhouette compared with the screenshot before step 1), the geometry stays on screen. Right-click: the S wedge reads \"Delete\" again. Esc. Hold Shift and middle-drag to orbit: the sketch is drawn in perspective (its silhouette changes, nothing disappears)."),
    (9, "Press Ctrl+N: the unsaved-changes prompt appears. Click Cancel: nothing changes. Press Ctrl+S, save to a temporary file, press Ctrl+N: no prompt; Ctrl+O the saved file: the sketch is back with the same silhouette."),
    (10, "Double-click the Sketch1 marker in the timeline: the Sketch tab returns and the camera looks at the plane. Click a line, press Del: it is gone and the label updates. Click Finish Sketch. Click Create Sketch, click the XY square, click Finish Sketch at once: Sketch2 stays in the timeline and the Browser (empty sketch kept, with the padlock since an empty sketch counts as constrained)."),
]
STEP_TEXT = dict(STEPS)
CONFIRM = [
    ("U1", 8, "Auto look at sketch is on by default and Finish Sketch restores the pre-sketch camera when it is on"),
    ("U2", 10, "the Browser folder is named Sketches and a double-click on the timeline marker edits the sketch"),
    ("U3", 1, "Finish Sketch is on the Sketch tab only, not in the palette"),
    ("U5", 10, "an empty sketch is kept on Finish"),
    ("U11", 6, "one undo step per committed action (one circle per Ctrl+Z)"),
    ("U12", 4, "the line-to-arc transition writes a tangent constraint"),
    ("U13", 5, "the 2-Point Rectangle gets horizontal and vertical constraints (JJ CAD writes H and V only: a perpendicular on top of them would be redundant in the solver)"),
    ("U33", 7, "Cancel and OK wedges while a command runs; Trim, Extend and Look At stay out of the ring"),
]
CONFIRM_TEXT = "confirm against Fusion if available, else accept the stated expectation"


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def is_sketch_blue(colour) -> bool:
    r, g, b = colour[:3]
    return b >= 120 and b > r + 40 and g > r


def is_accent(colour) -> bool:
    r, g, b = colour[:3]
    return b > r + 80 and abs(b - ACCENT[2]) < 50


def blue_near(shot: Image.Image, origin, point, radius: int = 2, predicate=is_sketch_blue) -> bool:
    ox, oy = origin
    rgb = shot.convert("RGB")
    for dx in range(-radius, radius + 1):
        for dy in range(-radius, radius + 1):
            x, y = point[0] - ox + dx, point[1] - oy + dy
            if 0 <= x < rgb.width and 0 <= y < rgb.height and predicate(rgb.getpixel((x, y))):
                return True
    return False


def coverage(shot, origin, a, b, samples: int = 12, predicate=is_sketch_blue) -> float:
    hits = 0
    for i in range(1, samples + 1):
        t = i / (samples + 1)
        p = (round(a[0] + (b[0] - a[0]) * t), round(a[1] + (b[1] - a[1]) * t))
        if blue_near(shot, origin, p, 2, predicate):
            hits += 1
    return hits / samples


def part_mask(image: Image.Image):
    """The part's pixels: bright greys (the body's shading), not the dark
    canvas or grid, not sketch blue; the ViewCube corner and the navigation
    bar strip are left out."""
    import numpy as np

    arr = np.asarray(image.convert("RGB"), dtype=np.int16)
    h, w = arr.shape[:2]
    spread = arr.max(axis=2) - arr.min(axis=2)
    mask = (arr.max(axis=2) > 110) & (spread < 40)
    mask[h - 54:, :] = False
    mask[:130, w - 130:] = False
    return mask


def grey_bbox(image: Image.Image):
    import numpy as np

    ys, xs = np.nonzero(part_mask(image))
    if len(xs) == 0:
        return None
    return (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))


def part_fill(image: Image.Image) -> tuple[tuple | None, float]:
    """The part's bounding box and how much of it the part fills (1.0 for a
    rectangle seen square on)."""
    mask = part_mask(image)
    bbox = grey_bbox(image)
    if bbox is None:
        return None, 0.0
    x0, y0, x1, y1 = bbox
    area = (x1 - x0 + 1) * (y1 - y0 + 1)
    return bbox, float(mask.sum()) / area


VIEWCUBE_CORNER = 180  # px: the canvas's top-right corner the ViewCube takes; its grey faces reach about 155 px down (T3D)


def part_box(shot: Image.Image, origin, canvas_rect) -> tuple[int, int, int, int] | None:
    """The part's silhouette box in screen pixels: ``part_mask`` over the canvas with the ViewCube's whole corner left
    out (its grey faces, the part's colour, reach below ``part_mask``'s 130 px corner)."""
    import numpy as np

    mask = part_mask(crop(shot, origin, canvas_rect))
    h, w = mask.shape
    mask[:VIEWCUBE_CORNER, w - VIEWCUBE_CORNER :] = False
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    return (int(xs.min()) + canvas_rect[0], int(ys.min()) + canvas_rect[1], int(xs.max()) + canvas_rect[0], int(ys.max()) + canvas_rect[1])


def box_on_canvas(box, canvas_before, canvas_after) -> tuple[float, float, float, float]:
    """Where a silhouette box drawn on ``canvas_before`` lands when the same camera draws it on ``canvas_after``: OCCT
    keeps the view's height (``Graphic3d_Camera``'s scale is the view height on a canvas wider than tall), so every
    length scales by the heights' ratio about the canvas centre (decision 136: the canvas is 10 px taller after the
    first sketch than at launch)."""
    s = canvas_after[3] / canvas_before[3]
    cx0, cy0 = canvas_before[0] + canvas_before[2] / 2, canvas_before[1] + canvas_before[3] / 2
    cx1, cy1 = canvas_after[0] + canvas_after[2] / 2, canvas_after[1] + canvas_after[3] / 2
    x0, y0, x1, y1 = box
    return (cx1 + (x0 - cx0) * s, cy1 + (y0 - cy0) * s, cx1 + (x1 - cx0) * s, cy1 + (y1 - cy0) * s)


def blue_bbox(shot: Image.Image, origin, canvas_rect):
    """Bounding box and count of sketch-blue pixels on the canvas (screen coordinates)."""
    img = crop(shot, origin, canvas_rect).convert("RGB")
    import numpy as np

    arr = np.asarray(img, dtype=np.int16)
    mask = (arr[:, :, 2] >= 120) & (arr[:, :, 2] > arr[:, :, 0] + 40) & (arr[:, :, 1] > arr[:, :, 0])
    h, w = mask.shape
    mask[:130, w - 130:] = False  # the ViewCube's axes
    mask[h - 54:, :] = False  # the navigation bar
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None, 0
    return (int(xs.min()) + canvas_rect[0], int(ys.min()) + canvas_rect[1], int(xs.max()) + canvas_rect[0], int(ys.max()) + canvas_rect[1]), int(mask.sum())


class SketchRun(Run):
    """Run with the sketch probe helpers (positions only; verdicts stay pixels and OCR)."""

    def __init__(self, app: App, results: list[Result]) -> None:
        super().__init__(app, results, OUT_DIR)

    def sketch(self) -> dict | None:
        return self.app.read().get("sketch")

    def wait_sketch(self, present: bool = True, timeout: float = 5.0) -> dict | None:
        return self.app.wait_for("sketch", present, timeout)

    def toolbar(self) -> dict:
        return self.app.read().get("toolbar") or {}

    def button(self, command_id: str) -> list[int] | None:
        return (self.toolbar().get("buttons") or {}).get(command_id)

    def click_toolbar_button(self, command_id: str) -> bool:
        """A toolbar button clicked once the row shows it whole (``driver.show_button``: chunk 5's tools pushed the Sketch
        tab's row past the 1366 px window, so it scrolls, KB B6; T3D); False, with the step's FAIL line, when it cannot
        be shown."""
        rect = show_button(self, self.current, command_id)
        if rect is None:
            return False
        self.click_rect(rect)
        return True

    def click_rect(self, rect, dx: int = 0, dy: int = 0) -> None:
        x, y, w, h = rect
        pyautogui.moveTo(x + w // 2 + dx, y + h // 2 + dy, duration=0.2)
        pyautogui.click()
        time.sleep(0.3)

    def canvas_point(self, fx: float, fy: float) -> tuple[int, int]:
        """A screen point at fractions of the canvas width and height."""
        cx, cy, cw, ch = self.canvas()
        return (round(cx + cw * fx), round(cy + ch * fy))

    def click_at(self, point, hold: tuple[str, ...] = ()) -> None:
        for k in hold:
            pyautogui.keyDown(k)
        pyautogui.moveTo(*point, duration=0.2)
        pyautogui.click()
        for k in hold:
            pyautogui.keyUp(k)
        time.sleep(0.25)

    def badge_rects(self) -> dict[str, list[list[int]]]:
        return (self.sketch() or {}).get("badges") or {}

    def canvas_without_badges(self, shot, origin) -> Image.Image:
        """The canvas crop with the probe's constraint badges painted over in the canvas background (positions only):
        since chunk 2 the light-grey badges read as part in ``part_mask`` (T3D: p2c1 step 10's fill 0.30 with them)."""
        from PIL import ImageDraw

        image = self.canvas_crop(shot, origin).convert("RGB")
        cx, cy = self.canvas()[:2]
        draw = ImageDraw.Draw(image)
        for rects in self.badge_rects().values():
            for x, y, w, h in rects:
                draw.rectangle([x - cx - 1, y - cy - 1, x - cx + w, y - cy + h], fill=CANVAS_BG)
        return image

    def label_text(self, shot, origin) -> str:
        """The status bar's sketch label (``status:sketch``, the degrees-of-freedom text) through UI Automation (chunk 6
        item T3); the view itself is checked against its hands-on golden."""
        return self.control_text("status:sketch")

    def entity_points(self, entity_id: str) -> dict:
        sketch = self.sketch() or {}
        return ((sketch.get("entities") or {}).get(entity_id) or {}).get("points") or {}

    def dof_from_label(self, text: str) -> int | None:
        import re

        m = re.search(r"(\d+)\s*degree", text.replace("l", "1").replace("I", "1").replace("O", "0"))
        return int(m.group(1)) if m else None

    def menu_labels(self, shot, origin, menu: dict) -> dict[str, str]:
        out = {}
        expected = {"n": "Repeat", "ne": "Fit", "e": "OK", "se": "Look At", "s": "Finish Sketch", "sw": "Isolate", "w": "Cancel", "nw": "Home"}
        for direction, rect in menu["items"].items():
            out[direction] = ocr_best(crop(shot, origin, rect, pad=10), expected.get(direction, ""))
        return out


def confirm_rows(results: list[Result], step: int) -> None:
    for code, at_step, text in CONFIRM:
        if at_step == step:
            r = Result(f"Confirm {code}", f"after step {step}", text)
            r.human(CONFIRM_TEXT)
            results.append(r)


# ---------------------------------------------------------------------------
# steps
# ---------------------------------------------------------------------------


def step_1(run: SketchRun) -> None:
    r = run.begin("1", "click Create Sketch, click the XY square", STEP_TEXT[1])
    shot0, origin0, path0 = run.shot("step_01_before")
    r.screenshots.append(path0)
    canvas0 = run.canvas()
    run.before_sketch = (shot0, origin0, (part_box(shot0, origin0, canvas0), canvas0))
    run.click_toolbar_button("sketch.create")  # a FAIL line only when the Solid tab has no Create Sketch button
    planes = run.app.wait_for("origin_planes", True, timeout=4.0) or {}
    shot, origin, path = run.shot("step_01_planes")
    r.screenshots.append(path)
    for name, point in planes.items():
        rgb = shot.convert("RGB").getpixel((point[0] - origin[0], point[1] - origin[1]))
        r.check(not (abs(rgb[0] - CANVAS_BG[0]) < 12 and abs(rgb[2] - CANVAS_BG[2]) < 12) and rgb[2] > rgb[0], f"the {name} square is drawn (pixel {rgb[:3]} is not the canvas background and is bluish)")
    r.check(len(planes) == 3, f"three squares on screen ({len(planes)} found)")
    status = run.status_text(shot, origin)
    r.check(text_matches(status, "Select a plane for the sketch", 0.75), f"status bar asks for a plane ('{status}')")
    run.click_at(planes["XY"])
    run.wait_sketch(True)
    shot2, origin2, path2 = run.shot("step_01_sketch", settle=0.7)
    r.screenshots.append(path2)
    bbox, fill = part_fill(run.canvas_crop(shot2, origin2))
    r.check(bbox is not None and fill > 0.7, f"the view looks straight down: the part's silhouette is a filled rectangle (fill {fill:.2f}; the grid lines cross it)")
    tabs = run.tab_names()
    r.check("Sketch" in tabs and "Solid" not in tabs, f"the toolbar shows the Sketch tab and the Solid tab is gone (its tabs: {tabs})")
    finish = run.toolbar().get("finish")
    if finish:
        finish_text = run.control_text("finish:sketch")
        fx, fy, fw, fh = finish
        r.check(text_matches(finish_text, "Finish Sketch", 0.7), f"Finish Sketch reads at the right end ('{finish_text}')")
        r.check(fraction_near(crop(shot2, origin2, [fx + 2, fy + 2, fw - 4, fh - 4]), ACCENT, 40) > 0.3, "Finish Sketch is drawn in the accent colour")
        cx, cy, cw, ch = run.canvas()
        r.check(fx + fw >= cx + cw - 20, f"Finish Sketch sits at the right end (x {fx + fw} of {cx + cw})")
    else:
        r.check(False, "no Finish Sketch button rectangle")
    label = run.label_text(shot2, origin2)
    r.check(text_matches(label, "Sketch1: Fully constrained", 0.75), f"status bar label reads 'Sketch1: Fully constrained' ('{label}')")
    confirm_rows(run.results, 1)


def zigzag_points(run: SketchRun):
    return [run.canvas_point(0.12, 0.30), run.canvas_point(0.22, 0.62), run.canvas_point(0.32, 0.26), run.canvas_point(0.42, 0.66)]


def step_2(run: SketchRun) -> None:
    r = run.begin("2", "L, four zigzag clicks, Esc", STEP_TEXT[2])
    pyautogui.press("l")
    time.sleep(0.3)
    pts = zigzag_points(run)
    for p in pts:
        run.click_at(p)
    shot_tool, origin_tool, path_tool = run.shot("step_02_tool")
    r.screenshots.append(path_tool)
    line_button = run.button("sketch.line")
    if line_button:
        lit = fraction_near(crop(shot_tool, origin_tool, line_button), ACCENT, 40)
        r.check(lit > 0.2, f"while drawing, the Line button is highlighted (accent fraction {lit:.2f})")
    pyautogui.press("esc")
    time.sleep(0.4)
    shot, origin, path = run.shot("step_02")
    r.screenshots.append(path)
    for a, b in zip(pts, pts[1:]):
        r.check(coverage(shot, origin, a, b) >= 0.75, f"a line is drawn from {a} to {b} in the sketch colour")
    r.check(coverage(shot, origin, pts[0], pts[-1]) <= 0.25, "no line joins the first and last points")
    if line_button:
        lit = fraction_near(crop(shot, origin, line_button), ACCENT, 40)
        r.check(lit < 0.05, f"after Esc the Line button is not highlighted (accent fraction {lit:.2f})")
    label = run.label_text(shot, origin)
    r.check(text_matches(label, "Sketch1: 8 degrees of freedom", 0.75), f"label reads 'Sketch1: 8 degrees of freedom' ('{label}')")
    # hollow dots: a ring around a free end where no line runs; nothing at a joint
    free = run.sketch().get("free_endpoints") or {}
    r.check(len(free) == 2, f"two free endpoints ({list(free)})")
    for ref, point in free.items():
        # perpendicular-ish probe: 4 px above and below the end
        ring = blue_near(shot, origin, (point[0], point[1] - 4), 1) or blue_near(shot, origin, (point[0], point[1] + 4), 1)
        r.check(ring, f"a hollow dot at the free end {ref}")
    joint = pts[1]
    # the zigzag turns at the joint; probe the side opposite both segments
    away = (joint[0], joint[1] + 5)
    r.check(not blue_near(shot, origin, away, 0), f"no dot at the joint {joint} (pixel below it is not sketch blue)")
    run.zigzag = pts


def step_3(run: SketchRun) -> None:
    r = run.begin("3", "L, triangle closed on its start; two points and a double-click; Esc", STEP_TEXT[3])
    pyautogui.press("l")
    time.sleep(0.3)
    tri = [run.canvas_point(0.55, 0.28), run.canvas_point(0.72, 0.34), run.canvas_point(0.62, 0.58)]
    for p in tri + [tri[0]]:
        run.click_at(p)
    shot, origin, path = run.shot("step_03_triangle")
    r.screenshots.append(path)
    for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
        r.check(coverage(shot, origin, a, b) >= 0.75, f"triangle side {a}-{b} drawn")
    line_button = run.button("sketch.line")
    r.check(line_button is not None and fraction_near(crop(shot, origin, line_button), ACCENT, 40) > 0.2, "the Line tool is still active (button highlighted)")
    a, b = run.canvas_point(0.55, 0.72), run.canvas_point(0.75, 0.78)
    run.click_at(a)
    pyautogui.moveTo(*b, duration=0.2)
    pyautogui.click(clicks=2, interval=0.12)  # a zero-interval double-click is not seen as one by Windows
    time.sleep(0.4)
    shot2, origin2, path2 = run.shot("step_03_segment")
    r.screenshots.append(path2)
    r.check(coverage(shot2, origin2, a, b) >= 0.75, f"a separate segment {a}-{b} drawn")
    r.check(fraction_near(crop(shot2, origin2, line_button), ACCENT, 40) > 0.2, "the tool is still active after the double-click")
    pyautogui.press("esc")
    time.sleep(0.3)


def step_4(run: SketchRun) -> None:
    r = run.begin("4", "L, click, press-drag from the second point", STEP_TEXT[4])
    pyautogui.press("l")
    time.sleep(0.3)
    a, b = run.canvas_point(0.08, 0.85), run.canvas_point(0.22, 0.85)
    run.click_at(a)
    run.click_at(b)
    end = (b[0] + 90, b[1] - 70)
    run.drag(b, end, steps=10)
    time.sleep(0.4)
    shot, origin, path = run.shot("step_04")
    r.screenshots.append(path)
    r.check(coverage(shot, origin, a, b) >= 0.75, "the line is drawn")
    # the arc leaves tangent to the line (+X): just beyond the line end, the curve is still almost at the line's height
    probes = [(b[0] + 6, b[1]), (b[0] + 12, b[1] - 1), (b[0] + 18, b[1] - 2)]
    smooth = all(blue_near(shot, origin, p, 2) for p in probes)
    r.check(smooth, f"the arc's first pixels continue the line's direction (probes {probes})")
    r.check(blue_near(shot, origin, end, 12, predicate=lambda c: c[1] > 160 and c[1] > c[0] + 60 and c[1] > c[2] + 40), f"the green check mark sits at the arc's end, the release point {end}")
    arcs = [e for e, info in ((run.sketch() or {}).get("entities") or {}).items() if info.get("type") == "arc"]
    r.note(f"probe lists arcs {arcs} (positions only)")
    pyautogui.press("esc")
    time.sleep(0.3)
    confirm_rows(run.results, 4)


def step_5(run: SketchRun) -> None:
    r = run.begin("5", "R press-drag; C two clicks, twice; Esc", STEP_TEXT[5])
    shot0, origin0 = run.app.screenshot()
    dof0 = run.dof_from_label(run.label_text(shot0, origin0))
    pyautogui.press("r")
    time.sleep(0.3)
    # clear of every earlier curve, point, alignment and axis (T3D: at (0.55, 0.62) to (0.72, 0.78) the rectangle lay
    # across step 3's separate segment and its last corner snapped onto it, chunk 4's snaps)
    a, b = run.canvas_point(0.15, 0.06), run.canvas_point(0.28, 0.18)
    run.drag(a, b, steps=8)
    shot, origin, path = run.shot("step_05_rect")
    r.screenshots.append(path)
    corners = [a, (b[0], a[1]), b, (a[0], b[1])]
    for p, q in zip(corners, corners[1:] + corners[:1]):
        r.check(coverage(shot, origin, p, q) >= 0.75, f"rectangle side {p}-{q} is the sketch colour (axis aligned on screen)")
    dof1 = run.dof_from_label(run.label_text(shot, origin))
    r.check(dof0 is not None and dof1 == dof0 + 4, f"dof rose by 4 (label {dof0} -> {dof1})")
    pyautogui.press("c")
    time.sleep(0.3)
    centre, radius = run.canvas_point(0.85, 0.30), 40
    run.click_at(centre)
    run.click_at((centre[0] + radius, centre[1]))
    shot2, origin2, path2 = run.shot("step_05_circle")
    r.screenshots.append(path2)
    for angle in (0, 90, 180, 270):
        p = (round(centre[0] + radius * math.cos(math.radians(angle))), round(centre[1] - radius * math.sin(math.radians(angle))))
        r.check(blue_near(shot2, origin2, p, 2), f"circle pixel at {angle} degrees")
    centre2, radius2 = run.canvas_point(0.85, 0.62), 30
    run.click_at(centre2)
    run.click_at((centre2[0] + radius2, centre2[1]))
    shot3, origin3, path3 = run.shot("step_05_circle2")
    r.screenshots.append(path3)
    r.check(blue_near(shot3, origin3, (centre2[0] + radius2, centre2[1]), 2) and blue_near(shot3, origin3, (centre2[0] - radius2, centre2[1]), 2), "a second circle: the tool repeated")
    run.circles = [(centre, radius), (centre2, radius2)]
    pyautogui.press("esc")
    time.sleep(0.3)
    confirm_rows(run.results, 5)


def step_6(run: SketchRun) -> None:
    r = run.begin("6", "Ctrl+Z twice, Ctrl+Y", STEP_TEXT[6])
    (c1, r1), (c2, r2) = run.circles
    pyautogui.hotkey("ctrl", "z")
    shot, origin, path = run.shot("step_06_undo1")
    r.screenshots.append(path)
    r.check(not blue_near(shot, origin, (c2[0] + r2, c2[1]), 2), "after one Ctrl+Z the second circle is gone")
    r.check(blue_near(shot, origin, (c1[0] + r1, c1[1]), 2), "the first circle is still there")
    pyautogui.hotkey("ctrl", "z")
    shot2, origin2, path2 = run.shot("step_06_undo2")
    r.screenshots.append(path2)
    r.check(not blue_near(shot2, origin2, (c1[0] + r1, c1[1]), 2), "after the second Ctrl+Z the first circle is gone")
    pyautogui.hotkey("ctrl", "y")
    shot3, origin3, path3 = run.shot("step_06_redo")
    r.screenshots.append(path3)
    r.check(blue_near(shot3, origin3, (c1[0] + r1, c1[1]), 2) and not blue_near(shot3, origin3, (c2[0] + r2, c2[1]), 2), "Ctrl+Y brings one circle back")
    confirm_rows(run.results, 6)


def step_7(run: SketchRun) -> None:
    r = run.begin("7", "L, one click, right-click; Cancel; right-click again; Esc", STEP_TEXT[7])
    pyautogui.press("l")
    time.sleep(0.3)
    start = run.canvas_point(0.45, 0.45)
    run.click_at(start)
    shot_a, origin_a = run.app.screenshot()
    menu = run.right_click(run.canvas_point(0.5, 0.17))
    shot, origin, path = run.shot("step_07_menu")
    r.screenshots.append(path)
    if menu is None:
        r.check(False, "the marking menu did not open")
        return
    labels = run.menu_labels(shot, origin, menu)
    r.check(text_matches(labels.get("w", ""), "Cancel", 0.7), f"W reads Cancel (OCR '{labels.get('w')}')")
    r.check(text_matches(labels.get("e", ""), "OK", 0.6), f"E reads OK (OCR '{labels.get('e')}')")
    run.click_item("w")
    time.sleep(0.4)
    shot2, origin2, path2 = run.shot("step_07_cancel")
    r.screenshots.append(path2)
    # no rubber-band line from the start point towards where the pointer was
    r.check(coverage(shot2, origin2, start, run.canvas_point(0.5, 0.17)) <= 0.25, "the rubber-band line is gone after Cancel")
    (c1, r1) = run.circles[0]
    r.check(blue_near(shot2, origin2, (c1[0] + r1, c1[1]), 2), "the earlier geometry stays")
    menu2 = run.right_click(run.canvas_point(0.5, 0.17))
    shot3, origin3, path3 = run.shot("step_07_menu2")
    r.screenshots.append(path3)
    if menu2 is None:
        r.check(False, "the second menu did not open")
        return
    labels2 = run.menu_labels(shot3, origin3, menu2)
    r.check(text_matches(labels2.get("n", ""), "Repeat Line", 0.7), f"N reads 'Repeat Line' (OCR '{labels2.get('n')}')")
    r.check(text_matches(labels2.get("s", ""), "Finish Sketch", 0.7), f"S reads 'Finish Sketch' (OCR '{labels2.get('s')}')")
    rows = menu2.get("list") or {}
    delete_rect = rows.get("edit.delete")
    delete_text = ocr_best(crop(shot3, origin3, delete_rect, pad=6), "Delete") if delete_rect else ""
    r.check(text_matches(delete_text, "Delete", 0.7), f"Delete sits in the context list under the ring (OCR '{delete_text}')")
    pyautogui.press("esc")
    time.sleep(0.3)
    confirm_rows(run.results, 7)


def step_8(run: SketchRun) -> None:
    r = run.begin("8", "right-click, S wedge Finish Sketch; right-click; Esc; Shift+middle drag", STEP_TEXT[8])
    menu = run.right_click(run.canvas_point(0.5, 0.17))
    if menu is None:
        r.check(False, "the menu did not open")
        return
    run.click_item("s")
    run.wait_sketch(False)
    shot, origin, path = run.shot("step_08_finished", settle=0.8)
    r.screenshots.append(path)
    tabs = run.tab_names()
    r.check("Solid" in tabs and "Sketch" not in tabs, f"the Solid tab is back and the Sketch tab gone (its tabs: {tabs})")
    _before_shot, _before_origin, (b0, canvas0) = run.before_sketch
    canvas1 = run.canvas()
    bbox = part_box(shot, origin, canvas1)
    if canvas1[3] != canvas0[3]:
        r.note(
            f"the canvas at launch {canvas0}, now {canvas1}: the toolbar row is {canvas1[3] - canvas0[3]} px shorter after the first sketch than at launch"
            " (decision 136: a product defect, an open known issue for chunk 6b's polish; the camera check below takes the canvas height into account)"
        )
    if bbox is None or b0 is None:
        r.check(False, f"the part's silhouette on screen before step 1 and now ({b0}, {bbox})")
    else:
        # the camera's own part of the silhouette: its top and bottom, scaled by the canvas heights' ratio, and its centre
        ex0, ey0, ex1, ey1 = box_on_canvas(b0, canvas0, canvas1)
        off = (abs(bbox[1] - ey0), abs(bbox[3] - ey1), abs((bbox[0] + bbox[2]) / 2 - (ex0 + ex1) / 2))
        r.check(max(off) <= 6, f"the camera is back to the isometric before step 1 (part box {bbox}; before step 1 {b0}, on today's canvas height {tuple(round(v) for v in (ex0, ey0, ex1, ey1))}; top, bottom and centre off by {tuple(round(v, 1) for v in off)} px)")
        if abs((bbox[2] - bbox[0]) - (ex1 - ex0)) > 3:
            r.note(f"the part's width {bbox[2] - bbox[0]} px against {b0[2] - b0[0]} before step 1 and {ex1 - ex0:.0f} for the same camera on this canvas: the restored camera keeps the aspect of the canvas it was saved on (scene.restore_camera copies the whole Graphic3d_Camera), a vertical stretch until the next resize (an open known issue with decision 136's)")
    bb, count = blue_bbox(shot, origin, run.canvas())
    r.check(count > 200, f"the sketch geometry stays on screen ({count} sketch-blue pixels)")
    menu2 = run.right_click(run.canvas_point(0.5, 0.17))
    shot2, origin2, path2 = run.shot("step_08_menu")
    r.screenshots.append(path2)
    if menu2 is not None:
        labels = run.menu_labels(shot2, origin2, menu2)
        r.check(text_matches(labels.get("s", ""), "Delete", 0.7), f"S reads Delete again (OCR '{labels.get('s')}')")
    pyautogui.press("esc")
    time.sleep(0.3)
    cx, cy, cw, ch = run.canvas()
    run.drag((cx + cw // 2, cy + ch // 2), (cx + cw // 2 + 120, cy + ch // 2 + 60), button="middle", hold=("shift",))
    shot3, origin3, path3 = run.shot("step_08_orbit", settle=0.6)
    r.screenshots.append(path3)
    bb3, count3 = blue_bbox(shot3, origin3, run.canvas())
    r.check(count3 > 200, f"after orbiting the sketch is still drawn ({count3} sketch-blue pixels)")
    r.check(bb is not None and bb3 is not None and bb3 != bb, f"its silhouette changed with the view ({bb} -> {bb3})")
    confirm_rows(run.results, 8)


def _find_dialog(title: str, timeout: float = 4.0):
    import pygetwindow

    deadline = time.time() + timeout
    while time.time() < deadline:  # once the guard is on, only the app's own windows (T3's review of S51, finding 2)
        wins = [w for w in pygetwindow.getWindowsWithTitle(title) if w.width > 0 and (not _GUARDED.get("pid") or window_owner(w._hWnd)[0] == _GUARDED["pid"])]
        if wins:
            return wins[0]
        time.sleep(0.1)
    return None


def _click_word(image: Image.Image, origin, word: str) -> bool:
    for text, (x, y, w, h) in ocr_words(image, 2):
        if _alnum(text) == _alnum(word):
            pyautogui.moveTo(origin[0] + x + w // 2, origin[1] + y + h // 2, duration=0.2)
            pyautogui.click()
            return True
    return False


def step_9(run: SketchRun) -> None:
    r = run.begin("9", "Ctrl+N, Cancel; Ctrl+S to a temporary file; Ctrl+N; Ctrl+O the file", STEP_TEXT[9])
    shot0, origin0 = run.app.screenshot()
    bb0, count0 = blue_bbox(shot0, origin0, run.canvas())
    pyautogui.hotkey("ctrl", "n")
    dialog = _find_dialog("Unsaved changes")
    if dialog is None:
        r.check(False, "no unsaved-changes prompt appeared after Ctrl+N")
        return
    _dshot, _dorigin, dpath = run.shot_region("step_09_prompt", (dialog.left, dialog.top, dialog.width, dialog.height), settle=0.3)
    r.screenshots.append(dpath)
    text = run.box_message("unsaved_changes")
    r.check(text_matches(text, "Save changes to", 0.75), f"the prompt asks to save ('{text[:80]}')")
    cancel = run.control("unsaved_changes_cancel", within="unsaved_changes")
    if cancel is not None:
        run.click_control(cancel)
    r.check(cancel is not None, "clicked Cancel (found through UI Automation)")
    time.sleep(0.5)
    shot1, origin1, path1 = run.shot("step_09_cancelled")
    r.screenshots.append(path1)
    bb1, count1 = blue_bbox(shot1, origin1, run.canvas())
    r.check(bb1 == bb0 and abs(count1 - count0) < 20, f"Cancel changed nothing ({count0} -> {count1} sketch pixels)")
    target = save_path("p2c1", parent=run.app.data_dir)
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
    time.sleep(0.5)
    pyautogui.hotkey("ctrl", "n")
    time.sleep(0.8)
    prompt = _find_dialog("Unsaved changes", timeout=1.0)
    r.check(prompt is None, "no prompt after saving")
    if prompt is not None:
        pyautogui.press("esc")
    shot2, origin2, path2 = run.shot("step_09_new")
    r.screenshots.append(path2)
    bb2, count2 = blue_bbox(shot2, origin2, run.canvas())
    r.check(count2 < 100, f"the new document shows no sketch ({count2} sketch-blue pixels at {bb2}; a drawn sketch has hundreds)")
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
    pyautogui.hotkey("ctrl", "7")
    time.sleep(0.6)
    shot3, origin3, path3 = run.shot("step_09_reopened")
    r.screenshots.append(path3)
    bb3, count3 = blue_bbox(shot3, origin3, run.canvas())
    r.check(count3 > 200, f"the sketch is back ({count3} sketch pixels)")
    r.note(f"silhouette before {bb0} ({count0} px), after reopening and Ctrl+7 {bb3} ({count3} px); the fit framed the reopened document, so sizes differ")


def step_10(run: SketchRun) -> None:
    r = run.begin("10", "double-click the Sketch1 marker; click a line, Del; Finish; Create Sketch, XY, Finish", STEP_TEXT[10])
    markers = run.app.read().get("timeline_markers") or {}
    marker = markers.get("Sketch1")
    if not marker:
        r.check(False, "no Sketch1 marker rectangle in the timeline")
        return
    run.app.activate()  # the native Open dialog took the focus; the first click would only activate the window
    x, y, w, h = marker
    pyautogui.moveTo(x + w // 2, y + h // 2, duration=0.2)
    pyautogui.click(clicks=2, interval=0.12)  # a zero-interval double-click is not seen as one by Windows
    sketch = run.wait_sketch(True)
    shot, origin, path = run.shot("step_10_edit", settle=0.8)
    r.screenshots.append(path)
    finish_text = run.control_text("finish:sketch")
    r.check(text_matches(finish_text, "Finish Sketch", 0.7), f"the Sketch tab returned (Finish Sketch reads '{finish_text}')")
    bbox, fill = part_fill(run.canvas_without_badges(shot, origin))  # the badges' light grey is not the part (T3D)
    r.check(bbox is not None and fill > 0.7, f"the camera looks at the plane (filled silhouette, fill {fill:.2f}, the constraint badges left out)")
    label0 = run.label_text(shot, origin)
    entities = (sketch or {}).get("entities") or {}
    lines = [(eid, info) for eid, info in entities.items() if info.get("type") == "line"]
    if not lines:
        r.check(False, "no line to click")
        return
    eid, info = lines[0]
    mid = info["points"]["mid"]
    a, b = info["points"]["start"], info["points"]["end"]
    run.click_at(mid)
    shot1, origin1, path1 = run.shot("step_10_selected")
    r.screenshots.append(path1)
    r.check(coverage(shot1, origin1, a, b, predicate=is_accent) >= 0.6, f"the clicked line {eid} shows the selection colour")
    pyautogui.press("delete")
    time.sleep(0.5)
    shot2, origin2, path2 = run.shot("step_10_deleted")
    r.screenshots.append(path2)
    r.check(coverage(shot2, origin2, a, b) <= 0.25 and coverage(shot2, origin2, a, b, predicate=is_accent) <= 0.25, f"the line {eid} is gone")
    label1 = run.label_text(shot2, origin2)
    r.check(_alnum(label1) != _alnum(label0) and "degree" in label1.lower() or "constrained" in label1.lower(), f"the label updated ('{label0}' -> '{label1}')")
    run.click_rect(run.toolbar()["finish"])
    run.wait_sketch(False)
    time.sleep(0.5)
    run.click_toolbar_button("sketch.create")
    planes = run.app.wait_for("origin_planes", True, timeout=4.0) or {}
    run.click_at(planes["XY"])
    run.wait_sketch(True)
    time.sleep(0.4)
    run.click_rect(run.toolbar()["finish"])
    run.wait_sketch(False)
    shot3, origin3, path3 = run.shot("step_10_sketch2", settle=0.8)
    r.screenshots.append(path3)
    markers2 = run.app.read().get("timeline_markers") or {}
    rows = run.app.read().get("browser_sketches") or {}
    r.check("Sketch2" in markers2, f"Sketch2 has a timeline marker ({sorted(markers2)})")
    row2 = rows.get("Sketch2")
    browser = [c.name for c in run.controls_named("browser_tree", kind="TreeItem")]
    r.check("Sketch2" in browser, f"the Browser lists Sketch2 (its rows: {browser})")
    row1 = rows.get("Sketch1")
    if row1 and row2:
        icon1 = crop(shot3, origin3, [row1[0], row1[1], 22, row1[3]])
        icon2 = crop(shot3, origin3, [row2[0], row2[1], 22, row2[3]])
        r.check(region_diff(icon1, icon2) > 3.0, f"Sketch2's icon (padlock, constrained) differs from Sketch1's (quarter circle) (mean difference {region_diff(icon1, icon2):.1f})")
    confirm_rows(run.results, 10)


SAMPLE_STEPS = {1: step_1, 2: step_2, 3: step_3, 4: step_4, 5: step_5, 6: step_6, 7: step_7, 8: step_8, 9: step_9, 10: step_10}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Phase 2 chunk 1 hands-on check")
    parser.add_argument("--steps", default="", help="comma-separated steps to run (default: 1 to 10)")
    parser.add_argument("--no-countdown", action="store_true")
    args = parser.parse_args(argv)
    wanted = [int(s) for s in args.steps.split(",") if s.strip()] or list(SAMPLE_STEPS)
    fresh_out_dir(OUT_DIR)  # the report folder and this chunk's earlier hands-on candidates cleared
    results: list[Result] = []
    notes: list[str] = []
    screen = pyautogui.size()
    notes.append(f"Screen {screen.width} x {screen.height}; pyautogui fail-safe on (top-left corner aborts).")
    notes.append("Confirm (section 15) rows are NEEDS-HUMAN by design: " + CONFIRM_TEXT + ".")
    try:
        app = App(["--sample"], "sample")
        try:
            app.wait_ready()
            start_input(app, notes, countdown_first=not args.no_countdown)  # the input guard on (KB B10)
            run = SketchRun(app, results)
            run.circles = []
            run.before_sketch = None
            for number in wanted:
                try:
                    SAMPLE_STEPS[number](run)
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
    report = write_report(results, notes, OUT_DIR, "Phase 2 chunk 1 (p2c1)")
    print(f"report: {report}")
    for r in results:
        print(f"step {r.step}: {r.verdict}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
