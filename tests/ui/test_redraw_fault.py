"""The Redraw fault (runs 265 to 267 on the runner's Mesa; S124 on this PC's NVIDIA; rooted by fault session R1,
2026-11-01): a scene that outlives its window took its OCCT objects to the garbage collector, where OCCT's context
destructor deleted their GL objects by name in whatever GL context was current, the next window's. ``Scene.release``
now destroys them under the scene's own context."""

from __future__ import annotations

import subprocess
import sys
import weakref
from pathlib import Path

from tests.ui.sketch.conftest import settle

REPO = Path(__file__).resolve().parents[2]
SCENARIO = "tests/ui/redraw_fault_scenario.py"


def test_a_closed_window_drops_its_scenes_occt_objects_even_while_the_scene_is_still_held(window, canvas, qtbot, qapp):
    scene = canvas.scene  # held past the close, as a failed assertion's frame held it (S124)
    scene.show_origin_planes()
    settle(qtbot, canvas, 2)
    occt = {name: weakref.ref(getattr(scene, name)) for name in ("context", "view", "viewer", "driver", "display")}
    assert window.close()
    qapp.processEvents()
    assert not scene.is_attached
    alive = [name for name, ref in occt.items() if ref() is not None]
    assert alive == [], f"the closed window's scene still holds OCCT objects: {alive}"


def test_a_scene_held_past_its_windows_close_leaves_the_next_window_drawing_in_its_own_process():
    """The scenario module in a fresh process, since its failure is the process dying (exit 0xC0000005 in
    ``render_frame``), which would take the suite with it."""
    out = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", SCENARIO], cwd=REPO, capture_output=True, text=True, timeout=600)
    code = out.returncode & 0xFFFFFFFF
    assert code == 0, f"the scenario's process ended with exit {hex(code) if code > 1 else code}:\n{out.stdout[-3000:]}\n{out.stderr[-3000:]}"
    assert "1 passed" in out.stdout, out.stdout[-3000:]
