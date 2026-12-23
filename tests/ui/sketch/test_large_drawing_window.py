"""Phase 2.5 item E28 on the real window, the ways a large drawing comes in beside a new sketch's insert
(``test_insert_large.py``): the Insert dialogs' read by a worker and its preview, an insert into the sketch being edited,
File > Open.

Small files, taken for large by ``WORKER_FROM`` set to a handful, so each way is walked whole in a second or two; QTest
clicks and keys, the file selections answered by a stub, the verdicts from the canvas's pixels and the window's words."""

from __future__ import annotations

import gc
from pathlib import Path

import ezdxf
import pytest
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication, QToolButton

from jjcad.core import collecting
from jjcad.core.sketch import shown
from jjcad.core.sketch.model import SketchError
from jjcad.plugins.sketch import file_ops, insert_read, insert_tools, insert_worker, judging
from jjcad.plugins.sketch import insert_svg_tools
from jjcad.ui import theme
from tests.ui.sketch import test_insert_dxf
from tests.ui.sketch.conftest import LEFT, at, click, grab_canvas, has_colour_near, settle, start_sketch_on_xy
from tests.ui.sketch.test_insert_dxf import answer_file_dialogs, is_fixed_green, retype
from tests.ui.sketch.test_insert_svg import FLAG, is_preview_blue, open_dialog
from tests.ui.sketch.test_large_sketch_shown import coloured, spot
from tests.unit.sketch.test_import_work_counted import glyph_text


@pytest.fixture(autouse=True)
def few_are_large(monkeypatch):
    for module in (insert_worker, insert_read):
        monkeypatch.setattr(module, "WORKER_FROM", 5)
    monkeypatch.setattr(shown, "LARGE_SKETCH", 5)


@pytest.fixture(autouse=True)
def no_button_left_down(window, qtbot):
    """A double-click by QTest in the test before leaves Qt holding the button down, as no real one does, and what a job
    made waits for a held button (a drag is never cut short): run 1393's shard ran two of these tests after such a one."""
    if QApplication.mouseButtons() != Qt.MouseButton.NoButton:
        qtbot.mouseClick(window.statusBar(), LEFT)
    assert QApplication.mouseButtons() == Qt.MouseButton.NoButton


@pytest.fixture
def plate(tmp_path) -> Path:
    """Two layers: CUT's rectangle of 80 by 40 and its two middle lines, HOLES' circle to its right."""
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4
    model = doc.modelspace()
    corners = [(0, 0), (80, 0), (80, 40), (0, 40)]
    for a, b in zip(corners, corners[1:] + corners[:1], strict=True):
        model.add_line(a, b, dxfattribs={"layer": "CUT"})
    model.add_line((0, 20), (80, 20), dxfattribs={"layer": "CUT"})
    model.add_circle((110, 20), 10, dxfattribs={"layer": "HOLES"})
    path = tmp_path / "plate.dxf"
    doc.saveas(path)
    return path


def near(window, canvas, session, places, predicate) -> float:
    image, ratio = grab_canvas(window, canvas)
    return sum(has_colour_near(image, ratio, at(canvas, session, x, y), predicate, radius=2) for x, y in places) / len(places)


def worked(session, qtbot) -> None:
    """The job in the status bar followed to its end."""
    qtbot.waitUntil(lambda: not insert_tools.insert_running(session), timeout=60_000)


def cancel_button(window):
    return window.findChild(QToolButton, f"status_button:{insert_tools.CANCEL_BUTTON}")


CUT = [(x, y) for x in range(5, 80, 10) for y in (0, 20, 40)]
HOLES = [(100, 20), (120, 20), (110, 10), (110, 30)]


