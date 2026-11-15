"""The record of commands (Phase 2.5 item E3b; API 1.23): each committed step is one JSON line in JJ CAD's own folder;
``history.list`` and ``history.diff`` read it; a replay of it on a new design gives the same state."""

from __future__ import annotations

import json
import os
import re
from types import SimpleNamespace
from datetime import datetime
from pathlib import Path

import pytest

from jjcad import api
from jjcad.api import AddFeature, JournalError, SetParameterExpression
from jjcad.core import journal, schema, state
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session
from jjcad.plugins.solid.features import BoxFeature

EDGE = "E:Box1:front|Box1:top"
BOX = {"length": 40, "width": 20, "height": 10}
NOTHING = {"added": [], "removed": [], "modified": []}


@pytest.fixture
def session():
    global_registry.clear()
    manager = PluginManager(global_registry)
    for name in ("solid", "sketch", "query", "design"):
        manager.load(f"jjcad.plugins.{name}", "builtin")
    yield Session(global_registry)
    manager.unload_all()
    global_registry.clear()


def ok(result):
    assert result.ok and result.error is None, result.error
    return result


def steps_of(session) -> list[dict]:
    """The record as it is on disk, without its header."""
    return [line for line in session.journal.lines() if "journal" not in line]


def dump(session) -> str:
    """The state dump and everything a save would write."""
    return state.dumps(api.state_dump(session)) + json.dumps(session.document.serialize(), sort_keys=True)


def three_commands(session) -> None:
    ok(session.execute("solid.box", BOX))
    ok(session.execute("solid.fillet", {"body": "Body1", "edges": [EDGE], "radius": "2 mm"}, source="script"))
    ok(session.execute("parameters.set", {"name": "R", "expression": "3"}, source="mcp:claude"))


def test_the_record_lists_every_committed_command_with_its_id_values_and_the_changed_ids(session):
    assert session.journal.lines() == [] and session.journal.path is None, "a design with no step has no record file yet"
    three_commands(session)
    header, *steps = session.journal.lines()
    assert (header["seq"], header["journal"], header["app"], header["design"]) == (
        0,
        "jjcad.journal/1",
        api.state_dump(session)["app"]["version"],
        {"start": "new", "path": None, "unit": "mm"},
    )
    assert [(s["seq"], s["source"], s["command"], s["version"], s["ok"], s["error"], s["undo_depth"]) for s in steps] == [
        (1, "user", "solid.box", 1, True, None, 1),
        (2, "script", "solid.fillet", 1, True, None, 2),
        (3, "mcp:claude", "parameters.set", 1, True, None, 3),
    ]
    assert steps[0]["params"] == BOX and steps[1]["params"] == {"body": "Body1", "edges": [EDGE], "radius": "2 mm"}
    assert steps[2]["params"]["name"] == "R" and steps[2]["params"]["expression"] == "3"
    assert [s["changed"] for s in steps] == [
        {"added": ["Body1", "feature:Box1"], "removed": [], "modified": []},
        {"added": ["feature:Fillet1"], "removed": [], "modified": ["Body1"]},
        {"added": ["parameter:R"], "removed": [], "modified": []},
    ]
    for line in (header, *steps):
        assert datetime.fromisoformat(line["at"]).tzinfo is not None, "each line says when, with its offset"
    path = session.journal.path
    assert path.parent == Path(os.environ["JJCAD_DATA_DIR"]) / "journal" and re.fullmatch(r"\d{8}-\d{6}-\d+\.jsonl", path.name), path
    assert [json.loads(text) for text in path.read_text(encoding="utf-8").splitlines()] == [header, *steps], (
        "one JSON line for each step, flushed as it is made"
    )


def test_a_command_run_on_its_defaults_is_recorded_with_the_values_it_ran_with(session):
    ok(session.execute("solid.box"))
    (line,) = steps_of(session)
    assert line["params"] == {"length": 40, "width": 20, "height": 10}, "each default filled in, so the line replays the same whatever the defaults become"


