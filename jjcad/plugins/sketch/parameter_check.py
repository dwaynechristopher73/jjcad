"""The window's run of a parameter command whose new value moves a sketch piece too large to count at each change
(Phase 2.5 item E14e, decision 541 (b); S234 (2)).

Change Parameters sets a value and the design regenerates; a sketch piece past ``COUNT_LIMIT`` whose dimension the value
moves was solved, and when the value could not be met diagnosed, inside that regeneration on the window's thread
(249,702.0 ms at 2,000 segments). The window now runs the command with a ``GivenPieces`` handed to the design's sketch
features (``feature.pieces_given``): the regeneration stops where it would solve such a piece, the command refusing
itself with the design as it was, which is the look. Each piece asked for is then solved in a worker (the ``sketch.judge``
job, ``judgement.judge`` on ``judgement.wanted_trial``, kind "value") while the status bar says what is checked, with its
progress and Cancel beside it, and the design takes no other edit (``Session.held``). When the answers have come the
command runs again with them given: the regeneration reads each piece as the worker solved it, failed or solved, so a
value the piece cannot meet is refused in the regeneration's own words and one it can meet is built from the worker's
geometry. A parameter that moves pieces in several sketches is asked for sketch by sketch, one run for each. Cancel
leaves the value and the design as they were, and the bar says so in one sentence.

Change Parameters is a modal dialog, so the status bar's Cancel cannot be clicked while it is open: the dialog shows
the same words with a Cancel of its own (``telling``), and the bar's serves once the dialog is closed.

What Fusion shows while it judges a change on a very large sketch is not settled by an Autodesk source (Confirm row
U143, widened to Change Parameters by decision 541 (b)), so the wait's words, progress and Cancel are a departure on
U143 until it is settled.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from jjcad.core.errors import coded
from jjcad.core.sketch import judgement
from jjcad.core.sketch.judgement import Trial
from jjcad.core.sketch.solve import GivenPieces
from jjcad.plugins.sketch.feature import pieces_given
from jjcad.plugins.sketch.judging import CANCEL, POLL_MS, checking_words

log = logging.getLogger(__name__)

# what ``after`` is called with once a check that waited has ended: (the command's refusal or None, the one sentence on
# why nothing changed when the check itself ended without the command's run: cancelled, not finished, the design replaced)
After = Callable[[BaseException | None, str], None]


def held_words(trial: Trial) -> str:
    """The sentence every other edit is refused in while ``trial`` is checked (``Session.held``)."""
    return f"Wait for the check of {trial.what} to finish, or Cancel it: the design takes no other edit while it runs."


def cancelled_words(trial: Trial) -> str:
    return f"{trial.undone}: its check was cancelled, so the design is as it was."


def what_of(params: dict[str, Any]) -> str:
    """A parameter command's values in the bar's words: "d1 = 25 mm", or the name alone."""
    name = str(params.get("name", "the parameter"))
    if "expression" in params:
        return f"{name} = {params['expression']}"
    if "value" in params:
        return f"{name} = {params['value']}"
    return name


def run_checked(
    session: Any, command_id: str, params: dict[str, Any], after: After, telling: Callable[[str], None] | None = None,
    way: Callable[[str, dict[str, Any]], Any] | None = None,
) -> ParameterCheck | None:
    """A collector's parameter command on its way to ``command_id`` with ``params``. None when it ran now, as
    ``Session.invoke`` runs it, its refusal raised (no window; no piece past the bound to solve; another check running,
    when the held sentence refuses it). Else the check that waits on a worker: ``after`` is called once it has ended,
    with the command's refusal when it ran and was refused, or the sentence on why it did not run; ``telling`` hears the
    check's words each time they change, and "" when it ends (the modal dialog's own line; the status bar says them
    too). ``way`` runs the command, ``Session.invoke`` by default (the value box runs it as a typed edit inside what is
    running, ``Session.execute``, so no command starts)."""
    run = way if way is not None else session.invoke
    if session.ui is None or session.held:
        run(command_id, params)
        return None
    from jjcad.plugins.sketch.controller import controller

    check = ParameterCheck(session, controller(session), command_id, params, after, telling, run)
    return None if check.run(first=True) else check


class ParameterCheck:
    """One parameter command's pieces past the bound solved in a worker for the window: the command's runs, the jobs, the
    words and Cancel, the hold on other edits."""

    def __init__(self, session: Any, ctl: Any, command_id: str, params: dict[str, Any], after: After, telling: Callable[[str], None] | None,
                 way: Callable[[str, dict[str, Any]], Any] | None = None) -> None:
        self.session = session
        self.way = way if way is not None else session.invoke
        self.ctl = ctl
        self.command_id = command_id
        self.params = dict(params)
        self.after = after
        self.telling = telling
        self.document = session.document
        self.given = GivenPieces()
        self.what = what_of(params)
        self.undone = f"{params.get('name', 'The parameter')} was not changed"
        self.queue: list[Any] = []  # the pieces still to be solved (``solve.Wanted``)
        self.wanted: Any = None  # the one the running job solves
        self.trial: Trial | None = None
        self.job: Any = None
        self.timer: Any = None
        self.said = ""
        self.cancelled = False

    # -- the command's run -------------------------------------------------------------------------------------------
    def run(self, first: bool = False) -> bool:
        """The command run with what has been given. True when that ended it: done, or refused in its own words (raised
        on the ``first`` run, the collector's own; handed to ``after`` on a later one). False when the regeneration asked
        for pieces, whose check has started."""
        error: BaseException | None = None
        self.given.wanted = []
        try:
            with pieces_given(self.session.document, self.given):
                self.way(self.command_id, self.params)
        except Exception as exc:  # noqa: BLE001 - the command's refusal, or the look's stop where a piece is asked for
            error = exc
        # each piece once, though a run may meet it twice (item-check round 1: the do and the put-back asked alike)
        asked = list({wanted.key: wanted for wanted in self.given.wanted if wanted.key not in self.given.answers}.values())
        if self.given.wanted and not asked:
            # an answer given was not read (it is not that piece's): never asked for twice, never solved here
            log.error("The check of %s gave an answer its regeneration did not read", self.what)
            self._not_done(f"{self.undone}: its check did not finish. Try it again.")
            return True
        if not asked:
            if first:
                if error is not None:
                    raise error
                return True
            self._ended(error, "")
            return True
        self.queue = asked
        try:
            self._start_next()
        except Exception:  # noqa: BLE001 - the job could not start: nothing is checked, so nothing may stay held
            log.exception("The check of %s could not start", self.what)
            self._stop()
            words = f"{self.undone}: its check could not start, so the design is as it was. Try it again."
            if first:  # the collector's own run: refused there, as any refusal of the command is
                raise coded(ValueError(words), "job.failed") from None
            self._not_done(words)
            return True
        self.ctl.judging = self
        return False

    def _start_next(self) -> None:
        from PySide6.QtCore import QTimer

        self.wanted = self.queue.pop(0)
        self.trial = judgement.wanted_trial(self.wanted, self.what, self.undone)
        self.job = self.session.jobs.start("sketch.judge", self.trial.params)
        self.session.held = held_words(self.trial)
        self.show(force=True)
        if self.timer is None:
            self.timer = QTimer()
            self.timer.setInterval(POLL_MS)
            self.timer.timeout.connect(self.poll)
        self.timer.start()

    def _stop(self) -> None:
        if self.job is not None and not getattr(self.job, "done", True):
            self.job.cancel()
        if self.timer is not None:
            self.timer.stop()
        if self.ctl.judging is self:
            self.ctl.judging = None
        self.session.held = ""

    # -- the words ---------------------------------------------------------------------------------------------------
    def _bar(self) -> Any:
        bar = getattr(self.session.ui, "statusBar", None)
        try:
            return bar() if callable(bar) else None
        except RuntimeError:  # the window has gone
            return None

    def _tell_bar(self, words: str) -> None:
        from jjcad.plugins.sketch.controller import _status

        if self._bar() is not None:
            _status(self.session, words)

    def show(self, force: bool = False) -> None:
        """The checking words in the bar with Cancel beside them, said again once the bar is cleared or the progress
        moves on, never over another's words; the dialog's own line hears them each time they change."""
        if self.trial is None:
            return
        words = checking_words(self.trial, getattr(self.job, "progress", None))
        if self.telling is not None and words != self.said:
            self._told(words)
        bar = self._bar()
        if bar is None:
            self.said = words
            return
        said = bar.said() if callable(getattr(bar, "said", None)) else ""
        if force or not said or (said == self.said and said != words):
            self._tell_bar(words)
        self.said = words
        if callable(getattr(bar, "offered", None)) and bar.offered() != CANCEL:
            bar.offer(CANCEL, self.cancel)

    def _told(self, words: str) -> None:
        try:
            if self.telling is not None:
                self.telling(words)
        except RuntimeError:  # the dialog has gone: the bar says it
            self.telling = None

    def cancel(self) -> None:
        """Cancel, clicked on the bar or in the dialog: the job is told to stop; its end, a moment later, says so and
        leaves the design as it was. A click that comes as the answer does is still a cancel: nothing is set."""
        self.cancelled = True
        if self.job is not None:
            self.job.cancel()

    # -- the job's end -----------------------------------------------------------------------------------------------
    def poll(self) -> None:
        left = self.session.document is not self.document
        if not self.job.done and not left:
            self.show()
            return
        self._stop()
        if self._bar() is None:
            return
        if left:
            self._not_done(f"{self.undone}: the design changed while it was checked.")
        elif self.cancelled or self.job.state == "cancelled":
            assert self.trial is not None
            self._not_done(cancelled_words(self.trial))
        elif self.job.result is None:
            error = getattr(self.job, "error", None)
            self._not_done(f"{self.undone}: its check did not finish. {getattr(error, 'message', '') or self.job.message or self.job.state}")
        else:
            self.given.answers[self.wanted.key] = self.job.result
            if self.queue:
                try:
                    self._start_next()
                    self.ctl.judging = self
                except Exception:  # noqa: BLE001 - as at the first start
                    log.exception("The check of %s could not start", self.what)
                    self._stop()
                    self._not_done(f"{self.undone}: its check could not start, so the design is as it was. Try it again.")
                return
            self.run()

    def _not_done(self, words: str) -> None:
        self._tell_bar(words)
        self._ended(None, words)

    def _ended(self, error: BaseException | None, words: str) -> None:
        """The check is over: the dialog's line is cleared and the collector hears how it ended."""
        self._told("")
        try:
            self.after(error, words)
        except RuntimeError:  # the collector's widget has gone with its dialog: the bar has said it
            if error is not None:
                self._tell_bar(str(error))
