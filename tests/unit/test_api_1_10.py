"""Plugin API 1.10 (Phase 2 chunk 5, the modify tools): ``Constraint.params`` and the composite types ``offset``
and ``pattern`` (schemas 6 to 8); the modify operations' modules through ``jjcad.api.sketch`` (``geometry2d``,
``modify``, ``offset``, ``mirror``, ``pattern``, ``scale``, ``relocate``, ``move`` with ``MoveSpec``, ``MoveResult``
and ``MOVE_TYPES``); the ``Sketch`` operations ``split_entity``, ``trim_entity`` and ``extend_entity``; every
``SketchEditor`` modify operation one ``EditSketch`` commit undone in one step, with the refusals, previews and
helpers of pattern, scale and move; ``relocate.settle`` (the held solve, its ``"unmet"`` status with ``drop`` False)
and the backend's ``hold_entity`` and ``residuals``; a sketch tool's grips (``handles``, ``drag_handle``,
``handle_at``, ``HANDLE_PIXELS``) drawn by the host and dragged, and the Move/Copy ring's ``handle_at`` override; the
rubber-band kinds ``highlight`` and ``manipulator`` the built-in Trim and Move/Copy tools emit; the ten modify
commands with their tools, dialogs, keys and aliases on the Modify and Create panels. Headless, as a plugin uses them:
through ``PluginContext`` and ``jjcad.api.sketch``, with the built-in sketch plugin loaded where the app has it."""

from __future__ import annotations

import math

import pytest

from jjcad.api import API_VERSION, PluginContext
from jjcad.api import sketch as api
from jjcad.api.sketch import MOVE_TYPES, Constraint, EditSketch, MoveSpec, Sketch, SketchError
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from tests.unit.sketch.conftest import rectangle
from tests.unit.sketch.test_constraints import make
from tests.unit.test_api_1_9 import _running

IDS = ["L1", "L2", "L3", "L4"]


@pytest.fixture
def app_registry():
    """The global registry with the sketch plugin loaded, as in the app (its commands, tools, dialogs and aliases)."""
    global_registry.clear()
    manager = PluginManager(global_registry)
    manager.load("jjcad.plugins.sketch", "builtin")
    yield global_registry
    manager.unload_all()
    global_registry.clear()


def _event(tool, point, button=None):
    from PySide6.QtCore import QPointF, Qt

    from jjcad.ui.viewer.interaction import InteractionEvent

    pos = QPointF(*point)
    return InteractionEvent(pos, pos, button if button is not None else Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, point)


def _press(tool, point) -> None:
    from PySide6.QtCore import Qt

    tool.press(_event(tool, point, Qt.MouseButton.LeftButton))


def square() -> Sketch:
    s = Sketch()
    rectangle(s, 10.0, 10.0, 20.0, 20.0)  # L1 bottom, L2 right, L3 top, L4 left; joints, two Horizontals, two Verticals
    return s


def circle_sketch() -> Sketch:
    s = Sketch()
    s.add_circle((10.0, 5.0), 4.0)  # C1
    return s


def rect_params(q1: int = 3, q2: int = 2, d1: float = 20.0, d2: float = 15.0) -> dict:
    p = api.pattern.default_params("rectangular")
    p["distance_type"] = "spacing"
    p["direction1"].update(quantity=q1, distance=d1)
    p["direction2"].update(quantity=q2, distance=d2)
    return p


def test_api_version_is_at_least_1_10():
    major, minor, _patch = (int(p) for p in API_VERSION.split("."))
    assert (major, minor) >= (1, 10)


# -- Constraint.params and the composite types -----------------------------------------------------------


def test_constraint_params_and_the_composite_types_offset_and_pattern_round_trip_through_the_file_layout():
    from jjcad.core.fileformat import SCHEMA_VERSION
    from jjcad.solver.backend import GEOMETRIC_TYPES

    assert SCHEMA_VERSION == 11 and {"offset", "pattern"} <= set(GEOMETRIC_TYPES)
    s = Sketch()
    rectangle(s, 0, 0, 40, 20)
    plain = s.add_constraint("horizontal", ["L1"])
    assert plain.params == {} and "params" not in plain.to_dict()  # every earlier type: an empty dict, never written
    editor, _session = make(s)
    assert editor.offset("L1", 5.0, 1, "one", "5"), editor.message
    link = next(c for c in editor.sketch.constraints.values() if c.type == "offset")
    assert link.params["side"] == 1 and link.params["distance"] == 5.0 and link.params["sources"] == 4 and len(link.refs) == 8
    editor, _session = make(circle_sketch())
    assert editor.pattern("rectangular", ["C1"], rect_params()), editor.message
    s = editor.sketch
    pattern = next(c for c in s.constraints.values() if c.type == "pattern")
    assert pattern.params["direction1"]["quantity"] == 3 and pattern.params["direction2"]["distance"] == 15.0 and len(pattern.refs) == 6
    again = Sketch.from_params(s.to_params())
    assert again.constraints[pattern.id].params == pattern.params and Constraint.from_dict(pattern.to_dict()).params == pattern.params


