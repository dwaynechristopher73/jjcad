"""SVG reading (Phase 2 chunk 6 item X6; the SPEC's X6; decisions 161 and 162; Confirm rows DX14, DX18): the committed
files other programs write, every path command absolute and relative, every transform, the size from width, height
and viewBox, Y flipped, what is skipped and counted, and the plain sentences for a file that cannot be read."""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from jjcad.core.sketch.imported import ImportFileError, place
from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.svg import read_svg
from jjcad.core.sketch.transform import Similarity

DATA = Path(__file__).resolve().parents[2] / "data"


def svg(tmp_path: Path, body: str, frame: str = 'width="100mm" height="100mm" viewBox="0 0 100 100"', name: str = "t.svg") -> Path:
    path = tmp_path / name
    path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" {frame}>{body}</svg>', encoding="utf-8")
    return path


def kinds(drawing) -> list[str]:
    return sorted(e.type for e in drawing.entities)


def flat(points) -> list[float]:
    return [c for p in points for c in p]


def ends(e) -> set[tuple[float, float]]:
    return {tuple(round(c, 9) for c in e.start), tuple(round(c, 9) for c in e.end)}


def test_an_inkscape_file_in_millimetres_reads_at_its_size_y_up_with_its_layers_and_its_text_counted():
    drawing = read_svg(DATA / "inkscape_mm.svg")
    assert drawing.unit == "mm" and drawing.layer_names() == ["Outline", "Details"]
    assert kinds(drawing) == ["arc", "bspline", "bspline", "bspline", "bspline", "circle", "ellipse"] + ["line"] * 13
    outline = [e for e, layer in zip(drawing.entities, drawing.layers) if layer == "Outline"][:4]  # "m 10,10 h 80 v 40 h -80 z"
    assert [ends(e) for e in outline] == [{(10, -10), (90, -10)}, {(90, -10), (90, -50)}, {(90, -50), (10, -50)}, {(10, -50), (10, -10)}]
    triangle = [e for e, layer in zip(drawing.entities, drawing.layers) if layer == "Outline"][4:]  # under matrix(0.5,0,0,0.5,50,30)
    assert {p for e in triangle for p in ends(e)} == {(45, -25), (55, -25), (55, -35)}
    (arc,) = [e for e in drawing.entities if e.type == "arc"]  # "A 10,10 0 0 1 80,20": over the top, seen Y up
    assert arc.center == pytest.approx((70, -20)) and arc.radius == pytest.approx(10)
    mid = (arc.start_angle + arc.end_angle) / 2
    assert (arc.center[0] + 10 * math.cos(mid), arc.center[1] + 10 * math.sin(mid)) == pytest.approx((70, -10))
    cubic = [e for e in drawing.entities if e.type == "bspline" and e.degree == 3]
    assert flat(cubic[1].poles) == pytest.approx(flat([(30, -40), (35, -50), (40, -50), (45, -40)]))  # S reflects C's second control point
    quad = [e for e in drawing.entities if e.type == "bspline" and e.degree == 2]
    assert flat(quad[1].poles) == pytest.approx(flat([(25, -20), (30, -28), (35, -20)]))  # t reflects q's control point
    assert drawing.skipped_message() == "Skipped 1 text in inkscape_mm.svg: only sketch geometry is inserted."


def test_a_pixel_file_reads_at_96_to_the_inch_rounds_its_corners_and_keeps_a_damaged_path_up_to_the_damage():
    drawing = read_svg(DATA / "pixels.svg")
    frame = drawing.entities[:4]
    assert {p for e in frame for p in ends(e)} == {(0, 0), (25.4, 0), (25.4, -12.7), (0, -12.7)}  # 96 x 48 px
    arcs = [e for e in drawing.entities if e.type == "arc"]
    assert len(arcs) == 4 and all(a.radius == pytest.approx(8 * 25.4 / 96) for a in arcs)  # rx 8 px, ry the same
    (circle,) = [e for e in drawing.entities if e.type == "circle"]
    assert circle.center == pytest.approx((72 * 25.4 / 96, -24 * 25.4 / 96)) and circle.radius == pytest.approx(6.35)
    assert ends(drawing.entities[-1]) == {(15.875, round(-4 * 25.4 / 96, 9)), (round(70 * 25.4 / 96, 9), round(-4 * 25.4 / 96, 9))}
    assert drawing.notes == ["1 path in pixels.svg had damaged data: the part before the damage was read."]
    assert drawing.skipped_message() == "Skipped 1 image in pixels.svg: only sketch geometry is inserted."


