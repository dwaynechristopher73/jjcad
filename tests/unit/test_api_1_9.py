"""Plugin API 1.9 (Phase 2 chunk 4): ``register_sketch_entity`` and
``EntitySpec.pieces``, ``register_snap``, ``register_tool_subtype`` and the
count field, ``register_command_alias``, ``SketchTool.typed_point`` and
``prompt``, ``ConstraintSpec.explain``, the text and B-spline sketch API,
and session 4's model parameter renames (``Feature.set_model_parameter(...,
new_name=)``, ``ModelParameter.id`` and ``dimension_id``,
``Document.dimension_ids()``, ``RenameParameter`` on a sketch dimension).
Headless, as a plugin uses them: registered through ``PluginContext``,
with the built-in sketch plugin loaded where the app has it."""

from __future__ import annotations

import types
from dataclasses import replace

import pytest

from jjcad.api import API_VERSION, Plugin, PluginContext
from jjcad.api.sketch import (
    ConstraintSpec,
    Entity,
    EntitySpec,
    Sketch,
    SketchError,
    Snap,
    SnapQuery,
    ToolValueBoxes,
    ValueField,
    box_select,
    build_context,
    entity_spec,
    find_snap,
    pick,
)
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import Registry
from jjcad.core.registry import registry as global_registry
from jjcad.core.sketch.regions import regions


@pytest.fixture
def app_registry():
    """The global registry with the sketch plugin loaded, as in the app (its finders, entity types and tools)."""
    global_registry.clear()
    manager = PluginManager(global_registry)
    manager.load("jjcad.plugins.sketch", "builtin")
    yield global_registry
    manager.unload_all()
    global_registry.clear()


def _plugin(name: str, register):
    module = types.ModuleType(f"plugin_{name}")

    class P(Plugin):
        def activate(self, ctx):
            register(ctx)

    P.name = name
    module.PLUGIN = P()
    return module


def _click(tool, point) -> None:
    """A headless click at a sketch point (no view: the tools project millimetres as pixels one to one)."""
    from PySide6.QtCore import QPointF, Qt

    from jjcad.ui.viewer.interaction import InteractionEvent

    pos = QPointF(*point)
    for call, button in ((tool.move, Qt.MouseButton.NoButton), (tool.press, Qt.MouseButton.LeftButton), (tool.release, Qt.MouseButton.LeftButton)):
        call(InteractionEvent(pos, pos, button, Qt.KeyboardModifier.NoModifier, point))


def _running(tool_class, sketch: Sketch, registry=None):
    from tests.unit.sketch.test_dimension_tool import make

    editor, session = make(sketch, registry)  # a create tool runs its command on a real session (item E5b)
    tool = tool_class(session, editor)
    editor.set_tool(tool, tool.tool_id)
    return editor, tool


def test_api_version_is_at_least_1_9():
    major, minor, _patch = (int(p) for p in API_VERSION.split("."))
    assert (major, minor) >= (1, 9)


# -- register_sketch_entity and EntitySpec.pieces --------------------------------------------------


def test_an_add_on_entity_is_picked_boxed_and_described_and_refused_in_plain_english_once_unloaded():
    from jjcad.core.sketch.describe import Namer
    from tests.unit.sketch.test_entity_types import ZIGZAG, Zigzag, project

    manager = PluginManager(global_registry)
    manager.load_module(_plugin("zigzags", lambda ctx: ctx.register_sketch_entity("zigzag", ZIGZAG)))
    try:
        assert entity_spec("zigzag") is ZIGZAG and global_registry.sketch_entity("zigzag").owner == "zigzags"
        sketch = Sketch()
        sketch._add(Zigzag(sketch.new_id("zigzag")))
        assert pick(sketch, project(15.0, 5.0), project) == "Z1"
        corners = (*project(-1, 11), *project(21, -1))
        assert box_select(sketch, corners, project, crossing=False) == ["Z1"]
        assert Namer(sketch, ["Z1"]).ref("Z1.p1") == "this zigzag's corner"
        saved = sketch.to_params()
    finally:
        manager.unload_all()
    with pytest.raises(SketchError, match=r"The sketch entity type 'zigzag' is not known \(the add-on that draws it is not loaded\)"):
        entity_spec("zigzag")
    with pytest.raises(SketchError, match="Z1 has the type 'zigzag', which is not known"):
        Sketch.from_params(saved)


