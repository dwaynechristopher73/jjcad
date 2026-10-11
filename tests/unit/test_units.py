import pytest

from jjcad.core.units import Unit, format_length, from_mm, parse_length, to_mm


def test_inch_round_trip_is_exact_to_a_micron():
    for value in (0.0, 1.0, 2.375, 12.0, 0.001):
        mm = to_mm(value, Unit.INCH)
        assert from_mm(mm, Unit.INCH) == pytest.approx(value, abs=1e-9)


def test_mm_is_identity():
    assert to_mm(12.5, Unit.MM) == 12.5
    assert from_mm(12.5, Unit.MM) == 12.5


def test_one_inch_is_25_4_mm():
    assert to_mm(1, Unit.INCH) == 25.4


def test_format_trims_trailing_zeros():
    assert format_length(25.4, Unit.INCH) == "1 in"
    assert format_length(25.4, Unit.MM) == "25.4 mm"
    assert format_length(1 / 3, Unit.MM) == "0.333 mm"
    assert format_length(0, Unit.INCH) == "0 in"


def test_format_precision_override():
    assert format_length(25.4, Unit.INCH, precision=2) == "1 in"
    assert format_length(10, Unit.INCH, precision=2) == "0.39 in"


@pytest.mark.parametrize(
    "text, default, expected_mm",
    [
        ("1.5 in", Unit.MM, 38.1),
        ('1.5"', Unit.MM, 38.1),
        ("12mm", Unit.INCH, 12.0),
        ("3", Unit.INCH, 76.2),
        ("3", Unit.MM, 3.0),
        ("  .5 inch ", Unit.MM, 12.7),
        ("-2 mm", Unit.MM, -2.0),
    ],
)
def test_parse_length(text, default, expected_mm):
    assert parse_length(text, default) == pytest.approx(expected_mm)


@pytest.mark.parametrize("text", ["", "abc", "1.2.3", "5 furlongs"])
def test_parse_length_rejects_junk(text):
    with pytest.raises(ValueError):
        parse_length(text, Unit.MM)
