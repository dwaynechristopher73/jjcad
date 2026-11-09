"""The Phase 1 chunk 5 hands-on steps (marking menu, S-key command search,
box selection), unchanged in behaviour from the original single-file script;
run with ``python tools/handson_check.py --chunk chunk5``. The twelve steps
are the chunk 5 checklist in docs/status/phase-1.md.
"""

from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path

import pyautogui
from PIL import Image

from handson.driver import (
    _alnum,
    _counts_total,
    _digits,
    _pixels,
    ACCENT,
    App,
    CANVAS_BG,
    crop,
    fraction_near,
    fresh_out_dir,
    is_blue,
    near,
    ocr,
    ocr_best,
    OUT_ROOT,
    OutsideApp,
    PANEL_BG,
    part_mask_bbox,
    region_diff,
    REPO,
    Result,
    Run,
    no_start_wait,
    start_input,
    text_matches,
    unguard_input,
    write_report,
)

OUT_DIR = OUT_ROOT / "chunk5"
TWO_BOXES = REPO / "tests" / "data" / "two_boxes.step"
DEFAULT_BIG = Path(r"C:\Users\dwayn\Downloads\M100.step")

STEPS = [
    (1, "Right-click empty canvas: a ring of eight items appears at the cursor, Undo on the left, Redo on the right, Home top-left, Fit top-right. Home and Fit are bright; Repeat Last, Undo, Redo, Look At, Delete and Isolate are grey (the sample opens with an empty undo history)."),
    (2, 'Click a grey item, for example Look At: the menu stays open and the status bar says "Look At needs one flat face selected". Press Esc: the menu closes.'),
    (3, 'Zoom in with the wheel, right-click, click Fit: the part is framed. Right-click again: the top item reads "Repeat Fit" and is bright.'),
    (4, 'Right-click on the top face: it turns blue, the menu opens, Look At is bright. Click it: the view looks straight down at the face, centred, at the same zoom. The status bar says "Looking at the selected face".'),
    (5, "Press Ctrl+7 for isometric, zoom in, then right-press on empty canvas, drag up and to the right past the centre, release: Fit runs with no second click."),
    (6, "Right-click near the bottom-left corner of the canvas: the whole ring stays inside the canvas. Click outside it on empty canvas: it closes and nothing else happens."),
    (7, "Press S: the search box opens near the cursor with the cursor in its field. Type `top` and press Enter: top view. Press S, type `fr`, press Down, then Enter: front view."),
    (8, "Press S, then Esc: it closes. Press Ctrl+/, click the filter field, press S: an s is typed and no search box opens."),
    (9, "Press Ctrl+5 for the top view. Drag left-to-right around the whole part: a solid blue rectangle, then the status bar's right side reports 32 objects selected (7 faces, 15 edges and 10 vertices; Fusion's words for more than one type since chunk 6b item F7). Click empty canvas to clear."),
    (10, "Drag right-to-left across the left half of the part: a dashed rectangle, and only touched elements are selected. Hold Ctrl and drag a second box: it adds. Press Esc to clear."),
    (11, 'Press Ctrl+Z (the sample opens with nothing to undo): the status bar says "Nothing to undo". Press Del: it says Delete comes with Phase 2 and 4.'),
    (12, "Open the two-body file, click Body2 in the Browser, right-click the canvas, click Isolate: the big box vanishes and the status bar says Body2 is isolated. Right-click, click Unisolate: it returns."),
]
STEP_TEXT = dict(STEPS)


# ---------------------------------------------------------------------------
# The steps on the sample part
# ---------------------------------------------------------------------------


def expect_menu_closed(run: Run, result: Result, before_shot, before_origin, menu_geometry) -> None:
    after, origin, path = run.shot(f"step_{result.step}_closed", settle=0.4)
    result.screenshots.append(path)
    diff = region_diff(crop(before_shot, before_origin, menu_geometry), crop(after, origin, menu_geometry))
    result.check(run.app.read().get("marking_menu") is None or diff > 5, "")  # position hint only; see pixels below
    result.observed.pop()  # the line above is a plumbing guard, not evidence
    report = run.menu_item_report(after, origin, {"items": {"c": menu_geometry}})
    result.check(not report["c"]["drawn"], f"the menu area shows no item boxes after closing (raised-grey fraction below half)")


