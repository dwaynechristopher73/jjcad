"""The permission classes, enforced by who asks (Phase 2.5 item E4; decisions 198 and 307): a command cannot be
registered without a class; a machine command is refused with its code wherever no person at a window that moves
machines starts it; a destructive command with no window is refused unless that path was allowed at its start; a
command that starts another is judged by the class of the one it starts; an export over another existing file is
handled as destructive."""

from __future__ import annotations

import logging
import types
from pathlib import Path

import pytest

from jjcad import api
from jjcad.api import Plugin, PluginContext
from jjcad.core.plugins import PluginError, PluginManager
from jjcad.core.registry import PERMISSIONS, CommandSpec, Registry
from jjcad.core.session import Session

TEXT = {"type": "object", "properties": {"path": {"type": "string", "description": "The file to write."}}, "additionalProperties": False}


def module_of(name: str, activate) -> types.ModuleType:
    """A plugin module made in the test: its ``activate`` is the function given."""
    module = types.ModuleType(f"planted_{name}")
    plugin = type("Planted", (Plugin,), {"name": name, "activate": lambda self, ctx: activate(ctx), "__module__": module.__name__})
    module.Planted = plugin
    return module


def test_a_command_with_no_class_cannot_be_registered_and_every_registered_one_carries_one_of_the_five():
    registry = Registry()
    manager = PluginManager(registry)
    assert len(manager.discover_builtin()) == 7, "every built-in plugin loaded: none was refused for a command with no class"  # the MCP add-on the seventh (E8)
    assert len(registry.commands()) >= 126 and all(spec.permission in PERMISSIONS for spec in registry.commands())

    def no_class(ctx: PluginContext) -> None:
        ctx.register_command("planted.whole", "Whole", lambda session: None, kind="ui", permission="read")
        ctx.register_command("planted.bare", "Bare", lambda session: None, kind="ui")

    with pytest.raises(PluginError) as refused:
        manager.load_module(module_of("planted", no_class))
    assert str(refused.value) == (
        "Plugin 'planted' failed to activate: planted.bare: it has no permission class (read, edit, destructive, external, machine), "
        "and a command cannot be registered without one"
    )
    assert not registry.has_command("planted.bare") and not registry.has_command("planted.whole"), "nothing of the plugin stays registered"
    assert api.error_of(refused.value).code == "plugin.command.unclassed" and "planted" not in manager.loaded

    def wrong_class(ctx: PluginContext) -> None:
        ctx.register_command("planted.odd", "Odd", lambda session: None, kind="ui", permission="write")

    with pytest.raises(PluginError, match="planted.odd: its permission class is 'write', not one of read, edit, destructive, external, machine"):
        manager.load_module(module_of("planted2", wrong_class))
    assert not registry.has_command("planted.odd")
    manager.unload_all()


@pytest.fixture
def session():
    return Session(Registry())


def plant(session: Session, command_id: str, permission: str, ran: list, **more) -> None:
    PluginContext(session.registry, "planted").register_command(
        command_id,
        command_id.split(".")[-1].title(),
        lambda session: ran.append("callback"),
        kind="operation",
        permission=permission,
        execute=lambda ctx, params: ran.append(ctx.source) or "done",
        **more,
    )


class Window:
    """A stand-in for the window: it records each question and answers as told."""

    def __init__(self, answer: bool, machines: bool = False) -> None:
        self.answer, self.asked, self.moves_machines = answer, [], machines

    def confirm_command(self, spec, risk: str, who: str) -> bool:
        self.asked.append((spec.id, risk, who))
        return self.answer


@pytest.mark.parametrize("source", ["user", "script", "assistant", "mcp:claude"])
def test_a_machine_command_is_refused_with_its_code_with_no_window_and_through_the_mcp_path(session, source):
    ran: list = []
    plant(session, "planted.jog", "machine", ran)
    result = session.execute("planted.jog", source=source)
    assert (result.ok, result.error.code, ran) == (False, "permission.machine_refused", [])
    assert result.error.message == "Jog moves a machine, so it runs only when the person at the machine's own window starts it; nothing here may start it."
    with pytest.raises(api.CommandRefused) as refused:
        session.invoke("planted.jog")
    assert refused.value.error.code == "permission.machine_refused" and ran == []
    with pytest.raises(api.CommandRefused):
        session.run("planted.jog")
    assert ran == [], "the old way in is judged as well"


