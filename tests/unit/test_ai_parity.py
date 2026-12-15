"""Phase 2.5 item E8c (decisions 321, 618, 619 and 620; the charter's section 2): the AI-parity list.

Every registered command is offered by the MCP add-on (``Host.listed``, ``jjcad/plugins/mcp/tools.py``) or named in the
list, ``docs/kb/04-plugin-api.md`` section 7, with its reason: a command the list names is not offered, each row gives
the reason the add-on leaves it out, and no row names a command that is not registered. Through the MCP path, the SDK's
client asking ``list_commands``, the commands offered are the registry's less the list's. So a command an AI cannot
reach is always a stated choice (``CLAUDE.md``, the AI-parity rule)."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import anyio
import pytest
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from jjcad.core.plugins import PluginManager
from jjcad.core.registry import Registry
from jjcad.core.session import Session
from jjcad.plugins.mcp import tools

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "docs" / "kb" / "04-plugin-api.md"
HEADING = "## 7. The AI-parity list"
_ROW = re.compile(r"\|\s*`([^`]+)`\s*\|[^|]*\|([^|]*)\|([^|]*)\|\s*$")
_COMMAND = re.compile(r"`([a-z_][a-z0-9_]*(?:\.[a-z0-9_]+)+)`")  # a command's id quoted in a row's way in


def rows(text: str | None = None) -> dict[str, tuple[str, str]]:
    """The list's rows: each command with its reason and its way in. A page with no list reads as no rows."""
    text = PAGE.read_text(encoding="utf-8") if text is None else text
    if HEADING not in text:
        return {}
    return {cid: (why, way) for cid, why, way in row_list(text)}


def row_list(text: str) -> list[tuple[str, str, str]]:
    """The list's rows in the page's order, a command named twice kept twice (``rows`` keeps one of them)."""
    if HEADING not in text:
        return []
    part = text.split(HEADING, 1)[1].split("\n## ", 1)[0]
    return [(m.group(1), m.group(2).strip(), m.group(3).strip()) for m in map(_ROW.match, part.splitlines()) if m]


def cause(spec) -> str:
    """Why ``Host.listed`` leaves a command out, as a row's reason begins; "" for a command it offers."""
    if spec.permission == "machine":
        return "moves a machine"
    if spec.execute is None:
        return "runs only from the window"
    lacking = [need for need in tools.NOT_HERE if need in spec.needs]
    if lacking:
        return {"view": "needs the 3D view", "window": "needs the window"}[lacking[0]]
    return ""


def check(host: tools.Host, listed: dict[str, tuple[str, str]]) -> list[str]:
    """What breaks the list against the registry and the add-on, one line each."""
    specs = {spec.id: spec for spec in host.session.registry.commands()}
    offered = {spec.id for spec in host.specs()}
    problems = [f"{cid}: registered, neither offered by the MCP add-on nor on the AI-parity list" for cid in sorted(set(specs) - offered - set(listed))]
    problems += [f"{cid}: on the AI-parity list, and offered by the MCP add-on" for cid in sorted(set(listed) & offered)]
    problems += [f"{cid}: on the AI-parity list, and not a registered command" for cid in sorted(set(listed) - set(specs))]
    for cid, (why, way) in sorted(listed.items()):
        if cid not in specs or cid in offered:
            continue
        if not why:
            problems.append(f"{cid}: its row gives no reason")
        elif not why.startswith(cause(specs[cid])):
            problems.append(f"{cid}: its row's reason ({why}) is not why the MCP add-on leaves it out ({cause(specs[cid])})")
        if not way:  # Mr. Hamilton's note on E8c: the way in is read too
            problems.append(f"{cid}: its row gives no way in")
        problems += [f"{cid}: its way in names {name}, which is not a registered command" for name in _COMMAND.findall(way) if name not in specs]
    return problems


@pytest.fixture(scope="module")
def host() -> tools.Host:
    registry = Registry()
    PluginManager(registry).discover_builtin()
    return tools.Host(Session(registry), tools.Options())


def test_every_registered_command_is_offered_by_the_mcp_add_on_or_named_with_its_reason_on_the_ai_parity_list(host):
    listed = rows()
    assert check(host, listed) == []
    named = [cid for cid, _why, _way in row_list(PAGE.read_text(encoding="utf-8"))]
    assert sorted({cid for cid in named if named.count(cid) > 1}) == [], "a command has two rows on the AI-parity list"
    for spec in host.session.registry.commands():  # the reasons read as the add-on's own rule reads
        assert host.listed(spec) == (cause(spec) == ""), spec.id
    print(f"\n{len(listed)} of {len(list(host.session.registry.commands()))} registered commands on the AI-parity list")


def test_a_command_neither_offered_nor_listed_a_listed_command_offered_and_a_row_with_no_reason_each_fail(host):
    listed = rows()
    gone = sorted(listed)[0]
    offered = next(spec.id for spec in host.specs())
    assert check(host, {cid: row for cid, row in listed.items() if cid != gone}) == [
        f"{gone}: registered, neither offered by the MCP add-on nor on the AI-parity list"
    ]
    assert check(host, {**listed, offered: ("runs only from the window", "none")}) == [f"{offered}: on the AI-parity list, and offered by the MCP add-on"]
    assert check(host, {**listed, gone: ("", listed[gone][1])}) == [f"{gone}: its row gives no reason"]
    assert check(host, {**listed, gone: ("moves a machine (decision 321)", listed[gone][1])})[0].startswith(f"{gone}: its row's reason")
    assert check(host, {**listed, "planted.nothing": ("runs only from the window", "none")}) == [
        "planted.nothing: on the AI-parity list, and not a registered command"
    ]
    assert check(host, {**listed, gone: (listed[gone][0], "")}) == [f"{gone}: its row gives no way in"]
    assert check(host, {**listed, gone: (listed[gone][0], "`sketch.renamed` is offered")}) == [
        f"{gone}: its way in names sketch.renamed, which is not a registered command"
    ]


def test_through_the_mcp_path_the_commands_offered_are_the_registrys_less_the_lists(tmp_path, host):
    """The SDK's own stdio client asks the server started as a subprocess (``python -m jjcad.plugins.mcp``), with a JJ CAD
    data folder of its own holding no add-on, so its registry is the built-in plug-ins' as ``host``'s is (the server also
    loads the ``jjcad.plugins`` entry-point group, empty in pyproject.toml: an add-on installed there would fail this
    test, never pass it wrongly; Mr. Hamilton's note on E8c)."""
    data, work = tmp_path / "data", tmp_path / "work"
    data.mkdir()
    work.mkdir()
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "jjcad.plugins.mcp", "--folder", str(work)], env=dict(os.environ, JJCAD_DATA_DIR=str(data)), cwd=str(ROOT)
    )

    async def main():
        with open(os.devnull, "w") as quiet:  # the server's log goes to its standard error
            async with stdio_client(params, errlog=quiet) as (read, write), ClientSession(read, write) as session:
                await session.initialize()
                return (await session.call_tool("list_commands", {})).structured_content["commands"]

    offered = sorted(command["id"] for command in anyio.run(main))
    registered = {spec.id for spec in host.session.registry.commands()}
    assert offered == sorted(registered - set(rows())), sorted(set(offered) ^ (registered - set(rows())))
