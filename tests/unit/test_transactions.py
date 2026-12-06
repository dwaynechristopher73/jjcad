"""Transactions and previews (Phase 2.5 item E3a; API 1.22): a command of class edit run through ``Session.execute``
is one undo step that names the ids it changed; a preview is taken back whole and says what would change; a
transaction groups several commands into one undo step that fails whole."""

from __future__ import annotations

import json

import pytest

from jjcad import api
from jjcad.api import Command, CommandRefused, Group, PluginContext, UndoStack
import os
import time

from jjcad.api import Feature, Unit
from jjcad.core import schema, state
from jjcad.kernel import measure
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session

EDGE = "E:Box1:front|Box1:top"
BOX = {"length": 40, "width": 20, "height": 10}


@pytest.fixture
def session():
    global_registry.clear()
    manager = PluginManager(global_registry)
    for name in ("solid", "sketch", "query", "design"):
        manager.load(f"jjcad.plugins.{name}", "builtin")
    session = Session(global_registry)
    session.events = []
    session.subscribe(session.events.append)
    yield session
    manager.unload_all()
    global_registry.clear()


def saved(session) -> str:
    """Everything a save would write and the window would show: the design with its counters, and the state dump."""
    return json.dumps(session.document.serialize(), sort_keys=True) + state.dumps(api.state_dump(session))


def ok(result):
    assert result.ok and result.error is None, result.error
    return result


def test_an_edit_command_is_one_undo_step_that_names_what_it_changed(session):
    made = ok(session.execute("solid.box", BOX))
    assert made.value == {"feature": "Box1", "bodies": ["Body1"]} and made.changed.to_dict() == {
        "added": ["Body1", "feature:Box1"],
        "removed": [],
        "modified": [],
    }
    assert session.undo.labels() == (["Add Box1"], []) and session.dirty, "one command's own step keeps its own name"
    rounded = ok(session.execute("solid.fillet", {"body": "Body1", "edges": [EDGE], "radius": "2 mm"}))
    assert rounded.changed.to_dict() == {"added": ["feature:Fillet1"], "removed": [], "modified": ["Body1"]}
    assert session.document.features[-1].params == {"body": "Body1", "edges": [EDGE], "radius": 2.0}
    named = ok(session.execute("parameters.set", {"name": "R", "expression": "3"}))
    assert named.value == {"name": "R", "expression": "3", "value": 3.0, "unit": "mm"} and named.changed.added == ("parameter:R",)
    assert session.undo.labels()[0] == ["Add Box1", "Add Fillet1", "Set R"]
    words = ok(session.execute("parameters.set", {"name": "note", "expression": "'left side'", "unit": "text"}))
    assert words.value == {"name": "note", "expression": "'left side'", "unit": "text", "text": "left side"}
    for result, command in ((made, "solid.box"), (rounded, "solid.fillet"), (named, "parameters.set"), (words, "parameters.set")):
        assert schema.validate(result.value, session.registry.command(command).result) == [], f"{command}'s answer does not fit its result schema"
    session.do_undo()
    session.do_undo(), session.do_undo(), session.do_undo()
    assert session.document.features == [] and list(session.document.parameters) == []


def test_a_batch_of_three_commands_whose_third_fails_leaves_the_design_unchanged_and_adds_no_undo_step(session):
    ok(session.execute("solid.box", BOX))
    session.set_selection(["F:Box1:top"])
    before, labels = saved(session), session.undo.labels()
    session.events.clear()
    failed = session.batch("Bracket", [("parameters.set", {"name": "L", "expression": "25"}), ("solid.box", {"length": "L"}), ("solid.box", {"length": 0})])
    assert not failed.ok and failed.command == "Bracket" and failed.changed.to_dict() == {"added": [], "removed": [], "modified": []}
    assert (failed.error.code, failed.error.message, failed.error.params) == (
        "feature.refused",
        "Box3 (Box): Box length must be positive, got 0.0",
        ("length",),
    )
    assert [step["ok"] for step in failed.value] == [True, True, False], "each step's own result is in the batch's value"
    assert saved(session) == before, "the design, its counters and the state dump are as they were"
    assert session.undo.labels() == labels and session.selection == ["F:Box1:top"] and session.events == [], "no undo step, and nothing was sent to the window"
    again = ok(session.execute("solid.box", {"length": 5}))
    assert again.value == {"feature": "Box2", "bodies": ["Body2"]}, "what was taken back whole left no mark on the names"


