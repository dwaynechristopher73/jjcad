"""The MCP add-on's fifteen tools, with no MCP library in them (Phase 2.5 item E8; the SDK's glue is ``server.py``).

``Host`` holds the design with no window (a ``Session`` started with the start options) and answers each tool by name:
``call(name, arguments)`` checks the arguments against the tool's schema with JJ CAD's own validator (the SDK's
low-level server never applies a schema, decision 188), then runs it and gives back ``(data, error)``: the data as
JSON-ready values, and an error object (``jjcad.core.errors``) when the tool or the command it ran was refused. Every
command runs through ``Session.execute`` with ``source`` naming the client (``mcp:<client>``), so JJ CAD's own checks
judge it: the parameter schema, what it needs, whether it applies, its permission class (item E4: a ``machine`` command
is refused on this path whatever is asked; a destructive one with something at risk is refused unless the server was
started with destructive commands allowed).

What the add-on adds on top, from its start options:

* **The folders.** A value a command's schema marks as a file (``"format": "path"``) must lie inside one of the folders
  named at the start, strictly below it, links and ``..`` resolved first; any other (outside, a start folder itself, a
  stream inside a file) is refused with ``permission.path_outside`` in its own words, on every tool that runs a command
  (``execute`` and ``batch`` too, every step of a batch before the first runs), before anything runs.
* **Read only** (decision 301). Only the read tools are listed, and only the commands of class ``read``; any other tool
  or command asked for by name is refused with ``permission.read_only``.
* **What is listed.** ``machine`` commands are never listed (decision 198), nor commands that run only from the window
  or need the 3D view or the window, which this path has not.

Each tool states the four hints MCP defines, read from the classes and flags of the commands it can reach (an unset
hint reads as the unsafe value); a tool that can reach a ``destructive`` command also carries the host's always-ask mark
(``ALWAYS_ASK``), and so do ``save`` and ``export`` on a start that allows destructive commands, where they may write
over a file that is there (decision 307 (b)). Raw scripting is not offered (decision 198; parity backlog P76).
"""

from __future__ import annotations

import logging
import os
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from jjcad.api import API_VERSION, CommandError, Result, Session, coded, error_of, registry_json, validate_params

log = logging.getLogger(__name__)

PATH_OUTSIDE = "permission.path_outside"
READ_ONLY = "permission.read_only"
UNKNOWN = "registry.unknown"
INVALID = "command.params.invalid"
ALWAYS_ASK = "anthropic/requiresUserInteraction"  # the host's mark for a tool it asks about every time (Claude Code's MCP page)
HINTS = ("readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint")
NO_FOLDER = "Nothing can be opened, saved or exported: this server was started with no folder. The person who starts it names one (--folder)."
NOT_HERE = ("view", "window")  # what a design with no window cannot give a command


@dataclass(frozen=True)
class Options:
    """The start options, chosen by the person who starts the server and by nothing it is asked."""

    folders: tuple[str, ...] = ()
    allow_destructive: bool = False
    read_only: bool = False


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    schema: dict[str, Any]
    run: Callable[[Host, dict[str, Any]], Any]
    commands: tuple[str, ...] | None = ()  # the commands it can run: None, every listed command; (), none
    read: bool = True  # a read tool: listed on a read-only start


def _object(properties: dict[str, Any] | None = None, required: tuple[str, ...] = ()) -> dict[str, Any]:
    return {"type": "object", "properties": properties or {}, "required": list(required), "additionalProperties": False}


def _drive(path: str) -> str:
    """The drive or the share a path is on, from its text alone, as Windows compares names; a relative path's is the
    server's own folder's."""
    return os.path.normcase(os.path.splitdrive(os.path.abspath(path))[0])


