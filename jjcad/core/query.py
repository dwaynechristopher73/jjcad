"""The query API's two own answers (Phase 2.5 item E7): a design's summary and a measure. Both only read; the
commands ``query.summary`` and ``query.measure`` (the built-in ``query`` plugin) call them, as ``query.snapshot`` and
``query.diff`` call ``jjcad.core.state``. Lengths are millimetres (architecture rule 9), areas square millimetres,
volumes cubic millimetres.
"""

from __future__ import annotations

from typing import Any

from jjcad.core.errors import CommandError, coded
from jjcad.core.handles import resolve
from jjcad.kernel import measure as kernel_measure

MEASURED_KINDS = ("body", "face")  # what has an area; a body has a volume too


def summary(session: Any) -> dict[str, Any]:
    """The open design in one small answer: its unit, its features, its bodies, its sketches with each one's solve
    status and degrees of freedom, and how many parameters it holds."""
    document = session.document
    sketches = []
    for feature in document.features:
        if not callable(getattr(feature, "sketch", None)):
            continue
        result = document.sketches.get(feature.name)
        if result is None:  # suppressed, or after a feature that failed to rebuild
            sketches.append({"name": feature.name, "status": "suppressed" if feature.suppressed else "not built"})
            continue
        report, model = result.report, result.sketch
        sketches.append(
            {
                "name": feature.name,
                "status": str(report.status),
                "dof": int(report.dof),
                "fully_constrained": bool(report.fully_constrained),
                "entities": len(model.entities),
                "constraints": len(model.constraints),
                "dimensions": len(model.dimensions),
                "profiles": len(result.profiles),
            }
        )
    return {
        "unit": document.display_unit.value,
        "path": document.path or "",
        "modified": bool(session.dirty),
        "view_only": False,  # no design is view only since item E19; the key stays until API 2 (rule 7)
        "features": [{"name": f.name, "type": type(f).type_name, "suppressed": bool(f.suppressed)} for f in document.features],
        "bodies": [{"id": body.id, "created_by": body.created_by} for body in document.bodies.values()],
        "sketches": sketches,
        "parameters": {"user": len(document.parameters), "model": len(document.model_parameters())},
    }


def _refusal(error: CommandError) -> Exception:
    return coded(ValueError(error.message), error.code, params=("handles",), ids=error.ids, fixes=error.fixes, detail=error.detail)


def measure(document: Any, handles: list[str] | None = None) -> dict[str, Any]:
    """The measure of each body or face ``handles`` names, every body of the design when none is named: its volume
    (a solid body's; a body that is a shell or loose faces has none), its area, its bounding box and its centre of mass, with the accuracy each was computed to. A handle
    that does not name exactly one built body or face is refused with the handle's own code."""
    names = list(document.bodies) if handles is None else list(handles)
    items = []
    for name in names:
        found = resolve(document, name)
        if found.error is not None:
            raise _refusal(found.error)
        if found.kind not in MEASURED_KINDS:
            raise coded(
                ValueError(f"{name} is {'an' if found.kind[0] in 'aeiou' else 'a'} {found.kind}: a measure is taken of a body or a face."),
                "command.params.invalid",
                params=("handles",),
                ids=(name,),
            )
        target = found.entities[0]
        m = kernel_measure.measure(target.shape if found.kind == "body" else target)
        item: dict[str, Any] = {
            "handle": name,
            "kind": found.kind,
            "area": m.area,
            "box": {"min": list(m.box_min), "max": list(m.box_max)},
            "centre_of_mass": list(m.centre),
        }
        item["accuracy"] = {"area": max(m.area_error, 0.0)}
        if m.volume is not None and m.volume_error is not None:  # a body that holds a solid; a shell or a face has none
            item["volume"] = m.volume
            item["accuracy"]["volume"] = max(m.volume_error, 0.0)
        items.append(item)
    return {
        "items": items,
        "accuracy": {"relative": kernel_measure.EPS, "box": kernel_measure.BOX_TOLERANCE},
    }
