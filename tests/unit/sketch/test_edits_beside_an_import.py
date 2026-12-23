"""Item E14c (decisions 533 and 541 (c)): an edit, a dimension's value set or a drag beside a large import costs the
window's thread no more than the pieces it touches and the whole-sketch checks that guard it.

The named passes are counted per call, by the curves each walks or loads, for each edit beside the 8,000-segment import,
fixed and free; and what the cure leaves is proved equal to the whole form's, kept under its switch to check against
(as ``PLACE_COPIES = False`` keeps the pattern's)."""

from __future__ import annotations

from pathlib import Path

import pytest

from jjcad.core import state as state_module
from jjcad.core.sketch import Sketch
from jjcad.core.sketch import drag as drag_module
from jjcad.core.sketch import profiles as profiles_module
from jjcad.core.sketch import solve as solve_module
from jjcad.core.sketch.passes import recording
from jjcad.plugins.sketch import feature as feature_module
from tests.unit.sketch.test_pieces import outline

OUTPUT = Path(__file__).resolve().parents[3] / "test-output" / "sketch_solve.txt"


def record(line: str) -> None:
    print(line)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")


IMPORT = 8000
SMALL = 3  # the small sketch's curves: a free line, a held line with its dimension, a spare


def headless_session():
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import Registry
    from jjcad.core.session import Session

    registry = Registry()
    PluginManager(registry).discover_builtin()
    session = Session(registry)
    assert session.execute("sketch.create", {"plane": "XY"}).ok
    return session


def small_sketch(s: Sketch) -> dict[str, str]:
    """The touched pieces: a free line, a fixed level line with a driving dimension d1, a spare free line to delete."""
    free = s.add_line((0.0, 0.0), (10.0, 3.0))
    held = s.add_line((20.0, 0.0), (30.0, 0.0))
    s.add_constraint("fix", [f"{held.id}.start"])
    s.add_constraint("horizontal", [held.id])
    s.add_dimension("distance", [f"{held.id}.start", f"{held.id}.end"], 10.0, dimension_id="d1")
    spare = s.add_line((40.0, 0.0), (50.0, 5.0))
    return {"free": free.id, "held": held.id, "spare": spare.id}


def beside(fixed: bool, count: int = IMPORT):
    """A session in a sketch that holds the import (one piece of ``count`` curves) and the small sketch, committed."""
    session = headless_session()
    editor = session.active_sketch
    outline(editor.sketch, count, fixed=fixed)
    ids = small_sketch(editor.sketch)
    assert editor.commit("Edit sketch").ok
    # an earlier edit, as a session has made by the time of any edit timed or counted here: the first command after a
    # sketch is opened reads it whole once (the change record's texts, the build's faces)
    assert session.execute("sketch.line", {"points": [{"at": [60.0, 0.0]}, {"at": [70.0, 5.0]}]}).ok
    return session, editor, ids


class Loads:
    """Every load of a solver backend while it stands, by the curves it loaded."""

    def __init__(self, monkeypatch) -> None:
        self.sizes: list[int] = []
        real = solve_module._load

        def counted(backend, sketch, entities, constraints, dimensions):
            entities = list(entities)
            self.sizes.append(len(entities))
            return real(backend, sketch, entities, constraints, dimensions)

        monkeypatch.setattr(solve_module, "_load", counted)


DRAG = {"start": [10.0, 3.0], "path": [[11.0, 4.0], [12.0, 5.0]]}


@pytest.mark.parametrize("fixed", [True, False], ids=["fixed", "free"])
def test_a_drag_beside_the_import_loads_and_solves_the_dragged_piece_alone(fixed, monkeypatch):
    """S230 (5) (b), S231 (3): the drag session built one backend of the whole sketch (its first move 7.2 s beside the
    8,000-segment import) and its write-back read every curve from it, so its end loaded a free import once more."""
    session, editor, ids = beside(fixed)
    loads = Loads(monkeypatch)
    result = session.execute("sketch.drag", {"item": f"{ids['free']}.end", **DRAG})
    assert result.ok, result.error
    assert editor.sketch.entities[ids["free"]].end == pytest.approx((12.0, 5.0))
    assert loads.sizes and max(loads.sizes) <= SMALL, f"a drag of one free line loaded {max(loads.sizes):,} curves at once ({loads.sizes})"


