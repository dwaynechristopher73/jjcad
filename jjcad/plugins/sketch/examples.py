"""An example of valid values, with the start it needs, for every command of the sketch plugin (Phase 2.5 item E5f;
``CommandSpec.example``, API 1.31): what the every-command test runs with no window, and what a tool host can show
as a first call. Each start is typed commands run in order on a new design; ``{tmp}`` is a folder of the caller's."""

from __future__ import annotations

from typing import Any


def at(x: float, y: float) -> dict[str, Any]:
    return {"at": [float(x), float(y)]}


def example(start: list, params: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"start": start, "params": params or {}}


SKETCH = [["sketch.create", {"plane": "XY"}]]
LINE = [*SKETCH, ["sketch.line", {"points": [at(0, 0), at(20, 0)]}]]  # L1
TWO_LINES = [*LINE, ["sketch.line", {"points": [at(0, 10), at(20, 15)]}]]  # L2, apart from L1
CROSS = [*LINE, ["sketch.line", {"points": [at(10, -5), at(10, 5)]}]]  # L2 crossing L1 at (10, 0)
JOINED = [*LINE, ["sketch.line", {"points": [{"at": [20.0, 0.0], "joins": "L1.end"}, at(20, 15)]}]]  # L2 from L1's end
RECTANGLE = [*SKETCH, ["sketch.rectangle", {"points": [at(0, 0), at(20, 10)]}]]  # L1 to L4
CIRCLE = [*SKETCH, ["sketch.circle", {"points": [at(0, 0), at(5, 0)]}]]  # C1
TWO_CIRCLES = [*CIRCLE, ["sketch.circle", {"points": [at(1, 1), at(4, 1)]}]]  # C2
LINE_AND_CIRCLE = [*LINE, ["sketch.circle", {"points": [at(10, 10), at(14, 10)]}]]  # C1 above L1
SPLINE = [*SKETCH, ["sketch.spline", {"points": [at(0, 0), at(10, 5), at(20, 0)]}]]  # S1
TEXT = [*SKETCH, ["sketch.text", {"points": [at(0, 0), at(30, 10)], "text": "A", "height": "5"}]]
FINISHED = [*LINE, ["sketch.finish", {}]]
DIMENSIONED = [*LINE, ["sketch.dimension", {"type": "distance", "refs": ["L1.start", "L1.end"]}]]  # d1
OFFSET = [*LINE, ["sketch.offset", {"curve": "L1", "distance": 5}]]