def test_insert_dxfs_dialog_shows_a_large_file_a_worker_read_and_follows_its_values(window, canvas, session, qtbot, monkeypatch, plate):
    """The message line says the file is read and OK waits for it; then its layers are listed, the drawing shown in
    the preview's blue, moved by X Distance, a layer unticked gone from it; OK inserts what is shown, into the sketch
    being edited, as one undo step."""
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, plate)
    dialog = test_insert_dxf.open_dialog(window, canvas, qtbot, "sketch")
    qtbot.mouseClick(dialog.file, LEFT)
    assert dialog.read.running and dialog.message.text() == "Reading plate.dxf..."
    qtbot.mouseClick(dialog.ok, LEFT)
    assert dialog.message.text() == "plate.dxf is still being read: wait for it, or press Cancel"
    qtbot.waitUntil(lambda: dialog.tool is not None, timeout=60_000)
    settle(qtbot, canvas, 3)
    assert dialog.message.text() == "" and dialog.file.text() == "plate.dxf"
    assert [dialog.layers.item(i).text() for i in range(dialog.layers.count())] == ["CUT (5)", "HOLES (1)"]
    assert near(window, canvas, session, CUT, is_preview_blue) == 1.0 == near(window, canvas, session, HOLES, is_preview_blue)
    canvas.scene.zoom(0.7)
    retype(qtbot, dialog.x, "15")
    dialog.layers.item(1).setCheckState(Qt.CheckState.Unchecked)
    settle(qtbot, canvas, 3)
    assert near(window, canvas, session, [(x + 15, y) for x, y in CUT], is_preview_blue) == 1.0, "the preview did not follow X Distance"
    assert near(window, canvas, session, [(x + 15, y) for x, y in HOLES], is_preview_blue) == 0.0, "an unticked layer is still shown"
    qtbot.mouseClick(dialog.ok, LEFT)
    assert cancel_button(window) is not None
    worked(session, qtbot)
    settle(qtbot, canvas, 3)
    editor = session.active_sketch
    assert editor is not None and len(editor.sketch.entities) == 5 and session.undo.labels()[0][-1] == "Insert DXF (Sketch1)"
    assert near(window, canvas, session, [(x + 15, y) for x, y in CUT], is_fixed_green) == 1.0, (
        "the inserted lines are not drawn fixed where the preview showed them"
    )
    assert not canvas.scene._previews, "the preview is still there"
    session.invoke("edit.undo", {})
    settle(qtbot, canvas, 2)
    assert not editor.sketch.entities
    assert near(window, canvas, session, [(x + 15, y) for x, y in CUT], is_fixed_green) == 0.0, "the undone insert is still drawn"


def test_another_file_or_the_dialogs_close_stops_a_read(window, canvas, session, qtbot, monkeypatch, plate, tmp_path):
    """A second file chosen while the first is read takes its place; Cancel during a read leaves nothing running and
    nothing in the design."""
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, plate)
    dialog = test_insert_dxf.open_dialog(window, canvas, qtbot, "sketch")
    qtbot.mouseClick(dialog.file, LEFT)
    first = dialog.read.job
    small = tmp_path / "small.dxf"
    doc = ezdxf.new("R2010")
    doc.modelspace().add_line((0, 0), (10, 0))
    doc.saveas(small)
    answer_file_dialogs(monkeypatch, small)
    qtbot.mouseClick(dialog.file, LEFT)
    assert dialog.file.text() == "small.dxf" and dialog.tool is not None and not dialog.read.running
    qtbot.waitUntil(lambda: first.done, timeout=5_000)
    settle(qtbot, canvas, 5)
    assert dialog.file.text() == "small.dxf" and dialog.drawing.size == 1, "the file given up came in after all"
    answer_file_dialogs(monkeypatch, plate)
    qtbot.mouseClick(dialog.file, LEFT)
    second = dialog.read.job
    assert second is not None
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    qtbot.waitUntil(lambda: second.done, timeout=5_000)
    assert second.state == "cancelled" and first.state == "cancelled"
    settle(qtbot, canvas, 3)
    assert not session.active_sketch.sketch.entities and not session.jobs.running()


