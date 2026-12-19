"""Insert DXF, Insert SVG, Export DXF and Export SVG as typed operations (Phase 2.5 item E5f; API 1.31).

Each dialog is the collector: it gathers the file, the plane or the open sketch and the values, shows the drawing as
before (``insert_tools``, ``insert_svg_tools``, ``export_tools``) and ends in ``Session.invoke`` with what it read, so
the same values give the same design, or the same file, with no window.

``sketch.insert_dxf`` reads a DXF file and places its ticked ``layers`` (all, left out) on a new sketch on ``plane``,
one sketch per layer with ``mode`` ``per_layer`` (named after the layer), or with no ``plane`` into the sketch being
edited; the file's numbers are read in ``units`` (the file's own unit, else the design's, left out) and the DXF origin
moved by ``x`` and ``y`` (chunk 6 item X4; Confirm rows DX1, DX8). ``sketch.insert_svg`` reads an SVG file, centres its
geometry on the sketch origin, flips it, scales it, turns it by ``angle`` (clockwise) and moves it by ``x`` (right) and
``y`` (down), on a new sketch on ``plane`` or into the sketch being edited (item X7; DX15, DX19, DX21). Either is one
undo step, the geometry fixed with its ends joined (X3). A plane given while a sketch is being edited is refused: the
sketch is finished first, as the window does for One Sketch per Layer (S123).

``sketch.export_dxf`` and ``sketch.export_svg`` write a sketch as it is solved (the open one's working copy when it is
the one being edited) to the file ``path`` names (items X5 and X8; DX10): class ``external``, and the permission class
asks before a file is written over (``overwrites``, decision 307).

A refusal carries a code: a file that does not read ``import.file.invalid`` (one that asks for too much ``import.file.too_much``), a name the design does not hold
``handle.gone``, a value that does not fit ``command.params.invalid``, a sketch that refuses the geometry
``sketch.refused``, nothing to write ``export.nothing``, a file that cannot be written ``file.write``.
"""

from __future__ import annotations

import math
from typing import Any

from jjcad.api import AddFeatures, ExecuteContext, coded
from jjcad.core.document import Document
from jjcad.core.errors import plain_words
from jjcad.core.sketch.check import REACH, past_reach, refusal_code
from jjcad.core.sketch.dxf import read_dxf
from jjcad.core.sketch.dxf_export import UNITS, VERSIONS, DxfExportOptions, dxf_drawing, save_dxf
from jjcad.core.sketch.imported import UNIT_MM, ImportedDrawing, ImportFileError, centred_map, drawing_box, place
from jjcad.core.sketch.insert_job import MISSING_UNITS, summary  # noqa: F401 - MISSING_UNITS kept importable here
from jjcad.core.sketch.model import DEFAULT_OPTIONS, Sketch, SketchError
from jjcad.core.sketch.profiles import plane_from_params
from jjcad.core.sketch.svg import read_svg
from jjcad.core.sketch.svg_export import SvgExportOptions, save_svg, svg_text
from jjcad.core.sketch.transform import Similarity
from jjcad.core.values import angle_deg, length_mm
from jjcad.plugins.sketch.create_ops import _working_copy_way_back
from jjcad.plugins.sketch.feature import SketchFeature

SINGLE, PER_LAYER = "single", "per_layer"
NO_SKETCH = "There is no sketch to export: draw or insert one first"


def _object(properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}