def test_a_machine_command_is_refused_in_jj_cads_window_too_and_runs_only_from_a_window_that_moves_machines(session):
    """JJ CAD moves no machine (the class is JJ Control's), so its window refuses one as well (the hands-on script's
    step 3); a host whose window moves machines runs it for the person at it, and for nobody else."""
    ran: list = []
    plant(session, "planted.jog", "machine", ran)
    session.ui = Window(True)
    result = session.execute("planted.jog")
    assert (result.error.code, ran, session.ui.asked) == ("permission.machine_refused", [], [])
    assert result.error.message == "Jog moves a machine, and JJ CAD moves none: it runs from JJ Control's own window."
    session.ui = Window(True, machines=True)
    assert session.execute("planted.jog", source="mcp:claude").error.code == "permission.machine_refused" and ran == []
    assert session.execute("planted.jog").ok and ran == ["user"]


def test_a_destructive_command_with_no_window_is_refused_unless_allowed_at_the_start(session):
    ran: list = []
    plant(session, "planted.wipe", "destructive", ran)
    for source in ("user", "script", "mcp:claude"):
        result = session.execute("planted.wipe", source=source)
        assert (result.ok, result.error.code, ran) == (False, "permission.needs_person", []), source
    assert result.error.message == (
        "Wipe was not run: Undo cannot bring back what it does, and nobody is at JJ CAD's window to ask. "
        "It runs when the person who starts this path allows destructive commands."
    )
    with pytest.raises(api.CommandRefused):
        session.invoke("planted.wipe")
    allowed = Session(session.registry, allow_destructive=True)
    assert allowed.execute("planted.wipe", source="script").ok and ran == ["script"]
    assert session.allow_destructive is False, "the allowance is the path's own, given at its start"


def test_at_the_window_a_destructive_command_asks_first_naming_who_asks(session):
    ran: list = []
    plant(session, "planted.wipe", "destructive", ran)
    session.ui = Window(False)
    declined = session.execute("planted.wipe", source="mcp:claude")
    assert (declined.error.code, declined.error.message, ran) == ("permission.declined", "Wipe was not run: the person at JJ CAD's window said no.", [])
    assert session.ui.asked == [("planted.wipe", "Undo cannot bring back what it does", "The MCP client claude")]
    assert session.invoke("planted.wipe") is None and ran == [], "the person's own Cancel is no failure: nothing runs and nothing is said"
    assert session.run("planted.wipe") is None and ran == [] and len(session.ui.asked) == 3, "the old way in asks as well, and a no runs nothing"
    assert session.ui.asked[-2:] == [("planted.wipe", "Undo cannot bring back what it does", "")] * 2
    session.ui = Window(True)
    assert session.execute("planted.wipe", source="script").ok and session.ui.asked[-1][2] == "A script"
    assert session.execute("planted.wipe", source="assistant").ok and session.ui.asked[-1][2] == "The assistant"
    assert ran == ["script", "assistant"]


def test_a_destructive_command_with_nothing_at_risk_asks_nothing_and_its_own_question_is_the_persons_box(session):
    """New on a design with no unsaved changes destroys nothing; with some, its own box (Save, Don't Save, Cancel)
    is the question for the person at the window, and the window's box, naming who asks, for anyone else."""
    ran, own, risk = [], [], [""]
    plant(session, "planted.new", "destructive", ran, at_risk=lambda session, params: risk[0], confirm=lambda session: own.append("asked") or True)
    assert session.execute("planted.new", source="script").ok and own == [], "nothing at risk: no window is needed"
    risk[0] = "the unsaved changes to work.jjcad would be lost"
    assert session.execute("planted.new", source="script").error.code == "permission.needs_person"
    session.ui = Window(True)
    assert session.execute("planted.new").ok and own == ["asked"] and session.ui.asked == []
    assert session.execute("planted.new", source="script").ok and own == ["asked"]
    assert session.ui.asked == [("planted.new", "the unsaved changes to work.jjcad would be lost", "A script")]


