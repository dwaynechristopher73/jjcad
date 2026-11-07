"""Region views and state checks of the hands-on scripts (Phase 2 chunk 6b item M-G, decision 216): a view is the
region its words are about, the widgets found by their geometry and stacked; a few whole-window sentinels per chunk; the
state dump's digest checked beside every view; a promote takes only a candidate read at full size and keeps the golden
it replaces until the planner chat's check (decision 209). Headless: no app, no screen."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))

from handson import regions, views  # noqa: E402

PROFILE = {"renderer": "NVIDIA", "screen": [1366, 768], "device_pixel_ratio": 1.0}


def _image(size=(60, 40), colour=(30, 30, 30), blob=None) -> Image.Image:
    image = Image.new("RGB", size, colour)
    for (x, y), c in (blob or {}).items():
        image.putpixel((x, y), c)
    return image


def _state(x: float = 10.0, path: str = r"C:\Temp\jjcad_handson_ab12\p2c5.jjcad") -> dict:
    return {
        "schema": "jjcad.state/1",
        "app": {"version": "0.1.0", "api": ""},
        "document": {"path": path, "modified": True, "display_unit": "mm"},
        "mode": "sketch",
        "sketch": {"entities": {"L1": {"type": "line", "points": {"start": [0.0, 0.0], "end": [x, 0.0]}}},
                   "solve": {"dof": 2, "constrained": {"L1": False}, "probe_complete": True}},
    }  # fmt: skip


ALWAYS = ("canvas", "command", "parameters", "command_line", "status")


def test_a_view_takes_the_parts_a_step_works_in_always_and_the_others_its_words_name():
    """M-G's conversion run: 40-odd views named a dialog's row ("Objects '1 selected'"), the strip's field or the canvas
    in words no list foresaw, so the canvas, the Command panel, the table, the strip and the status bar are always in
    (each when on the screen); the words add the app bar, the toolbar row, the Browser, the palette and the timeline."""
    assert regions.regions_for("B clicked: Objects '1 selected', B in the selection colour.") == ALWAYS
    assert regions.regions_for("Esc: only K left; nothing patterned.") == ALWAYS
    assert regions.regions_for("Ctrl+Z: Sketch1 gone from the Browser, Sketches (0), the status bar's label empty.") == ("browser", *ALWAYS)
    assert regions.regions_for("T: Trim's button lit in the Sketch row.") == ("toolbar", *ALWAYS)
    assert regions.regions_for("A row clicked, then L: Line starts and no cell editor opens.") == ("toolbar", *ALWAYS)
    assert regions.regions_for("Ctrl+Z again: the row reads 'Units: mm' again.") == ("browser", *ALWAYS)
    assert regions.regions_for("Show Profile unticked in the palette; the timeline's marker") == ("canvas", "palette", *ALWAYS[1:4], "timeline", "status")
    assert regions.regions_for("Change Parameters open: the right column wider, the canvas narrower.") == ("window",)
    assert regions.regions_for("") == ALWAYS


def test_each_chunk_keeps_a_few_whole_window_sentinels_that_are_real_views():
    names = set(json.loads((REPO / "tools" / "handson" / "goldens.json").read_text(encoding="utf-8")))
    for chunk in ("p2c1", "p2c2", "p2c3", "p2c4", "p2c5", "p2c6", "p2c6b"):
        sentinels = regions.SENTINELS[chunk]
        assert 2 <= len(sentinels) <= 4, chunk
        assert all(f"{chunk}.{view}" in names for view in sentinels), (chunk, sentinels)
        assert regions.is_sentinel(chunk, sentinels[0]) and not regions.is_sentinel(chunk, "step_99_none")


def test_the_regions_are_cut_out_and_stacked_in_order_with_their_masks_moved():
    shot = Image.new("RGB", (100, 80), (0, 0, 0))
    shot.paste((200, 0, 0), (10, 10, 40, 30))  # the canvas, 30 x 20 at (10, 10) of the shot
    shot.paste((0, 0, 200), (0, 70, 100, 80))  # the status bar along the bottom
    origin = (500, 300)  # the window's place on the screen
    picture, masks, layout = regions.compose(
        shot,
        origin,
        [("canvas", (510, 310, 30, 20)), ("status", (500, 370, 100, 10)), ("browser", (900, 900, 10, 10))],
        masks=[(515, 312, 5, 4), (495, 371, 20, 3)],
    )
    assert picture.size == (100, 20 + regions.GAP + 10)
    assert layout == [("canvas", (0, 0, 30, 20)), ("status", (0, 20 + regions.GAP, 100, 10))]  # the browser, off the shot, left out
    assert picture.getpixel((5, 5)) == (200, 0, 0) and picture.getpixel((50, 30)) == (0, 0, 200)
    assert picture.getpixel((60, 5)) == regions.BACKGROUND and picture.getpixel((50, 21)) == regions.BACKGROUND
    assert masks == [(5, 2, 5, 4), (0, 29, 15, 3)]  # the second mask clipped to the status bar
    whole, _masks, whole_layout = regions.compose(shot, origin, [])
    assert whole is shot and whole_layout == [("window", (0, 0, 100, 80))]


def test_the_state_digest_keeps_what_the_run_fixes_and_compares_within_its_tolerance():
    digest = regions.digest(_state())
    assert "app" not in digest and digest["document"]["path"] == "p2c5.jjcad" and "probe_complete" not in digest["sketch"]["solve"]
    assert digest["sketch"]["solve"]["constrained"] == {"L1": False}
    stopped = _state()
    stopped["sketch"]["solve"]["probe_complete"] = False
    assert "constrained" not in regions.digest(stopped)["sketch"]["solve"]
    assert regions.digest(None) is None
    assert regions.differences(regions.digest(_state(10.0)), regions.digest(_state(10.00001, path="D:/x/p2c5.jjcad"))) == []
    assert regions.differences(regions.digest(_state(10.0)), regions.digest(_state(12.5))) == ["sketch.entities.L1.points.end[0]: 10.0 -> 12.5"]
    gone = regions.digest(_state())
    del gone["sketch"]["entities"]["L1"]
    (line,) = regions.differences(regions.digest(_state()), gone)
    assert line.startswith("sketch.entities.L1: {'type': 'line'") and line.endswith("... -> (none)"), line


def test_a_probe_stopped_on_its_time_budget_on_either_side_is_no_state_difference():
    """M-G review, major 1: the probe's budget is wall-clock, so one run may finish it and the next not."""
    complete, stopped = regions.digest(_state()), _state()
    stopped["sketch"]["solve"]["probe_complete"] = False
    assert regions.differences(complete, regions.digest(stopped)) == [] and regions.differences(regions.digest(stopped), complete) == []
    other = _state()
    other["sketch"]["solve"]["constrained"] = {"L1": True}
    assert regions.differences(complete, regions.digest(other)) == ["sketch.solve.constrained.L1: False -> True"]


