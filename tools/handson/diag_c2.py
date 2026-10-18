"""Diagnosis with real OS input for Dwayne's chunk 2 findings 2 and 4:
a drag then Ctrl+Z (the undo stack's labels before and after, from the
probe), and a right-click near the canvas's right edge with the palette
open (is the E wedge drawn?). Screenshots go to handson_out/diag_c2/."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pyautogui

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from handson.driver import OUT_ROOT, App, Result, crop, ocr_best  # noqa: E402
from handson.p2c1 import SketchRun, blue_near, coverage  # noqa: E402

OUT = OUT_ROOT / "diag_c2"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    app = App(["--sample"], "diag")
    try:
        app.wait_ready()
        app.activate()
        run = SketchRun(app, [])
        run.out_dir = OUT
        run.click_rect(run.button("sketch.create"))
        planes = app.wait_for("origin_planes", True, timeout=4.0) or {}
        run.click_at(planes["XY"])
        run.wait_sketch(True)
        time.sleep(0.5)
        # a free line on the left
        a, b = run.canvas_point(0.12, 0.30), run.canvas_point(0.30, 0.45)
        pyautogui.press("l")
        time.sleep(0.3)
        run.click_at(a)
        run.click_at(b)
        pyautogui.press("esc")
        time.sleep(0.4)
        before = app.read().get("undo")
        print("undo before drag:", json.dumps(before))
        # drag the free end b by 80 px with a slow real drag
        target = (b[0] + 80, b[1] + 10)
        pyautogui.moveTo(*b, duration=0.3)
        time.sleep(0.3)
        pyautogui.mouseDown()
        for i in range(1, 13):
            pyautogui.moveTo(b[0] + (target[0] - b[0]) * i / 12, b[1] + (target[1] - b[1]) * i / 12, duration=0.05)
        pyautogui.mouseUp()
        time.sleep(0.6)
        after = app.read().get("undo")
        print("undo after drag:", json.dumps(after))
        shot, origin, _ = run.shot("after_drag")
        print("line drawn to target:", coverage(shot, origin, a, target) >= 0.6, "old gone:", coverage(shot, origin, a, b) <= 0.3)
        sketch = app.read().get("sketch") or {}
        print("entities after drag:", json.dumps(sketch.get("entities")))
        pyautogui.hotkey("ctrl", "z")
        time.sleep(0.8)
        shot2, origin2, _ = run.shot("after_undo")
        print("undo after Ctrl+Z:", json.dumps(app.read().get("undo")))
        print("after Ctrl+Z: line back at b:", coverage(shot2, origin2, a, b) >= 0.6, "target gone:", coverage(shot2, origin2, a, target) <= 0.3)
        sketch = app.read().get("sketch") or {}
        print("entities after undo:", json.dumps(sketch.get("entities")))
        # finding 4: right-click near the right edge of the canvas with the palette open
        cx, cy, cw, ch = run.canvas()
        for name, point in (("right_edge", (cx + cw - 12, cy + ch // 2)), ("right_top", (cx + cw - 12, cy + 20)), ("mid", (cx + cw // 2, cy + ch // 2))):
            menu = run.right_click(point)
            shot3, origin3, _ = run.shot(f"menu_{name}")
            if menu is None:
                print(name, "menu did not open")
                continue
            items = menu["items"]
            e = items.get("e")
            print(name, "menu geometry", menu["geometry"], "canvas", run.canvas(), "E rect", e)
            if e:
                label = ocr_best(crop(shot3, origin3, e, pad=4), "Redo")
                inside = e[0] + e[2] <= cx + cw
                print(name, "E label OCR:", repr(label), "E inside canvas:", inside)
            pyautogui.press("esc")
            time.sleep(0.4)
    finally:
        app.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
