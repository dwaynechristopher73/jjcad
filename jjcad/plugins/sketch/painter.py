"""The sketch plugin's canvas overlay painter (API 1.6): the rubber preview
of the entity being drawn, the snap marker, the green check mark at a
line chain's current endpoint, the constraint badges (chunk 2) and the
dimensions (chunk 3), painted with QPainter in logical pixels over the
canvas. Everything that is geometry lives in the OCCT view; this is
screen-space only (plan 2.3).

Badges (reference 9.2, 6.8, 14.9): small light-grey outline pictograms
beside their geometry, placed by ``core.sketch.badges`` (which also gives
the picker the same rectangles); a hovered badge takes the hover colour,
a selected one the accent; the Sketch Palette's Show Constraints option
hides them all. Point-to-point coincidents and Fix have no badge.

Dimensions (reference 3, 10; chunk 3 item 6): each one's text, dimension
line, extension lines, arrow heads or angle arc are laid out in pixels by
the type's ``DimensionSpec`` (API 1.8, looked up in the registry) and
drawn here; the text is a fixed 12 px at every zoom on a translucent
backing, ``fx:`` before an expression, in parentheses when driven; a
hovered dimension takes the hover colour, a selected one the accent, one
named by a failed solve the conflict red. ``dimension_boxes`` are the text
rectangles the picker, the probe and the tests use; Show Dimensions off
draws none. The chunk 3 spike measured 1.1 ms of paint for 50 labels and
7.5 ms for 400 on this PC (``last_dimension_paint_s`` keeps the figure).
"""

from __future__ import annotations

import logging
import math
import time
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainterPath, QPen
from PySide6.QtWidgets import QApplication

from jjcad.core.sketch.badges import BADGE_SIZE, badge_rects
from jjcad.core.sketch.dimension_display import ARROW_HALF_WIDTH, ARROW_LENGTH, TEXT_PADDING, DimensionLayout, SYMBOLS, builtin_spec, label_text, layout_dimension, value_text
from jjcad.core.sketch.model import SketchError
from jjcad.ui import theme

log = logging.getLogger(__name__)

CHECK_RADIUS = 9
SNAP_SIZE = 8
TANGENT_MARK = 4.0  # the X at a tangent point, half size