def test_a_refused_command_is_a_line_that_changed_nothing_and_a_read_command_and_a_preview_are_none(session):
    ok(session.execute("solid.box", BOX))
    refused = session.execute("solid.box", {"length": 0})
    assert not refused.ok
    ok(session.execute("query.summary"))
    ok(session.execute("history.list"))
    ok(session.execute("solid.box", {"length": 5}, preview=True))
    unknown = session.execute("solid.sphere", {"radius": 2})
    assert unknown.error.code == "registry.unknown"
    steps = steps_of(session)
    assert [(s["seq"], s["command"], s["ok"], s["error"], s["changed"], s["undo_depth"]) for s in steps] == [
        (1, "solid.box", True, None, {"added": ["Body1", "feature:Box1"], "removed": [], "modified": []}, 1),
        (2, "solid.box", False, "feature.refused", NOTHING, 1),
        (3, "solid.sphere", False, "registry.unknown", NOTHING, 1),
    ]
    assert steps[1]["params"] == {"length": 0} and steps[2]["version"] is None, "a refused command's values are as they were given"


def test_a_transaction_is_one_line_that_holds_its_steps_and_a_failed_one_changed_nothing(session):
    done = ok(session.batch("Bracket", [("parameters.set", {"name": "L", "expression": "25"}), ("solid.box", {"length": "L"})], source="assistant"))
    failed = session.batch("Second", [("solid.box", {"length": 5}), ("solid.box", {"length": 0})])
    assert not failed.ok
    first, second = steps_of(session)
    assert (first["seq"], first["command"], first["label"], first["ok"], first["source"], first["undo_depth"]) == (1, None, "Bracket", True, "assistant", 1)
    assert first["changed"] == done.changed.to_dict() == {"added": ["Body1", "feature:Box1", "parameter:L"], "removed": [], "modified": []}
    assert [(s["command"], s["version"], s["ok"], s["source"]) for s in first["steps"]] == [
        ("parameters.set", 1, True, "assistant"),
        ("solid.box", 1, True, "assistant"),
    ]
    assert first["steps"][1]["params"]["length"] == "L" and first["steps"][1]["changed"]["added"] == ["Body1", "feature:Box1"]
    assert (second["seq"], second["label"], second["ok"], second["error"], second["changed"], second["undo_depth"]) == (
        2,
        "Second",
        False,
        "feature.refused",
        NOTHING,
        1,
    )
    assert [s["ok"] for s in second["steps"]] == [True, False], "what was tried is in the line; all of it was taken back"
    with session.transaction("By hand"):
        session.push(SetParameterExpression(session.document, "W", "7"))
        ok(session.execute("solid.box", {"width": "W"}))
    third = steps_of(session)[-1]
    assert third["label"] == "By hand" and [(s.get("untyped", False), s.get("label"), s.get("command")) for s in third["steps"]] == [
        (True, "Set W", None),
        (False, None, "solid.box"),
    ]
    assert third["changed"]["added"] == ["Body2", "feature:Box2", "parameter:W"], "a transaction's own changes are known whatever ran in it"


def test_undo_and_redo_are_lines_that_name_the_step_they_took_back_or_did_again(session):
    three_commands(session)
    session.do_undo()
    session.do_undo()
    session.do_redo()
    lines = steps_of(session)[3:]
    assert [(s["seq"], s["command"], s.get("undoes"), s.get("redoes"), s["undo_depth"], s["ok"]) for s in lines] == [
        (4, "edit.undo", 3, None, 2, True),
        (5, "edit.undo", 2, None, 1, True),
        (6, "edit.redo", None, 2, 2, True),
    ]
    assert lines[0]["changed"] == {"added": [], "removed": ["parameter:R"], "modified": []}, "an undo's changes are its step's, the other way round"
    assert lines[1]["changed"] == {"added": [], "removed": ["feature:Fillet1"], "modified": ["Body1"]} and lines[2]["changed"] == {
        "added": ["feature:Fillet1"],
        "removed": [],
        "modified": ["Body1"],
    }


def test_history_list_gives_the_steps_between_two_points(session):
    three_commands(session)
    everything = ok(session.execute("history.list")).value
    assert [s["seq"] for s in everything["steps"]] == [1, 2, 3] and (everything["after"], everything["upto"], everything["last"]) == (0, 3, 3)
    assert everything["file"] == str(session.journal.path) and everything["steps"] == steps_of(session)
    middle = ok(session.execute("history.list", {"after": 1, "upto": 2})).value
    assert [s["command"] for s in middle["steps"]] == ["solid.fillet"] and (middle["after"], middle["upto"]) == (1, 2)
    assert ok(session.execute("history.list", {"after": 3})).value["steps"] == [] and ok(session.execute("history.list", {"upto": 99})).value["upto"] == 3
    beyond = ok(session.execute("history.list", {"after": 9})).value
    assert beyond["steps"] == [] and (beyond["after"], beyond["last"]) == (9, 3), "a point after the last step has no steps after it; nothing is refused"
    backwards = session.execute("history.list", {"after": 3, "upto": 1})
    assert (backwards.error.code, backwards.error.params) == ("command.params.invalid", ("after", "upto"))
    assert schema.validate(everything, session.registry.command("history.list").result) == [], "the answer fits the command's result schema"
    assert len(steps_of(session)) == 3, "reading the record writes nothing to it"
    for name in ("history.list", "history.diff"):
        spec = session.registry.command(name)
        assert (spec.owner, spec.permission, spec.kind, spec.hidden, callable(spec.execute)) == ("query", "read", "operation", True, True), name
        assert not {"view", "window", "sketch"} & set(spec.needs), f"{name} needs no window"


