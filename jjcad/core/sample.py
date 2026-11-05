"""The sample part: the Phase 0 box with one filleted edge.

Opened by ``python -m jjcad --sample`` so the viewer has geometry to show
before file import exists. Built through the registry's feature types, so
``core`` does not import any plugin.
"""

from __future__ import annotations

from jjcad.core.document import Document
from jjcad.core.registry import Registry

SAMPLE_EDGE = "E:Box1:front|Box1:top"


def sample_document(registry: Registry) -> Document:
    box_cls = registry.feature_type("Box")
    fillet_cls = registry.feature_type("Fillet")
    doc = Document()
    doc.parameters.update({name: {"expr": str(value), "value": float(value)} for name, value in (("L", 40), ("W", 20), ("H", 10), ("R", 2))})
    doc.add_feature(box_cls("Box1", {"length": "L", "width": "W", "height": "H"}))
    doc.add_feature(fillet_cls("Fillet1", {"body": "Body1", "edges": [SAMPLE_EDGE], "radius": "R"}))
    doc.regenerate()
    return doc