def test_the_dump_s_and_the_file_s_schema_numbers_are_left_out_of_the_state():
    """M-G review, major 2: a file-format bump would otherwise fail every view that holds a document."""
    base, newer = _state(), _state()
    base["document"]["file_schema"], newer["document"]["file_schema"], newer["schema"] = 9, 10, "jjcad.state/2"
    assert "schema" not in regions.digest(base) and "file_schema" not in regions.digest(base)["document"]
    assert regions.differences(regions.digest(base), regions.digest(newer)) == []


def test_a_number_written_as_text_is_compared_within_the_tolerance():
    """M-G review, note 4: a dimension with no expression dumps its value as text (``repr``)."""
    assert regions.differences({"expression": "45.000000001"}, {"expression": "45.0"}) == []
    assert regions.differences({"expression": "45.1"}, {"expression": "45.0"}) == ["expression: '45.1' -> '45.0'"]


def test_a_view_whose_state_differs_fails_and_one_approved_as_a_whole_window_is_new(tmp_path):
    store, pending, manifest = tmp_path / "store", tmp_path / "pending", tmp_path / "goldens.json"
    kw = {"store": store, "pending": pending, "manifest": manifest}
    name = "p2c5.step_01_line"
    (store / "p2c5").mkdir(parents=True)
    _image().save(store / "p2c5" / "step_01_line.png")
    views.save_manifest({name: {"sha256": views.sha256(store / "p2c5" / "step_01_line.png"), "profile": PROFILE}}, manifest)
    old = views.check_view("p2c5", "step_01_line", _image(), PROFILE, state=regions.digest(_state()), **kw)
    assert old.state == "NEW-VIEW" and "whole window" in old.reason, old
    assert json.loads((pending / name / "state.json").read_text(encoding="utf-8"))["document"]["path"] == "p2c5.jjcad"
    views.record_readings({name: {"verdict": "PASS", "words": "a line 10 mm long"}}, pending)
    views.promote([name], False, pending, store, manifest, reviewed={name: views.sha256(pending / name / "after.png")}, today="2026-11-07")
    entry = views.load_manifest(manifest)[name]
    assert entry["capture"] == regions.CAPTURE and entry["state_sha256"] == views.sha256(store / "p2c5" / "step_01_line.state.json")
    assert views.check_view("p2c5", "step_01_line", _image(), PROFILE, state=regions.digest(_state()), **kw).state == "PASS"
    moved = views.check_view("p2c5", "step_01_line", _image(), PROFILE, state=regions.digest(_state(12.5)), **kw)
    assert moved.state == "FAIL" and "the state differs from the approved one: sketch.entities.L1.points.end[0]: 10.0 -> 12.5" in moved.reason, moved
    assert {"before.state.json", "state.json", "after.png", "before.png"} <= {p.name for p in (pending / name).iterdir()}
    (store / "p2c5" / "step_01_line.state.json").write_text("{}", encoding="utf-8")  # not the approved state
    assert views.check_view("p2c5", "step_01_line", _image(), PROFILE, state=regions.digest(_state()), **kw).state == "NEW-VIEW"