def test_history_diff_between_two_points_names_exactly_the_changed_entities(session):
    three_commands(session)  # 1 the box, 2 the fillet, 3 the parameter R
    ok(session.execute("solid.box", {"length": 5}))  # 4 a second box
    session.do_undo()  # 5 the second box taken back
    ok(session.execute("parameters.set", {"name": "R", "expression": "4"}))  # 6 R changed

    def diff(after=0, upto=None):
        value = ok(session.execute("history.diff", {"after": after} if upto is None else {"after": after, "upto": upto})).value
        assert schema.validate(value, session.registry.command("history.diff").result) == []
        return {key: value[key] for key in ("added", "removed", "modified", "untyped")}

    assert diff() == {"added": ["Body1", "feature:Box1", "feature:Fillet1", "parameter:R"], "removed": [], "modified": [], "untyped": []}, (
        "what was added and then removed (the second box) is not named; what was added and then changed is added"
    )
    assert diff(1, 2) == {"added": ["feature:Fillet1"], "removed": [], "modified": ["Body1"], "untyped": []}
    assert diff(3, 4) == {"added": ["Body2", "feature:Box2"], "removed": [], "modified": [], "untyped": []}
    assert diff(3, 5) == {"added": [], "removed": [], "modified": [], "untyped": []}, "a step done and undone between the points changed nothing"
    assert diff(4, 5) == {"added": [], "removed": ["Body2", "feature:Box2"], "modified": [], "untyped": []}, "an undo alone takes away what its step added"
    assert diff(3) == {"added": [], "removed": [], "modified": ["parameter:R"], "untyped": []}
    session.do_undo()  # 7 R back to 3
    session.do_undo()  # 8 R gone
    assert diff(2) == {"added": [], "removed": [], "modified": [], "untyped": []} and diff(3) == {
        "added": [],
        "removed": ["parameter:R"],
        "modified": [],
        "untyped": [],
    }
    session.push(SetParameterExpression(session.document, "W", "7"))  # 9, made outside execute: the record does not know what it changed
    assert diff(8) == {"added": [], "removed": [], "modified": [], "untyped": [9]}, "the answer says which steps it cannot account for"
    session.do_undo()  # 10
    assert diff(8) == {"added": [], "removed": [], "modified": [], "untyped": []}, "done and undone between the points: nothing, and nothing unknown"


def test_a_replay_of_a_recorded_three_command_session_gives_an_equal_state_dump(session):
    three_commands(session)
    replica = Session(session.registry)
    done = api.replay(replica, session.journal.lines())
    assert (done.done, done.skipped) == (3, ()) and dump(replica) == dump(session), "the same design, the same ids and the same undo list"
    assert [(s["command"], s["source"], s["params"], s["changed"]) for s in steps_of(replica)] == [
        (s["command"], s["source"], s["params"], s["changed"]) for s in steps_of(session)
    ]


def test_a_replay_runs_transactions_undo_and_redo_and_passes_over_what_failed(session):
    ok(session.batch("Bracket", [("parameters.set", {"name": "L", "expression": "25"}), ("solid.box", {"length": "L"})]))
    assert not session.execute("solid.box", {"length": 0}).ok
    ok(session.execute("solid.box", {"length": 5}))
    session.do_undo()
    session.do_undo()
    session.do_redo()
    ok(session.execute("parameters.set", {"name": "L", "expression": "30"}))
    replica = Session(session.registry)
    done = api.replay(replica, api.read_journal(session.journal.path))
    assert done.done == 6 and dump(replica) == dump(session)
    assert replica.undo.labels() == session.undo.labels() == (["Bracket", "Set L"], [])


