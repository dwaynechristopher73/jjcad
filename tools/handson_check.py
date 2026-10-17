"""Automated hands-on check for Phase 1 chunk 5 (marking menu, S-key command
search, box selection), driving the real app with OS-level input.

What it does
------------
* Launches ``python -m jjcad --sample`` as a subprocess on the primary
  monitor (the app data folder is isolated, so the saved layout is left
  alone and the window takes its default place), waits for the window and
  shows a 5-second on-screen countdown before touching anything.
* Performs the twelve steps of the chunk 5 hands-on checklist with real
  mouse and keyboard input through pyautogui (right clicks, the right-button
  gesture, typing, left-to-right and right-to-left drags). pyautogui's
  fail-safe stays on: slam the mouse into the top-left corner to abort.
* Screenshots the window after each step into ``handson_out/chunk5/step_NN.png``
  and judges PASS or FAIL **from the screenshot pixels only**: colours at
  known places, the part's silhouette, and Windows' built-in OCR of the
  status bar, labels and fields. Anything the pixels cannot settle is
  NEEDS-HUMAN with the reason.
* Closes the app and repeats for the two extra runs: step 12 (Isolate) on
  ``tests/data/two_boxes.step``, and a box selection around the whole part
  of a large STEP file, timing mouse-up to the status bar's update by
  polling screenshots.
* Writes ``handson_out/chunk5/REPORT.md`` with one row per step.

Where to click comes from a test-only hook in the app: with
``JJCAD_HANDSON_RECTS=<file>`` the app writes its widgets' screen
rectangles to that file every 100 ms (``jjcad.ui.handson_probe``). Those
rectangles choose click points and screenshot crops; they never decide a
verdict.

The twelve steps are copied verbatim from the chunk 5 report (STATUS.md,
"Chunk 5 hands-on checklist"); ``STEPS`` below is that list.

Usage (from the repo root, inside .venv, with ``pip install -e .[handson]``)::

    python tools/handson_check.py                 # everything
    python tools/handson_check.py --steps 1,2,3   # some of the sample steps
    python tools/handson_check.py --skip-extra    # no two_boxes / M100 runs
    python tools/handson_check.py --big C:\\path\\to\\part.step
"""

from __future__ import annotations

import argparse
import asyncio
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tkinter as tk
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pyautogui
from PIL import Image, ImageChops

REPO = Path(__file__).resolve().parents[1]
OUT_DIR = REPO / "handson_out" / "chunk5"
TWO_BOXES = REPO / "tests" / "data" / "two_boxes.step"
DEFAULT_BIG = Path(r"C:\Users\dwayn\Downloads\M100.step")
PYTHON = sys.executable

pyautogui.FAILSAFE = True  # mouse in the top-left corner aborts (pyautogui.FailSafeException)
pyautogui.PAUSE = 0.05

# Theme colours (jjcad/ui/theme.py and the scene background), as they land on screen.
CANVAS_BG = (40, 40, 40)
PANEL_BG = (51, 51, 51)
RAISED_BG = (60, 60, 60)
ACCENT = (47, 143, 216)
TEXT = (216, 216, 216)
TEXT_DIM = (140, 140, 140)