def test_a_file_that_asks_too_much_is_refused_on_the_dialogs_line_after_its_worker_judged_it(window, canvas, session, qtbot, monkeypatch, tmp_path):
    text, _pieces = glyph_text(20)
    groups = "".join(f'<g id="g{n}"><use xlink:href="#g{n - 1}"/><use xlink:href="#g{n - 1}" x="1"/></g>' for n in range(1, 17))
    path = tmp_path / "fan_out.svg"
    head = text[: text.index("<defs>")]
    path.write_text(f'{head}<defs><path id="g0" d="M0 0 L1 1"/>{groups}</defs><use xlink:href="#g16"/></svg>', encoding="utf-8")
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, path)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    qtbot.waitUntil(lambda: not dialog.read.running and dialog.message.text() != "", timeout=60_000)
    assert (
        dialog.message.text() == "fan_out.svg was not read: its use elements would draw more than 20,000 pieces, the most JJ CAD reads that way from one file."
    )
    assert dialog.drawing is None and dialog.tool is None


def test_insert_svgs_large_preview_follows_the_arrow_the_ring_and_the_flip(window, canvas, session, qtbot, monkeypatch):
    """The flag (a rectangle of 40 by 20 and a line from its top left corner) read by the worker: centred on the sketch origin, then moved, turned and
    flipped by the dialog's values, drawn where the same values put the small one (``test_insert_svg.py``'s places)."""
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, FLAG)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    qtbot.waitUntil(lambda: dialog.tool is not None, timeout=60_000)
    settle(qtbot, canvas, 3)
    assert isinstance(dialog.drawing, insert_read.LargeDrawing)
    diagonal = [(-18, 8), (-15, 5), (-12, 2)]
    assert near(window, canvas, session, [(0, 10), (0, -10), (20, 5), *diagonal], is_preview_blue) == 1.0
    canvas.scene.zoom(0.5)
    retype(qtbot, dialog.fields["x"], "10")
    retype(qtbot, dialog.fields["angle"], "90")
    qtbot.mouseClick(dialog.h_flip, LEFT, Qt.KeyboardModifier.NoModifier, QPoint(8, dialog.h_flip.height() // 2))
    settle(qtbot, canvas, 3)
    # flipped left to right about its centre, (x, y) to (-x, y); turned a quarter clockwise, to (y, x); moved 10 right
    placed = [(y + 10, x) for x, y in [(0, 10), (0, -10), (20, 5), (-20, 5), *diagonal]]
    assert near(window, canvas, session, placed, is_preview_blue) == 1.0, "the large preview is not where its values put it"


@pytest.mark.parametrize("by", ["its worker", "the command"])
def test_a_large_insert_refused_after_ok_says_why_and_the_design_takes_edits_again(window, canvas, session, qtbot, monkeypatch, tmp_path, by):
    """The dialog has closed when the worker finds the file damaged since it was shown, or when the command that takes the
    worker's answer is refused: the status bar says which file and why, the sketch is as it was, the next edit is taken,
    and nothing the worker made is left for another insert."""
    path = tmp_path / "flag.svg"
    path.write_bytes(FLAG.read_bytes())
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, path)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    qtbot.waitUntil(lambda: dialog.tool is not None, timeout=60_000)
    if by == "its worker":
        path.write_text("no drawing", encoding="utf-8")
    qtbot.mouseClick(dialog.ok, LEFT)
    assert session.held == "flag.svg is being inserted: wait for it, or press Cancel in the status bar"
    if by == "the command":

        def refused(*_a, **_k):
            raise SketchError("the sketch has gone")

        monkeypatch.setattr(session, "invoke", refused)
    worked(session, qtbot)
    monkeypatch.undo()
    words = {"its worker": "flag.svg could not be read: it is not an SVG file, or it is damaged.", "the command": "the sketch has gone"}[by]
    assert window.statusBar().currentMessage() == f"flag.svg was not inserted: {words}"
    assert not session.active_sketch.sketch.entities and cancel_button(window) is None and not insert_worker._prepared
    assert session.execute("sketch.line", {"points": [{"at": [0, 0]}, {"at": [50, 0]}]}).ok, "the design still takes no edit"


def test_open_of_a_large_drawing_keeps_the_open_design_until_the_new_one_is_made(window, canvas, session, qtbot, monkeypatch, plate):
    """File > Open by the toolbar's button: the status bar's line and Cancel, the open design as it was meanwhile and
    after a Cancel; let finish, the new design holds the file's sketch, drawn and fitted, in the file's own unit."""
    settle(qtbot, canvas)
    before = session.document
    answer_file_dialogs(monkeypatch, plate)
    qtbot.mouseClick(window.region("app_bar").panels.button("file.open"), LEFT)
    assert insert_tools.insert_running(session) and window.statusBar().currentMessage().startswith("Opening plate.dxf")
    assert session.document is before and not session.held
    qtbot.mouseClick(cancel_button(window), LEFT)
    worked(session, qtbot)
    assert session.document is before and window.statusBar().currentMessage() == "Open of plate.dxf cancelled"
    qtbot.mouseClick(window.region("app_bar").panels.button("file.open"), LEFT)
    worked(session, qtbot)
    settle(qtbot, canvas, 3)
    document = session.document
    assert document is not before and not session.dirty and document.display_unit.value == "mm"
    (sketch,) = document.features
    assert gc.get_freeze_count() and gc.is_tracked(sketch.params["entities"]) and not collecting.keep().due, "the opened drawing is the collector's to walk, all of it at its next look"
    assert sketch.name == "Sketch1" and len(sketch.params["entities"]) == 6
    assert window.statusBar().currentMessage().startswith("Inserted 6 entities from plate.dxf.")
    assert canvas.scene.sketch_styles("Sketch1") == ["fixed"]
    image, ratio = grab_canvas(window, canvas)
    greens = sum(
        coloured(image, ratio, QPoint(x, y), theme.SKETCH_FIXED) > 0 for x in range(20, canvas.width() - 20, 12) for y in range(20, canvas.height() - 60, 12)
    )
    assert greens > 20, f"the opened drawing is not in the view ({greens})"


def test_a_large_drawing_is_inserted_one_sketch_per_layer_a_layer_of_one_circle_among_them(window, canvas, session, qtbot, monkeypatch, plate):
    """HOLES holds one circle: its sketch is made, drawn and filled beside CUT's, the two one undo step (before, the
    circle's size was read as nothing and the whole insert was refused in the kernel's words)."""
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, plate)
    dialog = test_insert_dxf.open_dialog(window, canvas, qtbot, "sketch")
    qtbot.mouseClick(dialog.file, LEFT)
    qtbot.waitUntil(lambda: dialog.tool is not None, timeout=60_000)
    test_insert_dxf.pick_mode(qtbot, dialog, "One Sketch per Layer")
    qtbot.mouseClick(dialog.ok, LEFT)
    worked(session, qtbot)
    settle(qtbot, canvas, 3)
    assert window.statusBar().currentMessage() == "Inserted 6 entities from plate.dxf."
    sketches = lambda: [f.name for f in session.document.features if f.type_name == "Sketch"]  # noqa: E731 - beside the sample's solids
    assert sketches() == ["Sketch1", "CUT", "HOLES"] and session.mode == ""

    def drawn() -> int:
        """How many of the circle's four quarters are drawn in the Fix green, the sketches finished."""
        image, ratio = grab_canvas(window, canvas)
        return sum(coloured(image, ratio, spot(canvas, x, y), theme.SKETCH_FIXED) > 0 for x, y in HOLES)

    assert drawn() == 4, "the circle is not drawn"
    assert canvas.scene.sketch_fills("HOLES") == ["plain"]
    session.invoke("edit.undo", {})
    settle(qtbot, canvas, 2)
    assert sketches() == ["Sketch1"] and drawn() == 0