def test_a_replay_stops_where_the_record_and_the_design_part(session):
    three_commands(session)
    lines = session.journal.lines()
    moved = json.loads(json.dumps(lines))
    moved[2]["changed"]["added"] = ["feature:Fillet9"]
    with pytest.raises(
        JournalError,
        match=r"Step 2 of the record \(solid.fillet\) changed other ids here than when it was recorded: added feature:Fillet1; removed nothing; modified Body1 here; added feature:Fillet9",
    ) as parted:
        api.replay(Session(session.registry), moved)
    assert parted.value.code == "history.replay.failed"
    older = json.loads(json.dumps(lines))
    older[1]["version"] = 7
    with pytest.raises(JournalError, match="Step 1 of the record was recorded with version 7 of Box, and this JJ CAD has version 1"):
        api.replay(Session(session.registry), older)
    with pytest.raises(JournalError, match="starts from a new design, and this design is not empty"):
        api.replay(session, lines)
    inches = json.loads(json.dumps(lines))
    inches[0]["design"]["unit"] = "in"
    replica = Session(session.registry)
    api.replay(replica, inches)
    assert replica.document.display_unit.value == "in", "a record that began in a new design sets its unit"


def test_a_step_made_outside_execute_is_marked_untyped(session):
    ok(session.execute("solid.box", BOX))
    session.push(AddFeature(session.document, BoxFeature("Box2", {"length": 5, "width": 5, "height": 5})))
    session.mark_dirty()
    lines = steps_of(session)
    assert [(s["seq"], s["command"], s.get("untyped", False), s.get("label"), s["source"], s["changed"], s["undo_depth"]) for s in lines] == [
        (1, "solid.box", False, None, "user", {"added": ["Body1", "feature:Box1"], "removed": [], "modified": []}, 1),
        (2, None, True, "Add Box2", None, None, 2),
        (3, None, True, "Change with no undo step", None, None, 2),
    ], "the step's undo label is in the line, and nobody is named as having asked"
    session.do_undo()
    undo = steps_of(session)[-1]
    assert (undo["command"], undo["undoes"], undo["changed"]) == ("edit.undo", 2, None), "what an untyped step changed is not known, nor what its undo did"
    with pytest.raises(JournalError, match=r"Step 2 of the record \(Add Box2\) was made outside execute, so the record cannot be replayed past it") as refused:
        api.replay(Session(session.registry), session.journal.lines())
    assert refused.value.code == "history.replay.untyped" and journal.why_not(session.journal.lines()) == "untyped"
    assert journal.why_not(session.journal.lines()[:2]) == "", "a record of typed steps alone can be replayed"


def test_a_save_into_an_empty_folder_leaves_only_the_design_file_there(session, tmp_path):
    folder = tmp_path / "designs"
    folder.mkdir()
    ok(session.execute("solid.box", BOX))
    saved = session.save(folder / "bracket.jjcad")
    ok(session.execute("parameters.set", {"name": "R", "expression": "3"}))
    session.save()
    other = Session(session.registry)
    other.open(saved)  # the design opened from its folder: its record is a new file, still in JJ CAD's own folder
    ok(other.execute("solid.box", {"length": 5}))
    other.save()
    assert sorted(entry.name for entry in folder.iterdir()) == ["bracket.jjcad"], "nothing is written beside a design file"
    own = Path(os.environ["JJCAD_DATA_DIR"]) / "journal"
    assert session.journal.path.parent == own and other.journal.path.parent == own and session.journal.path != other.journal.path
    header = other.journal.lines()[0]
    assert header["design"] == {"start": "open", "path": str(saved), "unit": "mm"}
    assert [(s.get("label"), s.get("untyped", False), s["changed"]) for s in steps_of(session)][1] == ("Save", True, NOTHING), (
        "a save is a line, made outside execute until item E5a"
    )


def test_each_design_opened_has_a_record_of_its_own(session):
    ok(session.execute("solid.box", BOX))
    first = session.journal.path
    session.new_document()
    assert session.journal.lines() == [] and session.journal.seq == 0, "the new design has no step yet"
    ok(session.execute("solid.box", {"length": 5}))
    second = session.journal.path
    assert second != first and second.parent == first.parent
    assert [s["seq"] for s in steps_of(session)] == [1] and [line["command"] for line in api.read_journal(first) if "journal" not in line] == ["solid.box"]
    assert session.journal.lines()[0]["design"]["start"] == "new"


def test_the_oldest_records_are_removed_past_the_count_the_session_sets(session):
    session.journal.keep = 3
    folder = Path(os.environ["JJCAD_DATA_DIR"]) / "journal"
    folder.mkdir()
    (folder / "notes.txt").write_text("not a record", encoding="utf-8")
    made = []
    for _ in range(5):
        session.new_document()
        ok(session.execute("solid.box", BOX))
        made.append(session.journal.path.name)
    assert sorted(entry.name for entry in folder.iterdir()) == sorted([*made[-3:], "notes.txt"]), "only records go, the oldest first, and never another file"