def test_a_destructive_command_started_through_repeat_last_asks_as_it_does_started_directly(session):
    """Decision 307 (a): a command that starts another is judged by the class of the one it starts, when it starts
    it. Repeat Last is of class edit; what it repeats here is destructive."""
    from jjcad.plugins.shell import file_commands

    ran: list = []
    plant(session, "planted.wipe", "destructive", ran)
    PluginContext(session.registry, "planted").register_command(
        "planted.repeat", "Repeat Last", file_commands.repeat_last, kind="ui", permission="edit", repeatable=False
    )
    session.ui = Window(False)
    session.invoke("planted.wipe")
    assert session.ui.asked == [("planted.wipe", "Undo cannot bring back what it does", "")] and session.last_command == "planted.wipe"
    session.invoke("planted.repeat")
    assert len(session.ui.asked) == 2 and session.ui.asked[1] == session.ui.asked[0] and ran == [], "asked again, and Cancel keeps it from running"
    session.ui = Window(True)
    session.invoke("planted.repeat")
    assert ran == ["user"] and len(session.ui.asked) == 1


def test_an_export_over_another_existing_file_with_no_window_is_refused_without_the_start_option_and_written_with_it(tmp_path):
    """Decision 307 (b): the command's class stays external; a path naming a file that is already there, and is not
    the open design's own, makes that write destructive."""
    registry = Registry()

    def write(ctx, params):
        with open(params["path"], "w", encoding="utf-8") as out:
            out.write("exported")
        return params["path"]

    PluginContext(registry, "planted").register_command(
        "planted.export", "Export", lambda session: None, kind="operation", permission="external", params=TEXT, execute=write, at_risk=api.overwrites("path")
    )
    there, fresh = tmp_path / "there.dxf", tmp_path / "fresh.dxf"
    there.write_text("someone's drawing", encoding="utf-8")
    session = Session(registry)
    assert session.execute("planted.export", {"path": str(fresh)}, source="script").ok and fresh.read_text(encoding="utf-8") == "exported"
    refused = session.execute("planted.export", {"path": str(there)}, source="script")
    assert (refused.error.code, there.read_text(encoding="utf-8")) == ("permission.needs_person", "someone's drawing")
    assert refused.error.params == ("path",)
    assert refused.error.message == (
        "Export was not run: the file there.dxf is already there and would be written over, and nobody is at JJ CAD's window to ask. "
        "It runs when the person who starts this path allows destructive commands."
    )
    allowed = Session(registry, allow_destructive=True)
    for asked in (session, allowed):  # the open design's own file is Save As's alone to write, whatever the start (decision 643 (c))
        asked.document.path = str(there)
        own = asked.execute("planted.export", {"path": str(there)}, source="script")
        assert (own.error.code, own.error.params, there.read_text(encoding="utf-8")) == ("command.params.invalid", ("path",), "someone's drawing")
        assert own.error.message == "Export writes a file: there.dxf is this design's own file. Give the file another name."
        asked.document.path = None
    assert allowed.execute("planted.export", {"path": str(there)}, source="script").ok and there.read_text(encoding="utf-8") == "exported"
    window = Session(registry)
    window.ui = Window(False)
    assert window.execute("planted.export", {"path": str(there)}).error.code == "permission.declined"
    assert window.ui.asked == [("planted.export", "the file there.dxf is already there and would be written over", "")]


def test_a_command_that_writes_a_file_it_is_given_must_say_what_it_would_write_over():
    """So that no later export forgets decision 307 (b): an external command with a ``path`` parameter and no
    ``at_risk`` has a record that is not whole."""
    registry = Registry()
    PluginContext(registry, "planted").register_command("planted.export", "Export", lambda session: None, kind="operation", permission="external", params=TEXT)
    assert registry.validate() == [
        "planted.export: it writes the file its path names and does not say what it would write over (at_risk=overwrites('path'), decision 307)"
    ]
    registry.describe_command("planted.export", "planted", at_risk=api.overwrites("path"))
    assert registry.validate() == []
    # a file parameter under another name is known by its format
    named = {
        "type": "object",
        "properties": {"target": {"type": "string", "format": "path", "description": "The file to write."}},
        "additionalProperties": False,
    }
    registry.describe_command("planted.export", "planted", params=named, at_risk=None)
    assert registry.validate() == [
        "planted.export: it writes the file its target names and does not say what it would write over (at_risk=overwrites('target'), decision 307)"
    ]


def test_the_three_refusals_are_in_the_catalogue():
    assert {"permission.needs_person", "permission.machine_refused", "permission.declined"} <= set(api.ERROR_CODES)


SPEED = {"type": "object", "properties": {"speed": {"type": "number", "description": "The spindle's speed in turns a minute."}}, "additionalProperties": False}