EXAMPLES: dict[str, dict[str, Any]] = {
    # the create tools (item E5b)
    "sketch.line": example(SKETCH, {"points": [at(0, 0), at(20, 0)]}),
    "sketch.rectangle": example(SKETCH, {"points": [at(0, 0), at(20, 10)]}),
    "sketch.rectangle.3point": example(SKETCH, {"points": [at(0, 0), at(20, 0), at(20, 10)]}),
    "sketch.rectangle.center": example(SKETCH, {"points": [at(0, 0), at(10, 5)]}),
    "sketch.circle": example(SKETCH, {"points": [at(0, 0), at(5, 0)]}),
    "sketch.circle.2point": example(SKETCH, {"points": [at(0, 0), at(10, 0)]}),
    "sketch.circle.3point": example(SKETCH, {"points": [at(0, 0), at(10, 0), at(5, 5)]}),
    "sketch.circle.2tangent": example(CROSS, {"lines": ["L1", "L2"], "points": [at(14, 4)]}),
    "sketch.circle.3tangent": example(RECTANGLE, {"lines": ["L1", "L2", "L3"], "points": [at(15, 2), at(19, 5), at(15, 8)]}),
    "sketch.arc": example(SKETCH, {"points": [at(0, 0), at(20, 0), at(10, 5)]}),
    "sketch.arc.center": example(SKETCH, {"points": [at(0, 0), at(10, 0)], "sweep": 90.0}),
    "sketch.arc.tangent": example(LINE, {"points": [{"at": [20.0, 0.0], "joins": "L1.end"}, at(30, 10)]}),
    "sketch.ellipse": example(SKETCH, {"points": [at(0, 0), at(10, 0), at(0, 5)]}),
    "sketch.polygon": example(SKETCH, {"points": [at(0, 0), at(10, 0)], "sides": 6}),
    "sketch.polygon.inscribed": example(SKETCH, {"points": [at(0, 0), at(10, 0)], "sides": 5}),
    "sketch.polygon.edge": example(SKETCH, {"points": [at(0, 0), at(10, 0), at(5, 5)], "sides": 6}),
    "sketch.slot": example(SKETCH, {"points": [at(0, 0), at(20, 0), at(20, 3)]}),
    "sketch.slot.overall": example(SKETCH, {"points": [at(0, 0), at(20, 0), at(20, 3)]}),
    "sketch.slot.center_point": example(SKETCH, {"points": [at(0, 0), at(10, 0), at(10, 3)]}),
    "sketch.slot.3point_arc": example(SKETCH, {"points": [at(0, 0), at(20, 0), at(10, 5), at(10, 7)]}),
    "sketch.slot.center_point_arc": example(SKETCH, {"points": [at(0, 0), at(20, 0), at(0, 20), at(0, 23)], "sweep": 90.0}),
    "sketch.spline": example(SKETCH, {"points": [at(0, 0), at(10, 5), at(20, 0)]}),
    "sketch.point": example(SKETCH, {"points": [at(5, 5)]}),
    "sketch.text": example(SKETCH, {"points": [at(0, 0), at(30, 10)], "text": "A", "height": "5"}),
    # the constraints and dimensions (item E5c)
    "sketch.constraint.coincident": example(TWO_LINES, {"refs": ["L1.end", "L2.end"]}),
    "sketch.constraint.collinear": example(TWO_LINES, {"refs": ["L1", "L2"]}),
    "sketch.constraint.concentric": example(TWO_CIRCLES, {"refs": ["C1", "C2"]}),
    "sketch.constraint.curvature": example([*SPLINE, ["sketch.line", {"points": [{"at": [20.0, 0.0], "joins": "S1.p2"}, at(30, 0)]}]], {"refs": ["S1", "L1"]}),
    "sketch.constraint.equal": example(TWO_LINES, {"refs": ["L1", "L2"]}),
    "sketch.constraint.fix": example(LINE, {"refs": ["L1"]}),
    "sketch.constraint.horizontal_vertical": example(TWO_LINES, {"refs": ["L2"]}),
    "sketch.constraint.midpoint": example(TWO_LINES, {"refs": ["L2.start", "L1"]}),
    "sketch.constraint.parallel": example(TWO_LINES, {"refs": ["L1", "L2"]}),
    "sketch.constraint.perpendicular": example(TWO_LINES, {"refs": ["L1", "L2"]}),
    "sketch.constraint.symmetric": example(
        [*TWO_LINES, ["sketch.line", {"points": [at(10, -10), at(10, 20)], "linetype": "construction"}]], {"refs": ["L1.start", "L2.end", "L3"]}
    ),
    "sketch.constraint.tangent": example(LINE_AND_CIRCLE, {"refs": ["L1", "C1"]}),
    "sketch.constraints.apply": example(TWO_LINES, {"constraints": [{"type": "parallel", "refs": ["L1", "L2"]}]}),
    "sketch.dimension": example(LINE, {"type": "distance", "refs": ["L1.start", "L1.end"]}),
    "sketch.dimension.move": example(DIMENSIONED, {"dimension": "d1", "offset": [0.0, 5.0]}),
    "sketch.dimension.set": example(DIMENSIONED, {"dimension": "d1", "value": "25"}),
    "sketch.toggle_driven": example(DIMENSIONED, {"dimension": "d1"}),
    # the modify tools (item E5d)
    "sketch.trim": example(CROSS, {"picks": [{"curve": "L1", "at": [15.0, 0.0]}]}),
    "sketch.extend": example([*LINE, ["sketch.line", {"points": [at(30, -5), at(30, 5)]}]], {"curve": "L1", "end": "end"}),
    "sketch.break": example(CROSS, {"curves": ["L1"]}),
    "sketch.fillet": example(RECTANGLE, {"first": {"curve": "L1", "at": [18.0, 0.0]}, "second": {"curve": "L2", "at": [20.0, 2.0]}, "radius": 2}),
    "sketch.offset": example(LINE, {"curve": "L1", "distance": 5}),
    "sketch.offset.add_dimension": example([*OFFSET, ["edit.delete", {"items": ["d1"]}]], {"constraint": "K1"}),
    "sketch.mirror": example(TWO_LINES, {"items": ["L1"], "line": "L2"}),
    "sketch.pattern.rectangular": example(CIRCLE, {"items": ["C1"], "direction1": {"quantity": 2, "distance": 20}}),
    "sketch.pattern.circular": example(LINE_AND_CIRCLE, {"items": ["C1"], "center": "L1.start", "quantity": 3}),
    "sketch.scale": example(LINE, {"items": ["L1"], "point": "L1.start", "factor": 2}),
    "sketch.move": example(LINE, {"items": ["L1"], "type": "translate", "dx": 5, "dy": 5}),
    "sketch.toggle_construction": example(LINE, {"items": ["L1"]}),
    "sketch.delete_coincident": example(JOINED, {"point": "L1.end"}),
    "sketch.spline.open_close": example(SPLINE, {"entity": "S1", "closed": True}),
    "sketch.spline.insert_fit_point": example(SPLINE, {"entity": "S1", "at": [5.0, 3.0]}),
    "sketch.spline.curvature_handle": example(SPLINE, {"entity": "S1", "end": 0, "active": True}),
    "sketch.spline.comb": example(SPLINE, {"spline": "S1"}),
    "sketch.text.edit": example(TEXT, {"entity": "T1", "text": "B", "height": "5"}),
    "sketch.text.explode": example(TEXT, {"entity": "T1"}),
    # drags, the palette (item E5e)
    "sketch.drag": example(LINE, {"item": "L1.end", "start": [20.0, 0.0], "path": [[25.0, 5.0]]}),
    "sketch.linetype": example(LINE, {"linetype": "construction", "entities": ["L1"]}),
    "sketch.option": example(SKETCH, {"option": "grid", "value": False}),
    # the sketch itself (item E5a)
    "sketch.create": example([], {"plane": "XY"}),
    "sketch.edit": example(FINISHED, {"sketch": "Sketch1"}),
    "sketch.finish": example(LINE),
    "sketch.show_dimensions": example(FINISHED, {"sketch": "Sketch1", "shown": False}),
    "sketch.look_at": example(SKETCH),
    "sketch.count_freedoms": example(SKETCH),
    # Insert and Export (item E5f): a file written by an export first, read by the insert
    "sketch.export_dxf": example(FINISHED, {"sketch": "Sketch1", "path": "{tmp}/example.dxf"}),
    "sketch.export_svg": example(FINISHED, {"sketch": "Sketch1", "path": "{tmp}/example.svg"}),
    "sketch.insert_dxf": example(
        [*FINISHED, ["sketch.export_dxf", {"sketch": "Sketch1", "path": "{tmp}/example.dxf"}]], {"file": "{tmp}/example.dxf", "plane": "XZ"}
    ),
    "sketch.insert_svg": example(
        [*FINISHED, ["sketch.export_svg", {"sketch": "Sketch1", "path": "{tmp}/example.svg"}]], {"file": "{tmp}/example.svg", "plane": "YZ"}
    ),
}
# the window's own controls (kind ui): a dialog's shell, a key inside a running tool, a switch; with no window each is
# refused in words, from a sketch being edited
for _name in (
    "accept", "cancel_tool", "ok_tool", "dimension.center_tangent", "dimension.diametral", "dimension.driven", "dimension.lock_aligned",
    "dimension.lock_horizontal", "dimension.lock_vertical", "dimension.radius_diameter", "mirror.dialog", "move.dialog", "offset.dialog",
    "pattern.circular.dialog", "pattern.rectangular.dialog", "scale.dialog", "text.dialog", "spline.comb_setup",
):  # fmt: skip
    EXAMPLES[f"sketch.{_name}"] = example(SKETCH)
EXAMPLES["parameters.change"] = example([])
EXAMPLES["view.sketch_palette"] = example(SKETCH)
