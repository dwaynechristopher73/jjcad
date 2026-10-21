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
"""

from __future__ import annotations

import logging
from typing import Any

from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication

from jjcad.ui.shortcuts import keeps_keyboard
from jjcad.ui.value_box import BOX_WIDTH, ValueBox

log = logging.getLogger(__name__)

OFFSET_X = 26  # from the cursor to the left edge of the boxes, so the pointer never sits over them
OFFSET_Y = 18
ROW = 26  # one box under the other


class ToolValueBoxHost:
    def __init__(self, session: Any) -> None:
        self.session = session
        self.widgets: list[ValueBox] = []
        self.tool: Any = None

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
        origin = canvas.mapTo(host, QPoint(round(boxes.position[0]), round(boxes.position[1])))
        for index, field in enumerate(boxes.fields):
            widget = self._widget(index)
            if widget is None:
                return
            centre = QPoint(origin.x() + OFFSET_X + BOX_WIDTH // 2, origin.y() + OFFSET_Y + index * ROW)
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
        for widget in self.widgets[len(boxes.fields):]:
            widget.close_box()
        active = boxes.keys.index(boxes.active)
        widget = self.widgets[active]
        if not widget.hasFocus() and not keeps_keyboard(QApplication.focusWidget()):
            widget.take_focus()
            if not boxes.is_typed(boxes.active):
                widget.selectAll()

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
