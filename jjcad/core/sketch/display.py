"""Which display style each sketch entity gets (no Qt, no OCCT).

Styles (reference section 3, plan answer 4): ``under`` (the sketch blue),
``constrained`` (neutral, once the curve is fixed in size and position),
``fixed`` (green, a Fix constraint on it), ``selected`` (accent, thicker),
``conflicting`` (red, a JJ CAD choice: the geometry held by the constraints
a failed solve names). Construction and centerline geometry takes the same
colours dashed: the style name gains ``_dashed``. Free endpoints (joined to
nothing) are listed separately for the hollow dots (section 14.9).
"""

from __future__ import annotations

from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.solve import SolveReport

SOLID_STYLES = ("under", "constrained", "fixed", "selected", "conflicting")
STYLES = SOLID_STYLES + tuple(f"{s}_dashed" for s in SOLID_STYLES)


def fixed_entities(sketch: Sketch) -> set[str]:
    out: set[str] = set()
    for constraint in sketch.constraints.values():
        if constraint.type == "fix":
            for ref in constraint.refs:
                out.add(sketch.entity_of(ref))
    return out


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


def style_groups(sketch: Sketch, report: SolveReport, selection: list[str] | tuple[str, ...] = ()) -> dict[str, list[str]]:
    """Entity IDs per style, every entity in exactly one group (empty groups left out)."""
    selected = set(selection)
    fixed = fixed_entities(sketch)
    conflicting = conflicting_entities(sketch, report)
    groups: dict[str, list[str]] = {}
    for entity in sketch.entities.values():
        if entity.id in selected:
            style = "selected"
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


def style_of(sketch: Sketch, report: SolveReport, entity_id: str, selection: list[str] | tuple[str, ...] = ()) -> str:
    for style, ids in style_groups(sketch, report, selection).items():
        if entity_id in ids:
            return style
    raise KeyError(entity_id)


def base_style(style: str) -> str:
    return style[: -len("_dashed")] if style.endswith("_dashed") else style
