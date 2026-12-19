"""A large SVG or DXF read for its Insert dialog in a worker (Phase 2.5 item E28; architecture rule 12).

The dialog shows the drawing before OK (chunk 6b item N30, F22). Read and shown on the window's thread, a text of 2,000
characters (55,929 curves) held the window 2.2 s. The job kind ``sketch.read`` reads the file in a worker and makes
each curve's edge, in the file's own units on a flat plane, in blocks by layer; its answer is what the dialog reads of
a drawing (``LargeDrawing``: the name, the unit, each layer's count and box, what was skipped). ``take`` reads the
blocks back in the app on the job's own thread, each a short call, as the arrays the scene shows
(``kernel.shown``), so nothing of the drawing is made on the window's thread and the preview follows the dialog's values
by its map alone.

The job's params: ``reader`` (``svg`` or ``dxf``), ``file`` and ``out_dir``, the job's folder.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from jjcad.core.errors import coded
from jjcad.core.sketch.imported import ImportedDrawing, drawing_box
from jjcad.core.sketch.model import SketchError
from jjcad.core.sketch.profiles import make_edge, origin_plane
from jjcad.kernel import carry as kernel_carry
from jjcad.kernel import shown

KIND = "sketch.read"
READING = "reading {name}"
DRAWING = "drawing {name}"
FILE_BLOCKS = 200  # blocks in one file at most: a drawing of many small layers
POINTS = "points.json"

Box = tuple[float, float, float, float]
Point = tuple[float, float]


@dataclass
class LargeDrawing:
    """A drawing a worker read: what an Insert dialog asks of an ``ImportedDrawing``, and its curves as arrays."""

    name: str
    unit: str | None
    stated_unit: str | None
    rows: list[tuple[str, int]]  # each layer that holds geometry, with how many entities
    boxes: dict[str, Box]  # each layer's box, in the file's units
    skipped: str  # what was skipped, in words
    lines: dict[str, list[Any]] = field(default_factory=dict)  # each layer's curves
    points: dict[str, list[Point]] = field(default_factory=dict)  # each layer's sketch points

    @property
    def size(self) -> int:
        return sum(count for _name, count in self.rows)

    def layer_rows(self) -> list[tuple[str, int]]:
        return self.rows

    def skipped_message(self) -> str:
        return self.skipped

    def box(self, layers: Iterable[str] | None = None) -> Box | None:
        """The box of what lies on ``layers`` (all when None), or None with nothing on them."""
        wanted = [self.boxes[name] for name in (self.boxes if layers is None else layers) if name in self.boxes]
        if not wanted:
            return None
        return (min(b[0] for b in wanted), min(b[1] for b in wanted), max(b[2] for b in wanted), max(b[3] for b in wanted))


def read(reader: str, path: str) -> ImportedDrawing:
    """The whole drawing, by the reader's own rule for how much a file may draw; its refusal coded on ``file``."""
    from jjcad.core.sketch.dxf import read_dxf
    from jjcad.core.sketch.svg import read_svg

    try:
        return (read_svg if reader == "svg" else read_dxf)(path)
    except OSError as exc:
        raise coded(SketchError(f"{Path(path).name} could not be read ({exc.strerror or exc})"), "import.file.invalid", params=("file",)) from None
    except SketchError as exc:  # ImportFileError keeps its own code (a damaged file's, or one that asks too much)
        raise coded(exc, getattr(exc, "code", "import.file.invalid"), params=("file",)) from None


class _Blocks:
    """The worker's side of the blocks: each a compound of one layer's edges, some in a file."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.files: list[dict[str, Any]] = []
        self.held: list[Any] = []
        self.layers: list[int] = []
        self.edges = 0

    def add(self, layer: int, edges: list[Any]) -> None:
        self.held.append(kernel_carry.compound_of(edges))
        self.layers.append(layer)
        self.edges += len(edges)
        if self.edges >= shown.BLOCK_CURVES or len(self.held) >= FILE_BLOCKS:
            self.write()

    def write(self) -> None:
        if self.held:
            name = f"blocks{len(self.files)}.brep"
            kernel_carry.write_shapes(self.held, self.folder / name)
            self.files.append({"file": name, "layers": self.layers})
            self.held, self.layers, self.edges = [], [], 0


def run(params: dict[str, Any], report: Callable[[float | None, str], None]) -> dict[str, Any]:
    """The worker's side (``jobs.KINDS``): see the module."""
    reader, path, folder = str(params["reader"]), str(params["file"]), Path(params["out_dir"])
    name = Path(path).name
    report(None, READING.format(name=name))
    drawing = read(reader, path)
    plane = origin_plane("XY")
    blocks = _Blocks(folder)
    total, done = len(drawing.entities), 0
    rows: list[list[Any]] = []
    boxes: list[Box | None] = []
    points: dict[str, list[Point]] = {}
    for n, (layer, part) in enumerate(drawing.by_layer().items()):
        rows.append([layer, len(part.entities)])
        boxes.append(drawing_box(part))
        edges: list[Any] = []
        for entity in part.entities:
            done += 1
            if entity.type == "point":
                points.setdefault(str(n), []).append(entity.at)  # type: ignore[attr-defined]
                continue
            try:
                edges.append(make_edge(entity, plane))
            except (SketchError, KeyError, ValueError, RuntimeError):  # a curve the sketch cannot hold or draw: OK's refusal names it
                continue
            if len(edges) == shown.BLOCK_CURVES:
                blocks.add(n, edges)
                edges = []
                report(done / total, DRAWING.format(name=name))
        if edges:
            blocks.add(n, edges)
    blocks.write()
    (folder / POINTS).write_text(json.dumps(points), encoding="utf-8")
    return {
        "name": drawing.name,
        "unit": drawing.unit,
        "stated_unit": drawing.stated_unit,
        "rows": rows,
        "boxes": boxes,
        "skipped": drawing.skipped_message(),
        "blocks": blocks.files,
    }


def take(answer: dict[str, Any], folder: str | Path, step: Callable[[float], None] | None = None) -> LargeDrawing:
    """The app's side, on the job's thread: ``run``'s answer and its files as a ``LargeDrawing``; ``step`` is called
    between the files with how far it is (it may raise to stop: a cancel)."""
    folder = Path(folder)
    names = [str(row[0]) for row in answer["rows"]]
    boxes = {name: tuple(box) for name, box in zip(names, answer["boxes"], strict=True) if box is not None}
    drawing = LargeDrawing(
        str(answer["name"]), answer["unit"], answer["stated_unit"], [(str(n), int(c)) for n, c in answer["rows"]], boxes, str(answer["skipped"])
    )
    whole = drawing.box()
    size = max(whole[2] - whole[0], whole[3] - whole[1]) if whole is not None else 0.0
    for at, entry in enumerate(answer["blocks"]):
        for layer, block in zip(entry["layers"], kernel_carry.read_shapes(folder / entry["file"]), strict=True):
            drawing.lines.setdefault(names[layer], []).extend(shown.block_arrays(block, size))
        if step is not None:
            step((at + 1) / len(answer["blocks"]))
    held = json.loads((folder / POINTS).read_text(encoding="utf-8"))
    drawing.points = {names[int(n)]: [(float(x), float(y)) for x, y in found] for n, found in held.items()}
    return drawing