def test_nested_transforms_use_and_symbols_land_where_the_w3c_puts_them():
    drawing = read_svg(DATA / "nested.svg")  # 2 in wide over a 200-unit viewBox: 0.254 mm a unit
    u = 0.254
    holes = [e for e in drawing.entities if e.type == "circle"]
    assert [h.center for h in holes] == [pytest.approx((20 * u, -20 * u)), pytest.approx((40 * u, -30 * u))]  # the second turned 90 about (40, 20)
    assert all(h.radius == pytest.approx(10 * u) for h in holes)  # the symbol's viewBox -1 -1 2 2 in a 20-unit viewport
    tabs = [e for e in drawing.entities if e.type == "line"][:2]  # use of a group holding a use, at (100, 80)
    assert [ends(t) for t in tabs] == [
        {(round(100 * u, 9), round(-80 * u, 9)), (round(110 * u, 9), round(-80 * u, 9))},
        {(round(100 * u, 9), round(-85 * u, 9)), (round(110 * u, 9), round(-85 * u, 9))},
    ]
    (ellipse,) = [e for e in drawing.entities if e.type == "ellipse"]  # a circle of radius 10 under scale(2, 1)
    assert (ellipse.major, ellipse.minor) == pytest.approx((20 * u, 10 * u)) and math.sin(ellipse.angle) == pytest.approx(0, abs=1e-12)
    (skewed,) = [e for e in drawing.entities if e.type == "ellipse_arc"]  # an arc under skewX(30)
    shear = math.tan(math.radians(30))
    assert {tuple(round(c, 9) for c in skewed.at(t)) for t in (skewed.start_param, skewed.end_param)} == {
        (round(20 * u, 9), round(-70 * u, 9)),
        (round(40 * u, 9), round(-70 * u, 9)),
    }
    top = skewed.at((skewed.start_param + skewed.end_param) / 2)  # the half circle's top, (10, -10) skewed: (10 - 10 tan 30, -10)
    assert top == pytest.approx(((20 + 10 - 10 * shear) * u, -(70 - 10) * u))
    box = [e for e in drawing.entities if e.type == "line"][2:]  # the nested svg's 10 x 10 viewBox in a 40-unit viewport at (120, 50)
    assert {p for e in box for p in ends(e)} == {(round(x * u, 9), round(-y * u, 9)) for x in (120, 160) for y in (50, 90)}
    assert drawing.skipped_message() == "Skipped 1 foreignObject element in nested.svg: only sketch geometry is inserted."


@pytest.mark.parametrize(
    "absolute, relative",
    [
        ("M 10 10 L 30 10 H 40 V 30 Z", "m 10 10 l 20 0 h 10 v 20 z"),
        ("M 10 10 C 20 0 30 0 40 10 S 60 20 70 10", "m 10 10 c 10 -10 20 -10 30 0 s 20 10 30 0"),
        ("M 10 10 Q 20 0 30 10 T 50 10", "m 10 10 q 10 -10 20 0 t 20 0"),
        ("M 10 10 A 10 5 30 1 0 30 20", "m 10 10 a 10 5 30 1 0 20 10"),
        ("M10,10L30,10L30,-20", "M1e1 10l20 0 0-30"),  # separators left out where the grammar allows, an exponent
        ("M 10 10 A 5 5 0 1 1 20 10", "M10 10a5 5 0 1110 0"),  # the arc flags packed against the next number
    ],
)
def test_each_path_command_absolute_and_relative_draws_the_same(tmp_path, absolute, relative):
    a = read_svg(svg(tmp_path, f'<path d="{absolute}"/>', name="a.svg"))
    r = read_svg(svg(tmp_path, f'<path d="{relative}"/>', name="r.svg"))
    assert kinds(a) == kinds(r) and len(a.entities) >= 1 and not a.notes and not r.notes
    for x, y in zip(a.entities, r.entities):
        assert geometry(x) == pytest.approx(geometry(y))


