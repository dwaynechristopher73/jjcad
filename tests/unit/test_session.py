"""Session: UI-invoked commands, undo events, document lifecycle."""

import pytest

from jjcad.core.commands import AddFeature, RemoveFeature
from jjcad.core.registry import CommandDialogSpec, CommandSpec, WorkspaceSpec
from jjcad.core.session import Session
from jjcad.plugins.solid.features import BoxFeature


def _box(name="Box1"):
    return BoxFeature(name, {"length": 10, "width": 10, "height": 10})


def test_run_passes_session_first(registry):
    seen = []
    registry.register_command(CommandSpec("t.echo", "Echo", lambda session, x: seen.append((session, x)), owner="t", kind="ui", permission="read"))
    session = Session(registry)
    session.run("t.echo", 42)
    assert seen == [(session, 42)]


def test_invoke_opens_dialog_when_one_is_registered(registry):
    calls = []
    registry.register_command(CommandSpec("t.dlg", "Dlg", lambda session: calls.append("callback"), owner="t", kind="ui", permission="read"))
    session = Session(registry)
    session.invoke("t.dlg")
    assert calls == ["callback"]  # no dialog registered: the callback runs

    registry.register_command_dialog(CommandDialogSpec("t.dlg", lambda s, p: None, "t"))

    class FakeUI:
        def open_command_dialog(self, command_id):
            calls.append(("dialog", command_id))

    session.ui = FakeUI()
    session.invoke("t.dlg")
    assert calls[-1] == ("dialog", "t.dlg")


def test_push_undo_redo_emit_history_and_dirty(registry):
    session = Session(registry)
    events = []
    session.subscribe(events.append)
    session.push(AddFeature(session.document, _box()))
    assert "Body1" in session.document.bodies and session.dirty
    assert events == ["dirty", "history"]
    session.do_undo()
    assert session.document.features == [] and events[-1] == "history"
    session.do_redo()
    assert len(session.document.features) == 1
    assert session.do_redo() is None  # nothing to redo, no event
    assert events.count("history") == 3


def test_new_open_save_round_trip(registry, tmp_path):
    session = Session(registry)
    session.push(AddFeature(session.document, _box()))
    assert session.title == "Untitled*"
    path = session.save(tmp_path / "part.jjcad")
    assert path.exists() and not session.dirty and session.title == "part.jjcad"

    session.new_document()
    assert session.document.features == [] and session.title == "Untitled" and not session.undo.can_undo

    session.open(path)
    assert [f.name for f in session.document.features] == ["Box1"]
    assert "Body1" in session.document.bodies
    assert session.title == "part.jjcad"


def test_save_without_path_raises(registry):
    with pytest.raises(ValueError):
        Session(registry).save()


def test_selection_and_workspace_events(registry):
    registry.register_workspace(WorkspaceSpec("design", "Design", "t"))
    registry.register_workspace(WorkspaceSpec("later", "Later", "t", enabled=False))
    session = Session(registry)
    events = []
    session.subscribe(events.append)
    session.set_selection(["Body1"])
    session.set_selection(["Body1"])  # unchanged: no second event
    session.set_workspace("design")
    with pytest.raises(ValueError):
        session.set_workspace("later")
    assert events == ["selection", "workspace"] and session.workspace == "design"


def test_unsubscribe_matches_bound_methods():
    """``obj.method`` is a fresh object on each access; unsubscribe must still remove it."""
    from jjcad.core.session import Session

    class Listener:
        def __init__(self):
            self.events = []

        def on_event(self, event):
            self.events.append(event)

    session = Session()
    listener = Listener()
    session.subscribe(listener.on_event)
    session.notify("dirty")
    session.unsubscribe(listener.on_event)
    session.notify("dirty")
    assert listener.events == ["dirty"]


def _with_box(registry):
    session = Session(registry)
    command = AddFeature(session.document, _box())
    session.push(command)
    return session, command


def test_an_undo_takes_what_it_removes_out_of_the_selection_and_tells_after_the_history(registry):
    """F5 (decision 205): the view rebuilds on "history", so "selection" comes after it; a redo brings the body back unselected."""
    session, _command = _with_box(registry)
    session.set_selection(["Body1", "F:Box1:top", "E:Box1:front|Box1:top", "V:Box1:front|Box1:left|Box1:top", "sketch:Box1"])
    events = []
    session.subscribe(events.append)
    session.do_undo()
    assert session.selection == []
    assert events[-2:] == ["history", "selection"]
    session.do_redo()
    assert "Body1" in session.document.bodies and session.selection == []


def test_a_step_keeps_what_it_leaves_and_says_nothing_of_the_selection(registry):
    session, _command = _with_box(registry)
    session.push(AddFeature(session.document, _box("Box2")))
    kept = ["Body1", "sketch:Box1", "F:Box1:top", "E:Box1:front|Box1:top", "V:Box1:front|Box1:left|Box1:top", "addon:thing"]  # each kind has its own test
    session.set_selection([*kept, "F:Box2:top"])
    session.do_undo()
    assert session.selection == kept  # what this module cannot read stays
    events = []
    session.subscribe(events.append)
    session.do_redo()
    assert session.selection == kept and "selection" not in events


def test_a_redo_a_push_and_a_withdraw_take_what_they_remove_out_of_the_selection(registry):
    session, command = _with_box(registry)
    feature = session.document.features[0]
    session.set_selection(["Body1"])
    session.push(RemoveFeature(session.document, feature))
    assert session.selection == []
    session.do_undo()
    session.set_selection(["Body1"])
    session.do_redo()
    assert session.selection == []
    session.do_undo()
    session.do_undo()
    session.do_redo()
    session.set_selection(["F:Box1:top"])
    assert session.withdraw(command, dirty=False)
    assert session.selection == []