# -- geometry2d and the Sketch operations ----------------------------------------------------------------


def test_geometry2d_through_the_api_finds_crossings_as_extended_a_piece_an_extension_and_a_fillet():
    g2 = api.geometry2d
    s = Sketch()
    s.add_line((0, 0), (100, 0))  # L1
    s.add_line((30, -10), (30, 10))  # L2, crossing L1 at (30, 0)
    s.add_line((120, -10), (120, 10))  # L3: L1's extension meets it at (120, 0)
    line = s.entities["L1"]
    found = g2.crossings(s, "L1")
    by_other = {c.other: c for c in found}
    assert set(by_other) == {"L2", "L3"} and all(c.on_other for c in found)
    assert by_other["L2"].point == pytest.approx((30.0, 0.0)) and g2.on_drawn(line, by_other["L2"].u)
    assert by_other["L3"].point == pytest.approx((120.0, 0.0)) and not g2.on_drawn(line, by_other["L3"].u)  # on L1's extension only
    below, above = g2.nearest_crossings(line, found, g2.parameter_on(line, (50.0, 0.0)))
    assert below is by_other["L2"] and above is None  # the piece from the crossing runs to the end: L3 is not on L1 as drawn
    piece = g2.piece(line, by_other["L2"].u, 1.0, "?")
    assert piece.type == "line" and piece.id == "?" and piece.start == pytest.approx((30.0, 0.0)) and piece.end == pytest.approx((100.0, 0.0))
    reached = g2.extension(line, found, "end")
    assert reached is by_other["L3"] and g2.extension(line, found, "start") is None
    corner = Sketch()
    corner.add_line((0, 0), (40, 0))
    corner.add_line((40, 0), (40, 30))
    fillet = g2.fillet(corner.entities["L1"], (30.0, 0.0), corner.entities["L2"], (40.0, 20.0), 5.0)
    assert fillet.radius == 5.0 and fillet.center == pytest.approx((35.0, 5.0)) and fillet.fits1 and fillet.fits2
    assert fillet.touch1 == pytest.approx((35.0, 0.0)) and fillet.touch2 == pytest.approx((40.0, 5.0))


def test_the_sketch_operations_split_trim_and_extend_re_attach_what_survives():
    s = Sketch()
    s.add_line((0, 0), (100, 0))  # L1
    s.add_line((30, -10), (30, 10))  # L2
    s.add_line((120, -10), (120, 10))  # L3
    s.add_constraint("horizontal", ["L1"])
    s.add_dimension("distance", ["L1.start", "L1.end"], 100.0)
    result = s.split_entity("L1", [(30.0, 0.0)])
    assert result.pieces == ["L1", "L4"] and result.removed == ["d1"]  # the length went with the line it measured
    assert [c.refs for c in s.constraints.values() if c.type == "horizontal"] == [["L1"], ["L4"]]  # the Horizontal on both halves
    assert s.entities["L1"].end == pytest.approx((30.0, 0.0)) and s.entities["L4"].start == pytest.approx((30.0, 0.0))
    result = s.trim_entity("L4", (60.0, 0.0), None)  # from a point on it to its end: the end moves to the point
    assert result.pieces == ["L4"] and s.entities["L4"].end == pytest.approx((60.0, 0.0))
    with pytest.raises(SketchError, match="has no point between its ends to be split at"):
        s.split_entity("L2", [])
    s = short_of_a_line()  # L1 ends at (40, 0); L2 stands at x = 60
    result = s.extend_entity("L1", "end", (60.0, 0.0))
    assert result.pieces == ["L1"] and s.entities["L1"].end == pytest.approx((60.0, 0.0))
    assert [(c.type, c.refs) for c in s.constraints.values()] == [("coincident", ["L1.end", "L2"])]  # joined to the curve it reached (decision 6)


# -- the SketchEditor operations, one commit each ----------------------------------------------------------