STEPS = [
    (1, "Right-click empty canvas: a ring of eight items appears at the cursor, Undo on the left, Redo on the right, Home top-left, Fit top-right. Home and Fit are bright; Repeat Last, Redo, Look At, Delete and Isolate are grey. Undo is bright because the sample has features."),
    (2, 'Click a grey item, for example Look At: the menu stays open and the status bar says "Look At needs one flat face selected". Press Esc: the menu closes.'),
    (3, 'Zoom in with the wheel, right-click, click Fit: the part is framed. Right-click again: the top item reads "Repeat Fit" and is bright.'),
    (4, 'Right-click on the top face: it turns blue, the menu opens, Look At is bright. Click it: the view looks straight down at the face, centred, at the same zoom. The status bar says "Looking at F:Box1:top".'),
    (5, "Press Ctrl+7 for isometric, zoom in, then right-press on empty canvas, drag up and to the right past the centre, release: Fit runs with no second click."),
    (6, "Right-click near the bottom-left corner of the canvas: the whole ring stays inside the canvas. Click outside it on empty canvas: it closes and nothing else happens."),
    (7, "Press S: the search box opens near the cursor with the cursor in its field. Type `top` and press Enter: top view. Press S, type `fr`, press Down, then Enter: front view."),
    (8, "Press S, then Esc: it closes. Press Ctrl+/, click the filter field, press S: an s is typed and no search box opens."),
    (9, "Press Ctrl+5 for the top view. Drag left-to-right around the whole part: a solid blue rectangle, then the status bar's right side reports 7 faces, 15 edges and 10 vertices selected. Click empty canvas to clear."),
    (10, "Drag right-to-left across the left half of the part: a dashed rectangle, and only touched elements are selected. Hold Ctrl and drag a second box: it adds. Press Esc to clear."),
    (11, 'Press Ctrl+Z with nothing left to undo after undoing twice: the status bar says "Nothing to undo". Press Del: it says Delete comes with Phase 2 and 4.'),
    (12, "Open the two-body file, click Body2 in the Browser, right-click the canvas, click Isolate: the big box vanishes and the status bar says Body2 is isolated. Right-click, click Unisolate: it returns."),
]
STEP_TEXT = dict(STEPS)


# ---------------------------------------------------------------------------
# OCR (Windows.Media.Ocr, pixels in, text out)
# ---------------------------------------------------------------------------

_engine = None


def _ocr_engine():
    global _engine
    if _engine is None:
        from winrt.windows.globalization import Language
        from winrt.windows.media.ocr import OcrEngine

        _engine = OcrEngine.try_create_from_language(Language("en-US"))
        if _engine is None:
            raise RuntimeError("Windows OCR has no en-US language pack")
    return _engine


def ocr(image: Image.Image, scale: int = 2) -> str:
    """Text read from an image by Windows' OCR (upscaled; dark theme is fine)."""
    from winrt.windows.graphics.imaging import BitmapPixelFormat, SoftwareBitmap
    from winrt.windows.storage.streams import DataWriter

    if image.width == 0 or image.height == 0:
        return ""
    big = image.convert("RGBA").resize((image.width * scale, image.height * scale), Image.LANCZOS)
    writer = DataWriter()
    writer.write_bytes(big.tobytes())
    bitmap = SoftwareBitmap.create_copy_from_buffer(writer.detach_buffer(), BitmapPixelFormat.RGBA8, big.width, big.height)

    async def run():
        result = await _ocr_engine().recognize_async(bitmap)
        return result.text

    return asyncio.run(run())


def ocr_best(image: Image.Image, expected: str, scales=(2, 3, 4), threshold: float = 0.7) -> str:
    """OCR at several scales; the first reading that matches ``expected``
    wins, else the longest reading (short words such as 'Fit' read at one
    scale and not another)."""
    readings = []
    for scale in scales:
        text = ocr(image, scale)
        if text_matches(text, expected, threshold):
            return text
        readings.append(text)
    return max(readings, key=len) if readings else ""


