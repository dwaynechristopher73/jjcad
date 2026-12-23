"""A built sketch carried from a worker process to the app's (Phase 2.5 item E28; architecture rule 12).

Insert SVG and Insert DXF build a large drawing's sketch in a worker (``core.sketch.insert_job``): its solve and its
build (``profiles.build_result``: the edges, the region split, the faces, the names) took 90 s of the 126 s a text of
10,000 characters asked of the window's thread (S352, session PP76's measure). ``write_result`` writes what the build
made to a folder; ``read_result`` gives the same ``SketchResult`` back in the app, read in parts on the job's own
thread, each part a short call (every OCP call, and every pickle's load, holds Python's lock: one call for the whole
of it held the window for seconds).

What goes and how:

- the feature's params, and the solved sketch's where its solve moved anything, list by list in parts; the sketch is
  made again from them (``Sketch.from_params``, the form every saved design takes);
- every shape the result holds by its index in ``kernel.carry``'s files, grouped so that shapes sharing a vertex or an
  edge travel in one file and come back sharing it (a face's edges are the ones the names map gives);
- every 2D curve the region split's pieces hold, as the curve of an edge on a plane;
- the rest pickled, each long list or map in parts, a shape or a curve written as its index; the two names maps as
  their rows in order and their second names; the compound of every edge made again from the edges.

The files are the worker's own, written to a folder the app made for the job, and read with a pickle that loads only
the region split's, the solve report's and the plane's classes (``_Reader.find_class``).

``params_in_parts``, ``write_params`` and ``read_params`` are the other way, a large open sketch given to the worker: its
params in one file, read off the sketch a part at a time. At 279,649 curves ``Sketch.to_params`` stood the window 2.5 s in one call and the job's
start message, written with the sketch in it by one ``json.dumps``, 0.9 s more.
"""

from __future__ import annotations

import copy
import dataclasses
import io
import json
import pickle
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

from jjcad.core.naming import NameMap
from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.profiles import SketchResult
from jjcad.core.sketch.regions import Region
from jjcad.kernel import carry as kernel

PART = 2_000  # items in one pickled op: its load is a few milliseconds
PART_WEIGHT = 20_000  # a cycle's or a region's polygon points and pieces in one op
PART_BYTES = 1 << 20  # the pickled ops one file holds, about
MANIFEST = "sketch.json"
_PARAM_LISTS = ("entities", "constraints", "dimensions")
_LOADS = {  # the classes a part may make: the split's, the report's and the plane's; nothing else is loaded
    ("jjcad.core.sketch.regions", "SubEdge"),
    ("jjcad.core.sketch.regions", "Region"),
    ("jjcad.core.sketch.regions", "Cycle"),
    ("jjcad.core.sketch.solve", "SolveReport"),
    ("jjcad.core.sketch.profiles", "SketchPlane"),
}

Step = Callable[[float, str], None]


class _Writer(pickle.Pickler):
    def __init__(self, file: io.BytesIO, shapes: kernel.ShapeTable, curves: kernel.CurveTable) -> None:
        super().__init__(file, protocol=pickle.HIGHEST_PROTOCOL)
        self.shapes, self.curves = shapes, curves

    def persistent_id(self, obj: Any) -> Any:  # noqa: D102 - pickle's hook
        if kernel.is_shape(obj):
            return ("s", self.shapes.index(obj))
        if kernel.is_curve2d(obj):
            return ("c", self.curves.index(obj))
        return None


class _Reader(pickle.Unpickler):
    def __init__(self, file: io.BytesIO, shapes: list[Any], curves: list[Any]) -> None:
        super().__init__(file)
        self.shapes, self.curves = shapes, curves

    def persistent_load(self, pid: Any) -> Any:  # noqa: D102 - pickle's hook
        kind, index = pid
        return self.shapes[index] if kind == "s" else self.curves[index]

    def find_class(self, module: str, name: str) -> Any:  # noqa: D102 - pickle's hook
        if (module, name) not in _LOADS:
            raise pickle.UnpicklingError(f"a carried sketch holds no {module}.{name}")
        return super().find_class(module, name)


def _weight(field: str) -> Callable[[Any], int]:
    """What one item of ``field`` weighs in a part: a cycle by its polygon's points and its pieces, a region given
    whole likewise, anything else one."""
    if field in ("cycles", "regions"):
        return lambda item: 1 + len(getattr(item, "polygon", ())) + len(getattr(item, "edges", getattr(item, "boundary", ())))
    return lambda _item: 1


def _sliced(op: str, field: str, value: Any) -> list[tuple[str, str, Any]]:
    """``value`` as ops of at most ``PART`` weight each (``_weight``): a list as its slices, a map as slices of its
    items, anything else whole."""
    if not isinstance(value, (list, dict)):
        return [(op + "set", field, value)]
    kind, items = ("list", value) if isinstance(value, list) else ("dict", list(value.items()))
    weigh = _weight(field)
    budget = PART_WEIGHT if field in ("cycles", "regions") else PART
    out: list[tuple[str, str, Any]] = []
    begun, load = 0, 0
    for i, item in enumerate(items):
        load += weigh(item)
        if load >= budget:
            out.append((op + kind, field, items[begun : i + 1]))
            begun, load = i + 1, 0
    if begun < len(items) or not out:
        out.append((op + kind, field, items[begun:]))
    return out


