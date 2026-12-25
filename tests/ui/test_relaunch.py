"""Quit and relaunch for real: two processes, the real launch path.

The first process (``_relaunch_app.py change``) starts the app the way
``python -m jjcad`` does, moves the Browser to the right side by dragging
its title bar, closes the Command panel with the x on its title bar,
resizes the window and quits. The second process launches again from the
same app data folder and reports what it sees: the same window geometry,
the Browser on the right, the Command panel hidden, no Qt warnings, and the
frame inside the screen.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt

from jjcad.core import fileformat
from jjcad.core.document import Document
from tests.conftest import platform_noise

SCRIPT = Path(__file__).with_name("_relaunch_app.py")
RIGHT = int(Qt.DockWidgetArea.RightDockWidgetArea.value)
BOTTOM = int(Qt.DockWidgetArea.BottomDockWidgetArea.value)


def _run(mode: str) -> dict:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), mode], env=dict(os.environ), capture_output=True, text=True, timeout=240,
        cwd=SCRIPT.parents[2],
    )
    assert proc.returncode == 0, proc.stderr
    result = json.loads(proc.stdout.strip().splitlines()[-1])
    noise = tuple(platform_noise())
    assert [w for w in result["warnings"] if not w.startswith(noise)] == [], result["warnings"]
    assert result["closed"] is True
    return result


def test_layout_survives_a_real_quit_and_relaunch(tmp_path):
    data_dir = os.environ["JJCAD_DATA_DIR"]  # the isolated app data folder of this test
    assert not (Path(data_dir) / "layout.json").exists()
    first = _run("change")
    before = first["before_quit"]
    assert before["browser_area"] == RIGHT and not before["browser_floating"] and before["command_hidden"]
    assert before["status"] == "Command hidden. Show it again from the View menu."
    layout_file = Path(first["layout_file"])
    assert layout_file.is_file() and layout_file.parent == Path(data_dir)

    second = _run("report")
    after = second["after_launch"]
    assert after["geometry"] == before["geometry"], (after, before)
    assert after["browser_area"] == RIGHT and not after["browser_floating"]
    assert abs(after["browser_width"] - before["browser_width"]) <= 2
    assert after["command_hidden"] and after["timeline_area"] == BOTTOM
    assert after["frame_inside_screen"]
    assert "could not be read" not in after["status"]


SERVED = (
    "import json, os; from jjcad.plugins.mcp import server, tools; from tests.ui._relaunch_app import made_with; "
    "print(json.dumps(made_with(server.start(tools.Options()).session)), flush=True); os._exit(0)"
)


def _the_mcp_server_makes_the_windows_session(data_dir: Path) -> None:
    """Item E8d (decision 631): the server's session is the window's, on the registry a design file is read with, with the
    person's add-ons, preferences, unit and both crash reports. A part of the launch's test below: a window test with no
    session of its own is one more a replay cannot compare, and their count only falls (decision 347)."""
    (data_dir / "preferences.json").write_text(json.dumps({"schema_version": 1, "default_design_unit": "in", "recovery_minutes": 15}), encoding="utf-8")
    shutil.copytree(SCRIPT.parents[1] / "data" / "addons" / "spacers", data_dir / "plugins" / "spacers")  # the person's own add-on
    window = _run("session")["session"]
    proc = subprocess.run([sys.executable, "-c", SERVED], env=dict(os.environ), capture_output=True, text=True, timeout=240, cwd=SCRIPT.parents[2])
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout) == window
    assert window["reads_with_its_own_registry"] and window["unit"] == "in" and window["preferences"]["recovery_minutes"] == 15
    assert window["crash_reports"] == [True, True] and "spacers" in json.dumps(window["feature_owners"])


def test_the_launchs_empty_design_starts_in_the_default_unit():
    """Chunk 6b item N26 (backlog P33; its review): the design the app launches with is a new design, so it starts in
    the unit Set as Default or Preferences wrote (``default_design_unit`` in preferences.json), and the Browser's row
    shows it on screen; with no preference it launches in millimetres."""
    data_dir = Path(os.environ["JJCAD_DATA_DIR"])
    launched = _run("units")
    plain = launched["units"]
    assert launched["offered"] is None
    assert plain["document"] == "mm" and plain["row"] == "Units: mm" and any(plain["ink"])
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "preferences.json").write_text(json.dumps({"schema_version": 1, "default_design_unit": "ft"}), encoding="utf-8")
    # and a recovery copy a crash left is offered by the launch itself (item E13; ``test_recovery.py`` opens one)
    left = data_dir / "recovery" / "20261124-120400-1-1-1.jjcad"
    fileformat.write_copy(Document(), left, {"name": "bracket.jjcad", "path": "", "at": "2026-11-24T12:04:00-05:00", "from": []})
    launched = _run("units")
    feet = launched["units"]
    assert launched["offered"] == "file.recover" and left.is_file()  # and the window's normal close leaves it
    assert feet["document"] == "ft" and feet["row"] == "Units: ft"
    assert any(feet["ink"]) and feet["ink"] != plain["ink"]  # "Units: ft" drawn where "Units: mm" was
    _the_mcp_server_makes_the_windows_session(data_dir)