FILE = {"type": "string", "format": "path", "description": "The file to read, by its full path."}
PLANE = {
    "type": "string",
    "description": "The plane of the new sketch: an origin plane, XY, XZ or YZ, or a flat face's handle (F:Box1:top). Left out, the geometry goes into the sketch being edited.",
}
OPTIONS = {
    **_object({key: {"type": "boolean"} for key in DEFAULT_OPTIONS}, []),
    "description": (
        "The new sketch's saved options, the Sketch Palette's and the Browser's Show Dimensions (show_dimensions_outside), "
        "as the Insert dialog's preview sketch was given them; each left out at its default. Given with no plane, refused."
    ),
}
INSERT_DXF_PARAMS = _object(
    {
        "file": FILE,
        "plane": PLANE,
        "options": OPTIONS,
        "mode": {
            "type": "string",
            "enum": [SINGLE, PER_LAYER],
            "default": SINGLE,
            "description": "single: the ticked layers in one sketch; per_layer: a sketch for each, named after it.",
        },
        "units": {
            "type": "string",
            "enum": list(UNIT_MM),
            "description": "The unit the DXF's numbers are read in; left out, the file's own, else the design's.",
        },
        "x": {"type": "number", "format": "length", "default": 0.0, "description": "How far the DXF origin moves along the sketch's X axis, in mm."},
        "y": {
            "type": "number",
            "format": "length",
            "default": 0.0,
            "description": "How far the DXF origin moves along the sketch's Y axis, in mm: positive above the origin.",
        },
        "layers": {"type": "array", "items": {"type": "string"}, "description": "The layers to insert, by name; left out, every layer that holds geometry."},
    },
    ["file"],
)
INSERT_SVG_PARAMS = _object(
    {
        "file": FILE,
        "plane": PLANE,
        "options": OPTIONS,
        "x": {
            "type": "number",
            "format": "length",
            "default": 0.0,
            "description": "How far the geometry's centre moves from the sketch origin, in mm: positive to the right.",
        },
        "y": {
            "type": "number",
            "format": "length",
            "default": 0.0,
            "description": "How far the geometry's centre moves from the sketch origin, in mm: positive below it.",
        },
        "angle": {"type": "number", "format": "angle", "default": 0.0, "description": "The turn about the geometry's centre, in degrees: positive clockwise."},
        "h_flip": {"type": "boolean", "default": False, "description": "Mirror the geometry left to right about its centre."},
        "v_flip": {"type": "boolean", "default": False, "description": "Mirror the geometry top to bottom about its centre."},
        "scale": {"type": "number", "default": 1.0, "description": "How many times larger (more than 1) or smaller (less than 1); more than 0."},
    },
    ["file"],
)
INSERT_RESULT = _object(
    {
        "sketches": {"type": "array", "items": {"type": "string"}, "description": "The sketches the geometry went into, by name."},
        "entities": {"type": "integer", "description": "How many entities were inserted."},
        "message": {"type": "string", "description": "The count, what was skipped and what was changed to read the file, in words."},
    },
    ["sketches", "entities", "message"],
)
EXPORT_DXF_PARAMS = _object(
    {
        "sketch": {"type": "string", "description": "The sketch to export, by name (Sketch1)."},
        "path": {"type": "string", "format": "path", "description": "The DXF file to write, by its full path."},
        "unit": {"type": "string", "enum": list(UNITS), "description": "The unit the numbers are written in; left out, the design's."},
        "version": {
            "type": "string",
            "enum": list(VERSIONS),
            "default": VERSIONS[0],
            "description": "R2010 keeps ellipses, splines and the unit; R12 is read by older programs.",
        },
        "points": {"type": "boolean", "default": True, "description": "Write the sketch's points."},
        "projected": {"type": "boolean", "default": True, "description": "Write projected geometry (nothing in a sketch is projected before Phase 4)."},
        "construction": {"type": "boolean", "default": True, "description": "Write construction geometry, on its own layer named Construction."},
    },
    ["sketch", "path"],
)
EXPORT_SVG_PARAMS = _object(
    {
        "sketch": {"type": "string", "description": "The sketch to export, by name (Sketch1)."},
        "path": {"type": "string", "format": "path", "description": "The SVG file to write, by its full path."},
        "construction": {"type": "boolean", "default": False, "description": "Write construction geometry too, dashed, in its own layer named Construction."},
    },
    ["sketch", "path"],
)
EXPORT_RESULT = _object(
    {
        "sketch": {"type": "string"},
        "path": {"type": "string", "description": "The file written."},
        "entities": {"type": "integer", "description": "How many entities (DXF) or shapes (SVG) were written."},
        "message": {"type": "string", "description": "What was written, in words, as the status bar says it."},
    },
    ["sketch", "path", "entities", "message"],
)


# -- what the dialogs and the operations share -------------------------------------------------------------------------
def unique_name(name: str, taken: set[str]) -> str:
    """``name``, or ``name (2)``, ``name (3)``... when a feature already has it."""
    if name not in taken:
        return name
    n = 2
    while f"{name} ({n})" in taken:
        n += 1
    return f"{name} ({n})"