def where(path: str, folders: tuple[str, ...]) -> str:
    """Where a file value lies: ``"inside"`` one of ``folders``, strictly below it, each resolved first (links,
    junctions, ``..``, a trailing dot or space Windows trims; a relative path from the server's own folder), compared as
    Windows compares names; ``"folder"`` when it is a folder itself (Save As given the folder's own name writes
    ``<folder>.jjcad`` beside it: the E8 review's blocker); ``"stream"`` when it names a stream inside a file (a ``:``
    past the drive, which ``realpath`` keeps as text and NTFS opens as a stream of whatever the path leads to: the
    round 2 review's note 2); ``"outside"`` otherwise.

    A path on a drive or a share no start folder is on is outside from its text alone, before the file system is asked
    (item E8d): Windows, asked about ``\\\\server\\share\\file``, calls that server and offers it the person's sign-in."""
    if ":" in os.path.splitdrive(path)[1]:
        return "stream"
    roots = []
    for folder in folders:
        try:
            roots.append(os.path.normcase(os.path.realpath(folder)))
        except (OSError, ValueError):
            continue
    near = {_drive(folder) for folder in folders} | {os.path.splitdrive(root)[0] for root in roots}
    if os.path.normpath(path).startswith("\\??\\") or _drive(path) not in near:  # \??\ is Windows' own prefix: any share may follow it
        return "outside"
    try:
        target = os.path.normcase(os.path.realpath(path))
    except (OSError, ValueError):
        return "outside"
    for root in roots:
        try:
            if target == root:
                return "folder"
            if os.path.commonpath([root, target]) == root:
                return "inside"
        except (OSError, ValueError):  # another drive, or a name Windows cannot take
            continue
    return "outside"


def inside(path: str, folders: tuple[str, ...]) -> bool:
    """Whether ``path`` lies inside one of ``folders``, strictly below it (``where``)."""
    return where(path, folders) == "inside"


