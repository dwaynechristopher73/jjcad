"""The status bar at 1366 x 768 (Dwayne's display) with everything filled
in at once: a short message, Look At's (then the "Saved ..." message), on the
left, the selection count, the frame-rate readout and the renderer name on
the right. Nothing may overlap, clip or leave the window."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtWidgets import QLabel

from jjcad.ui.main_window import STATUS_LABEL_MARGIN, MainWindow
from jjcad.ui.app import apply_theme
from tests.ui.conftest import add_box, discard_changes, require_scene, simulated_screen

SHORT_MESSAGE = "Looking at the selected face"  # a hover wrote V:Box1:front|Box1:left|Box1:top here before F7
# the two longest status messages left after chunk 3 moved the over-constraint warning to a dialog
REFUSAL_MESSAGE = "Horizontal cannot be added: it conflicts with the Fix constraints on this line's two ends and the Vertical constraint on the other line. Delete or change one of them, then try again."
CANNOT_BE_MESSAGE = "d1 cannot be 80: The sketch cannot be solved: d2 (45 mm) conflicts with d1 (40 mm) and the Fix constraints on this line's two ends. Delete or change one of them."
ONE_LONG_SENTENCE = "Horizontal cannot be added: it conflicts with the Horizontal constraint on the first line and the Fix constraints on the first line's two ends and the second line's end and the Vertical constraint on the third line"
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
    window.statusBar().showMessage(SHORT_MESSAGE)
    canvas._refresh_fps_label()
    qapp.processEvents()

    status = window.statusBar()
    labels = [window.findChild(QLabel, name) for name in PERMANENT]
    assert all(label is not None and label.isVisible() for label in labels)
    assert labels[0].text() == "3 objects selected"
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
    assert status.currentMessage() == SHORT_MESSAGE
    assert window.frameGeometry().width() <= 1366 and window.frameGeometry().height() <= 768
    # Dwayne's chunk 3 finding 4: a message that does not fit the message area is shortened to its
    # first sentence, never clipped mid-word, with the full text as the bar's tooltip
    room = rects[0].left() - 2 * STATUS_LABEL_MARGIN
    metrics = status.fontMetrics()
    for full in (REFUSAL_MESSAGE, CANNOT_BE_MESSAGE, ONE_LONG_SENTENCE):
        assert metrics.horizontalAdvance(full) > room  # long enough to matter at 1366 px (and on the runner's narrower window)
        status.showMessage(full, 6000)
        qapp.processEvents()
        shown = status.currentMessage()
        assert metrics.horizontalAdvance(shown) <= room, (shown, room)
        assert status.toolTip() == full
        first = full.split(". ")[0] + "."
        if metrics.horizontalAdvance(first) <= room:
            assert shown == first, (shown, first)  # the first sentence fits: that is what is shown
        else:
            stem = shown.rstrip("…").rstrip()
            assert shown.endswith("…") and first.startswith(stem) and stem and first[len(stem)] == " ", (shown, first)  # cut at a word, never mid-word
    status.showMessage(SHORT_MESSAGE)
    qapp.processEvents()
    assert status.currentMessage() == SHORT_MESSAGE and status.toolTip() == ""  # a message that fits is shown whole, no tooltip

    # a real Save click: "Saved name.jjcad" appears on the left and still has room
    session.document.path = str(tmp_path / "status-check.jjcad")
    qtbot.mouseClick(window.region("app_bar").panels.button("file.save"), Qt.MouseButton.LeftButton)
    assert status.currentMessage() == "Saved status-check.jjcad"
    rects_after = [QRect(label.mapTo(window, QPoint(0, 0)), label.size()) for label in labels]
    assert rects_after == rects  # the permanent labels did not move
    message_width = status.fontMetrics().horizontalAdvance(status.currentMessage())
    assert message_width + 2 * STATUS_LABEL_MARGIN < rects[0].left(), (message_width, rects[0].left())
    window.close()
