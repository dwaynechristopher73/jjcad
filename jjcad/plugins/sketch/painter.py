"""The sketch plugin's canvas overlay painter (API 1.6): the rubber preview
of the entity being drawn, the snap marker, the green check mark at a
line chain's current endpoint, and the constraint badges (chunk 2),
painted with QPainter in logical pixels over the canvas. Everything that
is geometry lives in the OCCT view; this is screen-space only (plan 2.3).

Badges (reference 9.2, 6.8, 14.9): small light-grey outline pictograms
beside their geometry, placed by ``core.sketch.badges`` (which also gives
the picker the same rectangles); a hovered badge takes the hover colour,
a selected one the accent; the Sketch Palette's Show Constraints option
hides them all. Point-to-point coincidents and Fix have no badge.
"""

from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen

from jjcad.core.sketch.badges import BADGE_SIZE, badge_rects
from jjcad.ui import theme

CHECK_RADIUS = 9
SNAP_SIZE = 8


class SketchPainter:
    def __init__(self, session: Any, canvas: Any) -> None:
        self.session = session
        self.canvas = canvas
        self._request: Any = None
        self._editor: Any = None
        self.badge_boxes: dict[str, list[QRectF]] = {}  # constraint ID -> the rectangles drawn (for the probe and tests)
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
        if event in ("preview", "tool", "sketch", "selection", "hover"):
            self.repaint()

    def teardown(self) -> None:
        self.session.unsubscribe(self._on_session_event)
        if self._editor is not None:
            self._editor.unsubscribe(self._on_editor_event)
            self._editor = None

    # -- geometry ----------------------------------------------------------------------
    def to_screen(self, plane, x: float, y: float) -> QPointF:
        return self.canvas.plane_to_screen(plane, x, y)

    def _project(self, x: float, y: float) -> tuple[float, float]:
        p = self.to_screen(self._editor.plane, x, y)
        return (p.x(), p.y())

    def badges_shown(self) -> bool:
        editor = self._editor
        return editor is not None and bool(editor.sketch.options.get("show_constraints", True))

    def has_content(self) -> bool:
        """True while there is something to draw (a tool with a preview, or badges)."""
        editor = self._editor
        if editor is None:
            return False
        tool = getattr(editor, "tool", None)
        if tool is not None and tool.preview_items():
            return True
        return self.badges_shown() and any(c.badge and c.type not in ("fix",) and not (c.type == "coincident" and all(editor.sketch.is_point_ref(r) for r in c.refs)) for c in editor.sketch.constraints.values())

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
        if editor is None or not self.canvas.scene or not self.canvas.scene.is_attached:
            return
        self._paint_badges(painter, editor)
        tool = getattr(editor, "tool", None)
        if tool is None:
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

    # -- badges ------------------------------------------------------------------------------
    def _paint_badges(self, painter, editor) -> None:
        self.badge_boxes = {}
        if not self.badges_shown():
            return
        selected = set(editor.selection)
        hover = editor.hover
        for anchor, (x0, y0, x1, y1) in badge_rects(editor.sketch, self._project):
            box = QRectF(x0, y0, x1 - x0, y1 - y0)
            self.badge_boxes.setdefault(anchor.constraint_id, []).append(box)
            if anchor.constraint_id in selected:
                rgb = theme.SKETCH_SELECTED
            elif anchor.constraint_id == hover:
                rgb = theme.SKETCH_HOVER
            else:
                rgb = theme.SKETCH_BADGE
            self._draw_badge(painter, anchor.badge, box.center(), QColor(*rgb), anchor.rotate)

    def _draw_badge(self, painter, badge: str, centre: QPointF, colour: QColor, rotate: bool) -> None:
        s = BADGE_SIZE / 2
        cx, cy = centre.x(), centre.y()
        backing = QColor(theme.BG_BASE)
        backing.setAlpha(150)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(backing)
        painter.drawRoundedRect(QRectF(cx - s - 2, cy - s - 2, 2 * s + 4, 2 * s + 4), 3, 3)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(colour, 1.5))
        path = QPainterPath()
        if badge == "hv":
            # a comb of ticks in a small rounded box; turned for a vertical line
            painter.save()
            painter.translate(cx, cy)
            if rotate:
                painter.rotate(90)
            painter.drawRoundedRect(QRectF(-s, -s * 0.6, 2 * s, 1.2 * s), 2, 2)
            for k in (-0.5, 0.0, 0.5):
                painter.drawLine(QPointF(k * 2 * s * 0.8, -s * 0.6), QPointF(k * 2 * s * 0.8, s * 0.6))
            painter.restore()
            return
        if badge == "coincident":  # an L elbow with a dot
            path.moveTo(cx - s, cy - s)
            path.lineTo(cx - s, cy + s)
            path.lineTo(cx + s, cy + s)
            painter.drawPath(path)
            painter.setBrush(colour)
            painter.drawEllipse(QPointF(cx - s, cy + s), 2.0, 2.0)
        elif badge == "tangent":  # a circle grazed by a stroke
            painter.drawEllipse(QPointF(cx - s * 0.2, cy + s * 0.3), s * 0.7, s * 0.7)
            painter.drawLine(QPointF(cx - s, cy - s * 0.4 + s), QPointF(cx + s, cy - s))
        elif badge == "equal":  # two stacked bars
            painter.drawLine(QPointF(cx - s, cy - s * 0.4), QPointF(cx + s, cy - s * 0.4))
            painter.drawLine(QPointF(cx - s, cy + s * 0.4), QPointF(cx + s, cy + s * 0.4))
        elif badge == "parallel":  # two slanted strokes
            painter.drawLine(QPointF(cx - s * 0.2, cy - s), QPointF(cx - s * 0.9, cy + s))
            painter.drawLine(QPointF(cx + s * 0.9, cy - s), QPointF(cx + s * 0.2, cy + s))
        elif badge == "perpendicular":  # a small T
            painter.drawLine(QPointF(cx - s, cy + s), QPointF(cx + s, cy + s))
            painter.drawLine(QPointF(cx, cy + s), QPointF(cx, cy - s))
        elif badge == "midpoint":  # an outlined downward triangle
            path.moveTo(cx - s, cy - s * 0.7)
            path.lineTo(cx + s, cy - s * 0.7)
            path.lineTo(cx, cy + s * 0.8)
            path.closeSubpath()
            painter.drawPath(path)
        elif badge == "concentric":  # nested circles
            painter.drawEllipse(centre, s, s)
            painter.drawEllipse(centre, s * 0.45, s * 0.45)
        elif badge == "collinear":  # a slanted stroke with tiny end ticks
            painter.drawLine(QPointF(cx - s, cy + s), QPointF(cx + s, cy - s))
            painter.drawLine(QPointF(cx - s, cy + s * 0.3), QPointF(cx - s * 0.3, cy + s))
            painter.drawLine(QPointF(cx + s * 0.3, cy - s), QPointF(cx + s, cy - s * 0.3))
        elif badge == "symmetric":  # a bracket pair with a dashed centre line
            path.moveTo(cx - s * 0.3, cy - s)
            path.lineTo(cx - s, cy - s)
            path.lineTo(cx - s, cy + s)
            path.lineTo(cx - s * 0.3, cy + s)
            path.moveTo(cx + s * 0.3, cy - s)
            path.lineTo(cx + s, cy - s)
            path.lineTo(cx + s, cy + s)
            path.lineTo(cx + s * 0.3, cy + s)
            painter.drawPath(path)
            pen = QPen(colour, 1.0)
            pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawLine(QPointF(cx, cy - s), QPointF(cx, cy + s))
        else:
            painter.drawRect(QRectF(cx - s, cy - s, 2 * s, 2 * s))
        painter.setBrush(Qt.BrushStyle.NoBrush)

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