@pytest.mark.parametrize("way", ["a new sketch", "one per layer", "the open sketch", "an svg on a new sketch", "an svg into the open sketch"])
def test_a_file_past_what_the_window_reads_at_once_is_its_workers_to_insert_however_little_it_draws(window, canvas, session, qtbot, monkeypatch, plate, way):
    """Its dialog's worker read it for its size on the disk, and it draws under five thousand curves: OK hands it to the
    worker too. (Before: on a new sketch the dialog raised, having no entities to place; into the open one the window's
    thread read the whole file again.)"""
    for module in (insert_worker, insert_read):
        monkeypatch.setattr(module, "WORKER_FROM", 5_000)
    monkeypatch.setattr(shown, "LARGE_SKETCH", 5_000)
    monkeypatch.setattr(insert_read, "READ_HERE", 10)

    def read_here(*_a, **_k):
        raise AssertionError("the window's thread read the file at OK")

    svg, into_open = "svg" in way, "open" in way
    if into_open or way == "one per layer":
        start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, FLAG if svg else plate)
    tab = "sketch" if session.mode == "sketch" else "solid"
    dialog = open_dialog(window, canvas, qtbot, tab) if svg else test_insert_dxf.open_dialog(window, canvas, qtbot, tab)
    if not svg:
        qtbot.mouseClick(dialog.file, LEFT)
    if tab == "solid":
        px, py = canvas.scene.origin_plane_pixel("XY")
        click(qtbot, canvas, canvas.from_device(px, py).toPoint())
    qtbot.waitUntil(lambda: dialog.tool is not None, timeout=60_000)
    if way == "one per layer":
        test_insert_dxf.pick_mode(qtbot, dialog, "One Sketch per Layer")
    with monkeypatch.context() as watched:
        for name in ("read_dxf", "read_svg"):
            watched.setattr(file_ops, name, read_here)
        qtbot.mouseClick(dialog.ok, LEFT)
        assert insert_tools.insert_running(session), dialog.message.text()
        worked(session, qtbot)
    sketches = [f for f in session.document.features if f.type_name == "Sketch"]
    assert [len(f.params["entities"]) for f in sketches] == {"one per layer": [0, 5, 1]}.get(way, [5] if svg else [6])
    assert session.undo.labels()[0][-1].startswith("Insert SVG" if svg else "Insert DXF")
    assert session.execute("edit.undo", {}).ok and sum(len(f.params["entities"]) for f in session.document.features if f.type_name == "Sketch") == 0