@pytest.mark.parametrize("fixed", [True, False], ids=["fixed", "free"])
def test_a_drags_end_is_the_whole_forms(fixed, monkeypatch):
    """The dragged piece alone on its backend leaves what the whole sketch on one backend leaves: the design's params,
    and the transaction's change record (added, removed, modified). A smaller import: the whole form's first move grows
    with the square of it."""
    ends = {}
    for whole in (False, True):
        monkeypatch.setattr(drag_module, "DRAG_PIECE", not whole)
        session, editor, ids = beside(fixed, count=400)
        result = session.execute("sketch.drag", {"item": f"{ids['free']}.end", **DRAG})
        assert result.ok, result.error
        ends[whole] = (session.document.features[-1].params, result.changed)
    assert ends[False][1] == ends[True][1]
    assert ends[False][0] == ends[True][0]


# -- the commit path's passes, counted per call ------------------------------------------------------------------------

DRAGGED = lambda ids: {"item": f"{ids['free']}.end", **DRAG}  # noqa: E731
# name, the command, its params from the small sketch's ids, whether the sketch is finished first (a value set from outside)
EDITS = {
    "the add (Horizontal)": ("sketch.constraint.horizontal_vertical", lambda ids: {"refs": [ids["free"]]}, False),
    "a delete": ("edit.delete", lambda ids: {"items": [ids["spare"]]}, False),
    "Toggle Driving": ("sketch.toggle_driven", lambda ids: {"dimension": "d1"}, False),
    "a Fix": ("sketch.constraint.fix", lambda ids: {"refs": [f"{ids['free']}.end"]}, False),
    "a dimension's value set": ("sketch.dimension.set", lambda ids: {"dimension": "d1", "value": "12"}, False),
    "a dimension's value set outside the sketch": ("sketch.dimension.set", lambda ids: {"dimension": "d1", "value": "12"}, True),
    "a drag": ("sketch.drag", DRAGGED, False),
}
# The passes held to the touched pieces, each with the members one edit of the small sketch may walk in all its calls
# (the small sketch holds five curves, three constraints and a dimension once the earlier edit is in). A pass this item
# leaves whole is not here: its count is printed, and its figure and profile are in the session's report.
HELD = {"entity_keys": 12, "edges": 12, "regions": 12, "find_loops": 12}
# An edit that moves no curve keeps the last build whole (``profiles.KEEP_BUILD``): no edge made, no region split, and
# no loop walked where the joints stand too.
STILL = {"Toggle Driving": ("edges", "named", "regions", "find_loops"), "a Fix": ("edges", "named", "regions", "find_loops")}
# every pass counted for an edit that moves a curve: the report's table is made from these names
COUNTED = {
    "entity_keys", "entity_keys_read", "past_reach", "from_params", "_split", "_proof_key", "unchanged", "boxes", "box_tests", "joints", "edges", "named", "regions", "find_loops",
    "members_compared",  # what changed told from two readings of a large sketch, uncounted before item E28 named it
}
# a dimension's value set walks the flip guard's passes too (decision 541 (c)): the sides' signature and its turns
GUARDED = {"signature", "_turns"}


def edit(name: str, fixed: bool, count: int = IMPORT):
    """The edit ``name`` beside the import: the session, the command's result and what each pass walked."""
    command, params_of, outside = EDITS[name]
    session, editor, ids = beside(fixed, count)
    params = params_of(ids)
    if outside:
        params = {"sketch": editor.name, **params}
        assert session.execute("sketch.finish", {}).ok
    with recording() as passes:
        result = session.execute(command, params)
    assert result.ok, (name, result.error)
    return session, result, passes


@pytest.mark.parametrize("fixed", [True, False], ids=["fixed", "free"])
@pytest.mark.parametrize("name", list(EDITS))
def test_an_edit_beside_the_import_walks_the_touched_pieces_in_each_named_pass(name, fixed):
    """Decision 533: each whole-sketch pass S230 (5) (a) names is made for the touched pieces only. Every pass's count
    is printed (the calls, and the members the largest and all of them walked); the passes in ``HELD`` are judged."""
    _session, _result, passes = edit(name, fixed)
    where = "fixed" if fixed else "free"
    for which, sizes in sorted(passes.items()):
        record(
            f"{name} beside the {IMPORT:,}-segment import ({where}): {which} {len(sizes)} call(s), {sum(sizes):,} members in all, the largest {max(sizes):,}"
        )
    if name == "the add (Horizontal)":
        assert set(passes) == COUNTED, sorted(set(passes) ^ COUNTED)
    if name == "a dimension's value set":
        assert set(passes) == COUNTED | GUARDED, sorted(set(passes) ^ (COUNTED | GUARDED))
    held = {**HELD, **dict.fromkeys(STILL.get(name, ()), 0)}
    over = {which: sum(passes.get(which, [])) for which, most in held.items() if sum(passes.get(which, [])) > most}
    assert not over, f"{name}: passes past the touched pieces (members walked, against {held}): {over}"


