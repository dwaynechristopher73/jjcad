"""Writes ``params_v2.jjcad``: the Phase 0 sample part with a fifth user
parameter ``width`` added after L, W, H and R, saved by the schema version 2
code, which wrote ``history.json`` with sorted keys and so lost the
parameters' creation order (Dwayne's chunk 3 finding 5). The migration test
opens it through ``migrate_v2_to_v3`` (the order of a v2 file is the sorted
one, the best it has) and the round-trip test checks that schema 3 keeps the
order. Run from the repo root inside .venv at a commit whose
``SCHEMA_VERSION`` is 2 (``python tests/data/make_params_v2.py``); it
refuses to run at any other."""

from __future__ import annotations

from pathlib import Path

from jjcad.core import fileformat
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry
from jjcad.core.sample import sample_document

OUT = Path(__file__).with_name("params_v2.jjcad")


def main() -> None:
    if fileformat.SCHEMA_VERSION != 2:
        raise SystemExit(f"This script writes a schema 2 file; the code is at schema {fileformat.SCHEMA_VERSION}")
    registry.clear()
    manager = PluginManager(registry)
    manager.load("jjcad.plugins.solid", "builtin")
    document = sample_document(registry)
    document.parameters["width"] = 50.8
    fileformat.save(document, OUT)
    print(f"wrote {OUT}: parameters in memory {list(document.parameters)}")


if __name__ == "__main__":
    main()
