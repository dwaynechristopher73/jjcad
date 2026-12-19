"""E28 (session PP76): what a design pays once a large insert is in it. A headless Insert SVG of the glyph-by-glyph
text through the typed command, then a second regeneration of the design, an undo and a redo, each timed.
``python regen.py <characters>``."""

from __future__ import annotations

import gc
import importlib.util
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("JJCAD_DATA_DIR", tempfile.mkdtemp(prefix="jjcad-regen-"))  # its record of commands, never the user's
ROOT = Path("C:/Users/dwayn/Documents/jjcad")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests/unit/sketch"))
spec = importlib.util.spec_from_file_location("counted", ROOT / "tests/unit/sketch/test_import_work_counted.py")
assert spec and spec.loader
counted = importlib.util.module_from_spec(spec)
sys.modules["counted"] = counted
spec.loader.exec_module(counted)

from jjcad.core.sketch import imported, svg  # noqa: E402

for module in (imported, svg):
    for name in ("EXPANDED_MOST", "REACHED_MOST", "FOLLOWED_MOST"):
        if hasattr(module, name):
            setattr(module, name, 10**9)

from jjcad.core.plugins import PluginManager  # noqa: E402
from jjcad.core.registry import registry  # noqa: E402
from jjcad.core.session import Session  # noqa: E402

characters = int(sys.argv[1])
text, pieces = counted.glyph_text(characters)
path = Path(tempfile.mkdtemp()) / "page.svg"
path.write_text(text, encoding="utf-8")
print(f"{characters:,} characters, {pieces:,} pieces", flush=True)
manager = PluginManager(registry)
manager.discover_builtin()
session = Session(registry)


def stage(name, work):
    t = time.perf_counter()
    out = work()
    print(f"  {name:36s} {time.perf_counter() - t:9.3f} s", flush=True)
    return out


result = stage("sketch.insert_svg (all of it)", lambda: session.execute("sketch.insert_svg", {"file": str(path), "plane": "XY"}))
print("   ", result.ok, result.error)
stage("document.regenerate again", session.document.regenerate)
stage("document.regenerate a third time", session.document.regenerate)
stage("undo", lambda: session.execute("edit.undo", {}))
stage("redo", lambda: session.execute("edit.redo", {}))
gc.collect()