def test_a_committed_batch_is_one_undo_step(session):
    session.events.clear()
    done = ok(session.batch("Bracket", [("parameters.set", {"name": "L", "expression": "25"}), ("solid.box", {"length": "L"}), ("solid.box", {"length": 5})]))
    assert done.changed.to_dict() == {"added": ["Body1", "Body2", "feature:Box1", "feature:Box2", "parameter:L"], "removed": [], "modified": []}
    assert session.undo.labels() == (["Bracket"], []) and session.document.features[0].params["length"] == "L", (
        "a parameter's name keeps the feature linked to it"
    )
    assert session.events == ["dirty", "history"], "the window hears of the batch once, when it is kept"
    after = saved(session)
    session.do_undo()
    assert session.document.features == [] and list(session.document.parameters) == [] and session.undo.labels() == ([], ["Bracket"])
    session.do_redo()
    assert saved(session) == after and session.undo.labels() == (["Bracket"], [])


def test_a_preview_leaves_the_design_as_it_was_keeps_the_redo_list_and_names_what_the_commit_then_changes(session):
    ok(session.execute("solid.box", BOX))
    ok(session.execute("solid.box", {"length": 5}))
    session.do_undo()
    session.save_point = session.dirty
    before, labels = saved(session), session.undo.labels()
    assert labels == (["Add Box1"], ["Add Box2"])
    session.events.clear()
    preview = ok(session.execute("solid.fillet", {"body": "Body1", "edges": [EDGE], "radius": 2}, preview=True))
    assert preview.changed.to_dict() == {"added": ["feature:Fillet1"], "removed": [], "modified": ["Body1"]} and preview.value["feature"] == "Fillet1"
    assert saved(session) == before, "the state dump and the saved design are byte for byte as before the preview"
    assert session.undo.labels() == labels, "the redo list is left as it was"
    assert session.events == [] and session.dirty == session.save_point
    boxes = ok(session.execute("solid.box", {"length": 7}, preview=True))
    assert boxes.value == {"feature": "Box3", "bodies": ["Body3"]}, "Box2 was given and undone, so its name is never given again (item E2)"
    commit = ok(session.execute("solid.fillet", {"body": "Body1", "edges": [EDGE], "radius": 2}))
    assert (commit.changed, commit.value) == (preview.changed, preview.value), "the commit names the ids the preview named"
    assert session.undo.labels() == (["Add Box1", "Add Fillet1"], [])


def test_a_nested_transaction_is_one_step_and_a_failure_inside_takes_the_outer_one_back(session):
    with session.transaction("Outer") as outer:
        ok(session.execute("solid.box", BOX))
        with session.transaction("Inner") as inner:
            ok(session.execute("solid.box", {"length": 5}))
            ok(session.execute("parameters.set", {"name": "L", "expression": "25"}))
        assert inner.ok and inner.changed.added == ("Body2", "feature:Box2", "parameter:L") and session.active_transaction is outer
    assert outer.ok and session.active_transaction is None and session.undo.labels() == (["Outer"], [])
    assert [type(step).__name__ for step in session.undo.last.steps] == ["AddFeature", "AddFeature", "SetParameterExpression"]
    before = saved(session)
    with session.transaction("Outer") as outer:
        ok(session.execute("solid.box", {"length": 6}))
        with session.transaction("Inner") as inner:
            refused = session.execute("solid.fillet", {"body": "Body9", "edges": [EDGE], "radius": 1})
            later = session.execute("solid.box", BOX)
    assert (refused.error.code, refused.error.params) == ("handle.gone", ("body",))
    assert (later.error.code, later.error.message) == ("transaction.failed", "An earlier command of Inner failed, so nothing more runs in it.")
    assert not inner.ok and not outer.ok and outer.error == refused.error and saved(session) == before and session.undo.labels() == (["Outer"], [])


