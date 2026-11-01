"""The Redraw fault (runs 265 to 267 on the runner's Mesa; S124 on this PC's NVIDIA; rooted by fault session R1,
2026-11-01): a scene that outlives its window took its OCCT objects to the garbage collector, where OCCT's context
destructor deleted their GL objects by name in whatever GL context was current, the next window's. ``Scene.release``
now destroys them under the scene's own context, whatever a decoration's teardown does."""

from __future__ import annotations

import subprocess
import sys
import weakref
from pathlib import Path

import pytest

from jjcad.core.registry import ViewDecorationSpec
from jjcad.core.registry import registry as global_registry
from tests.ui.sketch.conftest import settle

REPO = Path(__file__).resolve().parents[2]
SCENARIO = "tests/ui/redraw_fault_scenario.py"
OCCT_HANDLES = ("context", "view", "viewer", "driver", "display")


def _occt_refs(scene) -> dict:
    return {name: weakref.ref(getattr(scene, name)) for name in OCCT_HANDLES}


def _alive(refs: dict) -> list[str]:
    return [name for name, ref in refs.items() if ref() is not None]


def test_a_closed_window_drops_its_scenes_occt_objects_even_while_the_scene_is_still_held(window, canvas, qtbot, qapp):
    scene = canvas.scene  # held past the close, as a failed assertion's frame held it (S124)
    scene.show_origin_planes()
    settle(qtbot, canvas, 2)
    occt = _occt_refs(scene)
    assert window.close()
    qapp.processEvents()
    assert not scene.is_attached
    assert _alive(occt) == [], f"the closed window's scene still holds OCCT objects: {_alive(occt)}"


class _RaisingDecoration:
    """A plugin's decoration whose teardown fails."""

    def __init__(self, session, scene) -> None:
        pass

    def teardown(self) -> None:
        raise RuntimeError("this decoration cannot tear itself down")


@pytest.fixture
def raising_decoration(manager):
    global_registry.register_view_decoration(ViewDecorationSpec("tests.raising_teardown", _RaisingDecoration, "tests", 99))


def test_a_decoration_whose_teardown_raises_still_lets_the_closed_window_drop_its_occt_objects(raising_decoration, window, canvas, qtbot, qapp, caplog):
    scene = canvas.scene
    occt = _occt_refs(scene)
    assert window.close()
    qapp.processEvents()
    assert _alive(occt) == [], f"the closed window's scene still holds OCCT objects: {_alive(occt)}"
    assert "Could not tear down view decoration tests.raising_teardown" in caplog.text


def test_the_scenarios_pass_in_their_own_process_and_leave_the_suites_temporary_folder_alone(tmp_path):
    """The scenario module in a fresh process, since its failure is the process dying (exit 0xC0000005 in
    ``render_frame``), which would take the suite with it; with its own temporary folder, since pytest empties the
    one it is given and ``pyproject.toml`` points every run at ``.pytest_tmp``, this run's."""
    kept = tmp_path / "this_runs_file.txt"
    kept.write_text("the suite's temporary folder, in use", encoding="utf-8")
    out = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--basetemp={tmp_path / 'child'}", SCENARIO],
        cwd=REPO,
        capture_output=True,
        text=True,
        timeout=180,
    )
    code = out.returncode & 0xFFFFFFFF
    assert code == 0, f"the scenarios' process ended with exit {hex(code) if code > 1 else code}:\n{out.stdout[-3000:]}\n{out.stderr[-3000:]}"
    assert "2 passed" in out.stdout, out.stdout[-3000:]
    assert kept.exists(), "the child pytest emptied this run's temporary folder"
