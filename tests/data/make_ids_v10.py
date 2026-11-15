"""Writes ``ids_v10.jjcad``: a design saved by the schema version 10 code, before the ids of Phase 2.5 item E2. It
holds Box1 suppressed, Box2 and Box4 (Box3 was deleted before the save), Fillet1 on Box2's body, which that code called
``Body1`` because it numbered the bodies again at every regeneration, and Sketch1 with the lines L1 and L3 (L2 was
deleted) and the dimension d1. Schema 11 saves each feature's body ids, the design's counters and each sketch's
high-water marks; the migration test opens this file through ``migrate_v10_to_v11`` and checks that every id reads as
it did and that no deleted name or id comes back. Run from the repo root inside .venv at a commit whose
``SCHEMA_VERSION`` is 10 (``python tests/data/make_ids_v10.py``); it refuses to run at any other."""

from __future__ import annotations

from pathlib import Path

from jjcad.core import fileformat
from jjcad.core.document import Document
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry
from jjcad.core.sketch.model import Sketch
from jjcad.plugins.sketch.feature import SketchFeature

OUT = Path(__file__).with_name("ids_v10.jjcad")


def build_sketch() -> Sketch:
    sketch = Sketch()
    first = sketch.add_line((0.0, 0.0), (40.0, 0.0))
    second = sketch.add_line((40.0, 0.0), (40.0, 20.0))
    third = sketch.add_line((0.0, 10.0), (25.0, 10.0))
    sketch.remove_entity(second.id)  # L2 is gone: the next line of this sketch is L4, never L2
    sketch.add_dimension("distance", [f"{first.id}.start", f"{first.id}.end"], 40.0, dimension_id="d1")
    assert sorted(sketch.entities) == [first.id, third.id] == ["L1", "L3"], sorted(sketch.entities)
    return sketch


def main() -> None:
    if fileformat.SCHEMA_VERSION != 10:
        raise SystemExit(f"This script writes a schema 10 file; the code is at schema {fileformat.SCHEMA_VERSION}")
    import jjcad

    print(f"jjcad imported from {jjcad.__file__}")
    registry.clear()
    manager = PluginManager(registry)
    manager.load("jjcad.plugins.solid", "builtin")
    manager.load("jjcad.plugins.sketch", "builtin")
    box, fillet = registry.feature_type("Box"), registry.feature_type("Fillet")
    document = Document()
    for _ in range(4):
        document.add_feature(box(document.next_feature_name("Box"), {"length": 40.0, "width": 20.0, "height": 10.0}))
    document.remove_feature(document.features[2])  # Box3 is gone: the next box is Box5, never Box3
    document.features[0].suppressed = True  # Box1 makes no body, so this code numbers Box2's body Body1
    document.add_feature(fillet(document.next_feature_name("Fillet"), {"body": "Body1", "edges": ["E:Box2:front|Box2:top"], "radius": 2.0}))
    document.add_feature(SketchFeature(document.next_feature_name("Sketch"), build_sketch().to_params()))
    document.note_dimension_ids()
    document.regenerate()
    fileformat.save(document, OUT)
    print(f"wrote {OUT}: features {[(f.name, f.suppressed) for f in document.features]}")
    print(f"bodies {[(body.id, body.created_by) for body in document.bodies.values()]}")


if __name__ == "__main__":
    main()