class Host:
    """The design the server serves and its fifteen tools."""

    def __init__(self, session: Session, options: Options, client: str = "client") -> None:
        self.session = session
        self.options = options
        self.client = client
        self.started = datetime.now().isoformat(timespec="seconds")

    @property
    def source(self) -> str:
        return f"mcp:{self.client or 'client'}"

    # -- commands ---------------------------------------------------------
    def listed(self, spec: Any) -> bool:
        """Whether a command is offered here: never a machine one, one that runs only from the window, or one that
        needs what this path has not; on a read-only start, only a read one."""
        if spec.permission == "machine" or spec.execute is None or set(spec.needs) & set(NOT_HERE):
            return False
        return spec.permission == "read" or not self.options.read_only

    def specs(self) -> list[Any]:
        return [spec for spec in self.session.registry.commands() if self.listed(spec)]

    def records(self) -> dict[str, dict[str, Any]]:
        """Each command's record as the registry's JSON export holds it (its version as the registry holds it,
        decision 362), by id."""
        return {record["id"]: record for record in registry_json(self.session.registry)["commands"]}

    def spec(self, command_id: Any) -> Any:
        """The command's record for a run asked for by name: one this start refuses is refused here with its code,
        before anything runs; one that is not registered, or a machine one, goes to ``Session.execute``, whose own
        answer it is."""
        registry = self.session.registry
        if not isinstance(command_id, str) or not registry.has_command(command_id):
            return None
        spec = registry.command(command_id)
        if spec.permission != "machine" and self.options.read_only and spec.permission != "read":
            raise coded(
                PermissionError(f"{spec.label} changes the design, and this server was started read-only: only read commands run."), "permission.read_only"
            )
        return spec

    def check_paths(self, spec: Any, values: Any) -> None:
        """Every value ``spec``'s schema marks as a file lies inside the start's folders, or the run is refused."""
        if spec is None or not isinstance(values, dict):
            return
        for name, child in ((spec.params or {}).get("properties") or {}).items():
            if name not in values or not isinstance(child, dict):
                continue
            given = values[name]
            if child.get("format") == "path":
                paths = [given]
            elif isinstance(child.get("items"), dict) and child["items"].get("format") == "path" and isinstance(given, list):
                paths = given
            else:
                continue
            for path in paths:
                place = where(path, self.options.folders) if isinstance(path, str) else "inside"
                if place == "inside":
                    continue
                folders = "; ".join(self.options.folders) or "none was named"
                words = {
                    "folder": f"{spec.label}: {path} is a start folder itself: name a file inside it.",
                    "stream": f"{spec.label}: {path} names a stream inside a file (a ':' after the drive); JJ CAD reads and writes whole files only.",
                }.get(place, f"{spec.label}: {path} is outside the folders this server may read and write ({folders}). The person who starts the server names them.")
                raise coded(PermissionError(words), "permission.path_outside", params=(name,))

    def execute_typed(self, command_id: Any, params: Any, preview: bool = False) -> tuple[dict[str, Any], CommandError | None]:
        spec = self.spec(command_id)
        self.check_paths(spec, params)
        result = self.session.execute(command_id, params if params is not None else {}, preview=preview, source=self.source)
        return answer(result)

    # -- the tools --------------------------------------------------------
    def tools(self) -> list[Tool]:
        """The tools this start lists: all fifteen, or the read ones on a read-only start."""
        return [tool for tool in TOOLS if tool.read or not self.options.read_only]

    def reach(self, tool: Tool) -> list[dict[str, Any]]:
        """The records of the commands a tool can run here."""
        records = self.records()
        listed = {spec.id for spec in self.specs()}
        ids = sorted(listed) if tool.commands is None else [c for c in tool.commands if c in listed]
        return [records[c] for c in ids if c in records]

    def hints(self, tool: Tool) -> tuple[dict[str, bool], bool]:
        """The four hints of ``tool``, read from what it can reach, and whether it carries the always-ask mark."""
        reach = self.reach(tool)
        if not reach:  # it reads what the session holds, and nothing else
            return {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}, False
        destructive = any(r.get("permission") == "destructive" for r in reach)
        if self.options.allow_destructive:  # an external command whose write over a file that is there runs here (decision 307 (b))
            registry = self.session.registry
            destructive = destructive or any(registry.command(r["id"]).at_risk is not None for r in reach if registry.has_command(r["id"]))
        hints = {
            "readOnlyHint": all(r.get("permission") == "read" and r.get("read_only", False) for r in reach),
            "destructiveHint": destructive or any(r.get("destructive", True) for r in reach),
            "idempotentHint": all(r.get("idempotent", False) for r in reach),
            "openWorldHint": any(r.get("permission") == "external" for r in reach),
        }
        return hints, destructive

    def call(self, name: str, arguments: Any) -> tuple[Any, CommandError | None]:
        """Run a tool by name: (its data, its error or None). Nothing is raised."""
        tool = next((t for t in TOOLS if t.name == name), None)
        if tool is None:
            return {}, CommandError(UNKNOWN, f"There is no tool {name!r}: list_tools names this server's tools.")
        if not tool.read and self.options.read_only:
            return {}, CommandError(READ_ONLY, f"The tool {name} changes the design or writes a file, and this server was started read-only.")
        arguments = {} if arguments is None else arguments
        try:  # the check of the arguments too: a value it fails on is an answer, never an exception on the wire (item E8d)
            problems = validate_params(arguments, tool.schema)
            if problems:
                return {}, CommandError(INVALID, f"{name}: {'; '.join(problems)}.")
            log.info("MCP tool %s from %s", name, self.source)
            out = tool.run(self, arguments)
        except Exception as exc:  # noqa: BLE001 - whatever a tool raises goes back as its error object: a refusal with its code
            error = error_of(exc)
            if error.code in ("internal.error", "internal.kernel"):  # a fault, not a refusal: its traceback to the log
                log.exception("The MCP tool %s failed", name)
            return {}, error
        return out if isinstance(out, tuple) else (out, None)


def answer(result: Result) -> tuple[dict[str, Any], CommandError | None]:
    return result.to_dict(), result.error


def _read(host: Host, command_id: str, params: dict[str, Any] | None = None) -> Any:
    """A read command's value, or its refusal raised with its code (``Result.unwrap``)."""
    return host.session.execute(command_id, params or {}, source=host.source).unwrap()


