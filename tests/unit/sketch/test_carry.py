"""The files that carry a built sketch from a worker to the app (Phase 2.5 item E28; ``core.sketch.carry``): how they are
cut, what they share on arrival and what the reading tells of itself. That a carried build is the build made here is
``test_insert_job.py``'s.

The parts are small because the app reads them on a job's thread and every load holds Python's lock: one part is the
longest the window can be made to stand by it.
"""

from __future__ import annotations

import dataclasses
import io
import json
import math
import pickle
from pathlib import Path

import pytest
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopExp import TopExp_Explorer

from jjcad.core.sketch import carry
from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.profiles import build_result, origin_plane
from jjcad.core.sketch.regions import Cycle
from jjcad.core.sketch.solve import solve_sketch


def plate():
    """A plate of 60 by 40 with two round holes, half an ellipse closed by a line beside it (a 2D curve in the split) and
    a line that bounds nothing: four regions, nine edges."""
    sketch = Sketch()
    corners = [(0.0, 0.0), (60.0, 0.0), (60.0, 40.0), (0.0, 40.0)]
    for a, b in zip(corners, corners[1:] + corners[:1], strict=True):
        sketch.add_line(a, b)
    sketch.add_circle((15.0, 20.0), 5.0)
    sketch.add_circle((45.0, 20.0), 5.0)
    sketch.add_ellipse_arc((100.0, 20.0), 20.0, 8.0, 0.0, 0.0, math.pi)
    sketch.add_line((80.0, 20.0), (120.0, 20.0))
    sketch.add_line((70.0, 0.0), (80.0, 10.0))
    params = sketch.to_params()
    solved = Sketch.from_params(params)
    return build_result("Sketch1", solved, origin_plane("XY"), solve_sketch(solved, keep_sides=True)), params


def edges_in(shape) -> int:
    explorer, count = TopExp_Explorer(shape, TopAbs_EDGE), 0
    while explorer.More():
        count += 1
        explorer.Next()
    return count


def ops_in(folder) -> list[tuple[str, str, object]]:
    """Every op the parts hold, each shape and curve a stand-in."""
    manifest = json.loads((folder / carry.MANIFEST).read_text(encoding="utf-8"))
    found = []
    for name in manifest["parts"]:
        data = (folder / name).read_bytes()
        stream = io.BytesIO(data)
        while stream.tell() < len(data):
            found.append(carry._Reader(stream, [None] * 10_000, [None] * 10_000).load())
    return found


def test_a_long_list_is_cut_at_two_thousand_items_and_the_splits_at_twenty_thousand_points():
    """The sizes measured (S353): 2,000 items, or 20,000 polygon points and pieces of cycles, are a few milliseconds' load."""
    for count, sizes in ((4_000, [2_000, 2_000]), (4_001, [2_000, 2_000, 1]), (3, [3]), (0, [0])):
        cut = carry._sliced("p", "entities", list(range(count)))
        assert [len(items) for _op, _field, items in cut] == sizes and {(op, field) for op, field, _items in cut} == {("plist", "entities")}
        assert [item for _op, _field, items in cut for item in items] == list(range(count))
    table = {f"L{n}": True for n in range(2_500)}
    cut = carry._sliced("r", "constrained", table)
    assert [(op, len(items)) for op, _field, items in cut] == [("rdict", 2_000), ("rdict", 500)]
    assert dict(item for _op, _field, items in cut for item in items) == table
    assert carry._sliced("r", "dof", 4) == [("rset", "dof", 4)]
    # a cycle weighs its polygon's points, its pieces and one: five of 4,999 pass 20,000, four do not
    cycles = [Cycle([], [(0.0, 0.0)] * 4_998, 0.0, "L1", frozenset()) for _n in range(6)]
    assert [len(items) for _op, _field, items in carry._sliced("", "cycles", cycles)] == [5, 1]
    assert carry.PART_BYTES == 1 << 20


def test_every_long_list_of_a_build_goes_in_parts_and_nothing_goes_twice(tmp_path, monkeypatch):
    """With parts of three items: no op of the plate's carry holds more than three of anything (the params' lists, the
    report's table of each curve, the edges), one long field after another, and no field is written whole twice."""
    result, params = plate()
    monkeypatch.setattr(carry, "PART", 3)
    monkeypatch.setattr(carry, "PART_WEIGHT", 100)
    monkeypatch.setattr(carry, "PART_BYTES", 200)
    folder = tmp_path / "the job's" / "sketch0"  # made with the folder above it
    carry.write_result(result, params, folder)
    ops = ops_in(folder)
    for op, field, value in ops:
        if op.endswith(("list", "dict")):
            assert len(value) <= 3 or field in ("cycles", "regions"), f"{op} {field} holds {len(value)}"
    (report,) = [value for op, field, value in ops if (op, field) == ("set", "report")]
    assert len(result.report.constrained) == 9 and report.constrained == {}, "the report's table went whole, in one op"
    assert sum(len(value) for op, field, value in ops if (op, field) == ("rdict", "constrained")) == 9
    assert sum(len(value) for op, field, value in ops if (op, field) == ("plist", "entities")) == 9
    whole = [field for op, field, _value in ops if op == "set"]
    assert sorted(whole) == sorted(set(whole)), "a field went twice"
    back, back_params = carry.read_result(folder)
    assert back_params == params and back.report.constrained == result.report.constrained and back.profile_names.ids() == result.profile_names.ids()


