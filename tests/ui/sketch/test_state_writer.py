"""The state writer (Phase 2 chunk 6 item T1, ``docs/specs/phase-2-chunk-6.md``): the app keeps the state dump current
in the file ``JJCAD_STATE_DUMP`` names, as the hands-on scripts read it. The first test draws a line by QTest clicks on
the real window (never the real pointer) and reads its ends in millimetres from the file; the next three drive the
writer directly: it writes nothing while nothing changes and writes once a value does, and it writes through two of the
three changes ``jjcad/core/state.py`` names that its revision key alone cannot see (an undo followed by a command of the
same label, and a file reopened at its own path after it changed on disk; the third, a push onto a full undo stack,
moves the same count and is not driven here), each caught by the writer's count of the session's events; the last
launches the app as the hands-on scripts do (``tests/ui/test_relaunch.py`` does too)."""

from __future__ import annotations

import importlib.util
import json
import math
import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QPointF

from jjcad.core.session import Session
from jjcad.ui import state_writer

from .conftest import at, draw_lines, start_sketch_on_xy

ROOT = Path(__file__).resolve().parents[3]


def _reader():
    spec = importlib.util.spec_from_file_location("state_file", ROOT / "tools" / "handson" / "state_file.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["state_file"] = module
    spec.loader.exec_module(module)
    return module


def test_a_line_drawn_by_clicks_reaches_the_file_in_millimetres(qtbot, window, canvas, session, tmp_path, monkeypatch):
    path = tmp_path / "state.json"
    monkeypatch.setenv(state_writer.ENV_VAR, str(path))
    writer = state_writer.install(window, session)
    assert writer is not None
    reader = _reader()
    qtbot.waitUntil(lambda: reader.read(path, attempts=1).get("mode") == "model", timeout=3000)
    start_sketch_on_xy(qtbot, canvas, session)
    qtbot.waitUntil(lambda: (reader.read(path, attempts=1).get("sketch") or {}).get("name") == session.active_sketch.name, timeout=3000)
    targets = [(10.0, 10.0), (40.0, 20.0)]
    pixels = [at(canvas, session, x, y) for x, y in targets]
    # a click lands on a whole pixel, so the clicked mm point is the plane point of the pixel clicked, not the target
    clicked = [canvas.plane_point_under_cursor(QPointF(p), session.active_sketch.plane) for p in pixels]
    draw_lines(qtbot, canvas, session, targets, window=window)
    a, b = at(canvas, session, 0.0, 0.0), at(canvas, session, 10.0, 0.0)
    mm_per_pixel = 10.0 / math.dist(a.toTuple(), b.toTuple())

    def one_line_at_the_clicks():
        entities = (reader.read(path, attempts=1).get("sketch") or {}).get("entities") or {}
        lines = [e for e in entities.values() if e["type"] == "line"]
        if len(lines) != 1:
            return False
        points = lines[0]["points"]
        return all(math.dist(points[role], end) <= mm_per_pixel for role, end in zip(("start", "end"), clicked))

    qtbot.waitUntil(one_line_at_the_clicks, timeout=3000)
    assert writer.writes >= 3  # the model, the sketch entered, the line


def _parameters(path) -> dict:
    return {p["name"]: p["value"] for p in _reader().read(path)["document"]["parameters"]}


def test_the_writer_writes_nothing_while_nothing_changes_and_once_when_a_value_does(qapp, session, tmp_path):
    """The quiet side (T1's decision-120 review, finding 3; decision 125): checks with no change between them write
    nothing, so a writer that ignored its key and wrote on every check fails here; one change, one write."""
    path = tmp_path / "state.json"
    writer = state_writer.StateWriter(None, session, path)
    writer._timer.stop()  # the checks below are the only ones
    assert writer.writes == 1  # the first check, at the start
    for _ in range(3):
        writer.check()
    assert writer.writes == 1, f"{writer.writes} writes with nothing changed"
    assert session.execute("parameters.set", {"name": "W", "value": 30.0}).ok
    writer.check()
    writer.check()
    assert writer.writes == 2 and _parameters(path)["W"] == 30.0


def test_an_undo_then_a_command_of_the_same_label_between_two_checks_is_written(qapp, session, tmp_path):
    """Two ``Set W`` commands with an undo between them and no check in between leave the label lists as they were;
    the writer's count of the session's history events still sees the change (review round 2, finding 2). The last
    value, 30, is one the sample document never held (its own W is 20), so a writer that wrote only once fails here
    too (review round 3, finding 1)."""
    path = tmp_path / "state.json"
    writer = state_writer.StateWriter(None, session, path)
    writer._timer.stop()  # the checks below are the only ones
    assert session.execute("parameters.set", {"name": "W", "value": 10.0}).ok
    writer.check()
    writes = writer.writes
    session.do_undo()
    assert session.execute("parameters.set", {"name": "W", "value": 30.0}).ok
    writer.check()
    assert _parameters(path)["W"] == 30.0
    assert writer.writes == writes + 1


def test_a_file_reopened_at_its_own_path_after_it_changed_on_disk_is_written(qapp, session, tmp_path):
    """A file reopened at the same path leaves every value of the revision key as it was (the path, no undo labels,
    the same counts) though its parameter changed on disk; the writer's count of the session's ``document`` events
    sees the new document (review round 3, finding 2)."""
    part = tmp_path / "part.jjcad"
    session.save(part)
    session.open(part)
    path = tmp_path / "state.json"
    writer = state_writer.StateWriter(None, session, path)
    writer._timer.stop()  # the checks below are the only ones
    assert _parameters(path)["W"] == 20.0
    other = Session(session.registry)  # another copy of the app changes the file on disk
    other.open(part)
    assert other.execute("parameters.set", {"name": "W", "value": 30.0}).ok
    other.save()
    session.open(part)
    writer.check()
    assert _parameters(path)["W"] == 30.0
    assert writer.writes == 2


def test_the_app_launched_with_the_variable_writes_the_dump(tmp_path):
    path = tmp_path / "state.json"
    env = dict(os.environ, JJCAD_STATE_DUMP=str(path), JJCAD_DATA_DIR=str(tmp_path / "data"))
    proc = subprocess.Popen([sys.executable, "-m", "jjcad"], cwd=str(ROOT), env=env)
    try:
        state = _reader().wait(path, lambda s: s.get("schema") == "jjcad.state/1", timeout=60.0, poll=0.2)
    finally:
        proc.kill()
        proc.wait(timeout=30)
    assert state["mode"] == "model" and state["app"]["api"] == "1.31.0" and state["document"]["features"] == []
    assert json.loads(path.read_text(encoding="utf-8")) == state
