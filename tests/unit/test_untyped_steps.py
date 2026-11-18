"""The guard on edits made outside a command's ``execute`` in the UI tests (Phase 2.5 item E5f; ``tests/untyped_steps.py``)
and the replay check's replay of a new design from its start (``tests/replay_parity.py``)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from jjcad.api import AddFeature
from jjcad.core import journal as journal_module
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session
from jjcad.plugins.solid.features import BoxFeature
from tests import replay_parity, untyped_steps


REPO = Path(__file__).resolve().parents[2]


@pytest.fixture
def session(monkeypatch, tmp_path):
    monkeypatch.setattr(replay_parity, "compared", [])
    monkeypatch.setattr(replay_parity, "not_compared", {})
    monkeypatch.setattr(untyped_steps, "seen", {})
    monkeypatch.setattr(untyped_steps, "places", {})
    monkeypatch.delenv("JJCAD_UNTYPED_STEPS", raising=False)
    global_registry.clear()
    manager = PluginManager(global_registry)
    for name in ("solid", "sketch", "design", "shell"):
        manager.load(f"jjcad.plugins.{name}", "builtin")
    yield Session(global_registry)
    manager.unload_all()
    global_registry.clear()


def by_hand(session: Session) -> None:
    session.push(AddFeature(session.document, BoxFeature("Box9", {"length": 5, "width": 5, "height": 5})))


def test_an_edit_outside_execute_fails_a_test_not_on_the_list_and_is_counted_for_one_on_it(session):
    # each test has its own watch, as each UI test's fixture has its own monkeypatch
    with (
        pytest.MonkeyPatch.context() as patch,
        pytest.raises(untyped_steps.UntypedStep, match=r"t::plain made an edit outside a command's execute \(a step pushed: Add Box9\)"),
    ):
        with untyped_steps.watching("t::plain", patch, allowed=set()):
            assert session.execute("solid.box", {}).ok  # typed: watched and let through
            by_hand(session)
    with pytest.MonkeyPatch.context() as patch, pytest.raises(untyped_steps.UntypedStep, match="the design marked changed with no step"):
        with untyped_steps.watching("t::marks", patch, allowed=set()):
            session.mark_dirty()
    with pytest.MonkeyPatch.context() as patch, untyped_steps.watching("t::listed", patch, allowed={"t::listed"}) as made:
        by_hand(session)
    assert made == ["a step pushed: Add Box9"] and untyped_steps.seen == {"t::listed": made}
    with (
        pytest.MonkeyPatch.context() as patch,
        pytest.raises(untyped_steps.UntypedStep, match="is on tests/ui/untyped_steps.txt and made no edit outside execute"),
    ):
        with untyped_steps.watching("t::mended", patch, allowed={"t::mended"}):
            assert session.execute("solid.box", {}).ok
    held = session.hold("sketch.create", {"plane": "XY"})  # a held command and its quiet lines are the operation's own
    with pytest.MonkeyPatch.context() as patch, untyped_steps.watching("t::held", patch, allowed=set()):
        with held.quietly():
            assert session.execute("sketch.finish", {}).ok
        assert held.withdraw()


def test_every_listed_test_carries_its_reason_in_one_line():
    # decision 346: a test stays on the list only for a written reason, one line beside its name
    reasons = untyped_steps.entries()
    print(f"\nuntyped steps: {len(reasons)} UI test(s) listed, {sum(1 for r in reasons.values() if r)} with a reason")
    bare = sorted(test for test, reason in reasons.items() if len(reason.split()) < 4)
    assert not bare, f"{len(bare)} listed test(s) carry no reason beside their name (decision 346), the first: {bare[:3]}"


def test_an_update_takes_off_what_ran_clean_and_keeps_the_others_reasons(tmp_path, monkeypatch):
    listing = tmp_path / "untyped_steps.txt"
    listing.write_text("# head\nt::a  # its reason a\nt::b  # its reason b\nt::c  # its reason c\n", encoding="utf-8")
    monkeypatch.setattr(untyped_steps, "LIST", listing)
    monkeypatch.setattr(untyped_steps, "REPORT", tmp_path / "untyped_steps.json")
    monkeypatch.setattr(untyped_steps, "seen", {"t::a": ["a step pushed: X"]})
    monkeypatch.setattr(untyped_steps, "places", {"t::a": ["ui/test_x.py:12"]})
    monkeypatch.setattr(untyped_steps, "ran", {"t::a", "t::b"})  # t::c not run: it stays
    monkeypatch.setenv("JJCAD_UNTYPED_STEPS", "update")
    assert untyped_steps.summary() == "untyped steps: 2 UI test(s) listed (was 3); 1 made an edit outside execute this run"
    assert listing.read_text(encoding="utf-8") == "# head\nt::a  # its reason a\nt::c  # its reason c\n"
    assert untyped_steps.entries() == {"t::a": "its reason a", "t::c": "its reason c"}
    report = json.loads((tmp_path / "untyped_steps.json").read_text(encoding="utf-8"))
    assert report == {"t::a": {"edits": ["a step pushed: X"], "lines": ["ui/test_x.py:12"]}}


def test_geometry_added_on_the_editor_and_taken_into_the_next_typed_command_fails_the_test(session):
    # E5f's review, major 3: four lines added on the working copy were committed by a typed construction line as its own
    assert session.execute("sketch.create", {"plane": "XY"}).ok
    with pytest.MonkeyPatch.context() as patch, untyped_steps.watching("t::plain", patch, allowed=set()):
        assert session.execute("sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [20.0, 0.0]}]}).ok  # typed: let through
    session.active_sketch.sketch.add_line((0.0, 5.0), (20.0, 5.0))  # on the editor, not committed
    with (
        pytest.MonkeyPatch.context() as patch,
        pytest.raises(untyped_steps.UntypedStep, match=r"t::swept made an edit outside a command's execute \(the open sketch edited outside a command before sketch.line"),
    ):
        with untyped_steps.watching("t::swept", patch, allowed=set()):
            session.execute("sketch.line", {"points": [{"at": [0.0, 10.0]}, {"at": [20.0, 10.0]}]})


def untyped_labels(session: Session) -> list[str]:
    return [part.get("label") for line in session.journal.lines() for part in [line, *line.get("steps", [])] if part.get("untyped")]


def test_an_undo_that_takes_away_the_sketch_being_edited_leaves_it_with_no_window_as_with_one_and_no_untyped_line(session):
    # with no window, Undo of the sketch's creation left the session in the sketch, its feature gone; the window's
    # controller left it on "history", after the undo had run, and the record wrote that as a step outside execute
    assert session.execute("sketch.create", {"plane": "XY"}).ok and session.mode == "sketch"
    mark = replay_parity.begin(session)
    assert session.execute("edit.undo").ok
    assert session.mode == "" and session.active_sketch is None and not session.document.features
    assert session.execute("edit.redo").ok and [f.name for f in session.document.features] == ["Sketch1"] and session.mode == ""
    assert untyped_labels(session) == [] and replay_parity.end(session, mark, "t::undo_alone", known=set()) == "compared"

    def as_the_window(event: str) -> None:  # the sketch controller: on "history", leave a sketch whose feature went
        editor = session.active_sketch
        if event == "history" and editor is not None and editor.feature not in session.document.features:
            editor.leave()
            session.set_mode("")

    session.subscribe(as_the_window)
    assert session.execute("sketch.edit", {"sketch": "Sketch1"}).ok and session.mode == "sketch"
    assert session.execute("edit.undo").ok  # entering the sketch is no step: the undo takes Sketch1 away
    assert session.mode == "" and not session.document.features
    assert untyped_labels(session) == [], untyped_labels(session)


def test_a_move_inside_a_move_keeps_the_outer_moves_sketch_leave_its_own_until_it_ends(session):
    # step 2a's survivors (journal.py, Journal.moving): the count, not a flag; the review's note 1: only a sketch left
    assert session.execute("sketch.create", {"plane": "XY"}).ok
    editor = session.active_sketch
    with session.journal.moving():
        with session.journal.moving():
            pass
        session.set_mode("")  # still inside the outer move: the move's own
        session.mark_dirty()  # any other note is written, a move or not
    assert untyped_labels(session) == ["Change with no undo step"]
    session.set_mode("sketch", editor)
    session.set_mode("")  # after it: a sketch left outside execute, as before
    assert untyped_labels(session) == ["Change with no undo step", "Edit Sketch1", "Leave the sketch"]


def test_an_edit_that_changes_nothing_after_a_held_command_goes_with_it_when_it_is_withdrawn(session):
    # step 2a's survivor (journal.py, end_command): Finish Sketch on the held sketch keeps no line of its own
    held = session.hold("sketch.create", {"plane": "XY"})
    assert session.execute("sketch.finish", {}).ok and session.mode == ""
    assert held.withdraw() and not session.document.features
    assert [line for line in session.journal.lines() if "journal" not in line] == []


def test_a_held_step_that_is_neither_the_last_nor_the_next_redo_is_not_withdrawn(session):
    # step 2a's survivor (session.py, Held.withdraw): undone, then pushed out of the redo list by another held step
    first = session.hold("solid.box", {})
    assert session.execute("edit.undo").ok and not session.document.features
    second = session.hold("solid.box", {"length": 5})
    assert second.step is not None and len(session.document.features) == 1
    assert first.withdraw() is False and len(session.document.features) == 1


def test_a_palette_option_given_to_a_held_preview_sketch_goes_with_it_and_its_withdraw_leaves_no_step(session):
    # E5f's review, the blocker (Confirm row DX23): the option kept the held sketch, and Cancel left two steps
    before = session.dirty
    held = session.hold("sketch.create", {"plane": "XY"})
    assert session.execute("sketch.option", {"option": "grid", "value": False}).ok and not held.written
    with held.quietly():
        assert session.execute("sketch.finish", {}).ok
    assert held.withdraw() and not session.document.features
    assert session.undo.labels() == ([], []) and session.dirty == before
    assert [line for line in session.journal.lines() if "journal" not in line] == []


def test_a_typed_insert_gives_its_new_sketch_the_palette_options_it_is_handed(session):
    # E5f's review, the blocker (X7): OK hands the preview sketch's options to the insert, which is the one step
    flag = REPO / "tests" / "data" / "insert_flag.svg"
    result = session.execute("sketch.insert_svg", {"file": str(flag), "plane": "XY", "options": {"grid": False, "show_points": False}})
    assert result.ok, result.error
    (feature,) = session.document.features
    assert feature.params["options"]["grid"] is False and feature.params["options"]["show_points"] is False
    assert feature.params["options"]["show_profile"] is True and session.undo.labels() == (["Insert SVG"], [])
    refused = session.execute("sketch.insert_svg", {"file": str(flag), "plane": "XY", "options": {"colour": True}})
    assert not refused.ok and refused.error.code == "command.params.invalid"
    outside = session.execute("sketch.insert_svg", {"file": str(flag), "plane": "XZ", "options": {"show_dimensions_outside": True}})
    assert outside.ok and session.document.features[-1].params["options"]["show_dimensions_outside"] is True  # the eighth
    bracket = REPO / "tests" / "data" / "r12_bracket.dxf"
    per_layer = session.execute("sketch.insert_dxf", {"file": str(bracket), "plane": "YZ", "mode": "per_layer", "options": {"grid": False}})
    assert per_layer.ok and len(per_layer.value["sketches"]) >= 2, per_layer.error  # One Sketch per Layer: each takes them
    made = [f for f in session.document.features if f.name in per_layer.value["sketches"]]
    assert all(f.params["options"]["grid"] is False for f in made) and len(made) == len(per_layer.value["sketches"])
    assert session.execute("sketch.edit", {"sketch": session.document.features[0].name}).ok
    into = session.execute("sketch.insert_svg", {"file": str(flag), "options": {"grid": False}})  # no plane: no new sketch
    assert not into.ok and into.error.code == "command.params.invalid" and "plane" in into.error.message, into.error


def test_a_held_step_undone_then_pushed_off_the_redo_list_is_written_with_its_undo(session):
    # E5f's review, major 2: the record held the first box with no undo, which the design never kept (its name taken)
    session.hold("solid.box", {})
    assert session.execute("edit.undo").ok
    assert session.execute("solid.box", {"length": 5}).ok
    lines = [line for line in session.journal.lines() if "journal" not in line]
    assert [line["command"] for line in lines] == ["solid.box", "edit.undo", "solid.box"] and lines[1]["undoes"] == lines[0]["seq"]
    replica = Session(session.registry)
    journal_module.replay(replica, lines)
    assert [f.name for f in replica.document.features] == [f.name for f in session.document.features] == ["Box2"]


def test_a_new_design_whose_fixtures_typed_steps_came_before_the_test_is_replayed_from_its_start(session):
    assert session.execute("solid.box", {}).ok  # a fixture's step, before the test's body
    mark = replay_parity.begin(session)
    assert mark.from_start and not mark.why_not
    assert session.execute("solid.box", {"length": 5}).ok and session.execute("edit.undo").ok and session.execute("edit.undo").ok
    assert replay_parity.end(session, mark, "tests/ui/test_x.py::test_from_start", known=set()) == "compared"
    by_hand(session)
    untyped = replay_parity.begin(session)
    assert replay_parity.end(session, untyped, "tests/ui/test_x.py::test_untyped_start", known=set()) == "untyped"