def geometry(e) -> list[float]:
    """An entity's numbers, flattened, for an approximate comparison."""
    out: list[float] = []
    for key, value in e.to_dict().items():
        if key in ("id", "type", "linetype"):
            continue
        for item in value if isinstance(value, list) else [value]:
            out += list(item) if isinstance(item, (list, tuple)) else [float(item)]
    return out


def test_every_transform_and_the_viewbox_aspect_rules(tmp_path):
    line = '<line x1="0" y1="0" x2="10" y2="0" transform="{}"/>'
    cases = {
        "translate(5 6)": {(5, -6), (15, -6)},
        "scale(2 3)": {(0, 0), (20, 0)},
        "rotate(90)": {(0, 0), (0, -10)},
        "rotate(90 10 0)": {(10, 10), (10, 0)},  # (0, 0) turns to (10, -10) with the file's Y down: (10, 10) here
        "skewY(45)": {(0, 0), (10, -10)},
        "matrix(1 0 0 1 2 3)": {(2, -3), (12, -3)},
        "translate(10) rotate(180)": {(10, 0), (0, 0)},
    }
    for transform, expected in cases.items():
        (got,) = read_svg(svg(tmp_path, line.format(transform))).entities
        assert ends(got) == {tuple(round(c, 9) for c in p) for p in expected}, transform
    # a 100 x 50 viewBox in a 200 x 200 mm viewport: xMidYMid meet scales by 2 and centres it down the page; none stretches
    meet = read_svg(svg(tmp_path, '<line x1="0" y1="0" x2="100" y2="50"/>', 'width="200mm" height="200mm" viewBox="0 0 100 50"'))
    assert ends(meet.entities[0]) == {(0, -50), (200, -150)}
    stretch = read_svg(svg(tmp_path, '<line x1="0" y1="0" x2="100" y2="50"/>', 'width="200mm" height="200mm" viewBox="0 0 100 50" preserveAspectRatio="none"'))
    assert ends(stretch.entities[0]) == {(0, 0), (200, -200)}
    for size in ("1in", "2.54cm", "25.4mm", "72pt", "6pc", "101.6Q", "96px", "96"):  # an inch each; no unit is pixels (decision 162)
        one = read_svg(svg(tmp_path, '<line x1="0" y1="0" x2="1" y2="0"/>', f'width="{size}" height="{size}" viewBox="0 0 1 1"'))
        assert ends(one.entities[0]) == {(0, 0), (25.4, 0)}, size


def test_what_cannot_be_read_is_refused_in_a_sentence_or_counted(tmp_path):
    with pytest.raises(ImportFileError, match=r"^malformed\.svg could not be read: it is not an SVG file, or it is damaged\.$"):
        read_svg(DATA / "malformed.svg")
    html = tmp_path / "page.svg"
    html.write_text("<html><body/></html>", encoding="utf-8")
    with pytest.raises(ImportFileError, match="it is not an SVG file"):
        read_svg(html)
    bomb = tmp_path / "laughs.svg"  # the billion laughs: the reader's own count stops the expansion (item E15), before expat's does
    entities = '<!ENTITY a "aaaaaaaaaa">' + "".join(f'<!ENTITY {chr(98 + i)} "{("&" + chr(97 + i) + ";") * 10}">' for i in range(9))
    bomb.write_text(f'<!DOCTYPE svg [{entities}]><svg xmlns="http://www.w3.org/2000/svg"><text>&j;</text></svg>', encoding="utf-8")
    with pytest.raises(ImportFileError, match=r"^laughs\.svg was not read: its entities grow it past 10 times its own size, which no drawing needs\.$"):
        read_svg(bomb)
    with pytest.raises(ImportFileError, match="does not exist"):
        read_svg(tmp_path / "missing.svg")
    odd = read_svg(
        svg(
            tmp_path, '<rect x="10%" y="0" width="5" height="5"/><use href="#nowhere"/><line x1="0" y1="0" x2="5" y2="0" transform="wobble(3)"/><circle r="2"/>'
        )
    )
    assert len(odd.entities) == 1 and odd.skipped_message() == "Skipped 3 elements that could not be read in t.svg: only sketch geometry is inserted."
    loop = read_svg(svg(tmp_path, '<g id="a"><line x1="0" y1="0" x2="5" y2="0"/><use href="#a" y="1"/></g>'))  # a use inside what it uses
    assert len(loop.entities) == 1 and loop.skipped == {"unreadable": 1}  # the W3C's circular reference: the use draws nothing
    pair = read_svg(svg(tmp_path, '<defs><g id="b"><use href="#c"/></g><g id="c"><use href="#b"/></g></defs><use href="#b"/>'))
    assert not pair.entities and pair.skipped == {"unreadable": 1}  # two groups using each other