def test_an_exception_leaving_a_transaction_takes_it_back_and_goes_on(session):
    before = saved(session)
    with pytest.raises(ZeroDivisionError):
        with session.transaction("Bracket") as step:
            ok(session.execute("solid.box", BOX))
            1 / 0
    assert not step.ok and step.error.code == "internal.error" and saved(session) == before and session.undo.labels() == ([], [])


def planted(session, permission, ran):
    PluginContext(session.registry, "planted").register_command(
        "planted.save",
        "Save Copy",
        lambda session: None,
        kind="operation",
        permission=permission,
        execute=lambda ctx, params: ran.append(ctx.preview) or "written",
    )


@pytest.mark.parametrize(
    "permission, why",
    [
        ("external", "it writes outside the design, and a written file cannot be taken back"),
        ("destructive", "Undo cannot bring back what it does"),
    ],
)
def test_a_file_command_inside_a_batch_or_as_a_preview_is_refused_with_its_code(session, permission, why):
    ran = []
    planted(session, permission, ran)
    before = saved(session)
    batch = session.batch("Bracket", [("solid.box", BOX), ("planted.save", None)])
    assert (batch.error.code, batch.error.message) == ("transaction.not_allowed", f"Save Copy cannot run inside a transaction: {why}.")
    assert saved(session) == before and ran == [], "the box before it is taken back with the batch"
    preview = session.execute("planted.save", preview=True)
    assert (preview.error.code, preview.error.message, ran) == ("transaction.not_allowed", f"Save Copy cannot run as a preview: {why}.", [])
    session.allow_destructive = True  # no window here: a destructive command runs only on a path started with it allowed (item E4)
    alone = ok(session.execute("planted.save"))
    assert alone.value == "written" and ran == [False] and session.undo.labels() == ([], []), "on its own it runs, outside any transaction"


def test_a_length_is_a_number_in_millimetres_or_an_expression_that_may_carry_its_unit(session):
    ok(session.execute("parameters.set", {"name": "L", "expression": "30"}))
    ok(session.execute("solid.box", {"length": "L/2 + 1 in", "width": "L", "height": 3}))
    assert session.document.features[-1].params == {"length": pytest.approx(15 + 25.4), "width": "L", "height": 3.0}
    unknown = session.execute("solid.box", {"length": "M*2"})
    assert (unknown.error.code, unknown.error.message, unknown.error.params) == (
        "expression.name.unknown",
        "length: M is not a parameter or dimension name",
        ("length",),
    )
    angle = session.execute("solid.box", {"length": "30 deg"})
    assert (angle.error.code, angle.error.message) == ("expression.kind.mismatch", "length: This needs a length, but the expression gives an angle")
    assert api.length_mm(session.document, 12, "length") == 12.0 and api.angle_deg(session.document, "20 deg * 3", "angle") == pytest.approx(60.0)
    assert [f.name for f in session.document.features] == ["Box1"], "a refused command adds nothing"


def test_invoke_executes_a_command_that_has_no_dialog_at_once_and_raises_a_refusal(session):
    """What a button, a key or the command search does: Box ran its Phase 0 callback with the session alone and
    failed ("Command failed"); it now executes on its defaults."""
    session.invoke("solid.box")
    assert [f.name for f in session.document.features] == ["Box1"] and session.document.features[0].params == {"length": 40.0, "width": 20.0, "height": 10.0}
    assert session.dirty and session.last_command == "solid.box" and session.undo.labels() == (["Add Box1"], [])
    with pytest.raises(CommandRefused, match="Fillet: body is missing; edges is missing; radius is missing.") as raised:
        session.invoke("solid.fillet")
    assert raised.value.error.code == "command.params.invalid" and len(session.document.features) == 1
    session.registry.run_command("solid.box", session.document, session.undo, 10, 10, 10)  # the Phase 0 call (API 1.0) still stands
    assert [f.name for f in session.document.features] == ["Box1", "Box2"]


