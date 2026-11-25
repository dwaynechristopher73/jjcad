"""Writes ``design_v12.jjcad``: a design saved by the schema version 12 code, before Phase 2.5 item E19 gave a design
its base bodies (schema 13: the bodies no feature makes, an opened STEP model's, saved as ``base/<id>.brep`` with their
record in the history). It holds Box1 and Fillet1 on one of Box1's edges. The test opens it through
``migrate_v12_to_v13``: both features come back, the design has no base bodies, and a save writes it at schema 13 with
an empty ``base`` record. Run from the repo root inside .venv at a commit whose ``SCHEMA_VERSION`` is 12
(``python tests/data/make_design_v12.py``); it refuses to run at any other."""

from __future__ import annotations

from pathlib import Path

from jjcad.core import fileformat
from jjcad.core.document import Document
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry

OUT = Path(__file__).with_name("design_v12.jjcad")


def main() -> None:
    if fileformat.SCHEMA_VERSION != 12:
        raise SystemExit(f"This script writes a schema 12 file; the code is at schema {fileformat.SCHEMA_VERSION}")
    import jjcad

    print(f"jjcad imported from {jjcad.__file__}")
    registry.clear()
    PluginManager(registry).load("jjcad.plugins.solid", "builtin")
    box, fillet = registry.feature_type("Box"), registry.feature_type("Fillet")
    document = Document()
    document.add_feature(box(document.next_feature_name("Box"), {"length": 40.0, "width": 20.0, "height": 10.0}))
    document.regenerate()
    body = document.features[0].body_ids[0]
    edge = next(name for name in sorted(document.bodies[body].names.ids()) if name.startswith("E:Box1:"))
    document.add_feature(fillet(document.next_feature_name("Fillet"), {"body": body, "edges": [edge], "radius": 2.0}))
    document.regenerate()
    fileformat.save(document, OUT)
    print(f"wrote {OUT}: features {[(f.name, f.type_name, f.body_ids) for f in document.features]}, the fillet's edge {edge}")


if __name__ == "__main__":
    main()