def crossed() -> Sketch:
    s = Sketch()
    s.add_line((0, 0), (100, 0))  # L1
    s.add_line((30, -10), (30, 10))  # L2
    s.add_line((70, -10), (70, 10))  # L3
    return s


def short_of_a_line() -> Sketch:
    s = Sketch()
    s.add_line((0, 0), (40, 0))  # L1
    s.add_line((60, -10), (60, 10))  # L2
    return s


def crossed_circle() -> Sketch:
    s = Sketch()
    s.add_circle((0, 0), 10)  # C1
    s.add_line((-20, 0), (20, 0))  # L1
    return s


def corner() -> Sketch:
    s = Sketch()
    s.add_line((0, 0), (40, 0))  # L1
    s.add_line((40, 0), (40, 30))  # L2
    return s


def circle_and_axis() -> Sketch:
    s = Sketch()
    s.add_line((50.0, -30.0), (50.0, 30.0))  # L1, the mirror line
    s.add_circle((20.0, 5.0), 6.0)  # C1
    return s


OPERATIONS = {
    "trim": (crossed, lambda e: e.trim([("L1", (50.0, 0.0))])),
    "extend": (short_of_a_line, lambda e: e.extend("L1", "end")),
    "break_at": (crossed_circle, lambda e: e.break_at(["C1"])),
    "fillet": (corner, lambda e: e.fillet(("L1", (30.0, 0.0)), ("L2", (40.0, 20.0)), 5.0, "5")),
    "offset": (lambda: (lambda s: (rectangle(s, 0, 0, 40, 20), s)[1])(Sketch()), lambda e: e.offset("L1", 5.0, 1, "one", "5")),
    "mirror": (circle_and_axis, lambda e: e.mirror(["C1"], "L1")),
    "pattern": (circle_sketch, lambda e: e.pattern("rectangular", ["C1"], rect_params())),
    "scale": (square, lambda e: e.scale(IDS, "L1.start", 2.0)),
    "move": (square, lambda e: e.move(IDS, MoveSpec("translate", 15.0, 5.0))),
}


@pytest.mark.parametrize("name", list(OPERATIONS))
def test_each_editor_modify_operation_is_one_edit_sketch_commit_undone_in_one_step(name):
    build, call = OPERATIONS[name]
    editor, session = make(build())
    before = editor.sketch.to_params()
    assert call(editor), editor.message
    assert editor.sketch.to_params() != before and editor.message and editor.report.status == "ok"
    assert len(session.pushed) == 1 and isinstance(session.pushed[0], EditSketch)
    session.pushed[0].undo()
    assert editor.feature.params["entities"] == before["entities"] and editor.feature.params["constraints"] == before["constraints"]


def test_the_pattern_scale_and_move_helpers_refuse_preview_and_edit_without_changing_the_sketch():
    editor, session = make(circle_sketch())
    assert editor.pattern_refusal("rectangular", ["C1"], rect_params()) == "" and len(editor.pattern_preview("rectangular", ["C1"], rect_params())) == 5
    too_many = rect_params(q1=40, q2=30)  # 1199 copied points, over departure 43's cap of 800
    assert editor.pattern_refusal("rectangular", ["C1"], too_many) and editor.pattern_preview("rectangular", ["C1"], too_many) == []
    assert editor.pattern("rectangular", ["C1"], rect_params()), editor.message
    link = next(c for c in editor.sketch.constraints.values() if c.type == "pattern")
    assert editor.pattern_params(link.id) == link.params and editor.pattern_params("nope") is None
    copy_id = api.pattern.members(link)[1][0][1][0]
    assert editor.on_pattern_copy([f"{copy_id}.center"]) and not editor.on_pattern_copy(["C1.center"])  # a dimension on a copy is created driven (decision 18)
    assert editor.edit_pattern(link.id, rect_params(2, 2)), editor.message
    assert len(editor.sketch.constraints[link.id].refs) == 4 and len(session.pushed) == 2
    editor, session = make(square())
    assert editor.scale_refusal(IDS, "L1.start", 0.0) == "The scale factor must be more than zero"
    assert editor.scale_refusal(IDS, "L1.start", 2.0) == "" and len(editor.scale_preview(IDS, "L1.start", 2.0)) == 4
    assert editor.evaluate_number("2 * 3") == 6.0
    with pytest.raises(SketchError, match="A scale factor is a plain number, without a unit"):
        editor.evaluate_number("2 mm")
    assert MOVE_TYPES == ("free", "translate", "rotate", "point_to_point", "point_to_position")
    spec = MoveSpec("translate", 15.0, 5.0)
    assert editor.move_refusal(IDS, spec) == "" and len(editor.move_preview(IDS, spec)) == 4 and editor.move_centre(IDS) == (20.0, 20.0)
    assert editor.move_refusal(IDS, MoveSpec("rotate")) == "Nothing to rotate: type an angle or drag the ring"
    assert editor.move_preview(IDS, MoveSpec("rotate")) == [] and editor.move_centre([]) is None
    assert editor.sketch.to_params() == square().to_params() and not session.pushed  # nothing changed, nothing pushed