class Tile(Entity):
    """A square from its corner: a toy entity whose region pieces are its four sides."""

    def __init__(self, id: str, linetype: str = "normal", corner=(0.0, 0.0), size: float = 10.0) -> None:
        super().__init__(id, linetype, "tile")
        self.corner = (float(corner[0]), float(corner[1]))
        self.size = float(size)

    def points(self):
        return {"corner": self.corner}

    def set_point(self, role, x, y):
        self.corner = (float(x), float(y))

    def to_dict(self):
        return {**super().to_dict(), "corner": list(self.corner), "size": self.size}

    def square(self) -> list[tuple[float, float]]:
        x, y, s = *self.corner, self.size
        return [(x, y), (x + s, y), (x + s, y + s), (x, y + s)]


def _segment(a, b):
    from OCP.GCE2d import GCE2d_MakeSegment
    from OCP.gp import gp_Pnt2d

    return GCE2d_MakeSegment(gp_Pnt2d(*a), gp_Pnt2d(*b)).Value()


TILE = EntitySpec(
    "tile", "TL", Tile, ("corner",), 2,
    from_dict=lambda d: Tile(d["id"], d.get("linetype", "normal"), d["corner"], d["size"]),
    add_to_solver=lambda backend, e: backend.add_point(f"{e.id}.corner", *e.corner),
    read_from_solver=lambda backend, e: e.set_point("corner", *backend.point(f"{e.id}.corner")),
    sample=lambda e: [*e.square(), e.square()[0]], make_edge=lambda e, plane: None,
    curve2d=lambda e: _segment(e.square()[0], e.square()[2]),  # its diagonal: what the region split cuts without pieces
    pieces=lambda e: [_segment(a, b) for a, b in zip(e.square(), e.square()[1:] + e.square()[:1])],
    noun="tile",
)


@pytest.mark.parametrize("with_pieces", [True, False])
def test_entity_spec_pieces_are_what_the_region_split_cuts(with_pieces):
    ctx = PluginContext(global_registry, "tiles")
    ctx.register_sketch_entity("tile", TILE if with_pieces else replace(TILE, pieces=None))
    try:
        sketch = Sketch()
        for a, b in (((0, 0), (100, 0)), ((100, 0), (100, 50)), ((100, 50), (0, 50)), ((0, 50), (0, 0))):
            sketch.add_line(a, b)
        sketch._add(Tile(sketch.new_id("tile"), corner=(40.0, 20.0)))
        found = regions(sketch)
        # its four sides: the plate with a square hole and the square; its diagonal alone splits nothing
        assert len(found) == (2 if with_pieces else 1)
    finally:
        global_registry.unregister_owner("tiles")


# -- register_snap ---------------------------------------------------------------------------------------


def test_register_snap_replaces_a_built_in_finder_while_loaded_and_refuses_an_unknown_group(app_registry):
    asked = []

    def mine(context, query):
        asked.append(query.point)
        return Snap("endpoint", (0.0, 0.0), ref="mine", pixels=0.0)

    sketch = Sketch()
    sketch.add_line((3, 0), (40, 0))
    near = SnapQuery((3.2, 0.1), 0.5)
    PluginContext(app_registry, "mine").register_snap("endpoint", mine, "object", 10)
    assert find_snap(build_context(sketch), near).ref == "mine" and asked == [(3.2, 0.1)]
    app_registry.unregister_owner("mine")
    assert find_snap(build_context(sketch), near).ref == "L1.start"  # the built-in again
    with pytest.raises(ValueError, match="A snap group is one of object, tracking, grid, not 'magnet'"):
        PluginContext(app_registry, "mine").register_snap("magnet_snap", mine, "magnet")


# -- register_tool_subtype and the count field -------------------------------------------------------


def test_register_tool_subtype_and_the_count_field():
    reg = Registry()
    manager = PluginManager(reg)
    manager.load("jjcad.plugins.sketch", "builtin")
    try:
        built_in = [s.tool_id for s in reg.tool_subtypes("polygon")]
        assert built_in and all(reg.subtype_group(t) == "polygon" for t in built_in)
        PluginContext(reg, "stars").register_tool_subtype("polygon", "polygon.star", "Star Polygon", order=-1)
        assert [s.tool_id for s in reg.tool_subtypes("polygon")] == ["polygon.star", *built_in] and reg.subtype_group("polygon.star") == "polygon"  # by order, not by ID
        with pytest.raises(ValueError, match="A tool sub-type needs a group and a tool ID"):
            PluginContext(reg, "stars").register_tool_subtype("", "polygon.star", "Star Polygon")
        reg.unregister_owner("stars")
        assert [s.tool_id for s in reg.tool_subtypes("polygon")] == built_in
    finally:
        manager.unload_all()
    boxes = ToolValueBoxes((ValueField("radius", "Radius", "mm", "radius"), ValueField("sides", "Sides", "count", "")))
    boxes.show((0.0, 0.0))
    boxes.set_live("radius", 20.0)
    boxes.set_live("sides", 6.0)
    assert boxes.text("sides") == "6"
    boxes.set_typed("sides", "8")
    boxes.set_typed("radius", "25")
    assert boxes.constrained("sides") == 8.0 and boxes.dimensioned() == [("radius", "25")]  # a count is never a dimension
    for bad in ("2", "65", "6.5", "six"):
        boxes.set_typed("sides", bad)
        assert boxes.constrained("sides") is None
        with pytest.raises(ValueError, match="Sides takes a whole number from 3 to 64"):
            boxes.typed_value("sides")


