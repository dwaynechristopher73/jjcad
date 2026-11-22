"""Writes ``addon_v11.jjcad``: a design saved by the schema version 11 code, before Phase 2.5 item E12 gave each saved
feature its owner add-on and version (schema 12). It holds Box1, Spacer1 (the feature type of the test add-on
``tests/data/addons/spacers``), Fillet1 on Spacer1's body (``Body2``) and Box2. The tests open it through
``migrate_v11_to_v12`` with the add-on loaded (every feature comes back and is saved with its owner) and without it
(Spacer1 opens as a placeholder naming the add-on it needs, Fillet1 waits on it, Box1 and Box2 are built, and a save
writes Spacer1 back as it was). Run from the repo root inside .venv at a commit whose ``SCHEMA_VERSION`` is 11
(``python tests/data/make_addon_v11.py``); it refuses to run at any other."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from jjcad.core import fileformat
from jjcad.core.document import Document
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry

HERE = Path(__file__).parent
OUT = HERE / "addon_v11.jjcad"
ADDON = HERE / "addons" / "spacers" / "__init__.py"


def main() -> None:
    if fileformat.SCHEMA_VERSION != 11:
        raise SystemExit(f"This script writes a schema 11 file; the code is at schema {fileformat.SCHEMA_VERSION}")
    import jjcad

    print(f"jjcad imported from {jjcad.__file__}")
    registry.clear()
    manager = PluginManager(registry)
    manager.load("jjcad.plugins.solid", "builtin")
    spec = importlib.util.spec_from_file_location("spacers_v11", ADDON)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["spacers_v11"] = module
    spec.loader.exec_module(module)
    manager.load_module(module)
    box, fillet, spacer = registry.feature_type("Box"), registry.feature_type("Fillet"), registry.feature_type("Spacer")
    document = Document()
    document.add_feature(box(document.next_feature_name("Box"), {"length": 40.0, "width": 20.0, "height": 10.0}))
    document.add_feature(spacer(document.next_feature_name("Spacer"), {"length": 30.0, "width": 30.0, "height": 5.0}))
    document.regenerate()
    spacer_body = document.features[1].body_ids[0]
    edge = next(name for name in sorted(document.bodies[spacer_body].names.ids()) if name.startswith("E:Spacer1:"))
    document.add_feature(fillet(document.next_feature_name("Fillet"), {"body": spacer_body, "edges": [edge], "radius": 1.0}))
    document.add_feature(box(document.next_feature_name("Box"), {"length": 10.0, "width": 10.0, "height": 10.0}))
    document.regenerate()
    fileformat.save(document, OUT)
    print(f"wrote {OUT}: features {[(f.name, f.type_name, f.body_ids) for f in document.features]}, the fillet's edge {edge}")
    print(f"bodies {[(body.id, body.created_by) for body in document.bodies.values()]}")


if __name__ == "__main__":
    main()