def test_relocate_settle_holds_the_moved_selection_and_the_backend_reports_the_held_solves_residuals():
    from jjcad.core.sketch.solve import build_backend

    def turned_line() -> tuple[Sketch, str]:
        s = Sketch()
        s.add_line((0.0, 0.0), (10.0, 0.0))  # L1
        held = s.add_constraint("horizontal", ["L1"])
        s.entities["L1"].set_point("end", 10.0, 5.0)  # turned by the caller, as a Rotate turns it; the Horizontal now forbids it
        return s, held.id

    s, cid = turned_line()
    backend = build_backend(s)
    backend.hold_entity("L1")
    backend.solve(probe=False, diagnose=True)
    assert backend.residuals()[cid] > api.relocate.RESIDUAL  # held whole, the Horizontal cannot be met
    assert api.relocate.is_boundary(s, cid, ["L1"])  # it holds the selection to the sketch's frame
    result = api.relocate.settle(s, ["L1"], drop=False, what="move")
    assert result.status == "unmet" and result.dropped == [] and cid in s.constraints  # the caller slides instead (Translate)
    s, cid = turned_line()
    result = api.relocate.settle(s, ["L1"], drop=True, what="rotation")
    assert result.status == "ok" and result.dropped == [cid] and not s.constraints and s.entities["L1"].end == (10.0, 5.0)  # Rotate's rule


# -- a sketch tool's grips and the rubber-band kinds ----------------------------------------------------------


class GripTool:
    """Made inside the test so the built-in ``SketchTool`` base is imported once the plugin is loaded."""


def test_a_sketch_tools_grips_are_drawn_by_the_host_and_a_press_on_one_routes_the_drag_to_drag_handle(app_registry):
    from jjcad.plugins.sketch.painter import SketchPainter
    from jjcad.plugins.sketch.tools import HANDLE_PIXELS, SketchTool

    class Grippy(SketchTool):
        tool_id = "grippy"
        label = "Grippy"

        def __init__(self, session, editor) -> None:
            super().__init__(session, editor)
            self.grip = (10.0, 10.0)
            self.dragged: list = []

        def handles(self):
            return [("grip", self.grip)]

        def drag_handle(self, name, point):
            self.dragged.append((name, point))
            self.grip = point

    ctx = PluginContext(app_registry, "grips")
    ctx.register_command("grips.tool", "Grippy", lambda session: None)
    ctx.register_sketch_tool("grippy", "grips.tool", Grippy)
    assert app_registry.sketch_tool("grippy").owner == "grips"
    s = Sketch()
    s.add_line((0, 0), (40, 0))
    _editor, tool = _running(Grippy, s)
    assert SketchPainter.grips(tool) == [("grip", (10.0, 10.0))]  # what the host draws (no view: millimetres as pixels)
    assert tool.handle_at((10.0 + HANDLE_PIXELS, 10.0)) == "grip" and tool.handle_at((10.0 + HANDLE_PIXELS + 0.5, 10.0)) is None
    _press(tool, (10.5, 9.5))
    assert tool.grabbed == "grip"
    tool.move(_event(tool, (20.0, 15.0)))
    assert tool.dragged == [("grip", (20.0, 15.0))] and tool.grip == (20.0, 15.0)  # the drag is the grip's
    assert tool.let_go() and tool.grabbed is None
    _press(tool, (40.0, 40.0))
    assert tool.grabbed is None and not tool.let_go()
    app_registry.unregister_owner("grips")


