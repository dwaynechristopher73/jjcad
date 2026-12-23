"""Insert SVG and Insert DXF of a large drawing in a worker (Phase 2.5 item E28; architecture rule 12).

A text of 10,000 characters drawn glyph by glyph (279,649 curves) took the window's thread 126 s to insert, 90 s of
it the sketch's solve and build (session PP76's measure). The job kind ``sketch.insert`` does in a worker process
what the typed ``sketch.insert_svg`` and ``sketch.insert_dxf`` do before they change the design: read the file, place
the drawing on each new sketch, refuse a place past the sketch's reach, then solve and build each sketch as a new
sketch feature's first regeneration does (``SketchFeature.execute`` with nothing kept), and write each build to a
folder of its own (``core.sketch.carry``). Its answer names the sketches, the count and the words the status bar
says. The app reads the builds back on the job's own thread and hands each to its feature (``SketchFeature.hand_over``),
so the design's regeneration builds nothing again; a cancel stops the worker within a second, or the reading at its
next part, and the design is as it was.

The job's params: ``reader`` (``svg`` or ``dxf``), ``file``, ``values`` (the typed command's: ``x``, ``y`` and, for an
SVG, ``angle``, ``h_flip``, ``v_flip``, ``scale``; for a DXF ``units``), ``unit`` (the design's, a DXF's unit when the
file and ``units`` name none), ``label`` (``Insert SVG``), ``reach`` (the params a refusal past the reach names) and
``sketches``: each new sketch's ``name``, ``plane`` (as saved), ``frame`` (the plane as the app read it: origin, X and
Y), ``options`` and ``layers`` (the DXF layers it takes; none: all). ``out_dir`` is the job's folder.

Two more ways in (item E28's last part). A sketch with ``into`` is the one being edited, its params as it stands in the
file ``into`` names (``carry.write_params``, in the job's folder): the drawing is placed in it and the whole solved as an
edit's commit solves it, then solved again from what it keeps, so the app takes the edit as made
(``SketchEditor.take_built``). ``values`` holding ``as_drawn`` is File > Open of the file:
the drawing where its own origin puts it, in the file's unit or else ``unit``, and the answer names the unit the new
design takes (``display_unit``).
"""

from __future__ import annotations

import math
from collections.abc import Callable
from pathlib import Path
from typing import Any

from jjcad.core import collecting
from jjcad.core.errors import coded
from jjcad.core.sketch import carry, shown
from jjcad.core.sketch.check import REACH, past_reach, refuse_past_reach, refusal_code
from jjcad.core.sketch.imported import UNIT_MM, UNIT_NAMES, ImportedDrawing, centred_map, checked_layers, drawing_box, place
from jjcad.core.sketch.model import Sketch, SketchError
from jjcad.core.sketch.profiles import SketchPlane, build_result
from jjcad.core.sketch.read_job import read
from jjcad.core.sketch.solve import ProvenPieces, solve_sketch
from jjcad.core.sketch.transform import Similarity
from jjcad.core.units import file_unit

KIND = "sketch.insert"
Say = Callable[[str, float], None]
MISSING_UNITS = "The selected DXF file does not contain units information. The design's units will be used."
READING = "reading {name}"
PLACING = "placing {name}"
SOLVING = "solving {sketch}"
DRAWING = "drawing {sketch}"
SPLITTING = "splitting {sketch} into profiles"
FILLING = "building {sketch}'s profiles"
WRITING = "handing {sketch} over"
# where each stage of one sketch's work begins, as a part of it: the shares measured at 27,962 and 279,649 curves
AT = {SOLVING: 0.0, DRAWING: 0.1, SPLITTING: 0.2, FILLING: 0.45, WRITING: 0.75}


def summary(drawing: ImportedDrawing, count: int, read_in: str | None = None, units_note: bool = True) -> str:
    """The words after an insert: the count, then what was skipped and what was changed to read it. A DXF with no
    unit gets Fusion's sentence when it was read in the design's unit, else the unit the user chose (``read_in``); an SVG (``units_note`` false) has no such sentence."""
    parts = [f"Inserted {count} {'entity' if count == 1 else 'entities'} from {drawing.name}.", drawing.skipped_message(), *drawing.notes]
    if drawing.unit is None and units_note:
        parts.append(MISSING_UNITS if read_in is None else f"{drawing.name} names no units; it was read in {UNIT_NAMES.get(read_in, read_in)}.")
    return " ".join(p for p in parts if p)


def placement(reader: str, drawing: ImportedDrawing, values: dict[str, Any], unit: str) -> tuple[Similarity, str | None]:
    """The map from the file's numbers to sketch millimetres the typed command reads from ``values`` (its lengths and
    its angle already in millimetres and degrees), and for a DXF the unit it was read in when that is not ``unit``."""
    if values.get("as_drawn"):  # File > Open: an SVG is in millimetres, a DXF in its own unit or the new design's
        return Similarity(1.0 if reader == "svg" else UNIT_MM[drawing.unit or unit]), None
    if reader == "svg":
        box = drawing_box(drawing)
        if box is None:
            raise coded(
                SketchError(f"{drawing.name} has no geometry a sketch can hold. {drawing.skipped_message()}".strip()), "import.file.invalid", params=("file",)
            )
        scale = float(values.get("scale", 1.0))
        x, y = float(values.get("x", 0.0)), float(values.get("y", 0.0))
        sim = centred_map(box, x, y, math.radians(float(values.get("angle", 0.0))), bool(values.get("h_flip")), bool(values.get("v_flip")), scale)
        return sim, None
    used = values.get("units") or drawing.unit or unit
    return Similarity(UNIT_MM[used], 0.0, False, (float(values.get("x", 0.0)), float(values.get("y", 0.0)))), (None if used == unit else used)


