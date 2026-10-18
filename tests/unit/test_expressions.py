"""The expression parser and evaluator (Phase 2 chunk 3 item 2, reference
section 10.4): numbers, units, operators and precedence, ``;`` arguments,
the function table, PI and E, names, ``Name=value`` and plain-English
errors. Lengths come out in millimetres, angles in degrees."""

from __future__ import annotations

import math

import pytest

from jjcad.core.expressions import (
    ANGLE,
    FUNCTIONS,
    LENGTH,
    PLAIN,
    ExpressionError,
    Quantity,
    check_name,
    evaluate,
    format_number,
    names_in,
    parse,
    split_assignment,
)
from jjcad.core.units import Unit


def mm(text: str, names=None, unit: Unit = Unit.MM) -> float:
    return evaluate(text, names, unit).length_mm(unit)


# -- numbers -------------------------------------------------------------------


@pytest.mark.parametrize("text, value", [("40", 40.0), ("2.5", 2.5), (".5", 0.5), ("3.", 3.0), ("1e3", 1000.0), ("2.5E-1", 0.25), ("007", 7.0)])
def test_numbers(text, value):
    assert evaluate(text) == Quantity(value, PLAIN)


def test_a_bare_number_is_read_in_the_document_unit_as_a_length():
    assert evaluate("3").length_mm(Unit.MM) == 3.0
    assert evaluate("3").length_mm(Unit.INCH) == pytest.approx(76.2)
    assert evaluate("3").angle_deg() == 3.0


# -- units -----------------------------------------------------------------------


@pytest.mark.parametrize(
    "text, expected_mm",
    [("2 in", 50.8), ('2"', 50.8), ("2in", 50.8), ("10 mm", 10.0), ("1 cm", 10.0), ("0.5 m", 500.0), ("1 ft", 304.8), ("1 yd", 914.4), ("10 mil", 0.254), ("500 micron", 0.5)],
)
def test_length_units(text, expected_mm):
    q = evaluate(text)
    assert q.kind == LENGTH
    assert q.value == pytest.approx(expected_mm)


@pytest.mark.parametrize("text, expected_deg", [("30 deg", 30.0), ("1 rad", 180 / math.pi), ("100 grad", 90.0)])
def test_angle_units(text, expected_deg):
    q = evaluate(text)
    assert q.kind == ANGLE
    assert q.value == pytest.approx(expected_deg)


def test_three_eighths_of_an_inch_is_a_fraction_of_an_inch():
    # U29: the unit applies to the quotient written before it (a JJ CAD reading, Confirm row)
    assert mm("3/8 in") == pytest.approx(9.525)
    assert mm("2 * 3 in") == pytest.approx(152.4)
    assert mm("6 in / 2") == pytest.approx(76.2)
    assert mm("1 + 3/8 in", unit=Unit.INCH) == pytest.approx(25.4 * 1.375)


def test_a_typed_unit_converts_to_the_document_unit_on_the_way_out():
    q = evaluate("2 in")
    assert q.length_mm(Unit.MM) == pytest.approx(50.8)
    assert q.length_mm(Unit.INCH) == pytest.approx(50.8)  # millimetres are the stored unit whatever the display


def test_length_in_an_angle_context_and_the_reverse_are_refused():
    with pytest.raises(ExpressionError, match="needs an angle, but the expression gives a length"):
        evaluate("2 in").angle_deg()
    with pytest.raises(ExpressionError, match="needs a length, but the expression gives an angle"):
        evaluate("30 deg").length_mm(Unit.MM)


def test_a_unit_on_a_value_that_has_one_is_refused():
    with pytest.raises(ExpressionError, match="cannot be applied to something that already has a unit"):
        evaluate("2 in mm")
    with pytest.raises(ExpressionError, match="needs a number before it"):
        evaluate("in")


# -- operators and precedence --------------------------------------------------


@pytest.mark.parametrize(
    "text, value",
    [
        ("2 + 3 * 4", 14.0), ("(2 + 3) * 4", 20.0), ("10 - 4 - 3", 3.0), ("20 / 4 / 2", 2.5), ("2 ^ 3 ^ 2", 512.0),
        ("-2 ^ 2", -4.0), ("(-2) ^ 2", 4.0), ("10 % 3", 1.0), ("7 % 2.5", 2.0), ("2 * -3", -6.0), ("+5", 5.0), ("--5", 5.0),
        ("2 ^ -1", 0.5), ("1 < 2", 1.0), ("2 <= 1", 0.0), ("3 >= 3", 1.0), ("3 == 3", 1.0), ("3 != 3", 0.0), ("2 > 1 + 2", 0.0),
    ],
)
def test_operators_and_precedence(text, value):
    assert evaluate(text).value == pytest.approx(value)


