"""One way in (Phase 2.5 item E1b): ``Session.invoke`` takes the values a command is started with, ``Session.run`` (the
deprecated name) checks that the command applies, an ``enabled`` check may read those values, and a canvas tool
started with no 3D view answers ``needs.view`` in place of raising."""

from __future__ import annotations

import pytest

from jjcad import api
from jjcad.api import PluginContext
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import CommandDisabled, Session

NUMBER = {"type": "object", "properties": {"x": {"type": "integer", "description": "A whole number."}}, "additionalProperties": False}


@pytest.fixture
def session():
    global_registry.clear()
    manager = PluginManager(global_registry)
    for name in ("solid", "sketch", "query", "design"):
        manager.load(f"jjcad.plugins.{name}", "builtin")
    yield Session(global_registry)
    manager.unload_all()
    global_registry.clear()


def test_a_tool_command_started_with_no_view_answers_needs_view(session):
    """Line's collector is the canvas: with no 3D view it is refused with the code and its sentence. Before item E1b
    the callback raised (``A sketch needs the 3D view, which is not available``, with no code of its own)."""
    assert session.view is None
    for command, label in (("sketch.line", "Line"), ("sketch.create", "Create Sketch"), ("sketch.trim", "Trim")):
        with pytest.raises(api.CommandRefused) as refused:
            session.invoke(command)
        assert (refused.value.error.code, str(refused.value)) == ("needs.view", f"{label} needs the 3D view, and there is none."), command
    assert session.mode == "" and session.last_command is None, "nothing started, and nothing to repeat"


def plant(session, command_id, callback, **more):
    PluginContext(session.registry, "planted").register_command(command_id, command_id.split(".")[-1].title(), callback, kind="ui", permission="read", **more)


def test_run_the_deprecated_name_refuses_a_command_that_does_not_apply(session):
    ran: list = []
    plant(session, "t.off", lambda session: ran.append("ran"), enabled=lambda session: "Off is off")
    with pytest.raises(CommandDisabled, match="^Off is off$"):
        session.run("t.off")
    with pytest.raises(CommandDisabled, match="^Off is off$"):
        session.invoke("t.off")
    assert ran == []


def test_invoke_takes_the_values_and_an_enabled_check_may_read_them(session):
    seen: list = []
    plant(
        session,
        "t.echo",
        lambda session, x=0, loud=False: seen.append((x, loud)),
        enabled=lambda session, params: "13 is not taken" if (params or {}).get("x") == 13 else True,
    )
    session.invoke("t.echo", {"x": 7, "loud": True})
    session.invoke("t.echo")  # a button: no values
    session.run("t.echo", 42)  # the old way's values, named as the callback names them
    assert seen == [(7, True), (0, False), (42, False)]
    for start in (lambda: session.invoke("t.echo", {"x": 13}), lambda: session.run("t.echo", 13), lambda: session.run("t.echo", x=13)):
        with pytest.raises(CommandDisabled, match="^13 is not taken$"):
            start()
    assert len(seen) == 3
    # a command with an execute runs the typed way on the values it is given
    PluginContext(session.registry, "planted").register_command(
        "t.typed", "Typed", lambda session: None, kind="operation", permission="read", params=NUMBER, execute=lambda ctx, params: params["x"] * 2
    )
    assert session.invoke("t.typed", {"x": 21}) == 42
    with pytest.raises(api.CommandRefused) as refused:
        session.invoke("t.typed", {"x": "many"})
    assert refused.value.error.code == "command.params.invalid"


def test_edit_sketch_says_why_a_named_sketch_cannot_be_edited(session):
    """Edit Sketch's own check reads the sketch it is given: from the Browser and the timeline it is named, from the
    key and the search it is the one selected in the Browser."""
    with pytest.raises(CommandDisabled, match="^There is no sketch called Nope$"):
        session.run("sketch.edit", "Nope")
    with pytest.raises(CommandDisabled, match="^There is no sketch called Nope$"):
        session.invoke("sketch.edit", {"feature_name": "Nope"})
    with pytest.raises(CommandDisabled, match="^Select one sketch in the Browser to edit it$"):
        session.invoke("sketch.edit")
