"""STEP reading (no UI, no subprocess logic here).

``read_step`` loads a STEP file with OCCT's ``STEPControl_Reader``, splits
the transferred roots into bodies (one per solid; a shell or face root is
kept as one body) and validates each with ``kernel.validate`` (checker,
then healing retries, then a clear error). Lengths are converted to
millimetres by the reader: ``xstep.cascade.unit`` is ``MM``, so an inch
file comes in at 25.4 mm per inch.

This runs in the import worker process (see ``kernel.step_worker``): the
OCCT reader and checker can crash on a malformed file, so the app never
calls it in-process (rule 10). Phase 4 reuses it for STEP import into the
history.

Progress (Phase 2.5 item E11): ``read_step(path, progress)`` calls
``progress(fraction, message)`` at each stage. OCCT reports a transfer's
progress through a ``Message_ProgressIndicator`` a caller subclasses, and
the OCP package binds that class with no constructor and no concrete child
(measured: ``TypeError: No constructor defined``, no subclass in its 319
modules), so the two OCCT stages, the file's read and its translation, give
no figure and say so (``fraction`` None); the check of the bodies, which is
this module's own loop, counts them.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_COMPOUND, TopAbs_COMPSOLID, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS_Shape

from jjcad.kernel.validate import InvalidGeometryError, validate

log = logging.getLogger(__name__)

STEP_SUFFIXES = (".step", ".stp")
READING = "reading the file"  # the stages' words, as the status bar shows them after the file's name
TRANSLATING = "translating the shapes"
CHECKING = "checking body {n} of {count}"


class StepReadError(RuntimeError):
    """The file could not be read as STEP, or contained nothing usable.
    ``str(error)`` is plain English for the user; ``detail`` carries the
    reader's own status or reasons for the log."""

    code = "import.step.read"

    def __init__(self, message: str, detail: str = "") -> None:
        super().__init__(message)
        self.detail = detail


@dataclass
class StepBody:
    shape: TopoDS_Shape
    label: str
    healed: bool = False  # the checker failed first and a healed copy passed


@dataclass
class StepResult:
    bodies: list[StepBody] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)  # bodies that failed validation, with the reason
    unit: str = "MM"


def is_step_path(path: str | Path) -> bool:
    return Path(path).suffix.lower() in STEP_SUFFIXES


def _solids(shape: TopoDS_Shape) -> list[TopoDS_Shape]:
    kind = shape.ShapeType()
    if kind in (TopAbs_COMPOUND, TopAbs_COMPSOLID):
        out: list[TopoDS_Shape] = []
        explorer = TopExp_Explorer(shape, TopAbs_SOLID)
        while explorer.More():
            out.append(explorer.Current())
            explorer.Next()
        return out or [shape]  # a compound of shells or faces stays one body
    return [shape]


def _silent(fraction: float | None, message: str) -> None:
    """No one is listening for the progress."""


def read_step(path: str | Path, progress: Callable[[float | None, str], None] = _silent) -> StepResult:
    path = Path(path)
    if not path.is_file():
        raise StepReadError(f"{path} does not exist")
    Interface_Static.SetCVal_s("xstep.cascade.unit", "MM")  # internal unit is mm (rule 9)
    reader = STEPControl_Reader()
    progress(None, READING)  # one OCCT call with no figure (the module's note)
    status = reader.ReadFile(str(path))
    if status != IFSelect_RetDone:
        log.warning("STEP reader could not read %s: status %s", path, status)
        raise StepReadError(
            f"{path.name} could not be read as a STEP file. Check that it is a STEP (.step or .stp) file and is not damaged.",
            detail=f"reader status {status}",
        )
    if reader.NbRootsForTransfer() == 0:
        raise StepReadError(f"{path.name} contains no 3D shapes.", detail="no roots for transfer")
    progress(None, TRANSLATING)  # as the read: OCCT's own progress cannot be heard through OCP
    reader.TransferRoots()
    result = StepResult(unit=Interface_Static.CVal_s("xstep.cascade.unit"))
    stem = path.stem
    roots = [reader.Shape(i) for i in range(1, reader.NbShapes() + 1)]
    solids = [solid for root in roots if not root.IsNull() for solid in _solids(root)]
    for index, solid in enumerate(solids, start=1):
        progress((index - 1) / len(solids), CHECKING.format(n=index, count=len(solids)))
        label = stem if index == 1 else f"{stem}_{index}"
        try:
            valid = validate(solid, f"{label} from {path.name}")
        except InvalidGeometryError as exc:
            log.warning("Skipping %s: %s", label, exc)
            result.skipped.append(f"{label}: {exc}")
            continue
        result.bodies.append(StepBody(valid, label, healed=valid is not solid))
    if not result.bodies:
        reasons = "; ".join(result.skipped) or "no solids, shells or faces"
        log.warning("STEP file %s has no valid geometry: %s", path, reasons)
        raise StepReadError(
            f"{path.name} contains no valid solid geometry, so nothing could be shown.", detail=reasons
        )
    return result