@pytest.mark.parametrize("what", ["the insert", "the open"])
def test_a_cancel_clicked_as_the_job_ends_is_still_a_cancel(window, canvas, session, qtbot, monkeypatch, plate, what):
    """The job done and the bar not looked at yet: the button is still there, and what it says is what happens."""
    before = session.document
    if what == "the insert":
        start_sketch_on_xy(qtbot, canvas, session)
        insert_tools.insert_in_worker(session, "sketch.insert_dxf", {"file": str(plate), "mode": "single"}, "plate.dxf")
    else:
        insert_tools.open_dxf(session, str(plate))
    job, timer = insert_tools._running[id(session)]
    timer.stop()
    assert job.wait(60) and job.state == "done"
    qtbot.mouseClick(cancel_button(window), LEFT)
    timer.start()
    worked(session, qtbot)
    assert session.document is before and not session.held
    said = window.statusBar().currentMessage()
    if what == "the insert":
        assert said == "Insert of plate.dxf cancelled: the design is as it was." and not session.active_sketch.sketch.entities
    else:
        assert said == "Open of plate.dxf cancelled"


def test_a_new_design_during_an_insert_stops_it_and_takes_edits_at_once(window, canvas, session, qtbot, monkeypatch, tmp_path):
    text, _pieces = glyph_text(1500)
    path = tmp_path / "page.svg"
    path.write_text(text, encoding="utf-8")
    insert_tools.insert_in_worker(session, "sketch.insert_svg", {"file": str(path), "plane": "XY"}, "page.svg")
    job = insert_tools._running[id(session)][0]
    session.invoke("file.new", {}, asked=True)
    qtbot.waitUntil(lambda: not insert_tools.insert_running(session), timeout=2_000)
    assert not session.held and cancel_button(window) is None
    assert window.statusBar().currentMessage() == "page.svg was not inserted: the design it was for was closed."
    assert session.execute("sketch.create", {"plane": "XY"}).ok
    qtbot.waitUntil(lambda: job.done, timeout=5_000)
    assert job.state == "cancelled"