def sketch_features(
    document: Document,
    drawing: ImportedDrawing,
    sim: Similarity,
    layers: list[str],
    plane: dict,
    per_layer: bool,
    replacing: SketchFeature | None = None,
    options: dict[str, Any] | None = None,
) -> list[SketchFeature]:
    """The new sketches on ``plane``: one holding every ticked layer, or one per ticked layer named after it; a layer
    with nothing on it makes no sketch. Refused in words when nothing would be inserted. ``replacing`` is a sketch
    whose name and settings Single Sketch's one sketch takes; ``options`` are each new sketch's palette options."""
    taken = {f.name for f in document.features if f is not replacing}
    groups = [[layer] for layer in layers] if per_layer else [layers]
    parts = drawing.by_layer() if per_layer else {}  # each layer's entities, put by layer in one pass: never a walk of them all for each layer
    out: list[SketchFeature] = []
    for group in groups:
        source = parts.get(group[0]) if per_layer else drawing
        if source is None:
            continue
        sketch = Sketch.from_params(replacing.params) if replacing is not None and not per_layer else Sketch(plane)
        sketch.options.update(options or {})
        if not place(sketch, source, sim, group):
            continue
        if per_layer:
            name = unique_name(group[0], taken)
        else:
            name = replacing.name if replacing is not None else document.next_feature_name("Sketch")
        taken.add(name)
        out.append(SketchFeature(name, sketch.to_params()))
    if not out:
        raise SketchError(f"{drawing.name} has no geometry on the layers ticked")
    return out


def sketch_to_write(session: Any, name: str) -> Any:
    """The sketch ``name`` as it is solved: the open sketch's working copy when it is the one being edited."""
    editor = session.active_sketch if session.mode == "sketch" else None
    if editor is not None and editor.feature.name == name:
        return editor.sketch
    if not any(isinstance(f, SketchFeature) and f.name == name for f in session.document.features):
        raise coded(SketchError(f"There is no sketch called {name}"), "handle.gone", params=("sketch",), ids=(name,))
    result = session.document.sketches.get(name)
    if result is None:
        raise coded(SketchError(f"{name} could not be built, so it cannot be exported"), "sketch.refused", params=("sketch",), ids=(name,))
    return result.sketch


# -- the operations -----------------------------------------------------------------------------------------------------
def _read(reader: Any, path: str) -> ImportedDrawing:
    try:
        return reader(path)
    except ImportFileError as exc:  # the reader's own code: a damaged file's, or the finer one of a file that asks too much (item E15)
        raise coded(exc, exc.code, params=("file",)) from None
    except OSError as exc:
        raise coded(exc, "import.file.invalid", params=("file",)) from None


def _editor(session: Any) -> Any:
    return session.active_sketch if session.mode == "sketch" else None


def _new_sketch_plane(session: Any, plane: str) -> dict:
    """The new sketch's plane, refused before anything changes: a sketch being edited is finished first (S123), and
    a face that is not there is said so."""
    from jjcad.plugins.sketch import plane_of  # the plugin's own reading of a plane's name (sketch.create's)

    if _editor(session) is not None:
        raise coded(SketchError("Finish the sketch being edited first, or leave out the plane to insert into it"), "command.unavailable", params=("plane",))
    found = plane_of(plane)
    plane_from_params(found, session.document.bodies, "The sketch")
    return found


def _open_sketch(session: Any, label: str) -> Any:
    """The sketch being edited, which geometry given no plane goes into; refused with ``needs.sketch`` when there is none."""
    editor = _editor(session)
    if editor is None:
        raise coded(SketchError(f"{label}: give a plane for the new sketch, or edit the sketch the geometry goes into"), "needs.sketch", params=("plane",))
    return editor


def _refused(editor: Any, label: str) -> Exception:
    return coded(SketchError(editor.message or f"The sketch refused {label}"), refusal_code(editor.message, "sketch.refused"))


def _within_reach(features: list[Any], label: str, names: tuple[str, ...]) -> None:
    """A drawing placed or scaled so that a new sketch would hold a place or a size past the sketch's reach is refused
    before anything changes (item E25, decision 365; it took the place of E23's refusal of a rebuild the kernel failed
    on past 1e15 mm, which the reach now refuses up front)."""
    for feature in features:
        far = past_reach(Sketch.from_params(feature.params))
        if far:
            raise coded(SketchError(f"{label} was not done, so nothing changed: {far[0]}"), REACH, params=names)


def _options_need_a_plane(params: dict[str, Any], label: str) -> None:
    """``options`` are a new sketch's: given with no plane (the geometry going into the open sketch), refused in words
    rather than passed over (E5f's review, round 2, a note)."""
    if params.get("options") and params.get("plane") is None:
        raise coded(SketchError(f"{label}: options are for a new sketch, so give its plane"), "command.params.invalid", params=("options",))