# -- register_command_alias ------------------------------------------------------------------------------


def test_register_command_alias_in_any_case_and_an_unknown_aliass_plain_message():
    from jjcad.core.command_line import CommandLineError, Typed, parse

    reg = Registry()
    ctx = PluginContext(reg, "zigzags")
    ctx.register_command("zigzag.draw", "Zigzag", lambda session: None)
    ctx.register_command_alias("zz", "zigzag.draw")
    aliases, labels = reg.command_aliases(), {"zigzag.draw": "Zigzag"}
    assert aliases == {"ZZ": "zigzag.draw"}
    for typed in ("zz", "ZZ", "Zz", " zZ "):
        assert parse(typed, aliases, labels=labels) == Typed("command", command_id="zigzag.draw", alias="ZZ")
    with pytest.raises(CommandLineError, match=r"^There is no command 'XYZ'\. Commands: ZZ \(Zigzag\)$"):
        parse("XYZ", aliases, labels=labels)
    with pytest.raises(ValueError, match="Command alias 'ZZ' already registered by 'zigzags'"):
        PluginContext(reg, "rival").register_command_alias("Zz", "rival.draw")
    with pytest.raises(ValueError, match="A command alias is a word such as L or REC, not '1x'"):
        ctx.register_command_alias("1x", "zigzag.draw")
    reg.unregister_owner("zigzags")
    assert reg.command_aliases() == {}


# -- SketchTool.typed_point and prompt -----------------------------------------------------------------


def test_typed_point_joins_only_an_exactly_hit_point_and_asks_a_plugins_endpoint_finder(app_registry):
    from jjcad.plugins.sketch.tools import EXACT_MM, LineTool

    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))
    editor, tool = _running(LineTool, sketch, app_registry)
    assert tool.prompt() == "Line: click, or type a point as x,y  @dx,dy  @r<angle; Enter ends, Esc cancels"
    tool.typed_point((40.0, 0.0))  # L1's end, exactly: joined as a click on its endpoint snap
    tool.typed_point((40.0, 30.0))  # straight up: no Vertical
    tool.typed_point((20.0, 10 * EXACT_MM))  # just off L1's middle: no midpoint, no on-curve point
    kinds = sorted((c.type, tuple(c.refs), c.badge) for c in editor.sketch.constraints.values())
    assert kinds == [("coincident", ("L1.end", "L2.start"), False), ("coincident", ("L2.end", "L3.start"), False)]
    assert not editor.sketch.dimensions and tool.last_point == (20.0, 10 * EXACT_MM)
    asked = []

    def nothing(context, query):  # an add-on's point finder that finds nothing
        asked.append(query.point)
        return None

    PluginContext(app_registry, "nopoints").register_snap("endpoint", nothing, "object", 10)
    editor, tool = _running(LineTool, editor.sketch, app_registry)
    tool.typed_point((0.0, 0.0))  # L1's start, exactly: the add-on's finder is the one asked, and it finds nothing
    tool.typed_point((0.0, -20.0))
    assert (0.0, 0.0) in asked and not any("L1.start" in c.refs for c in editor.sketch.constraints.values())
    app_registry.unregister_owner("nopoints")
    editor, tool = _running(LineTool, editor.sketch, app_registry)
    tool.typed_point((20.0, 10 * EXACT_MM))  # L3's free end, exactly: the built-in finder again, joined
    tool.typed_point((20.0, -20.0))
    assert any(set(c.refs) == {"L3.end", "L5.start"} and not c.badge for c in editor.sketch.constraints.values())


