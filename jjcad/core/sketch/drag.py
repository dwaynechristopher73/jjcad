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

from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.solve import build_backend, write_back
from jjcad.solver.backend import SketchSolverBackend

# Item E14c: a drag loads and solves the pieces of what is dragged, nothing else (pieces share no equation, decision
# 104). False keeps the whole sketch on the drag's backend, the form the piece's is proved equal to
# (tests/unit/sketch/test_edits_beside_an_import.py).
DRAG_PIECE = True


class DragSession:
    def __init__(self, sketch: Sketch, item: str, start: tuple[float, float], backend: SketchSolverBackend | None = None) -> None:
        self.sketch = sketch
        self.item = item
        self.start = start
        owner = item.split("#", 1)[0] if "#" in item else item if item in sketch.entities else sketch.entity_of(item)
        self._only = [owner] if DRAG_PIECE and owner in sketch.entities else None
        self.backend = backend or build_backend(sketch, only=self._only)
        self.moves = 0
        self.moved = False
        self.last_status = "ok"
        self.fallbacks = 0
        self.radius_entity: str | None = None
        self.points: dict[str, tuple[float, float]] = {}  # dragged point ref -> its position at the press
        self.held: list[str] = []  # points pinned where they are for the drag (a spline's other fit points)
        entity = sketch.entities.get(item)
        if "#" in item:
            # a spline's handle end (reference 5.8): its pole follows the cursor and every fit point
            # is held, so the curve turns at the end (or at a fit point) and still passes through its fit points
            from jjcad.core.sketch.curve_types import handle_of

            spline_id, name = item.split("#", 1)
            spline = sketch.entities[spline_id]
            handle = handle_of(spline, name)
            if handle is None:
                raise ValueError(f"{spline_id} has no handle {name}")
            self.points[f"{spline_id}.pole{handle[3]}"] = handle[2]
            self.held = [f"{spline_id}.{role}" for role in spline.points()]
        elif entity is None:
            # a point reference: that point alone
            self.points[item] = sketch.point(item)
            owner = sketch.entities.get(sketch.entity_of(item))
            if owner is not None and owner.type == "spline":
                # the solver shares a fit point's move between the poles and the other fit points
                # (they moved up to 1.8 mm, chunk 4 spike B); held, they stay where they are
                # (a fit point joined to the dragged one goes with it: the spline's other end when its two ends are
                # joined to each other, F17; held, it kept the joint where it was)
                groups = sketch.joined_points()
                with_it = {ref for ref, group in groups.items() if item in groups and group == groups[item]}
                self.held = [ref for ref in (f"{owner.id}.{role}" for role in owner.points()) if ref != item and ref not in with_it]
        else:
            spec = spec_of(entity)
            # a spec without a drag rule moves every point of the entity together
            moved = spec.drag(entity) if spec.drag is not None else {spec.ref(entity.id, role): xy for role, xy in entity.points().items()}
            if moved is None:
                self.radius_entity = item  # a circle's edge: radius about the centre
            else:
                self.points.update(moved)  # a point entity alone; a line's or an arc's points together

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
        for ref in self.held:
            self.backend.pin(ref)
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
        for ref in self.held:
            self.backend.pin(ref, False)
        self.last_status = result.status
        if result.status != "ok":
            # the constraints could not be met from here: put the dragged points back and resolve
            for ref, (x, y) in before.items():
                self.backend.set_point(ref, x, y)
            self.backend.solve(probe=False, diagnose=False)
            return False
        changed = any(math.dist(before[ref], self.backend.point(ref)) > 1e-9 for ref in self.points)
        write_back(self.sketch, self.backend)
        if getattr(self.backend, "wound", None):  # an end went on past the other: the drag goes on from the arc written back (item E29 (e))
            self.backend = build_backend(self.sketch, only=self._only)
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
