"""Sketch entity types through API 1.9 ``register_sketch_entity`` (Phase 2
chunk 4 item 2).

Plan 2.5 promised the entity registry in API 1.7; chunk 2 never built it.
Every core module that switched on point, line, arc and circle now looks
the type up: the model, the solver mapping, hit testing and box selection,
dragging, messages and the sketch's OCCT edges. These tests register a toy
entity from a test plugin, as a third party would, and use it through each
of them.
"""

from __future__ import annotations

import math

import pytest

from jjcad.api import Plugin, PluginContext
from jjcad.api.sketch import BUILTIN_ENTITIES, EntitySpec, Sketch, SketchError, entity_spec
from jjcad.core.registry import Registry
from jjcad.core.registry import registry as global_registry
from jjcad.core.sketch.describe import Namer
from jjcad.core.sketch.drag import DragSession
from jjcad.core.sketch.hittest import box_select, pick
from jjcad.core.sketch.model import Entity
from jjcad.core.sketch.solve import solve_sketch


class Zigzag(Entity):
    """Three points joined by two segments: a toy curve type an add-on might draw."""

    def __init__(self, id: str, linetype: str = "normal", pts=((0.0, 0.0), (10.0, 10.0), (20.0, 0.0))) -> None:
        super().__init__(id, linetype, "zigzag")
        self.pts = [tuple(map(float, p)) for p in pts]

    def points(self):
        return {f"p{i}": p for i, p in enumerate(self.pts)}

    def set_point(self, role, x, y):
        self.pts[int(role[1:])] = (float(x), float(y))

    def to_dict(self):
        return {**super().to_dict(), "pts": [list(p) for p in self.pts]}


def _zigzag_edge(entity, plane):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge

    return BRepBuilderAPI_MakeEdge(plane.pnt(*entity.pts[0]), plane.pnt(*entity.pts[2])).Edge()


def _add(backend, e):
    for role, (x, y) in e.points().items():
        backend.add_point(f"{e.id}.{role}", x, y)


def _read(backend, e):
    for role in e.points():
        e.set_point(role, *backend.point(f"{e.id}.{role}"))


ZIGZAG = EntitySpec(
    "zigzag", "Z", Zigzag, ("p0", "p1", "p2"), 6,
    from_dict=lambda d: Zigzag(d["id"], d.get("linetype", "normal"), d["pts"]),
    add_to_solver=_add, read_from_solver=_read, sample=lambda e: list(e.pts), make_edge=_zigzag_edge,
    noun="zigzag", end_roles=("p0", "p2"), role_names={"p1": "corner"},
)


class ZigzagPlugin(Plugin):
    name = "zigzag"

    def activate(self, ctx: PluginContext) -> None:
        ctx.register_sketch_entity("zigzag", ZIGZAG)


@pytest.fixture
def zigzag_registered():
    ctx = PluginContext(global_registry, "zigzag")
    ZigzagPlugin().activate(ctx)
    yield
    global_registry.unregister_owner("zigzag")


def project(x, y):
    return (10.0 * x, -10.0 * y)  # 10 px per mm, y up


def sketch_with_zigzag() -> Sketch:
    sketch = Sketch()
    z = Zigzag(sketch.new_id("zigzag"))
    sketch._add(z)
    sketch.add_line((20.0, 0.0), (40.0, 0.0))
    return sketch


def test_the_built_in_types_are_registered_by_the_sketch_plugin_through_api_1_9():
    from jjcad.core.plugins import PluginManager

    reg = Registry()
    manager = PluginManager(reg)
    manager.load("jjcad.plugins.sketch", "builtin")
    assert {s.type for s in reg.sketch_entities()} == set(BUILTIN_ENTITIES) >= {"point", "line", "arc", "circle"}
    assert all(s.owner == "sketch" and s.spec is BUILTIN_ENTITIES[s.type] for s in reg.sketch_entities())
    manager.unload_all()
    assert reg.sketch_entities() == []


def test_without_any_plugin_the_built_ins_still_load_and_an_unknown_type_is_refused_in_plain_english():
    assert not global_registry.has_sketch_entity("line")  # nothing loaded in this test
    assert entity_spec("arc") is BUILTIN_ENTITIES["arc"]
    with pytest.raises(SketchError, match=r"The sketch entity type 'zigzag' is not known \(the add-on that draws it is not loaded\)"):
        entity_spec("zigzag")
    with pytest.raises(SketchError, match="Z1 has the type 'zigzag', which is not known"):
        Sketch.from_params({"entities": [{"id": "Z1", "type": "zigzag", "pts": [[0, 0], [1, 1], [2, 0]]}]})


