"""Opening a STEP file from the app: the bodies show in the canvas with
pickable faces, the browser lists them, the title is the file's name, Save is
live (the model is a design since Phase 2.5 item E19: Save asks for a name),
and the window keeps responding while the worker reads the file.

The Open button's native file dialog cannot be driven by test input, so
``file.open`` is run with the path (the same command the button runs after
the dialog returns), and the dialog function is stubbed once to prove the
button reaches it with the combined filter.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import shutil

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtWidgets import QFileDialog, QLabel, QToolButton

from jjcad.plugins.shell import file_commands
from tests.ui.conftest import logical_point, move_mouse

DATA = Path(__file__).resolve().parents[1] / "data"
INCH_BOX = DATA / "inch_box.step"
INCH = 25.4


def _wait_import(session, qtbot):
    qtbot.waitUntil(lambda: not file_commands.import_running(session), timeout=60000)


def test_open_step_shows_bodies_view_only(canvas, window, session, qtbot):
    session.run("file.open", str(INCH_BOX))
    assert file_commands.import_running(session)
    _wait_import(session, qtbot)
    doc = session.document
    assert list(doc.base_bodies) == ["Body1"] and list(doc.bodies) == ["Body1"]
    assert canvas.scene.body_count() == 1
    assert window.windowTitle().startswith("inch_box.step") and "view only" not in window.windowTitle()
    app_bar = window.region("app_bar")
    assert app_bar.title.text() == "inch_box.step"
    save = app_bar.panels.button("file.save")
    assert save.isEnabled() and save.action("file.save").isEnabled() and save.action("file.save_as").isEnabled()
    assert [i.text(0) for i in window.region("browser").body_items()] == ["Body1"]
    message = window.statusBar().currentMessage()
    assert message.startswith("inch_box.step: 1 body in") and message.endswith(" s")
    # the body is 1 x 2 x 0.5 inch in mm, fitted: hover its top face and select it
    session.run("view.top")
    centre = QPoint(canvas.width() // 2, (canvas.height() - canvas.reserved_bottom) // 2)
    move_mouse(canvas, centre)
    assert canvas.hovered is not None and canvas.hovered.startswith("F:inch_box:f")
    qtbot.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=centre)
    assert session.selection == [canvas.hovered]
    # at the true size: the top face spans 25.4 x 50.8 mm
    corners = [canvas.scene.project(x, y, 0.5 * INCH) for x in (0, INCH) for y in (0, 2 * INCH)]
    xs = sorted(c[0] for c in corners)
    ys = sorted(c[1] for c in corners)
    assert (ys[-1] - ys[0]) / (xs[-1] - xs[0]) == pytest.approx(2.0, abs=0.05)
    # a new document is no longer the model's
    session.run("file.new")
    assert save.isEnabled() and not session.document.base_bodies and app_bar.title.text() == "Untitled"


def test_window_responds_while_the_worker_reads(canvas, window, session, qtbot, monkeypatch):
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "slow")
    monkeypatch.setenv("JJCAD_STEP_WORKER_SLOW_S", "4")
    session.run("file.open", str(INCH_BOX))
    assert file_commands.import_running(session)
    assert window.statusBar().currentMessage() == "Reading inch_box.step..."  # until the worker has said its first stage
    navbar = window.region("navbar")
    # real clicks and a wheel while the import runs
    qtbot.mouseClick(navbar.buttons["view.orbit"], Qt.MouseButton.LeftButton)
    assert canvas.mode == "orbit" and file_commands.import_running(session)
    qtbot.mouseClick(navbar.buttons["view.orbit"], Qt.MouseButton.LeftButton)
    assert canvas.mode is None
    before = canvas.scene.camera_direction()
    session.run("view.front")
    assert canvas.scene.camera_direction() != pytest.approx(before)
    assert file_commands.import_running(session)  # still reading, still responsive
    _wait_import(session, qtbot)
    assert session.document.base_bodies and canvas.scene.body_count() == 1


def test_bad_step_file_shows_a_message_and_keeps_the_document(canvas, window, session, qtbot, tmp_path, monkeypatch):
    from tests.ui.conftest import add_box, discard_changes

    add_box(session)
    bad = tmp_path / "bad.step"
    bad.write_text("not a step file at all\n")
    shown: list[str] = []
    monkeypatch.setattr(file_commands.QMessageBox, "warning", lambda *args: shown.append(args[2]))
    discard_changes(window)  # nothing to ask about: the changed mark cleared by hand, said to the replay check
    session.run("file.open", str(bad))
    _wait_import(session, qtbot)
    assert shown and "bad.step" in shown[0]
    assert "IFSelect" not in shown[0] and "status" not in shown[0], shown[0]  # plain English only
    assert not session.document.base_bodies and canvas.scene.body_count() == 1
    assert window.statusBar().currentMessage() == ""


def test_worker_crash_leaves_the_app_running(canvas, window, session, qtbot, monkeypatch):
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "crash")
    shown: list[str] = []
    monkeypatch.setattr(file_commands.QMessageBox, "warning", lambda *args: shown.append(args[2]))
    session.run("file.open", str(INCH_BOX))
    _wait_import(session, qtbot)
    assert shown and "reader crashed" in shown[0]
    assert window.isVisible() and canvas.scene.is_attached


def test_cancel_button_stops_a_long_read(canvas, window, session, qtbot, monkeypatch):
    """A Cancel button sits in the status bar while a file is read; a real
    click on it kills the worker, keeps the document and says so."""
    from tests.ui.conftest import add_box

    add_box(session)
    session.dirty = False
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "hang")  # a read that would never end
    shown: list[str] = []
    monkeypatch.setattr(file_commands.QMessageBox, "warning", lambda *args: shown.append(args[2]))
    session.run("file.open", str(INCH_BOX))
    read = file_commands._jobs[id(session)][0]
    button = window.findChild(QToolButton, "status_button:import_cancel")
    assert button is not None and button.isVisible() and button.text() == "Cancel"
    assert window.statusBar().currentMessage() == "Reading inch_box.step..."
    qtbot.waitUntil(lambda: read.job.process is not None, timeout=20000)
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    _wait_import(session, qtbot)
    assert read.cancelled and read.job.process.poll() is not None  # the worker is gone
    assert window.statusBar().currentMessage() == "Import of inch_box.step cancelled"
    assert window.findChild(QToolButton, "status_button:import_cancel") is None
    assert shown == []  # no error box for a cancel
    assert not session.document.base_bodies and canvas.scene.body_count() == 1  # the document is untouched
    # a normal read still works afterwards
    monkeypatch.delenv("JJCAD_STEP_WORKER_FAULT")
    session.run("file.open", str(INCH_BOX))
    _wait_import(session, qtbot)
    assert session.document.base_bodies and canvas.scene.body_count() == 1


def test_capital_step_extension_opens_like_lowercase(canvas, window, session, qtbot, tmp_path):
    """Chunk 4 carried-over item d: BOX.STEP and box.STP open the same way as .step."""
    from jjcad.ui.app import open_path

    upper = tmp_path / "BOX.STEP"
    shutil.copy(INCH_BOX, upper)
    session.run("file.open", str(upper))
    _wait_import(session, qtbot)
    assert session.document.base_bodies and canvas.scene.body_count() == 1
    assert window.windowTitle().startswith("BOX.STEP")
    stp = tmp_path / "box.STP"
    shutil.copy(INCH_BOX, stp)
    session.run("file.new")
    open_path(session, str(stp))  # the launch path: python -m jjcad box.STP
    assert session.document.base_bodies and session.document.source == str(stp)
    assert "*.STEP" in file_commands.OPEN_FILTER and "*.STP" in file_commands.OPEN_FILTER


def test_open_button_uses_the_combined_filter(window, session, qtbot, monkeypatch):
    calls: list[tuple] = []

    def fake_dialog(*args):
        calls.append(args)
        return "", ""

    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(fake_dialog))
    qtbot.mouseClick(window.region("app_bar").panels.button("file.open"), Qt.MouseButton.LeftButton)
    assert len(calls) == 1
    assert "*.step" in calls[0][3] and "*.jjcad" in calls[0][3]


# -- Phase 2.5 item E11: the read is a job; its progress shows in the status bar and the window answers meanwhile ------


def _ink(window) -> int:
    """How far right the words in the status bar's message area reach, in pixels: the last column holding a pixel
    drawn in the text's colour rather than the bar's; 0 for an empty bar. The area is the bar left of its first
    permanent widget (the Cancel button while a file is read)."""
    bar = window.statusBar()
    right = min((w.x() for w in bar.findChildren(QToolButton) + bar.findChildren(QLabel) if w.isVisible() and w.parent() is bar), default=bar.width())
    image = bar.grab(QRect(0, 0, max(1, right - 4), bar.height())).toImage()
    ground = image.pixelColor(image.width() - 1, image.height() // 2).lightness()
    columns = [x for x in range(image.width()) if any(abs(image.pixelColor(x, y).lightness() - ground) > 60 for y in range(image.height()))]
    return max(columns, default=0)


def test_the_status_bar_shows_the_read_s_stage_and_says_where_there_is_no_figure(canvas, window, session, qtbot, monkeypatch):
    """Confirm row U125: while a STEP file is read the status bar names the stage the worker is at; for a stage the
    geometry kernel gives no figure for it says so, in words on the screen (the bar's own pixels), and Cancel is beside it."""
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "hang")  # the read stands at its first stage
    window.statusBar().clearMessage()
    qtbot.waitUntil(lambda: _ink(window) == 0, timeout=1000)  # an empty bar holds no ink
    session.run("file.open", str(INCH_BOX))
    wanted = "Reading inch_box.step: reading the file (no progress figure for this stage)"
    qtbot.waitUntil(lambda: window.statusBar().currentMessage() == wanted, timeout=30000)
    # the whole sentence is drawn, not only held: its ink reaches as far as the sentence is long in the bar's font, which
    # the first words alone ("Reading inch_box.step...") do not
    whole, first = (window.statusBar().fontMetrics().horizontalAdvance(text) for text in (wanted, "Reading inch_box.step..."))
    qtbot.waitUntil(lambda: _ink(window) >= 0.9 * whole, timeout=1000)
    print(f"\nthe readout's ink reaches {_ink(window)} px; the sentence is {whole} px long, its first words {first} px")
    assert first < 0.5 * whole
    button = window.findChild(QToolButton, "status_button:import_cancel")
    assert button is not None and button.isVisible()
    assert session.execute("jobs.list", {}).unwrap()["jobs"][0]["message"] == "reading the file"  # the list and the bar agree
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    _wait_import(session, qtbot)


