"""The MCP client of ``p25c1`` step 6 (Phase 2.5 item E8), in a process of its own.

The hands-on script's own process reads painted text with Windows OCR, whose ``winrt`` packages load an older
``MSVCP140.dll`` that JJ CAD's core crashes in (S134, ``no_window.py``), so the step's talk with the server happens
here. The official SDK's client starts ``python -m jjcad --mcp`` (the person's way in, a frozen build's entry point)
over stdio with one start folder, lists the tools, makes a design (a new design, a sketch on XY with one line, the sketch
finished, a box), reads it back, takes the server's own picture of it and saves it into the start folder, where the
window opens it next. The answer is a JSON file, the picture a PNG; the server's standard error (its log and anything
OCCT prints as the picture's context starts) goes to a file beside the answer. A child that fails or overruns is a
sentence with its exit code for the caller, never a hang. ``--open`` is the other direction (item E8d): a server started
the same way opens the design the window saved and reads it back.

    python tools/handson/mcp_client.py <start folder> <data folder> <answer.json> <picture.png> <width> <height>
    python tools/handson/mcp_client.py --open <start folder> <data folder> <answer.json> <design.jjcad>
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
TIMEOUT_S = 180.0  # the server's start (every plugin loaded) and eight calls take seconds; past this the child is stopped
LINE = ((-40.0, -10.0), (-10.0, -30.0))  # on XY, clear of the box (0..40 x 0..20 x 0..10 mm), so both show in the picture
DESIGN_FILE = "step_06_mcp.jjcad"
ALWAYS_ASK = "anthropic/requiresUserInteraction"
CLIENT_NAME = "jjcad-handson"  # the server names every command it runs mcp:<this> (the record's source)


def calls(folder: Path, width: int, height: int) -> list[tuple[str, dict[str, Any]]]:
    """The step's calls in order, as a client would make them."""
    return [
        ("new_design", {}),
        ("execute", {"command": "sketch.create", "params": {"plane": "XY"}}),
        ("execute", {"command": "sketch.line", "params": {"points": [{"at": list(LINE[0])}, {"at": list(LINE[1])}]}}),
        ("execute", {"command": "sketch.finish", "params": {}}),
        ("execute", {"command": "solid.box", "params": {}}),
        ("inspect_design", {}),
        ("screenshot", {"width": width, "height": height}),
        ("save", {"path": str(folder / DESIGN_FILE)}),
        ("running", {}),
    ]


def open_calls(design: Path) -> list[tuple[str, dict[str, Any]]]:
    """The other direction's calls: the design the window saved opened and read back."""
    return [("open", {"path": str(design)}), ("inspect_design", {}), ("running", {})]


def run_child(folder: Path, data: Path, answer: Path, picture: Path, width: int, height: int, timeout: float = TIMEOUT_S) -> dict[str, Any]:
    """The child's answer (``talk``'s) to the step's calls."""
    return _child([str(folder), str(data), str(answer), str(picture), str(width), str(height)], answer, timeout)


def open_child(folder: Path, data: Path, answer: Path, design: Path, timeout: float = TIMEOUT_S) -> dict[str, Any]:
    """The child's answer to ``open_calls``."""
    return _child(["--open", str(folder), str(data), str(answer), str(design)], answer, timeout)


def _child(arguments: list[str], answer: Path, timeout: float) -> dict[str, Any]:
    """A child's answer; one that fails or does not end within ``timeout`` seconds raises ``RuntimeError`` saying so."""
    command = [sys.executable, "-X", "utf8", str(Path(__file__).resolve()), *arguments]
    try:
        done = subprocess.run(command, cwd=str(REPO), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"the MCP client did not end within {timeout:g} s and was stopped") from None
    if done.returncode != 0 or not answer.is_file():
        tail = " / ".join((done.stderr or done.stdout or "").strip().splitlines()[-3:]) or "no output"
        raise RuntimeError(f"the MCP client ended with exit code {done.returncode} (0x{done.returncode & 0xFFFFFFFF:08X}): {tail}")
    return json.loads(answer.read_text(encoding="utf-8"))


def talk(folder: Path, data: Path, picture: Path | None, errlog: Path, asks: list[tuple[str, dict[str, Any]]]) -> dict[str, Any]:
    """The server started through JJ CAD's own entry point, ``asks`` made with the SDK's client: the tools as
    listed (name, the four hints, the always-ask mark) and each call's answer (its tool, whether it was refused, its
    structured content); the picture's PNG written to ``picture``."""
    import anyio
    from mcp.client.client import Client
    from mcp.client.stdio import StdioServerParameters, stdio_client
    from mcp_types import Implementation

    env = dict(os.environ, JJCAD_DATA_DIR=str(data))
    params = StdioServerParameters(command=sys.executable, args=["-m", "jjcad", "--mcp", "--folder", str(folder)], env=env, cwd=str(REPO))

    async def main() -> dict[str, Any]:
        with open(errlog, "w", encoding="utf-8") as log:
            # the SDK's own client in its default mode: it asks server/discover first and speaks the 2026-07-28 form
            # where the server answers, the session handshake where it does not (the SPEC's protocol, S147's note)
            transport = stdio_client(params, errlog=log)
            async with Client(transport, client_info=Implementation(name=CLIENT_NAME, version="1")) as client:
                protocol = client.session.protocol_version
                listed = (await client.list_tools()).tools
                tools = [
                    {
                        "name": tool.name,
                        "hints": {
                            "readOnlyHint": tool.annotations.read_only_hint,
                            "destructiveHint": tool.annotations.destructive_hint,
                            "idempotentHint": tool.annotations.idempotent_hint,
                            "openWorldHint": tool.annotations.open_world_hint,
                        },
                        "always_ask": bool((tool.meta or {}).get(ALWAYS_ASK)),
                    }
                    for tool in listed
                ]
                answers = []
                for name, arguments in asks:
                    result = await client.call_tool(name, arguments)
                    images = [part for part in result.content if getattr(part, "type", "") == "image"]
                    if images and picture is not None:
                        picture.write_bytes(base64.b64decode(images[0].data))
                    answers.append(
                        {"tool": name, "arguments": arguments, "is_error": bool(result.is_error), "data": result.structured_content, "images": len(images)}
                    )
                return {"protocol": protocol, "tools": tools, "answers": answers}

    return anyio.run(main)


def main(argv: list[str]) -> int:
    opens = argv[0] == "--open"
    folder, data, answer, last = (Path(arg) for arg in argv[1 if opens else 0 :][:4])  # the last: the design to open, else the picture
    errlog = answer.with_suffix(".stderr.txt")
    out = talk(folder, data, None if opens else last, errlog, open_calls(last) if opens else calls(folder, int(argv[4]), int(argv[5])))
    out["stderr"] = errlog.read_text(encoding="utf-8", errors="replace").splitlines()
    answer.write_text(json.dumps(out, default=str), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