def test_a_machine_command_answers_its_own_code_whatever_else_would_also_refuse_it(session):
    """Refused always, with ``permission.machine_refused``: a machine command that needs the window, does not apply
    right now, is given values that do not fit, or runs as a preview or inside a batch is told the one true reason,
    never one that reads as "mend this and try again"."""
    ran: list = []
    plant(session, "planted.jog", "machine", ran, needs=("window",), params=SPEED, enabled=lambda session: "The spindle is off")
    for answer in (
        session.execute("planted.jog", source="mcp:claude"),
        session.execute("planted.jog", {"feed": 3}, source="script"),
        session.execute("planted.jog", preview=True),
        session.batch("Job", [("planted.jog", None)]),
        Session(session.registry, allow_destructive=True).execute("planted.jog", source="script"),
    ):
        assert (answer.ok, answer.error.code) == (False, "permission.machine_refused"), answer.error
    with pytest.raises(api.CommandRefused) as refused:  # not CommandDisabled's "The spindle is off"
        session.invoke("planted.jog")
    assert refused.value.error.code == "permission.machine_refused" and ran == []


def test_a_command_with_no_class_runs_on_no_way_in(session):
    """A record without a class reaches the registry only round the plugin loader (the core's own call, a command
    described again): the class's check fails closed on it."""
    ran: list = []
    session.registry.register_command(CommandSpec("t.bare", "Bare", lambda session: ran.append("ran"), owner="t", kind="ui"))
    words = "Bare cannot be run: its record is not whole (t.bare: it has no permission class (read, edit, destructive, external, machine), and a command cannot be registered without one)."
    for way in (session.invoke, session.run):
        with pytest.raises(api.CommandRefused) as refused:
            way("t.bare")
        assert (refused.value.error.code, str(refused.value)) == ("command.record.invalid", words)
    assert session.execute("t.bare").error.code in ("command.not_executable", "command.record.invalid") and ran == []


def test_an_at_risk_that_fails_is_taken_to_be_at_risk_and_a_question_that_fails_runs_nothing(session, caplog):
    """``Session.execute`` raises nothing: a command's own ``at_risk`` or question that fails is a fault in the log,
    and the command does not run on the strength of it."""
    ran: list = []

    def broken(*args):
        raise RuntimeError("boom")

    plant(session, "planted.wipe", "destructive", ran, at_risk=broken)
    with caplog.at_level(logging.ERROR, logger="jjcad.core.permission"):
        refused = session.execute("planted.wipe", source="script")
    assert (refused.error.code, ran) == ("permission.needs_person", [])
    assert refused.error.message == (
        "Wipe was not run: what it would destroy could not be worked out, and nobody is at JJ CAD's window to ask. "
        "It runs when the person who starts this path allows destructive commands."
    )
    assert "boom" in caplog.text, "the fault is in the log with its traceback"
    session.ui = Window(True)
    assert session.execute("planted.wipe", source="script").ok and session.ui.asked == [
        ("planted.wipe", "what it would destroy could not be worked out", "A script")
    ]
    ran.clear()
    plant(session, "planted.new", "destructive", ran, confirm=broken)
    asked = session.execute("planted.new")  # the person's own question fails
    assert (asked.ok, asked.error.code, ran) == (False, "internal.error", [])
    with pytest.raises(api.CommandRefused):
        session.invoke("planted.new")
    session.ui.confirm_command = broken  # the window's box fails
    assert session.execute("planted.new", source="script").error.code == "internal.error" and ran == []


def test_a_file_that_cannot_be_looked_at_is_taken_to_be_at_risk(tmp_path, monkeypatch):
    """A path in a folder the person may not read: Windows refuses the look itself (winerror 5). The write is then
    handled as one over another file, not let through and not raised."""
    registry = Registry()
    wrote: list = []
    PluginContext(registry, "planted").register_command(
        "planted.export",
        "Export",
        lambda session: None,
        kind="operation",
        permission="external",
        params=TEXT,
        execute=lambda ctx, params: wrote.append(params["path"]),
        at_risk=api.overwrites("path"),
    )
    target = tmp_path / "out.dxf"
    real = Path.stat

    def stat(self, *args, **kwargs):
        if self.name == "out.dxf":
            raise PermissionError(13, "Access is denied")
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "stat", stat)
    refused = Session(registry).execute("planted.export", {"path": str(target)}, source="script")
    assert (refused.error.code, wrote) == ("permission.needs_person", [])
    assert refused.error.message.startswith("Export was not run: the file out.dxf could not be looked at and may be there to be written over, and nobody")
