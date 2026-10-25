"""Sketch half of the public API (API 1.6 to 1.10): the sketch model, entity
specs, constraint specs, dimension specs and their layout, picking, solver
report, plane and result types, the ``SketchEditor`` and the create tools'
value boxes (``ToolValueBoxes``), the snap finders' types (``Snap``,
``SnapQuery``, ``SnapContext``) and, since 1.10 (Phase 2 chunk 5), the modify
operations' modules (``geometry2d``, ``modify``, ``offset``, ``mirror``,
``pattern``, ``scale``, ``relocate``, ``move``) with ``MoveSpec``,
``MoveResult`` and ``MOVE_TYPES``, so a plugin's sketch tool works on the
same objects the built-in tools do. No Qt."""

from jjcad.core.sketch import (  # the modify operations' modules (API 1.10, Phase 2 chunk 5): no Qt in any of them
    LINETYPES,
    Arc,
    Circle,
    Constraint,
    Dimension,
    Entity,
    Line,
    Point,
    Sketch,
    SketchError,
    SketchPlane,
    SketchResult,
    SolveReport,
    build_result,
    geometry2d,
    mirror,
    modify,
    move,
    offset,
    origin_plane,
    pattern,
    relocate,
    scale,
    solve_sketch,
)
from jjcad.core.sketch.constraints import ConstraintSpec, kind_of
from jjcad.core.sketch.dimension_display import DimensionLayout, DimensionSpec, label_text, layout_dimension, offset_for_text, text_position
from jjcad.core.sketch.dimensions import check_value, measure
from jjcad.core.sketch.editor import EditSketch, SketchEditor
from jjcad.core.sketch.model import ORIGIN  # the sketch origin's point reference (session 4g fix 6)
from jjcad.core.sketch.move import MOVE_TYPES, MoveResult, MoveSpec  # what Move/Copy takes and returns (API 1.10)
from jjcad.core.sketch.entity_types import BUILTIN as BUILTIN_ENTITIES
from jjcad.core.sketch.entity_types import EntitySpec, arc_polyline, entity_spec
from jjcad.core.sketch.hittest import box_select, hit_test, pick, pick_kinds, snap_point
from jjcad.core.sketch.snaps import Snap, SnapContext, SnapQuery, build_context, find_all, snap_constraints
from jjcad.core.sketch.snaps import find as find_snap
from jjcad.core.sketch.value_boxes import ToolValueBoxes, ValueField

__all__ = [
    "LINETYPES", "Arc", "Circle", "Constraint", "ConstraintSpec", "box_select", "kind_of", "pick", "pick_kinds", "Dimension", "EditSketch", "Entity", "Line", "Point", "Sketch",
    "SketchEditor", "SketchError", "SketchPlane", "SketchResult", "SolveReport", "build_result", "hit_test",
    "ORIGIN", "origin_plane", "snap_point", "solve_sketch",
    "DimensionLayout", "DimensionSpec", "check_value", "label_text", "layout_dimension", "measure", "offset_for_text", "text_position",
    "ToolValueBoxes", "ValueField",
    "BUILTIN_ENTITIES", "EntitySpec", "arc_polyline", "entity_spec",
    "Snap", "SnapContext", "SnapQuery", "build_context", "find_all", "find_snap", "snap_constraints",
    "MOVE_TYPES", "MoveResult", "MoveSpec", "geometry2d", "mirror", "modify", "move", "offset", "pattern", "relocate", "scale",
]
