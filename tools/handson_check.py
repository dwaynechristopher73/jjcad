"""Automated hands-on check: launches the real app and performs the chunk's
hands-on checklist with OS-level input (pyautogui), judging every step from
screenshot pixels and Windows OCR. The code lives in ``tools/handson/``:
``driver.py`` (launch, input, OCR, pixels, report) and one module of steps
per chunk (``chunk5.py``, ``p2c1.py``, ``p2c2.py``, ``p2c3.py``, ``p2c4.py``, ``p2c5.py``, ``p2c6.py``, ``p2c6b.py``).

Usage (from the repo root, inside .venv, with ``pip install -e .[handson]``)::

    python tools/handson_check.py                    # Phase 2 chunk 5 (p2c5)
    python tools/handson_check.py --chunk p2c6b      # Phase 2 chunk 6b, the steps its items add
    python tools/handson_check.py --chunk p2c6       # Phase 2 chunk 6, the Phase 2 gate
    python tools/handson_check.py --chunk p2c4       # Phase 2 chunk 4
    python tools/handson_check.py --chunk p2c3       # Phase 2 chunk 3
    python tools/handson_check.py --chunk p2c2       # Phase 2 chunk 2
    python tools/handson_check.py --chunk p2c1       # Phase 2 chunk 1
    python tools/handson_check.py --chunk chunk5     # the Phase 1 chunk 5 list
    python tools/handson_check.py --steps 1,2,3      # some steps only
    python tools/handson_check.py --no-countdown     # no idle-input wait (decision 215) before the first launch
    python tools/handson_check.py --all              # p2c1 to p2c6b in order (chunk 6 item T3, D6)
    python tools/handson_check.py --all --from p2c3  # resume; --with-phase1 adds Phase 1's chunk5

Every view is compared with its hands-on golden (``tools/handson/views.py``; the approved pictures in the git-ignored
``handson_golden/``, their sha256s in ``tools/handson/goldens.json``); each REPORT.md lists only the FAIL and NEW-VIEW
views, and ``--all`` writes ``handson_out/all/REPORT.md`` (``--from`` keeps the earlier run's rows). In p2c1 to p2c5
the text of Qt controls is read through UI Automation (``tools/handson/uia.py``, read only), the status bar's message
included, and OCR only for painted text: the canvas's dimension labels and letters, the marking menu (S43, S44). Every
script starts its input with ``driver.start_input``, which switches the input guard on.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from desktop_lock import DesktopLock, DesktopLockTimeout  # noqa: E402


def run() -> int:
    """The check inside the desktop lock (chunk 6 item B5): it waits while a test run or another check shows windows."""
    try:
        with DesktopLock(" ".join(["tools/handson_check.py", *sys.argv[1:]])):
            from handson.driver import main

            return main()
    except DesktopLockTimeout as exc:
        print(exc, file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(run())
