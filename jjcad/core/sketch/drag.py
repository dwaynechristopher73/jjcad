"""Direct drag of sketch geometry with the live solver (reference 6.9, no Qt).

With no tool running, a left drag on an under-constrained point or curve
moves it and the solver keeps every constraint. One ``DragSession`` lives
from press to release and keeps one solver backend for the whole drag
(building one costs 0.3 ms at 50 lines, 2.7 ms at 400; chunk 2 spike).

What is dragged (U22, section 6.9):

- a point reference (an endpoint, a centre, a point entity): that point
  follows the cursor and the geometry stretches, so a rectangle deforms;
- a line or an arc picked on its body: its points move together by the
  cursor's displacement (the line slides, the arc moves);
- a circle picked on its edge: the radius follows the cursor; picked on
  its centre (a point reference) it moves.

Each move is the hybrid the spike settled on: the dragged points are
pinned at their targets and the system solved without a diagnosis (a drag
adds no constraint, so only the solve status matters per move); when that
fails, the constraints forbid the move, so the points are unpinned, set to
the targets and the system solved plain, which slides them along what the
constraints allow. Fully constrained geometry therefore stays where it is.
A move whose plain solve fails too leaves the geometry where the last
good move put it. The release commits one undoable ``EditSketch`` through
the editor (U11), with the full solve, diagnosis and constrained probe.
"""

from __future__ import annotations

import math
from typing import Any

from jjcad.core.sketch.model import Arc, Circle, Line, Point, Sketch
from jjcad.core.sketch.solve import build_backend, write_back
from jjcad.solver.backend import SketchSolverBackend


class DragSession:
    def __init__(self, sketch: Sketch, item: str, start: tuple[float, float], backend: SketchSolverBackend | None = None) -> None:
        self.sketch = sketch
        self.item = item
        self.start = start
        self.backend = backend or build_backend(sketch)
        self.moves = 0
        self.moved = False
        self.last_status = "ok"
        self.fallbacks = 0
        self.radius_entity: str | None = None
        self.points: dict[str, tuple[float, float]] = {}  # dragged point ref -> its position at the press
        entity = sketch.entities.get(item)
        if entity is None:
            # a point reference: that point alone
            self.points[item] = sketch.point(item)
        elif isinstance(entity, Point):
            self.points[item] = entity.at
        elif isinstance(entity, Circle):
            self.radius_entity = item  # the edge: radius about the centre
        elif isinstance(entity, Line):
            self.points[f"{item}.start"] = entity.start
            self.points[f"{item}.end"] = entity.end
        elif isinstance(entity, Arc):
            self.points[f"{item}.center"] = entity.center
            self.points[f"{item}.start"] = entity.start
            self.points[f"{item}.end"] = entity.end

    @property
    def kind(self) -> str:
        """``point``, ``radius`` or ``translate``."""
        if self.radius_entity is not None:
            return "radius"
        return "point" if len(self.points) == 1 else "translate"

    def move_to(self, cursor: tuple[float, float]) -> bool:
        """Drag to ``cursor`` (sketch coordinates). Returns True when the
        geometry changed on this move."""
        self.moves += 1
        before = {ref: self.backend.point(ref) for ref in self.points}
        if self.radius_entity is not None:
            return self._move_radius(cursor)
        dx, dy = cursor[0] - self.start[0], cursor[1] - self.start[1]
        targets = {ref: (x + dx, y + dy) for ref, (x, y) in self.points.items()}
        for ref, (x, y) in targets.items():
            self.backend.pin(ref)
            self.backend.set_point(ref, x, y)
        result = self.backend.solve(probe=False, diagnose=False)
        for ref in targets:
            self.backend.pin(ref, False)
        if result.status != "ok":
            self.fallbacks += 1
            for ref, (x, y) in targets.items():
                self.backend.set_point(ref, x, y)
            result = self.backend.solve(probe=False, diagnose=False)
        self.last_status = result.status
        if result.status != "ok":
            # the constraints could not be met from here: put the dragged points back and resolve
            for ref, (x, y) in before.items():
                self.backend.set_point(ref, x, y)
            self.backend.solve(probe=False, diagnose=False)
            return False
        changed = any(math.dist(before[ref], self.backend.point(ref)) > 1e-9 for ref in self.points)
        write_back(self.sketch, self.backend)
        self.moved = self.moved or changed
        return changed

    def _move_radius(self, cursor: tuple[float, float]) -> bool:
        entity_id = self.radius_entity
        cx, cy, old = self.backend.circle(entity_id)
        radius = math.dist(cursor, (cx, cy))
        if radius < 1e-6:
            return False
        self.backend.set_radius(entity_id, radius)
        result = self.backend.solve(probe=False, diagnose=False)
        self.last_status = result.status
        if result.status != "ok":
            self.backend.set_radius(entity_id, old)
            self.backend.solve(probe=False, diagnose=False)
            return False
        new = self.backend.circle(entity_id)[2]
        changed = abs(new - old) > 1e-9
        write_back(self.sketch, self.backend)
        self.moved = self.moved or changed
        return changed
