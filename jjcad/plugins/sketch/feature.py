"""``SketchFeature``: the one history feature that holds a whole sketch in
its params (plan 2.1), registered through the public API like every
other feature.

``execute`` solves the stored sketch (its coordinates are the start point,
so a saved, solved sketch converges at once), builds the OCCT edges and
closed profiles on the plane and stores a ``SketchResult`` in
``ctx.sketches``. A sketch is not a body.

A sketch whose constraints cannot be solved is still a valid feature: the
result carries the unsolved coordinates, with the report saying what
conflicts, so the user can open the sketch and fix it (reference 9.3).

Its dimensions are the document's model parameters (``d1``, ``d2``...,
reference 10.5): ``model_parameters`` hands them to the document and
``set_model_parameter`` takes an evaluated value, a new expression or a
comment back (copy-on-write, so an undo record that shares the old params
is never changed under it).
"""

from __future__ import annotations

from jjcad.core.document import Feature, RegenContext
from jjcad.core.parameters import ModelParameter
from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.profiles import build_result, plane_from_params
from jjcad.core.sketch.solve import solve_sketch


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

    # -- model parameters (reference 10.5) --------------------------------------------------
    def model_parameters(self) -> list[ModelParameter]:
        out = []
        for d in self.params.get("dimensions", []):
            value = float(d["value"])
            out.append(ModelParameter(
                d["id"], str(d.get("expr") or repr(value)), value, "deg" if d["type"] == "angle" else "mm",
                bool(d.get("driven", False)), self.name, str(d.get("comment", "")),
            ))
        return out

    def set_model_parameter(self, name: str, *, value: float | None = None, expr: str | None = None, comment: str | None = None) -> None:
        dimensions = [dict(d) for d in self.params.get("dimensions", [])]
        for d in dimensions:
            if d["id"] == name:
                if value is not None:
                    d["value"] = float(value)
                if expr is not None:
                    d["expr"] = str(expr)
                if comment is not None:
                    d["comment"] = str(comment)
                self.params = {**self.params, "dimensions": dimensions}
                return
        raise KeyError(name)