def _params_ops(prefix: str, params: dict[str, Any]) -> list[tuple[str, str, Any]]:
    ops: list[tuple[str, str, Any]] = []
    for key, value in params.items():
        if key in _PARAM_LISTS and isinstance(value, list):
            ops += _sliced(prefix, key, value)
        else:
            ops.append((prefix + "set", key, value))
    return ops


def params_in_parts(sketch: Sketch) -> Iterator[tuple[str, str, Any]]:
    """``sketch.to_params()`` as ops of ``PART`` members at most, each read off the sketch as it is asked for. Which members
    they are is settled here, at the call; the caller keeps the sketch from changing until the last is read (``Session.held``)."""
    members = {key: list(getattr(sketch, key).values()) for key in _PARAM_LISTS}
    bare = copy.copy(sketch)
    bare.entities, bare.constraints, bare.dimensions = {}, {}, {}
    rest = bare.to_params()

    def parts() -> Iterator[tuple[str, str, Any]]:
        for key, value in rest.items():
            if key not in members:
                yield ("set", key, value)
                continue
            for start in range(0, len(members[key]) or 1, PART):  # an empty list is a part too: its key is there
                yield ("list", key, [member.to_dict() for member in members[key][start : start + PART]])

    return parts()


def write_params(parts: Iterator[tuple[str, str, Any]], path: str | Path, step: Callable[[], None] | None = None) -> None:
    """``params_in_parts``' ops written to ``path``, each a pickle of its own; ``step`` is called after each (it may raise to
    stop: a cancel)."""
    with open(path, "wb") as file:
        for part in parts:
            pickle.dump(part, file, protocol=pickle.HIGHEST_PROTOCOL)
            if step is not None:
                step()


def read_params(path: str | Path) -> dict[str, Any]:
    """The params ``write_params`` wrote to ``path``."""
    params: dict[str, Any] = {}
    data = Path(path).read_bytes()
    stream = io.BytesIO(data)
    while stream.tell() < len(data):
        op, key, value = _Reader(stream, [], []).load()
        if op == "list":
            params.setdefault(key, []).extend(value)
        else:
            params[key] = value
    return params


def _names_ops(field: str, names: NameMap) -> list[tuple[str, str, Any]]:
    rows = [(names.shape_of(element_id), element_id) for element_id in names.ids()]
    return [("names", field, rows[i : i + PART]) for i in range(0, len(rows), PART)] + [("aliases", field, names.aliases())]


def _regions_ops(regions: list[Any], cycles: list[Any]) -> list[tuple[str, str, Any]]:
    """The regions as the cycles they are made of (``regions.assemble`` gives a region its cycle's own lists, and a
    hole its outer cycle's): each as its cycle's index, its holes' and its area, or whole where a list is not a
    cycle's (the region then comes back with lists of its own)."""
    edges_of = {id(cycle.edges): i for i, cycle in enumerate(cycles)}

    def cycle_of(edges: Any, polygon: Any) -> int | None:
        i = edges_of.get(id(edges))
        return i if i is not None and cycles[i].polygon is polygon else None

    out: list[Any] = []
    for region in regions:
        outer = cycle_of(region.boundary, region.polygon)
        holes = [cycle_of(e, p) for e, p in zip(region.holes, region.hole_polygons, strict=True)] if len(region.holes) == len(region.hole_polygons) else [None]
        out.append((outer, holes, region.area) if outer is not None and None not in holes else region)
    return _sliced("", "regions", out)


_SKIPPED = ("name", "plane", "sketch", "report", "compound", "names", "profile_names", "regions", "shown")


