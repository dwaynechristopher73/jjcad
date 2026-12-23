"""A large sketch made ready to draw, off the window's thread (Phase 2.5 item E28; architecture rule 12).

``arrays_of`` gives what a built sketch shows, its curves by style, its points and its profiles' fills, as vertex
arrays (``kernel.shown``), in short steps, so a job's thread can make them while the window answers; the scene then
shows them in milliseconds (``Scene.show_sketch``, ``arrays``). What is shown and in which style is what ``display``
says for every sketch: the same curves, colours, dashes, markers and fills. A sketch under ``LARGE_SKETCH`` curves is
shown by its shapes, as before.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from jjcad.core.sketch.display import shown_fixed_points, style_groups
from jjcad.core.sketch.entity_types import spec_of
from jjcad.kernel import shown as kernel

if TYPE_CHECKING:
    from jjcad.core.sketch.model import Sketch
    from jjcad.core.sketch.profiles import SketchResult
    from jjcad.core.sketch.solve import SolveReport

LARGE_SKETCH = 5_000  # curves from which a sketch is shown by arrays: at 5,000 its shapes took the window 0.35 s to show
SAMPLED = 2_000  # entities read to tell the sketch's size

Step = Callable[[], None]


@dataclass
class SketchArrays:
    """What a sketch shows, as arrays (``kernel.shown``)."""

    lines: dict[str, list[Any]] = field(default_factory=dict)  # style -> its curves
    dots: dict[str, Any] = field(default_factory=dict)  # style -> its sketch points
    free: Any = None  # the free endpoints' hollow dots
    fixed: Any = None  # the fixed points' dots
    fill: list[Any] = field(default_factory=list)  # the closed profiles
    options: tuple[bool, bool, bool] = (True, True, True)  # Show Points, Show Profile and Show Construction Geometries as they stood when these were made
    put_by: dict[str, Any] = field(default_factory=dict)  # the points or the fills a box hides, as they were made

    def parts(self) -> dict[str, Any]:
        """The points and the fills made so far, shown or put by."""
        points, fill, _construction = self.options
        return {**self.put_by, **({"points": (self.free, self.fixed)} if points else {}), **({"fill": self.fill} if fill else {})}


def options_of(sketch: Sketch) -> tuple[bool, bool, bool]:
    points, fill, construction = (bool(sketch.options.get(key, True)) for key in ("show_points", "show_profile", "show_construction"))
    return points, fill, construction


def size_of(sketch: Sketch) -> float:
    """About the larger side of the sketch's box in mm, read from ``SAMPLED`` of its entities at most, each by its drawn
    curve: a circle has one point of its own, its centre, and a layer that holds one circle is no drawing of no size."""
    entities = list(sketch.entities.values())
    points = [p for entity in entities[:: max(1, len(entities) // SAMPLED)] for p in (*spec_of(entity).sample(entity), *entity.points().values())]
    if not points:
        return 0.0
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return max(max(xs) - min(xs), max(ys) - min(ys))


def mesh(result: SketchResult, step: Step | None = None) -> None:
    """The profiles' triangles made and kept in their faces: the part of the work worth a worker's process, done for a
    sketch that shows no profiles too, whose box may be ticked in the window."""
    kernel.mesh_faces(result.profiles, size_of(result.sketch), step)


def of_result(result: SketchResult) -> SketchArrays:
    """What ``result``'s finished sketch shows, kept on it; with one of its show options changed since, its curves as they
    are and its points and fills by the options it has now, each made once however often its box is clicked."""
    if result.shown is None:
        result.shown = arrays_of(result)
    elif result.shown.options != options_of(result.sketch):
        result.shown = arrays_of(result, curves=result.shown)
    return result.shown


def arrays_of(
    result: SketchResult,
    step: Step | None = None,
    meshed: bool = False,
    construction: bool = True,
    report: SolveReport | None = None,
    curves: SketchArrays | None = None,
) -> SketchArrays:
    """What ``result``'s sketch shows once it is finished (``Scene.show_sketch_result``'s own reading of it).
    ``meshed``: its profiles hold their triangles already (``mesh``, in the worker that built it). ``construction``
    False leaves the construction geometry out, as an open sketch does with Show Construction Geometries off; ``report``
    colours it by the open sketch's own solve where that says more than the build's. ``curves``: the curves are these
    arrays' own, made before of the same sketch in the same colours."""
    sketch, size = result.sketch, size_of(result.sketch)
    out = SketchArrays(options=options_of(sketch))
    if curves is not None:
        out.lines, out.dots = curves.lines, curves.dots
    for style, ids in style_groups(sketch, report or result.report).items() if curves is None else ():
        if not construction:
            ids = [entity_id for entity_id in ids if sketch.entities[entity_id].linetype != "construction"]
        shapes = [result.edges[entity_id] for entity_id in ids if entity_id in result.edges]
        points = [shape for shape in shapes if kernel.is_vertex(shape)]
        if len(shapes) > len(points):
            out.lines[style] = kernel.line_arrays([s for s in shapes if not kernel.is_vertex(s)] if points else shapes, size, step)
        if points:
            out.dots[style] = kernel.point_array([kernel.vertex_place(v) for v in points])
    plane, (points, fill, shows_construction), made = result.plane, out.options, curves.parts() if curves is not None else {}
    if curves is not None and curves.options[2] is not shows_construction:
        made.pop("points", None)  # the dots of points fixed on construction geometry go and come with it
    if points and "points" not in made:
        free = kernel.point_array([plane.to_3d(*sketch.point(ref)) for ref in sketch.free_endpoints()])
        made["points"] = (free, kernel.point_array([plane.to_3d(*sketch.point(ref)) for ref in shown_fixed_points(sketch)]))
    if fill and "fill" not in made:
        if not meshed and result.profiles:
            kernel.mesh_faces(result.profiles, size, step)
        made["fill"] = kernel.fill_arrays(result.profiles, step)
    if points:
        out.free, out.fixed = made.pop("points")
    if fill:
        out.fill = made.pop("fill")
    out.put_by = made
    return out
