"""Chunk 5 item 6: Mirror through ``SketchEditor.mirror`` and ``core.sketch.mirror``, headless (reference 7, 9.2,
14.13; U36, U37; decision 1). The copies at the mirrored places with a Symmetry per pair and no freedom of their
own, a curve refused as the mirror line, an original dragged and its mirror following, the copy's joints keeping
a mirrored chain joined and a deleted copy taking only its own Symmetry, a text with Flip H and a spline with its
handles, one undo step. The solver's forms are solver cases 157 to 166 (``cases/_make_chunk5_mirror_cases.py``);
the dialog and the tool on the real window are ``tests/ui/sketch/test_sketch_chunk5_mirror.py``'s."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.badges import badge_anchors
from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.mirror import LINE_MESSAGE
from jjcad.core.sketch.solve import solve_sketch
from tests.unit.sketch.cases._make_chunk5_mirror_cases import slot
from tests.unit.sketch.test_constraints import make

AXIS_X = 60.0


def with_axis() -> Sketch:
    """A fixed vertical construction line at x = 60 (L1)."""
    s = Sketch()
    s.add_line((AXIS_X, -40.0), (AXIS_X, 40.0), linetype="construction")
    s.add_constraint("fix", ["L1"])
    return s


def mirror_x(p):
    return (2 * AXIS_X - p[0], p[1])


def copies_of(sketch, before):
    return [e for eid, e in sketch.entities.items() if eid not in before]


def test_a_mirrored_line_circle_arc_slot_and_spline_lie_at_the_mirrored_places_each_pair_tied_by_a_symmetry_adding_no_freedom():
    s = with_axis()
    s.add_line((10.0, 0.0), (40.0, 15.0))  # L2
    s.add_circle((20.0, 5.0), 6.0)  # C1
    s.add_arc((20.0, 30.0), 8.0, -math.pi / 2, math.pi / 2)  # A1, a half-turn (decision 1)
    ids = ["L2", "C1", "A1", *slot(s)]
    spline = make_spline(s, [(0.0, -20.0), (15.0, -8.0), (30.0, -16.0), (45.0, -10.0)])
    ids.append(spline.id)
    editor, session = make(s)
    before_dof, before = editor.report.dof, set(s.entities)
    assert editor.mirror(ids, "L1"), editor.message
    s = editor.sketch
    made = copies_of(s, before)
    assert len(made) == len(ids)
    symmetries = [c for c in s.constraints.values() if c.type == "symmetric"]
    assert sorted(c.refs[0] for c in symmetries) == sorted(ids) and all(c.refs[2] == "L1" and c.badge for c in symmetries)
    pair = {c.refs[0]: s.entities[c.refs[1]] for c in symmetries}
    line, circle, arc = pair["L2"], pair["C1"], pair["A1"]
    assert math.dist(line.start, (110.0, 0.0)) < 1e-9 and math.dist(line.end, (80.0, 15.0)) < 1e-9
    assert math.dist(circle.center, (100.0, 5.0)) < 1e-9 and abs(circle.radius - 6.0) < 1e-9
    assert math.dist(arc.start, mirror_x(s.entities["A1"].end)) < 1e-9 and math.dist(arc.end, mirror_x(s.entities["A1"].start)) < 1e-9  # its ends swap: still counter-clockwise
    copy_spline = pair[spline.id]
    assert all(math.dist(q, mirror_x(p)) < 1e-9 for p, q in zip(s.entities[spline.id].fit, copy_spline.fit))
    assert all(math.dist(q, mirror_x(p)) < 1e-9 for p, q in zip(s.entities[spline.id].poles, copy_spline.poles))  # the handles too (reference 7)
    assert editor.report.status == "ok" and editor.report.dof == before_dof and editor.report.redundant == []  # the copies add no freedom
    badges = [a for a in badge_anchors(s) if a.constraint_id == symmetries[0].id]
    assert len(badges) == 3  # a bracket pair beside each mirrored entity and one on the axis (9.2)
    assert len(session.pushed) == 1 and session.pushed[0].label == "Mirror (Sketch1)"  # one undo step
    assert editor.message == "Mirrored 8 objects about the mirror line", editor.message


@pytest.mark.usefixtures("sketch_registry")
@pytest.mark.parametrize("held", [False, True], ids=["free", "held on the line"])
@pytest.mark.parametrize("end_y", [20.0, 55.0], ids=["on the mirror line", "on its extension"])
def test_a_mirror_of_a_line_whose_end_lies_on_the_mirror_line_or_its_extension_solves_after_undo_redo_and_reload(end_y, held, tmp_path):
    """Fault 4 (session 7's random-order test, seed 33, step 41; decision 51): a Mirror of a line whose end lies on
    the mirror line's extension committed with its own solve "ok", and the sketch read back from the committed params
    could not be solved ("the Symmetry constraint mirroring the second line and the third line about the first line
    cannot be satisfied"). PlaneGCS's pair symmetry about a line is a Perpendicular between the line and the segment
    joining the pair, scaled by one over their lengths when the system is built: an end mirrored onto itself joins a
    segment of no length (1e-14 mm in the working copy, a scale of about 1e14; none once the solve left the two
    equal, 0 x inf). Expected: the sketch solves after undo, redo and reload, the copy stays the original's mirror
    image, and the copies add no freedom and nothing redundant; U58 as widened: no joint is made to the copy's end at
    the shared point, on the line or on its extension, and the copy's end is a hollow free end."""
    from jjcad.core import fileformat
    from jjcad.core.session import Session
    from jjcad.plugins.sketch.feature import SketchFeature

    s = with_axis()  # L1, x = 60 from y = -40 to 40
    s.add_line((AXIS_X, end_y), (30.0, 10.0))  # L2, its start on the mirror line or 15 mm past its end
    if held:
        s.add_constraint("coincident", ["L2.start", "L1"])  # as seed 33's Extend left it
    session = Session()
    feature = SketchFeature("Sketch1", s.to_params())
    session.document.features.append(feature)
    session.document.regenerate()
    editor = SketchEditor(session, feature)
    session.set_mode("sketch", editor)
    before_dof = editor.report.dof
    assert editor.mirror(["L2"], "L1"), editor.message
    s = editor.sketch
    assert editor.report.status == "ok" and editor.report.dof == before_dof and editor.report.redundant == [], (editor.report.status, editor.report.dof, before_dof, editor.report.message)
    assert math.dist(s.entities["L3"].start, s.entities["L2"].start) < 1e-9 and math.dist(s.entities["L3"].end, mirror_x(s.entities["L2"].end)) < 1e-9
    assert not [c for c in s.constraints.values() if {"L2.start", "L3.start"} <= set(c.refs)]  # U58: no joint there
    assert "L3.start" in s.free_endpoints()  # a hollow free end
    after = (editor.report.dof, dict(s.entities["L3"].points()))
    assert solve_sketch(Sketch.from_params(feature.params)).status == "ok"  # what an undo, a redo or a reload start from
    session.do_undo()
    assert "L3" not in editor.sketch.entities and editor.report.status == "ok"
    session.do_redo()
    assert editor.report.status == "ok" and (editor.report.dof, dict(editor.sketch.entities["L3"].points())) == after
    loaded = fileformat.load(fileformat.save(session.document, tmp_path / "mirror.jjcad"))
    again = Sketch.from_params(next(f for f in loaded.features if f.name == "Sketch1").params)
    report = solve_sketch(again)
    assert report.status == "ok" and report.dof == after[0] and math.dist(again.entities["L3"].start, again.entities["L2"].start) < 1e-9


def test_a_curve_as_the_mirror_line_is_refused_with_a_message_and_nothing_changes():
    s = with_axis()
    s.add_line((10.0, 0.0), (40.0, 15.0))
    s.add_arc((80.0, 0.0), 10.0, 0.0, math.pi)  # A1, a curve
    editor, session = make(s)
    before = s.to_params()
    assert not editor.mirror(["L2"], "A1")
    assert editor.message == LINE_MESSAGE
    assert editor.sketch.to_params() == before and not session.pushed


def test_dragging_an_original_moves_its_mirror():
    s = with_axis()
    s.add_circle((20.0, 5.0), 6.0)
    editor, _session = make(s)
    assert editor.mirror(["C1"], "L1"), editor.message
    copy = next(c.refs[1] for c in editor.sketch.constraints.values() if c.type == "symmetric")
    editor.begin_drag("C1.center", (20.0, 5.0))
    editor.drag_to((25.0, 12.0))
    editor.end_drag()
    s = editor.sketch
    assert math.dist(s.entities["C1"].center, (25.0, 12.0)) < 1e-6
    assert math.dist(s.entities[copy].center, (95.0, 12.0)) < 1e-6  # the mirror followed


def test_a_mirrored_slot_is_a_joined_chain_and_deleting_one_copy_removes_its_own_symmetry_only():
    s = with_axis()
    ids = slot(s)
    editor, _session = make(s)
    before = set(s.entities)
    assert editor.mirror(ids, "L1"), editor.message
    s = editor.sketch
    made = {e.id for e in copies_of(s, before)}
    joints = [c for c in s.constraints.values() if c.type == "coincident" and all(s.entity_of(r) in made for r in c.refs)]
    assert len(joints) == 4 and not any(c.badge for c in joints)  # the copy's joints, badge-less (14.9)
    assert not [r for r in s.free_endpoints() if s.entity_of(r) in made]  # no hollow free ends on the copy
    assert editor.report.redundant == [] and editor.report.dof == 6  # the joints are implied by the Symmetries
    copy_line = next(c.refs[1] for c in s.constraints.values() if c.type == "symmetric" and c.refs[0] == ids[0])
    editor.set_selection([copy_line])
    editor.delete_selection()
    s = editor.sketch
    symmetries = [c for c in s.constraints.values() if c.type == "symmetric"]
    assert sorted(c.refs[0] for c in symmetries) == sorted(ids[1:])  # the other three pairs keep theirs (U36)
    assert editor.report.status == "ok" and editor.report.redundant == []


def test_a_mirrored_text_reads_flipped_and_an_ellipse_and_an_elliptical_arc_mirror_exactly():
    s = with_axis()
    s.add_text((10.0, 0.0), (40.0, 10.0), "JJ")  # T1
    s.add_ellipse((25.0, -20.0), 12.0, 6.0, 0.4)  # E1
    s.add_ellipse_arc((25.0, 25.0), 12.0, 6.0, 0.4, 0.2, 2.5)  # EA1
    editor, _session = make(s)
    before_dof = editor.report.dof
    assert editor.mirror(["T1", "E1", "EA1"], "L1"), editor.message
    s = editor.sketch
    pair = {c.refs[0]: s.entities[c.refs[1]] for c in s.constraints.values() if c.type == "symmetric"}
    text = pair["T1"]
    assert text.string == "JJ" and text.settings["flip_h"] is True  # a text as a text with Flip H (U37)
    assert math.dist(text.corner, (110.0, 0.0)) < 1e-9 and math.dist(text.opposite, (80.0, 10.0)) < 1e-9
    ellipse, arc = pair["E1"], pair["EA1"]
    assert math.dist(ellipse.center, (95.0, -20.0)) < 1e-9 and abs(ellipse.angle - (math.pi - 0.4)) < 1e-9
    assert math.dist(arc.start, mirror_x(s.entities["EA1"].end)) < 1e-9 and math.dist(arc.end, mirror_x(s.entities["EA1"].start)) < 1e-9
    assert editor.report.status == "ok" and editor.report.dof == before_dof and editor.report.redundant == []
