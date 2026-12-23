"""PP79 (S356 (11), (13)): a large text inserted into a sketch that holds one already, the window's waits; and the app's memory
after each insert and after File > New; File > Open of the text, once and over itself, with the three seconds after it (the
collector's looks), and a click on Show Points and on Show Profile. In the real window: copied to ``tests/ui/sketch/`` for the run and taken away after it
(``run_window.py``), beside no gate. E28_CHARACTERS: the characters of each text."""

import ctypes
import os
import time
from ctypes import wintypes

from jjcad.plugins.sketch import insert_svg_tools, insert_tools
from tests.ui.sketch.conftest import LEFT, settle
from tests.ui.sketch.test_insert_dxf import answer_file_dialogs
from tests.ui.sketch.test_insert_large import Ticks, large_text, previewed
from tests.ui.sketch.test_insert_svg import open_dialog
from tests.ui.sketch.test_sketch_chunk2_palette import tick

N = int(os.environ.get("E28_CHARACTERS", "600"))


class COUNTERS(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
        (n, ctypes.c_size_t) for n in ("peak_ws", "ws", "a", "b", "c", "d", "pagefile", "peak_pagefile")
    ]


def committed() -> float:
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = wintypes.HANDLE
    c = COUNTERS()
    c.cb = ctypes.sizeof(c)
    ctypes.windll.psapi.GetProcessMemoryInfo(wintypes.HANDLE(k.GetCurrentProcess()), ctypes.byref(c), c.cb)
    return c.pagefile / 1e9


def said(ticks, what):
    print(f"\nPP79 {what}: " + "; ".join(f"{k} {v * 1000:.0f} ms" for k, v in ticks.worst.items()), flush=True)


def followed(session, qtbot, canvas, ticks):
    job = insert_tools._running[id(session)][0]
    qtbot.waitUntil(lambda: job.done, timeout=1_500_000)
    ticks.enter("taken in and shown")
    qtbot.waitUntil(lambda: not insert_tools.insert_running(session), timeout=600_000)
    settle(qtbot, canvas, 5)
    return job


def test_into_a_sketch_that_holds_as_much(window, canvas, session, qtbot, monkeypatch, tmp_path):
    path, pieces = large_text(tmp_path, N)
    answer_file_dialogs(monkeypatch, path)
    session.invoke("sketch.create", {"plane": "XY"})
    for held in (0, pieces):
        ticks = Ticks()
        ticks.enter("the dialog and the read")
        dialog = open_dialog(window, canvas, qtbot, "sketch")
        qtbot.waitUntil(lambda: dialog.tool is not None and dialog.drawing is not None, timeout=300_000)
        settle(qtbot, canvas, 3)
        ticks.enter("OK")
        began = time.perf_counter()
        qtbot.mouseClick(dialog.ok, LEFT)
        ticks.enter("the job")
        job = followed(session, qtbot, canvas, ticks)
        took = time.perf_counter() - began
        ticks.enter("end")
        ticks.timer.stop()
        editor = session.active_sketch
        assert editor is not None and len(editor.sketch.entities) == held + pieces, window.statusBar().currentMessage()
        said(ticks, f"{pieces:,} curves into an open sketch of {held:,}, {took:.1f} s, the worker {job.peak / 1e9:.1f} GB, the app {committed():.1f} GB")
        dialog = job = None
    session.invoke("sketch.finish", {})
    session.invoke("file.new", {}, asked=True)


def test_the_memory_after_new(window, canvas, session, qtbot, monkeypatch, tmp_path):
    path, pieces = large_text(tmp_path, N)
    answer_file_dialogs(monkeypatch, path)
    print(f"\nPP79 {pieces:,} curves a time; the app at the start {committed():.2f} GB", flush=True)
    for turn in ("the first", "the second"):
        dialog = previewed(window, canvas, qtbot, path)
        qtbot.mouseClick(dialog.ok, LEFT)
        ticks = Ticks()
        followed(session, qtbot, canvas, ticks)
        ticks.timer.stop()
        assert len(session.document.features) and window.statusBar().currentMessage().startswith("Inserted"), window.statusBar().currentMessage()
        whole = committed()
        dialog = None
        session.invoke("file.new", {}, asked=True)
        settle(qtbot, canvas, 5)
        began = time.perf_counter()
        qtbot.waitUntil(lambda: time.perf_counter() - began > 5.0, timeout=20_000)
        print(f"PP79 {turn} insert: the app {whole:.2f} GB with it, {committed():.2f} GB five seconds after File > New", flush=True)


def test_open_and_the_boxes(window, canvas, session, qtbot, monkeypatch, tmp_path):
    path, pieces = large_text(tmp_path, N)
    for turn in ("once", "over itself"):
        ticks = Ticks()
        ticks.enter("open asked")
        began = time.perf_counter()
        insert_svg_tools.open_svg(session, str(path))
        ticks.enter("the job")
        followed(session, qtbot, canvas, ticks)
        took = time.perf_counter() - began
        ticks.enter("the three seconds after")
        end = time.perf_counter() + 3.0
        qtbot.waitUntil(lambda: time.perf_counter() > end, timeout=10_000)
        ticks.enter("end")
        ticks.timer.stop()
        assert len(session.document.features[0].params["entities"]) == pieces, window.statusBar().currentMessage()
        said(ticks, f"{pieces:,} curves opened {turn}, {took:.1f} s, the app {committed():.2f} GB")
    session.invoke("sketch.edit", {"sketch": "Sketch1"})
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"), timeout=60_000)
    settle(qtbot, canvas, 5)
    ticks = Ticks()
    for box in ("show_points", "show_profile"):
        for n in range(1, 5):
            ticks.enter(f"{box}, click {n}")
            tick(qtbot, window, canvas, box)
            settle(qtbot, canvas, 3)
    ticks.enter("a box added after them")
    session.invoke("sketch.finish", {})
    assert session.execute("solid.box", {}).ok
    settle(qtbot, canvas, 3)
    ticks.enter("end")
    ticks.timer.stop()
    said(ticks, f"the boxes on {pieces:,} curves")
    session.invoke("file.new", {}, asked=True)
