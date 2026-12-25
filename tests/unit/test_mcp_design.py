"""Phase 2.5 item E8d (decisions 631 and 643): through the MCP add-on a saved design opens with its bodies and its
sketches and is saved back as it was but for the edit, an export never takes the design's place, and what is unsaved
when the client leaves is kept.

"Through the server" is the SDK's own client on the server as a subprocess, each with a JJ CAD data folder of its own, as
``test_mcp_server.py`` runs it; the server's own loop is judged in this process on the SDK's in-memory streams, where its
minute can be shortened."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import anyio
import ezdxf
import pytest
from mcp import ClientSession
from mcp.shared.memory import create_client_server_memory_streams
from mcp_types.version import LATEST_HANDSHAKE_VERSION

from jjcad import api
from jjcad.core import fileformat, launch, logging_setup, permission, recovery
from jjcad.core.plugins import plugin_manager
from jjcad.core.preferences import DEFAULTS, Preferences
from jjcad.core.registry import Registry
from jjcad.core.registry import registry as global_registry
from jjcad.core.schema import validate
from jjcad.core.session import Session
from jjcad.plugins.mcp import server as mcp_server
from jjcad.plugins.mcp import tools
from tests.unit.test_mcp_server import ROOT, code, data, server, talk
from tests.unit.test_recovery import registry  # noqa: F401 - the process's own registry with every built-in plug-in, as a launch loads it

FUZZ = ROOT / "tests" / "data" / "fuzz" / "jjcad"
BOX = {"length": 40.0, "width": 20.0, "height": 10.0}


@pytest.fixture
def place(tmp_path):
    """The test's own JJ CAD data folder and the work folder the server may use."""
    (tmp_path / "data").mkdir()
    (tmp_path / "work").mkdir()
    return tmp_path


@pytest.fixture
def start_session(monkeypatch):
    """A launch's session made in this process, its plug-ins taken out again. The crash reports are left out: they would
    take pytest's own fault handler and hold a report open for the rest of the run (they are judged in a process of their own)."""
    monkeypatch.setattr(logging_setup, "install_crash_reports", lambda on_report=None: None)
    global_registry.clear()
    yield launch.start_session
    plugin_manager.unload_all()
    global_registry.clear()


def history(path: Path) -> dict:
    with zipfile.ZipFile(path) as zf:
        return json.loads(zf.read("history.json"))


PICTURE = b"\x89PNG\r\n\x1a\n" + b"the picture the window drew of the design"


def members(path: Path) -> dict[str, bytes]:
    """Every member of a design's file but its history, as it is."""
    with zipfile.ZipFile(path) as zf:
        return {name: zf.read(name) for name in zf.namelist() if name != "history.json"}


def done(session: Session, command: str, params: dict | None = None) -> None:
    result = session.execute(command, params or {})
    assert result.ok, result.error


def bracket(registry, path: Path) -> None:  # noqa: F811
    """A design as the window makes and saves it: Sketch1 with the dimension d1, the parameter W read from it and Box1
    of length W."""
    session = Session(registry)
    done(session, "sketch.create", {"plane": "XY"})
    done(session, "sketch.line", {"points": [{"at": [0, 0]}, {"at": [30, 0]}]})
    done(session, "sketch.dimension", {"refs": ["L1.start", "L1.end"], "type": "distance", "value": "30"})
    done(session, "sketch.finish")
    done(session, "parameters.set", {"name": "W", "expression": "d1 * 2"})
    done(session, "solid.box", {**BOX, "length": "W"})
    session.save(path, thumbnail=PICTURE)