def test_a_spec_must_carry_the_type_it_is_registered_under():
    with pytest.raises(ValueError, match="registered with a spec for 'zigzag'"):
        PluginContext(Registry(), "addon").register_sketch_entity("spiral", ZIGZAG)


def test_an_add_on_entity_is_saved_loaded_counted_and_numbered(zigzag_registered):
    sketch = sketch_with_zigzag()
    assert list(sketch.entities) == ["Z1", "L1"]
    again = Sketch.from_params(sketch.to_params())
    assert again.to_params() == sketch.to_params() and isinstance(again.entities["Z1"], Zigzag)
    assert sketch.unconstrained_dof() == 6 + 4
    assert sketch.free_endpoints() == ["Z1.p0", "Z1.p2", "L1.start", "L1.end"]  # the corner is no end
    assert sketch.point("Z1.p1") == (10.0, 10.0) and sketch.is_point_ref("Z1.p2")


def test_an_add_on_entity_is_picked_boxed_and_described(zigzag_registered):
    sketch = sketch_with_zigzag()
    assert pick(sketch, project(15.0, 5.0), project) == "Z1"  # on the second segment, between points
    assert pick(sketch, project(10.0, 10.0), project) == "Z1.p1"  # points before curves (U23)
    assert box_select(sketch, (project(4, 12)[0], project(4, 12)[1], project(16, 8)[0], project(16, 8)[1]), project, crossing=True) == ["Z1"]
    assert box_select(sketch, (project(-1, 11)[0], project(-1, 11)[1], project(21, -1)[0], project(21, -1)[1]), project, crossing=False) == ["Z1"]
    namer = Namer(sketch, ["Z1"])
    assert namer.entity("Z1") == "this zigzag" and namer.ref("Z1.p1") == "this zigzag's corner" and namer.ref("Z1.p0") == "this zigzag's p0"


def test_an_add_on_entity_is_solved_and_dragged(zigzag_registered):
    sketch = sketch_with_zigzag()
    sketch.entities["L1"].start = (21.0, 0.5)  # apart from the zigzag's end
    sketch.add_constraint("coincident", ["Z1.p2", "L1.start"])
    report = solve_sketch(sketch)
    assert report.status == "ok" and report.dof == 6 + 4 - 2
    assert math.dist(sketch.point("Z1.p2"), sketch.point("L1.start")) < 1e-9
    drag = DragSession(sketch, "Z1", (10.0, 10.0))
    assert drag.kind == "translate" and set(drag.points) == {"Z1.p0", "Z1.p1", "Z1.p2"}
    before = sketch.point("Z1.p0")
    assert drag.move_to((10.0, 15.0))
    assert sketch.point("Z1.p0") == pytest.approx((before[0], before[1] + 5.0), abs=1e-6)


def test_an_add_on_entity_becomes_an_edge_with_named_ends(zigzag_registered):
    from jjcad.core.sketch.profiles import build_result, origin_plane

    sketch = sketch_with_zigzag()
    result = build_result("Sketch1", sketch, origin_plane("XY"), solve_sketch(sketch))
    assert "E:Sketch1:Z1" in result.names and "V:Sketch1:Z1.p0" in result.names and "V:Sketch1:Z1.p2" in result.names


def test_removing_the_add_on_removes_its_type(zigzag_registered):
    assert entity_spec("zigzag") is ZIGZAG
    global_registry.unregister_owner("zigzag")
    with pytest.raises(SketchError):
        entity_spec("zigzag")


@pytest.mark.parametrize("kind", ["line", "arc", "circle"])
def test_each_built_in_curve_passes_through_its_own_polyline(kind):
    """The ``Geom2d`` curve item 4's region split will intersect, against the
    polyline picking uses: every sample lies on the curve."""
    from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
    from OCP.gp import gp_Pnt2d

    sketch = Sketch()
    entity = {"line": lambda: sketch.add_line((1, 2), (30, 12)), "arc": lambda: sketch.add_arc((5, 5), 12, 0.3, 2.4), "circle": lambda: sketch.add_circle((-4, 3), 9)}[kind]()
    spec = entity_spec(kind)
    curve = spec.curve2d(entity)
    worst = max(Geom2dAPI_ProjectPointOnCurve(gp_Pnt2d(x, y), curve).LowerDistance() for x, y in spec.sample(entity))
    assert worst < 1e-9
