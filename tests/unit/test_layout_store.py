"""The layout file: atomic writes, validation, screen choice, fitting."""

from __future__ import annotations

import base64
import json
import os

import pytest
from PySide6.QtCore import QRect

from jjcad.ui import layout_store
from jjcad.ui.layout_store import LayoutError, ScreenInfo, choose_screen, fit_rect, read_layout, write_json


def _good(**overrides):
    data = {
        "schema_version": 1,
        "frame": [100, 50, 800, 600],
        "client": [108, 90, 784, 552],
        "maximized": False,
        "screen": {"name": r"\\.\DISPLAY1", "geometry": [0, 0, 1366, 768]},
        "dock_state": base64.b64encode(b"\x00state").decode(),
        "hidden_docks": ["browser"],
        "floating_docks": {"command_dialogs": [10, 10, 300, 400]},
    }
    data.update(overrides)
    return data


def test_write_json_replaces_the_file_atomically_and_leaves_no_temp(tmp_path):
    path = tmp_path / "layout.json"
    write_json(path, {"a": 1})
    write_json(path, {"a": 2})
    assert json.loads(path.read_text()) == {"a": 2}
    assert os.listdir(tmp_path) == ["layout.json"]  # no .tmp left behind


def test_write_json_failure_leaves_the_old_file_and_no_temp(tmp_path, monkeypatch):
    path = tmp_path / "layout.json"
    write_json(path, {"a": 1})

    def boom(*_args, **_kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(layout_store.os, "replace", boom)
    with pytest.raises(OSError):
        write_json(path, {"a": 2})
    assert json.loads(path.read_text()) == {"a": 1}
    assert os.listdir(tmp_path) == ["layout.json"]


def test_read_layout_round_trip_and_missing_file(tmp_path):
    path = tmp_path / "layout.json"
    assert read_layout(path) is None
    write_json(path, _good())
    data = read_layout(path)
    assert data["frame"] == [100, 50, 800, 600] and data["dock_state"] == b"\x00state"
    assert data["hidden_docks"] == ["browser"] and data["floating_docks"] == {"command_dialogs": [10, 10, 300, 400]}


@pytest.mark.parametrize(
    "content",
    [
        "not json{",
        "[1, 2]",
        json.dumps(_good(schema_version=99)),
        json.dumps(_good(frame=[0, 0, 0, 600])),
        json.dumps(_good(frame=[0, 0, "800", 600])),
        json.dumps(_good(maximized="yes")),
        json.dumps(_good(screen={"geometry": [0, 0, 1, 1]})),
        json.dumps(_good(dock_state="%%not base64%%")),
        json.dumps(_good(hidden_docks=[1])),
        json.dumps(_good(floating_docks=[1])),
    ],
)
def test_read_layout_rejects_bad_files(tmp_path, content):
    path = tmp_path / "layout.json"
    path.write_text(content)
    with pytest.raises(LayoutError):
        read_layout(path)


def test_choose_screen_by_name_then_centre_then_primary():
    a = ScreenInfo("A", QRect(0, 0, 1000, 700))
    b = ScreenInfo("B", QRect(1000, 0, 1000, 700))
    assert choose_screen([a, b], "B", QRect(10, 10, 100, 100)) is b  # name wins
    assert choose_screen([a, b], "GONE", QRect(1200, 10, 100, 100)) is b  # centre on B
    assert choose_screen([a, b], "GONE", QRect(5000, 5000, 100, 100)) is a  # primary
    with pytest.raises(ValueError):
        choose_screen([], "", QRect())


def test_fit_rect_shrinks_then_moves_inside():
    area = QRect(100, 50, 1000, 700)
    assert fit_rect(QRect(200, 100, 300, 200), area) == QRect(200, 100, 300, 200)  # already inside
    assert fit_rect(QRect(5000, 5000, 300, 200), area) == QRect(800, 550, 300, 200)  # off to the right and below
    assert fit_rect(QRect(-500, -500, 300, 200), area) == QRect(100, 50, 300, 200)  # off to the left and above
    assert fit_rect(QRect(0, 0, 3000, 2000), area) == area  # larger than the screen
    assert fit_rect(QRect(900, 600, 300, 200), area) == QRect(800, 550, 300, 200)  # hanging off the corner
