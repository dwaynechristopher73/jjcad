"""The bundled MCP add-on (Phase 2.5 item E8): the server started as a subprocess (``python -m jjcad.plugins.mcp``) and
driven through the official SDK's own stdio client, as an MCP host drives it; one test reads the server's raw output.

Each server gets a JJ CAD data folder of its own (``JJCAD_DATA_DIR``), so its record of commands, its log and any
add-on it loads stay inside the test's folder; the folders it may read and write are named at its start."""

from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

import anyio
import pytest
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from mcp_types.version import LATEST_HANDSHAKE_VERSION

from jjcad.core.schema import check_schema
from jjcad.plugins.mcp import tools

ROOT = Path(__file__).resolve().parents[2]
TOOLS = (
    "list_commands",
    "describe_command",
    "execute",
    "batch",
    "inspect_design",
    "measure",
    "body_topology",
    "set_parameter",
    "screenshot",
    "export",
    "new_design",
    "open",
    "save",
    "crash_reports",
    "running",
)
READ_TOOLS = ("list_commands", "describe_command", "inspect_design", "measure", "body_topology", "screenshot", "crash_reports", "running")
LINE = {"points": [{"at": [0, 0]}, {"at": [30, 10]}]}
# An add-on with a machine command, as a third party's would register one (item E4's planted.jog).
MACHINE_ADDON = """from jjcad.api import Plugin


class MachineStub(Plugin):
    name = "machine_stub"
    version = "0.1.0"

    def activate(self, ctx):
        print("a person's add-on that prints as it loads")  # never onto the server's wire (the E8 review's major 6)
        ctx.register_command("stub.jog", "Jog Spindle", lambda session: None, kind="operation", permission="machine",
                             execute=lambda ctx, params: {"moved": True})
"""
MACHINE_MANIFEST = {  # since item E12 an add-on in the plugins folder carries its addon.json
    "id": "machine_stub",
    "version": "0.1.0",
    "api": ">=1.36, <2",
    "type": "addon",
    "entry": "__init__.py",
    "license": "MIT",
    "run_mode": "in_process",
    "permissions": {"machine": "Jog Spindle moves a machine's spindle."},
    "commands": {
        "stub.jog": {
            "one_liner": "Jogs a machine's spindle.",
            "when_to_use": "It stands in for a command that moves a machine. JJ CAD and its MCP server refuse it.",
            "fusion_equivalent": "",
            "synonyms": ["jog"],
        }
    },
}


@pytest.fixture
def place(tmp_path):
    """The test's own JJ CAD data folder, with the machine add-on in its plugins folder, and the work folder the server
    may use."""
    data, work = tmp_path / "data", tmp_path / "work"
    (data / "plugins" / "machine_stub").mkdir(parents=True)
    (data / "plugins" / "machine_stub" / "__init__.py").write_text(MACHINE_ADDON, encoding="utf-8")
    (data / "plugins" / "machine_stub" / "addon.json").write_text(json.dumps(MACHINE_MANIFEST), encoding="utf-8")
    work.mkdir()
    return tmp_path


def server(place: Path, *options: str) -> StdioServerParameters:
    env = dict(os.environ, JJCAD_DATA_DIR=str(place / "data"))
    return StdioServerParameters(command=sys.executable, args=["-m", "jjcad.plugins.mcp", "--folder", str(place / "work"), *options], env=env, cwd=str(ROOT))


def talk(params: StdioServerParameters, script) -> Any:
    """Start the server, run ``script(session)`` against it through the SDK's client, and give back what it returned."""

    async def main():
        with open(os.devnull, "w") as quiet:  # the server's log goes to its standard error: not the test's output
            async with stdio_client(params, errlog=quiet) as (read, write), ClientSession(read, write) as session:
                await session.initialize()
                return await script(session)

    return anyio.run(main)


def data(result) -> dict:
    """A tool's answer as data: its structured content."""
    return result.structured_content


def code(result) -> str:
    assert result.is_error, f"the call was not refused: {data(result)}"
    return data(result)["error"]["code"]


