"""The golden harness itself (Phase 2 chunk 6 item T2, ``tests/ui/golden.py``), in a temporary folder so no approved
golden is touched: a view with no golden is NEW-VIEW with its candidate written alone (an earlier run's reading and
images cleared), the same view passes once its
reviewed candidate is promoted, and a changed view fails with its before, after and diff images, naming a version
change; a golden of another size fails on the size; nothing is written to the golden folder but by ``promote``; the
collection rule deselects by profile (D1); the contact sheet labels every candidate. Not golden tests themselves (no
``golden`` marker), so they run on every machine, the runner included: each picture compared comes from one window."""

from __future__ import annotations

import json

import pytest
from PySide6.QtGui import QColor, QImage

from tests.ui.golden import check_golden, deselect, tool

from .conftest import settle, start_sketch_on_xy


def test_new_view_then_promoted_then_a_changed_canvas_fails_with_before_after_and_diff(window, canvas, session, qtbot, tmp_path):
    screen, pending = tmp_path / "screen", tmp_path / "golden_pending"
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_circle((-20.0, -10.0), 8.0)
    ed.commit("Harness geometry")
    settle(qtbot, canvas, 3)
    stale = pending / "harness_selftest"  # an earlier run's reading and images (T2's third review, decision 125)
    stale.mkdir(parents=True)
    for leftover in ("reading.txt", "before.png", "diff.png"):
        (stale / leftover).write_text("from an earlier run", encoding="utf-8")
    with pytest.raises(pytest.skip.Exception, match="NEW-VIEW harness_selftest: no approved golden"):
        check_golden(canvas, qtbot, "harness_selftest", screen=screen, pending=pending)
    assert sorted(p.name for p in stale.iterdir()) == ["after.png", "info.json"], "an earlier run's files stayed beside the new candidate"
    assert not screen.exists()  # a test never writes a golden
    tool.review(pending)
    assert tool.promote(["harness_selftest"], False, pending, screen) == ["harness_selftest"]
    approved = tool.sha256(screen / "harness_selftest.png")
    result = check_golden(canvas, qtbot, "harness_selftest", screen=screen, pending=pending)
    assert result.ok and result.differing == 0, result.figures()
    profile_path = screen / "harness_selftest.json"
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    profile_path.write_text(json.dumps(dict(profile, qt="6.0.0")), encoding="utf-8")  # as if Qt was updated since
    ed.sketch.add_line((5.0, -20.0), (30.0, 15.0))  # one more entity on the canvas
    ed.commit("Harness change")
    settle(qtbot, canvas, 3)
    with pytest.raises(pytest.fail.Exception, match=r"golden harness_selftest differs: .*versions changed since its approval: qt 6\.0\.0 at approval"):
        check_golden(canvas, qtbot, "harness_selftest", screen=screen, pending=pending)
    folder = pending / "harness_selftest"
    assert {p.name for p in folder.iterdir()} == {"before.png", "after.png", "diff.png", "info.json"}
    assert sorted(p.name for p in screen.iterdir()) == ["harness_selftest.json", "harness_selftest.png"]
    assert tool.sha256(screen / "harness_selftest.png") == approved  # a failure leaves the golden as approved
    small = QImage(10, 10, QImage.Format.Format_RGB888)
    small.fill(QColor(0, 0, 0))
    small.save(str(screen / "harness_selftest.png"))
    with pytest.raises(pytest.fail.Exception, match=r"the sizes differ: the golden is 10 x 10, the canvas \d+ x \d+;.*; before, after in "):
        check_golden(canvas, qtbot, "harness_selftest", screen=screen, pending=pending)
    assert {p.name for p in folder.iterdir()} == {"before.png", "after.png", "info.json"}  # the earlier failure's diff is gone


class _Marker:
    def __init__(self, name):
        self.args = (name,)


class _Item:
    def __init__(self, name):
        self.name = name

    def get_closest_marker(self, marker):
        return _Marker(self.name) if marker == "golden" and self.name else None


class _Config:
    def __init__(self):
        self.lines, self.dropped = [], []
        reporter = type("R", (), {"write_line": lambda _self, line: self.lines.append(line)})()
        self.pluginmanager = type("P", (), {"get_plugin": lambda _self, name: reporter})()
        self.hook = type("H", (), {"pytest_deselected": lambda _self, items: self.dropped.extend(items)})()


def test_the_collection_rule_keeps_a_matching_golden_and_deselects_the_rest_with_one_line(tmp_path):
    """D1, through ``deselect`` as ``tests/ui/conftest.py`` calls it: a golden whose profile matches runs, one made on
    another renderer or pixel ratio is deselected, and so is a NEW-VIEW test on a software renderer."""
    screen = tmp_path / "screen"
    screen.mkdir()
    nvidia = {"renderer": "NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2", "screen": [1366, 768], "device_pixel_ratio": 1.0}
    (screen / "matching.json").write_text(json.dumps(nvidia), encoding="utf-8")
    (screen / "other_ratio.json").write_text(json.dumps(dict(nvidia, device_pixel_ratio=1.25)), encoding="utf-8")
    items = [_Item("matching"), _Item("other_ratio"), _Item("never_approved"), _Item("")]
    config = _Config()
    deselect(config, items, here=nvidia, screen=screen)
    assert [i.name for i in items] == ["matching", "never_approved", ""] and [i.name for i in config.dropped] == ["other_ratio"]
    assert config.lines == [
        "golden tests: 3 collected, 1 deselected: this machine's renderer 'NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2', "
        "the goldens' 'NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2' (device_pixel_ratio 1.25 there, 1.0 here)"
    ]
    items, config = [_Item("matching"), _Item("never_approved")], _Config()
    deselect(config, items, here=dict(nvidia, renderer="llvmpipe (LLVM 20.1.8, 256 bits)"), screen=screen)
    assert items == [] and len(config.dropped) == 2
    assert config.lines[0].startswith("golden tests: 2 collected, 2 deselected: this machine's renderer 'llvmpipe")


def test_the_contact_sheet_labels_every_candidate_and_shows_its_picture(qapp, tmp_path):
    """Decision 115's contact sheet, drawn with QPainter: each candidate's name in dark text above its picture."""
    root = tmp_path / "golden_pending"
    colours = {"alpha_view": QColor(200, 30, 30), "beta_view": QColor(30, 30, 200)}
    for name, colour in colours.items():
        (root / name).mkdir(parents=True)
        image = QImage(80, 60, QImage.Format.Format_RGB888)
        image.fill(colour)
        image.save(str(root / name / "after.png"))
        (root / name / "info.json").write_text(json.dumps({"state": "NEW-VIEW"}), encoding="utf-8")
    sheet = QImage(str(tool.contact_sheet(root, columns=2, scale=1.0)))
    pad, label = 10, 26
    assert (sheet.width(), sheet.height()) == (2 * (80 + pad) + pad, 60 + label + 2 * pad)
    for n, colour in enumerate(colours.values()):
        x = pad + n * (80 + pad)
        assert sheet.pixelColor(x + 40, pad + label + 30) == colour, n  # the picture under its label
        dark = sum(1 for dx in range(80) for dy in range(label) if sheet.pixelColor(x + dx, pad + dy).lightness() < 100)
        assert dark >= 20, f"no label text above candidate {n} ({dark} dark pixels)"
