"""Reading the state dump the app keeps in ``JJCAD_STATE_DUMP`` (Phase 2 chunk 6 item T1), for the hands-on scripts.

``tools/handson/driver.py``'s ``App.state()`` and ``App.wait_state()`` call these. Standard library only, so the
headless tests use it without the ``handson`` extra. The app rewrites the file atomically when its state changes
(``jjcad/ui/state_writer.py``); the schema is ``jjcad/core/state.py``'s docstring.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from pathlib import Path


def read(path: Path, attempts: int = 20, pause: float = 0.05) -> dict:
    """The dump as it is now ({} until the app has written one)."""
    for _ in range(attempts):
        try:
            return json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            time.sleep(pause)
    return {}


def wait(path: Path, predicate: Callable[[dict], bool], timeout: float = 5.0, poll: float = 0.05) -> dict:
    """The first dump for which ``predicate`` holds; ``TimeoutError`` naming the last mode after ``timeout`` seconds."""
    deadline = time.time() + timeout
    state: dict = {}
    while True:
        state = read(path, attempts=1)
        if state and predicate(state):
            return state
        if time.time() >= deadline:
            raise TimeoutError(f"the state did not reach the condition within {timeout:g} s; last mode: {state.get('mode', 'none written')}")
        time.sleep(poll)
