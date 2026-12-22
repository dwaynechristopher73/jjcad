"""The window's new constraint, new dimension and Toggle Driving on a sketch piece too large to count at each change
(Phase 2.5 item E14, decision 481; queue row Q28).

Past ``COUNT_LIMIT`` a change leaves the piece's freedoms uncounted, so the add is judged by that piece's own count
(``core.sketch.judgement``), which costs about 16 s to solve and 32 s to count at 2,000 segments. The window makes it in
a worker: the collector (the constraint tool's pick, the Dimension tool's placement, Toggle Driving's right-click entry)
hands its command and values to ``run_judged``, which looks first (``SketchEditor.probe``: the command's own execute on a
copy of the working copy, stopped where it would be judged). Below the bound the collector's own run goes at once, as
before. Past it a ``sketch.judge`` job counts the piece in a worker (the Job class, item E11; architecture rule 12)
while the status bar says what is checked, with its progress and Cancel beside it; the view still moves and redraws,
and the design takes no other edit (``Session.held``: every other edit and Undo or Redo is refused in one sentence).
When the answer comes, the collector's own run goes with it (``SketchEditor.judged``): the constraint or dimension is
kept, made driven or refused by the same rule and in the same sentence as below the bound; a constraint's piece is taken
as the worker solved it, and a dimension (or one made driving) holds at its measured value where the piece stands, so
nothing of the piece is solved on the window's thread. Cancel leaves the sketch as it was before the
add, and the bar says so in one sentence.

A dimension's new value goes the same way (item E14b, decision 524 (c)): typed in its value box, it is judged by its
piece's own solve, sides kept, in the worker, with the pieces of the dimensions that follow it; the answer sets the
value, the pieces taken as solved, or refuses it in the words used below the bound. The value box over a shown dimension
outside its sketch (reference 10.2) sets it on a finished sketch: ``run_judged`` then makes the sketch's editor for
this one edit and lends it to the command (``Session.sketch_on_loan``), so the look and the answer are that editor's,
and leaves it when the edit ends. A ``Name=value`` parameter made for the edit is taken back when the check ends
without setting the value (``undone``).

What Fusion shows while it judges a new constraint on a very large sketch is not settled by an Autodesk source
(Confirm row U143), so the wait's words, progress and Cancel are a departure on U143 until it is settled (decision 481).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from jjcad.core.sketch.judgement import Trial

log = logging.getLogger(__name__)
CANCEL = "Cancel"
POLL_MS = 100


def checking_words(trial: Trial, progress: float | None) -> str:
    """The status bar's sentence while ``trial`` is checked in a worker, with the job's progress where it gives one."""
    lead = f"{trial.what}: checking it" if trial.kind == "driving" else f"Checking {trial.what}"
    done = f" ({round(progress * 100)}% done)" if isinstance(progress, (int, float)) else ""
    return f"{lead} against a piece of {trial.curves:,} curves{done}"


def held_words(trial: Trial) -> str:
    """The sentence every other edit is refused in while ``trial`` is checked (``Session.held``)."""
    return f"Wait for the check of {trial.what} to finish, or Cancel it: the sketch takes no other edit while it runs."


def cancelled_words(trial: Trial) -> str:
    return f"{trial.undone}: its check was cancelled, so the sketch is as it was."


def finished_sketch(session: Any, params: dict[str, Any]) -> Any:
    """The finished sketch's feature an edit names (``params["sketch"]``) while no sketch is open, or None."""
    from jjcad.plugins.sketch.feature import SketchFeature

    name = params.get("sketch")
    if not isinstance(name, str) or session.active_sketch is not None:
        return None
    return next((f for f in session.document.features if f.name == name and isinstance(f, SketchFeature)), None)


def run_judged(session: Any, command_id: str, params: dict[str, Any], go: Callable[[], None], undone: Callable[[], None] | None = None) -> bool:
    """A collector's add on its way to ``command_id`` with ``params``; ``go`` is the collector's own run of it (its invoke
    and what it does with the answer). True when ``go`` ran now: judged at once, below the bound, or with no window.
    False when it waits on a check in a worker (``go`` runs with its answer once it comes), or a check already runs, when
    the add is refused in the held sentence. ``undone`` runs when a check ends without ``go`` (cancelled, not finished,
    the sketch left) while the design is still the one it was asked on: the collector takes back what it made for the
    add (a ``Name=value`` parameter). An edit that names a finished sketch with none open is looked at and run on an
    editor made for it here and lent to the command (``Session.sketch_on_loan``)."""
    from jjcad.core.execute import ExecuteContext, with_defaults
    from jjcad.core.schema import empty
    from jjcad.core.sketch.editor import SketchEditor
    from jjcad.plugins.sketch.controller import _status, controller

    editor = session.active_sketch
    feature = finished_sketch(session, params) if editor is None else None
    if (editor is None and feature is None) or session.ui is None or session.view is None:
        go()
        return True
    ctl = controller(session)
    if ctl.judging is not None or session.held:  # another check, or a large drawing being inserted (item E28), whose hold it is
        _status(session, session.held)
        return False
    spec = session.registry.command(command_id)
    values = with_defaults(dict(params), spec.params if spec.params is not None else empty())
    lent = editor is None
    if lent:
        editor = session.sketch_on_loan = SketchEditor(session, feature)
    else:
        # a drag held while the add starts is dropped first, as the add's own execute drops it
        # (``_working_copy_way_back``), and a dimension's text being dragged goes back: the look then leaves the working
        # copy as the run will find it, and the add commits no motion its line in the record does not hold
        editor.cancel_drag()
        drop_text = getattr(getattr(session.view, "interaction", None), "drop_text_drag", None)
        if callable(drop_text):
            drop_text()
    try:
        trial = editor.probe(lambda: spec.execute(ExecuteContext(session, "user", False), values))
    finally:
        session.sketch_on_loan = None
    if trial is None:
        if not lent:
            go()
            return True
        session.sketch_on_loan = editor  # judged at once: the run is made on the editor the look was, not on a third
        try:
            go()
        finally:
            session.sketch_on_loan = None
            editor.leave()
        return True
    check = Check(session, ctl, editor, trial, go, lent=lent, undone=undone)
    try:
        check.start()
    except Exception:  # noqa: BLE001 - the job could not start: nothing is checked, so nothing may stay held
        # said in one plain sentence, the cause logged with its traceback, a job that did start told to stop, and what
        # was made for the add taken back; before, the failure escaped the click and the window waited on a check that
        # did not exist (the reviewer's round 2, note 4; Mr. Hamilton's row 4)
        log.exception("The check of %s could not start", trial.what)
        if check.job is not None:
            check.job.cancel()
        if check.timer is not None:
            check.timer.stop()
        session.held = ""
        check.not_done(f"{trial.undone}: its check could not start, so the sketch is as it was. Try it again.")
        return False
    ctl.judging = check
    return False