def write_result(result: SketchResult, params: dict[str, Any], folder: str | Path, step: Step | None = None) -> dict[str, Any]:
    """``result``, built from ``params``, written to ``folder``; the manifest (JSON-ready), also written there."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    shapes, curves = kernel.ShapeTable(), kernel.CurveTable()
    report = dataclasses.replace(result.report)
    ops: list[tuple[str, str, Any]] = [("set", "name", result.name), ("set", "plane", result.plane), ("set", "report", report)]
    for f in dataclasses.fields(report):
        value = getattr(report, f.name)
        if isinstance(value, (list, dict)) and len(value) > PART:
            setattr(report, f.name, type(value)())
            ops += _sliced("r", f.name, value)
    ops += _params_ops("p", params)
    solved = result.sketch.to_params()
    same = solved == params
    if not same:
        ops += _params_ops("q", solved)
    ops += _names_ops("names", result.names) + _names_ops("profile_names", result.profile_names)
    for f in dataclasses.fields(SketchResult):
        if f.name not in _SKIPPED:
            ops += _sliced("", f.name, getattr(result, f.name))
    ops += _regions_ops(result.regions, result.cycles)  # after the cycles, which they are made of
    parts: list[str] = []
    buffer = io.BytesIO()
    for n, op in enumerate(ops):  # each op a pickle of its own, its load one short call; a file holds about PART_BYTES
        _Writer(buffer, shapes, curves).dump(op)
        if buffer.tell() >= PART_BYTES or n == len(ops) - 1:
            name = f"part{len(parts)}.pickle"
            (folder / name).write_bytes(buffer.getvalue())
            parts.append(name)
            buffer = io.BytesIO()
            if step is not None:
                step((n + 1) / len(ops), "writing the sketch")
    shape_files = []
    for group in kernel.groups(shapes.shapes):
        name = f"shapes{len(shape_files)}.brep"
        kernel.write_shapes([shapes.shapes[i] for i in group], folder / name)
        shape_files.append({"file": name, "indices": group})
    curve_files = []
    for start in range(0, len(curves.curves), kernel.GROUP_CURVES):
        name = f"curves{len(curve_files)}.brep"
        trims = kernel.write_curves(curves.curves[start : start + kernel.GROUP_CURVES], folder / name)
        curve_files.append({"file": name, "trims": trims})
    manifest = {
        "shapes": len(shapes.shapes),
        "shape_files": shape_files,
        "curve_files": curve_files,
        "parts": parts,
        "solved_is_params": same,
    }
    (folder / MANIFEST).write_text(json.dumps(manifest), encoding="utf-8")
    return manifest


def read_result(folder: str | Path, step: Step | None = None) -> tuple[SketchResult, dict[str, Any]]:
    """The result ``write_result`` wrote to ``folder`` and the params it was built from, read in parts; ``step`` is
    called between the parts with how far the read is (it may raise to stop the read: a cancel)."""
    folder = Path(folder)
    manifest = json.loads((folder / MANIFEST).read_text(encoding="utf-8"))
    total = len(manifest["shape_files"]) + len(manifest["curve_files"]) + len(manifest["parts"]) + 2
    done = 0

    def tick(message: str) -> None:
        nonlocal done
        done += 1
        if step is not None:
            step(done / total, message)

    shapes: list[Any] = [None] * int(manifest["shapes"])
    for entry in manifest["shape_files"]:
        for index, shape in zip(entry["indices"], kernel.read_shapes(folder / entry["file"]), strict=True):
            shapes[index] = shape
        tick("reading the sketch's shapes")
    curves: list[Any] = []
    for entry in manifest["curve_files"]:
        curves += kernel.read_curves(folder / entry["file"], [[tuple(t) for t in trims] for trims in entry["trims"]])
        tick("reading the sketch's curves")
    fields: dict[str, Any] = {}
    params: dict[str, Any] = {}
    solved: dict[str, Any] = {}
    report_parts: dict[str, Any] = {}
    names: dict[str, NameMap] = {"names": NameMap(), "profile_names": NameMap()}
    for part in manifest["parts"]:
        data = (folder / part).read_bytes()
        stream = io.BytesIO(data)
        while stream.tell() < len(data):  # one op at a time: each load a short call
            op, field, value = _Reader(stream, shapes, curves).load()
            prefix = op[0] if op[:1] in ("p", "q", "r") and op[1:] in ("set", "list", "dict") else ""
            target = {"p": params, "q": solved, "r": report_parts, "": fields}[prefix]
            kind = op[len(prefix) :]
            if op == "names":
                for shape, element_id in value:
                    names[field].assign(shape, element_id)
            elif op == "aliases":
                for alias, element_id in value:
                    names[field].alias(names[field].shape_of(element_id), alias)
            elif kind == "set":
                target[field] = value
            elif kind == "list":
                target.setdefault(field, []).extend(value)
            elif kind == "dict":
                target.setdefault(field, {}).update(value)
            else:
                raise pickle.UnpicklingError(f"a carried sketch holds an unknown part {op}")
        tick("reading the sketch")
    cycles = fields.get("cycles", [])
    fields["regions"] = [_region(item, cycles) for item in fields.get("regions", [])]
    report = fields.pop("report")
    for name, value in report_parts.items():
        setattr(report, name, value)
    sketch = Sketch.from_params(params if manifest["solved_is_params"] else solved)
    tick("making the sketch")
    edges = fields.get("edges", {})
    result = SketchResult(
        fields.pop("name"),
        fields.pop("plane"),
        sketch,
        report,
        compound=kernel.compound_of(list(edges.values())),
        names=names["names"],
        profile_names=names["profile_names"],
        **fields,
    )
    tick("making the sketch")
    return result, params


def _region(item: Any, cycles: list[Any]) -> Region:
    """A region as it went: whole, or made again of its cycles' own lists as ``regions.assemble`` made it."""
    if isinstance(item, Region):
        return item
    outer, holes, area = item
    return Region(cycles[outer].edges, [cycles[h].edges for h in holes], cycles[outer].polygon, [cycles[h].polygon for h in holes], area)