def test_a_step_file_and_a_large_drawing_are_brought_in_one_at_a_time(window, canvas, session, qtbot, monkeypatch, plate, tmp_path):
    """Each one's end takes the open design's place or changes it: a STEP file is not opened while a drawing is inserted,
    and OK on a large drawing waits for a STEP file still being read."""
    from PySide6.QtWidgets import QMessageBox

    from jjcad.plugins.shell import file_commands
    from tests.unit.test_step import write_step

    said: list[str] = []
    monkeypatch.setattr(QMessageBox, "information", staticmethod(lambda _parent, _title, words: said.append(words)))
    step, before = write_step(tmp_path / "box.step", BRepPrimAPI_MakeBox(10.0, 10.0, 10.0).Shape()), session.document
    start_sketch_on_xy(qtbot, canvas, session)
    insert_tools.insert_in_worker(session, "sketch.insert_dxf", {"file": str(plate), "mode": "single"}, "plate.dxf")
    assert file_commands.open_step(session, str(step)) is None and said == ["Another file is still being read."]
    worked(session, qtbot)
    assert session.document is before and len(session.active_sketch.sketch.entities) == 6
    file_commands.open_step(session, str(step))
    assert insert_tools.insert_running(session)
    qtbot.waitUntil(lambda: not file_commands.import_running(session), timeout=60_000)
    assert not insert_tools.insert_running(session)


def test_an_edit_that_would_be_judged_in_a_worker_waits_for_the_insert(window, canvas, session, qtbot, plate):
    """The two hold the design by one mark: a constraint on a long outline, checked in a worker, overwrote the insert's and
    then cleared it, and the design took the edit. It is refused in the insert's own words."""
    start_sketch_on_xy(qtbot, canvas, session)
    session.execute("sketch.line", {"points": [{"at": [0, 0]}, {"at": [50, 3]}]})
    insert_tools.insert_in_worker(session, "sketch.insert_dxf", {"file": str(plate), "mode": "single"}, "plate.dxf")
    held, went = session.held, []
    assert held and judging.run_judged(session, "sketch.constraint.horizontal_vertical", {"refs": ["L1"]}, lambda: went.append(1)) is False
    assert not went and session.held == held and window.statusBar().currentMessage() == held
    worked(session, qtbot)
    assert len(session.active_sketch.sketch.entities) == 7 and not session.held


def test_a_dialog_closed_as_its_read_ends_keeps_no_drawing(window, canvas, session, qtbot, monkeypatch, plate):
    """The read done and the dialog not told yet: a cancel does nothing to a job that has ended, which kept the drawing."""
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, plate)
    dialog = test_insert_dxf.open_dialog(window, canvas, qtbot, "sketch")
    qtbot.mouseClick(dialog.file, LEFT)
    dialog.read.timer.stop()
    job = dialog.read.job
    assert job.wait(60) and job.outcome is not None
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    assert job.outcome is None and not job.params


def test_nothing_of_a_large_drawing_is_kept_once_its_design_and_its_dialog_have_gone(window, canvas, session, qtbot, monkeypatch, plate):
    """The build, its arrays and the dialog's drawing: some gigabytes at 280,000 curves. An ended job stays in the
    session's list and kept all of them, for fifty jobs."""
    import weakref

    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, plate)
    dialog = test_insert_dxf.open_dialog(window, canvas, qtbot, "sketch")
    qtbot.mouseClick(dialog.file, LEFT)
    qtbot.waitUntil(lambda: dialog.tool is not None, timeout=60_000)
    drawing = weakref.ref(dialog.drawing)
    qtbot.mouseClick(dialog.ok, LEFT)
    worked(session, qtbot)
    dialog = None
    build = weakref.ref(session.document.sketches["Sketch1"])
    session.invoke("sketch.finish", {})
    session.invoke("file.new", {}, asked=True)
    settle(qtbot, canvas, 3)
    qtbot.waitUntil(lambda: drawing() is None and build() is None, timeout=5_000)
    assert len(session.jobs.all()) == 2 and all(job.outcome is None and not job.params for job in session.jobs.all())


class Waiting:
    """An open's job that goes on until it is cancelled: the time a large file's worker takes."""

    outcome = error = None
    state, done = "running", False

    def snapshot(self) -> dict:
        return {"progress": None, "message": ""}

    def cancel(self) -> None:
        self.state, self.done = "cancelled", True

    def take(self) -> None:
        return None