def test_a_promote_takes_only_a_view_read_pass_and_keeps_the_golden_it_replaces(tmp_path):
    store, pending, manifest = tmp_path / "store", tmp_path / "pending", tmp_path / "goldens.json"
    kw = {"store": store, "pending": pending, "manifest": manifest}
    name = "p2c6b.step_04_prompt"

    def candidate(colour):
        views.check_view("p2c6b", "step_04_prompt", _image(colour=colour), PROFILE, state=regions.digest(_state()), **kw)
        return {name: views.sha256(pending / name / "after.png")}

    reviewed = candidate((30, 30, 30))
    with pytest.raises(SystemExit, match="no full-size reading of this picture is recorded"):
        views.promote([name], False, pending, store, manifest, reviewed=reviewed)
    views.record_readings({name: {"verdict": "DOUBT", "words": "the prompt cut short?"}}, pending)
    with pytest.raises(SystemExit, match=r"only a view read PASS; not so for: p2c6b.step_04_prompt \(DOUBT\)"):
        views.promote([name], False, pending, store, manifest, reviewed=reviewed)
    with pytest.raises(SystemExit, match="a verdict .* and its words"):
        views.record_readings({name: {"verdict": "PASS", "words": " "}}, pending)
    views.record_readings({name: {"verdict": "pass", "words": "the prompt whole"}}, pending)
    views.promote([name], False, pending, store, manifest, reviewed=reviewed, today="2026-11-06")
    first_sha = views.load_manifest(manifest)[name]["sha256"]
    assert views.kept(store) == {}

    reviewed = candidate((90, 90, 90))  # a changed view: FAIL, read, promoted over the first
    views.record_readings({name: {"verdict": "PASS", "words": "the prompt in the new grey"}}, pending)
    _image(colour=(1, 2, 3)).save(pending / name / "after.png")  # changed after its reading
    with pytest.raises(SystemExit, match="no full-size reading"):
        views.promote([name], False, pending, store, manifest, reviewed={name: views.sha256(pending / name / "after.png")})
    reviewed = candidate((90, 90, 90))
    views.record_readings({name: {"verdict": "PASS", "words": "the prompt in the new grey"}}, pending)
    views.promote([name], False, pending, store, manifest, reviewed=reviewed, today="2026-11-07")
    ledger = views.kept(store)
    assert list(ledger) == [name] and ledger[name][0]["sha256"] == first_sha and ledger[name][0]["replaced_on"] == "2026-11-07"
    kept_picture = store / views.KEPT / ledger[name][0]["file"]
    assert kept_picture.is_file() and Image.open(kept_picture).getpixel((0, 0)) == (30, 30, 30)
    assert (store / views.KEPT / ledger[name][0]["state"]).is_file()
    assert Image.open(store / "p2c6b" / "step_04_prompt.png").getpixel((0, 0)) == (90, 90, 90)
    with pytest.raises(SystemExit, match="no kept golden for: p2c6b.step_99"):
        views.checked(["p2c6b.step_99"], False, store)
    assert views.checked([], True, store) == [name]
    assert views.kept(store) == {} and not kept_picture.exists()