def test_the_server_lists_its_fifteen_tools_with_their_four_hints_and_runs_new_design_a_line_and_inspect_design(place):
    async def script(session):
        listed = (await session.list_tools()).tools
        new = await session.call_tool("new_design", {})
        sketch = await session.call_tool("execute", {"command": "sketch.create", "params": {"plane": "XY"}})
        line = await session.call_tool("execute", {"command": "sketch.line", "params": LINE})
        design = await session.call_tool("inspect_design", {})
        return listed, new, sketch, line, design

    listed, new, sketch, line, design = talk(server(place), script)
    assert tuple(tool.name for tool in listed) == TOOLS
    for tool in listed:
        hints = tool.annotations
        assert None not in (hints.read_only_hint, hints.destructive_hint, hints.idempotent_hint, hints.open_world_hint), f"{tool.name} leaves a hint unset"
        assert check_schema(tool.input_schema) == [], f"{tool.name}'s schema is outside the subset JJ CAD checks"
    by_name = {tool.name: tool for tool in listed}
    for name in READ_TOOLS:
        assert by_name[name].annotations.read_only_hint and not by_name[name].annotations.destructive_hint, f"{name} is a read tool"
    for name in ("execute", "batch", "new_design", "open"):  # each can run a destructive command: the host asks every time
        assert by_name[name].annotations.destructive_hint and (by_name[name].meta or {}).get(tools.ALWAYS_ASK) is True, name
    assert by_name["save"].annotations.open_world_hint and not (by_name["save"].meta or {}).get(tools.ALWAYS_ASK)
    assert not new.is_error and not sketch.is_error, (data(new), data(sketch))
    assert not line.is_error and data(line)["changed"]["added"] == ["Sketch1/L1"], data(line)
    summary = data(design)
    assert summary["sketches"][0]["name"] == "Sketch1" and summary["sketches"][0]["entities"] == 1, summary


def test_a_batch_with_a_failing_member_leaves_the_design_as_it_was(place):
    async def script(session):
        await session.call_tool("execute", {"command": "sketch.create", "params": {"plane": "XY"}})
        before = await session.call_tool("inspect_design", {"detail": "snapshot"})
        steps = [{"command": "sketch.line", "params": LINE}, {"command": "sketch.line", "params": {"points": [{"at": [0, 0]}]}}]
        failed = await session.call_tool("batch", {"label": "Two lines", "steps": steps})
        after = await session.call_tool("inspect_design", {"detail": "snapshot"})
        return before, failed, after

    before, failed, after = talk(server(place), script)
    assert code(failed) == "command.params.invalid", data(failed)
    assert data(failed)["value"][0]["ok"] is True, "the batch's first member did not run"
    assert data(after) == data(before), "a failed batch left the design changed"


def test_a_path_outside_the_folders_a_machine_command_and_a_destructive_command_are_refused_with_their_codes(place):
    outside = str(place / "elsewhere" / "part.jjcad")
    linked = str(place / "work" / ".." / "part.jjcad")  # inside by its letters, outside once resolved

    async def script(session):
        answers = {
            "open": await session.call_tool("open", {"path": outside}),
            "save": await session.call_tool("save", {"path": linked}),
            "execute": await session.call_tool("execute", {"command": "file.save_as", "params": {"path": outside}}),
        }
        commands = data(await session.call_tool("list_commands", {}))["commands"]
        jog = await session.call_tool("execute", {"command": "stub.jog"})
        await session.call_tool("execute", {"command": "solid.box"})  # the design now has unsaved changes
        new = await session.call_tool("new_design", {})
        return answers, commands, jog, new

    answers, commands, jog, new = talk(server(place), script)
    for name, answer in answers.items():
        assert code(answer) == tools.PATH_OUTSIDE, f"{name}: {data(answer)}"
    assert not (place / "part.jjcad").exists(), "a design was written outside the folders"
    ids = {command["id"] for command in commands}
    assert "solid.box" in ids and "stub.jog" not in ids, "a machine command is listed"
    assert code(jog) == "permission.machine_refused", data(jog)
    assert code(new) == "permission.needs_person", data(new)

    async def allowed(session):
        await session.call_tool("execute", {"command": "solid.box"})
        return await session.call_tool("new_design", {})

    assert not talk(server(place, "--allow-destructive"), allowed).is_error, "the start option did not allow New"