def test_the_bar_follows_the_worker_s_stages_to_the_bodies(canvas, window, session, qtbot, tmp_path):
    """A real read of twelve bodies: every readout the bar showed names a stage in order, a counted stage with its
    percentage, and the bodies then show."""
    from OCP.BRep import BRep_Builder
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.gp import gp_Pnt
    from OCP.TopoDS import TopoDS_Compound

    from tests.unit.test_step import write_step

    compound, builder = TopoDS_Compound(), BRep_Builder()
    builder.MakeCompound(compound)
    for i in range(12):
        builder.Add(compound, BRepPrimAPI_MakeBox(gp_Pnt(i * 30.0, 0, 0), 10.0, 10.0, 10.0).Shape())
    path = write_step(tmp_path / "boxes.step", compound)
    shown: list[str] = []
    window.statusBar().messageChanged.connect(shown.append)
    session.run("file.open", str(path))
    _wait_import(session, qtbot)
    assert canvas.scene.body_count() == 12
    reading = [text for text in shown if text.startswith("Reading boxes.step")]
    assert reading[0] == "Reading boxes.step..." and len(reading) >= 2, shown
    order = ["Reading boxes.step...", "reading the file", "translating the shapes", "checking body", "loading body"]
    places = [next(i for i, stage in enumerate(order) if stage in text) for text in reading]
    assert places == sorted(places), reading  # the stages only go forward
    for text in reading[1:]:
        counted = "checking body" in text or "loading body" in text
        assert text.endswith("%)") if counted else text.endswith("(no progress figure for this stage)"), text
    assert shown[-1].startswith("boxes.step: 12 bodies in") and shown[-1].endswith(" s")


