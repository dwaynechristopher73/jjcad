"""Writes ``box_v1.jjcad``: the Phase 0 sample part (a box with one filleted
edge driven by the parameters L, W, H and R) saved by the schema version 1
code, before chunk 3 bumped the schema to 2 for expressions and
parameters. The migration test opens it and regenerates the same box. Run
from the repo root inside .venv at a commit whose ``SCHEMA_VERSION`` is 1
(``python tests/data/make_box_v1.py``); it refuses to run at any other."""

from __future__ import annotations

from pathlib import Path

from jjcad.core import fileformat
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry
from jjcad.core.sample import sample_document

OUT = Path(__file__).with_name("box_v1.jjcad")


def main() -> None:
    if fileformat.SCHEMA_VERSION != 1:
        raise SystemExit(f"This script writes a schema 1 file; the code is at schema {fileformat.SCHEMA_VERSION}")
    registry.clear()
    manager = PluginManager(registry)
    manager.load("jjcad.plugins.solid", "builtin")
    document = sample_document(registry)
    fileformat.save(document, OUT)
    print(f"wrote {OUT}: parameters {document.parameters}, bodies {sorted(document.bodies)}")


if __name__ == "__main__":
    main()