def test_the_folder_itself_a_link_out_of_it_and_a_batch_s_file_are_refused_and_nothing_is_written_outside(place):
    # the E8 review's round 1: blocker 1 (Save As on the folder's own name wrote <folder>.jjcad beside it), majors 2 and 3
    import _winapi

    work = place / "work"
    (place / "elsewhere").mkdir()
    _winapi.CreateJunction(str(place / "elsewhere"), str(work / "out"))  # a link inside the folder to a folder outside it
    svg = place / "elsewhere" / "shape.svg"
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg"><rect width="10" height="5"/></svg>', encoding="utf-8")

    async def script(session):
        await session.call_tool("execute", {"command": "solid.box"})
        answers = {
            "the folder": await session.call_tool("save", {"path": str(work)}),
            "the folder and a dot": await session.call_tool("execute", {"command": "file.save_as", "params": {"path": str(work) + "\\."}}),
            "through the link": await session.call_tool("save", {"path": str(work / "out" / "part.jjcad")}),
            "a file through the link": await session.call_tool("open", {"path": str(work / "out" / "part.jjcad")}),
        }
        await session.call_tool("execute", {"command": "sketch.create", "params": {"plane": "XY"}})
        before = data(await session.call_tool("inspect_design", {"detail": "snapshot"}))
        answers["a batch's file"] = await session.call_tool("batch", {"steps": [{"command": "sketch.insert_svg", "params": {"file": str(svg)}}]})
        after = data(await session.call_tool("inspect_design", {"detail": "snapshot"}))
        return answers, before, after

    answers, before, after = talk(server(place), script)
    for what, answer in answers.items():
        assert code(answer) == tools.PATH_OUTSIDE, f"{what}: {data(answer)}"
    assert not (place / "work.jjcad").exists() and not (place / "elsewhere" / "part.jjcad").exists(), "a design was written outside the folder"
    assert after == before, "a refused batch changed the design"


def test_the_folder_with_a_trailing_dot_or_space_a_stream_and_a_batch_s_second_step_are_refused_in_their_own_words(place):
    # the E8 review's round 2, notes 2, 4, 5 and 7 (S148): Windows trims a trailing dot or space, so `work.` and `work `
    # are the folder itself; a stream (a ':' past the drive) is never a file JJ CAD writes; every step of a batch is
    # judged, the second as the first (a batch writes no file: Export is refused inside a transaction)
    work = place / "work"
    shape = '<svg xmlns="http://www.w3.org/2000/svg"><rect width="10" height="5"/></svg>'
    svg, inner = place / "outside.svg", work / "inside.svg"
    svg.write_text(shape, encoding="utf-8")
    inner.write_text(shape, encoding="utf-8")

    async def script(session):
        await session.call_tool("execute", {"command": "solid.box"})
        answers = {
            "the folder and a dot": await session.call_tool("save", {"path": str(work) + "."}),
            "the folder and a space": await session.call_tool("save", {"path": str(work) + " "}),
            "a stream of a file inside": await session.call_tool("save", {"path": str(work / "part.jjcad") + ":hidden"}),
        }
        await session.call_tool("execute", {"command": "sketch.create", "params": {"plane": "XY"}})
        before = data(await session.call_tool("inspect_design", {"detail": "snapshot"}))
        steps = [{"command": "sketch.insert_svg", "params": {"file": str(inner)}}, {"command": "sketch.insert_svg", "params": {"file": str(svg)}}]
        answers["a batch's second step"] = await session.call_tool("batch", {"steps": steps})
        after = data(await session.call_tool("inspect_design", {"detail": "snapshot"}))
        return answers, before, after

    answers, before, after = talk(server(place), script)
    for what, answer in answers.items():
        assert code(answer) == tools.PATH_OUTSIDE, f"{what}: {data(answer)}"
    for what in ("the folder and a dot", "the folder and a space"):
        words = data(answers[what])["error"]["message"]
        assert "is a start folder itself: name a file inside it" in words, f"{what}: {words}"
    words = data(answers["a stream of a file inside"])["error"]["message"]
    assert "names a stream inside a file" in words, words
    assert not (place / "work..jjcad").exists() and not (place / "work .jjcad").exists(), "a design was written beside the folder"
    assert sorted(path.name for path in work.iterdir()) == ["inside.svg"], "a refused call wrote into the folder"
    assert after == before, "a refused batch changed the design"


