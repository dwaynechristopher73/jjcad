"""``CanvasOverlay``: the one transparent widget over the canvas that hosts
every registered canvas overlay painter (API 1.6).

Like ``RubberBand``, it is an ordinary child of the canvas host above the
canvas, transparent to mouse events and without a system background, so
the drag keeps going to the canvas and nothing native is created over the
OpenGL surface. It covers the canvas exactly (the host moves it with the
canvas) and repaints whenever the canvas paints a frame
(``ViewerWidget.frame_painted``) or a painter asks (``update``). Painters
draw in the canvas's logical pixels with a ``QPainter``; the sketch plugin's
painter draws the rubber preview, the green check mark and snap markers.
"""

from __future__ import annotations

import logging
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QWidget

log = logging.getLogger(__name__)


class CanvasOverlay(QWidget):
    def __init__(self, parent: QWidget, canvas: QWidget) -> None:
        super().__init__(parent)
        self.setObjectName("canvas_overlay")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.canvas = canvas
        self.overlay_painters: list[tuple[str, Any]] = []
        signal = getattr(canvas, "frame_painted", None)
        if signal is not None:
            signal.connect(self._on_frame_painted)
        self.follow_canvas()
        self.show()

    def follow_canvas(self) -> None:
        """Cover the canvas exactly (parent coordinates)."""
        parent = self.parentWidget()
        if parent is None:
            return
        top_left = self.canvas.mapTo(parent, self.canvas.rect().topLeft())
        self.setGeometry(top_left.x(), top_left.y(), self.canvas.width(), self.canvas.height())

    def _on_frame_painted(self) -> None:
        """Repaint with the 3D frame only while a painter has something on
        screen: an update on every frame would composite the window a
        second time per frame and halve the frame rate at vsync."""
        if any(getattr(painter, "has_content", lambda: True)() for _name, painter in self.overlay_painters):
            self.update()

    def add_painter(self, name: str, painter: Any) -> None:
        self.overlay_painters.append((name, painter))
        request = getattr(painter, "set_request_repaint", None)
        if callable(request):
            request(self.update)
        self.update()

    def painter(self, name: str) -> Any:
        for painter_name, painter in self.overlay_painters:
            if painter_name == name:
                return painter
        raise KeyError(name)

    def teardown(self) -> None:
        for _name, painter in self.overlay_painters:
            teardown = getattr(painter, "teardown", None)
            if callable(teardown):
                try:
                    teardown()
                except Exception:  # noqa: BLE001 - one painter must not stop the teardown
                    log.exception("Canvas overlay painter teardown failed")
        self.overlay_painters.clear()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt override
        if not self.overlay_painters:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for name, overlay_painter in self.overlay_painters:
            try:
                overlay_painter.paint(painter)
            except Exception:  # noqa: BLE001 - a broken painter must not take the canvas down
                log.exception("Canvas overlay painter %s failed", name)
        painter.end()
