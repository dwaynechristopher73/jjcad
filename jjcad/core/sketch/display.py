"""Which display style each sketch entity gets (no Qt, no OCCT).

Styles (reference section 3, plan answer 4): ``under`` (the sketch blue),
``constrained`` (neutral, once the curve is fixed in size and position),
``fixed`` (green, a Fix constraint on it), ``selected`` (accent, thicker),
``conflicting`` (red, a JJ CAD choice: the geometry held by the constraints
a failed solve names), ``hover`` (the entity under the cursor, chunk 2).
Construction and centerline geometry takes the same colours dashed: the
style name gains ``_dashed``. Free endpoints (joined to nothing) are listed
separately for the hollow dots (section 14.9); fixed, selected and hovered
points (``point_groups``) are drawn as marked dots in the fixed green, the
selection and the hover colours. Only geometry that is itself fixed is green:
a Fix on a curve's end point greens that point, not the curve (chunk 6b item
F11, decision 246).
"""

from __future__ import annotations

from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.solve import SolveReport

SOLID_STYLES = ("under", "constrained", "fixed", "selected", "conflicting", "hover")
STYLES = SOLID_STYLES + tuple(f"{s}_dashed" for s in SOLID_STYLES)


def fixed_entities(sketch: Sketch) -> set[str]:
    """The entities a Fix holds as a whole, drawn green: a reference that is itself an entity (a line, an arc, a
    circle, a sketch point by its ID). A Fix on a curve's point holds that point only (``fixed_points``) and the curve
    keeps its own colour, as it can still turn and stretch about it (F11, decision 246; Autodesk's Fix/UnFix: "The
    selected geometry turns green"; a line whose two ends are fixed one by one stays its own colour, U93)."""
    out: set[str] = set()
    for constraint in sketch.constraints.values():
        if constraint.type == "fix":
            out.update(ref for ref in constraint.refs if ref in sketch.entities)
    return out


def fixed_points(sketch: Sketch) -> list[str]:
    """The point references a Fix holds (a curve's end or centre), drawn as green dots (F11), in the order made."""
    out: list[str] = []
    for constraint in sketch.constraints.values():
        if constraint.type == "fix":
            out.extend(ref for ref in constraint.refs if ref not in sketch.entities and "." in ref and sketch.is_point_ref(ref) and ref not in out)
    return out


def shown_fixed_points(sketch: Sketch) -> list[str]:
    """The fixed points drawn as green dots, in an open sketch and a finished one alike: by the sketch's Show Points, as
    its other points are, and none on construction geometry that Show Construction Geometries hides (F11's review)."""
    if not sketch.options.get("show_points", True):
        return []
    hidden = not sketch.options.get("show_construction", True)
    return [ref for ref in fixed_points(sketch) if not (hidden and sketch.entities[sketch.entity_of(ref)].linetype == "construction")]


def conflicting_entities(sketch: Sketch, report: SolveReport) -> set[str]:
    out: set[str] = set()
    if report.status != "failed":
        return out
    for cid in report.conflicting:
        item = sketch.constraints.get(cid) or sketch.dimensions.get(cid)
        if item is not None:
            for ref in item.refs:
                out.add(sketch.entity_of(ref))
    return out


def style_groups(sketch: Sketch, report: SolveReport, selection: list[str] | tuple[str, ...] = (), hover: str | None = None) -> dict[str, list[str]]:
    """Entity IDs per style, every entity in exactly one group (empty groups
    left out). ``selection`` may hold point references and constraint IDs
    too; only entity IDs colour a curve. ``hover`` is the entity under the
    cursor (a point reference hovers nothing here)."""
    selected = {s for s in selection if s in sketch.entities}
    fixed = fixed_entities(sketch)
    conflicting = conflicting_entities(sketch, report)
    groups: dict[str, list[str]] = {}
    for entity in sketch.entities.values():
        if entity.id in selected:
            style = "selected"
        elif entity.id == hover:
            style = "hover"
        elif entity.id in conflicting:
            style = "conflicting"
        elif entity.id in fixed:
            style = "fixed"
        elif report.ok and report.constrained.get(entity.id, False):
            style = "constrained"
        else:
            style = "under"
        if entity.linetype in ("construction", "centerline"):
            style += "_dashed"
        groups.setdefault(style, []).append(entity.id)
    return groups


def point_groups(sketch: Sketch, selection: list[str] | tuple[str, ...] = (), hover: str | None = None, fixed: bool = True) -> dict[str, list[str]]:
    """Point references drawn as marked dots: ``fixed`` (a Fix on the point, unless selected or hovered; F11),
    ``selected`` (in the selection) and ``hover`` (under the cursor, unless selected); the scene draws the selected and
    hovered ones over the fixed ones. ``fixed`` False leaves the fixed ones out: a large sketch's arrays show them."""
    groups: dict[str, list[str]] = {}
    selected = [s for s in selection if "." in s and sketch.is_point_ref(s)]
    held = [ref for ref in shown_fixed_points(sketch) if ref not in selected and ref != hover] if fixed else []
    if held:
        groups["fixed"] = held
    if selected:
        groups["selected"] = selected
    if hover is not None and "." in hover and hover not in selected and sketch.is_point_ref(hover):
        groups["hover"] = [hover]
    return groups


def style_of(sketch: Sketch, report: SolveReport, entity_id: str, selection: list[str] | tuple[str, ...] = ()) -> str:
    for style, ids in style_groups(sketch, report, selection).items():
        if entity_id in ids:
            return style
    raise KeyError(entity_id)


def base_style(style: str) -> str:
    return style[: -len("_dashed")] if style.endswith("_dashed") else style