def test_a_tool_s_arguments_outside_its_schema_are_refused_before_anything_runs(place):
    # the E8 review's major 4: the SDK applies no schema, so JJ CAD's own validator checks every call
    async def script(session):
        return {
            "too wide": await session.call_tool("screenshot", {"width": 5000}),
            "a key it does not take": await session.call_tool("running", {"verbose": True}),
            "no steps": await session.call_tool("batch", {"label": "Nothing"}),
            "summary": await session.call_tool("inspect_design", {}),
        }

    answers = talk(server(place), script)
    for what in ("too wide", "a key it does not take", "no steps"):
        assert code(answers[what]) == "command.params.invalid", f"{what}: {data(answers[what])}"
    assert data(answers["summary"])["features"] == [], "a refused call changed the design"


def test_on_a_start_that_allows_destructive_commands_a_tool_that_can_write_over_a_file_is_marked_destructive():
    # the E8 review's major 5: save and export write over a file that is there when the start allows it (decision 307 (b))
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import Registry
    from jjcad.core.session import Session

    registry = Registry()
    PluginManager(registry).discover_builtin()
    for allowed in (False, True):
        host = tools.Host(Session(registry, allow_destructive=allowed), tools.Options(allow_destructive=allowed))
        by_name = {tool.name: tool for tool in host.tools()}
        for name in ("save", "export"):
            hints, always_ask = host.hints(by_name[name])
            assert (hints["destructiveHint"], always_ask) == (allowed, allowed), (
                f"{name} on a start that {'allows' if allowed else 'refuses'} destructive commands"
            )


def test_started_read_only_the_server_lists_only_the_read_tools_and_refuses_an_edit_called_by_name(place):
    async def script(session):
        listed = (await session.list_tools()).tools
        commands = data(await session.call_tool("list_commands", {}))["commands"]
        by_tool = await session.call_tool("set_parameter", {"name": "L", "expression": "40 mm"})
        by_execute = await session.call_tool("execute", {"command": "solid.box"})
        summary = await session.call_tool("inspect_design", {})
        return listed, commands, by_tool, by_execute, summary

    listed, commands, by_tool, by_execute, summary = talk(server(place, "--read-only"), script)
    assert tuple(tool.name for tool in listed) == READ_TOOLS
    assert {command["permission"] for command in commands} == {"read"}, "an edit command is listed on a read-only start"
    assert code(by_tool) == tools.READ_ONLY and code(by_execute) == tools.READ_ONLY
    assert data(summary)["features"] == [], "the read-only server changed the design"


def test_a_client_on_the_2026_07_28_form_is_served_and_named_from_its_own_requests(place):
    """The SPEC's protocol is the specification of 2026-07-28 (S147's note): the SDK's own client in its default mode asks
    ``server/discover`` and speaks that form, with no initialize; the server runs its commands and names it
    ``mcp:<its name>`` from its requests, as it does after the older handshake."""
    from mcp.client.client import Client
    from mcp_types import Implementation

    async def main():
        with open(os.devnull, "w") as quiet:
            transport = stdio_client(server(place), errlog=quiet)
            async with Client(transport, client_info=Implementation(name="modern-client", version="1")) as client:
                version = client.session.protocol_version
                await client.call_tool("new_design", {})
                sketch = await client.call_tool("execute", {"command": "sketch.create", "params": {"plane": "XY"}})
                running = await client.call_tool("running", {})
                return version, sketch, running

    version, sketch, running = anyio.run(main)
    assert version == "2026-07-28", f"the client fell back to the {version} handshake"
    assert not sketch.is_error, data(sketch)
    assert data(running)["server"]["client"] == "mcp:modern-client", data(running)