def test_lengths_combine_with_plain_numbers_and_each_other():
    assert mm("10 mm + 5") == 15.0
    assert mm("10 mm + 5", unit=Unit.INCH) == pytest.approx(10 + 127.0)
    assert mm("1 in - 10 mm") == pytest.approx(15.4)
    assert mm("2 in * 2") == pytest.approx(101.6)
    assert mm("3 * 2 in") == pytest.approx(152.4)
    assert mm("2 in / 4") == pytest.approx(12.7)
    assert evaluate("2 in / 1 in") == Quantity(2.0, PLAIN)
    assert evaluate("50 mm % 15 mm").value == pytest.approx(5.0)
    assert evaluate("40 mm ^ 1").kind == LENGTH
    assert mm("2 ^ 2 in") == pytest.approx(101.6)  # the unit wraps the power written before it


@pytest.mark.parametrize(
    "text, message",
    [
        ("2 in * 3 mm", "Cannot multiply a length by a length"),
        ("2 / (3 mm)", "Cannot divide a plain number by a length"),
        ("2 in + 30 deg", "Cannot add a length and an angle"),
        ("30 deg - 2 in", "Cannot subtract a length and an angle"),
        ("2 in ^ 2", "Cannot raise a length to a power"),
        ("2 ^ (2 in)", "An exponent must be a plain number"),
        ("1 / 0", "Division by zero"),
        ("5 % 0", "Division by zero"),
        ("1 in < 30 deg", "Cannot compare a length with an angle"),
    ],
)
def test_unit_algebra_errors_are_plain_english(text, message):
    with pytest.raises(ExpressionError, match=message):
        evaluate(text)


# -- functions ---------------------------------------------------------------------


def test_trigonometry_takes_degrees_and_returns_degrees():
    assert evaluate("sin(30)").value == pytest.approx(0.5)
    assert evaluate("sin(30 deg)").value == pytest.approx(0.5)
    assert evaluate("cos(60)").value == pytest.approx(0.5)
    assert evaluate("tan(45)").value == pytest.approx(1.0)
    assert evaluate("sin(PI / 6 rad)").value == pytest.approx(0.5)
    q = evaluate("asin(0.5)")
    assert q.kind == ANGLE and q.value == pytest.approx(30.0)
    assert evaluate("acos(0.5)").value == pytest.approx(60.0)
    assert evaluate("atan(1)").value == pytest.approx(45.0)
    assert evaluate("atan(1) + 15").angle_deg() == pytest.approx(60.0)


@pytest.mark.parametrize(
    "text, value",
    [
        ("sqrt(16)", 4.0), ("exp(0)", 1.0), ("pow(2; 10)", 1024.0), ("ln(E)", 1.0), ("log(1000)", 3.0), ("floor(2.7)", 2.0),
        ("ceil(2.1)", 3.0), ("round(2.5)", 3.0), ("round(-2.5)", -3.0), ("round(2.567; 2)", 2.57), ("abs(-3)", 3.0), ("sign(-2)", -1.0), ("sign(0)", 0.0),
        ("max(1; 7; 3)", 7.0), ("min(4; 2; 9)", 2.0), ("sinh(0)", 0.0), ("cosh(0)", 1.0), ("tanh(0)", 0.0),
        ("if(1 > 2; 10; 20)", 20.0), ("if(2 > 1; 10; 20)", 10.0), ("and(1; 1)", 1.0), ("and(1; 0)", 0.0), ("or(0; 1)", 1.0), ("not(1)", 0.0),
        ("PI", math.pi), ("E", math.e), ("2 * PI", 2 * math.pi),
    ],
)
def test_functions_and_constants(text, value):
    assert evaluate(text).value == pytest.approx(value)


def test_functions_keep_or_drop_the_kind():
    assert evaluate("abs(-2 in)") == Quantity(50.8, LENGTH)
    assert evaluate("max(1 in; 30 mm)") == Quantity(30.0, LENGTH)
    assert evaluate("round(1 in)") == Quantity(25.0, LENGTH)  # rounded in millimetres, the stored unit
    assert evaluate("floor(10.9 mm)").kind == LENGTH
    assert evaluate("if(1; 2 in; 3 in)") == Quantity(50.8, LENGTH)
    with pytest.raises(ExpressionError, match="max cannot mix a length and an angle"):
        evaluate("max(1 in; 30 deg)")
    with pytest.raises(ExpressionError, match="sqrt needs a plain number, not a length"):
        evaluate("sqrt(4 in)")
    with pytest.raises(ExpressionError, match="sin needs an angle, not a length"):
        evaluate("sin(2 in)")