def test_a_transaction_that_crosses_the_undo_lists_limit_is_still_taken_back_or_kept_whole(session):
    """The review's blocker: a checkpoint was a count, and a push onto a full undo list (200 steps) drops the oldest,
    so a preview's change stayed in the design and its counters went back all the same."""
    session.undo.limit = 2
    ok(session.execute("solid.box", BOX))
    ok(session.execute("solid.box", {"length": 5}))
    before, labels = saved(session), session.undo.labels()
    assert labels == (["Add Box1", "Add Box2"], []), "the undo list is full"
    preview = ok(session.execute("solid.box", {"length": 6}, preview=True))
    assert preview.value == {"feature": "Box3", "bodies": ["Body3"]} and saved(session) == before and session.undo.labels() == labels, (
        "a preview on a full list is taken back whole"
    )
    failed = session.batch("Bracket", [("solid.box", {"length": 7}), ("solid.box", {"length": 8}), ("solid.box", {"length": 0})])
    assert not failed.ok and saved(session) == before and session.undo.labels() == labels, "a failed batch on a full list is taken back whole"
    ok(session.batch("Bracket", [("solid.box", {"length": 7}), ("solid.box", {"length": 8})]))
    assert session.undo.labels() == (["Add Box2", "Bracket"], []), "a kept batch is one step, and the list is cut to its limit once the batch closes"
    assert [b for f in session.document.features for b in f.body_ids] == ["Body1", "Body2", "Body3", "Body4"], "no body id was given twice"
    session.do_undo()
    assert [f.name for f in session.document.features] == ["Box1", "Box2"]

    log, undo = [], UndoStack(limit=2)
    undo.push(Step(log, "a"))
    undo.push(Step(log, "b"))
    undo.hold()
    mark = undo.mark()
    undo.push(Step(log, "c"))
    undo.push(Step(log, "d"))
    assert undo.labels()[0] == ["a", "b", "c", "d"], "nothing is cut while a transaction holds the list"
    undo.rollback(mark)
    undo.release()
    assert log == ["a", "b"] and undo.labels() == (["a", "b"], [])


def test_a_parameter_that_is_not_a_length_is_never_taken_as_one_by_its_bare_name(session):
    """The review's second finding: an angle parameter's bare name passed as the link and its degrees were read as
    millimetres, while the same name in an expression was refused."""
    ok(session.execute("parameters.set", {"name": "A", "expression": "30", "unit": "deg"}))
    ok(session.execute("parameters.set", {"name": "P", "expression": "2", "unit": ""}))
    angle = session.execute("solid.box", {"length": "A"})
    assert (angle.error.code, angle.error.message, angle.error.params) == (
        "expression.kind.mismatch",
        "length: This needs a length, but the expression gives an angle",
        ("length",),
    )
    assert session.execute("solid.box", {"length": "A*1"}).error == angle.error, "the bare name and the expression answer alike"
    session.document.display_unit = Unit.INCH
    ok(session.execute("solid.box", {"length": "P", "width": "P*1"}))
    assert session.document.features[-1].params == {"length": pytest.approx(50.8), "width": pytest.approx(50.8), "height": 10.0}, (
        "a plain number's name is a number in the design's unit, as it is in an expression, and is not kept as a link"
    )


class Spheres(Feature):
    """A body of many curved faces: a row of spheres as one shape (a stand-in for an opened model)."""

    type_name = "Spheres"

    def execute(self, ctx):
        from OCP.BRep import BRep_Builder
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeSphere
        from OCP.gp import gp_Pnt
        from OCP.TopoDS import TopoDS_Compound

        from jjcad.kernel.shapes import OpResult

        compound, builder = TopoDS_Compound(), BRep_Builder()
        builder.MakeCompound(compound)
        for i in range(int(self.params["count"])):
            builder.Add(compound, BRepPrimAPI_MakeSphere(gp_Pnt(25.0 * i, 0.0, 0.0), 10.0).Shape())
        ctx.new_body(self, OpResult(compound))


