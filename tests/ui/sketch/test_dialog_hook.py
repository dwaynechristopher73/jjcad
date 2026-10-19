"""The over-constraint dialog's test hook (Phase 2 chunk 4 item 6).

Every sketch UI test has ``controller.DIALOG_ANSWER`` set by the
``dialog_answers`` fixture, so a surprise over-constraint never opens a box
nobody can click; a test marked ``real_dialog`` gets the real box, the
hook cleared before its body runs (in run 118 the hook was cleared in the
body after the over-constraining click and the auto-answer took the box).
"""

from __future__ import annotations

import pytest


def test_the_hook_is_set_for_an_unmarked_test(dialog_answers):
    from jjcad.plugins.sketch import controller as ctl

    assert ctl.DIALOG_ANSWER is not None
    assert ctl.DIALOG_ANSWER() is True and dialog_answers == [True]


@pytest.mark.real_dialog
def test_a_real_dialog_test_has_the_hook_cleared_before_its_body(dialog_answers):
    from jjcad.plugins.sketch import controller as ctl

    assert ctl.DIALOG_ANSWER is None
