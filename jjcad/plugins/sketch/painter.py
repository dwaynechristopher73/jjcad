"""The sketch plugin's canvas overlay painter (API 1.6): the rubber preview
of the entity being drawn, the snap marker and the green check mark at a
line chain's current endpoint, painted with QPainter in logical pixels over
the canvas. Everything that is geometry lives in the OCCT view; this is
screen-space only (plan 2.3).
"""

from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen

from jjcad.ui import theme

CHECK_RADIUS = 9
SNAP_SIZE = 8


class SketchPainter:
    def __init__(self, session: Any, canvas: Any) -> None:
        self.session = session
        self.canvas = canvas
        self._request: Any = None
        self._editor: Any = None
        session.subscribe(self._on_session_event)
        self._attach()

    def set_request_repaint(self, callback) -> None:
        self._request = callback

    def repaint(self) -> None:
        if self._request is not None:
            self._request()

    def _on_session_event(self, event: str) -> None:
        if event == "mode":
            self._attach()
            self.repaint()

    def _attach(self) -> None:
        editor = self.session.active_sketch if self.session.mode == "sketch" else None
        if editor is self._editor:
            return
        if self._editor is not None:
            self._editor.unsubscribe(self._on_editor_event)
        self._editor = editor
        if editor is not None:
            editor.subscribe(self._on_editor_event)

    def _on_editor_event(self, event: str) -> None:
        if event in ("preview", "tool", "sketch", "selection"):
            self.repaint()

    def teardown(self) -> None:
        self.session.unsubscribe(self._on_session_event)
        if self._editor is not None:
            self._editor.unsubscribe(self._on_editor_event)
            self._editor = None

    # -- geometry ----------------------------------------------------------------------
    def to_screen(self, plane, x: float, y: float) -> QPointF:
        return self.canvas.plane_to_screen(plane, x, y)

    def has_content(self) -> bool:
        """True while there is something to draw (a tool with a preview)."""
        tool = getattr(self._editor, "tool", None)
        return tool is not None and bool(tool.preview_items())

    def check_rect(self) -> QRectF | None:
        """Where the green check mark is drawn (canvas logical pixels), or None."""
        tool = getattr(self._editor, "tool", None)
        if tool is None:
            return None
        for item in tool.preview_items():
            if item[0] == "check":
                p = self.to_screen(tool.plane, *item[1])
                return QRectF(p.x() - CHECK_RADIUS, p.y() - CHECK_RADIUS, 2 * CHECK_RADIUS, 2 * CHECK_RADIUS)
        return None

    def paint(self, painter) -> None:
        editor = self._editor
        tool = getattr(editor, "tool", None)
        if editor is None or tool is None or not self.canvas.scene or not self.canvas.scene.is_attached:
            return
        plane = tool.plane
        colour = QColor(*theme.SKETCH_UNDER)
        painter.setPen(QPen(colour, 1.5))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for item in tool.preview_items():
            kind = item[0]
            if kind == "line":
                painter.drawLine(self.to_screen(plane, *item[1]), self.to_screen(plane, *item[2]))
            elif kind == "circle":
                self._draw_arc(painter, plane, item[1], item[2], 0.0, 2 * math.pi)
            elif kind == "arc":
                self._draw_arc(painter, plane, item[1], item[2], item[3], item[4])
            elif kind == "snap":
                p = self.to_screen(plane, *item[1])
                painter.setPen(QPen(QColor(*theme.SKETCH_HOVER), 1.5))
                painter.drawRect(QRectF(p.x() - SNAP_SIZE / 2, p.y() - SNAP_SIZE / 2, SNAP_SIZE, SNAP_SIZE))
                painter.setPen(QPen(colour, 1.5))
            elif kind == "check":
                self._draw_check(painter, self.to_screen(plane, *item[1]))

    def _draw_arc(self, painter, plane, center, radius: float, a0: float, a1: float) -> None:
        steps = max(12, int(abs(a1 - a0) / (math.pi / 36)) + 1)
        path = QPainterPath()
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = self.to_screen(plane, center[0] + radius * math.cos(a), center[1] + radius * math.sin(a))
            if i == 0:
                path.moveTo(p)
            else:
                path.lineTo(p)
        painter.drawPath(path)

    def _draw_check(self, painter, p: QPointF) -> None:
        green = QColor(*theme.SKETCH_CHECK)
        painter.setPen(QPen(green, 2))
        painter.setBrush(QColor(theme.BG_RAISED))
        painter.drawEllipse(p, CHECK_RADIUS, CHECK_RADIUS)
        path = QPainterPath()
        path.moveTo(p.x() - 4.5, p.y())
        path.lineTo(p.x() - 1.5, p.y() + 3.5)
        path.lineTo(p.x() + 5, p.y() - 4)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)
        painter.setPen(QPen(QColor(*theme.SKETCH_UNDER), 1.5))