def faster_of_two(work) -> float:
    times = []
    for _ in range(2):
        start = time.perf_counter()
        work()
        times.append(time.perf_counter() - start)
    return min(times)


@pytest.mark.timing
def test_reading_what_changed_measures_no_body(session):
    """The review's third finding: every edit command measured every body twice on the calling thread (adaptive
    integration at 1e-6). The keys now read a body's corners and box only, judged against the measure of the same
    bodies in the same run (the faster of two timings of each, decision 168), and still see a rounded edge move."""
    session.registry.register_feature(Spheres, owner="planted")
    session.push(api.AddFeature(session.document, Spheres("Spheres1", {"count": 150})))
    document = session.document
    measured = faster_of_two(lambda: [measure.measure(body.shape) for body in document.bodies.values()])
    keyed = faster_of_two(lambda: state.entity_keys(document))
    limit = 1.0 if os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI") else 0.5
    print(f"\nentity_keys on 150 spheres: {keyed * 1000:.1f} ms at its faster; measuring them: {measured * 1000:.1f} ms; limit {limit} of the measure")
    assert keyed < limit * measured, (
        f"reading the keys took {keyed * 1000:.1f} ms, not under {limit} of the {measured * 1000:.1f} ms a measure of the same bodies takes"
    )
    session.set_document(api.Document())
    ok(session.execute("parameters.set", {"name": "R", "expression": "2"}))
    ok(session.execute("solid.box", BOX))
    ok(session.execute("solid.fillet", {"body": "Body1", "edges": [EDGE], "radius": "R"}))
    wider = ok(session.execute("parameters.set", {"name": "R", "expression": "3"}))
    assert wider.changed.to_dict() == {"added": [], "removed": [], "modified": ["Body1", "parameter:R"]}, "a rounded edge that moved is a body changed"


def test_what_leaves_a_transaction_any_other_way_also_takes_it_back(session, monkeypatch):
    before = saved(session)
    with pytest.raises(KeyboardInterrupt):
        with session.transaction("Bracket") as step:
            ok(session.execute("solid.box", BOX))
            raise KeyboardInterrupt
    assert not step.ok and saved(session) == before, "an interrupt leaves no half-done transaction behind"
    real, calls = state.entity_keys, []

    def keys(document):
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError("the keys could not be read")
        return real(document)

    monkeypatch.setattr(state, "entity_keys", keys)
    preview = session.execute("solid.box", BOX, preview=True)
    assert not preview.ok and preview.error.code == "internal.error" and saved(session) == before, "a preview whose changes cannot be read is still taken back"


def test_a_transaction_that_cannot_open_leaves_no_hold_on_the_undo_list(session, monkeypatch):
    """The second review round's finding: the hold was taken before the keys were read, so a failure there (no
    ``__exit__`` follows a failed ``__enter__``) left the list held and its limit off for the rest of the session."""
    real = state.entity_keys
    monkeypatch.setattr(state, "entity_keys", lambda document: 1 / 0)
    refused = session.execute("solid.box", BOX)
    assert not refused.ok and refused.error.code == "internal.error" and session.active_transaction is None and session._held_events is None
    monkeypatch.setattr(state, "entity_keys", real)
    session.undo.limit = 2
    for length in (5, 6, 7):
        ok(session.execute("solid.box", {"length": length}))
    assert session.undo.labels() == (["Add Box2", "Add Box3"], []), "the undo list keeps to its limit after a transaction that could not open"