def test_constraint_spec_explain_words_a_refused_full_set_of_picks(app_registry):
    from jjcad.plugins.sketch.constraint_tools import ConstraintTool

    spec = ConstraintSpec(
        type="different_length", label="Different Length", icon="", badge="", steps=(("line",), ("line",)),
        validate=lambda sketch, items: None,  # this toy never applies
        explain=lambda sketch, items: f"Different Length needs two lines of different lengths; {items[0]} and {items[1]} are equal",
    )
    PluginContext(app_registry, "lengths").register_sketch_constraint("different_length", spec, "lengths.different")
    registered = app_registry.sketch_constraint("different_length").spec
    for chosen, message in (
        (registered, "Different Length needs two lines of different lengths; L1 and L2 are equal"),
        (replace(registered, explain=None), "Different Length does not apply to line, line; pick again"),  # the default
    ):
        sketch = Sketch()
        sketch.add_line((0, 0), (40, 0))
        sketch.add_line((0, 20), (40, 20))
        editor, tool = _running(lambda session, ed, spec=chosen: ConstraintTool(session, ed, spec), sketch)
        _click(tool, (20.0, 0.0))
        _click(tool, (20.0, 20.0))
        assert editor.message == message and tool.picks == [] and not editor.sketch.constraints


# -- the text and B-spline sketch API -------------------------------------------------------------------


def test_add_text_and_add_bspline():
    sketch = Sketch()
    text = sketch.add_text((0, 0), (60, 15), "JJ", {"height": 10.0})
    assert text.id == "T1" and text.string == "JJ" and text.settings["height"] == 10.0 and text.settings["font"] == "Arial"  # the defaults fill the rest
    with pytest.raises(SketchError, match=r"Unknown text settings \['size'\]"):
        sketch.add_text((0, 0), (10, 10), "x", {"size": 3.0})
    curve = sketch.add_bspline([(70, 0), (80, 10), (90, 0)], [0.0, 1.0], [3, 3], 2)  # one quadratic Bezier span, as Explode Text leaves
    assert curve.id == "B1" and curve.points() == {"start": (70.0, 0.0), "end": (90.0, 0.0)}
    with pytest.raises(SketchError, match="A B-spline needs at least two poles"):
        sketch.add_bspline([(0, 0)], [0.0, 1.0], [1, 1], 1)
    sketch.add_line((90, 0), (70, 0))
    again = Sketch.from_params(sketch.to_params())
    assert again.to_params() == sketch.to_params()
    assert len(regions(again)) == 3  # each J's outline, and the B-spline closed by the line


# -- model parameters renamed (session 4) ---------------------------------------------------------------


def test_model_parameters_renamed_keep_their_ids(app_registry):
    from jjcad.api import AddFeature, Document, Feature, ModelParameter, RenameParameter, UndoStack

    doc, undo = Document(), UndoStack()
    sketch = Sketch({"kind": "origin", "name": "XY"})
    for i, expr in enumerate(("40", "d1 / 2")):
        line = sketch.add_line((0, 20 * i), (30, 20 * i))
        sketch.add_constraint("fix", [f"{line.id}.start"])
        sketch.add_constraint("horizontal", [line.id])
        sketch.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 30.0, expr=expr, dimension_id=doc.allocate_dimension_id())
    feature = app_registry.feature_type("Sketch")("Sketch1", sketch.to_params())
    undo.push(AddFeature(doc, feature))
    assert doc.dimension_ids() == {"d1", "d2"}
    feature.set_model_parameter("d1", new_name="side")  # the feature API: the name changes, the ID stays
    first = doc.model_parameters()[0]
    assert (first.name, first.id, first.dimension_id) == ("side", "d1", "d1") and doc.dimension_ids() == {"d1", "d2"}
    with pytest.raises(KeyError):
        feature.set_model_parameter("d1", new_name="edge")  # found by its name now
    feature.set_model_parameter("side", new_name="d1")
    assert doc.model_parameters()[0].name == "d1" and "name" not in feature.params["dimensions"][0]

    class Plain(Feature):
        type_name = "Plain"

        def execute(self, ctx):
            pass

    with pytest.raises(KeyError):
        Plain("Plain1").set_model_parameter("d1", new_name="edge")  # a feature with no model parameters
    assert ModelParameter("width", "40", 40.0).dimension_id == "width"  # no ID given: the name
    undo.push(RenameParameter(doc, "d1", "side"))  # on a sketch dimension, as on a user parameter: expressions follow
    assert [(m.name, m.id, m.expr) for m in doc.model_parameters()] == [("side", "d1", "40"), ("d2", "d2", "side / 2")]
    undo.undo()
    assert [(m.name, m.expr) for m in doc.model_parameters()] == [("d1", "40"), ("d2", "d1 / 2")]