ILLUSTRATOR = """<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd" [
  <!ENTITY ns_ai "http://ns.adobe.com/AdobeIllustrator/10.0/">
  <!ENTITY ns_graphs "http://ns.adobe.com/Graphs/1.0/">
]>
<svg version="1.1" xmlns="http://www.w3.org/2000/svg" xmlns:i="&ns_ai;" xmlns:graph="&ns_graphs;" width="20mm" height="10mm" viewBox="0 0 20 10">
  <switch>
    <foreignObject requiredExtensions="&ns_ai;" x="0" y="0" width="1" height="1"><i:pgfRef xlink:href="#adobe_illustrator_pgf" xmlns:xlink="http://www.w3.org/1999/xlink"/></foreignObject>
    <g i:extraneous="self"><rect x="0" y="0" width="20" height="10"/></g>
  </switch>
  <switch><g systemLanguage="fr"><circle cx="5" cy="5" r="1"/></g><g systemLanguage="en-GB, de"><circle cx="15" cy="5" r="2"/></g><g><line x1="0" y1="0" x2="1" y2="1"/></g></switch>
</svg>
"""


def test_an_illustrator_file_with_its_entities_and_switches_draws_the_first_child_whose_conditions_hold(tmp_path):
    path = tmp_path / "illustrator.svg"
    path.write_text(ILLUSTRATOR, encoding="utf-8")
    drawing = read_svg(path)
    assert kinds(drawing) == ["circle", "line", "line", "line", "line"] and not drawing.skipped  # the rect, the English circle
    (circle,) = [e for e in drawing.entities if e.type == "circle"]
    assert circle.center == pytest.approx((15, -5)) and circle.radius == pytest.approx(2)


@pytest.mark.parametrize(
    "d, centre, sweep_deg, middle",
    [
        ("M 0 0 A 10 10 0 0 1 10 10", (0, -10), 90, (10 * math.sin(math.pi / 4), -10 + 10 * math.cos(math.pi / 4))),  # the small arc
        ("M 0 0 A 10 10 0 1 1 10 10", (10, 0), 270, (10 + 10 * math.cos(math.pi / 4), 10 * math.sin(math.pi / 4))),  # the large one
    ],
)
def test_an_arc_takes_the_centre_and_side_its_flags_give(tmp_path, d, centre, sweep_deg, middle):
    (arc,) = read_svg(svg(tmp_path, f'<path d="{d}"/>')).entities  # F.6.5 by hand; Y flipped
    assert arc.type == "arc" and arc.center == pytest.approx(centre) and arc.radius == pytest.approx(10)
    assert math.degrees(arc.end_angle - arc.start_angle) == pytest.approx(sweep_deg)
    mid = (arc.start_angle + arc.end_angle) / 2
    assert (arc.center[0] + 10 * math.cos(mid), arc.center[1] + 10 * math.sin(mid)) == pytest.approx(middle)


def test_a_turned_elliptical_arc_takes_its_centre_axes_and_side(tmp_path):
    # rx 20 along the file's +Y (a 90 degree turn), ry 10: centre (0, 0), from t = 0 at (0, 20) to t = 90 degrees at (-10, 0),
    # positive-angle, small: p(t) = (-10 sin t, 20 cos t), so the middle is (-10 sin 45, 20 cos 45) in the file
    (arc,) = read_svg(svg(tmp_path, '<path d="M 0 20 A 20 10 90 0 1 -10 0"/>')).entities
    assert arc.type == "ellipse_arc" and arc.center == pytest.approx((0, 0), abs=1e-9)
    assert (arc.major, arc.minor) == pytest.approx((20, 10)) and abs(math.sin(arc.angle)) == pytest.approx(1)
    assert {tuple(round(c, 9) for c in arc.at(t)) for t in (arc.start_param, arc.end_param)} == {(0, -20), (-10, 0)}
    assert arc.at((arc.start_param + arc.end_param) / 2) == pytest.approx((-10 * math.sin(math.pi / 4), -20 * math.cos(math.pi / 4)))