def test_random_is_between_zero_and_one():
    for _ in range(20):
        assert 0.0 <= evaluate("random()").value < 1.0


def test_function_arity_errors():
    with pytest.raises(ExpressionError, match="sin needs 1 argument, got 2"):
        evaluate("sin(1; 2)")
    with pytest.raises(ExpressionError, match="if needs 3 arguments, got 2"):
        evaluate("if(1; 2)")
    with pytest.raises(ExpressionError, match="round needs 1 or 2 arguments, got 3"):
        evaluate("round(1; 2; 3)")
    with pytest.raises(ExpressionError, match="Separate function arguments with ';', not ','"):
        evaluate("max(1, 2)")
    with pytest.raises(ExpressionError, match="foo is not a function"):
        evaluate("foo(1)")
    with pytest.raises(ExpressionError, match="sqrt cannot be computed for these values"):
        evaluate("sqrt(-1)")


def test_the_function_table_is_the_api_list():
    assert set(FUNCTIONS) == {
        "sin", "cos", "tan", "asin", "acos", "atan", "sinh", "cosh", "tanh", "sqrt", "exp", "pow", "ln", "log",
        "floor", "ceil", "round", "abs", "sign", "max", "min", "random", "if", "and", "or", "not",
    }


# -- names -------------------------------------------------------------------------


def test_names_resolve_through_the_lookup():
    names = {"width": Quantity(50.8, LENGTH), "n": Quantity(4.0), "tilt": Quantity(30.0, ANGLE)}
    assert mm("width / 2", names) == pytest.approx(25.4)
    assert mm("width / n", names) == pytest.approx(12.7)
    assert evaluate("tilt * 2", names).angle_deg() == 60.0
    assert evaluate("sin(tilt) * width", names) == Quantity(pytest.approx(25.4), LENGTH)
    assert names_in("width / n + sin(tilt) + PI") == {"width", "n", "tilt"}
    assert names_in("40") == set()


def test_a_plain_float_from_the_lookup_is_a_length_in_millimetres():
    assert evaluate("L + 1", {"L": 40.0}) == Quantity(41.0, LENGTH)


def test_unknown_name_is_a_plain_message():
    with pytest.raises(ExpressionError, match="width is not a parameter or dimension name"):
        evaluate("width / 2")
    with pytest.raises(ExpressionError, match="d9 is not a parameter or dimension name"):
        evaluate("d9", {"d1": Quantity(1.0, LENGTH)})


# -- assignments and names -------------------------------------------------------------


def test_split_assignment():
    assert split_assignment("width=2 in") == ("width", "2 in")
    assert split_assignment("  width = d1 / 2 ") == ("width", "d1 / 2")
    assert split_assignment("40") is None
    assert split_assignment("width == 2") is None
    assert split_assignment("2 = 3") is None


def test_check_name():
    for name in ("width", "d1", "_x", "a$b", "Hole_2"):
        check_name(name)
    for name, message in (("2x", "not a valid name"), ("my width", "not a valid name"), ("mm", "is a unit"), ("PI", "is a constant"), ("sin", "is a function"), ("", "not a valid name")):
        with pytest.raises(ExpressionError, match=message):
            check_name(name)


# -- syntax errors ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "text, message",
    [
        ("", "Nothing to evaluate"), ("   ", "Nothing to evaluate"), ("2 +", "ends too early"), ("* 2", "A number or name is missing before '\\*'"),
        ("(2 + 3", "Missing '\\)'"), ("2 + 3)", "Unexpected '\\)' at position 6"), ("2 3", "Unexpected '3' at position 3"),
        ("2 # 3", "Unexpected character '#' at position 3"), ("sin(", "ends too early"), ("max(1;", "ends too early"),
    ],
)
def test_syntax_errors_are_plain_english(text, message):
    with pytest.raises(ExpressionError, match=message):
        evaluate(text)


def test_parse_gives_a_tree_that_evaluates_like_the_text():
    tree = parse("2 * (width + 1 in)")
    assert evaluate(tree, {"width": Quantity(10.0, LENGTH)}) == Quantity(pytest.approx(70.8), LENGTH)


def test_no_finite_value_is_refused():
    with pytest.raises(ExpressionError, match="Cannot compute"):
        evaluate("10 ^ 400 ^ 2")
    with pytest.raises(ExpressionError, match="exp cannot be computed"):
        evaluate("exp(1000)")


def test_format_number():
    assert format_number(40.0) == "40"
    assert format_number(25.4) == "25.4"
    assert format_number(1 / 3) == "0.333"
    assert format_number(-0.0001) == "0"
    assert format_number(2.5, 0) == "2"
