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

Inference on screen (chunk 4 item 7; reference 2.3, 3, 9.1, 9.3, U25): the
running tool's ``snap_marker`` (a square on a point, a triangle on a
midpoint, an X on an intersection, a circle on a curve), its dashed
``tracking`` lines and the ``glyph`` beside the cursor (the badge
pictogram of the constraint the click will write, or a constraint tool's
own pictogram), all in the blue-cyan ``SKETCH_INFERENCE``, drawn over the
rubber band. Any registered entity type in the rubber band is drawn from
its spec's polyline (``entity``, API 1.9); a spline's interior fit points
are grey dots while the sketch is edited.

Grips (chunk 5 item 4, API 1.10): the running tool's ``handles()`` are
drawn over everything as small filled dots in the handle colour with a
dark rim (Fillet's radius handle half way along its arc, reference 6.1);
``grip_rects`` keeps where, for the tests and the probe.

The sketch origin (backlog P20, chunk 5 decision 22; reference 2.3: drawn
only when selected) is a small cross at (0, 0), in the hover colour while
it is hovered and the selection colour while it is selected; nothing is
drawn there otherwise. ``origin_rect`` keeps where, for the tests and the
probe.
"""

from __future__ import annotations

import logging
import math
import time
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainterPath, QPen, QTransform
from PySide6.QtWidgets import QApplication

from jjcad.core.sketch import splines
from jjcad.core.sketch.badges import BADGE_SIZE, badge_rects
from jjcad.core.sketch.curve_types import spline_handles
from jjcad.core.sketch.dimension_display import ARROW_HALF_WIDTH, ARROW_LENGTH, TEXT_PADDING, DimensionLayout, SYMBOLS, builtin_spec, label_text, layout_dimension, value_text
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.hittest import pixels_per_mm
from jjcad.core.sketch.model import SketchError
from jjcad.ui import theme

log = logging.getLogger(__name__)

CHECK_RADIUS = 9
SNAP_SIZE = 10  # the snap marker, pixels across
GLYPH_OFFSET = (16.0, -16.0)  # the inference glyph's centre from the cursor: above right, clear of the pointer and of the value boxes below right
FIT_POINT_RADIUS = 2.5
HANDLE_SIZE = 7.0  # a spline handle's end, pixels across
GRIP_RADIUS = 4.5  # a tool's grip (API 1.10: Fillet's radius handle), pixels
ORIGIN_CROSS = 6.0  # the sketch origin's cross when hovered or selected (P20), half its size in pixels
COMB_PIXELS = 40.0  # the curvature comb's longest tooth at Scale 1 (departure 29; Setup Curvature Display's Scale, N17)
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
        self.glyph_rect: QRectF | None = None  # the inference or tool pictogram beside the cursor, last frame (tests, the probe)
        self.marker_rect: QRectF | None = None  # the snap marker, last frame
        self.grip_rects: dict[str, QRectF] = {}  # the running tool's grips by name, last frame (tests, the probe)
        self.highlight_rects: list[QRectF] = []  # the trim and extend highlight pieces, last frame (the probe; chunk 5 item 11)
        self.manipulator: dict[str, Any] | None = None  # Move/Copy's manipulator on screen, last frame: hub, tips, ring (the probe)
        self.origin_rect: QRectF | None = None  # the sketch origin's cross, last frame, when hovered or selected (P20)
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
        """Outside a sketch: every solved sketch whose Browser Show Dimensions is on and that has dimensions
        (reference 1, 10.2: a finished sketch shows none until it is turned on; session 4f fix 3)."""
        if self.session.mode == "sketch":
            return []
        out = []
        document = self.session.document
        for feature in document.features:
            params = getattr(feature, "params", None)
            if not isinstance(params, dict) or feature.type_name != "Sketch" or not params.get("dimensions"):
                continue
            if not params.get("options", {}).get("show_dimensions_outside", False):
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
        if tool is not None and (tool.preview_items() or self.grips(tool)):
            return True
        if self.drop_items(editor):
            return True
        if self.dimensions_shown() and editor.sketch.dimensions:
            return True
        if self.fit_points(editor):
            return True
        if editor.hover == "origin" or "origin" in editor.selection:  # the origin's cross (P20) follows the view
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

    def offset_texts(self, editor) -> dict[str, tuple[float, float, float, float]]:
        """The text rectangles ``(x0, y0, x1, y1)`` of the offset dimensions as this frame draws them, by dimension
        ID: what an offset's badge moves clear of (chunk 6b item F21). Empty with Show Dimensions off: nothing is
        drawn over the badge then. The badges are painted before the dimensions, so this lays the texts out itself."""
        out: dict[str, tuple[float, float, float, float]] = {}
        if not self.dimensions_shown():
            return out
        sketch = editor.sketch
        for dimension in sketch.dimensions.values():
            if dimension.type != "distance" or len(dimension.refs) != 1 or dimension.refs[0] not in sketch.constraints:
                continue
            layout = self.layout_for(sketch, dimension)
            if layout is None:
                continue
            rect = self.text_rect(self.text_for(dimension), layout.text)
            out[dimension.id] = (rect.left(), rect.top(), rect.right(), rect.bottom())
        return out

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
        """Outside a sketch: the dimensions of every sketch with the Browser's Show Dimensions on (reference 10.2)."""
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

    @staticmethod
    def grips(tool) -> list[tuple[str, tuple[float, float]]]:
        """The running tool's grips (API 1.10 ``SketchTool.handles``); none for a tool without the method."""
        handles = getattr(tool, "handles", None)
        return list(handles()) if callable(handles) else []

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

    @staticmethod
    def drop_items(editor) -> list[tuple]:
        """With no tool running: the marker on the point a dragged point would be joined to if let go now, and the
        coincident glyph beside the pointer, as a drawing tool's pick on that point shows them (chunk 6b item F24).
        None while letting go there would be refused (a line's end on its own other end)."""
        drop = getattr(editor, "drop", None)
        if drop is None or getattr(editor, "drop_refusal", ""):
            return []
        items: list[tuple] = [("snap_marker", drop.kind, drop.point)]
        if drop.glyph and editor.drop_pointer is not None:
            items.append(("glyph", drop.glyph, False, editor.drop_pointer))
        return items

    def _paint_snap_items(self, painter, plane, items: list[tuple], inference: QColor) -> None:
        """The snap marker, the dashed tracking lines and the glyph beside the pointer (U25), over everything else."""
        for item in items:
            if item[0] == "tracking":  # dashed alignment lines (reference 2.3)
                pen = QPen(inference, 1.5)
                pen.setStyle(Qt.PenStyle.DashLine)
                painter.setPen(pen)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawLine(self.to_screen(plane, *item[1]), self.to_screen(plane, *item[2]))
        for item in items:
            if item[0] == "snap_marker":
                self.marker_rect = self._draw_snap_marker(painter, item[1], self.to_screen(plane, *item[2]), inference)
            elif item[0] == "glyph":
                self.glyph_rect = self.draw_glyph(painter, item[1], item[3], inference, rotate=bool(item[2]))

    def paint(self, painter) -> None:
        editor = self._editor
        if not self.canvas.scene or not self.canvas.scene.is_attached:
            return
        if editor is None:
            self._paint_external(painter)
            return
        self.external_boxes = {}
        self._paint_text_frames(painter, editor)
        self._paint_fit_points(painter, editor)
        self._paint_combs(painter, editor)
        self._paint_handles(painter, editor)
        self._paint_badges(painter, editor)
        self._paint_dimensions(painter, editor)
        self._paint_origin(painter, editor)
        tool = getattr(editor, "tool", None)
        self.preview_box = None
        self.glyph_rect = None
        self.marker_rect = None
        self.grip_rects = {}
        self.highlight_rects = []
        self.manipulator = None
        inference = QColor(*theme.SKETCH_INFERENCE)
        if tool is None:
            self._paint_snap_items(painter, editor.plane, self.drop_items(editor), inference)
            return
        plane = tool.plane
        colour = QColor(*theme.SKETCH_UNDER)
        painter.setPen(QPen(colour, 1.5))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        overlay_items = []  # markers, tracking lines and glyphs go over the rubber band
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
            elif kind == "dashed_line":  # construction in the rubber band (a Center Rectangle's diagonals)
                pen = QPen(colour, 1.5)
                pen.setStyle(Qt.PenStyle.DashLine)
                painter.setPen(pen)
                painter.drawLine(self.to_screen(plane, *item[1]), self.to_screen(plane, *item[2]))
                painter.setPen(QPen(colour, 1.5))
            elif kind == "circle":
                self._draw_arc(painter, plane, item[1], item[2], 0.0, 2 * math.pi)
            elif kind == "arc":
                self._draw_arc(painter, plane, item[1], item[2], item[3], item[4])
            elif kind == "entity":  # any registered entity type in the rubber band, drawn from its spec's polyline (API 1.9)
                self._draw_polyline(painter, plane, spec_of(item[1]).sample(item[1]))
            elif kind == "polyline":
                self._draw_polyline(painter, plane, item[1])
            elif kind == "smooth":  # a curve shown before it is inserted, through its points' own places (chunk 6b item F22)
                self._draw_smooth(painter, plane, item[1])
            elif kind == "curves":  # every curve of a placed drawing, drawn through its map (Phase 2.5 item E15)
                self._draw_curves(painter, plane, item[1], item[2])
            elif kind == "highlight":  # a curve piece Trim would remove or Extend would add (chunk 5 item 3; departure 39)
                painter.setPen(QPen(QColor(*theme.SKETCH_TRIM_HIGHLIGHT), theme.SKETCH_HOVER_WIDTH))
                points = spec_of(item[1]).sample(item[1])
                self._draw_polyline(painter, plane, points)
                screen = [self.to_screen(plane, *p) for p in points]
                if screen:  # where the piece lies, for the probe (item 11)
                    xs, ys = [p.x() for p in screen], [p.y() for p in screen]
                    self.highlight_rects.append(QRectF(min(xs) - 2, min(ys) - 2, max(xs) - min(xs) + 4, max(ys) - min(ys) + 4))
                painter.setPen(QPen(colour, 1.5))
            elif kind == "manipulator":  # Move/Copy's arrows and ring on the selection (chunk 5 item 9; reference 6.7)
                self._draw_manipulator(painter, plane, item)
                painter.setPen(QPen(colour, 1.5))
                painter.setBrush(Qt.BrushStyle.NoBrush)
            elif kind == "point":
                p = self.to_screen(plane, *item[1])
                painter.drawEllipse(p, 2.5, 2.5)
            elif kind in ("snap_marker", "tracking", "glyph"):
                overlay_items.append(item)
            elif kind == "check":
                self._draw_check(painter, self.to_screen(plane, *item[1]))
        self._paint_snap_items(painter, plane, overlay_items, inference)
        for name, point in self.grips(tool):  # the tool's grips (API 1.10), over everything: a filled dot with a dark rim
            p = self.to_screen(plane, *point)
            painter.setPen(QPen(QColor(theme.BG_BASE), 1.0))
            painter.setBrush(QColor(*theme.SKETCH_HANDLE))
            painter.drawEllipse(p, GRIP_RADIUS, GRIP_RADIUS)
            self.grip_rects[name] = QRectF(p.x() - GRIP_RADIUS, p.y() - GRIP_RADIUS, 2 * GRIP_RADIUS, 2 * GRIP_RADIUS)
        painter.setBrush(Qt.BrushStyle.NoBrush)

    def _draw_manipulator(self, painter, plane, item) -> None:
        """Move/Copy's manipulator (chunk 5 item 9; reference 6.7): ``("manipulator", hub, tips, ring)``, the hub and
        each arrow tip in sketch millimetres, the ring's radius in pixels (0 for none), all in the handle colour;
        the grips at the tips and on the ring are drawn with the tool's grips, over everything."""
        _kind, hub, tips, ring = item
        centre = self.to_screen(plane, *hub)
        self.manipulator = {"hub": (centre.x(), centre.y()), "tips": [], "ring": float(ring)}  # for the probe (item 11)
        painter.setPen(QPen(QColor(*theme.SKETCH_HANDLE), 2.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for tip in tips:
            p = self.to_screen(plane, *tip)
            self.manipulator["tips"].append((p.x(), p.y()))
            painter.drawLine(centre, p)
            dx, dy = p.x() - centre.x(), p.y() - centre.y()
            length = math.hypot(dx, dy)
            if length > 1e-9:  # the head: two strokes back from the tip
                ux, uy = dx / length, dy / length
                for side in (1.0, -1.0):
                    painter.drawLine(p, QPointF(p.x() - 9 * ux - 5 * side * uy, p.y() - 9 * uy + 5 * side * ux))
        if ring > 0:
            painter.drawEllipse(centre, float(ring), float(ring))
        painter.drawEllipse(centre, 2.5, 2.5)  # the hub: the pivot's image

    # -- inference on screen (chunk 4 item 7; reference 2.3, 9.1, 9.3, U25) ------------------------
    def draw_glyph(self, painter, name: str, cursor_xy, colour: QColor, rotate: bool = False) -> QRectF:
        """A badge pictogram beside the cursor (above right: the value boxes stand below right); returns its box."""
        centre = QPointF(cursor_xy[0] + GLYPH_OFFSET[0], cursor_xy[1] + GLYPH_OFFSET[1])
        self._draw_badge(painter, name, centre, colour, rotate, pen_width=2.0)
        s = BADGE_SIZE / 2 + 2
        return QRectF(centre.x() - s, centre.y() - s, 2 * s, 2 * s)

    def _draw_snap_marker(self, painter, kind: str, p: QPointF, colour: QColor) -> QRectF | None:
        """The marker at the snap point: a square on a point, a triangle on a
        midpoint, an X on an intersection, a circle on a curve, a circle with
        a grazing line for a tangent, a small x where a tracking line ends; the
        grid shows none."""
        if kind == "grid":
            return None
        s = SNAP_SIZE / 2
        painter.setPen(QPen(colour, 2.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        x, y = p.x(), p.y()
        if kind in ("endpoint", "center", "concentric"):
            painter.drawRect(QRectF(x - s, y - s, 2 * s, 2 * s))
        elif kind == "midpoint":
            path = QPainterPath(QPointF(x - s, y + s * 0.8))
            path.lineTo(QPointF(x + s, y + s * 0.8))
            path.lineTo(QPointF(x, y - s))
            path.closeSubpath()
            painter.drawPath(path)
        elif kind == "intersection":
            painter.drawLine(QPointF(x - s, y - s), QPointF(x + s, y + s))
            painter.drawLine(QPointF(x - s, y + s), QPointF(x + s, y - s))
        elif kind == "on_curve":
            painter.drawEllipse(p, s, s)
        elif kind == "tangent":
            painter.drawEllipse(p, s * 0.8, s * 0.8)
            painter.drawLine(QPointF(x - s * 1.3, y - s * 0.8), QPointF(x + s * 1.3, y - s * 0.8))
        else:  # horizontal, vertical, tracking, parallel, perpendicular, a plugin's: a small x
            painter.drawLine(QPointF(x - s * 0.6, y - s * 0.6), QPointF(x + s * 0.6, y + s * 0.6))
            painter.drawLine(QPointF(x - s * 0.6, y + s * 0.6), QPointF(x + s * 0.6, y - s * 0.6))
        return QRectF(x - s - 1, y - s - 1, 2 * s + 2, 2 * s + 2)

    def _paint_origin(self, painter, editor) -> None:
        """The sketch origin as a small cross while it is hovered or selected (P20; reference 2.3)."""
        self.origin_rect = None
        selected = "origin" in editor.selection
        if not selected and editor.hover != "origin":
            return
        p = self.to_screen(editor.plane, 0.0, 0.0)
        s = ORIGIN_CROSS
        painter.setPen(QPen(QColor(*(theme.SKETCH_SELECTED if selected else theme.SKETCH_HOVER)), 2.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawLine(QPointF(p.x() - s, p.y()), QPointF(p.x() + s, p.y()))
        painter.drawLine(QPointF(p.x(), p.y() - s), QPointF(p.x(), p.y() + s))
        self.origin_rect = QRectF(p.x() - s - 1, p.y() - s - 1, 2 * s + 2, 2 * s + 2)

    def fit_points(self, editor) -> list[tuple[float, float]]:
        """A spline's interior fit points (every one on a closed spline), drawn grey (reference 3); none with Show Points off."""
        if editor is None or not editor.sketch.options.get("show_points", True):
            return []
        out = []
        for entity in editor.sketch.entities.values():
            if entity.type == "spline":
                fit = list(entity.fit)
                out += fit if entity.closed else fit[1:-1]
        return out

    def _paint_text_frames(self, painter, editor) -> None:
        """Each text's frame, dashed, with its two corner points (reference 5.11: the frame is
        sketch geometry; departure 32: drawn always, thin and grey, in the selection colour when
        the text is selected)."""
        texts = [e for e in editor.sketch.entities.values() if e.type == "text"]
        if not texts:
            return
        selected = set(editor.selection)
        for e in texts:
            colour = QColor(*(theme.SKETCH_SELECTED if e.id in selected else theme.SKETCH_TEXT_FRAME))
            pen = QPen(colour, 1.0)
            pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            corners = [self.to_screen(editor.plane, *c) for c in e.frame()]
            for a, b in zip(corners, corners[1:] + corners[:1]):
                painter.drawLine(a, b)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(colour)
            for c in (e.corner, e.opposite):
                painter.drawEllipse(self.to_screen(editor.plane, *c), FIT_POINT_RADIUS, FIT_POINT_RADIUS)
            painter.setBrush(Qt.BrushStyle.NoBrush)

    def _paint_fit_points(self, painter, editor) -> None:
        points = self.fit_points(editor)
        if not points:
            return
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(*theme.SKETCH_FIT_POINT))
        for x, y in points:
            painter.drawEllipse(self.to_screen(editor.plane, x, y), FIT_POINT_RADIUS, FIT_POINT_RADIUS)
        painter.setBrush(Qt.BrushStyle.NoBrush)

    # -- spline handles and the curvature comb (chunk 4 item 11; reference 5.8) ------------------
    def handles(self, editor) -> list[tuple[str, str, tuple[float, float], tuple[float, float]]]:
        """The handles drawn now (no tool running): every selected open spline's end handles and
        every selected fit point's tangent handle (departure 25 as changed): (spline, name, from, to)."""
        if editor is None or editor.tool is not None:
            return []
        out, seen = [], set()
        for spline_id in editor.selected_splines():
            for name, a, b, _pole in spline_handles(editor.sketch.entities[spline_id]):
                out.append((spline_id, name, a, b))
                seen.add((spline_id, name))
        for item in editor.selection:
            owner, _, role = item.partition(".")
            entity = editor.sketch.entities.get(owner)
            if getattr(entity, "type", "") != "spline" or not (role.startswith("p") and role[1:].isdigit()):
                continue
            for name, a, b, _pole in spline_handles(entity, (int(role[1:]),), ends=False):
                if (owner, name) not in seen:
                    out.append((owner, name, a, b))
                    seen.add((owner, name))
        return out

    def _paint_handles(self, painter, editor) -> None:
        handles = self.handles(editor)
        if not handles:
            return
        colour = QColor(*theme.SKETCH_HANDLE)
        for _spline, name, a, b in handles:
            painter.setPen(QPen(colour, 1.5))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            pa, pb = self.to_screen(editor.plane, *a), self.to_screen(editor.plane, *b)
            painter.drawLine(pa, pb)
            painter.setBrush(colour)
            if name[0] in "tf":  # a tangent handle (an end's or a fit point's) ends in a filled square
                painter.drawRect(QRectF(pb.x() - HANDLE_SIZE / 2, pb.y() - HANDLE_SIZE / 2, HANDLE_SIZE, HANDLE_SIZE))
            else:  # a curvature handle ends in a filled diamond
                path = QPainterPath(QPointF(pb.x(), pb.y() - HANDLE_SIZE / 2 - 1))
                for dx, dy in ((HANDLE_SIZE / 2 + 1, 0), (0, HANDLE_SIZE / 2 + 1), (-HANDLE_SIZE / 2 - 1, 0)):
                    path.lineTo(QPointF(pb.x() + dx, pb.y() + dy))
                path.closeSubpath()
                painter.drawPath(path)
        painter.setBrush(Qt.BrushStyle.NoBrush)

    def comb_teeth(self, editor, spline_id: str) -> list[tuple[tuple[float, float], tuple[float, float]]]:
        """The comb's teeth in sketch mm, (on the curve, tip): drawn on the side away from the turn, the longest
        ``COMB_PIXELS`` times the comb's Scale long, as many as its Density (Setup Curvature Display, N17)."""
        entity = editor.sketch.entities.get(spline_id)
        if entity is None or entity.type != "spline":
            return []
        e = entity
        density, times = editor.comb_settings.get(spline_id, (None, 1.0))
        teeth = splines.comb(splines.curve2d(e.poles, e.knots, e.mults, e.degree, e.closed), len(e.knots), teeth=density)
        largest = max((abs(k) for _p, _n, k in teeth), default=0.0)
        if largest < 1e-12:
            return [(p, p) for p, _n, _k in teeth]
        px_per_mm = pixels_per_mm(self._project) or 1.0  # read over a span, not one millimetre in whole pixels (X21)
        scale = COMB_PIXELS * times / px_per_mm / largest
        return [(p, (p[0] - n[0] * k * scale, p[1] - n[1] * k * scale)) for p, n, k in teeth]

    def _paint_combs(self, painter, editor) -> None:
        if editor is None or not editor.combs:
            return
        colour = QColor(*theme.SKETCH_COMB)
        painter.setPen(QPen(colour, 1.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for spline_id in sorted(editor.combs):
            teeth = self.comb_teeth(editor, spline_id)
            for p, tip in teeth:
                painter.drawLine(self.to_screen(editor.plane, *p), self.to_screen(editor.plane, *tip))
            self._draw_polyline(painter, editor.plane, [tip for _p, tip in teeth])

    def _draw_polyline(self, painter, plane, points) -> None:
        if len(points) < 2:
            return
        path = QPainterPath(self.to_screen(plane, *points[0]))
        for p in points[1:]:
            path.lineTo(self.to_screen(plane, *p))
        painter.drawPath(path)

    def _draw_smooth(self, painter, plane, points) -> None:
        """A curve's polyline through its points' own places on the canvas, not rounded to the pixel grid as
        ``to_screen`` rounds a sketch point: rounded, a small circle's sides show (F22, PL25's finding)."""
        if len(points) < 2:
            return
        project = self.canvas.project_to_screen
        path = QPainterPath(project(*plane.to_3d(*points[0])))
        for p in points[1:]:
            path.lineTo(project(*plane.to_3d(*p)))
        painter.drawPath(path)

    def _draw_curves(self, painter, plane, polylines, sim) -> None:
        """A placed drawing's curves (``insert_display.Display``): ``polylines`` are theirs in the file's own
        millimetres, each a ``QPolygonF``, and ``sim`` maps those into the sketch. They are drawn through that map and the plane's own
        place on the canvas as one transform, so no point is projected here (item E15: a drag's move projected
        108,000 points before); the view is a parallel one, so three projected points give the plane's map exactly,
        through the points' own places as ``_draw_smooth`` draws (not the pixel grid's). The pen keeps its width
        whatever the scale."""
        project = self.canvas.project_to_screen
        span = 1000.0  # millimetres between the projected points: their places differ by far more than a rounding
        o, a, b = project(*plane.to_3d(0.0, 0.0)), project(*plane.to_3d(span, 0.0)), project(*plane.to_3d(0.0, span))
        ux, uy, vx, vy = (a.x() - o.x()) / span, (a.y() - o.y()) / span, (b.x() - o.x()) / span, (b.y() - o.y()) / span
        c, s = sim.scale * math.cos(sim.turn), sim.scale * math.sin(sim.turn)
        f = -1.0 if sim.flip else 1.0  # the map: (x, y) to shift + scale * turn(x, f * y)
        tx, ty = sim.shift
        to_canvas = QTransform(ux * c + vx * s, uy * c + vy * s, f * (vx * c - ux * s), f * (vy * c - uy * s), o.x() + ux * tx + vx * ty, o.y() + uy * tx + vy * ty)
        pen = QPen(painter.pen())
        pen.setCosmetic(True)
        painter.save()
        painter.setPen(pen)
        painter.setWorldTransform(to_canvas, True)
        for polyline in polylines:
            painter.drawPolyline(polyline)
        painter.restore()

    # -- badges ------------------------------------------------------------------------------
    def _paint_badges(self, painter, editor) -> None:
        self.badge_boxes = {}
        if not self.badges_shown():
            return
        selected = set(editor.selection)
        hover = editor.hover
        bounds = (0.0, 0.0, float(self.canvas.width()), float(self.canvas.height()))  # a badge keeps to the canvas (N21, decision 127)
        for anchor, (x0, y0, x1, y1) in badge_rects(editor.sketch, self._project, bounds, self.offset_texts(editor)):
            box = QRectF(x0, y0, x1 - x0, y1 - y0)
            self.badge_boxes.setdefault(anchor.constraint_id, []).append(box)
            if anchor.constraint_id in selected:
                rgb = theme.SKETCH_SELECTED
            elif anchor.constraint_id == hover:
                rgb = theme.SKETCH_HOVER
            else:
                rgb = theme.SKETCH_BADGE
            self._draw_badge(painter, anchor.badge, box.center(), QColor(*rgb), anchor.rotate)

    def _draw_badge(self, painter, badge: str, centre: QPointF, colour: QColor, rotate: bool, pen_width: float = 1.5) -> None:
        s = BADGE_SIZE / 2
        cx, cy = centre.x(), centre.y()
        backing = QColor(theme.BG_BASE)
        backing.setAlpha(150)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(backing)
        painter.drawRoundedRect(QRectF(cx - s - 2, cy - s - 2, 2 * s + 4, 2 * s + 4), 3, 3)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(colour, pen_width))
        path = QPainterPath()
        if badge == "fix":  # a padlock: the Fix tool's pictogram at the cursor (9.1, 9.2); Fix has no badge
            painter.drawRect(QRectF(cx - s * 0.75, cy - s * 0.1, s * 1.5, s * 1.1))
            path.moveTo(cx - s * 0.45, cy - s * 0.1)
            path.lineTo(cx - s * 0.45, cy - s * 0.5)
            path.arcTo(QRectF(cx - s * 0.45, cy - s * 0.95, s * 0.9, s * 0.9), 180, -180)
            path.lineTo(cx + s * 0.45, cy - s * 0.1)
            painter.drawPath(path)
            return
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
        elif badge == "curvature":  # two short arcs leaving a dot (reference 9.2)
            painter.drawArc(QRectF(cx - s * 2.0, cy - s * 0.2, s * 2.0, s * 2.0), 0, 90 * 16)
            painter.drawArc(QRectF(cx, cy - s * 0.2, s * 2.0, s * 2.0), 90 * 16, 90 * 16)
            painter.setBrush(colour)
            painter.drawEllipse(QPointF(cx, cy + s * 0.15), s * 0.3, s * 0.3)
            painter.setBrush(Qt.BrushStyle.NoBrush)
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
        elif badge == "polygon":  # a hexagon outline (departure 20)
            for i in range(7):
                a = math.pi / 6 + i * math.pi / 3
                p = QPointF(cx + s * math.cos(a), cy + s * math.sin(a))
                path.moveTo(p) if i == 0 else path.lineTo(p)
            painter.drawPath(path)
        elif badge == "offset":  # two parallel strokes with a tie between them (chunk 5 item 5, 6.5)
            painter.drawLine(QPointF(cx - s, cy - s * 0.55), QPointF(cx + s, cy - s * 0.55))
            painter.drawLine(QPointF(cx - s, cy + s * 0.55), QPointF(cx + s, cy + s * 0.55))
            painter.drawLine(QPointF(cx, cy - s * 0.55), QPointF(cx, cy + s * 0.55))
        elif badge == "slot":  # a slot outline (departure 21)
            painter.drawRoundedRect(QRectF(cx - s, cy - s * 0.5, 2 * s, s), s * 0.5, s * 0.5)
        elif badge == "pattern":  # a 2 x 2 grid of dots beside the seed (chunk 5 item 7, reference 7)
            painter.setBrush(colour)
            for dx in (-0.55, 0.55):
                for dy in (-0.55, 0.55):
                    painter.drawEllipse(QPointF(cx + s * dx, cy + s * dy), s * 0.3, s * 0.3)
            painter.setBrush(Qt.BrushStyle.NoBrush)
        elif badge == "pattern_circular":  # three dots on a ring about a centre dot, at the centre point (chunk 5 item 7)
            painter.drawEllipse(centre, s * 0.9, s * 0.9)
            painter.setBrush(colour)
            painter.drawEllipse(centre, s * 0.2, s * 0.2)
            for k in range(3):
                a = -math.pi / 2 + k * 2 * math.pi / 3
                painter.drawEllipse(QPointF(cx + s * 0.9 * math.cos(a), cy + s * 0.9 * math.sin(a)), s * 0.28, s * 0.28)
            painter.setBrush(Qt.BrushStyle.NoBrush)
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