def test_a_design_the_window_saved_opens_through_the_server_with_its_body_and_sketch_and_is_saved_back_as_it_was_but_for_the_edit(place, registry):  # noqa: F811
    path = place / "work" / "bracket.jjcad"
    bracket(registry, path)
    before, others = history(path), members(path)
    assert others["thumbnail.png"] == PICTURE and before["parameters"]["W"]["expr"] == "d1 * 2" and [f["type"] for f in before["features"]] == ["Sketch", "Box"]

    async def script(session):
        opened = await session.call_tool("open", {"path": str(path)})
        design = await session.call_tool("inspect_design", {})
        measured = await session.call_tool("measure", {})
        edit = await session.call_tool("set_parameter", {"name": "H", "expression": "5 mm"})
        saved = await session.call_tool("save", {})
        return opened, design, measured, edit, saved

    opened, design, measured, edit, saved = talk(server(place), script)
    assert not opened.is_error and data(opened)["value"]["message"] == "", data(opened)
    summary = data(design)
    assert [body["id"] for body in summary["bodies"]] == ["Body1"] and [s["name"] for s in summary["sketches"]] == ["Sketch1"], summary
    assert summary["sketches"][0]["entities"] == 1, summary
    assert "60" in json.dumps(data(measured)), "Box1 is not W long"  # W is 2 x 30 mm
    assert not edit.is_error and not saved.is_error, (data(edit), data(saved))
    after = history(path)
    assert after["parameters"].pop("H")["expr"] == "5 mm"
    after["parameter_order"].remove("H")
    assert after == before and members(path) == others, "the save through the server changed more than the edit"
    assert [f["owner"]["addon"] for f in after["features"]] == ["sketch", "solid"]


def test_a_sketch_of_an_opened_design_is_exported_with_every_point_it_holds(place):
    path = place / "work" / "outline.jjcad"
    shutil.copy(ROOT / "tests" / "data" / "free_outline.jjcad", path)
    drawing = place / "work" / "outline.dxf"

    async def script(session):
        opened = await session.call_tool("open", {"path": str(path)})
        return opened, await session.call_tool("export", {"format": "dxf", "sketch": "Sketch1", "path": str(drawing)})

    opened, exported = talk(server(place), script)
    assert not opened.is_error and not exported.is_error, (data(opened), data(exported))
    assert data(exported)["value"]["entities"] == 2, data(exported)
    held = list(ezdxf.readfile(drawing).modelspace())
    assert sorted(e.dxftype() for e in held) == ["LINE", "LWPOLYLINE"]
    assert next(len(e) for e in held if e.dxftype() == "LWPOLYLINE") == 1001


def test_a_damaged_design_is_refused_in_words_through_the_server_and_the_next_call_answers(place):
    names = ("bef7ea1c57e4545b.jjcad", "f14f95eedfbc4bed.jjcad")  # item E29's two: a spline that ended the app, an arc
    for name in names:
        shutil.copy(FUZZ / name, place / "work" / name)

    async def script(session):
        answers = []
        for name in names:
            answers.append(await session.call_tool("open", {"path": str(place / "work" / name)}))
            answers.append(await session.call_tool("running", {}))
        return answers

    first, after_first, second, after_second = talk(server(place), script)
    assert code(first) == "file.check" and code(second) == "file.check"
    for answer in (after_first, after_second):
        assert not answer.is_error and data(answer)["design"]["path"] == "", data(answer)


# -- the registry a file is read with -----------------------------------------------------------------------------------
def test_a_session_on_a_registry_of_its_own_opens_no_design_and_no_recovery_copy_and_says_the_fault_is_jj_cads(registry, tmp_path):  # noqa: F811
    path = tmp_path / "bracket.jjcad"
    bracket(registry, path)
    unsaved = Session(registry)
    done(unsaved, "solid.box", BOX)
    copy = unsaved.recovery.write()
    unsaved.recovery.close(keep=True)
    whole = path.read_bytes()
    other = Session(Registry())
    held = other.document
    for ask in (lambda: other.open(path), lambda: other.open_recovered(copy.name.removesuffix(".jjcad"))):
        with pytest.raises(RuntimeError) as refused:
            ask()
        assert refused.value.code == "session.registry"
        assert str(refused.value) == (
            "Nothing was opened, and the file is as it was: JJ CAD has a fault of its own "
            "(this session's commands and the reader of design files use two different registries)."
        )
    assert other.document is held and not other.dirty and path.read_bytes() == whole and copy.is_file()
    assert [f.name for f in Session(registry).open(path).features] == ["Sketch1", "Box1"]  # the process's own reads it


# -- the design's own file ----------------------------------------------------------------------------------------------
OWN = "writes a drawing: bracket.jjcad is this design's own file. Give the drawing another name."


