"""The command line's parser (Phase 2 chunk 4 item 13; departures 1 to 3, 33
and 34): aliases in any case, an unknown one refused in plain English;
absolute ``x,y``, relative ``@dx,dy`` and polar ``@r<angle`` points in the
display unit with an expression per part; the errors.
"""

from __future__ import annotations

import math

import pytest

from jjcad.core.command_line import CommandLineError, parse, parse_point
from jjcad.core.expressions import LENGTH, Quantity, evaluate
from jjcad.core.units import Unit

ALIASES = {"L": "sketch.line", "C": "sketch.circle", "REC": "sketch.rectangle", "A": "sketch.arc", "D": "sketch.dimension"}
LABELS = {"sketch.line": "Line", "sketch.circle": "Center Diameter Circle", "sketch.rectangle": "2-Point Rectangle", "sketch.arc": "3-Point Arc", "sketch.dimension": "Sketch Dimension"}
NAMES = {"width": Quantity(25.0, LENGTH), "d1": Quantity(40.0, LENGTH)}


def evaluators(unit: Unit = Unit.MM):
    return (lambda t: evaluate(t, NAMES, unit).length_mm(unit)), (lambda t: evaluate(t, NAMES, unit).angle_deg())


def point(text: str, unit: Unit = Unit.MM, last=(0.0, 0.0)):
    length, angle = evaluators(unit)
    typed = parse(text, ALIASES, length, angle, last)
    assert typed.kind == "point", typed
    return typed.point


@pytest.mark.parametrize("text, command", [("L", "sketch.line"), ("l", "sketch.line"), (" rec ", "sketch.rectangle"), ("Rec", "sketch.rectangle"), ("A", "sketch.arc"), ("d", "sketch.dimension"), ("C", "sketch.circle")])
def test_an_alias_in_any_case_names_its_command(text, command):
    typed = parse(text, ALIASES, *evaluators())
    assert typed.kind == "command" and typed.command_id == command and typed.alias == text.strip().upper()


def test_an_unknown_alias_is_refused_in_plain_english_with_the_aliases_listed():
    with pytest.raises(CommandLineError) as caught:
        parse("XYZ", ALIASES, *evaluators(), labels=LABELS)
    message = str(caught.value)
    assert message.startswith("There is no command 'XYZ'.") and "L (Line)" in message and "REC (2-Point Rectangle)" in message


def test_an_empty_line_is_empty():
    assert parse("   ", ALIASES).kind == "empty"


def test_absolute_points_in_the_display_unit():
    assert point("0,0") == (0.0, 0.0)
    assert point("10, -20.5") == (10.0, -20.5)
    assert point("1,2", Unit.INCH) == pytest.approx((25.4, 50.8))
    assert point("10 mm, 1 in", Unit.INCH) == pytest.approx((10.0, 25.4))


def test_relative_points_from_the_last_point():
    assert point("@40,0", last=(0.0, 0.0)) == (40.0, 0.0)
    assert point("@-5,7", last=(40.0, 0.0)) == (35.0, 7.0)
    assert point("@1,0", Unit.INCH, last=(10.0, 10.0)) == pytest.approx((35.4, 10.0))
    assert point("@", last=(3.0, 4.0)) == (3.0, 4.0)  # @ alone: the last point


def test_polar_points_from_the_last_point_in_degrees_counter_clockwise():
    x, y = point("@30<90", last=(40.0, 0.0))
    assert x == pytest.approx(40.0, abs=1e-12) and y == pytest.approx(30.0, abs=1e-12)
    x, y = point("@10<225")
    assert (x, y) == pytest.approx((-10 / math.sqrt(2), -10 / math.sqrt(2)))
    x, y = point("@1<0", Unit.INCH)
    assert (x, y) == pytest.approx((25.4, 0.0))
    x, y = point("@20<1 rad")
    assert (x, y) == pytest.approx((20 * math.cos(1.0), 20 * math.sin(1.0)))