# ---------------------------------------------------------------------------- the fifteen
def list_commands(host: Host, args: dict[str, Any]) -> dict[str, Any]:
    records = host.records()
    keys = ("id", "label", "category", "permission", "version", "kind", "read_only", "destructive", "idempotent", "needs")
    out = []
    for spec in host.specs():
        record = records.get(spec.id, {})
        if args.get("category") and record.get("category") != args["category"]:
            continue
        out.append({key: record.get(key) for key in keys})
    return {"commands": out, "count": len(out)}


def describe_command(host: Host, args: dict[str, Any]) -> dict[str, Any]:
    spec = host.spec(args["command"])
    if spec is None or not host.listed(spec):
        words = "moves a machine and is not offered here" if spec is not None and spec.permission == "machine" else "is not offered by this server"
        raise coded(LookupError(f"The command {args['command']!r} {words}: list_commands names the commands it runs."), "registry.unknown", params=("command",))
    record = dict(host.records()[spec.id])
    example = getattr(spec, "example", None)
    if example:
        record["example"] = example  # typed steps on a new design, then the command's values (S102)
    return record


def execute(host: Host, args: dict[str, Any]) -> tuple[dict[str, Any], CommandError | None]:
    return host.execute_typed(args["command"], args.get("params", {}), bool(args.get("preview", False)))


def batch(host: Host, args: dict[str, Any]) -> tuple[dict[str, Any], CommandError | None]:
    steps = [(step["command"], step.get("params", {})) for step in args["steps"]]
    for command_id, params in steps:  # every step judged before any runs
        host.check_paths(host.spec(command_id), params)
    result = host.session.batch(args.get("label") or "MCP batch", steps, preview=bool(args.get("preview", False)), source=host.source)
    return answer(result)


def inspect_design(host: Host, args: dict[str, Any]) -> dict[str, Any]:
    if args.get("detail", "summary") == "summary":
        return _read(host, "query.summary")
    return _read(host, "query.snapshot", {"model": bool(args.get("model", False))})


def measure(host: Host, args: dict[str, Any]) -> dict[str, Any]:
    return _read(host, "query.measure", {"handles": args["handles"]} if "handles" in args else {})


def body_topology(host: Host, args: dict[str, Any]) -> dict[str, Any]:
    from jjcad.kernel import topo

    bodies = host.session.document.bodies
    wanted = args.get("body")
    if wanted is not None and wanted not in bodies:
        raise coded(LookupError(f"There is no body {wanted!r} in the design: inspect_design lists the bodies."), "handle.gone", params=("body",))
    out = {}
    for body_id, body in bodies.items():
        if wanted is not None and body_id != wanted:
            continue
        faces = []
        for face_id in body.names.ids("face"):
            shape = body.names.shape_of(face_id)
            faces.append({"id": face_id, "area": topo.area(shape), "centre": list(topo.face_centroid(shape))})
        out[body_id] = {"created_by": body.created_by, "faces": faces, "edges": body.names.ids("edge"), "vertices": body.names.ids("vertex")}
    return {"bodies": out}


def set_parameter(host: Host, args: dict[str, Any]) -> tuple[dict[str, Any], CommandError | None]:
    return host.execute_typed("parameters.set", dict(args))


def screenshot(host: Host, args: dict[str, Any]) -> dict[str, Any]:
    from jjcad.plugins.mcp.screenshot import render_png

    width, height = int(args.get("width", 800)), int(args.get("height", 600))
    png = render_png(host.session.document, width, height)
    return {"png": png, "width": width, "height": height}


def export(host: Host, args: dict[str, Any]) -> tuple[dict[str, Any], CommandError | None]:
    params = {key: value for key, value in args.items() if key != "format"}
    return host.execute_typed(f"sketch.export_{args['format']}", params)


def new_design(host: Host, args: dict[str, Any]) -> tuple[dict[str, Any], CommandError | None]:
    return host.execute_typed("file.new", {})


def open_design(host: Host, args: dict[str, Any]) -> tuple[dict[str, Any], CommandError | None]:
    return host.execute_typed("file.open", {"path": args["path"]})