def test_a_log_call_made_during_a_tool_leaves_stdout_holding_only_mcp_messages_and_the_server_ends_when_stdin_closes(place):
    env = dict(os.environ, JJCAD_DATA_DIR=str(place / "data"))
    messages = [
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": LATEST_HANDSHAKE_VERSION, "capabilities": {}, "clientInfo": {"name": "raw", "version": "1"}},
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        # every tool call is logged, and a refused command writes its own lines too
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "execute", "arguments": {"command": "sketch.line", "params": LINE}}},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "running", "arguments": {}}},
    ]
    proc = subprocess.Popen(
        [sys.executable, "-m", "jjcad.plugins.mcp", "--folder", str(place / "work")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        env=env,
        cwd=ROOT,
    )
    lines: queue.Queue = queue.Queue()
    errors: list[str] = []
    threading.Thread(target=lambda: [lines.put(line) for line in proc.stdout], daemon=True).start()
    threading.Thread(target=lambda: errors.extend(proc.stderr), daemon=True).start()
    seen: list[str] = []
    try:
        for message in messages:  # each request answered before the next is sent
            proc.stdin.write(json.dumps(message) + "\n")
            proc.stdin.flush()
            while "id" in message and message["id"] not in {json.loads(line).get("id") for line in seen if line.strip().startswith("{")}:
                seen.append(lines.get(timeout=60))
        proc.stdin.close()  # the server ends when its input closes
        code = proc.wait(timeout=60)
    finally:
        if proc.poll() is None:
            proc.kill()
    seen += list(lines.queue)
    for line in (line for line in seen if line.strip()):
        assert json.loads(line).get("jsonrpc") == "2.0", f"stdout holds a line that is not an MCP message: {line!r}"
    assert "MCP tool execute from mcp:raw" in "".join(errors), "the tool's log line is not on standard error"
    assert code == 0, f"the server did not end cleanly when its input closed: {code}"


def test_every_tool_s_hints_come_from_the_classes_of_what_it_can_run():
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import Registry
    from jjcad.core.session import Session

    registry = Registry()
    PluginManager(registry).discover_builtin()
    host = tools.Host(Session(registry), tools.Options())
    by_name = {tool.name: tool for tool in host.tools()}
    assert host.hints(by_name["set_parameter"])[0] == {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False}
    assert host.hints(by_name["export"])[0]["openWorldHint"] is True and host.hints(by_name["export"])[1] is False
    assert host.hints(by_name["new_design"]) == ({"readOnlyHint": False, "destructiveHint": True, "idempotentHint": False, "openWorldHint": False}, True)
    assert all(host.hints(by_name[name])[0]["readOnlyHint"] for name in READ_TOOLS)


def test_insert_dxf_of_a_large_drawing_through_the_mcp_path_places_it_and_the_design_read_back_holds_its_pieces(place):
    """Item E28 and the charter's AI parity (decisions 619 and 620): an AI inserts a large DXF, 12,000 lines, through
    the execute tool, opens the new sketch (``sketch.edit``) and reads it back through ``inspect_design``: it holds every
    line where the file has it."""
    import ezdxf

    doc = ezdxf.new("R2010")
    for n in range(12_000):
        doc.modelspace().add_line((n * 0.5, 0.0), (n * 0.5, 10.0))
    path = place / "work" / "large.dxf"
    doc.saveas(path)

    async def script(session):
        await session.call_tool("new_design", {})
        made = await session.call_tool("execute", {"command": "sketch.insert_dxf", "params": {"file": str(path), "plane": "XY", "units": "mm"}})
        opened = await session.call_tool("execute", {"command": "sketch.edit", "params": {"sketch": "Sketch1"}})
        design = await session.call_tool("inspect_design", {"detail": "snapshot"})
        return made, opened, design

    made, opened, design = talk(server(place), script)
    assert not made.is_error and data(made)["value"]["entities"] == 12_000, data(made)
    assert data(made)["value"]["sketches"] == ["Sketch1"] and not opened.is_error, data(opened)
    held = data(design)["sketch"]
    assert held["name"] == "Sketch1" and len(held["entities"]) == 12_000
    ends = sorted((tuple(e["points"]["start"]), tuple(e["points"]["end"])) for e in held["entities"].values() if e["type"] == "line")
    assert ends == [((n * 0.5, 0.0), (n * 0.5, 10.0)) for n in range(12_000)], "the lines read back are not the file's"