def test_polar_points_without_at_are_absolute_from_the_sketch_origin():
    """Session 4 step 0(b), departure 34 as changed on 2026-10-21 (AutoCAD's absolute polar): ``r<angle`` is from the origin, whatever the last point."""
    x, y = point("30<90", last=(40.0, 0.0))
    assert x == pytest.approx(0.0, abs=1e-12) and y == pytest.approx(30.0, abs=1e-12)
    assert point("30<0", last=(5.0, 5.0)) == pytest.approx((30.0, 0.0))
    assert point("10<225") == pytest.approx((-10 / math.sqrt(2), -10 / math.sqrt(2)))
    assert point("1<0", Unit.INCH, last=(3.0, 4.0)) == pytest.approx((25.4, 0.0))
    assert point("d1 / 2 < 45 + 45", last=(7.0, 7.0)) == pytest.approx((0.0, 20.0), abs=1e-12)
    # with @ it stays relative to the last point
    assert point("@30<90", last=(40.0, 0.0)) == pytest.approx((40.0, 30.0))


def test_a_chain_typed_back_to_its_start_lands_within_the_exact_hit_tolerance():
    """Session 4 step 0(a): a typed point joins an existing point only within
    1e-6 mm (``tools.EXACT_MM``), so the points the parser gives for a chain
    typed back to its start must land there: in millimetres, inches and polar."""
    last = (0.0, 0.0)
    for text in ("@40,0", "@0,25", "@-40,0"):
        last = point(text, last=last)
    assert last == (0.0, 25.0) and point("0,0", last=last) == (0.0, 0.0)
    last = (0.0, 0.0)
    for text in ("@1.5,0", "@0,1", "@-1.5,0", "@0,-1"):
        last = point(text, Unit.INCH, last=last)
    assert math.dist(last, (0.0, 0.0)) <= 1e-6
    last = (10.0, 10.0)
    for text in ("@40<0", "@25<90", "@40<180", "@25<270", "@30<45", "@30<225"):
        last = point(text, last=last)
    assert math.dist(last, (10.0, 10.0)) <= 1e-6
    assert math.dist(point("0.01,0"), (0.0, 0.0)) == pytest.approx(0.01)  # a hundredth off reads as a hundredth off


def test_each_part_takes_an_expression():
    assert point("10 + 5, 2 * 3") == (15.0, 6.0)
    assert point("width, d1 / 2") == (25.0, 20.0)
    assert point("@width/5, 0", last=(1.0, 1.0)) == (6.0, 1.0)
    x, y = point("@d1 / 2 < 45 + 45")
    assert (x, y) == pytest.approx((0.0, 20.0), abs=1e-12)


@pytest.mark.parametrize("text, words", [
    ("1,2,3", "has 3"),
    ("10", "is not a command or a point"),
    ("@5", "has 1"),
    (",5", "x is missing"),
    ("@3,", "dy is missing"),
    ("@30<90<5", "has 2"),
    ("30<90<5", "for example 30<90; '30<90<5' has 2"),
    ("@<45", "the distance is missing"),
    ("<45", "the distance is missing"),
    ("30<", "the angle is missing"),
    ("abc,1", "x: "),
    ("@10<2 mm", "the angle: "),
    ("L1!", "is not a command or a point"),
])
def test_what_does_not_read_is_refused_in_plain_english(text, words):
    with pytest.raises(CommandLineError) as caught:
        parse(text, ALIASES, *evaluators())
    assert words in str(caught.value), str(caught.value)


def test_points_need_a_sketch_open():
    with pytest.raises(CommandLineError, match="Points are typed while a sketch tool runs"):
        parse("0,0", ALIASES)


def test_parse_point_alone():
    length, angle = evaluators()
    assert parse_point("@3,4", length, angle, (1.0, 1.0)) == (4.0, 5.0)