class SketchPainter:
    def __init__(self, session: Any, canvas: Any) -> None:
        self.session = session
        self.canvas = canvas
        self._request: Any = None
        self._editor: Any = None
        self.badge_boxes: dict[str, list[QRectF]] = {}  # constraint ID -> the rectangles drawn (for the probe and tests)
        self.dimension_boxes: dict[str, QRectF] = {}  # dimension ID -> its text rectangle (picking, the probe, tests)
        self.external_boxes: dict[tuple[str, str], QRectF] = {}  # (sketch name, dimension ID) -> text rectangle, outside a sketch (10.2)
        self.layouts: dict[str, DimensionLayout] = {}  # dimension ID -> the drawing of the last paint
        self.preview_box: QRectF | None = None  # the text rectangle of the dimension being placed, last frame (tests)
        self.last_dimension_paint_s = 0.0  # the dimension paint of the last frame (the timing test)
        self._font: QFont | None = None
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
        elif event in ("history", "document", "sketch_options", "view"):
            self.repaint()  # the dimensions shown outside a sketch follow the document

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

    def dimensions_shown(self) -> bool:
        editor = self._editor
        return editor is not None and bool(editor.sketch.options.get("show_dimensions", True))

    def external_sketches(self) -> list:
        """Outside a sketch: every solved sketch whose Show Dimensions is on and that has dimensions (reference 10.2)."""
        if self.session.mode == "sketch":
            return []
        out = []
        document = self.session.document
        for feature in document.features:
            params = getattr(feature, "params", None)
            if not isinstance(params, dict) or feature.type_name != "Sketch" or not params.get("dimensions"):
                continue
            if not params.get("options", {}).get("show_dimensions", True):
                continue
            result = document.sketches.get(feature.name)
            if result is not None:
                out.append(result)
        return out

    def has_content(self) -> bool:
        """True while there is something to draw (a tool with a preview, badges or dimensions)."""
        editor = self._editor
        if editor is None:
            return bool(self.external_sketches())
        tool = getattr(editor, "tool", None)
        if tool is not None and tool.preview_items():
            return True
        if self.dimensions_shown() and editor.sketch.dimensions:
            return True
        return self.badges_shown() and any(c.badge and c.type not in ("fix",) and not (c.type == "coincident" and all(editor.sketch.is_point_ref(r) for r in c.refs)) for c in editor.sketch.constraints.values())

    # -- dimensions (chunk 3 item 6) -------------------------------------------------------------
    def font(self) -> QFont:
        """The label font: the application font at a fixed pixel size (plan 2.3)."""
        if self._font is None:
            font = QFont(QApplication.font())
            font.setPixelSize(theme.SKETCH_DIMENSION_FONT_PX)
            self._font = font
        return self._font

    def text_for(self, dimension) -> str:
        """The label: the value in the document's unit, ``fx:`` for an expression, parentheses when driven."""
        return label_text(dimension, self.session.document.display_unit)

    def preview_text(self, dimension) -> str:
        """The label while placing: the measured value alone, never ``fx:`` or parentheses (a preview has no expression; Dwayne's finding 2)."""
        text = SYMBOLS.get(dimension.type, "") + value_text(dimension.value, dimension.unit, self.session.document.display_unit)
        return f"{text}°" if dimension.unit == "deg" else text

    def _spec_for(self, dimension_type: str):
        registry = getattr(self.session, "registry", None)
        if registry is not None and registry.has_sketch_dimension(dimension_type):
            return registry.sketch_dimension(dimension_type).spec
        return builtin_spec(dimension_type)

    def layout_for(self, sketch, dimension) -> DimensionLayout | None:
        try:
            return layout_dimension(sketch, dimension, self._project, self._spec_for(dimension.type))
        except SketchError:
            return None

    def text_rect(self, text: str, centre) -> QRectF:
        metrics = QFontMetricsF(self.font())
        width = metrics.horizontalAdvance(text) + 2 * TEXT_PADDING
        height = metrics.height() + 2
        return QRectF(centre[0] - width / 2, centre[1] - height / 2, width, height)

    def _paint_dimensions(self, painter, editor) -> None:
        started = time.perf_counter()
        self.dimension_boxes = {}
        self.layouts = {}
        if not self.dimensions_shown() or not editor.sketch.dimensions:
            self.last_dimension_paint_s = 0.0
            return
        selected = set(editor.selection)
        hover = editor.hover
        conflicting = set(editor.report.conflicting) if editor.report.status == "failed" else set()
        painter.setFont(self.font())
        for dimension in editor.sketch.dimensions.values():
            layout = self.layout_for(editor.sketch, dimension)
            if layout is None:
                continue
            if dimension.id in selected:
                rgb, text_rgb = theme.SKETCH_SELECTED, theme.SKETCH_SELECTED
            elif dimension.id == hover:
                rgb, text_rgb = theme.SKETCH_HOVER, theme.SKETCH_HOVER
            elif dimension.id in conflicting:
                rgb, text_rgb = theme.SKETCH_CONFLICT, theme.SKETCH_CONFLICT
            else:
                rgb, text_rgb = theme.SKETCH_DIMENSION_LINE, theme.SKETCH_DIMENSION_TEXT
            box = self.draw_dimension(painter, layout, self.text_for(dimension), QColor(*rgb), QColor(*text_rgb))
            self.dimension_boxes[dimension.id] = box
            self.layouts[dimension.id] = layout
        self.last_dimension_paint_s = time.perf_counter() - started

    def _paint_external(self, painter) -> None:
        """Outside a sketch: the dimensions of every sketch with Show Dimensions on (reference 10.2)."""
        self.external_boxes = {}
        self.dimension_boxes = {}
        self.layouts = {}
        results = self.external_sketches()
        if not results:
            return
        painter.setFont(self.font())
        for result in results:
            def project(x: float, y: float, plane=result.plane) -> tuple[float, float]:
                p = self.canvas.plane_to_screen(plane, x, y)
                return (p.x(), p.y())

            for dimension in result.sketch.dimensions.values():
                try:
                    layout = layout_dimension(result.sketch, dimension, project, self._spec_for(dimension.type))
                except SketchError:
                    layout = None
                if layout is None:
                    continue
                box = self.draw_dimension(painter, layout, self.text_for(dimension), QColor(*theme.SKETCH_DIMENSION_LINE), QColor(*theme.SKETCH_DIMENSION_TEXT))
                self.external_boxes[(result.name, dimension.id)] = box

    def external_dimension_at(self, xy: tuple[float, float]) -> tuple[str, str] | None:
        """The (sketch name, dimension ID) whose text box holds a canvas point, outside a sketch."""
        best = None
        for key, rect in self.external_boxes.items():
            if rect.contains(QPointF(*xy)) and (best is None or rect.width() * rect.height() < best[0]):
                best = (rect.width() * rect.height(), key)
        return best[1] if best else None

    def draw_dimension(self, painter, layout: DimensionLayout, text: str, colour: QColor, text_colour: QColor) -> QRectF:
        """Draw one laid-out dimension; returns the text rectangle."""
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(colour, 1.5))
        for (x0, y0), (x1, y1) in layout.lines:
            painter.drawLine(QPointF(x0, y0), QPointF(x1, y1))
        if layout.arc is not None:
            (cx, cy), radius, a0, a1 = layout.arc
            steps = max(8, int(abs(a1 - a0) / (math.pi / 36)) + 1)
            path = QPainterPath()
            for i in range(steps + 1):
                a = a0 + (a1 - a0) * i / steps
                p = QPointF(cx + radius * math.cos(a), cy + radius * math.sin(a))
                if i == 0:
                    path.moveTo(p)
                else:
                    path.lineTo(p)
            painter.drawPath(path)
        for (px, py), (dx, dy) in layout.arrows:
            head = QPainterPath(QPointF(px, py))
            head.lineTo(QPointF(px - dx * ARROW_LENGTH + (-dy) * ARROW_HALF_WIDTH, py - dy * ARROW_LENGTH + dx * ARROW_HALF_WIDTH))
            head.lineTo(QPointF(px - dx * ARROW_LENGTH - (-dy) * ARROW_HALF_WIDTH, py - dy * ARROW_LENGTH - dx * ARROW_HALF_WIDTH))
            head.closeSubpath()
            painter.fillPath(head, colour)
        for mx, my in layout.marks:
            painter.drawLine(QPointF(mx - TANGENT_MARK, my - TANGENT_MARK), QPointF(mx + TANGENT_MARK, my + TANGENT_MARK))
            painter.drawLine(QPointF(mx - TANGENT_MARK, my + TANGENT_MARK), QPointF(mx + TANGENT_MARK, my - TANGENT_MARK))
        rect = self.text_rect(text, layout.text)
        backing = QColor(theme.BG_BASE)
        backing.setAlpha(170)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(backing)
        painter.drawRoundedRect(rect, 2, 2)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(text_colour, 1.0))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)
        return rect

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
        if not self.canvas.scene or not self.canvas.scene.is_attached:
            return
        if editor is None:
            self._paint_external(painter)
            return
        self.external_boxes = {}
        self._paint_badges(painter, editor)
        self._paint_dimensions(painter, editor)
        tool = getattr(editor, "tool", None)
        self.preview_box = None
        if tool is None:
            return
        plane = tool.plane
        colour = QColor(*theme.SKETCH_UNDER)
        painter.setPen(QPen(colour, 1.5))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for item in tool.preview_items():
            kind = item[0]
            if kind == "dimension":  # a dimension being placed (chunk 3 item 7): the Dimension object, drawn in the preview colour
                layout = self.layout_for(editor.sketch, item[1])
                if layout is not None:
                    painter.setFont(self.font())
                    self.preview_box = self.draw_dimension(painter, layout, self.preview_text(item[1]), colour, colour)
                    painter.setPen(QPen(colour, 1.5))
            elif kind == "line":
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