def test_sizes_fill_their_viewport_when_not_given_and_one_root_size_takes_the_viewbox_ratio(tmp_path):
    symbol = '<symbol id="s" viewBox="0 0 10 10"><line x1="0" y1="0" x2="10" y2="0"/></symbol>'
    whole = read_svg(svg(tmp_path, symbol + '<use href="#s"/>'))  # no width or height: 100 % of the 100 mm viewport
    assert ends(whole.entities[0]) == {(0, 0), (100, 0)}
    half = read_svg(svg(tmp_path, symbol + '<use href="#s" width="50%" height="50%"/>'))
    assert ends(half.entities[0]) == {(0, 0), (50, 0)}
    one = read_svg(svg(tmp_path, '<line x1="0" y1="0" x2="100" y2="0"/>', 'width="100mm" viewBox="0 0 100 50"'))  # no height
    assert ends(one.entities[0]) == {(0, 0), (100, 0)}
    deferred = read_svg(
        svg(tmp_path, '<line x1="0" y1="0" x2="100" y2="50"/>', 'width="200mm" height="200mm" viewBox="0 0 100 50" preserveAspectRatio="defer none"')
    )
    assert ends(deferred.entities[0]) == {(0, 0), (200, -200)}


def test_a_viewport_of_no_known_size_keeps_its_own_and_test_attributes_hide_what_fails_inside_a_switch_or_not(tmp_path):
    bare = tmp_path / "bare.svg"  # no viewBox and no size on the root: a symbol used with no size keeps its viewBox's
    bare.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg"><symbol id="s" viewBox="0 0 10 10"><line x1="0" y1="0" x2="10" y2="0"/></symbol><use href="#s"/></svg>',
        encoding="utf-8",
    )
    drawing = read_svg(bare)
    assert len(drawing.entities) == 1 and ends(drawing.entities[0]) == {(0, 0), (round(10 * 25.4 / 96, 9), 0)} and not drawing.skipped
    tests = read_svg(svg(tmp_path, '<g><circle systemLanguage="fr" r="1"/><circle r="2"/></g><switch><title>a</title><desc>b</desc><circle r="3"/></switch>'))
    assert sorted(e.radius for e in tests.entities) == [2, 3]  # the French circle hidden outside a switch; the title is never the switch's pick


def test_the_w3c_error_rules_a_path_without_a_move_an_arc_to_its_own_start_one_id_twice_and_a_file_that_cannot_be_opened(tmp_path, monkeypatch):
    no_move = read_svg(svg(tmp_path, '<path d="L 10 10 L 20 0"/>'))
    assert not no_move.entities and no_move.notes == ["1 path in t.svg had damaged data: the part before the damage was read."]
    still = read_svg(svg(tmp_path, '<path d="M 5 5 A 3 3 0 0 1 5 5 L 9 5"/>'))
    assert kinds(still) == ["line"] and not still.skipped  # the arc omitted, uncounted
    twice = read_svg(svg(tmp_path, '<defs><line id="a" x1="0" y1="0" x2="1" y2="0"/><line id="a" x1="0" y1="0" x2="2" y2="0"/></defs><use href="#a"/>'))
    assert ends(twice.entities[0]) == {(0, 0), (1, 0)}  # the first of the two, as browsers take it

    def refuse(_self):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(Path, "read_bytes", refuse)
    with pytest.raises(ImportFileError, match=r"^locked\.svg could not be read: Permission denied\.$"):
        read_svg(svg(tmp_path, "", name="locked.svg"))


def test_read_geometry_places_fixed_and_joined_as_x3_does():
    sketch = Sketch()
    made = place(sketch, read_svg(DATA / "inkscape_mm.svg"), Similarity())
    fixes = [c for c in sketch.constraints.values() if c.type == "fix"]
    joints = [c for c in sketch.constraints.values() if c.type == "coincident" and not c.badge]
    assert len(fixes) == len(made) == 20 and len(joints) >= 4 + 3 + 1 + 1 + 1 + 2  # the outline, the triangle, the S and T joins, the polylines
