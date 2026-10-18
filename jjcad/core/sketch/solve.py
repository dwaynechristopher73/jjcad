"""Build the solver system from a ``Sketch``, run it and write the result back.

``solve_sketch`` returns a ``SolveReport``: the status, the degrees of
freedom, the conflicting and redundant constraint IDs, the degenerate
entities, the per-entity constrained flags (for the colouring) and a
plain-English message naming the culprits. On a good solve the coordinates
go back into the entities and driven dimensions take their measured value;
on a failed or degenerate solve nothing is written (rule: never commit
invalid geometry).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from jjcad.core.sketch.describe import conflict_words, report_message
from jjcad.core.sketch.dimensions import measure, solver_value
from jjcad.core.sketch.model import Arc, Circle, Line, Point, Sketch, SketchError
from jjcad.solver.backend import SketchSolverBackend, SolverError, create_backend


@dataclass
class SolveReport:
    status: str  # "ok", "failed", "degenerate", "empty"
    dof: int = 0
    conflicting: list[str] = field(default_factory=list)
    redundant: list[str] = field(default_factory=list)
    partially_redundant: list[str] = field(default_factory=list)
    degenerate: list[str] = field(default_factory=list)
    constrained: dict[str, bool] = field(default_factory=dict)  # entity ID -> fully determined
    probe_complete: bool = True  # False: the constrained probe hit its budget, the colouring is partial
    seconds: float = 0.0
    probe_seconds: float = 0.0
    message: str = ""  # plain English: what is wrong, naming the culprits in words (core.sketch.describe)
    conflict_words: str = ""  # the conflicting constraints in words, for the status label

    @property
    def ok(self) -> bool:
        return self.status in ("ok", "empty")

    @property
    def fully_constrained(self) -> bool:
        """An empty sketch counts as constrained (reference section 3)."""
        return self.ok and self.dof == 0

    def label(self, sketch_name: str) -> str:
        """The status bar text (a JJ CAD addition, plan departure 1.2)."""
        if self.status == "failed" and self.conflicting:
            return f"{sketch_name}: Over-constrained: {self.conflict_words or conflict_text(self.conflicting)}"
        if self.status == "degenerate":
            return f"{sketch_name}: {self.message}"
        if self.fully_constrained:
            return f"{sketch_name}: Fully constrained"
        unit = "degree" if self.dof == 1 else "degrees"
        return f"{sketch_name}: {self.dof} {unit} of freedom"


def conflict_text(ids: list[str]) -> str:
    """The fallback wording by ID, for a report built without a sketch."""
    if len(ids) == 1:
        return f"{ids[0]} cannot be satisfied"
    *others, last = ids
    return f"{last} conflicts with {', '.join(others)}"


def word_report(report: SolveReport, sketch: Sketch, picked=(), format_length=None) -> SolveReport:
    """Write the report's message and conflict words in plain English,
    relative to ``picked`` and in the document's unit (``format_length``);
    the editor calls this again with what it knows."""
    report.message = report_message(sketch, report.status, report.conflicting, report.degenerate, report.redundant, picked, format_length)
    report.conflict_words = conflict_words(sketch, report.conflicting, picked, format_length) if report.conflicting else ""
    return report


def build_backend(sketch: Sketch, backend: SketchSolverBackend | None = None) -> SketchSolverBackend:
    """Load every entity, constraint and dimension of ``sketch`` into a backend."""
    backend = backend or create_backend()
    for entity in sketch.entities.values():
        if isinstance(entity, Point):
            backend.add_point(entity.id, *entity.at)
        elif isinstance(entity, Line):
            backend.add_line(entity.id, entity.start, entity.end)
        elif isinstance(entity, Circle):
            backend.add_circle(entity.id, entity.center, entity.radius)
        elif isinstance(entity, Arc):
            backend.add_arc(entity.id, entity.center, entity.radius, entity.start_angle, entity.end_angle)
        else:  # pragma: no cover - the model only makes these four
            raise SolverError(f"{entity.id} has a type the solver does not know ({entity.type})")
    for constraint in sketch.constraints.values():
        backend.add_constraint(constraint.id, constraint.type, constraint.refs)
    for dimension in sketch.dimensions.values():
        # A driven dimension adds no equation and is measured in core afterwards: loaded
        # as a free parameter with a stale value it pulls the geometry (chunk 3 spike).
        if not dimension.driven:
            backend.add_constraint(dimension.id, dimension.type, dimension.refs, solver_value(dimension), driving=True)
    return backend


def write_back(sketch: Sketch, backend: SketchSolverBackend) -> None:
    for entity in sketch.entities.values():
        if isinstance(entity, Point):
            entity.at = backend.point(entity.id)
        elif isinstance(entity, Line):
            entity.start = backend.point(f"{entity.id}.start")
            entity.end = backend.point(f"{entity.id}.end")
        elif isinstance(entity, Circle):
            cx, cy, r = backend.circle(entity.id)
            entity.center, entity.radius = (cx, cy), r
        elif isinstance(entity, Arc):
            cx, cy, r, a0, a1 = backend.arc(entity.id)
            entity.set_geometry((cx, cy), r, a0, a1)
    measure_driven(sketch)


def measure_driven(sketch: Sketch) -> None:
    """Driven dimensions show the measured value (reference 10.3)."""
    for dimension in sketch.dimensions.values():
        if dimension.driven:
            try:
                dimension.value = measure(sketch, dimension)
            except SketchError:
                pass


def solve_sketch(sketch: Sketch, write: bool = True, probe: bool = True, previous: SolveReport | None = None) -> SolveReport:
    """Solve ``sketch`` in place (unless ``write`` is False) and report. The
    backend diagnoses again at the solution, so the dof and the redundant
    list are those of the solved geometry (a second Collinear on the same
    lines reads redundant only there).

    With ``previous`` (the report of the same sketch before a value-only
    change: a dimension or parameter edit), the solve runs without a
    diagnosis or the constrained probe and the dof, the redundancy and
    the per-entity flags are carried over, since a value change leaves
    them alone (chunk 3 spike: the diagnosis costs 0.9 s at 400 dimensions
    against a few milliseconds for the solve). A failed value-only solve
    falls back to the full solve so the conflict is named."""
    if not sketch.entities:
        return SolveReport("empty", 0)
    backend = build_backend(sketch)
    if previous is not None and previous.status == "ok":
        quick = backend.solve(probe=False, diagnose=False)
        if quick.status == "ok":
            report = SolveReport(
                "ok", previous.dof, [], list(previous.redundant), list(previous.partially_redundant), [],
                dict(previous.constrained), previous.probe_complete, quick.seconds, 0.0, previous.message, previous.conflict_words,
            )
            if write:
                write_back(sketch, backend)
            return report
        backend = build_backend(sketch)
    result = backend.solve(probe=probe)
    redundant = list(result.redundant)
    report = SolveReport(
        result.status, result.dof, list(result.conflicting), redundant,
        list(result.partially_redundant), list(result.degenerate),
        {eid: result.constrained.get(eid, False) for eid in sketch.entities},
        result.probe_complete, result.seconds, result.probe_seconds,
    )
    word_report(report, sketch)
    if write and result.status == "ok":
        write_back(sketch, backend)
    return report