WHOLE_FORMS = (
    (state_module, "MEMBER_KEYS"),
    (drag_module, "DRAG_PIECE"),
    (profiles_module, "KEEP_BUILD"),
    (profiles_module, "KEEP_SPLIT"),
    (feature_module, "REUSE_BUILD"),  # item E28: a sketch whose params stand keeps its build at a regeneration
)


def built(session) -> tuple:
    """What the design's build of the sketch names: every edge and vertex, each named vertex's place, each profile's
    key and the curves round it, the profiles' own edges, and how many open wires it joined."""
    result = session.document.features[-1]._built
    places = [(i, tuple(round(c, 9) for c in profiles_module.vertex_point(result.names.shape_of(i)))) for i in result.names.ids("vertex")]
    return (result.names.ids(), list(result.edges), result.profile_ids, result.profile_loops, result.profile_names.ids(), len(result.open_wires), places)


@pytest.mark.parametrize("fixed", [True, False], ids=["fixed", "free"])
@pytest.mark.parametrize("name", list(EDITS))
def test_an_edits_change_record_and_design_are_the_whole_forms(name, fixed, monkeypatch):
    """The transaction's ``Changed`` (added, removed, modified) and the design the edit leaves equal those of the whole
    form, every cure of this item switched off: each member's text written at every reading, the whole sketch on the
    drag's backend, everything built again at every regeneration; and the build names the same edges, vertices and
    profiles, the untouched pieces' among them."""
    ends = {}
    for whole in (False, True):
        for module, switch in WHOLE_FORMS:
            monkeypatch.setattr(module, switch, not whole)
        session, result, _passes = edit(name, fixed, count=200)
        ends[whole] = (result.changed, [feature.serialize() for feature in session.document.features], built(session))
    assert ends[False][0] == ends[True][0], name
    assert ends[False][1] == ends[True][1], name
    assert ends[False][2] == ends[True][2], name
    changed = ends[False][0]
    assert changed.added or changed.removed or changed.modified, f"{name} changed nothing: the test proves nothing"


def test_a_kept_build_joins_its_open_wires_again_where_a_joint_came_or_went():
    """``find_loops`` reads the coincident constraints, so a build kept whole walks the loops again when a joint is
    added though no curve moved (two ends at one place, joined): its wires and names are those of a build from nothing,
    and it makes no edge."""
    session = headless_session()
    editor = session.active_sketch
    a = editor.sketch.add_line((0.0, 0.0), (10.0, 0.0))
    b = editor.sketch.add_line((10.0, 0.0), (10.0, 10.0))
    editor.sketch.add_line((30.0, 0.0), (40.0, 0.0))
    assert editor.commit("Edit sketch").ok
    wires = {}
    for whole in (False, True):
        profiles_module.KEEP_BUILD = not whole
        try:
            with recording() as passes:
                assert session.execute("sketch.constraint.coincident", {"refs": [f"{a.id}.end", f"{b.id}.start"]}).ok
            wires[whole] = (built(session), dict(passes))
            assert session.execute("edit.undo", {}).ok
        finally:
            profiles_module.KEEP_BUILD = True
    assert wires[False][0] == wires[True][0]
    assert "edges" not in wires[False][1] and wires[False][1].get("find_loops"), "the kept build walked its loops again for the new joint, and made no edge"
    assert wires[True][1].get("edges"), "the whole form builds every edge"


# -- an offset copy's move beside the import (S232 (4) (c)) -------------------------------------------------------------


def offset_beside(count: int):
    """A fit-point spline whose first fit point a dimensioned line drives, its offset copy (held as constants and
    re-fitted after each solve, A19) with a free line joined to it, beside a fixed import of ``count`` curves."""
    from jjcad.core.sketch.curve_types import make_spline
    from jjcad.core.sketch.offset import offset_entities

    s = Sketch()
    outline(s, count)
    line = s.add_line((0.0, 0.0), (10.0, 0.0))
    s.add_constraint("coincident", [f"{line.id}.start", "origin"])
    s.add_constraint("horizontal", [line.id])
    s.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 10.0, dimension_id="dline")
    spline = make_spline(s, [(10.0, 0.0), (15.0, 4.0), (22.0, 1.0)])
    s.add_constraint("coincident", [f"{line.id}.end", f"{spline.id}.p0"])
    made = offset_entities(s, spline.id, 2.0, 1)
    copy = next(c for c in made.copies if s.entities[c].type == "spline")
    free = s.add_line(s.point(f"{copy}.p2"), (30.0, 12.0))
    s.add_constraint("coincident", [f"{copy}.p2", f"{free.id}.start"])
    return s