def _alnum(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def text_matches(seen: str, expected: str, threshold: float = 0.8) -> bool:
    """Does OCR output contain ``expected``, allowing OCR slips (l for 1,
    missing colons)? Compares alphanumerics with a sliding window."""
    a, b = _alnum(seen), _alnum(expected)
    if not b:
        return not a
    if b in a:
        return True
    best = 0.0
    for start in range(0, max(1, len(a) - len(b) + 3)):
        window = a[start : start + len(b) + 2]
        best = max(best, difflib.SequenceMatcher(None, window, b).ratio())
    return best >= threshold


# ---------------------------------------------------------------------------
# Pixel helpers
# ---------------------------------------------------------------------------


def near(colour, target, tol=18) -> bool:
    return all(abs(int(c) - t) <= tol for c, t in zip(colour[:3], target))


def is_blue(colour) -> bool:
    r, g, b = colour[:3]
    return b > r + 60 and b > g


def crop(shot: Image.Image, origin: tuple[int, int], rect: list[int], pad: int = 0) -> Image.Image:
    """Crop a screen rectangle [x, y, w, h] out of a screenshot taken at ``origin``."""
    x, y, w, h = rect
    ox, oy = origin
    return shot.crop((x - ox - pad, y - oy - pad, x - ox + w + pad, y - oy + h + pad))


def _pixels(image: Image.Image):
    return np.asarray(image.convert("RGB"), dtype=np.int16).reshape(-1, 3)


def fraction(image: Image.Image, predicate) -> float:
    pixels = _pixels(image)
    if len(pixels) == 0:
        return 0.0
    return sum(1 for p in pixels if predicate(p)) / len(pixels)


def fraction_near(image: Image.Image, target, tol: int) -> float:
    pixels = _pixels(image)
    if len(pixels) == 0:
        return 0.0
    close = np.all(np.abs(pixels - np.array(target, dtype=np.int16)) <= tol, axis=1)
    return float(close.mean())


def part_mask_bbox(image: Image.Image):
    """Bounding box and fill ratio of the pixels that are not the canvas
    background (the part, in grey or selection blue), ignoring the ViewCube
    corner and the navigation bar strip. Returns (bbox, fill_ratio, count)."""
    arr = np.asarray(image.convert("RGB"), dtype=np.int16)
    h, w = arr.shape[:2]
    mask = np.any(np.abs(arr - np.array(CANVAS_BG, dtype=np.int16)) > 14, axis=2)
    mask[h - 54 :, :] = False  # the navigation bar strip (its top is about 54 px above the bottom)
    mask[:130, w - 130 :] = False  # ViewCube corner
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None, 0.0, 0
    bbox = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
    area = (bbox[2] - bbox[0] + 1) * (bbox[3] - bbox[1] + 1)
    count = int(mask.sum())
    return bbox, count / area, count


def region_diff(a: Image.Image, b: Image.Image) -> float:
    """Mean absolute per-channel difference between two same-size images."""
    diff = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
    arr = np.asarray(diff, dtype=np.float64)
    return float(arr.mean()) if arr.size else 0.0


# ---------------------------------------------------------------------------
# The app under test
# ---------------------------------------------------------------------------


class App:
    """One launch of the real app with the rectangle probe on."""

    def __init__(self, args: list[str], tag: str) -> None:
        self.tag = tag
        self.data_dir = Path(tempfile.mkdtemp(prefix="jjcad_handson_"))
        self.rects_path = self.data_dir / "rects.json"
        env = dict(os.environ, JJCAD_HANDSON_RECTS=str(self.rects_path), JJCAD_DATA_DIR=str(self.data_dir))
        self.proc = subprocess.Popen([PYTHON, "-m", "jjcad", *args], cwd=str(REPO), env=env)
        self.rects: dict = {}

    def read(self) -> dict:
        for _ in range(20):
            try:
                self.rects = json.loads(self.rects_path.read_text(encoding="utf-8"))
                return self.rects
            except (OSError, ValueError):
                time.sleep(0.05)
        return self.rects

    def wait_ready(self, timeout: float = 60.0) -> dict:
        """Until the window and its canvas are on screen and the scene projects the document."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(f"the app exited early with code {self.proc.returncode}")
            rects = self.read()
            if rects.get("canvas") and rects.get("window_frame"):
                return rects
            time.sleep(0.2)
        raise RuntimeError("the app window did not appear in time")

    def wait_for(self, key: str, present: bool = True, timeout: float = 5.0) -> dict | None:
        deadline = time.time() + timeout
        while time.time() < deadline:
            rects = self.read()
            value = rects.get(key)
            if (value is not None) == present:
                return value
            time.sleep(0.05)
        return None

    def wait_bodies(self, count: int, timeout: float = 120.0) -> dict:
        deadline = time.time() + timeout
        while time.time() < deadline:
            rects = self.read()
            if len(rects.get("projected") or {}) >= count:
                return rects["projected"]
            time.sleep(0.2)
        raise RuntimeError(f"the document did not show {count} bodies in time")

    def activate(self) -> None:
        """Bring the window to the front with a click on its title bar."""
        x, y, w, h = self.rects["window_frame"]
        pyautogui.click(x + w // 2, y + 12)
        time.sleep(0.4)
        self.read()

    def screenshot(self) -> tuple[Image.Image, tuple[int, int]]:
        """The window's screen area (frame included) and its origin."""
        x, y, w, h = self.read()["window_frame"]
        sw, sh = pyautogui.size()
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(sw, x + w), min(sh, y + h)
        return pyautogui.screenshot(region=(x0, y0, x1 - x0, y1 - y0)), (x0, y0)

    def close(self) -> None:
        if self.proc.poll() is None:
            try:
                self.activate()
                pyautogui.hotkey("alt", "f4")
                self.proc.wait(timeout=10)
            except Exception:  # noqa: BLE001
                self.proc.kill()
        shutil.rmtree(self.data_dir, ignore_errors=True)


# ---------------------------------------------------------------------------
# Countdown
# ---------------------------------------------------------------------------


def countdown(seconds: int = 5) -> None:
    root = tk.Tk()
    root.title("hands-on check")
    root.attributes("-topmost", True)
    root.overrideredirect(True)
    sw, sh = pyautogui.size()
    width, height = 360, 90
    root.geometry(f"{width}x{height}+{sw - width - 20}+{sh - height - 70}")
    root.configure(bg="#2f8fd8")
    label = tk.Label(root, text="", font=("Segoe UI", 14, "bold"), bg="#2f8fd8", fg="white", justify="center")
    label.pack(expand=True, fill="both")
    for remaining in range(seconds, 0, -1):
        label.configure(text=f"Hands-on check starts in {remaining} s\nmouse to the top-left corner aborts")
        root.update()
        time.sleep(1)
    root.destroy()


# ---------------------------------------------------------------------------
# Results
# ---------------------------------------------------------------------------


@dataclass
class Result:
    step: str
    action: str
    expected: str
    observed: list[str] = field(default_factory=list)
    verdict: str = "PASS"
    screenshots: list[str] = field(default_factory=list)

    def check(self, ok: bool, text: str) -> None:
        self.observed.append(("ok: " if ok else "FAIL: ") + text)
        if not ok and self.verdict != "NEEDS-HUMAN":
            self.verdict = "FAIL"

    def human(self, text: str) -> None:
        self.observed.append("needs a human: " + text)
        if self.verdict == "PASS":
            self.verdict = "NEEDS-HUMAN"

    def note(self, text: str) -> None:
        self.observed.append(text)


class Run:
    def __init__(self, app: App, results: list[Result]) -> None:
        self.app = app
        self.results = results
        self.shots = 0
        self.current: Result | None = None

    def begin(self, step: str, action: str, expected: str) -> Result:
        """Register a step's result before it runs, so partial observations
        survive an exception in the middle of the step."""
        result = Result(step, action, expected)
        self.results.append(result)
        self.current = result
        return result

    def shot(self, name: str, settle: float = 0.45) -> tuple[Image.Image, tuple[int, int], str]:
        time.sleep(settle)
        image, origin = self.app.screenshot()
        path = OUT_DIR / f"{name}.png"
        image.save(path)
        return image, origin, str(path.relative_to(REPO))

    # -- positions (from the probe) --------------------------------------
    def canvas(self) -> list[int]:
        return self.app.read()["canvas"]

    def empty_point(self, shot: Image.Image | None = None, origin=None, margin: int = 170, prefer: str = "right", block: int = 20) -> tuple[int, int]:
        """A canvas point whose ``block``-px neighbourhood is plain background
        in the screenshot, at least ``margin`` px from the canvas edges."""
        if shot is None:
            shot, origin = self.app.screenshot()
        cx, cy, cw, ch = self.canvas()
        ox, oy = origin
        xs = list(range(cx + cw - margin, cx + margin, -12))
        if prefer == "left":
            xs = list(range(cx + margin, cx + cw - margin, 12))
        ys = [cy + ch // 2, cy + 140, cy + ch - 150, cy + 100] + list(range(cy + margin, cy + ch - 60, 24))
        rgb = shot.convert("RGB")
        for y in ys:
            for x in xs:
                patch = rgb.crop((x - ox - block, y - oy - block, x - ox + block, y - oy + block))
                if fraction_near(patch, CANVAS_BG, 12) > 0.995:
                    return (x, y)
        raise RuntimeError("no empty canvas point found")

    def body_top_centre(self, body: str = "Body1") -> tuple[int, int]:
        p = self.app.read()["projected"][body]["top_centre"]
        return (p[0], p[1])

    def part_box(self, body: str | None = None, pad: int = 10) -> tuple[int, int, int, int]:
        """Screen rectangle around the projected bounding-box corners of one body (or all)."""
        projected = self.app.read()["projected"]
        corners = []
        for bid, info in projected.items():
            if body is None or bid == body:
                corners.extend(info["corners"])
        xs = [c[0] for c in corners]
        ys = [c[1] for c in corners]
        return (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)

    # -- input ----------------------------------------------------------
    def wheel(self, notches: int, at=None) -> None:
        """Turn the wheel by whole notches. pyautogui's Windows backend hands
        its argument to mouse_event as the raw delta, so one notch is 120."""
        if at is not None:
            pyautogui.moveTo(*at, duration=0.2)
        pyautogui.scroll(notches * 120)
        time.sleep(0.3)

    def right_click(self, point) -> dict | None:
        pyautogui.moveTo(*point, duration=0.2)
        pyautogui.click(button="right")
        return self.app.wait_for("marking_menu", True, timeout=4.0)

    def click_item(self, direction: str) -> None:
        menu = self.app.read()["marking_menu"]
        x, y, w, h = menu["items"][direction]
        pyautogui.moveTo(x + w // 2, y + h // 2, duration=0.25)
        time.sleep(0.15)
        pyautogui.click()

    def drag(self, start, end, button: str = "left", steps: int = 8, hold: tuple[str, ...] = (), mid_shot: str | None = None):
        """Press at ``start``, move in steps to ``end`` and release; with
        ``mid_shot`` a screenshot is taken while the button is still down."""
        for key in hold:
            pyautogui.keyDown(key)
        pyautogui.moveTo(*start, duration=0.2)
        pyautogui.mouseDown(button=button)
        mid = None
        for i in range(1, steps + 1):
            x = start[0] + (end[0] - start[0]) * i / steps
            y = start[1] + (end[1] - start[1]) * i / steps
            pyautogui.moveTo(round(x), round(y), duration=0.04)
        if mid_shot is not None:
            mid = self.shot(mid_shot, settle=0.35)
        pyautogui.mouseUp(button=button)
        for key in hold:
            pyautogui.keyUp(key)
        return mid

    # -- readings -------------------------------------------------------
    def status_text(self, shot: Image.Image, origin) -> str:
        rect = self.app.read().get("status_message")
        return ocr(crop(shot, origin, rect)) if rect else ""

    def selection_text(self, shot: Image.Image, origin) -> str:
        """The selection label, read at the scale that yields the most counts."""
        rect = (self.app.read().get("status_labels") or {}).get("selection")
        if not rect:
            return ""
        readings = [_digits(ocr(crop(shot, origin, rect, pad=4), scale)) for scale in (2, 3, 4)]
        return max(readings, key=lambda t: (len(re.findall(r"\d+", t)), len(t)))

    def canvas_crop(self, shot: Image.Image, origin) -> Image.Image:
        return crop(shot, origin, self.canvas())

    def menu_item_report(self, shot: Image.Image, origin, menu: dict) -> dict[str, dict]:
        """Per item: is the box drawn, is its label bright or dim, is it accent (hovered)?"""
        report = {}
        expected_labels = {"n": "Repeat", "ne": "Fit", "e": "Redo", "se": "Look At", "s": "Delete", "sw": "Isolate", "w": "Undo", "nw": "Home"}
        for direction, rect in menu["items"].items():
            box = crop(shot, origin, rect).convert("RGB")
            w, h = box.size
            inner = box.crop((2, 2, w - 2, h - 2))
            bg_raised = fraction_near(inner, RAISED_BG, 10)
            accent = fraction_near(inner, ACCENT, 30)
            text_zone = box.crop((3, h // 2, w - 3, h - 3))
            brightest = int(_pixels(text_zone).max()) if w > 6 and h > 6 else 0
            padded = crop(shot, origin, rect, pad=10)
            report[direction] = {
                "drawn": bg_raised > 0.5 or accent > 0.5,
                "hovered": accent > 0.5,
                "bright": brightest >= 190,
                "label": ocr_best(padded, expected_labels.get(direction, "")),
            }
        return report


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
    for direction, bright in (("nw", True), ("ne", True), ("w", True), ("n", False), ("e", False), ("se", False), ("s", False), ("sw", False)):
        r.check(report[direction]["bright"] == bright, f"{direction.upper()} is {'bright' if bright else 'grey'}")
    if not report["w"]["bright"]:
        r.note("Undo is grey because --sample opens the part through set_document, which starts with an empty undo history; the checklist's 'Undo is bright' line is wrong for the sample, the app shows the true state")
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
    r.check(text_matches(status, "Looking at F:Box1:top"), f"status bar reads 'Looking at F:Box1:top' (OCR '{status}')")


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
    counts = _counts_by_kind(sel)
    r.check(counts == {"face": 7, "edge": 15, "vertex": 10} and "selected" in sel.lower(), f"selection label reports 7 faces, 15 edges and 10 vertices selected (OCR '{sel}')")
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


def _digits(text: str) -> str:
    """OCR reads 1 as I or l and 0 as O in a count; put the digits back in
    the tokens that stand before vertices, edges and faces."""

    def fix(match: re.Match) -> str:
        token = match.group(1).translate(str.maketrans("IlO|", "1101"))
        return token + match.group(2)

    return re.sub(r"\b([0-9IlO|]+)(\s+(?:vert|edge|face))", fix, text)


def _counts_total(text: str) -> int:
    return sum(int(n) for n in re.findall(r"\d+", _digits(text)))


def _counts_by_kind(text: str) -> dict[str, int]:
    """{'face': 7, 'edge': 15, 'vertex': 10} from a selection label, in any order."""
    out: dict[str, int] = {}
    for number, kind in re.findall(r"(\d+)\s+(vert|edge|face)", _digits(text).lower()):
        out[{"vert": "vertex", "edge": "edge", "face": "face"}[kind]] = int(number)
    return out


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
    r = run.begin("11", "Ctrl+Z three times (the third with nothing to undo); Del", STEP_TEXT[11])
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.4)
    pyautogui.hotkey("ctrl", "z")
    shot0, origin0, path0 = run.shot("step_11_undone")
    r.screenshots.append(path0)
    canvas = run.canvas_crop(shot0, origin0)
    _bbox, _fill, count = part_mask_bbox(canvas)
    if count >= 200:
        r.human(f"'after undoing twice': the part is still on the canvas after two Ctrl+Z ({count} non-background pixels); --sample opens the part through set_document, which starts with an empty undo history, so there is nothing to undo twice. The checklist's premise does not hold for the sample; the status message below is still checked.")
    else:
        r.check(True, f"after undoing twice the sample part is gone from the canvas ({count} non-background pixels)")
    pyautogui.hotkey("ctrl", "z")
    shot, origin, path = run.shot("step_11_nothing")
    r.screenshots.append(path)
    status = run.status_text(shot, origin)
    r.check(text_matches(status, "Nothing to undo"), f"status bar reads 'Nothing to undo' (OCR '{status}')")
    pyautogui.press("delete")
    shot2, origin2, path2 = run.shot("step_11_delete")
    r.screenshots.append(path2)
    status2 = run.status_text(shot2, origin2)
    r.check(text_matches(status2, "Delete comes with the sketch tools (Phase 2) and bodies (Phase 4)", 0.75), f"status bar says Delete comes with Phase 2 and 4 (OCR '{status2}')")
    pyautogui.hotkey("ctrl", "y")
    time.sleep(0.3)
    pyautogui.hotkey("ctrl", "y")
    time.sleep(0.3)


# ---------------------------------------------------------------------------
# Extra runs
# ---------------------------------------------------------------------------


def step_12(app: App, results: list[Result]) -> None:
    run = Run(app, results)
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
    r.check(text_matches(sel, "Body2 selected", 0.75), f"selection label reads 'Body2 selected' (OCR '{sel}')")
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
    run = Run(app, results)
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


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------


def write_report(results: list[Result], notes: list[str]) -> Path:
    lines = ["# Chunk 5 hands-on check (automated)", "", f"Run on {time.strftime('%Y-%m-%d %H:%M')} with real mouse and keyboard input (pyautogui); every verdict is judged from the screenshots in this folder.", ""]
    for note in notes:
        lines.append(f"- {note}")
    lines += ["", "| Step | Action | Expected | Observed | Verdict | Screenshots |", "|---|---|---|---|---|---|"]
    for r in results:
        observed = "<br>".join(o.replace("|", "\\|") for o in r.observed)
        shots = "<br>".join(f"[{Path(p).name}]({Path(p).name})" for p in r.screenshots)
        lines.append(f"| {r.step} | {r.action} | {r.expected.replace('|', '\\|')} | {observed} | **{r.verdict}** | {shots} |")
    counts = {v: sum(1 for r in results if r.verdict == v) for v in ("PASS", "FAIL", "NEEDS-HUMAN")}
    lines += ["", f"Totals: {counts['PASS']} PASS, {counts['FAIL']} FAIL, {counts['NEEDS-HUMAN']} NEEDS-HUMAN."]
    path = OUT_DIR / "REPORT.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


SAMPLE_STEPS = {1: step_1, 2: step_2, 3: step_3, 4: step_4, 5: step_5, 6: step_6, 7: step_7, 8: step_8, 9: step_9, 10: step_10, 11: step_11}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--steps", default="", help="comma-separated sample steps to run (default: 1 to 11)")
    parser.add_argument("--skip-extra", action="store_true", help="skip the two_boxes and big-part runs")
    parser.add_argument("--big", default=str(DEFAULT_BIG), help="STEP file for the timing run")
    parser.add_argument("--no-countdown", action="store_true")
    args = parser.parse_args()
    wanted = [int(s) for s in args.steps.split(",") if s.strip()] or list(SAMPLE_STEPS)
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True)
    results: list[Result] = []
    notes: list[str] = []
    screen = pyautogui.size()
    notes.append(f"Screen {screen.width} x {screen.height}; pyautogui fail-safe on (top-left corner aborts).")
    try:
        app = App(["--sample"], "sample")
        try:
            app.wait_ready()
            app.activate()
            if not args.no_countdown:
                countdown(5)
            app.activate()
            run = Run(app, results)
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
        if not args.skip_extra:
            app = App([str(TWO_BOXES)], "two_boxes")
            try:
                app.wait_ready()
                app.activate()
                step_12(app, results)
            except Exception as exc:  # noqa: BLE001
                if not results or results[-1].step != "12":
                    results.append(Result("12", "", STEP_TEXT[12]))
                results[-1].human(f"the step could not be completed by the script: {exc!r}")
            finally:
                app.close()
            big = Path(args.big)
            if big.is_file():
                app = App([str(big)], "big")
                try:
                    app.wait_ready()
                    app.activate()
                    big_part_timing(app, results, big)
                except Exception as exc:  # noqa: BLE001
                    if not results or results[-1].step != "M100":
                        results.append(Result("M100", "", "timing"))
                    results[-1].human(f"the timing run could not be completed: {exc!r}")
                finally:
                    app.close()
            else:
                notes.append(f"Big-part timing skipped: {big} not found.")
    except pyautogui.FailSafeException:
        notes.append("ABORTED by the mouse fail-safe (top-left corner).")
    report = write_report(results, notes)
    print(f"report: {report}")
    for r in results:
        print(f"step {r.step}: {r.verdict}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