CLICK_LIMIT_S = 1.0  # ROADMAP's pass criterion, on a GPU
CLICK_LIMIT_S_SOFTWARE = 3.0  # the hosted runner's Mesa draws each frame on the processor


def _box_part(canvas):
    """The canvas's picture clear of the ViewCube's corner and the navigation bar's strip: where the box is drawn."""
    image = canvas.grab().toImage()
    return image.copy(QRect(0, image.height() // 3, image.width() * 2 // 3, image.height() // 3 + image.height() // 6))


@pytest.mark.timing
def test_the_window_answers_a_viewcube_click_within_a_second_while_a_file_is_read(canvas, window, session, qtbot, monkeypatch):
    """ROADMAP's pass criterion: a real click on the ViewCube while the import runs turns the view, on the screen,
    within one second of the click. Two clicks are set for 0.3 s and 1.6 s after Open is run and each is timed from
    when it was due to the box being drawn turned (its own part of the canvas, clear of the cube, which a click lights
    whatever else happens): a read that held the window's thread would keep both waiting until it ended, four seconds
    on. The faster of the two is judged (decision 168), against the renderer's tier."""
    import time

    from PySide6.QtCore import QTimer
    from PySide6.QtTest import QTest

    from tests.ui.conftest import add_box, discard_changes
    from tests.ui.test_benchmark import is_software_renderer
    from tests.ui.test_viewer import find_viewcube_pixel

    add_box(session)
    discard_changes(window)
    session.run("view.iso")
    cube = canvas.scene.decoration("viewcube")
    cube.set_duration(0.0)  # no animation in tests
    canvas.repaint()
    limit = CLICK_LIMIT_S_SOFTWARE if is_software_renderer(canvas.renderer_info().get("renderer", "")) else CLICK_LIMIT_S
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "slow")
    monkeypatch.setenv("JJCAD_STEP_WORKER_SLOW_S", "6")
    clicked: list[float] = []
    state: dict = {}

    def click() -> None:
        pixel = find_viewcube_pixel(canvas)
        assert pixel is not None, "ViewCube not detected in the top-right quarter"
        state["before"], state["direction"] = _box_part(canvas), canvas.scene.camera_direction()
        clicked.append(time.perf_counter())
        QTest.mouseClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, logical_point(canvas, *pixel))

    took: list[float] = []
    begun = time.perf_counter()
    for due in (0.3, 1.6):
        QTimer.singleShot(int(due * 1000), click)
    session.run("file.open", str(INCH_BOX))
    for n, due in enumerate((0.3, 1.6), start=1):
        # the box drawn turned, on the canvas's own pixels (blanked: the body not drawn, this wait is what fails)
        qtbot.waitUntil(lambda: len(clicked) >= n and not cube.animating() and _box_part(canvas) != state["before"], timeout=int((due + limit) * 1000) + 1500)
        took.append(time.perf_counter() - begun - due)
        assert canvas.scene.camera_direction() != pytest.approx(state["direction"])
        if n == 1:
            qtbot.waitUntil(lambda: len(clicked) == 2, timeout=20000)
    print(f"\nthe ViewCube clicks were answered on screen {min(took) * 1000:.0f} ms after the faster was due (the slower {max(took) * 1000:.0f} ms; the limit {limit:g} s), the import running")
    assert min(took) < limit, f"a click set for after Open was answered {min(took):.2f} s after it was due"
    assert file_commands.import_running(session)  # and the file is still being read
    _wait_import(session, qtbot)
    assert session.document.base_bodies and canvas.scene.body_count() == 1


def test_closing_the_window_stops_a_running_read(canvas, window, session, qtbot, monkeypatch):
    """No worker is left reading for a window that has gone: the close cancels the session's jobs."""
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "hang")
    session.run("file.open", str(INCH_BOX))
    read = file_commands._jobs[id(session)][0]
    qtbot.waitUntil(lambda: read.job.process is not None and read.job.message != "", timeout=30000)
    window.close()
    assert read.done and read.cancelled and read.job.process.poll() is not None  # stopped before the close returned
    qtbot.waitUntil(lambda: not file_commands.import_running(session), timeout=5000)  # the poll let go of it, no error shown