def checked_layers(drawing: ImportedDrawing, asked: list | None) -> list[str]:
    """The layers Insert DXF is to place: those ``asked`` for by name, each of which must hold geometry, or every
    layer that does when none is named; refused in words for a layer the drawing has not, or for none. Each name is
    looked up in a set of the drawing's layers, not sought down their list (the square of them, in a file whose every
    line has a layer of its own)."""
    names = drawing.layer_names()
    layers = [str(layer) for layer in asked] if asked is not None else names
    known = set(names)
    for i, layer in enumerate(layers):
        if layer not in known:
            raise coded(SketchError(f"{drawing.name} has no layer {layer} with geometry on it"), "command.params.invalid", params=(f"layers[{i}]",))
    if not layers:
        raise coded(SketchError("Tick at least one layer"), "command.params.invalid", params=("layers",))
    return layers


def _prepared(session: Any, command: str, params: dict[str, Any]) -> Any:
    """The run the window prepared in a worker for these very params (item E28, ``insert_worker``): its new sketches,
    each holding its build, which the command adds as its one step; None when there is none, and the command does the
    work itself."""
    from jjcad.plugins.sketch import insert_worker

    prepared = insert_worker.take(session, command, params)
    if prepared is not None and params.get("plane") is not None:
        _new_sketch_plane(session, str(params["plane"]))  # refused as the command refuses it: a sketch being edited, a face gone
    return prepared


def _take_into_open(session: Any, prepared: Any, label: str) -> None:
    """What the window's worker made of the sketch being edited, taken as the command's one step."""
    editor = _open_sketch(session, label)
    _working_copy_way_back(session, editor)
    (feature,), (working,) = prepared.features, prepared.working
    editor.take_built(feature, working, label)


def _done(prepared: Any) -> dict[str, Any]:
    return {"sketches": [f.name for f in prepared.features], "entities": prepared.entities, "message": prepared.message}


