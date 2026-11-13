"""The create tools' value boxes on screen (Phase 2 chunk 3 item 9): one
``ValueBox`` widget per field of the running tool's ``ToolValueBoxes``
(API 1.8), drawn beside the cursor on the canvas host and kept in step with
the tool's state after every move, keystroke and placement.

The host only mirrors: the widgets show the state's text (a cursor-derived
value pre-selected, typed text as typed), the padlock where the state says
locked, and the active field holds the keyboard. Typing goes to the tool
(``box_typed``), Tab and Shift+Tab to ``box_tab``, Enter to ``box_enter``
and Esc to the editor's escape (the tool exits, the rubber band is
discarded, U9). The widgets are ordinary Qt children of the canvas host,
never native windows. While the command line has the keyboard the boxes
leave it there (answer 1: the strip takes keys while it has them).

The boxes stand at the cursor (reference 4), below right of it when they
open, then on the side, of below right, below left and above left (above
right is the inference glyph's place), that covers least of the tool's
rubber band, a side off the canvas losing: a circle's rim, an arc or a line
the tool is drawing stays in sight (chunk 4 finding (d), chunk 6b item N13).
A side is kept until another covers less, so the boxes do not hop.
"""

from __future__ import annotations

import logging
import math
from typing import Any

import shiboken6

from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication

from jjcad.core.sketch.entity_types import spec_of
from jjcad.ui.shortcuts import keeps_keyboard
from jjcad.ui.value_box import BOX_WIDTH, CAPTION_GAP, ValueBox

log = logging.getLogger(__name__)

OFFSET_X = 26  # from the cursor to the left edge of the boxes, so the pointer never sits over them
OFFSET_Y = 18
ROW = 26  # one box under the other
BOX_HALF_HEIGHT = 12  # a box's half height with its frame, for the room the boxes take
SIDES = ((1, 1), (-1, 1), (-1, -1))  # below right (the first choice), below left, above left; above right is the glyph's
SAMPLE_PIXELS = 3.0  # the rubber band sampled about this often
OFF_CANVAS = 100_000  # a room that leaves the canvas counts as covering more than any band can


def clipped(a: tuple[float, float], b: tuple[float, float], clip: tuple[float, float, float, float]) -> tuple | None:
    """The part of the segment ``a``-``b`` inside the rectangle ``clip`` (Liang and Barsky), or None."""
    (x0, y0), (x1, y1) = a, b
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x0 - clip[0]), (dx, clip[2] - x0), (-dy, y0 - clip[1]), (dy, clip[3] - y0)):
        if p == 0:
            if q < 0:
                return None
            continue
        t = q / p
        if p < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return None
    return (x0 + dx * t0, y0 + dy * t0), (x0 + dx * t1, y0 + dy * t1)


def preview_pixels(tool: Any, clip: tuple[float, float, float, float] | None = None) -> list[tuple[float, float]]:
    """The tool's rubber band (its ``preview_items``' curves) in canvas pixels, sampled about every ``SAMPLE_PIXELS``;
    with ``clip``, only its parts inside that rectangle, so a band zoomed a million pixels long costs no more than one
    across the boxes (N13's review)."""
    project = getattr(tool, "project", None)
    items = getattr(tool, "preview_items", None)
    if not callable(project) or not callable(items):
        return []
    curves: list[list[tuple[float, float]]] = []
    for item in items():
        kind = item[0]
        if kind in ("line", "dashed_line"):
            curves.append([item[1], item[2]])
        elif kind in ("circle", "arc"):
            (cx, cy), r = item[1], item[2]
            a0, a1 = (0.0, 2 * math.pi) if kind == "circle" else (item[3], item[4])
            n = max(8, int(abs(a1 - a0) / (2 * math.pi) * 96))
            curves.append([(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)])
        elif kind in ("polyline", "smooth"):
            curves.append(list(item[1]))
        elif kind == "entity":
            curves.append(list(spec_of(item[1]).sample(item[1])))
    out: list[tuple[float, float]] = []
    for curve in curves:
        screen = [project(*p) for p in curve]
        for a, b in zip(screen, screen[1:]):
            piece = clipped(a, b, clip) if clip is not None else (a, b)
            if piece is None:
                continue
            (x0, y0), (x1, y1) = piece
            steps = max(1, int(math.hypot(x1 - x0, y1 - y0) / SAMPLE_PIXELS))
            out.extend((x0 + (x1 - x0) * k / steps, y0 + (y1 - y0) * k / steps) for k in range(steps + 1))
    return out