def test_inside_a_transaction_the_window_hears_of_the_history_before_the_selection_and_a_previewed_batch_tells_its_commands(session):
    seen = []
    PluginContext(session.registry, "planted").register_command(
        "planted.edit", "Edit", lambda session: None, kind="operation", permission="edit", execute=lambda ctx, params: seen.append(ctx.preview)
    )
    ok(session.execute("solid.box", BOX))
    session.events.clear()
    with session.transaction("Pick and add"):
        session.set_selection(["F:Box1:top"])
        ok(session.execute("solid.box", {"length": 5}))
    assert session.events == ["history", "selection"], "as outside a transaction: the view is rebuilt before the selection is drawn on it (decision 205)"
    ok(session.batch("Look", [("planted.edit", None)], preview=True))
    ok(session.execute("planted.edit"))
    assert seen == [True, False], "a command inside a previewed batch is told it is a preview"


def test_box_and_fillet_are_refused_while_a_sketch_is_being_edited(session):
    ok(session.execute("solid.box", BOX))
    session.set_mode("sketch", object())
    for command, params, label in (("solid.box", BOX, "Box"), ("solid.fillet", {"body": "Body1", "edges": [EDGE], "radius": 1}, "Fillet")):
        refused = session.execute(command, params)
        assert (refused.error.code, refused.error.message) == (
            "command.unavailable",
            f"{label} is not available while a sketch is being edited. Finish the sketch first.",
        )
    assert len(session.document.features) == 1
    session.mode, session.active_sketch = "", None


class Step(Command):
    def __init__(self, log, name, fail_do=False, fail_undo=False):
        self.log, self.label, self.fail_do, self.fail_undo = log, name, fail_do, fail_undo

    def do(self):
        if self.fail_do:
            raise ValueError(f"{self.label} cannot be done")
        self.log.append(self.label)

    def undo(self):
        self.log.remove(self.label)
        if self.fail_undo:  # as a real step fails: its change taken out, then the design could not be rebuilt
            raise ValueError(f"{self.label} cannot be undone")


def test_a_group_is_all_or_nothing_and_a_rollback_puts_the_redo_list_back():
    log, undo = [], UndoStack()
    undo.push(Step(log, "a"))
    undo.push(Step(log, "z"))
    undo.undo()
    mark = undo.mark()
    undo.push(Step(log, "b"))
    undo.push(Step(log, "c"))
    assert [step.label for step in undo.since(mark)] == ["b", "c"] and undo.labels() == (["a", "b", "c"], [])
    undo.rollback(mark)
    assert log == ["a"] and undo.labels() == (["a"], ["z"]), "taken back, the steps leave the redo list as it was"
    undo.push(Step(log, "b"))
    undo.push(Step(log, "c"))
    group = undo.fold(mark, "Both")
    assert isinstance(group, Group) and undo.labels() == (["a", "Both"], []) and undo.fold(undo.mark(), "Nothing") is None
    assert undo.withdraw(group) and undo.labels() == (["a"], ["z"]), "a group withdrawn was never made: the redo list its steps cleared comes back"
    undo.push(Step(log, "b"))
    undo.push(Step(log, "c"))
    group = undo.fold(mark, "Both")
    undo.undo()
    assert log == ["a"] and undo.labels() == (["a"], ["Both"])
    group.steps[1].fail_do = True
    with pytest.raises(ValueError, match="c cannot be done"):
        undo.redo()
    assert log == ["a"] and undo.labels() == (["a"], ["Both"]), "a redo that fails part way puts back what it had done"
    group.steps[1].fail_do = False
    undo.redo()
    for failing, words in ((1, "c cannot be undone"), (0, "b cannot be undone")):  # the step undone first, then the one after it
        group.steps[failing].fail_undo = True
        with pytest.raises(ValueError, match=words):
            undo.undo()
        assert sorted(log) == ["a", "b", "c"] and undo.labels() == (["a", "Both"], []), "an undo that fails part way leaves the group done, each step once"
        group.steps[failing].fail_undo = False
    undo.undo()
    assert log == ["a"] and undo.labels() == (["a"], ["Both"])
    undo.redo()
    single = undo.mark()
    undo.push(Step(log, "d"))
    assert undo.fold(single, "") is undo.last and undo.last.label == "d", "one step folded with no name stays itself"