@pytest.mark.parametrize("options", [(), ("--allow-destructive",)], ids=["a default start", "a start that allows destructive commands"])
def test_an_export_to_the_designs_own_file_is_refused_through_the_server_and_the_file_is_byte_for_byte_as_it_was(place, registry, options):  # noqa: F811
    path = place / "work" / "bracket.jjcad"
    bracket(registry, path)
    whole = path.read_bytes()
    other_case = str(path.with_name("BRACKET.JJCAD"))  # one file to Windows

    async def script(session):
        await session.call_tool("open", {"path": str(path)})
        answers = {kind: await session.call_tool("export", {"format": kind, "sketch": "Sketch1", "path": str(path)}) for kind in ("dxf", "svg")}
        answers["another case"] = await session.call_tool("execute", {"command": "sketch.export_dxf", "params": {"sketch": "Sketch1", "path": other_case}})
        answers["save as"] = await session.call_tool("save", {"path": str(path)})  # the exemption stands for Save As
        return answers

    answers = talk(server(place, *options), script)
    for kind, label in (("dxf", "Export DXF"), ("svg", "Export SVG")):
        assert code(answers[kind]) == "command.params.invalid", data(answers[kind])
        error = data(answers[kind])["error"]
        assert (error["message"], error["params"]) == (f"{label} {OWN}", ["path"])
    assert code(answers["another case"]) == "command.params.invalid"
    assert not answers["save as"].is_error, data(answers["save as"])
    assert path.read_bytes() == whole
    assert [p.name for p in path.parent.iterdir()] == ["bracket.jjcad"]


def test_no_yes_and_no_link_lets_an_export_take_the_designs_place_and_another_file_is_asked_about_as_before(registry, tmp_path):  # noqa: F811
    path = tmp_path / "bracket.jjcad"
    bracket(registry, path)
    session = Session(registry, allow_destructive=True)
    session.open(path)
    whole = path.read_bytes()
    linked = tmp_path / "drawing.dxf"
    os.link(path, linked)  # the same file under another name
    with pytest.raises(Exception, match="this design's own file") as refused:  # the window's save dialog asked "replace it?": the yes is no way past it
        session.invoke("sketch.export_dxf", {"sketch": "Sketch1", "path": str(linked)}, asked=True)
    assert refused.value.error.code == "command.params.invalid" and path.read_bytes() == whole
    there = tmp_path / "there.dxf"
    there.write_text("someone's drawing", encoding="utf-8")
    asked = Session(registry)
    asked.open(path)
    answer = asked.execute("sketch.export_dxf", {"sketch": "Sketch1", "path": str(there)}, source="script")
    assert answer.error.code == "permission.needs_person" and there.read_text(encoding="utf-8") == "someone's drawing"
    assert session.execute("sketch.export_dxf", {"sketch": "Sketch1", "path": str(there)}, source="script").ok
    default = permission.overwrites()  # the parameter "path", and "file" for what it writes
    assert (default.param, default.writes) == ("path", "file") and default(asked, {"path": str(there)}).startswith("the file there.dxf is already there")
    assert permission.own_file(asked, "") == permission.own_file(asked, None) == permission.own_file(asked, "a\x00b") == ""
    assert permission.own_file(asked, tmp_path / "none.jjcad") == permission.own_file(Session(registry), path) == ""
    path.rename(tmp_path / "moved.jjcad")  # its name is the design's still: the next Save writes there
    gone = asked.execute("sketch.export_svg", {"sketch": "Sketch1", "path": str(tmp_path / "BRACKET.jjcad")}, source="script")
    assert gone.error.code == "command.params.invalid" and not path.exists()
    assert asked.execute("file.save", {}, source="script").ok and path.is_file()