def execute_insert_dxf(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Insert DXF (X4): the ticked layers on a new sketch, a sketch per layer, or into the sketch being edited."""
    session, document = ctx.session, ctx.document
    _options_need_a_plane(params, "Insert DXF")
    prepared = _prepared(session, "sketch.insert_dxf", params)
    if prepared is not None:
        if params.get("plane") is None:
            _take_into_open(session, prepared, "Insert DXF")
        else:
            session.push(AddFeatures(document, prepared.features, "Insert DXF"))
        return _done(prepared)
    drawing = _read(read_dxf, str(params["file"]))
    unit = params.get("units") or drawing.unit or document.display_unit.value
    layers = checked_layers(drawing, params.get("layers"))
    sim = Similarity(UNIT_MM[unit], 0.0, False, (length_mm(document, params.get("x", 0.0), "x"), length_mm(document, params.get("y", 0.0), "y")))
    read_in = None if unit == document.display_unit.value else unit
    per_layer = params.get("mode", SINGLE) == PER_LAYER
    if params.get("plane") is None and not per_layer:
        editor = _open_sketch(session, "Insert DXF")
        _working_copy_way_back(session, editor)  # a refusal leaves the open sketch and its message as they were
        made = editor.insert_drawing(drawing, sim, layers, "Insert DXF")
        if made is None:
            raise _refused(editor, "Insert DXF")
        return {"sketches": [editor.name], "entities": len(made), "message": summary(drawing, len(made), read_in)}
    if params.get("plane") is None:
        raise coded(SketchError("One Sketch per Layer makes new sketches: give their plane"), "command.params.invalid", params=("plane",))
    plane = _new_sketch_plane(session, str(params["plane"]))
    try:
        features = sketch_features(document, drawing, sim, layers, plane, per_layer, options=params.get("options"))
    except SketchError as exc:
        raise coded(exc, "sketch.refused", params=("layers",)) from None
    _within_reach(features, "Insert DXF", ("x", "y"))
    session.push(AddFeatures(document, features, "Insert DXF"))
    count = sum(len(f.params.get("entities", [])) for f in features)
    return {"sketches": [f.name for f in features], "entities": count, "message": summary(drawing, count, read_in)}


def execute_insert_svg(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Insert SVG (X7): the geometry centred, flipped, scaled, turned and moved, on a new sketch or into the open one."""
    session, document = ctx.session, ctx.document
    _options_need_a_plane(params, "Insert SVG")
    prepared = _prepared(session, "sketch.insert_svg", params)
    if prepared is not None:
        if params.get("plane") is None:
            _take_into_open(session, prepared, "Insert SVG")
        else:
            session.push(AddFeatures(document, prepared.features, "Insert SVG"))
        return _done(prepared)
    drawing = _read(read_svg, str(params["file"]))
    box = drawing_box(drawing)
    if box is None:
        raise coded(
            SketchError(f"{drawing.name} has no geometry a sketch can hold. {drawing.skipped_message()}".strip()), "import.file.invalid", params=("file",)
        )
    scale = float(params.get("scale", 1.0))
    if not scale > 0:
        raise coded(SketchError("The scale must be more than zero"), "command.params.invalid", params=("scale",))
    x, y = length_mm(document, params.get("x", 0.0), "x"), length_mm(document, params.get("y", 0.0), "y")
    angle = angle_deg(document, params.get("angle", 0.0), "angle")  # a number or an expression, as its schema says (item E23)
    sim = centred_map(box, x, y, math.radians(angle), bool(params.get("h_flip")), bool(params.get("v_flip")), scale)
    if params.get("plane") is None:
        editor = _open_sketch(session, "Insert SVG")
        _working_copy_way_back(session, editor)
        made = editor.insert_drawing(drawing, sim, None, "Insert SVG")
        if made is None:
            raise _refused(editor, "Insert SVG")
        return {"sketches": [editor.name], "entities": len(made), "message": summary(drawing, len(made), units_note=False)}
    sketch = Sketch(_new_sketch_plane(session, str(params["plane"])))
    sketch.options.update(params.get("options") or {})
    try:
        made = place(sketch, drawing, sim, None)
    except SketchError as exc:
        raise coded(exc, "sketch.refused", params=("file",)) from None
    feature = SketchFeature(document.next_feature_name("Sketch"), sketch.to_params())
    _within_reach([feature], "Insert SVG", ("scale", "x", "y"))
    session.push(AddFeatures(document, [feature], "Insert SVG"))
    return {"sketches": [feature.name], "entities": len(made), "message": summary(drawing, len(made), units_note=False)}


def _drawn(draw: Any, sketch: Any, options: Any, name: str) -> Any:
    """The file's content drawn from the sketch; nothing to write, or a letter that cannot be built, refused with
    ``export.nothing`` in plain words (the kernel's own go to the log)."""
    try:
        return draw(sketch, options, name)
    except SketchError as exc:
        raise coded(SketchError(plain_words(exc)), "export.nothing", params=("sketch",), ids=(name,)) from None


def _written(path: str, save: Any, content: Any) -> None:
    try:
        save(content, path)
    except SketchError as exc:
        raise coded(exc, "file.write", params=("path",)) from None
    except OSError as exc:  # a folder that is not there, a file another program holds
        raise coded(SketchError(f"{path} could not be written ({exc.strerror or exc})"), "file.write", params=("path",)) from None


def execute_export_dxf(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Export DXF (X5): the sketch as it is solved, in the unit and version given, to ``path``."""
    session, name, path = ctx.session, str(params["sketch"]), str(params["path"])
    options = DxfExportOptions(
        unit=params.get("unit") or session.document.display_unit.value,
        version=str(params.get("version", VERSIONS[0])),
        points=bool(params.get("points", True)),
        projected=bool(params.get("projected", True)),
        construction=bool(params.get("construction", True)),
    )
    doc, count = _drawn(dxf_drawing, sketch_to_write(session, name), options, name)
    _written(path, save_dxf, doc)
    message = f"Exported {name} to {path.replace(chr(92), '/').rsplit('/', 1)[-1]}: {count} {'entity' if count == 1 else 'entities'} ({options.version}, {options.unit})."
    return {"sketch": name, "path": path, "entities": count, "message": message}


def execute_export_svg(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Export SVG (X8): the sketch as it is solved, construction geometry only when asked, to ``path``."""
    session, name, path = ctx.session, str(params["sketch"]), str(params["path"])
    text, count = _drawn(svg_text, sketch_to_write(session, name), SvgExportOptions(construction=bool(params.get("construction", False))), name)
    _written(path, save_svg, text)
    message = f"Exported {name} to {path.replace(chr(92), '/').rsplit('/', 1)[-1]}: {count} {'shape' if count == 1 else 'shapes'} (SVG, mm)."
    return {"sketch": name, "path": path, "entities": count, "message": message}