def boxes_room(position: tuple[float, float], side: tuple[int, int], rows: int, caption: int) -> tuple[float, float, float, float]:
    """The canvas rectangle ``(x0, y0, x1, y1)`` the boxes and their captions take on a side of the cursor."""
    x, y = position
    sx, sy = side
    near = x + sx * OFFSET_X
    far = near + sx * BOX_WIDTH
    x0, x1 = min(near, far), max(near, far)
    x0 -= caption  # the captions stand left of their boxes
    first = y + sy * OFFSET_Y
    last = first + sy * (rows - 1) * ROW
    return (x0, min(first, last) - BOX_HALF_HEIGHT, x1, max(first, last) + BOX_HALF_HEIGHT)


def box_centre(position: tuple[float, float], side: tuple[int, int], rows: int, index: int) -> tuple[int, int]:
    """The ``index``-th box's centre on a side of the cursor, the boxes in field order from the top."""
    x, y = position
    sx, sy = side
    first = y + OFFSET_Y if sy > 0 else y - OFFSET_Y - (rows - 1) * ROW
    return (round(x + sx * (OFFSET_X + BOX_WIDTH // 2)), round(first + index * ROW))


class ToolValueBoxHost:
    def __init__(self, session: Any) -> None:
        self.session = session
        self.widgets: list[ValueBox] = []
        self.tool: Any = None
        self.side: tuple[int, int] = SIDES[0]  # where the boxes stand from the cursor, kept until another side covers less

    # -- widgets ----------------------------------------------------------------------------------------
    def _host(self):
        getter = getattr(self.session.ui, "canvas_host", None)
        return getter() if callable(getter) else None

    def _widget(self, index: int) -> ValueBox | None:
        while len(self.widgets) <= index:
            host = self._host()
            if host is None:
                return None
            box = ValueBox(host)
            box.setObjectName("value_box")
            box.textEdited.connect(lambda text, i=len(self.widgets): self._typed(i, text))
            box.tabbed.connect(lambda forward, i=len(self.widgets): self._tabbed(i, forward))
            box.accepted.connect(lambda _text, i=len(self.widgets): self._accepted(i))
            box.cancelled.connect(self._cancelled)
            self.widgets.append(box)
        widget = self.widgets[index]
        try:
            widget.isVisible()
        except RuntimeError:  # the host went with its window
            self.widgets = []
            return self._widget(index)
        return widget

    @property
    def open_widgets(self) -> list[ValueBox]:
        return [w for w in self.widgets if w.isVisible()]

    def _boxes(self):
        tool = self.tool
        boxes = getattr(tool, "boxes", None) if tool is not None else None
        return boxes if boxes is not None and boxes.shown else None

    # -- the state to the widgets ------------------------------------------------------------------------
    def sync(self, tool: Any) -> None:
        self.tool = tool
        boxes = self._boxes()
        if boxes is None:
            self.hide()
            return
        canvas = self.session.view
        host = self._host()
        if canvas is None or host is None:
            return
        offset = canvas.mapTo(host, QPoint(0, 0))
        if not any(w.isVisible() for w in self.widgets if shiboken6.isValid(w)):
            self.side = SIDES[0]  # boxes that open begin below right; while open, a side stays until another covers less
        self.side = self._side(tool, boxes, (canvas.width(), canvas.height()))
        rows = len(boxes.fields)
        for index, field in enumerate(boxes.fields):
            widget = self._widget(index)
            if widget is None:
                return
            cx, cy = box_centre(boxes.position, self.side, rows, index)
            centre = QPoint(offset.x() + cx, offset.y() + cy)
            purpose = f"tool:{field.key}"
            text = boxes.text(field.key)
            if not widget.isVisible() or widget.purpose != purpose:
                widget.open_at(centre, text, purpose=purpose, caption=field.label, focus=False)
            else:
                widget.typed = boxes.is_typed(field.key)  # a reset state (the next entity) takes the live value again
                widget.move_to(centre)
                if not widget.typed:
                    widget.set_live_text(text)
            if boxes.is_locked(field.key) and not widget.locked:
                widget.lock()
            elif not boxes.is_locked(field.key) and widget.locked:
                widget.unlock()
        for widget in self.widgets[len(boxes.fields) :]:
            widget.close_box()
        active = boxes.keys.index(boxes.active)
        widget = self.widgets[active]
        if not widget.hasFocus() and not keeps_keyboard(QApplication.focusWidget()):
            widget.take_focus()
            if not boxes.is_typed(boxes.active):
                widget.selectAll()

    def _side(self, tool: Any, boxes: Any, size: tuple[int, int]) -> tuple[int, int]:
        """The side of the cursor whose boxes cover least of the rubber band, a side whose room leaves the canvas
        losing to any that does not (its boxes would be pulled back inside, over each other); the side they stand on
        now on a tie, so they do not hop (N13 and its review)."""
        try:
            caption = max((w.caption.width() + CAPTION_GAP for w in self.widgets[: len(boxes.fields)] if w.caption.text()), default=0)
        except RuntimeError:  # the host went with its window: ``_widget`` makes them again
            caption = 0
        rows = len(boxes.fields)
        rooms = {side: boxes_room(boxes.position, side, rows, caption) for side in SIDES}
        clip = (min(r[0] for r in rooms.values()) - 2, min(r[1] for r in rooms.values()) - 2, max(r[2] for r in rooms.values()) + 2, max(r[3] for r in rooms.values()) + 2)
        points = preview_pixels(tool, clip)
        width, height = size

        def covered(side: tuple[int, int]) -> int:
            x0, y0, x1, y1 = rooms[side]
            off = x0 < 0 or y0 < 0 or x1 > width or y1 > height
            return OFF_CANVAS * off + sum(1 for x, y in points if x0 - 2 <= x <= x1 + 2 and y0 - 2 <= y <= y1 + 2)

        counts = self.counts = {side: covered(side) for side in SIDES}  # kept for the tests' messages
        best = min(counts.values())
        return self.side if counts.get(self.side) == best else min(SIDES, key=lambda s: (counts[s], SIDES.index(s)))

    def hide(self) -> None:
        had_focus = any(w.hasFocus() for w in self.widgets if w.isVisible())
        for widget in self.widgets:
            try:
                widget.close_box()
            except RuntimeError:
                pass
        if had_focus and self.session.view is not None:
            self.session.view.setFocus()  # the keyboard goes back to the canvas

    # -- the widgets to the tool ---------------------------------------------------------------------------
    def _key(self, index: int) -> str | None:
        boxes = self._boxes()
        if boxes is None or index >= len(boxes.fields):
            return None
        return boxes.fields[index].key

    def _typed(self, index: int, text: str) -> None:
        key = self._key(index)
        if key is not None:
            self.tool.box_typed(key, text)

    def _tabbed(self, index: int, forward: bool) -> None:
        if self._key(index) is not None:
            self.tool.box_tab(forward)

    def _accepted(self, index: int) -> None:
        if self._key(index) is not None:
            self.tool.box_enter()

    def _cancelled(self) -> None:
        editor = self.session.active_sketch
        if editor is not None:
            editor.escape()