# -- what is unsaved when the client leaves -----------------------------------------------------------------------------
def test_three_edits_and_the_client_leaves_one_recovery_copy_that_opens_to_the_three_and_a_saved_design_leaves_none(place, registry, monkeypatch):  # noqa: F811
    monkeypatch.setenv("JJCAD_DATA_DIR", str(place / "data"))

    async def edits(session):
        for length in (10.0, 20.0, 30.0):
            made = await session.call_tool("execute", {"command": "solid.box", "params": {**BOX, "length": length}})
            assert not made.is_error, data(made)
        return data(await session.call_tool("running", {}))["design"]["recovery"]

    told = talk(server(place), edits)
    assert told == {"written": "", "file": "", "why": "The first is written 5 minutes after the first unsaved change, or when this server ends."}
    (copy,) = recovery.copies()  # its lock is given up: the window's next launch offers it
    assert copy.name == "Untitled" and [p.name for p in copy.file.parent.iterdir()] == [copy.file.name]
    session = Session(registry)
    session.open_recovered(copy.id)
    assert [f.params["length"] for f in session.document.features] == [10.0, 20.0, 30.0] and len(session.document.bodies) == 3
    session.recovery.close(keep=True)
    recovery.delete(copy.id)

    async def saved(session):
        await edits(session)
        answer = await session.call_tool("save", {"path": str(place / "work" / "three.jjcad")})
        assert not answer.is_error, data(answer)
        return data(await session.call_tool("running", {}))["design"]["recovery"]

    assert talk(server(place), saved) == {"written": "", "file": "", "why": "Nothing in the design is unsaved."}
    assert list(logging_setup.recovery_dir().iterdir()) == []


def test_a_server_ended_with_no_word_to_it_leaves_the_copy_its_own_loop_wrote_with_no_call_coming(start_session):
    """The loop as the server runs it, its minute shortened, on the SDK's in-memory streams."""
    session = start_session()
    host = tools.Host(session, tools.Options())
    seen: dict = {}

    async def until(what) -> None:
        with anyio.fail_after(20):
            while not what():
                await anyio.sleep(0.05)

    async def main() -> None:
        async with create_client_server_memory_streams() as (near, far), anyio.create_task_group() as tasks:
            tasks.start_soon(mcp_server.answer, host, far[0], far[1], 0.01)
            async with ClientSession(near[0], near[1]) as client:
                await client.initialize()
                await client.call_tool("running", {})
                await anyio.sleep(1.2)
                seen["nothing unsaved"] = session.recovery.file
                await client.call_tool("execute", {"command": "solid.box", "params": BOX})
                await until(lambda: session.recovery.file is not None)  # no call comes meanwhile
                seen["first"] = session.recovery.file
                seen["running"] = data(await client.call_tool("running", {}))["design"]["recovery"]
                await client.call_tool("execute", {"command": "solid.box", "params": BOX})
                await until(lambda: len(fileformat.load(seen["first"]).features) == 2)

                def full(*_args):
                    raise OSError(28, "No space left on device")

                write, fileformat.write_copy = fileformat.write_copy, full
                try:
                    await client.call_tool("execute", {"command": "solid.box", "params": BOX})
                    await until(lambda: session.recovery.problem)
                    seen["full"] = data(await client.call_tool("running", {}))["design"]["recovery"]
                finally:
                    fileformat.write_copy = write
            tasks.cancel_scope.cancel()  # the server is stopped with its client's input still open

    anyio.run(main)
    assert seen["nothing unsaved"] is None
    assert seen["running"]["file"] == str(seen["first"]) and seen["running"]["written"] and seen["running"]["why"] == ""
    assert seen["full"]["why"] == "The recovery copy could not be written: No space left on device." and seen["full"]["file"] == str(seen["first"])
    (copy,) = recovery.copies()
    assert copy.file == seen["first"] and len(fileformat.load(copy.file).features) == 3, "the end did not write what was unsaved"