def test_a_carried_build_shares_what_the_build_shared(tmp_path):
    """A region holds its cycles' own lists, here and on arrival: copies of them would double what a large text's split
    takes. The compound holds every edge, the one that bounds nothing too."""
    result, params = plate()
    carry.write_result(result, params, tmp_path / "c")
    back, _params = carry.read_result(tmp_path / "c")
    assert edges_in(back.compound) == edges_in(result.compound) == 9
    assert [len(region.holes) for region in back.regions] == [len(region.holes) for region in result.regions] and max(len(r.holes) for r in back.regions) == 2
    lists, polygons = {id(cycle.edges) for cycle in back.cycles}, {id(cycle.polygon) for cycle in back.cycles}
    for region in back.regions:
        assert id(region.boundary) in lists and id(region.polygon) in polygons, "a region's outline is a copy"
        assert all(id(hole) in lists for hole in region.holes) and all(id(polygon) in polygons for polygon in region.hole_polygons), "a hole is a copy"


def test_a_region_whose_lists_are_no_cycles_goes_whole(tmp_path):
    result, params = plate()
    own = result.regions[0] = dataclasses.replace(result.regions[0], boundary=list(result.regions[0].boundary))
    carry.write_result(result, params, tmp_path / "c")
    back, _params = carry.read_result(tmp_path / "c")
    assert back.regions[0].polygon == own.polygon and back.regions[0].area == own.area
    assert [edge.entity_id for edge in back.regions[0].boundary] == [edge.entity_id for edge in own.boundary]


def test_the_reading_tells_how_far_it_is_and_what_it_reads(tmp_path):
    """The words the status bar shows while the build comes back, the fraction rising at every step to one."""
    result, params = plate()
    written: list[tuple[float, str]] = []
    carry.write_result(result, params, tmp_path / "c", lambda part, words: written.append((part, words)))
    assert written[-1] == (1.0, "writing the sketch")
    told: list[tuple[float, str]] = []
    carry.read_result(tmp_path / "c", lambda part, words: told.append((part, words)))
    parts = [part for part, _words in told]
    assert parts == sorted(set(parts)) and 0.0 < parts[0] < 0.5 and parts[-1] == 1.0
    assert list(dict.fromkeys(words for _part, words in told)) == [
        "reading the sketch's shapes",
        "reading the sketch's curves",
        "reading the sketch",
        "making the sketch",
    ]


def test_a_part_that_is_none_of_a_carrys_own_is_refused_in_words(tmp_path):
    result, params = plate()
    carry.write_result(result, params, tmp_path / "c")
    part = tmp_path / "c" / json.loads((tmp_path / "c" / carry.MANIFEST).read_text(encoding="utf-8"))["parts"][-1]
    kept = part.read_bytes()
    for op, words in ((("odd", "x", 1), "a carried sketch holds an unknown part odd"), (io.StringIO("x"), "a carried sketch holds no _io.StringIO")):
        part.write_bytes(kept + pickle.dumps(op))
        with pytest.raises(pickle.UnpicklingError) as caught:
            carry.read_result(tmp_path / "c")
        assert str(caught.value) == words


def test_an_open_sketchs_params_go_in_parts_and_come_back_the_params_they_were(tmp_path, monkeypatch):
    """Every list, one with nothing in it among them, its members in their order; the members settled at the call, and a
    step after each part, which may stop the writing."""
    monkeypatch.setattr(carry, "PART", 3)
    sketch, path = Sketch({"kind": "origin", "name": "XZ"}), tmp_path / "open.pickle"
    for n in range(7):
        line = sketch.add_line((10.0 * n, 0.0), (10.0 * n + 5.0, 1.0 / 3.0))
        if n < 3:
            sketch.add_constraint("fix", [line.id])
    sketch.options["show_points"] = False
    params, steps = sketch.to_params(), []
    given = carry.params_in_parts(sketch)
    sketch.add_line((0.0, 50.0), (5.0, 50.0))
    carry.write_params(given, path, lambda: steps.append(1))
    back = carry.read_params(path)
    assert back == params and list(back) == list(params) and back["dimensions"] == []
    assert len(steps) == 3 + 1 + 1 + 3, "seven entities in three parts, three constraints in one, no dimension in one, three other values"

    class Stopped(Exception):
        pass

    def stop() -> None:
        raise Stopped

    with pytest.raises(Stopped):
        carry.write_params(carry.params_in_parts(sketch), path, stop)


def test_a_file_in_the_params_place_that_would_make_something_else_is_not_loaded(tmp_path):
    path = tmp_path / "open.pickle"
    path.write_bytes(pickle.dumps(("set", "plane", Path("x"))))
    with pytest.raises(pickle.UnpicklingError):
        carry.read_params(path)
