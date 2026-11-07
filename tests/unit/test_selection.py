"""Selection helpers (no Qt): kinds, descriptions, filters."""

from __future__ import annotations

import pytest

from jjcad.core import selection


def test_kind_of_id():
    assert selection.kind_of_id("F:Box1:top") == "face"
    assert selection.kind_of_id("E:Box1:front|Box1:top") == "edge"
    assert selection.kind_of_id("V:Box1:front|Box1:left|Box1:top") == "vertex"
    assert selection.kind_of_id("Body1") == "body"


def test_describe():
    assert selection.describe([]) == ""
    assert selection.describe(["F:Box1:top"]) == "1 Face selected"
    assert selection.describe(["F:Box1:top", "F:Box1:front", "E:Box1:front|Box1:top"]) == "3 objects selected"
    assert selection.describe(["V:a|b|c", "V:a|b|d"]) == "2 Vertices selected"
    assert selection.describe(["Body1"]) == "1 Body selected"
    assert selection.describe(["Body1", "Body2"]) == "2 Bodies selected"


def test_check_filter():
    assert selection.check_filter(["face", "edge"]) == {"face", "edge"}
    assert selection.DEFAULT_FILTER == {"face", "edge", "vertex"}
    with pytest.raises(ValueError, match="Unknown selection kinds"):
        selection.check_filter(["face", "wire"])