@pytest.mark.parametrize("kind", ["dxf", "svg"])
def test_a_large_insert_waits_for_a_file_still_being_opened(window, canvas, session, qtbot, monkeypatch, plate, kind):
    """The status bar follows one file: while File > Open's is read, OK on a large drawing says so and keeps the dialog
    and its preview, and the open keeps its Cancel. Once the open has ended, the same OK inserts."""
    opening = Waiting()
    monkeypatch.setattr(insert_worker, "start_open", lambda *_a: opening)
    insert_tools.open_dxf(session, str(plate))
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, plate if kind == "dxf" else FLAG)
    if kind == "dxf":
        dialog = test_insert_dxf.open_dialog(window, canvas, qtbot, "sketch")
        qtbot.mouseClick(dialog.file, LEFT)
    else:
        dialog = open_dialog(window, canvas, qtbot, "sketch")
    qtbot.waitUntil(lambda: dialog.tool is not None, timeout=60_000)
    qtbot.mouseClick(dialog.ok, LEFT)
    assert insert_tools._running[id(session)][0] is opening, "the insert took the status bar from the open"
    assert dialog.message.text() == insert_tools.ANOTHER and dialog.tool is not None and not session.held
    qtbot.mouseClick(cancel_button(window), LEFT)
    worked(session, qtbot)
    assert window.statusBar().currentMessage() == "Open of plate.dxf cancelled"
    qtbot.mouseClick(dialog.ok, LEFT)
    worked(session, qtbot)
    assert len(session.active_sketch.sketch.entities) == (6 if kind == "dxf" else 5)


def test_a_design_changed_while_a_drawing_opens_is_kept_when_the_person_says_so(window, canvas, session, qtbot, monkeypatch, plate):
    """Decision 394, as for a STEP file: a change made while the file is read asks again before it is replaced."""
    asked: list[int] = []
    monkeypatch.setattr(type(window), "may_close", lambda _self: asked.append(1) and False)
    insert_tools.open_dxf(session, str(plate))
    session.invoke("solid.box", {})
    kept = session.document
    worked(session, qtbot)
    assert asked and session.document is kept and session.dirty
    assert window.statusBar().currentMessage().startswith("plate.dxf was not opened: ")
    monkeypatch.setattr(type(window), "may_close", lambda _self: True)
    insert_tools.open_dxf(session, str(plate))
    worked(session, qtbot)
    assert session.document is not kept, "with no change since it was asked for, nothing is asked again"


def test_a_refused_open_says_why_in_a_box_and_keeps_the_design(window, canvas, session, qtbot, monkeypatch, tmp_path):
    from PySide6.QtWidgets import QMessageBox

    path = tmp_path / "far.svg"
    far = " ".join(f"M0 {n} L{10**9} {n}" for n in range(6))
    path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm" viewBox="0 0 10 10"><path d="{far}"/></svg>', encoding="utf-8")
    boxes: list[tuple[str, str]] = []
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(lambda _parent, title, words: boxes.append((title, words))))
    before = session.document
    insert_svg_tools.open_svg(session, str(path))
    worked(session, qtbot)
    ((title, words),) = boxes
    assert title == "Cannot open SVG file" and words.startswith("far.svg was not opened: ") and "Insert SVG at a nearer place" in words
    assert session.document is before


def test_a_jobs_follower_belongs_to_its_window(window, canvas, session, qtbot, plate):
    """Run 1393: a test ended while a drawing opened, its window went, and the timer that followed the job, which belonged
    to nothing, put up the job's box on the window that was gone: the heap was damaged and the process died in a later
    test. The timer is the window's: it goes with it, and takes its mark that a job runs."""
    insert_tools.open_dxf(session, str(plate))
    job, timer = insert_tools._running[id(session)]
    assert timer.parent() is window, "the timer outlives its window"
    timer.deleteLater()  # as the window's end deletes what is its own
    qtbot.waitUntil(lambda: not insert_tools.insert_running(session), timeout=5_000)
    job.cancel()
    qtbot.waitUntil(lambda: job.done, timeout=5_000)