def test_an_offset_copys_move_beside_the_import_loads_no_other_piece(monkeypatch):
    """``_seat_again`` seated the joints on a re-fitted copy with one more solve of the whole sketch on one backend
    (2,005 curves here). The solve before it, made here with no proven pieces, reads the import where it stands, as a
    solve outside a sketch feature does; the seat's own loads are the ones judged."""
    s = offset_beside(2000)
    first = solve_module.solve_sketch(s)
    assert first.ok and first.piece_dof, first.message
    loads = Loads(monkeypatch)
    seats: list[list[int]] = []
    real = solve_module._seat_again

    def seat_again(sketch):
        before = len(loads.sizes)
        real(sketch)
        seats.append(loads.sizes[before:])

    monkeypatch.setattr(solve_module, "_seat_again", seat_again)
    s.dimensions["dline"].value = 12.0
    edited = solve_module.solve_sketch(s, previous=first)
    assert edited.ok and len(seats) == 1, (edited.status, seats)
    assert seats[0] and max(seats[0]) < 100, f"the seat after an offset copy's move loaded {max(seats[0]):,} curves at once ({seats[0]})"


def test_an_offset_copy_seated_with_its_own_pieces_stands_where_the_whole_sketchs_solve_seats_it(monkeypatch):
    ends = {}
    for whole in (False, True):
        monkeypatch.setattr(solve_module, "SEAT_PIECES", not whole)
        s = offset_beside(60)
        first = solve_module.solve_sketch(s)
        s.dimensions["dline"].value = 12.0
        edited = solve_module.solve_sketch(s, previous=first)
        assert edited.ok, edited.message
        ends[whole] = s.to_params()
    assert ends[False] == ends[True]


def test_a_spline_handles_drag_beside_an_import_loads_the_splines_piece_alone(monkeypatch):
    """A handle is named ``<spline>#<handle>``: its drag holds the spline's piece, as a point's or a curve's does."""
    from jjcad.core.sketch.curve_types import handle_of, make_spline

    s = Sketch()
    outline(s, 400)
    spline = make_spline(s, [(0.0, 0.0), (5.0, 4.0), (12.0, 1.0)])
    assert solve_module.solve_sketch(s).ok
    handle = handle_of(spline, "t0")
    assert handle is not None
    loads = Loads(monkeypatch)
    drag = drag_module.DragSession(s, f"{spline.id}#t0", handle[2])
    drag.move_to((handle[2][0] + 0.5, handle[2][1] + 0.5))
    assert drag.last_status == "ok"
    assert loads.sizes == [1], loads.sizes


def test_a_recording_inside_another_gives_the_outer_one_back():
    from jjcad.core.sketch.passes import walked

    with recording() as outer:
        walked("a", 1)
        with recording() as inner:
            walked("b", 2)
        walked("a", 3)
    walked("a", 4)  # no recorder stands: nothing is kept
    assert outer == {"a": [1, 3]} and inner == {"b": [2]}


def test_a_piece_marshal_cannot_write_is_keyed_by_its_text(monkeypatch):
    """An add-on's curve may hold a value ``marshal`` does not write: the key is made of the params' text, equal for
    equal params and for no others."""
    from decimal import Decimal

    s = Sketch()
    line = s.add_line((0.0, 0.0), (10.0, 0.0))
    piece = solve_module._split(s)[0]
    plain = solve_module._proof_key(s, piece)
    real = type(line).to_dict
    monkeypatch.setattr(type(line), "to_dict", lambda self: {**real(self), "weight": Decimal("1.5")})
    one = solve_module._proof_key(s, piece)
    assert one == solve_module._proof_key(s, piece) and one != plain
    monkeypatch.setattr(type(line), "to_dict", lambda self: {**real(self), "weight": Decimal("2.5")})
    assert solve_module._proof_key(s, piece) != one


def test_a_pieces_key_is_the_same_whatever_else_holds_its_values():
    """Item-check round 1, row 4: the content key is made of the params' values, never of how many names hold one
    (``marshal`` version 2): a line whose two coordinates are one float object has the key of a line whose two are equal."""
    one = float("5.25")
    shared, apart = Sketch(), Sketch()
    shared.add_line((one, one), (10.0, 0.0))
    apart.add_line((float("5.25"), float("5.25")), (10.0, 0.0))
    assert shared.to_params() == apart.to_params()
    assert solve_module._proof_key(shared, solve_module._split(shared)[0]) == solve_module._proof_key(apart, solve_module._split(apart)[0])
