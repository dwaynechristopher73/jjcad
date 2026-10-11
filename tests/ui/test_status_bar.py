"""The status bar at 1366 x 768 (Dwayne's display) with everything filled
in at once: the hovered element ID (then the "Saved ..." message) on the
left, the selection count, the frame-rate readout and the renderer name on
the right. Nothing may overlap, clip or leave the window."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtWidgets import QLabel

from jjcad.ui.main_window import STATUS_LABEL_MARGIN, MainWindow
from jjcad.ui.app import apply_theme
from tests.ui.conftest import add_box, discard_changes, require_scene, simulated_screen

LONG_HOVER_ID = "V:Box1:front|Box1:left|Box1:top"
PERMANENT = ("status:selection", "status:fps", "status:renderer")


def test_status_bar_labels_fit_without_overlap_at_1366_by_768(qtbot, qapp, session, tmp_path):
    apply_theme(qapp)
    window = MainWindow(session, available_geometry=simulated_screen(1366, 768))
    qtbot.addWidget(window, before_close_func=discard_changes)
    window.show()
    qtbot.waitExposed(window)
    qapp.processEvents()
    canvas = require_scene(window)
    qtbot.waitUntil(lambda: canvas.scene.size() != (0, 0))
    add_box(session)
    session.run("view.iso")
    session.run("view.benchmark")  # frame-rate label on, 1,002,528 tris
    session.set_selection(["F:Box1:top", "F:Box1:front", "E:Box1:front|Box1:top"])
    window.statusBar().showMessage(LONG_HOVER_ID)
    canvas._refresh_fps_label()
    qapp.processEvents()

    status = window.statusBar()
    labels = [window.findChild(QLabel, name) for name in PERMANENT]
    assert all(label is not None and label.isVisible() for label in labels)
    assert labels[0].text() == "2 faces, 1 edge selected"
    assert labels[1].text().startswith("1,002,5") and " tris " in labels[1].text() and labels[1].text().endswith("fps")  # mesh plus the box
    assert labels[2].text() == canvas.renderer_info()["renderer"]

    rects = [QRect(label.mapTo(window, QPoint(0, 0)), label.size()) for label in labels]
    status_rect = QRect(status.mapTo(window, QPoint(0, 0)), status.size())
    for label, rect in zip(labels, rects, strict=True):
        assert status_rect.contains(rect), (label.objectName(), rect, status_rect)
        # text fits inside the label's content area: no clipping
        needed = label.fontMetrics().horizontalAdvance(label.text())
        assert needed <= label.contentsRect().width(), (label.objectName(), needed, label.contentsRect().width())
    for i, a in enumerate(rects):
        for b in rects[i + 1 :]:
            assert not a.intersects(b), (a, b)
    assert rects[0].right() < rects[1].left() < rects[1].right() < rects[2].left()
    assert rects[2].right() <= window.width()
    # the message on the left has room before the first permanent label
    message_width = status.fontMetrics().horizontalAdvance(status.currentMessage())
    assert message_width + 2 * STATUS_LABEL_MARGIN < rects[0].left(), (message_width, rects[0].left())
    assert status.currentMessage() == LONG_HOVER_ID
    assert window.frameGeometry().width() <= 1366 and window.frameGeometry().height() <= 768

    # a real Save click: "Saved name.jjcad" appears on the left and still has room
    session.document.path = str(tmp_path / "status-check.jjcad")
    qtbot.mouseClick(window.region("app_bar").panels.button("file.save"), Qt.MouseButton.LeftButton)
    assert status.currentMessage() == "Saved status-check.jjcad"
    rects_after = [QRect(label.mapTo(window, QPoint(0, 0)), label.size()) for label in labels]
    assert rects_after == rects  # the permanent labels did not move
    message_width = status.fontMetrics().horizontalAdvance(status.currentMessage())
    assert message_width + 2 * STATUS_LABEL_MARGIN < rects[0].left(), (message_width, rects[0].left())
    window.close()