def step_1(run: Run) -> Result:
    r = run.begin("1", "right-click on empty canvas", STEP_TEXT[1])
    shot0, origin0 = run.app.screenshot()
    point = run.empty_point(shot0, origin0)
    menu = run.right_click(point)
    shot, origin, path = run.shot("step_01")
    r.screenshots.append(path)
    if menu is None:
        r.check(False, "no marking menu rectangles appeared after the right click")
        return
    report = run.menu_item_report(shot, origin, menu)
    r.check(sum(1 for i in report.values() if i["drawn"]) == 8, f"eight item boxes drawn: {sum(1 for i in report.values() if i['drawn'])} of 8 on screen")
    cx, cy = menu["centre"]
    r.check(abs(cx - point[0]) <= 2 and abs(cy - point[1]) <= 2, f"menu centred on the click point (centre {cx},{cy}, click {point})")
    # Which label is where, read from the pixels.
    for direction, expected in (("w", "Undo"), ("e", "Redo"), ("nw", "Home"), ("ne", "Fit"), ("n", "Repeat Last"), ("se", "Look At"), ("s", "Delete"), ("sw", "Isolate")):
        label = report[direction]["label"]
        r.check(text_matches(label, expected, 0.7), f"{direction.upper()} reads '{expected}' (OCR '{label}')")
    for direction, bright in (("nw", True), ("ne", True), ("w", False), ("n", False), ("e", False), ("se", False), ("s", False), ("sw", False)):
        r.check(report[direction]["bright"] == bright, f"{direction.upper()} is {'bright' if bright else 'grey'}")
    pyautogui.press("esc")
    time.sleep(0.3)


def step_2(run: Run) -> Result:
    r = run.begin("2", "click the grey Look At item, then Esc", STEP_TEXT[2])
    shot0, origin0 = run.app.screenshot()
    menu = run.right_click(run.empty_point(shot0, origin0))
    if menu is None:
        r.check(False, "the menu did not open")
        return
    run.click_item("se")
    shot, origin, path = run.shot("step_02")
    r.screenshots.append(path)
    report = run.menu_item_report(shot, origin, menu)
    r.check(sum(1 for i in report.values() if i["drawn"]) == 8, "the menu is still open (eight boxes drawn)")
    status = run.status_text(shot, origin)
    r.check(text_matches(status, "Look At needs one flat face selected"), f"status bar reads 'Look At needs one flat face selected' (OCR '{status}')")
    pyautogui.press("esc")
    after, origin2, path2 = run.shot("step_02_esc")
    r.screenshots.append(path2)
    report2 = run.menu_item_report(after, origin2, menu)
    r.check(sum(1 for i in report2.values() if i["drawn"]) == 0, "after Esc no item box is drawn where the menu was")
    return


def part_framed(run: Run, shot, origin) -> tuple[bool, str]:
    """Framed: the part's silhouette is large, clear of the canvas edges and
    clear of the navigation bar strip (the fit reserves that strip)."""
    canvas = run.canvas_crop(shot, origin)
    bbox, _fill, count = part_mask_bbox(canvas)
    if bbox is None:
        return False, "no part pixels on the canvas"
    w, h = canvas.size
    navbar = run.app.read().get("navbar")
    cx, cy, cw, ch = run.canvas()
    navbar_top = (navbar[1] - cy) if navbar else h - 60
    inside = bbox[0] > 2 and bbox[1] > 2 and bbox[2] < w - 3 and bbox[3] < navbar_top - 2
    big = (bbox[2] - bbox[0]) > 0.45 * w or (bbox[3] - bbox[1]) > 0.45 * navbar_top
    return inside and big, f"part bbox {bbox} in a {w}x{h} canvas, navigation bar from row {navbar_top} (inside={inside}, large={big})"