def test_the_built_in_trim_and_move_tools_emit_the_highlight_and_manipulator_rubber_band_kinds_and_the_ring_is_grabbed_anywhere(app_registry):
    from jjcad.plugins.sketch.modify_tools import TrimTool
    from jjcad.plugins.sketch.move_tools import RING_PIXELS, MoveTool

    _editor, tool = _running(TrimTool, crossed())
    tool.move(_event(tool, (50.0, 0.0)))  # hovering the middle piece of L1, between the two crossings
    items = tool.preview_items()
    assert [item[0] for item in items] == ["highlight"] and items[0][1].type == "line"
    assert items[0][1].start == pytest.approx((30.0, 0.0)) and items[0][1].end == pytest.approx((70.0, 0.0))
    from tests.unit.sketch.test_dimension_tool import make as make_headless  # its session has no view: millimetres as pixels

    editor, session = make_headless(square())
    session.ui = None  # headless: no Command panel, so no dialog
    editor.set_selection(IDS)
    tool = MoveTool(session, editor)
    editor.set_tool(tool, tool.tool_id)
    manipulators = [item for item in tool.preview_items() if item[0] == "manipulator"]
    assert len(manipulators) == 1
    _kind, hub, tips, ring = manipulators[0]
    assert hub == (20.0, 20.0) and len(tips) == 2 and ring == RING_PIXELS  # Free Move: the arrows and the ring at the selection's centre
    assert {name for name, _point in tool.handles()} == {"x", "y", "ring"}
    assert tool.handle_at((20.0 + RING_PIXELS, 20.0)) == "ring"  # anywhere round the ring, not only at its grip (design point (qqq))
    assert tool.handle_at((20.0, 20.0)) is None
    tool.set_move_type("rotate")
    _kind, _hub, tips, ring = next(item for item in tool.preview_items() if item[0] == "manipulator")
    assert tips == [] and ring == RING_PIXELS and {name for name, _point in tool.handles()} == {"ring"}
    tool.set_move_type("translate")
    _kind, _hub, tips, ring = next(item for item in tool.preview_items() if item[0] == "manipulator")
    assert len(tips) == 2 and ring == 0.0 and {name for name, _point in tool.handles()} == {"x", "y"}
    tool.stop()


# -- the modify commands, their tools, dialogs, keys and aliases -------------------------------------------------


def test_the_ten_modify_commands_are_registered_with_their_tools_dialogs_keys_and_aliases(app_registry):
    from jjcad.plugins.sketch import mirror_tools, move_tools, offset_tools, pattern_tools, scale_tools

    reg = app_registry
    expected = {
        "sketch.fillet": ("Fillet", "", "F"), "sketch.trim": ("Trim", "T", "TR"), "sketch.extend": ("Extend", "", "EX"),
        "sketch.break": ("Break", "", "BR"), "sketch.offset": ("Offset", "O", "O"), "sketch.scale": ("Scale", "", "SC"),
        "sketch.move": ("Move/Copy", "M", "M"), "sketch.mirror": ("Mirror", "", "MI"),
        "sketch.pattern.rectangular": ("Rectangular Pattern", "", "AR"), "sketch.pattern.circular": ("Circular Pattern", "", "ARP"),
    }
    aliases = reg.command_aliases()
    for command_id, (label, key, alias) in expected.items():
        spec = reg.command(command_id)
        assert (spec.label, spec.shortcut, spec.category, spec.owner) == (label, key, "Sketch", "sketch"), command_id
        assert reg.sketch_tool_for_command(command_id) is not None, command_id  # each runs a sketch tool on the canvas
        assert aliases[alias] == command_id, alias  # departure 40
    modify = [item.command_id for item in reg.panel_items("sketch.modify")]
    # the panels' order is the drop-downs' since chunk 6b item N22 (decision 263): the help's "Sketch modification tools"
    # list for Modify, Circular Pattern before Rectangular in Create; Fillet, Trim and Offset alone keep an icon on the row
    assert modify[:7] == ["sketch.fillet", "sketch.trim", "sketch.extend", "sketch.break", "sketch.scale", "sketch.offset", "sketch.move"]
    assert [item.command_id for item in reg.panel_items("sketch.modify") if item.on_row] == ["sketch.fillet", "sketch.trim", "sketch.offset"]
    create = [item.command_id for item in reg.panel_items("sketch.create")]
    assert [c for c in create if c in expected] == ["sketch.mirror", "sketch.pattern.circular", "sketch.pattern.rectangular"]
    dialogs = (offset_tools.DIALOG, scale_tools.DIALOG, move_tools.DIALOG, mirror_tools.DIALOG, pattern_tools.RECT_DIALOG, pattern_tools.CIRC_DIALOG)
    assert move_tools.DIALOG == "sketch.move.dialog" and len(set(dialogs)) == 6
    for dialog_id in dialogs:  # each a registered command dialog the tool opens in the Command panel (departure 42)
        assert reg.command_dialog(dialog_id) is not None and reg.command(dialog_id).hidden, dialog_id