def test_a_client_that_dies_with_answers_on_their_way_leaves_the_work_kept_and_no_crash_report(place, monkeypatch):
    monkeypatch.setenv("JJCAD_DATA_DIR", str(place / "data"))
    proc = subprocess.Popen(
        [sys.executable, "-m", "jjcad.plugins.mcp"], cwd=ROOT, env=dict(os.environ), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
    )

    def ask(number: int, method: str, params: dict) -> None:
        proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": number, "method": method, "params": params}).encode() + b"\n")
        proc.stdin.flush()

    try:
        ask(1, "initialize", {"protocolVersion": LATEST_HANDSHAKE_VERSION, "capabilities": {}, "clientInfo": {"name": "raw", "version": "1"}})
        assert proc.stdout.readline()
        ask(2, "tools/call", {"name": "execute", "arguments": {"command": "solid.box", "params": BOX}})
        assert b"Body1" in proc.stdout.readline()
        for number in (3, 4, 5):  # each answer is far larger than a pipe holds: the server is in the middle of writing it
            ask(number, "tools/call", {"name": "list_commands", "arguments": {}})
        assert proc.stdout.read(1)
        proc.stdout.close()
        proc.stdin.close()
        assert proc.wait(60) == 0
    finally:
        if proc.poll() is None:
            proc.kill()
    assert list(logging_setup.crashes_dir().iterdir()) == []
    assert "The connection to the client failed before an answer was written" in (logging_setup.logs_dir() / "jjcad-mcp.log").read_text(encoding="utf-8")
    (copy,) = recovery.copies()
    assert [f.name for f in fileformat.load(copy.file).features] == ["Box1"]


def test_a_server_started_with_no_folder_says_that_nothing_can_be_saved(place):
    params = server(place)
    params.args = [a for a in params.args if a not in ("--folder", str(place / "work"))]

    async def script(session):
        return data(await session.call_tool("running", {}))["server"]

    told = talk(params, script)
    assert told["folders"] == [] and told["saving"].startswith("Nothing can be opened, saved or exported: this server was started with no folder.")

    async def named(session):
        return data(await session.call_tool("running", {}))["server"]

    assert talk(server(place), named)["saving"] == ""


# -- the person's own preferences ---------------------------------------------------------------------------------------
def test_the_servers_designs_start_in_the_persons_unit_and_a_clients_preferences_never_reach_his_file(place):
    file = place / "data" / "preferences.json"
    file.write_text(json.dumps({"schema_version": 1, "default_design_unit": "in", "recovery_minutes": 20}), encoding="utf-8")
    whole = file.read_bytes()

    async def script(session):
        first = data(await session.call_tool("inspect_design", {}))
        new = await session.call_tool("new_design", {})
        put = await session.call_tool("execute", {"command": "app.preferences.set", "params": {"default_design_unit": "ft", "recovery_minutes": 10}})
        after = await session.call_tool("new_design", {})
        units = await session.call_tool("execute", {"command": "document.units", "params": {"unit": "cm", "set_default": True}})
        again = await session.call_tool("execute", {"command": "document.units", "params": {"unit": "cm", "set_default": True}})
        plain = await session.call_tool("execute", {"command": "document.units", "params": {"unit": "mm"}})
        return first, new, put, after, units, again, plain

    first, new, put, after, units, again, plain = talk(server(place), script)
    assert first["unit"] == "in" and data(new)["value"]["unit"] == "in"
    said = "preferences.json was not changed: a preference set through the MCP server holds until the server ends"
    assert data(put)["value"] == {"values": {"default_design_unit": "ft", "recovery_minutes": 10}, "problem": said}
    assert data(after)["value"]["unit"] == "ft", "the preference does not hold for the server's own run"
    assert data(units)["value"] == data(again)["value"] == {"unit": "cm", "default": "cm", "problem": said}
    assert data(plain)["value"] == {"unit": "mm", "default": "cm", "problem": ""}
    assert file.read_bytes() == whole


# -- a path's drive or share, and a number no float holds ---------------------------------------------------------------
def test_a_path_on_a_share_or_a_drive_no_start_folder_is_on_is_outside_before_the_file_system_is_asked(tmp_path, monkeypatch):
    work = tmp_path / "work"
    work.mkdir()
    real, asked = os.path.realpath, []

    def realpath(path, **more):
        asked.append(str(path))
        return real(path, **more)

    monkeypatch.setattr(os.path, "realpath", realpath)
    share = r"203.0.113.7\share\x.jjcad"
    free = next(f"{letter}:" for letter in "QRSTUVWXYZ" if letter != work.drive[0].upper())
    far = [
        rf"\\{share}",
        "//203.0.113.7/share/x.jjcad",
        rf"\\?\UNC\{share}",
        rf"\??\UNC\{share}",
        rf"\.\??\UNC\{share}",
        "/??/UNC/203.0.113.7/share/x.jjcad",
        rf"{free}\x.jjcad",
    ]
    for path in far:
        assert tools.where(path, (str(work),)) == "outside", path
        assert asked == [str(work)], f"the file system was asked about {path}"
        asked.clear()
    assert tools.where(str(work / "x.jjcad"), (str(work),)) == "inside" and tools.where(str(work).upper() + "\\x.jjcad", (str(work),)) == "inside"
    assert tools.where(str(work), (str(work),)) == "folder" and tools.where(str(tmp_path / "x.jjcad"), (str(work),)) == "outside"
    assert tools.where(str(work / "x.jjcad"), ()) == "outside"
    monkeypatch.chdir(work)
    assert tools.where("x.jjcad", (str(work),)) == "inside" and tools.where("x.jjcad", (".",)) == "inside"