class Check:
    """One trial counted in a worker for the window: the job, the status bar's words and Cancel, the hold on other edits,
    and the collector's run once the answer comes."""

    def __init__(self, session: Any, ctl: Any, editor: Any, trial: Trial, go: Callable[[], None], lent: bool = False,
                 undone: Callable[[], None] | None = None) -> None:
        self.session = session
        self.ctl = ctl
        self.editor = editor
        self.trial = trial
        self.go = go
        self.lent = lent  # the editor was made for this edit of a finished sketch (``run_judged``): left when it ends
        self.undone = undone  # what the collector takes back when the check ends without its run
        self.document = session.document
        self.job: Any = None
        self.timer: Any = None
        self.said = ""  # the checking words last said, so a progress figure replaces them and nothing else
        self.cancelled = False  # Cancel clicked

    def start(self) -> None:
        from PySide6.QtCore import QTimer

        self.job = self.session.jobs.start("sketch.judge", self.trial.params)
        self.session.held = held_words(self.trial)
        self.show(force=True)
        self.timer = QTimer()
        self.timer.setInterval(POLL_MS)
        self.timer.timeout.connect(self.poll)
        self.timer.start()

    def _bar(self) -> Any:
        bar = getattr(self.session.ui, "statusBar", None)
        try:
            return bar() if callable(bar) else None
        except RuntimeError:  # the window has gone
            return None

    def show(self, force: bool = False) -> None:
        """The checking words in the bar, with Cancel beside them: said again once the bar is cleared (a command started)
        or when the progress moves on, never over another's words (an edit's refusal), beside which Cancel is offered."""
        from jjcad.plugins.sketch.controller import _status

        bar = self._bar()
        if bar is None:
            return
        words = checking_words(self.trial, getattr(self.job, "progress", None))
        said = bar.said() if callable(getattr(bar, "said", None)) else ""
        if force or not said or (said == self.said and said != words):
            _status(self.session, words)
            self.said = words
        if callable(getattr(bar, "offered", None)) and bar.offered() != CANCEL:
            bar.offer(CANCEL, self.cancel)

    def cancel(self) -> None:
        """Cancel, clicked: the job is told to stop; its end, a moment later, says so and leaves the sketch as it was. A
        click that comes as the answer does is still a cancel: nothing is added."""
        self.cancelled = True
        if self.job is not None:
            self.job.cancel()

    def left(self) -> bool:
        """Whether the sketch the check was asked on is no longer the one to edit: the open sketch closed or another
        opened; for a finished sketch's edit, its design replaced, the sketch gone from it, or a sketch opened."""
        if not self.lent:
            return self.session.active_sketch is not self.editor
        document = self.session.document
        return document is not self.document or self.session.active_sketch is not None or not any(f is self.editor.feature for f in document.features)

    def not_done(self, words: str) -> None:
        """The check ended without the collector's run: what it made for the add is taken back while the design is the
        one it was asked on (before the words, which an undo would clear), a lent editor is left, and the bar says why."""
        from jjcad.plugins.sketch.controller import _status

        try:
            if self.undone is not None and self.session.document is self.document:
                self.undone()
        finally:  # whatever the take-back does, the lent editor is left and the bar says why nothing changed
            if self.lent:
                self.editor.leave()
            _status(self.session, words)

    def poll(self) -> None:
        left = self.left()
        if not self.job.done and not left:
            self.show()
            return
        if left:  # the sketch was left (a new or opened design): the check stops, and the hold with it, at once
            self.job.cancel()
        self.timer.stop()
        self.ctl.judging = None
        self.session.held = ""
        self.end()

    def end(self) -> None:
        """The check has ended: its answer handed to the collector's run, or the bar's one sentence on why nothing was
        added (cancelled, the worker's failure, the sketch left meanwhile)."""
        trial = self.trial
        if self._bar() is None:
            if self.lent:
                self.editor.leave()
            return
        if self.left():
            self.not_done(f"{trial.undone}: the {'design changed' if self.lent else 'sketch was closed'} while it was checked.")
            return
        if self.cancelled or self.job.state == "cancelled":
            self.not_done(cancelled_words(trial))
            return
        if self.job.result is None:
            error = getattr(self.job, "error", None)
            self.not_done(f"{trial.undone}: its check did not finish. {getattr(error, 'message', '') or self.job.message or self.job.state}")
            return
        self.editor.judged = (trial.params, self.job.result)
        if self.lent:
            self.session.sketch_on_loan = self.editor
        try:
            self.go()
        finally:
            self.editor.judged = None
            if self.lent:
                self.session.sketch_on_loan = None
                self.editor.leave()
