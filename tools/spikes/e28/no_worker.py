"""PP77's plugin: the dialogs' hand-over to the worker switched off (``large`` False), as PP76's stub 4 had it."""

import os
import pytest


@pytest.fixture(autouse=True)
def _no_worker(monkeypatch):
    from jjcad.plugins.sketch import insert_svg_tools, insert_tools

    if os.environ.get("PP77_NO_WORKER", "1") == "1":
        monkeypatch.setattr(insert_tools, "large", lambda _d: False)
        monkeypatch.setattr(insert_svg_tools, "large", lambda _d: False)
    yield
