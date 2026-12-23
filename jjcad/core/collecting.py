"""Python's cyclic garbage collector kept to one thread while a window is open (Phase 2.5 item E28; no Qt).

CPython starts a collection on whichever thread is running when its count of new objects comes up, and a collection
destroys what it finds on that thread. JJ CAD runs Python beside the window's thread: a drawing is read on a thread of
its own (``imported.on_its_own_thread``) and each job has a runner (``core.jobs``). A collection on one of those
destroyed the Qt objects a closed window or dialog had left in a cycle, off the thread they belong to, and the window's
next event read freed memory: an access violation in Qt's event loop, with no frame of ours on the stack (S354). Which
thread a collection falls on is a matter of counts, so the crash came and went with the size of the drawing.

So a process with a window keeps the collector itself: ``keep`` switches the automatic one off and gives a ``Keeper``,
whose ``look`` the window's timer calls (``jjcad.ui.collector``) and which collects by CPython's own rule on the window's
thread, the only one that may. A process with no window (a job's worker, the MCP server, a headless test) has no keeper
and the collector runs as CPython runs it.

``held_off`` is for a stretch that makes millions of objects that all stay (a large insert's build read back): no pass
walks them meanwhile, in either kind of process. With ``freeze`` no later pass walks them either, nor anything else
alive at its end, until ``thaw``, which a session asks for as its design goes.
"""

from __future__ import annotations

import gc
import threading
from collections.abc import Iterator
from contextlib import contextmanager

_lock = threading.Lock()
_held = 0  # how many stretches hold the collector off now, on any thread
_was_on = False  # whether the automatic collector ran before the first of them
_keeper: Keeper | None = None
_handing = 0  # how many ``handed_over`` blocks run


class Keeper:
    """The collector run by hand on the thread that made it. ``look`` does what CPython's count would have asked for
    since the last look: the oldest generation that is due, and a pass over everything only once what was added since
    the last one is more than a quarter of what that one left (the rule that keeps a large design's full passes rare)."""

    def __init__(self) -> None:
        self.thread = threading.get_ident()
        self.total = len(gc.get_objects())  # what the last pass over everything left
        self.grown = 0  # about what has been added to it since
        self.due = False  # a pass over everything asked for (``thaw``)

    def look(self) -> int | None:
        """Collect what is due; the generation collected, or None when nothing was."""
        assert threading.get_ident() == self.thread, "the collector is looked after on the window's thread only"
        if _held:
            return None
        if gc.isenabled():
            gc.disable()  # something switched it on again (a library's own pause and resume): it stays this thread's
        counts, limits = gc.get_count(), gc.get_threshold()
        if not self.due and (not limits[0] or counts[0] <= limits[0]):
            return None
        if self.due or limits[2] and counts[2] > limits[2] and self.grown > self.total // 4:
            generation = 2
        else:
            generation = 1 if limits[1] and counts[1] > limits[1] else 0
        found = gc.collect(generation)
        self.grown += max(0, counts[0] - found)
        if generation == 2:
            self.total, self.grown, self.due = len(gc.get_objects()), 0, False
        return generation


def keep() -> Keeper:
    """The automatic collector off from now on, and the keeper that collects in its place on this thread; the same
    keeper however often it is asked for."""
    global _keeper
    with _lock:
        if _keeper is None:
            _keeper = Keeper()
        gc.disable()
        return _keeper


@contextmanager
def handed_over() -> Iterator[None]:
    """A design a job has just built and frozen becomes the open one inside the block, and no ``thaw`` there gives it back: a
    pass over all of it stood the window's thread seconds as it was opened. What the design before it left in a cycle waits for
    the next design's coming."""
    global _handing
    with _lock:
        _handing += 1
    try:
        yield
    finally:
        with _lock:
            _handing -= 1


def thaw() -> None:
    """What ``held_off(freeze=True)`` put out of every pass's reach given back, and the keeper's next look a pass over
    everything: a design has gone, and what it left in a cycle, a closed dialog's among it, goes with it."""
    if _handing:
        return
    with _lock:
        gc.unfreeze()
        if _keeper is not None:
            _keeper.due = True


@contextmanager
def held_off(freeze: bool = False) -> Iterator[None]:
    """No collection while the block runs, whichever thread runs it and however many such blocks overlap. ``freeze``:
    what exists at its end lives on, so no later pass walks it (``gc.freeze``); nothing is where the block raised (a cancel)."""
    global _held, _was_on
    with _lock:
        if not _held:
            _was_on = gc.isenabled()
        _held += 1
        gc.disable()
    done = False
    try:
        yield
        done = True
    finally:
        with _lock:
            _held -= 1
            if freeze and done:
                gc.freeze()
            if not _held and _was_on and _keeper is None:
                gc.enable()
