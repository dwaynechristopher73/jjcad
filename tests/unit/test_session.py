"""Session: UI-invoked commands, undo events, document lifecycle."""

import pytest

from jjcad.core.commands import AddFeature
from jjcad.core.registry import CommandDialogSpec, CommandSpec, WorkspaceSpec
from jjcad.core.session import Session
from jjcad.plugins.solid.features import BoxFeature


def _box(name="Box1"):
    return BoxFeature(name, {"length": 10, "width": 10, "height": 10})


def test_run_passes_session_first(registry):
    seen = []
    registry.register_command(CommandSpec("t.echo", "Echo", lambda session, x: seen.append((session, x)), owner="t"))
    session = Session(registry)
    session.run("t.echo", 42)
    assert seen == [(session, 42)]


def test_invoke_opens_dialog_when_one_is_registered(registry):
    calls = []
    registry.register_command(CommandSpec("t.dlg", "Dlg", lambda session: calls.append("callback"), owner="t"))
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