def frame_of(plane: SketchPlane) -> list[list[float]]:
    """A plane as the job's JSON carries it: its origin, X and Y, the floats as they are (a float's JSON text reads back
    to the same float), so the build's plane equals the app's own reading of it."""
    return [list(plane.origin), list(plane.x_dir), list(plane.y_dir)]


def plane_from_frame(frame: list[list[float]]) -> SketchPlane:
    origin, x_dir, y_dir = (tuple(float(c) for c in v) for v in frame)
    return SketchPlane(origin, x_dir, y_dir)  # type: ignore[arg-type]


def build(name: str, params: dict[str, Any], plane: SketchPlane, say: Say = lambda _stage, _part: None) -> Any:
    """The sketch ``params`` solved and built as a new sketch feature's first regeneration does: nothing carried from
    a last solve or build (``SketchFeature.execute``). ``say`` is told each stage after the solve, which its caller
    tells, and how far through it the work is."""
    sketch = Sketch.from_params(params)
    report = solve_sketch(sketch, previous=None, keep_sides=True, proven=ProvenPieces(), given=None)
    if report.reach:  # solved past the sketch's reach (item E25): the stored geometry is built, never the far places
        sketch = Sketch.from_params(params)
    stages = {"edges": DRAWING, "split": SPLITTING, "faces": FILLING}
    return build_result(name, sketch, plane, report, previous=None, step=lambda stage, part: say(stages[stage], part))


def settled(params: dict[str, Any]) -> dict[str, Any]:
    """An edited sketch's params as its commit keeps them: the whole solved, refused in the solve's words when it will
    not solve (``SketchEditor.commit``; the build after this solves them once more, as the commit's safety net does)."""
    sketch = Sketch.from_params(params)
    report = solve_sketch(sketch, proven=ProvenPieces())
    if report.status in ("failed", "degenerate"):
        raise coded(SketchError(report.message or "The sketch does not solve with the drawing in it"), refusal_code(report.message, "sketch.refused"))
    return sketch.to_params()


def run(params: dict[str, Any], report: Any) -> dict[str, Any]:
    """The worker's side (``jobs.KINDS``): see the module. The collector is held off: what is made here stays to the end,
    and its passes over it took a sixth of the time."""
    with collecting.held_off():
        return _run(params, report)


def _run(params: dict[str, Any], report: Any) -> dict[str, Any]:
    reader, path = str(params["reader"]), str(params["file"])
    name = Path(path).name
    report(None, READING.format(name=name))
    drawing = read(reader, path)
    sim, read_in = placement(reader, drawing, dict(params.get("values") or {}), str(params.get("unit", "mm")))
    label, out_dir = str(params.get("label", "Insert")), Path(params["out_dir"])
    opened = bool((params.get("values") or {}).get("as_drawn"))
    planned = list(params["sketches"])
    asked = [layer for plan in planned if plan.get("layers") is not None for layer in plan["layers"]]
    if asked:  # as the typed command refuses them: the file may have been saved over since its layers were ticked
        checked_layers(drawing, asked)
    parts = drawing.by_layer() if any(plan.get("per_layer") for plan in planned) else {}  # each layer's entities, in one pass
    made: list[dict[str, Any]] = []
    total = 0
    for n, plan in enumerate(planned):
        report(n / len(planned), PLACING.format(name=name))
        layers = plan.get("layers")
        source = parts[layers[0]] if plan.get("per_layer") else drawing
        into = plan.get("into")
        sketch = Sketch(dict(plan["plane"])) if into is None else Sketch.from_params(carry.read_params(into))
        sketch.options.update(plan.get("options") or {})
        try:
            count = len(place(sketch, source, sim, layers))
        except SketchError as exc:
            raise coded(exc, "sketch.refused", params=("file",)) from None
        if not count:
            continue
        sketch_params = sketch.to_params()
        if opened:
            refuse_past_reach(sketch, drawing.name, reader.upper())
        far = past_reach(Sketch.from_params(sketch_params))
        if far:
            raise coded(SketchError(f"{label} was not done, so nothing changed: {far[0]}"), REACH, params=tuple(params.get("reach", ("x", "y"))))
        made.append({"name": plan["name"], "params": sketch_params, "frame": plan["frame"], "entities": count, "into": into is not None})
        total += count
    answer = {"sketches": made, "entities": total, "message": summary(drawing, total, read_in, units_note=reader == "dxf")}
    if opened:
        unit = file_unit(drawing.stated_unit)
        answer["display_unit"] = unit.value if unit is not None else None
        if not made:
            answer["message"] = f"{drawing.name} has no geometry a sketch can hold. {drawing.skipped_message()}".strip()
    del drawing  # a large one's entities are not held through the build of the sketches made of them
    parts.clear()
    source = sketch = None
    # with nothing placed the answer names no sketch: the typed command, given nothing prepared, refuses it in its own words
    for n, entry in enumerate(made):
        sketch_name = entry["name"]

        def say(stage: str, part: float, n: int = n, sketch_name: str = sketch_name) -> None:
            begins = AT[stage]
            ends = min([at for at in AT.values() if at > begins], default=1.0)
            report((n + begins + part * (ends - begins)) / len(made), stage.format(sketch=sketch_name))

        say(SOLVING, 0.0)
        sketch_params = settled(entry.pop("params")) if entry["into"] else entry.pop("params")
        result = build(sketch_name, sketch_params, plane_from_frame(entry["frame"]), say)
        shown.mesh(result)  # its fills' triangles go with its faces, so the app's thread makes none
        entry["folder"] = str(out_dir / f"sketch{n}")
        carry.write_result(result, sketch_params, entry["folder"], lambda part, _words, say=say: say(WRITING, part))
    return answer
