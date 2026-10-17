"""``SketchFeature``: one sketch in the history.

Its ``params`` hold the whole sketch (``core.sketch.model``). ``execute``
solves a working copy (the stored coordinates are the start point, so a
saved sketch converges at once), builds the OCCT edges, profiles and names
on the plane and stores a ``SketchResult`` in ``ctx.sketches`` under the
feature's name. Sketches are not bodies: the Browser lists them under
Sketches and Phase 4's Extrude reads ``Document.sketches``. The stored
params are never changed by regeneration.

A sketch whose plane is a face of a body resolves that face at regen time;
when it is gone the error says so in plain English ("Sketch1 was drawn on
face F:Box1:top, which no longer exists"). A sketch that fails to solve
(conflicting constraints in a saved file) still regenerates from its stored
coordinates, with the report saying what conflicts, so the user can open
the file and fix it; a degenerate solve is reported the same way.
"""

from __future__ import annotations

from jjcad.api import Feature, RegenContext
from jjcad.core.sketch import Sketch, build_result, solve_sketch
from jjcad.core.sketch.profiles import plane_from_params


class SketchFeature(Feature):
    type_name = "Sketch"

    def __init__(self, name: str, params=None) -> None:
        super().__init__(name, params)
        if not self.params:
            self.params = Sketch().to_params()

    def sketch(self) -> Sketch:
        """A working copy of the stored sketch."""
        return Sketch.from_params(self.params)

    def execute(self, ctx: RegenContext) -> None:
        sketch = self.sketch()
        plane = plane_from_params(sketch.plane, ctx.bodies, self.name)
        report = solve_sketch(sketch)
        ctx.sketches[self.name] = build_result(self.name, sketch, plane, report)