def test_a_start_folder_reached_through_a_link_to_another_place_takes_paths_by_either_name(tmp_path, monkeypatch):
    """The person's own folder may be a link: its drive as he wrote it and the drive it leads to are both near."""
    work = tmp_path / "work"
    work.mkdir()
    real = os.path.realpath
    monkeypatch.setattr(
        os.path, "realpath", lambda path, **more: real(path, **more).replace(str(work), r"Q:\deep") if str(path).startswith(str(work)) else str(path)
    )
    for path in (str(work / "x.jjcad"), r"Q:\deep\x.jjcad"):
        assert tools.where(path, (str(work),)) == "inside", path
    assert tools.where(r"R:\deep\x.jjcad", (str(work),)) == "outside"


HUGE = 10**400


def test_a_refusal_quotes_a_long_value_to_its_two_hundredth_character_and_a_number_python_will_not_write_by_name():
    text = {"type": "number"}
    whole, long = "x" * 198, "x" * 199  # with its quotes 200 characters, and 201
    assert validate(whole, text, "size") == [f"size must be a number, not '{whole}'"]
    assert validate(long, text, "size") == [f"size must be a number, not '{long}..."]
    assert validate([10**5000], text, "size") == ["size must be a number, not a value with a number too long to write out"]
    assert validate(5, {"type": "object", "format": "data"}, "params") == ["params must be an object of named values, not 5"]
    assert validate("a\x00b", {"type": "string", "format": "path"}, "path") == [r"path must be a path, not 'a\x00b'"]


def test_a_whole_number_past_any_float_is_refused_in_words_by_the_command_and_by_the_tool(place, registry):  # noqa: F811
    session = Session(registry)
    refused = session.execute("solid.box", {**BOX, "length": HUGE})
    assert (refused.ok, refused.error.code, refused.error.params) == (False, "command.params.invalid", ("length",))
    assert refused.error.message.startswith("Box: length must be a number or an expression, not 1000") and len(refused.error.message) < 300
    for value in (10**5000, [10**5000]):  # past what Python writes out in digits
        assert session.execute("solid.box", {**BOX, "length": value}).error.code == "command.params.invalid"
    assert validate(HUGE, {"type": "number", "minimum": 0}) and validate([HUGE, 0], {"type": "array", "format": "point"}) and not session.document.features
    host = tools.Host(session, tools.Options())
    assert host.call("set_parameter", {"name": "L", "value": 10**5000})[1].code == "command.params.invalid"

    async def script(client):
        by_command = await client.call_tool("execute", {"command": "solid.box", "params": {**BOX, "length": HUGE}})
        by_tool = await client.call_tool("set_parameter", {"name": "L", "value": HUGE})
        return by_command, by_tool, await client.call_tool("inspect_design", {})

    by_command, by_tool, design = talk(server(place), script)
    assert code(by_command) == code(by_tool) == "command.params.invalid"
    assert data(design)["features"] == []


def test_a_fault_in_the_check_of_a_tools_arguments_is_an_answer_and_not_an_exception(registry, monkeypatch):  # noqa: F811
    def broken(*_args):
        raise OverflowError("int too large to convert to float")

    monkeypatch.setattr(tools, "validate_params", broken)
    out, error = tools.Host(Session(registry), tools.Options()).call("running", {})
    assert out == {} and error.code == "internal.error"