def test_a_record_that_cannot_be_written_never_stops_an_edit(session, tmp_path, caplog):
    blocked = tmp_path / "blocked"
    blocked.write_text("a file where the folder should be", encoding="utf-8")
    session.journal._folder = lambda: blocked / "journal"
    made = ok(session.execute("solid.box", BOX))
    assert made.value == {"feature": "Box1", "bodies": ["Body1"]} and session.undo.labels() == (["Add Box1"], []), "the edit is done all the same"
    assert session.journal.fault.startswith("The record of commands could not be written") and "could not be written" in caplog.text
    answer = session.execute("history.list")
    assert not answer.ok and answer.error.code == "history.unavailable" and answer.error.message == session.journal.fault


def test_a_line_cut_short_by_a_crash_is_left_out_when_the_record_is_read(session):
    three_commands(session)
    with open(session.journal.path, "a", encoding="utf-8") as handle:
        handle.write('{"seq": 4, "at": "2026-11-15T10:0')
    assert [line["seq"] for line in api.read_journal(session.journal.path)] == [0, 1, 2, 3]


def test_a_value_the_file_cannot_hold_never_stops_an_edit_nor_a_failed_transactions_restore(session, monkeypatch):
    lone = "\ud800"  # half a surrogate pair, as a script's or an MCP client's JSON can give: UTF-8 cannot encode it
    failed = session.batch("Pair", [("solid.box", {"length": 5}), ("solid.box", {"length": lone})])
    assert not failed.ok and failed.error is not None, "the batch answers a failed result; nothing is raised"
    assert session.document.features == [] and not session.dirty and session.undo.labels() == ([], []), "taken back whole, the changed mark with it"
    named = ok(session.execute("parameters.set", {"name": "R", "expression": "3", "comment": lone}))
    assert named.value["name"] == "R" and session.journal.fault == ""
    first, second = steps_of(session)
    assert (first["label"], first["ok"], first["steps"][1]["params"]) == ("Pair", False, {"length": lone})
    assert second["params"]["comment"] == lone and second["changed"]["added"] == ["parameter:R"], "the line reads back with the value as it was given"
    assert ok(session.execute("solid.box", {"length": 5})).value == {"feature": "Box1", "bodies": ["Body1"]}, "the failed batch left no mark on the names"
    session.do_undo()
    assert steps_of(session)[-1]["undoes"] == 3, "the record still knows which step an undo takes back"

    def broken(*args, **kwargs):
        raise ValueError("a value JSON cannot hold")

    monkeypatch.setattr(journal, "json", SimpleNamespace(dumps=broken, loads=json.loads))  # the record's own JSON alone
    assert ok(session.execute("solid.box", {"length": 7})).value["feature"] == "Box2", "whatever goes wrong in the record, the edit is done"
    assert session.journal.fault.startswith("The record of commands could not be written")


def test_a_line_holds_the_values_as_they_were_when_the_command_ran(session):
    edges = [EDGE]
    values = {"body": "Body1", "edges": edges, "radius": 2}
    with session.transaction("Rounded"):
        ok(session.execute("solid.box", BOX))
        ok(session.execute("solid.fillet", values))
        edges.append("E:Box1:back|Box1:top")  # the caller's own list changes before the transaction's line is written
    assert steps_of(session)[-1]["steps"][1]["params"]["edges"] == [EDGE]


def test_a_replay_runs_an_undo_made_inside_a_transaction(session):
    with session.transaction("Tried"):
        ok(session.execute("solid.box", BOX))
        ok(session.execute("parameters.set", {"name": "R", "expression": "3"}))
        session.do_undo()
    replica = Session(session.registry)
    api.replay(replica, session.journal.lines())
    assert dump(replica) == dump(session) and replica.undo.labels() == session.undo.labels()


def test_a_kept_transactions_line_gives_the_undo_depth_the_list_is_cut_to(session):
    session.undo.limit = 3
    for size in (5, 6, 7):
        ok(session.execute("solid.box", {"length": size}))
    ok(session.batch("Two", [("solid.box", {"length": 8}), ("solid.box", {"length": 9})]))
    assert session.undo.depth == 3 and steps_of(session)[-1]["undo_depth"] == 3, "as a lone command's line gives it"
