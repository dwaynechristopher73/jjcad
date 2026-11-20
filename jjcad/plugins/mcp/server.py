"""The MCP add-on's server: JJ CAD over MCP's stdio transport on a design with no window (Phase 2.5 item E8).

    python -m jjcad.plugins.mcp --folder <folder> [--folder <folder> ...] [--allow-destructive] [--read-only]
    python -m jjcad --mcp ...            the same, through JJ CAD's own entry point (a frozen build's)

On the official MCP SDK (``mcp`` 2.3.0, the ``mcp`` install group; decision 303: this process alone imports it). The
SDK's low-level ``Server`` advertises each tool's schema and never applies it, so ``tools.Host`` checks every call
with JJ CAD's own validator; a refusal goes back as a result with ``isError`` true, its error object as structured
content and its sentence as text (the specification: errors "SHOULD be reported inside the result object"). The
protocol is the specification of 2026-07-28 and, through the SDK, the session handshake older clients use.

Only MCP messages go to standard output ("The server MUST NOT write anything to its stdout that is not a valid MCP
message"): logging goes to standard error and JJ CAD's log file, the plugins load with Python's output sent to
standard error, and the SDK's ``stdio_server`` points the process's own output at standard error while it serves. The
server ends when standard input closes.
"""

from __future__ import annotations

import argparse
import base64
import contextlib
import json
import logging
import sys
from typing import Any

import anyio
import mcp_types as types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

from jjcad import __version__
from jjcad.api import Session
from jjcad.plugins.mcp.tools import ALWAYS_ASK, Host, Options

log = logging.getLogger(__name__)

INSTRUCTIONS = (
    "JJ CAD, a CAD program, serving one design with no window. Call list_commands first, then describe_command for the "
    "values a command takes; execute runs one command and batch several as one undo step. Files are read and written "
    "only inside the folders this server was started with."
)


def client_name(ctx: Any) -> str:
    """The client's own name from its initialize request (or the request's envelope), for ``mcp:<client>``."""
    for owner in (getattr(ctx, "session", None), getattr(getattr(ctx, "session", None), "connection", None)):
        params = getattr(owner, "client_params", None)
        info = getattr(params, "client_info", None)
        name = getattr(info, "name", None)
        if isinstance(name, str) and name.strip():
            return name.strip()
    return "client"


def sdk_tool(host: Host, tool: Any) -> types.Tool:
    hints, always_ask = host.hints(tool)
    annotations = types.ToolAnnotations(
        title=tool.name.replace("_", " "),
        read_only_hint=hints["readOnlyHint"],
        destructive_hint=hints["destructiveHint"],
        idempotent_hint=hints["idempotentHint"],
        open_world_hint=hints["openWorldHint"],
    )
    meta = {ALWAYS_ASK: True} if always_ask else None
    return types.Tool(name=tool.name, description=tool.description, input_schema=tool.schema, annotations=annotations, _meta=meta)


def sdk_result(name: str, data: Any, error: Any) -> types.CallToolResult:
    """A tool's answer as MCP's result: its data as structured content and as text, a picture as an image, a refusal
    with ``isError`` and its error object."""
    if error is not None:
        body = {"error": error.to_dict(), **(data if isinstance(data, dict) else {})}
        return types.CallToolResult(
            content=[types.TextContent(text=f"{error.message}\n{json.dumps(body, default=str)}")], structured_content=body, is_error=True
        )
    if name == "screenshot":
        picture = base64.b64encode(data["png"]).decode("ascii")
        about = {key: value for key, value in data.items() if key != "png"}
        return types.CallToolResult(
            content=[types.ImageContent(data=picture, mime_type="image/png"), types.TextContent(text=json.dumps(about))], structured_content=about
        )
    return types.CallToolResult(content=[types.TextContent(text=json.dumps(data, default=str))], structured_content=data)


def build(host: Host) -> Server:
    async def on_list_tools(ctx: Any, params: Any) -> types.ListToolsResult:
        return types.ListToolsResult(tools=[sdk_tool(host, tool) for tool in host.tools()])

    async def on_call_tool(ctx: Any, params: types.CallToolRequestParams) -> types.CallToolResult:
        host.client = client_name(ctx)
        data, error = host.call(params.name, params.arguments)
        return sdk_result(params.name, data, error)

    return Server("jjcad", version=__version__, instructions=INSTRUCTIONS, on_list_tools=on_list_tools, on_call_tool=on_call_tool)


def options_of(argv: list[str] | None) -> Options:
    parser = argparse.ArgumentParser(prog="python -m jjcad.plugins.mcp", description="JJ CAD over MCP's stdio transport, on a design with no window.")
    parser.add_argument("--folder", action="append", default=[], help="a folder the server may read and write files in; give it again for more")
    parser.add_argument("--allow-destructive", action="store_true", help="run commands Undo cannot take back (New, Open) when something is at risk")
    parser.add_argument("--read-only", action="store_true", help="list only the read tools and run only read commands")
    args = parser.parse_args(argv)
    return Options(tuple(args.folder), bool(args.allow_destructive), bool(args.read_only))


def start(options: Options) -> Host:
    """The design with no window: the registry with every built-in plugin and the person's own, and a session
    started with the options. Anything a plugin prints goes to standard error."""
    from jjcad.core import logging_setup
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import Registry

    with contextlib.redirect_stdout(sys.stderr):
        logging_setup.setup_logging()
        to_stderr = logging.StreamHandler(sys.stderr)
        to_stderr.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
        logging.getLogger().addHandler(to_stderr)
        registry = Registry()
        PluginManager(registry).load_all(logging_setup.user_plugins_dir())
        session = Session(registry, allow_destructive=options.allow_destructive)
    log.info(
        "JJ CAD MCP server: folders %s; destructive commands %s; %s",
        "; ".join(options.folders) or "none",
        "allowed" if options.allow_destructive else "refused when something is at risk",
        "read-only" if options.read_only else "read and edit",
    )
    return Host(session, options)


async def serve(host: Host) -> None:
    server = build(host)
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


def main(argv: list[str] | None = None) -> int:
    host = start(options_of(argv))
    anyio.run(serve, host)
    return 0
