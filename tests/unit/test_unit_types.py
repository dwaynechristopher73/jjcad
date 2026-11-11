"""Chunk 6b item N26 (backlog P33): Fusion's whole Unit Type list, Centimeter, Millimeter, Meter, Inch and Foot. A design
in centimetres, metres or feet shows and reads its lengths in that unit (lengths stay stored in millimetres), and a new
design starts in the default unit Change Active Units' Set as Default writes (the preference ``default_design_unit``)."""

from __future__ import annotations

import pytest

from jjcad.core.preferences import Preferences
from jjcad.core.registry import Registry
from jjcad.core.session import Session
from jjcad.core.sketch.dimension_display import value_text
from jjcad.core.sketch.pattern import default_params
from jjcad.core.units import Unit, format_length, parse_length, to_mm


def test_centimetre_metre_and_foot_convert_read_and_show():
    assert [to_mm(1, u) for u in (Unit.CM, Unit.MM, Unit.M, Unit.INCH, Unit.FT)] == pytest.approx([10.0, 1.0, 1000.0, 25.4, 304.8])
    for text, mm in (("10 cm", 100.0), ("2.5centimeters", 25.0), ("1.5 m", 1500.0), ("2 metres", 2000.0), ("1 ft", 304.8), ("2'", 609.6), ("3 feet", 914.4)):
        assert parse_length(text, Unit.MM) == pytest.approx(mm), text
    assert parse_length("3", Unit.CM) == pytest.approx(30.0) and parse_length("0.5", Unit.FT) == pytest.approx(152.4)  # a bare number in the design's unit
    assert format_length(25.4, Unit.CM) == "2.54 cm" and format_length(1234.5, Unit.M) == "1.2345 m" and format_length(25.4, Unit.FT) == "0.08333 ft"
    assert value_text(25.4, "mm", Unit.CM) == "2.54" and value_text(0.001, "mm", Unit.M) == "0.000001" and value_text(304.8, "mm", Unit.FT) == "1"


def test_a_pattern_in_centimetres_metres_or_feet_opens_with_its_systems_default_distance():
    assert default_params("rectangular", "cm")["direction1"]["distance"] == default_params("rectangular", "mm")["direction1"]["distance"] == 10.0
    assert default_params("rectangular", "m")["direction1"]["distance"] == 10.0
    assert default_params("rectangular", "ft")["direction1"]["distance"] == default_params("rectangular", "in")["direction1"]["distance"] == 12.7


def test_a_new_design_starts_in_the_default_design_unit(tmp_path):
    session = Session(Registry())
    session.preferences = Preferences(tmp_path / "preferences.json")
    assert session.new_document().display_unit is Unit.MM  # millimetres until a default is set
    session.preferences.set("default_design_unit", "ft")
    assert session.new_document().display_unit is Unit.FT
    assert Preferences(tmp_path / "preferences.json").get("default_design_unit") == "ft"  # kept for the next launch
    session.preferences.set("default_design_unit", "furlong")  # a value that does not read: millimetres
    assert session.new_document().display_unit is Unit.MM


def test_a_preferences_write_that_fails_keeps_its_reason_until_one_succeeds(tmp_path):
    """N26's review: ``Preferences.save`` logged a failed write and said nothing; ``save_error`` holds the reason for
    the dialog that asked, and clears once a write reaches the file."""
    from jjcad.core.preferences import Preferences

    preferences = Preferences(tmp_path)  # a folder where the file should be
    preferences.set("default_design_unit", "ft")
    assert preferences.get("default_design_unit") == "ft" and preferences.save_error.startswith(f"{tmp_path.name} could not be written")
    preferences.path = tmp_path / "preferences.json"
    preferences.set("default_design_unit", "cm")
    assert preferences.save_error == "" and Preferences(preferences.path).get("default_design_unit") == "cm"
