"""What Insert DXF and Insert SVG show on the canvas before OK (chunk 6b item F22, decision 283, Confirm row U108).

Two things both dialogs share. ``Display`` holds the shown curves and gives the painter its preview items drawn as
fine as the curves OK inserts: each curve's own polyline (a circle of 32 sides) is kept for a far view, and a curve
large on the canvas is drawn in as many pieces as the screen's scale asks for (``core.sketch.curve_types.fine_steps``),
sampled once per size and kept, never on every frame; a curve off the canvas keeps its own polyline. A curve is a
``smooth`` item, drawn through its points' own places and not the pixel grid's: rounded to whole pixels, a circle 50
pixels across showed some sixteen sides. ``ViewFit`` fits the view to the drawing shown: when it first shows, again when
another file is chosen and again when a setting makes it another size (Units, Scale: item F26, decision 292); it puts
the view back where it was before the first fit when the dialog is cancelled; OK fits the design as it always did. Autodesk's page is silent on the
view ("The DXF displays in the canvas", SLD-INS-DXF), so both are U108's.
"""

from __future__ import annotations

import math
from typing import Any

from jjcad.core.sketch.curve_types import fine_polyline, fine_steps
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.model import Entity, SketchError

Point = tuple[float, float]
MARGIN_PIXELS = 64.0  # a curve this far off the canvas is still drawn fine, so a pan shows no many-sided stretch first


class Display:
    """The curves a dialog shows before OK, and their preview items at the screen's scale."""

    def __init__(self) -> None:
        self.shown: list[tuple[Entity, list[Point]]] = []  # each curve with its own polyline
        self.points: list[Point] = []  # the sketch points among them
        self._fine: dict[tuple[int, int], list[Point]] = {}
        self._last: tuple[tuple, list[tuple]] | None = None  # the items of the view last asked for

    def set(self, entities: list[Entity]) -> None:
        """The curves to show, each sampled once here; a curve the sketch cannot hold or draw is left out (OK's
        refusal names it)."""
        self.shown, self.points, self._fine, self._last = [], [], {}, None
        for entity in entities:
            if entity.type == "point":
                self.points.append(entity.at)  # type: ignore[attr-defined]
                continue
            try:
                self.shown.append((entity, spec_of(entity).sample(entity)))
            except (SketchError, KeyError, ValueError):
                continue

    def box(self) -> tuple[float, float, float, float] | None:
        """The bounding box ``(x0, y0, x1, y1)`` of what is shown, sketch millimetres; None with nothing shown."""
        points = [p for _entity, polyline in self.shown for p in polyline] + self.points
        if not points:
            return None
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        return (min(xs), min(ys), max(xs), max(ys))

    def items(self, project: Any, size: tuple[float, float]) -> list[tuple]:
        """The painter's preview items: a ``smooth`` polyline per curve, a ``polyline`` per line (on the pixel grid,
        as every sketch line is) and a ``point`` per sketch point. ``project`` maps sketch millimetres to canvas
        pixels, ``size`` is the canvas's width and height. The scale is the larger of the plane's two axes' on the
        canvas: in an orbited view one axis is foreshortened, and a curve counted by it alone would be drawn in too
        few pieces."""
        origin, along, up = project(0.0, 0.0), project(100.0, 0.0), project(0.0, 100.0)
        view = (origin, along, up, size)
        if self._last is not None and self._last[0] == view:
            return self._last[1]  # the same view as last asked: the painter asks two or three times a frame
        pixels_per_mm = max(math.dist(origin, along), math.dist(origin, up)) / 100.0
        out: list[tuple] = [("point", at) for at in self.points]
        for index, (entity, coarse) in enumerate(self.shown):
            steps = fine_steps(entity, pixels_per_mm, coarse)
            if steps == 0:
                out.append(("polyline", coarse))
                continue
            if steps <= len(coarse) - 1 or not self._on_canvas(coarse, project, pixels_per_mm, size):
                out.append(("smooth", coarse))
                continue
            steps = 1 << math.ceil(math.log2(steps))  # one sampling per doubling of the scale, kept
            fine = self._fine.get((index, steps))
            if fine is None:
                fine = self._fine[(index, steps)] = fine_polyline(entity, steps)
            out.append(("smooth", fine))
        self._last = (view, out)
        return out

    @staticmethod
    def _on_canvas(coarse: list[Point], project: Any, pixels_per_mm: float, size: tuple[float, float]) -> bool:
        xs, ys = [p[0] for p in coarse], [p[1] for p in coarse]
        cx, cy = project((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
        reach = math.hypot(max(xs) - min(xs), max(ys) - min(ys)) / 2 * pixels_per_mm + MARGIN_PIXELS
        return -reach <= cx <= size[0] + reach and -reach <= cy <= size[1] + reach


class ViewFit:
    """The view fitted to the drawing a dialog shows, and put back on Cancel."""

    def __init__(self, session: Any) -> None:
        self.session = session
        self.before: Any = None  # the view as it was before the first fit
        self.design: Any = None  # the design that view was of: the view is never put back over another one
        self.fitted = False  # a fit was made: without one there is nothing to put back
        self.pending = False  # a file was chosen, or a setting made the drawing another size, and it has not been fitted yet

    def _scene(self) -> Any:
        view = getattr(self.session, "view", None)
        return getattr(view, "scene", None)

    def remember(self) -> None:
        """Keep the view as it is now, before a sketch is entered for the display (Look At turns it) and before the
        first fit; once per dialog."""
        scene = self._scene()
        if self.before is None and scene is not None:
            self.before = scene.save_camera()
            self.design = getattr(self.session, "document", None)

    def file_chosen(self) -> None:
        self.pending = True

    def size_changed(self) -> None:
        """A setting made the shown drawing another size (Insert DXF's Units, Insert SVG's Scale): the view is fitted
        to the drawing again when it next shows, so the whole of it stays in sight (decision 292, F26). The view Cancel
        puts back is still the one from before the first fit."""
        self.pending = True

    def shown(self, plane: Any, box: tuple[float, float, float, float] | None) -> None:
        """The drawing shows on ``plane`` with this box: fit the view to it if its file was just chosen or a setting
        just made it another size (``size_changed``). A distance, a layer's tick, an angle or a flip afterwards leaves
        the view alone."""
        if not self.pending or box is None:
            return
        self.remember()
        self.pending = False  # tried once for this file or size: a drawing that frames nothing (one point) is not fitted at the next distance either
        x0, y0, x1, y1 = box
        fit = getattr(self.session.view, "fit_points", None)
        if callable(fit) and fit([plane.to_3d(x, y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]):
            self.fitted = True

    def put_back(self) -> None:
        """Cancel: the view back where it was before the drawing showed. Only a view this dialog fitted is put
        back (with no fit made, a zoom of the user's own stays), and only over the design it was taken on: after File
        > New or Open with the dialog still up, the new design keeps the view it was given (F22's review)."""
        scene, before, fitted, design = self._scene(), self.before, self.fitted, self.design
        self.before, self.design, self.fitted, self.pending = None, None, False, False
        if scene is not None and before is not None and fitted and getattr(self.session, "document", None) is design:
            scene.restore_camera(before)

    def keep(self) -> None:
        """OK: the view is not put back; the design is fitted as it always was."""
        self.before, self.design, self.fitted, self.pending = None, None, False, False
