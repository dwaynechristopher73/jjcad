"""A large file in an Insert dialog: read by a worker and shown by its arrays (Phase 2.5 item E28).

Both Insert dialogs read a chosen file through ``FileRead``. A file the window's thread reads at once (``READ_HERE``
bytes at most, drawing fewer than ``insert_worker.WORKER_FROM`` entities) is read there, as before. Any other is read
by the job ``sketch.read`` (``core.sketch.read_job``): the dialog's message line shows the stage and how far it is, the
window answers throughout, its plane can be picked and its values typed meanwhile, and Cancel, another file or the
dialog's close stops it. The drawing the dialog then holds is a ``LargeDrawing``, whose curves are arrays ready to
draw; ``LargeDisplay`` shows them in the sketch being edited, moved by their map alone as the values change.
"""

from __future__ import annotations

import logging
import os
import shutil
import tempfile
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QTimer

from jjcad.core import collecting, jobs
from jjcad.core.sketch import read_job
from jjcad.core.sketch.imported import ImportedDrawing, ImportFileError
from jjcad.core.sketch.read_job import LargeDrawing
from jjcad.core.sketch.transform import Similarity
from jjcad.plugins.sketch.insert_worker import TIMEOUT_S, WORKER_FROM, rest

log = logging.getLogger(__name__)

READ_HERE = 250_000  # bytes: about what the window's thread reads in a tenth of a second
POLL_MS = 100
STILL_READING = "{name} is still being read: wait for it, or press Cancel"
Corners = tuple[float, float, float, float]


def read_here(read: Callable[..., ImportedDrawing], path: str) -> ImportedDrawing | None:
    """The file read on this thread, or None for one a worker is to read: past ``READ_HERE`` bytes, or drawing
    ``WORKER_FROM`` entities or more. A file refused for another reason is refused here."""
    try:
        if os.path.getsize(path) > READ_HERE:
            return None
    except OSError:
        pass  # the reader says why in words
    try:
        drawing = read(path, most=WORKER_FROM)
    except ImportFileError as exc:
        if exc.code != "import.file.too_much":
            raise
        return None  # more than this thread draws again: the worker judges it by the whole rule
    return None if drawing.size >= WORKER_FROM else drawing


def reading_words(name: str, progress: float | None, message: str) -> str:
    """The dialog's message line while its file is read: the stage and how far it is."""
    if not message or progress is None:
        return f"Reading {name}..."
    return f"Reading {name}: {message} ({progress * 100:.0f}%)"


class FileRead:
    """One dialog's file read by a worker: ``start`` it, ``stop`` it; ``loaded(path, drawing)`` or ``said(words)`` when
    it ends, ``said`` with its progress meanwhile. Its timer is the ``dialog``'s and goes with it; the window's close
    stops every job."""

    def __init__(self, dialog: QObject, session: Any, reader: str, loaded: Callable[[str, LargeDrawing], None], said: Callable[[str], None]) -> None:
        self.session, self.reader, self.loaded, self.said = session, reader, loaded, said
        self.job: jobs.Job | None = None
        self.path = ""
        self.timer = QTimer(dialog)
        self.timer.setInterval(POLL_MS)
        self.timer.timeout.connect(self.poll)

    @property
    def running(self) -> bool:
        return self.job is not None

    def still_reading(self) -> str:
        return STILL_READING.format(name=Path(self.path).name)

    def start(self, path: str) -> None:
        self.stop()
        folder = tempfile.mkdtemp(prefix="jjcad-read-")

        def tidy() -> None:
            shutil.rmtree(folder, ignore_errors=True)

        def take(job: jobs.Job, report: jobs.Report) -> LargeDrawing:
            def step(fraction: float) -> None:
                rest(job)
                report(fraction, f"showing {Path(path).name}")

            with collecting.held_off(freeze=True):
                return read_job.take(job.result or {}, folder, step)

        try:
            self.job = self.session.jobs.start(
                read_job.KIND, {"reader": self.reader, "file": path, "out_dir": folder}, timeout=TIMEOUT_S, cwd=folder, after=take, cleanup=tidy
            )
        except BaseException:
            tidy()
            raise
        self.path = path
        self.said(reading_words(Path(path).name, None, ""))
        self.timer.start()

    def stop(self) -> None:
        """The read given up, if one runs: its worker stopped, its answer never taken."""
        job, self.job = self.job, None
        self.timer.stop()
        if job is not None:
            job.cancel()
            if job.done:  # it had ended before this: a cancel does nothing to it, and it would keep the drawing
                job.take()

    def close(self) -> None:
        """The dialog has gone: the read stopped, and the dialog let go, which holds this."""
        self.stop()
        self.loaded = self.said = lambda *_a: None

    def poll(self) -> None:
        job = self.job
        if job is None:
            return
        if not job.done:
            now = job.snapshot()
            self.said(reading_words(Path(self.path).name, now.get("progress"), now["message"]))
            return
        self.job = None
        self.timer.stop()
        drawing = job.take()
        if job.error is not None or drawing is None:
            self.said(job.error.message if job.error is not None else f"{Path(self.path).name} was not read")
            return
        self.said("")
        self.loaded(self.path, drawing)


class LargeDisplay:
    """A ``LargeDrawing`` shown in the sketch being edited (``Scene.show_preview``), in the preview's colour."""

    def __init__(self, session: Any, plane: Any) -> None:
        self.session, self.plane = session, plane
        self.drawn: Any = None
        self.shows: tuple[int, tuple[str, ...]] | None = None  # the drawing and the layers on the screen

    def show(self, drawing: LargeDrawing, layers: Iterable[str] | None, sim: Similarity) -> None:
        """The drawing's ``layers`` (all when None) where ``sim`` puts them: made again only for another drawing or
        other layers, else moved by the map alone."""
        names = tuple(drawing.boxes if layers is None else layers)
        scene = self.session.view.scene
        if self.shows != (id(drawing), names):
            self.clear()
            lines = [array for name in names for array in drawing.lines.get(name, ())]
            self.drawn = scene.show_preview(lines, [(x, y, 0.0) for name in names for x, y in drawing.points.get(name, ())])
            self.shows = (id(drawing), names)
        if self.drawn is not None:
            self.drawn.place(*(self.plane.to_3d(*sim.point(p)) for p in ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0))))
            scene.redraw()

    def clear(self) -> None:
        scene = getattr(self.session.view, "scene", None)
        if self.drawn is not None and scene is not None:
            scene.remove_preview(self.drawn)
        self.drawn, self.shows = None, None


def placed_box(box: Corners | None, sim: Similarity) -> Corners | None:
    """The box of ``box``'s four corners mapped by ``sim``: what the view is fitted to."""
    if box is None:
        return None
    x0, y0, x1, y1 = box
    corners = [sim.point(p) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    xs, ys = [p[0] for p in corners], [p[1] for p in corners]
    return (min(xs), min(ys), max(xs), max(ys))
