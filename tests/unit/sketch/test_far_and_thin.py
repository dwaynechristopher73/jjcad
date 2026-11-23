"""Item E23's faults, held in this process (the walk asks in a process of its own, which the mutation step does not
trace): a needle-thin ellipse's profile left out and the others kept, a spline through points too far apart for the
kernel, a drawing placed beyond the numbers a sketch holds, and a NUL in a path or a handle."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import pytest

from jjcad.core import schema
from jjcad.core.errors import code_of
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import Registry
from jjcad.core.session import Session
from jjcad.core.sketch import splines
from jjcad.core.sketch.dxf import read_dxf
from jjcad.core.sketch.imported import place
from jjcad.core.sketch.model import Sketch, SketchError
from jjcad.core.sketch.profiles import _needle, build_result, plane_from_params
from jjcad.core.sketch.solve import SolveReport
from jjcad.core.sketch.transform import Similarity

DATA = Path(__file__).resolve().parents[2] / "data"


@pytest.fixture(scope="module")
def registry():
    registry = Registry()
    manager = PluginManager(registry)
    assert len(manager.discover_builtin()) == 7  # the MCP add-on the seventh (item E8)
    yield registry
    manager.unload_all()


def test_a_needle_thin_ellipse_leaves_its_own_profile_out_and_keeps_the_others(caplog):
    """An ellipse 1e10 mm by 2e-6 mm is a line to the kernel (its shorter half-axis under the floating-point spacing
    at the longer's size); OCCT's face maker never returned on one 10 by 1e40 (item E23), so its region's face is not
    asked for, with a log line naming it. Its area, some 6e4 mm2, is under the circle's beside it, and regions are
    taken smallest first, so the circle's region comes after the needle's and keeps its profile. No command makes one
    since item E25 (it lies past the sketch's reach, the next test), so the guard is held here on the model itself."""
    sketch = Sketch()
    ellipse = sketch.add_ellipse((0.0, 0.0), 1e10, 2e-6, 0.0)
    sketch.add_circle((0.0, 500.0), 200.0)
    with caplog.at_level(logging.WARNING, logger="jjcad.core.sketch.profiles"):
        result = build_result("Sketch1", sketch, plane_from_params(sketch.plane, {}, "Sketch1"), SolveReport("ok", 0))
    assert result.profile_loops == [["C1"]], result.profile_loops
    said = f"Sketch1: the profile made of {ellipse.id} is left out: {ellipse.id} is an ellipse too thin for the geometry kernel to fill"
    assert said in [record.getMessage() for record in caplog.records], caplog.text


def test_a_needle_thin_ellipse_past_the_sketch_s_reach_is_refused_before_anything_changes(registry):
    """Item E25 (decision 365): the needle above is 1e10 mm long, past the 1e8 mm a sketch holds, so the Ellipse
    command refuses it up front with ``sketch.reach``, the sketch as it was."""
    session = Session(registry)
    assert session.execute("sketch.create", {"plane": "XY"}).ok
    made = session.execute("sketch.ellipse", {"points": [{"at": [0.0, 0.0]}, {"at": [1e10, 0.0]}, {"at": [0.0, 2e-6]}]})
    assert not made.ok and made.error.code == "sketch.reach", made
    assert made.error.message.startswith("E1's major radius of 10,000,000,000 mm is past the 100 km (1e8 mm)"), made.error.message
    assert session.active_sketch.sketch.entities == {} and session.document.features[0].params["entities"] == []


def test_an_ellipse_is_a_needle_from_the_floating_point_spacing_at_its_size_and_not_before():
    sketch = Sketch()
    at = sketch.add_ellipse((0.0, 0.0), 1.0, sys.float_info.epsilon, 0.0)
    over = sketch.add_ellipse((0.0, 0.0), 1.0, 2 * sys.float_info.epsilon, 0.0)
    assert _needle(at) and not _needle(over)
    assert not _needle(sketch.add_circle((0.0, 0.0), 1e-30)) and not _needle(None)


def test_a_spline_through_points_too_far_apart_for_the_kernel_is_refused_in_words():
    with pytest.raises(ValueError, match=r"^The spline cannot be fitted through these points$"):
        splines.interpolate([(1e50, 0.0), (10.0, 5.0), (20.0, 0.0)], False)


def test_a_drawing_placed_beyond_the_numbers_a_sketch_holds_is_refused_in_words():
    drawing = read_dxf(str(DATA / "block.dxf"))
    with pytest.raises(SketchError) as refused:
        place(Sketch(), drawing, Similarity(1e308, 0.0, False, (1e308, 0.0)))
    assert str(refused.value) == "block.dxf placed there would lie beyond the numbers a sketch can hold; give a smaller scale or a nearer place"
    assert code_of(refused.value) == "command.params.invalid"


@pytest.mark.parametrize("side", [1e100, 1.5e100])
def test_a_box_side_the_kernel_takes_as_infinite_is_refused_in_words(registry, side):
    """The review's blocker: OCCT takes a value as infinite from half its ``Precision::Infinite()`` (1e100), where
    ``BRep_Builder`` throws "Infinite parameter"; a side from there is refused before the kernel."""
    refused = Session(registry).execute("solid.box", {"length": side, "width": 10, "height": 10})
    assert not refused.ok and refused.error.code == "feature.refused", refused.error
    assert refused.error.message == f"Box1 (Box): Box length must be less than 1e+100 mm, which the geometry kernel takes as infinite; got {side:g}"


def test_an_ordinary_insert_whose_rebuild_the_kernel_fails_keeps_the_kernels_code(registry, tmp_path, monkeypatch):
    """The review's major 3: only a drawing placed far beyond any size the kernel makes is the insert's refusal; a
    kernel fault in an ordinary insert's rebuild stays a fault (``internal.kernel``), so it can still be found."""
    from OCP.Standard import Standard_Failure

    from jjcad.core.sketch import profiles

    session = Session(registry)
    for step, values in [["sketch.create", {"plane": "XY"}], ["sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [20.0, 0.0]}]}], ["sketch.finish", {}]]:
        assert session.execute(step, values).ok
    assert session.execute("sketch.export_svg", {"sketch": "Sketch1", "path": str(tmp_path / "a.svg")}).ok

    def fails(*_args, **_kwargs):
        raise Standard_Failure("planted")

    monkeypatch.setattr(profiles, "make_edge", fails)
    answer = session.execute("sketch.insert_svg", {"file": str(tmp_path / "a.svg"), "plane": "YZ"})
    assert not answer.ok and answer.error.code == "internal.kernel", answer.error


def test_the_region_splits_node_grid_keeps_its_cells_so_a_tie_goes_as_before():
    """The review's major 4: ``_Nodes.get`` answers the first node within the tolerance in cell order, so the grid's
    keys decide a tie; a point 0.75e-6 mm from two nodes goes to the one in its own cell."""
    from jjcad.core.sketch.regions import _Nodes

    nodes = _Nodes()
    assert (nodes.get((1.5e-6, 0.0)), nodes.get((0.0, 0.0)), nodes.get((0.75e-6, 0.0))) == (0, 1, 1)
    assert nodes.get((1e308, 0.0)) == 2  # a point far out has a cell too


def test_a_scale_factor_that_takes_the_geometry_past_a_float_is_refused_in_words(registry):
    """Item E23's round 1: a factor that would write infinity into the design is refused before the scale. The line
    lies 1e7 mm out (inside the sketch's reach, item E25; it lay 1e90 mm out before the reach) and the point is the
    origin, so the selection's own numbers decide (the point's alone do not: the mutation step's survivor at the number
    reader)."""
    session = Session(registry)
    assert session.execute("sketch.create", {"plane": "XY"}).ok
    assert session.execute("sketch.line", {"points": [{"at": [1e7, 0.0]}, {"at": [2e7, 0.0]}]}).ok
    assert session.execute("sketch.point", {"points": [{"at": [0.0, 0.0]}]}).ok
    refused = session.execute("sketch.scale", {"items": ["L1"], "point": "P1", "factor": 1e302})
    assert not refused.ok and refused.error.code == "sketch.scale.invalid", refused.error
    assert refused.error.message == "The scale factor takes the geometry beyond the numbers a sketch can hold"


@pytest.mark.parametrize("fmt", ["path", "handle"])
def test_a_nul_in_a_path_or_a_handle_is_refused_by_the_validator(fmt):
    field = {"type": "string", "format": fmt, "kinds": ["line"]} if fmt == "handle" else {"type": "string", "format": fmt}
    assert schema.validate("a\x00b", field, "x") == [f"x must be a {fmt}, not 'a\\x00b'"]
    assert schema.validate("a b", field, "x") == []
