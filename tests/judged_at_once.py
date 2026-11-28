"""An add past the bound judged at once on the window's thread fails the UI test that makes it (Phase 2.5 item E14,
Mr. Hamilton's row 2 of S219 (2), decision 514).

With a window open, a new constraint, dimension or Toggle Driving on a sketch piece too large to count at each change
goes through the window's look and is checked in a worker (``jjcad.plugins.sketch.judging.run_judged``). One that is
judged at once instead (an add-on's typed command inside the window, or a look that found no trial where the run does)
stalls the window's thread for as long as the piece takes to count, and the editor says so in a warning naming the
command (``jjcad.core.sketch.editor.AT_ONCE_IN_THE_WINDOW``). ``watching`` collects those warnings while a UI test
runs; ``fail_on`` fails the test on any."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from contextlib import contextmanager

import pytest

LOGGER = "jjcad.core.sketch.editor"


class _Collect(logging.Handler):
    def __init__(self, found: list[str]) -> None:
        super().__init__(logging.WARNING)
        self.found = found

    def emit(self, record: logging.LogRecord) -> None:
        from jjcad.core.sketch.editor import AT_ONCE_IN_THE_WINDOW

        if record.msg == AT_ONCE_IN_THE_WINDOW:
            self.found.append(record.getMessage())


@contextmanager
def watching() -> Iterator[list[str]]:
    """The warnings of adds judged at once in the window while the body runs, each as its words."""
    found: list[str] = []
    handler = _Collect(found)
    logger = logging.getLogger(LOGGER)
    logger.addHandler(handler)
    try:
        yield found
    finally:
        logger.removeHandler(handler)


def fail_on(found: list[str]) -> None:
    """The test fails, naming each add judged at once on the window's thread."""
    if found:
        pytest.fail("An add past the bound was judged at once on the window's thread, not checked in a worker: " + "; ".join(found), pytrace=False)
