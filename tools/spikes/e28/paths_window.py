"""PP77: the open sketch's insert and File > Open of a large drawing, their waits."""

import os
import time
from jjcad.plugins.sketch import insert_svg_tools, insert_tools
from tests.ui.sketch.conftest import LEFT, settle
from tests.ui.sketch.test_insert_dxf import answer_file_dialogs
from tests.ui.sketch.test_insert_svg import open_dialog
from tests.ui.sketch.test_insert_large import Ticks
from tests.unit.sketch.test_import_work_counted import glyph_text

N = int(os.environ.get("E28_CHARACTERS", "600"))


def text_file(tmp_path):
    text, pieces = glyph_text(N)
    path = tmp_path / "page.svg"
    path.write_text(text, encoding="utf-8")
    return path, pieces


def said(ticks, what):
    print(f"\nPP77 {what}: " + "; ".join(f"{k} {v * 1000:.0f} ms" for k, v in ticks.worst.items()))


def test_into_the_open_sketch(window, canvas, session, qtbot, monkeypatch, tmp_path):
    path, pieces = text_file(tmp_path)
    answer_file_dialogs(monkeypatch, path)
    session.invoke("sketch.create", {"plane": "XY"})
    session.invoke("sketch.line", {"points": [{"at": [0, -100]}, {"at": [50, -100]}]})
    ticks = Ticks()
    ticks.enter("the dialog and the read")
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    qtbot.waitUntil(lambda: dialog.tool is not None and dialog.drawing is not None, timeout=120_000)
    settle(qtbot, canvas, 3)
    ticks.enter("OK")
    t = time.perf_counter()
    qtbot.mouseClick(dialog.ok, LEFT)
    ticks.enter("the job")
    job = insert_tools._running[id(session)][0]
    qtbot.waitUntil(lambda: job.done, timeout=600_000)
    ticks.enter("taken in and shown")
    from move_prof import sampled

    with sampled("taken in"):
        qtbot.waitUntil(lambda: not insert_tools.insert_running(session), timeout=600_000)
    ticks.enter("settling")
    settle(qtbot, canvas, 3)
    took = time.perf_counter() - t
    ed = session.active_sketch
    assert ed is not None and len(ed.sketch.entities) == pieces + 1 and session.undo.labels()[0][-1].startswith("Insert SVG"), (
        session.undo.labels(),
        window.statusBar().currentMessage(),
    )
    ticks.enter("a mouse move over it")
    from tests.ui.sketch.conftest import move_to
    from PySide6.QtCore import QPoint
    from move_prof import sampled

    with sampled("three moves"):
        for k in range(3):
            move_to(canvas, QPoint(canvas.width() // 2 + 10 * k, canvas.height() // 2))
            settle(qtbot, canvas, 1)
    ticks.enter("undone")
    session.undo_last() if hasattr(session, "undo_last") else session.invoke("edit.undo", {})
    settle(qtbot, canvas, 1)
    assert len(session.active_sketch.sketch.entities) == 1
    ticks.enter("done again")
    session.invoke("edit.redo", {})
    settle(qtbot, canvas, 1)
    assert len(session.active_sketch.sketch.entities) == pieces + 1
    ticks.enter("finished")
    session.invoke("sketch.finish", {})
    settle(qtbot, canvas, 2)
    ticks.enter("edited again")
    session.invoke("sketch.edit", {"sketch": "Sketch1"})
    settle(qtbot, canvas, 2)
    ticks.enter("end")
    said(ticks, f"into the open sketch, {pieces:,} curves, {took:.1f} s")
    from peaks import own

    print(f"PP77 the app now {own()[0]:.1f} GB, peak {own()[1]:.1f} GB; worker peaks {[(j.kind, round(j.peak / 1e9, 1)) for j in session.jobs.all()]}")
    session.invoke("sketch.finish", {})
    session.invoke("file.new", {}, asked=True)


def test_file_open(window, canvas, session, qtbot, monkeypatch, tmp_path):
    path, pieces = text_file(tmp_path)
    ticks = Ticks()
    ticks.enter("open asked")
    t = time.perf_counter()
    insert_svg_tools.open_svg(session, str(path))
    ticks.enter("the job")
    job = insert_tools._running[id(session)][0]
    qtbot.waitUntil(lambda: job.done, timeout=600_000)
    ticks.enter("taken in and shown")
    qtbot.waitUntil(lambda: not insert_tools.insert_running(session), timeout=600_000)
    ticks.enter("settling")
    settle(qtbot, canvas, 3)
    ticks.enter("end")
    (sketch,) = session.document.features
    assert len(sketch.params["entities"]) == pieces, window.statusBar().currentMessage()
    said(ticks, f"opened, {pieces:,} curves, {time.perf_counter() - t:.1f} s")
    from peaks import own

    print(f"PP77 the app now {own()[0]:.1f} GB, peak {own()[1]:.1f} GB; worker peaks {[(j.kind, round(j.peak / 1e9, 1)) for j in session.jobs.all()]}")
    session.invoke("file.new", {}, asked=True)