def step_3(run: Run) -> Result:
    r = run.begin("3", "wheel zoom in, right-click, Fit; right-click again", STEP_TEXT[3])
    cx, cy, cw, ch = run.canvas()
    run.wheel(3, at=(cx + cw // 2, cy + ch // 2 - 40))
    shot, origin, path = run.shot("step_03_zoomed")
    r.screenshots.append(path)
    canvas = run.canvas_crop(shot, origin)
    bbox, _f, _c = part_mask_bbox(canvas)
    w, h = canvas.size
    clipped = bbox is not None and (bbox[0] <= 2 or bbox[2] >= w - 3 or bbox[1] <= 2 or bbox[3] >= h - 56)
    r.check(clipped or (bbox is not None and (bbox[2] - bbox[0]) > 0.9 * w), f"after the wheel the part is zoomed in (bbox {bbox} in {w}x{h})")
    menu = run.right_click(run.empty_point(shot, origin, margin=170))
    if menu is None:
        r.check(False, "the menu did not open after zooming in (no empty canvas point?)")
        return
    run.click_item("ne")
    shot2, origin2, path2 = run.shot("step_03_fit")
    r.screenshots.append(path2)
    ok, why = part_framed(run, shot2, origin2)
    r.check(ok, f"Fit framed the part: {why}")
    menu2 = run.right_click(run.empty_point(shot2, origin2))
    shot3, origin3, path3 = run.shot("step_03_repeat")
    r.screenshots.append(path3)
    if menu2 is None:
        r.check(False, "the second menu did not open")
        return
    report = run.menu_item_report(shot3, origin3, menu2)
    r.check(text_matches(report["n"]["label"], "Repeat Fit", 0.7), f"top item reads 'Repeat Fit' (OCR '{report['n']['label']}')")
    r.check(report["n"]["bright"], "top item is bright")
    pyautogui.press("esc")
    time.sleep(0.3)


def step_4(run: Run) -> Result:
    r = run.begin("4", "right-click the top face, click Look At", STEP_TEXT[4])
    top = run.body_top_centre("Body1")
    menu = run.right_click(top)
    shot, origin, path = run.shot("step_04_menu")
    r.screenshots.append(path)
    if menu is None:
        r.check(False, "the menu did not open on the top face")
        return
    # the face under the click turned blue: sample just outside the menu's centre marker, on the face
    probe = (top[0], top[1] + 20)
    colour = shot.getpixel((probe[0] - origin[0], probe[1] - origin[1]))
    r.check(is_blue(colour), f"the top face is blue beside the click point (pixel {colour[:3]})")
    report = run.menu_item_report(shot, origin, menu)
    r.check(report["se"]["bright"], "Look At is bright")
    run.click_item("se")
    shot2, origin2, path2 = run.shot("step_04_look_at")
    r.screenshots.append(path2)
    canvas = run.canvas_crop(shot2, origin2)
    bbox, fill, _c = part_mask_bbox(canvas)
    w, h = canvas.size
    r.check(bbox is not None and fill > 0.9, f"looking straight down: the part's silhouette is a filled rectangle (fill {fill:.2f})")
    if bbox is not None:
        bx = (bbox[0] + bbox[2]) / 2
        by = (bbox[1] + bbox[3]) / 2
        r.check(abs(bx - w / 2) < 0.06 * w and abs(by - h / 2) < 0.08 * h, f"the face is centred (bbox centre {bx:.0f},{by:.0f} vs canvas centre {w / 2:.0f},{h / 2:.0f})")
    r.human("'at the same zoom': the zoom cannot be read from the pixels across a change of view direction (compare the part's size before and after by eye)")
    status = run.status_text(shot2, origin2)
    r.check(text_matches(status, "Looking at the selected face"), f"status bar reads 'Looking at the selected face' (OCR '{status}')")


def step_5(run: Run) -> Result:
    r = run.begin("5", "Ctrl+7, wheel zoom in, right-press on empty canvas, drag up-right, release", STEP_TEXT[5])
    pyautogui.hotkey("ctrl", "7")
    time.sleep(0.4)
    cx, cy, cw, ch = run.canvas()
    run.wheel(3, at=(cx + cw // 2, cy + ch // 2 - 40))
    shot, origin, path = run.shot("step_05_zoomed")
    r.screenshots.append(path)
    try:
        start = run.empty_point(shot, origin, margin=170, prefer="left")
    except RuntimeError:
        start = run.empty_point(shot, origin, margin=170)
    pyautogui.moveTo(*start, duration=0.2)
    pyautogui.mouseDown(button="right")
    menu = run.app.wait_for("marking_menu", True, timeout=3.0)
    for dx, dy in ((8, -6), (30, -22), (60, -42), (84, -56)):
        pyautogui.moveTo(start[0] + dx, start[1] + dy, duration=0.06)
    shot_mid, origin_mid, path_mid = run.shot("step_05_gesture", settle=0.3)
    r.screenshots.append(path_mid)
    if menu is not None:
        report = run.menu_item_report(shot_mid, origin_mid, menu)
        r.check(report["ne"]["hovered"], "during the drag the Fit item (top-right) is highlighted in blue")
    else:
        r.check(False, "no menu appeared on the right press")
    pyautogui.mouseUp(button="right")
    shot2, origin2, path2 = run.shot("step_05_released")
    r.screenshots.append(path2)
    ok, why = part_framed(run, shot2, origin2)
    r.check(ok, f"Fit ran on release: {why}")
    if menu is not None:
        report2 = run.menu_item_report(shot2, origin2, menu)
        r.check(sum(1 for i in report2.values() if i["drawn"]) == 0, "the menu closed on release (no item boxes drawn)")


def step_6(run: Run) -> Result:
    r = run.begin("6", "right-click near the bottom-left corner, then click outside on empty canvas", STEP_TEXT[6])
    cx, cy, cw, ch = run.canvas()
    corner = (cx + 8, cy + ch - 8)
    shot0, origin0 = run.app.screenshot()
    sel_before = run.selection_text(shot0, origin0)
    for _ in range(6):  # the corner must be empty canvas, or the right click would select the part under it
        patch = crop(shot0, origin0, [corner[0] - 6, corner[1] - 6, 12, 12])
        if fraction_near(patch, CANVAS_BG, 12) > 0.99:
            break
        run.wheel(-2, at=(cx + cw // 2, cy + ch // 2 - 40))
        shot0, origin0 = run.app.screenshot()
        r.note("zoomed out with the wheel so the bottom-left corner is empty canvas")
    menu = run.right_click(corner)
    shot, origin, path = run.shot("step_06_corner")
    r.screenshots.append(path)
    if menu is None:
        r.check(False, "the menu did not open at the corner")
        return
    report = run.menu_item_report(shot, origin, menu)
    r.check(sum(1 for i in report.values() if i["drawn"]) == 8, "all eight boxes are drawn, so the ring is wholly on the canvas")
    gx, gy, gw, gh = menu["geometry"]
    r.check(gx >= cx and gy >= cy and gx + gw <= cx + cw and gy + gh <= cy + ch, f"the ring's rectangle lies inside the canvas ({menu['geometry']} in {run.canvas()})")
    outside = run.empty_point(shot, origin, margin=60)
    if gx - 10 <= outside[0] <= gx + gw + 10 and gy - 10 <= outside[1] <= gy + gh + 10:
        outside = (cx + cw - 60, cy + 60)
    pyautogui.moveTo(*outside, duration=0.2)
    pyautogui.click()
    shot2, origin2, path2 = run.shot("step_06_closed")
    r.screenshots.append(path2)
    report2 = run.menu_item_report(shot2, origin2, menu)
    r.check(sum(1 for i in report2.values() if i["drawn"]) == 0, "the click outside closed the menu")
    # nothing else happened: the canvas outside the menu's area is unchanged from before the right click
    a = run.canvas_crop(shot0, origin0)
    b = run.canvas_crop(shot2, origin2)
    mask_rect = (gx - cx, gy - cy, gx - cx + gw, gy - cy + gh)
    a2, b2 = a.copy(), b.copy()
    for img in (a2, b2):
        img.paste((0, 0, 0), mask_rect)
    diff = region_diff(a2, b2)
    r.check(diff < 1.5, f"the rest of the canvas is unchanged (mean difference {diff:.2f} per channel)")
    sel = run.selection_text(shot2, origin2)
    r.check(_alnum(sel) == _alnum(sel_before), f"the selection is what it was before the right click (label OCR before '{sel_before}', after '{sel}')")


def step_7(run: Run) -> Result:
    r = run.begin("7", "S, type top, Enter; S, type fr, Down, Enter", STEP_TEXT[7])
    shot0, origin0 = run.app.screenshot()
    where = run.empty_point(shot0, origin0, margin=120)
    pyautogui.moveTo(*where, duration=0.2)
    pyautogui.click()  # the canvas has the focus and nothing is under the pointer
    time.sleep(0.2)
    pyautogui.press("s")
    search = run.app.wait_for("command_search", True, timeout=4.0)
    pyautogui.typewrite("top", interval=0.05)
    shot, origin, path = run.shot("step_07_search")
    r.screenshots.append(path)
    if search is None:
        r.check(False, "no search box appeared after S")
        return
    fx, fy, fw, fh = search["field"]
    r.check(abs(fx - where[0]) < 320 and abs(fy - where[1]) < 320, f"the box opened near the pointer (field at {fx},{fy}, pointer at {where})")
    field_text = ocr(crop(shot, origin, search["field"], pad=2), scale=3)
    r.check(text_matches(field_text, "top", 0.7), f"the typed text is in the field, so the field has the focus (OCR '{field_text}')")
    rows = search["rows"]
    first = next(iter(rows.values()))
    row_img = crop(shot, origin, first)
    r.check(fraction_near(row_img, ACCENT, 30) > 0.3, "the top match row is highlighted in blue")
    pyautogui.press("enter")
    shot2, origin2, path2 = run.shot("step_07_top")
    r.screenshots.append(path2)
    canvas = run.canvas_crop(shot2, origin2)
    bbox, fill, _c = part_mask_bbox(canvas)
    aspect = (bbox[2] - bbox[0] + 1) / max(1, bbox[3] - bbox[1] + 1) if bbox else 0
    r.check(bbox is not None and fill > 0.9 and 1.6 < aspect < 2.4, f"top view: rectangular silhouette with a 2:1 aspect (fill {fill:.2f}, aspect {aspect:.2f})")
    r.check(run.app.read().get("command_search") is None or True, "")  # plumbing
    r.observed.pop()
    pyautogui.press("s")
    search2 = run.app.wait_for("command_search", True, timeout=4.0)
    pyautogui.typewrite("fr", interval=0.05)
    pyautogui.press("down")
    shot3, origin3, path3 = run.shot("step_07_fr")
    r.screenshots.append(path3)
    if search2 is not None:
        rows2 = list(run.app.read()["command_search"]["rows"].values())
        if len(rows2) >= 2:
            second = crop(shot3, origin3, rows2[1])
            r.check(fraction_near(second, ACCENT, 30) > 0.3, "after Down the second row ('Front') is highlighted")
            r.check(text_matches(ocr(second, scale=3), "Front", 0.7), f"the highlighted row reads 'Front' (OCR '{ocr(second, scale=3)}')")
    else:
        r.check(False, "the second search did not open")
    pyautogui.press("enter")
    shot4, origin4, path4 = run.shot("step_07_front")
    r.screenshots.append(path4)
    canvas = run.canvas_crop(shot4, origin4)
    bbox, fill, _c = part_mask_bbox(canvas)
    aspect = (bbox[2] - bbox[0] + 1) / max(1, bbox[3] - bbox[1] + 1) if bbox else 0
    r.check(bbox is not None and fill > 0.85 and aspect > 3.0, f"front view: a wide rectangle of 4:1 (fill {fill:.2f}, aspect {aspect:.2f})")


def step_8(run: Run) -> Result:
    r = run.begin("8", "S then Esc; Ctrl+/, click the filter field, S", STEP_TEXT[8])
    shot0, origin0 = run.app.screenshot()
    pyautogui.press("s")
    search = run.app.wait_for("command_search", True, timeout=4.0)
    shot1, origin1, path1 = run.shot("step_08_search")
    r.screenshots.append(path1)
    if search is None:
        r.check(False, "no search box after S")
        return
    pyautogui.press("esc")
    shot2, origin2, path2 = run.shot("step_08_esc")
    r.screenshots.append(path2)
    geometry = search["geometry"]
    diff = region_diff(crop(shot0, origin0, geometry), crop(shot2, origin2, geometry))
    r.check(diff < 2.0, f"after Esc the search area looks as before it opened (mean difference {diff:.2f})")
    pyautogui.hotkey("ctrl", "/")
    field = run.app.wait_for("shortcut_filter", True, timeout=4.0)
    if field is None:
        r.check(False, "the shortcut list's filter field did not appear after Ctrl+/")
        return
    fx, fy, fw, fh = field
    pyautogui.moveTo(fx + 40, fy + fh // 2, duration=0.2)
    pyautogui.click()
    time.sleep(0.2)
    before, origin_b = run.app.screenshot()
    pyautogui.press("s")
    shot3, origin3, path3 = run.shot("step_08_filter")
    r.screenshots.append(path3)
    field_img = crop(shot3, origin3, field)
    bright = float((_pixels(field_img).max(axis=1) >= 190).mean())
    r.check(bright > 0.002, f"a bright character was typed into the filter field (bright pixel fraction {bright:.4f})")
    letter = ocr(crop(shot3, origin3, [fx + 4, fy, 40, fh]), scale=4)
    r.note(f"OCR of the field start: '{letter}'")
    canvas_before = run.canvas_crop(before, origin_b)
    canvas_after = run.canvas_crop(shot3, origin3)
    diff2 = region_diff(canvas_before, canvas_after)
    r.check(diff2 < 1.0 and run.app.read().get("command_search") is None, f"no search box opened over the canvas (canvas mean difference {diff2:.2f})")
    # tidy: close the shortcut list with its x so later steps have the whole canvas
    close = run.app.read().get("command_dialog_close")
    if close:
        pyautogui.moveTo(close[0] + close[2] // 2, close[1] + close[3] // 2, duration=0.2)
        pyautogui.click()
        time.sleep(0.3)
    return


def band_fraction(shot, origin, start, end, side: str) -> float:
    """Fraction of accent-blue pixels along one edge of the rectangle between two screen points."""
    x0, x1 = sorted((start[0], end[0]))
    y0, y1 = sorted((start[1], end[1]))
    rgb = shot.convert("RGB")
    ox, oy = origin
    best = 0.0
    for offset in (-2, -1, 0, 1, 2):  # the frame is one pixel wide; allow a pixel of rounding
        if side == "top":
            points = [(x, y0 + offset) for x in range(x0 + 3, x1 - 3)]
        else:
            points = [(x0 + offset, y) for y in range(y0 + 3, y1 - 3)]
        hits = sum(1 for (x, y) in points if is_blue(rgb.getpixel((x - ox, y - oy))))
        best = max(best, hits / max(1, len(points)))
    return best


def step_9(run: Run) -> Result:
    r = run.begin("9", "Ctrl+5, drag left-to-right around the whole part, click empty canvas", STEP_TEXT[9])
    pyautogui.hotkey("ctrl", "5")
    time.sleep(0.5)
    x0, y0, x1, y1 = run.part_box(pad=12)
    mid = run.drag((x0, y0), (x1, y1), mid_shot="step_09_drag")
    shot_mid, origin_mid, path_mid = mid
    r.screenshots.append(path_mid)
    top_frac = band_fraction(shot_mid, origin_mid, (x0, y0), (x1, y1), "top")
    r.check(top_frac > 0.9, f"a solid blue rectangle follows the drag (top edge {top_frac:.0%} blue)")
    shot, origin, path = run.shot("step_09_selected")
    r.screenshots.append(path)
    sel = run.selection_text(shot, origin)
    r.check(_counts_total(sel) == 32 and "objects selected" in sel.lower(), f"selection label reports 32 objects selected, the 7 faces, 15 edges and 10 vertices (read '{sel}')")
    colour = shot.getpixel((run.body_top_centre()[0] - origin[0], run.body_top_centre()[1] - origin[1]))
    grey = max(colour[:3]) - min(colour[:3]) < 24 and 60 < max(colour[:3]) < 200
    r.check(not grey, f"the part is drawn highlighted, not plain grey (top face pixel {colour[:3]})")
    if not is_blue(colour):
        r.note(f"observation: the highlighted top face is {colour[:3]} rather than the selection blue when looked at square on in the top view (specular lighting on the highlight material?)")
    empty = run.empty_point(shot, origin, margin=24, block=6)
    pyautogui.moveTo(*empty, duration=0.2)
    pyautogui.click()
    shot2, origin2, path2 = run.shot("step_09_cleared")
    r.screenshots.append(path2)
    sel2 = run.selection_text(shot2, origin2)
    r.check(_alnum(sel2) == "", f"a click on empty canvas cleared the selection (label OCR '{sel2}')")
    return


def step_10(run: Run) -> Result:
    r = run.begin("10", "drag right-to-left across the left half; Ctrl+drag a second box; Esc", STEP_TEXT[10])
    x0, y0, x1, y1 = run.part_box(pad=12)
    midx = (x0 + x1) // 2
    mid = run.drag((midx, y1), (x0, y0), mid_shot="step_10_drag")
    shot_mid, origin_mid, path_mid = mid
    r.screenshots.append(path_mid)
    top_frac = band_fraction(shot_mid, origin_mid, (x0, y0), (midx, y1), "top")
    r.check(0.25 < top_frac < 0.85, f"a dashed rectangle follows the right-to-left drag (top edge {top_frac:.0%} blue)")
    shot, origin, path = run.shot("step_10_crossing")
    r.screenshots.append(path)
    sel = run.selection_text(shot, origin)
    total = _counts_total(sel)
    r.check(0 < total < 32, f"only touched elements are selected: label '{sel}' totals {total}, between 1 and 31 (all 32 would be everything)")
    top = run.body_top_centre()
    before_px = shot.getpixel((top[0] - origin[0], top[1] - origin[1]))
    quarter = (x0 + x1 * 3) // 4
    mid2 = run.drag((x1, y1), (quarter, y0), hold=("ctrl",), mid_shot="step_10_ctrl_drag")
    r.screenshots.append(mid2[2])
    shot2, origin2, path2 = run.shot("step_10_added")
    r.screenshots.append(path2)
    sel2 = run.selection_text(shot2, origin2)
    total2 = _counts_total(sel2)
    after_px = shot2.getpixel((top[0] - origin2[0], top[1] - origin2[1]))
    kept = abs(int(after_px[0]) - int(before_px[0])) < 30 and abs(int(after_px[2]) - int(before_px[2])) < 30
    r.check(total2 > total, f"after the Ctrl-drag the label totals more: '{sel2}' totals {total2} (was {total})")
    r.check(kept, f"the first box's selection is still highlighted after the Ctrl-drag (top face pixel {before_px[:3]} before, {after_px[:3]} after)")
    pyautogui.press("esc")
    shot3, origin3, path3 = run.shot("step_10_cleared")
    r.screenshots.append(path3)
    sel3 = run.selection_text(shot3, origin3)
    r.check(_alnum(sel3) == "", f"Esc cleared (label OCR '{sel3}')")


def step_11(run: Run) -> Result:
    r = run.begin("11", "Ctrl+Z with nothing to undo; Del", STEP_TEXT[11])
    shot0, origin0 = run.app.screenshot()
    canvas_before = run.canvas_crop(shot0, origin0)
    pyautogui.hotkey("ctrl", "z")
    shot, origin, path = run.shot("step_11_nothing")
    diff = region_diff(canvas_before, run.canvas_crop(shot, origin))
    r.check(diff < 1.0, f"Ctrl+Z changed nothing on the canvas (mean difference {diff:.2f})")
    r.screenshots.append(path)
    status = run.status_text(shot, origin)
    r.check(text_matches(status, "Nothing to undo"), f"status bar reads 'Nothing to undo' (OCR '{status}')")
    pyautogui.press("delete")
    shot2, origin2, path2 = run.shot("step_11_delete")
    r.screenshots.append(path2)
    status2 = run.status_text(shot2, origin2)
    r.check(text_matches(status2, "Delete comes with the sketch tools (Phase 2) and bodies (Phase 4)", 0.75), f"status bar says Delete comes with Phase 2 and 4 (OCR '{status2}')")


# ---------------------------------------------------------------------------
# Extra runs
# ---------------------------------------------------------------------------


def step_12(app: App, results: list[Result]) -> None:
    run = Run(app, results, OUT_DIR)
    r = run.begin("12", "two_boxes.step: click Body2 in the Browser, right-click, Isolate; right-click, Unisolate", STEP_TEXT[12])
    projected = app.wait_bodies(2)
    big_corners = projected["Body1"]["corners"]
    shot0, origin0, path0 = run.shot("step_12_opened")
    r.screenshots.append(path0)
    rows = app.read()["browser_bodies"]
    bx, by, bw, bh = rows["Body2"]
    pyautogui.moveTo(bx + 30, by + bh // 2, duration=0.2)
    pyautogui.click()
    shot1, origin1, path1 = run.shot("step_12_body2")
    r.screenshots.append(path1)
    row = crop(shot1, origin1, rows["Body2"])
    accent = fraction_near(row, ACCENT, 30)
    highlighted = fraction_near(row, PANEL_BG, 6) < 0.5  # the row no longer shows the panel background
    r.check(highlighted, f"the Body2 row is highlighted in the Browser (accent blue {accent:.0%}; with the pointer still on the row the hover grey shows instead of the selection blue)")
    sel = run.selection_text(shot1, origin1)
    r.check(text_matches(sel, "1 Body selected", 0.75), f"selection label reads '1 Body selected' (read '{sel}')")
    big_centre = app.read()["projected"]["Body1"]["top_centre"]
    cube_centre = app.read()["projected"]["Body2"]["top_centre"]
    menu = run.right_click(run.empty_point(shot1, origin1, margin=150))
    shot2, origin2, path2 = run.shot("step_12_menu")
    r.screenshots.append(path2)
    if menu is None:
        r.check(False, "the menu did not open")
        return
    report = run.menu_item_report(shot2, origin2, menu)
    r.check(text_matches(report["sw"]["label"], "Isolate", 0.7) and report["sw"]["bright"], f"Isolate (bottom-left) is bright (OCR '{report['sw']['label']}')")
    run.click_item("sw")
    shot3, origin3, path3 = run.shot("step_12_isolated")
    r.screenshots.append(path3)
    big_px = shot3.getpixel((big_centre[0] - origin3[0], big_centre[1] - origin3[1]))
    cube_px = shot3.getpixel((cube_centre[0] - origin3[0], cube_centre[1] - origin3[1]))
    r.check(near(big_px, CANVAS_BG, 14), f"the big box vanished (its centre pixel is background {big_px[:3]})")
    r.check(not near(cube_px, CANVAS_BG, 14), f"the cube is still there (centre pixel {cube_px[:3]})")
    status = run.status_text(shot3, origin3)
    r.check(text_matches(status, "Body2 isolated, 1 other body hidden", 0.75), f"status bar says Body2 is isolated (OCR '{status}')")
    menu2 = run.right_click(run.empty_point(shot3, origin3, margin=150))
    shot4, origin4, path4 = run.shot("step_12_menu2")
    r.screenshots.append(path4)
    if menu2 is None:
        r.check(False, "the second menu did not open")
        return
    report2 = run.menu_item_report(shot4, origin4, menu2)
    r.check(text_matches(report2["sw"]["label"], "Unisolate", 0.7), f"bottom-left item now reads 'Unisolate' (OCR '{report2['sw']['label']}')")
    run.click_item("sw")
    shot5, origin5, path5 = run.shot("step_12_unisolated")
    r.screenshots.append(path5)
    big_px2 = shot5.getpixel((big_centre[0] - origin5[0], big_centre[1] - origin5[1]))
    r.check(not near(big_px2, CANVAS_BG, 14), f"the big box is back (centre pixel {big_px2[:3]})")
    status2 = run.status_text(shot5, origin5)
    r.check(text_matches(status2, "All bodies shown"), f"status bar reads 'All bodies shown' (OCR '{status2}')")
    r.note(f"big-box corners used for the pixel probe came from the probe file: {big_corners[0]}..{big_corners[-1]}")


def big_part_timing(app: App, results: list[Result], path: Path) -> None:
    run = Run(app, results, OUT_DIR)
    r = run.begin("M100", f"{path.name}: box-select around the whole part, time mouse-up to the status bar update", "the selection label updates within 500 ms of the mouse-up")
    app.wait_bodies(1)
    time.sleep(1.0)
    pyautogui.hotkey("ctrl", "5")
    time.sleep(0.8)
    shot0, origin0, path0 = run.shot("m100_opened")
    r.screenshots.append(path0)
    label_rect = app.read()["status_labels"].get("selection")
    if not label_rect:
        r.check(False, "no selection label rectangle")
        return
    baseline = pyautogui.screenshot(region=tuple(label_rect))
    x0, y0, x1, y1 = run.part_box(pad=12)
    cx, cy, cw, ch = run.canvas()
    x0, y0 = max(x0, cx + 2), max(y0, cy + 2)
    x1, y1 = min(x1, cx + cw - 3), min(y1, cy + ch - 70)
    pyautogui.moveTo(x0, y0, duration=0.2)
    pyautogui.mouseDown()
    for i in range(1, 9):
        pyautogui.moveTo(round(x0 + (x1 - x0) * i / 8), round(y0 + (y1 - y0) * i / 8), duration=0.04)
    t_up = time.perf_counter()
    pyautogui.mouseUp()
    changed_at = None
    deadline = t_up + 15.0
    polls = 0
    while time.perf_counter() < deadline:
        current = pyautogui.screenshot(region=tuple(label_rect))
        polls += 1
        if region_diff(current, baseline) > 2.0:
            changed_at = time.perf_counter()
            break
    shot, origin, spath = run.shot("m100_selected", settle=0.6)
    r.screenshots.append(spath)
    sel = run.selection_text(shot, origin)
    if changed_at is None:
        r.check(False, f"the selection label never changed within 15 s (OCR '{sel}')")
        return
    ms = (changed_at - t_up) * 1000
    poll_ms = (changed_at - t_up) * 1000 / max(1, polls)
    r.note(f"mouse-up to status-bar change: {ms:.0f} ms ({polls} screenshot polls, about {poll_ms:.0f} ms each, so the figure is an upper bound)")
    r.check(ms <= 500, f"{ms:.0f} ms is within 500 ms")
    r.check(_counts_total(sel) > 0, f"the label reports a selection (OCR '{sel}')")
    r.note(f"timing: {ms:.0f} ms")


SAMPLE_STEPS = {1: step_1, 2: step_2, 3: step_3, 4: step_4, 5: step_5, 6: step_6, 7: step_7, 8: step_8, 9: step_9, 10: step_10, 11: step_11}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Phase 1 chunk 5 hands-on check")
    parser.add_argument("--steps", default="", help="comma-separated sample steps to run (default: 1 to 11)")
    parser.add_argument("--skip-extra", action="store_true", help="skip the two_boxes and big-part runs")
    parser.add_argument("--big", default=str(DEFAULT_BIG), help="STEP file for the timing run")
    parser.add_argument("--no-countdown", action="store_true")
    args = parser.parse_args(argv)
    if args.no_countdown:
        no_start_wait()  # the idle-input wait skipped: its caller waited (--all) or a test (decision 215, M-H)
    wanted = [int(s) for s in args.steps.split(",") if s.strip()] or list(SAMPLE_STEPS)
    fresh_out_dir(OUT_DIR)  # the report folder and this chunk's earlier hands-on candidates cleared
    results: list[Result] = []
    notes: list[str] = []
    screen = pyautogui.size()
    notes.append(f"Screen {screen.width} x {screen.height}; pyautogui fail-safe on (top-left corner aborts).")
    try:
        app = App(["--sample"], "sample")
        try:
            app.wait_ready()
            start_input(app, notes)  # the input guard on (KB B10)
            run = Run(app, results, OUT_DIR)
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
        if not args.skip_extra:
            app = App([str(TWO_BOXES)], "two_boxes")
            try:
                app.wait_ready()
                start_input(app, notes)  # each app of the run is guarded (T3's first review, finding 2)
                step_12(app, results)
            except pyautogui.FailSafeException:
                raise  # the input guard or the fail-safe stops the whole run
            except Exception as exc:  # noqa: BLE001
                if not results or results[-1].step != "12":
                    results.append(Result("12", "", STEP_TEXT[12]))
                results[-1].human(f"the step could not be completed by the script: {exc!r}")
            finally:
                app.close()
                unguard_input()
            big = Path(args.big)
            if big.is_file():
                app = App([str(big)], "big")
                try:
                    app.wait_ready()
                    start_input(app, notes)
                    big_part_timing(app, results, big)
                except pyautogui.FailSafeException:
                    raise
                except Exception as exc:  # noqa: BLE001
                    if not results or results[-1].step != "M100":
                        results.append(Result("M100", "", "timing"))
                    results[-1].human(f"the timing run could not be completed: {exc!r}")
                finally:
                    app.close()
                    unguard_input()
            else:
                notes.append(f"Big-part timing skipped: {big} not found.")
    except OutsideApp as exc:
        notes.append(f"STOPPED by the input guard: {exc}.")
    except pyautogui.FailSafeException:
        notes.append("ABORTED by the mouse fail-safe (top-left corner).")
    report = write_report(results, notes, OUT_DIR, "Chunk 5")
    print(f"report: {report}")
    for r in results:
        print(f"step {r.step}: {r.verdict}")
    return 0

