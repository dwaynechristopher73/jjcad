"""The golden tests' fixtures (chunk 6 item T2): the golden window, canvas and fixture from ``tests/ui/golden.py``, the
sample-part session and the over-constraint answer from the sketch fixtures. This folder has no ``__init__.py``, so
``tests.ui.golden`` stays the fixture module beside it."""

from tests.ui.golden import golden, golden_canvas, golden_window  # noqa: F401 - fixtures
from tests.ui.sketch.conftest import dialog_answers, manager, session  # noqa: F401 - fixtures