# -- the server's own log and its crash reports -------------------------------------------------------------------------
def test_the_server_logs_to_a_file_of_its_own_and_keeps_both_crash_reports(place, monkeypatch):
    monkeypatch.setenv("JJCAD_DATA_DIR", str(place / "data"))
    app_log = logging_setup.logs_dir() / "jjcad.log"
    assert logging_setup.APP_LOG == app_log.name
    app_log.write_text("the window's own line\n", encoding="utf-8")
    crashes = logging_setup.crashes_dir()
    (crashes / "native-20261224-120000-1.txt").write_text("Traceback:\nWindows fatal exception: access violation\n", encoding="utf-8")  # an earlier run's

    async def script(session):
        reports = data(await session.call_tool("crash_reports", {}))["reports"]
        return [r["name"] for r in reports], sorted(p.name for p in crashes.glob("native-*.txt"))

    reports, kept_open = talk(server(place), script)
    assert reports == ["crash-20261224-120000.txt"] and len(kept_open) == 1, "the earlier crash is not collected, or no report is kept open"
    assert [p.name for p in crashes.iterdir()] == ["crash-20261224-120000.txt"], "a normal end left its report"
    log = (logging_setup.logs_dir() / "jjcad-mcp.log").read_text(encoding="utf-8")
    assert "JJ CAD MCP server: folders" in log and "MCP tool crash_reports" in log
    assert app_log.read_text(encoding="utf-8") == "the window's own line\n"

    fault = "from jjcad.plugins.mcp import server, tools; server.start(tools.Options()); raise RuntimeError('a fault of the server')"
    ended = subprocess.run([sys.executable, "-c", fault], cwd=ROOT, env=dict(os.environ), capture_output=True, text=True, timeout=120)
    assert ended.returncode == 1 and ended.stdout == ""
    (report,) = [p for p in crashes.glob("crash-*.txt") if p.name != "crash-20261224-120000.txt"]
    assert "RuntimeError: a fault of the server" in report.read_text(encoding="utf-8")


@pytest.mark.parametrize("held", ["the run is not his", ""], ids=["a held run", "his own"])
def test_the_preferences_a_launch_reads_are_the_persons_and_only_a_held_run_leaves_the_file(start_session, held):
    path = logging_setup.app_data_dir() / "preferences.json"
    session = start_session(preferences_held=held)
    assert session.registry is global_registry and session.preferences.to_dict() == DEFAULTS and not session.allow_destructive
    answer = session.execute("app.preferences.set", {"show_tooltips": False})
    assert answer.value == {"values": {"show_tooltips": False}, "problem": held} and path.exists() == (held == "")


def test_preferences_read_with_no_word_of_a_held_run_are_written_as_ever():
    for made in (Preferences.load(), Preferences(logging_setup.app_data_dir() / "other.json")):
        made.set("show_tooltips", False)
        assert made.save_error == "" and json.loads(made.path.read_text(encoding="utf-8"))["show_tooltips"] is False


def test_the_first_designs_record_of_commands_begins_in_the_persons_unit_and_replays_to_the_same_design(start_session):
    (logging_setup.app_data_dir() / "preferences.json").write_text(json.dumps({"schema_version": 1, "default_design_unit": "in"}), encoding="utf-8")
    session = start_session()
    done(session, "parameters.set", {"name": "W", "expression": "2"})  # a plain number, read in the design's unit
    record = api.read_journal(session.journal.path)
    assert record[0]["design"] == {"start": "new", "path": None, "unit": "in"} and session.document.parameters["W"]["value"] == pytest.approx(50.8)
    again = Session(global_registry)
    api.replay(again, record)
    assert again.document.parameters["W"]["value"] == pytest.approx(50.8), "the record replays in another unit"


def test_a_launch_hands_on_what_shows_a_crash_and_whether_destructive_commands_may_run(start_session, monkeypatch):
    seen = []
    monkeypatch.setattr(logging_setup, "install_crash_reports", seen.append)
    assert start_session(on_crash=print, allow_destructive=True).allow_destructive and seen == [print]


def test_nothing_a_test_here_starts_in_this_process_leaves_a_crash_report_open_in_it():
    assert logging_setup._native is None, "a test opened a crash report in the test process and took its fault handler"