def save(host: Host, args: dict[str, Any]) -> tuple[dict[str, Any], CommandError | None]:
    if "path" in args:
        return host.execute_typed("file.save_as", {"path": args["path"]})
    return host.execute_typed("file.save", {})


def crash_reports(host: Host, args: dict[str, Any]) -> dict[str, Any]:
    from jjcad.core.logging_setup import crashes_dir

    folder = crashes_dir()
    files = sorted(folder.glob("crash-*.txt"), key=lambda p: p.stat().st_mtime, reverse=True)[: int(args.get("limit", 10))]
    out = []
    for path in files:
        try:
            head = path.read_text(encoding="utf-8", errors="replace").splitlines()[:12]
        except OSError as exc:
            head = [f"could not be read: {exc}"]
        out.append({"name": path.name, "written": datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds"), "head": head})
    return {"folder": str(folder), "reports": out}


def recovery_copy(session: Session) -> dict[str, str]:
    """The open design's recovery copy (item E8d): its file and when it was written, both "" with none, and ``why``
    there is none, or none of the last changes."""
    copy, minutes = session.recovery, session.preferences.get("recovery_minutes")
    if not session.dirty:
        why = "Nothing in the design is unsaved."
    elif copy.problem:
        why = copy.problem
    elif copy.file is None:
        why = f"The first is written {minutes} minutes after the first unsaved change, or when this server ends."
    else:
        why = ""
    return {"written": copy.at, "file": str(copy.file or ""), "why": why}


def running(host: Host, args: dict[str, Any]) -> dict[str, Any]:
    session = host.session
    document = session.document
    sketch = getattr(session.active_sketch, "feature", None)
    return {
        "server": {
            "started": host.started,
            "api": API_VERSION,
            "client": host.source,
            "folders": list(host.options.folders),
            "saving": "" if host.options.folders else NO_FOLDER,
            "read_only": host.options.read_only,
            "destructive_allowed": host.options.allow_destructive,
            "window": False,
        },
        "design": {
            "path": str(getattr(document, "path", "") or ""),
            "changed": bool(session.dirty),
            "mode": session.mode or "model",
            "sketch": getattr(sketch, "name", None),
            "undo_steps": session.undo.depth,
            "record": str(session.journal.path or ""),
            "recovery": recovery_copy(session),
        },
    }


_PATH = {"type": "string", "format": "path", "description": "A file inside one of the folders the server was started with."}
_PARAMS = {"type": "object", "format": "data", "description": "The command's values by name, as describe_command's params schema states them."}
TOOLS: tuple[Tool, ...] = (
    Tool(
        "list_commands",
        "Call this first: the commands this server runs, each with its id, label, class (read, edit, destructive, external), version and flags.",
        _object({"category": {"type": "string", "description": "Only the commands of this category (Sketch, Solid, File, ...)."}}),
        list_commands,
    ),
    Tool(
        "describe_command",
        "One command's whole record: its parameters' schema, its result's, its class, version and flags, and an example.",
        _object({"command": {"type": "string", "description": "The command's id, as list_commands gives it (sketch.line)."}}, ("command",)),
        describe_command,
    ),
    Tool(
        "execute",
        "Run one command by id on the open design, as one undo step for an edit; with preview, say what it would change and change nothing.",
        _object(
            {
                "command": {"type": "string", "description": "The command's id."},
                "params": _PARAMS,
                "preview": {"type": "boolean", "default": False, "description": "Run it, report what it changed, and take it back."},
            },
            ("command",),
        ),
        execute,
        None,
        False,
    ),
    Tool(
        "batch",
        "Run several commands as one transaction: one undo step when every one succeeds; when one fails, none after it runs and the design is as it was.",
        _object(
            {
                "label": {"type": "string", "description": "The undo step's name."},
                "steps": {
                    "type": "array",
                    "description": "Each step a command's id and its values.",
                    "items": _object({"command": {"type": "string"}, "params": _PARAMS}, ("command",)),
                },
                "preview": {"type": "boolean", "default": False, "description": "Run them, report what they changed, and take it all back."},
            },
            ("steps",),
        ),
        batch,
        None,
        False,
    ),
    Tool(
        "inspect_design",
        "The open design: a summary, or the whole state snapshot (with the bodies' measures when model is set).",
        _object(
            {
                "detail": {"type": "string", "enum": ["summary", "snapshot"], "default": "summary", "description": "summary or snapshot."},
                "model": {"type": "boolean", "default": False, "description": "With the snapshot, the bodies and their measures."},
            }
        ),
        inspect_design,
        ("query.summary", "query.snapshot"),
    ),
    Tool(
        "measure",
        "Volume, area, bounding box and centre of mass of bodies and faces, by id; every body when none is named.",
        _object({"handles": {"type": "array", "items": {"type": "string"}, "description": "Bodies and faces by id (Body1, F:Box1:top)."}}),
        measure,
        ("query.measure",),
    ),
    Tool(
        "body_topology",
        "Each body's faces (with area and centre), edges and vertices by their stable ids, to name them in later commands.",
        _object({"body": {"type": "string", "description": "One body by id; every body when left out."}}),
        body_topology,
    ),
    Tool(
        "set_parameter",
        'Set a user parameter\'s or a dimension\'s value or expression ("40 mm", "L/2"), as one undo step; the design is rebuilt.',
        _object(
            {
                "name": {"type": "string", "description": "The parameter's name (L, d1); a user parameter is made when there is none by it."},
                "expression": {"type": "string", "description": 'A value or an expression over other parameters ("40 mm", "L/2").'},
                "value": {"type": "number", "description": "A plain value in the parameter's unit, in place of an expression."},
                "unit": {"type": "string", "description": "A new user parameter's unit (mm, in, deg, ...)."},
                "comment": {"type": "string", "description": "The parameter's comment."},
            },
            ("name",),
        ),
        set_parameter,
        ("parameters.set",),
        False,
    ),
    Tool(
        "screenshot",
        "A PNG picture of the design, drawn off screen by JJ CAD's own viewer, framed to fit.",
        _object(
            {
                "width": {"type": "integer", "minimum": 64, "maximum": 4096, "default": 800, "description": "Pixels across."},
                "height": {"type": "integer", "minimum": 64, "maximum": 4096, "default": 600, "description": "Pixels down."},
            }
        ),
        screenshot,
    ),
    Tool(
        "export",
        "Write a sketch to a DXF or SVG file inside the server's folders.",
        _object(
            {
                "format": {"type": "string", "enum": ["dxf", "svg"], "description": "dxf or svg."},
                "sketch": {"type": "string", "description": "The sketch, by name (Sketch1)."},
                "path": _PATH,
            },
            ("format", "sketch", "path"),
        ),
        export,
        ("sketch.export_dxf", "sketch.export_svg"),
        False,
    ),
    Tool(
        "new_design",
        "Start a new, empty design in place of the open one; refused when the open one has unsaved changes, unless the server allows destructive commands.",
        _object(),
        new_design,
        ("file.new",),
        False,
    ),
    Tool(
        "open",
        "Open a .jjcad design (or a .step file, as a new design holding its bodies) from the server's folders in place of the open one.",
        _object({"path": _PATH}, ("path",)),
        open_design,
        ("file.open",),
        False,
    ),
    Tool(
        "save",
        "Save the open design to its own file, or with path to a new .jjcad file inside the server's folders.",
        _object({"path": _PATH}),
        save,
        ("file.save", "file.save_as"),
        False,
    ),
    Tool(
        "crash_reports",
        "The newest crash reports JJ CAD wrote in its own folder, each with its first lines.",
        _object({"limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 10, "description": "How many, newest first."}}),
        crash_reports,
    ),
    Tool(
        "running",
        "What this server is serving: its start options, the API version, and the open design's file, changed mark, mode, undo steps and recovery copy.",
        _object(),
        running,
    ),
)
