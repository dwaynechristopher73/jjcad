"""Chunk 6b item N21 (backlog P22 and P30; decisions 80, 127 and 212; reference 9.2: "one badge per entity near the
tangent point"), headless: each badge near what it ties. A Mirror's Symmetry badges on the mirror line stay inside its
length; a tangent circle's badges sit where it touches each line; a line's Tangent badge at its end is not stacked with
its middle's badges; two badges of different places do not cover each other; a badge keeps its side below a pixel a
millimetre (S54); a badge that would cross the canvas's edge goes to the curve's other side (decision 127)."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.badges import BADGE_HIT_PIXELS, BADGE_OFFSET, BADGE_STEP, badge_anchors, badge_rects, pick_badge
from tests.unit.sketch.test_selection import project


def centre(rect) -> tuple[float, float]:
    return ((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2)


def overlap(a, b) -> tuple[float, float]:
    return (min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1]))


def covering(rects) -> list[tuple[int, int]]:
    """The pairs of rectangles that overlap by more than a pixel each way."""
    return [(i, j) for i in range(len(rects)) for j in range(i + 1, len(rects)) if min(overlap(rects[i], rects[j])) > 1.0]


def mirrored(pairs: int, axis=((0.0, -20.0), (0.0, 20.0))) -> Sketch:
    """A mirror line and ``pairs`` short lines each tied to its copy by a Symmetry about it, as Mirror leaves them."""
    sketch = Sketch()
    line = sketch.add_line(*axis).id
    for i in range(pairs):
        y = -18.0 + 3.0 * i
        one = sketch.add_line((-30.0, y), (-10.0, y + 1.0)).id
        other = sketch.add_line((30.0, y), (10.0, y + 1.0)).id
        sketch.add_constraint("symmetric", [one, other, line])
    return sketch


def test_a_mirror_lines_symmetry_badges_stay_inside_its_length():
    """P30 (decision 212): a Mirror of twelve curves drew its twelve Symmetry badges in one column from the mirror
    line's middle past its end, 16 px apart on a line 160 px long. The column is centred on the line's middle and closed
    up to fit inside its length; each mirrored curve keeps its own badge beside it."""
    sketch = mirrored(12)
    rects = badge_rects(sketch, project)
    on_axis = [rect for anchor, rect in rects if anchor.place == "L1"]
    assert len(on_axis) == 12
    top, bottom = project(0.0, 20.0)[1], project(0.0, -20.0)[1]  # the line's ends on screen, y down
    assert all(top <= rect[1] and rect[3] <= bottom for rect in on_axis), (top, bottom, sorted(rect[1] for rect in on_axis))
    ys = sorted(centre(rect)[1] for rect in on_axis)
    assert (ys[0] + ys[-1]) / 2 == pytest.approx(project(0.0, 0.0)[1])  # centred on the line's middle
    steps = {round(b - a, 6) for a, b in zip(ys, ys[1:], strict=False)}
    assert len(steps) == 1 and 0 < steps.pop() < BADGE_STEP  # evenly, closer than a free stack's 16 px
    assert len({round(centre(rect)[0], 6) for rect in on_axis}) == 1  # one column, beside the line
    beside = [rect for anchor, rect in rects if anchor.place != "L1"]
    assert len(beside) == 24 and not covering(beside)  # each curve and each copy keeps its badge


def test_a_stack_that_fits_inside_its_lines_half_keeps_its_place():
    """Two badges on a line long enough stand as before N21: from its middle along it, 16 px apart."""
    sketch = mirrored(2, axis=((0.0, -40.0), (0.0, 40.0)))
    middle = project(0.0, 0.0)
    ys = sorted(centre(rect)[1] for anchor, rect in badge_rects(sketch, project) if anchor.place == "L1")
    assert ys == [pytest.approx(middle[1] - BADGE_STEP), pytest.approx(middle[1])]


def tangent_circle() -> Sketch:
    """A circle touching three lines, none through a shared point, as 3-Tangent Circle leaves it; no line's middle is
    its touch point."""
    sketch = Sketch()
    sketch.add_circle((0.0, 0.0), 10.0)  # C1
    sketch.add_line((-30.0, -10.0), (10.0, -10.0))  # L1: touches at (0, -10)
    sketch.add_line((10.0, -30.0), (10.0, 6.0))  # L2: touches at (10, 0)
    sketch.add_line((-4.0, 10.0), (30.0, 10.0))  # L3: touches at (0, 10)
    for line in ("L1", "L2", "L3"):
        sketch.add_constraint("tangent", [line, "C1"])
    return sketch


def test_a_tangent_circles_badges_sit_where_it_touches_each_line():
    """P22 (reference 9.2: one badge per entity near the tangent point): a 3-Tangent Circle's three badges stacked at
    the circle's rightmost point, and each line's sat at its middle. Both badges of each Tangent sit at the touch point,
    side by side."""
    sketch = tangent_circle()
    touch = {"K1": (0.0, -10.0), "K2": (10.0, 0.0), "K3": (0.0, 10.0)}
    anchors = badge_anchors(sketch)
    assert len(anchors) == 6
    for anchor in anchors:
        assert math.dist(anchor.at, touch[anchor.constraint_id]) < 1e-9, (anchor.constraint_id, anchor.place, anchor.at)
    rects = badge_rects(sketch, project)
    assert not covering([rect for _anchor, rect in rects])
    for anchor, rect in rects:
        at = project(*touch[anchor.constraint_id])
        assert math.dist(centre(rect), at) <= math.hypot(BADGE_OFFSET, BADGE_STEP) + 1e-6, (anchor.constraint_id, anchor.place)
    internal = Sketch()
    internal.add_circle((0.0, 0.0), 10.0)
    internal.add_circle((4.0, 0.0), 6.0)  # inside the first, touching it at (10, 0)
    internal.add_constraint("tangent", ["C1", "C2"])
    assert all(math.dist(anchor.at, (10.0, 0.0)) < 1e-9 for anchor in badge_anchors(internal))


def test_a_lines_tangent_badge_at_its_end_is_not_stacked_with_its_middles_badges():
    """A line carrying a Horizontal at its middle and a Tangent at its end: the Tangent's badge took the second slot
    of the line's one stack and stood 16 px along the line from the tangent point."""
    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (40.0, 0.0))  # L1
    sketch.add_arc((40.0, 10.0), 10.0, -math.pi / 2, 0.0)  # A1, starting at the line's end
    sketch.add_constraint("coincident", ["L1.end", "A1.start"], badge=False)
    sketch.add_constraint("horizontal", ["L1"])
    tangent = sketch.add_constraint("tangent", ["L1", "A1"]).id
    on_line = next(anchor for anchor in badge_anchors(sketch) if anchor.constraint_id == tangent and anchor.place == "L1")
    assert on_line.at == (40.0, 0.0) and on_line.slot == 0


def test_two_badges_of_different_places_do_not_cover_each_other():
    """Chunk 6b N16's note: a point-on-curve Coincident's badge lay half under the badge of the line it sits on. A
    badge that would cover one of another place moves along its own curve until it stands clear, and is picked there."""
    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (40.0, 0.0))  # L1
    sketch.add_line((20.0, 0.0), (20.0, 30.0))  # L2, its start on L1's middle
    sketch.add_constraint("horizontal", ["L1"])
    on = sketch.add_constraint("coincident", ["L2.start", "L1"]).id
    rects = badge_rects(sketch, project)
    assert len(rects) == 2 and not covering([rect for _anchor, rect in rects]), rects
    moved = next(rect for anchor, rect in rects if anchor.constraint_id == on)
    assert pick_badge(sketch, centre(moved), project) == on


def test_a_badge_keeps_its_side_below_a_pixel_a_millimetre():
    """S54: the curve's direction was read over one millimetre, which a projection in whole pixels reads as nothing
    below a pixel a millimetre, so a vertical line's badge went under its middle and not beside it."""

    def far_out(x: float, y: float) -> tuple[float, float]:  # 0.3 px a millimetre, in whole pixels
        return (round(500 + 0.3 * x), round(400 - 0.3 * y))

    sketch = Sketch()
    sketch.add_line((0.0, -200.0), (0.0, 200.0))
    sketch.add_constraint("vertical", ["L1"])
    ((_anchor, rect),) = badge_rects(sketch, far_out)
    middle = far_out(0.0, 0.0)
    assert centre(rect) == (pytest.approx(middle[0] + BADGE_OFFSET), pytest.approx(middle[1]))  # beside the line, level with its middle


def test_a_badge_that_would_cross_the_canvas_edge_goes_to_the_curves_other_side():
    """Decision 127 (golden sketch_curves: a slot's Equal badge clipped at the canvas's edge): a badge whose place is on
    the canvas but whose box would cross its edge stands on the curve's other side; one whose place is off the canvas
    keeps its side."""
    canvas = (0.0, 0.0, 1000.0, 800.0)
    low = Sketch()
    low.add_line((0.0, -98.0), (40.0, -98.0))  # 8 px above the canvas's foot
    low.add_constraint("horizontal", ["L1"])
    middle = project(20.0, -98.0)
    ((_a, free),) = badge_rects(low, project)
    assert centre(free) == (pytest.approx(middle[0]), pytest.approx(middle[1] + BADGE_OFFSET)) and free[3] > canvas[3]  # under the line, past the edge
    ((_a, kept),) = badge_rects(low, project, canvas)
    assert centre(kept) == (pytest.approx(middle[0]), pytest.approx(middle[1] - BADGE_OFFSET)) and kept[3] <= canvas[3]
    assert pick_badge(low, centre(kept), project, canvas) == "K1" and pick_badge(low, centre(free), project, canvas) is None
    off = Sketch()
    off.add_line((0.0, -110.0), (40.0, -110.0))  # 40 px under the canvas's foot
    off.add_constraint("horizontal", ["L1"])
    assert badge_rects(off, project, canvas) == badge_rects(off, project)
    assert BADGE_HIT_PIXELS == 16.0


def test_a_pair_at_a_touch_point_on_a_slanted_line_stands_close():
    """p2c6b step 25's first run: on a triangle's slanted side the circle's Tangent badge stood two 16 px steps along
    the side from the line's, 32 px away, as one step along a slanted line leaves two boxes overlapping. The step is the
    distance that clears them along that direction."""
    sketch = Sketch()
    sketch.add_circle((0.0, 0.0), 10.0)
    sketch.add_line((20.0, 0.0), (-10.0, 30.0 * math.sqrt(3) - 20.0 * math.sqrt(3)))  # through (5, 5 sqrt 3), square to the radius at 60 degrees
    sketch.add_constraint("tangent", ["L1", "C1"])
    (_a, one), (_b, other) = badge_rects(sketch, project)
    assert not covering([one, other])
    assert math.dist(centre(one), centre(other)) <= BADGE_HIT_PIXELS / math.cos(math.radians(30)) + 1e-6, math.dist(centre(one), centre(other))


def test_a_mirror_lines_badge_gives_way_inside_the_lines_length_only():
    """N21's review, major 1: copies close beside a short mirror line put their badges where its column stands, and a
    column badge giving way moved up to four steps along the line, past its end. The line's column is placed first, and
    a badge of a line never leaves the line's length to stand clear."""
    sketch = Sketch()
    line = sketch.add_line((0.0, -5.0), (0.0, 5.0)).id  # 40 px long
    for i in range(3):
        y = -4.0 + 4.0 * i
        one = sketch.add_line((-7.0, y), (-3.0, y)).id
        other = sketch.add_line((7.0, y), (3.0, y)).id  # its badge stands 14 px under its middle, 16 px right of the mirror line
        sketch.add_constraint("symmetric", [one, other, line])
    top, bottom = project(0.0, 5.0)[1], project(0.0, -5.0)[1]
    rects = badge_rects(sketch, project)
    on_axis = [rect for anchor, rect in rects if anchor.place == line]
    assert len(on_axis) == 3 and all(top <= rect[1] and rect[3] <= bottom for rect in on_axis), (top, bottom, on_axis)
    lone = Sketch()
    short = lone.add_line((0.0, 0.0), (6.0, 0.0)).id  # 24 px long
    lone.add_line((3.0, -3.5), (3.0, -10.0))  # its start 14 px under the short line's middle
    lone.add_constraint("vertical", ["L2"])
    lone.add_constraint("horizontal", [short])
    ((_a, kept),) = [(a, r) for a, r in badge_rects(lone, project) if a.place == short]
    assert project(0.0, 0.0)[0] <= kept[0] and kept[2] <= project(6.0, 0.0)[0], kept  # a lone badge too: beside its own line


@pytest.mark.timing
def test_placing_five_hundred_badges_takes_a_few_milliseconds():
    """N21's review, major 3: each badge was checked against every badge placed before it, on every paint and every
    pick. The placed badges are sorted into cells and a badge is checked against its neighbours only: 500 badges are
    placed within the limit, the faster of two runs (the tier keyed on CI, the figure printed every run)."""
    import os
    import time

    sketch = Sketch()
    for i in range(250):
        x, y = 12.0 * (i % 25), 9.0 * (i // 25)
        one = sketch.add_line((x, y), (x + 8.0, y + 1.0)).id
        other = sketch.add_line((x, y + 4.0), (x + 8.0, y + 5.0)).id
        sketch.add_constraint("parallel", [one, other])
    samples = []
    for _ in range(2):
        start = time.perf_counter()
        rects = badge_rects(sketch, project, (0.0, 0.0, 2000.0, 1200.0))
        samples.append(time.perf_counter() - start)
    assert len(rects) == 500 and not covering([rect for _anchor, rect in rects][:60])
    limit = 0.06 if os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI") else 0.012  # 4.0 ms on this PC; 21.5 ms before the cells
    print(
        f"\nbadge placement: 500 badges in {min(samples) * 1000:.1f} ms, the faster of 2 (slowest single sample {max(samples) * 1000:.1f} ms); limit {limit * 1000:.0f} ms"
    )
    assert min(samples) <= limit, f"placing 500 badges took {min(samples) * 1000:.1f} ms"


# -- chunk 6b item F21 (decision 282, Confirm row U54): an offset's badge stands clear of its dimension's text -----------


def offset_of_a_line_and_an_arc(length: float = 40.0):
    """A line from the origin along x joined to a quarter arc, offset by 8 mm: a chain with two curves and only one
    line, so the offset dimension and the offset badge both take the line and its copy (S148). Returns the sketch,
    the link's ID and the dimension's text rectangle as the painter would draw "8.00" (30 x 16 px on its middle)."""
    from jjcad.core.sketch.dimension_display import anchor_linear, text_position
    from jjcad.core.sketch.offset import offset_entities

    sketch = Sketch()
    line = sketch.add_line((0.0, 0.0), (length, 0.0))
    arc = sketch.add_arc((length, 10.0), 10.0, -math.pi / 2, 0.0)
    sketch.add_constraint("coincident", [f"{line.id}.end", f"{arc.id}.start"], badge=False)
    result = offset_entities(sketch, line.id, 8.0, 1)
    dimension = sketch.dimensions[result.dimension_id]
    tx, ty = project(*text_position(sketch, dimension, anchor_linear))
    return sketch, result.constraint_id, {dimension.id: (tx - 15.0, ty - 8.0, tx + 15.0, ty + 8.0)}


def offset_badge(sketch, link, texts=None):
    ((_anchor, rect),) = [(a, r) for a, r in badge_rects(sketch, project, None, texts) if a.constraint_id == link]
    return rect


def test_an_offset_badge_under_its_dimensions_text_moves_along_its_line_to_the_nearest_clear_place():
    sketch, link, texts = offset_of_a_line_and_an_arc()
    (text,) = texts.values()
    before = offset_badge(sketch, link)
    assert min(overlap(before, text)) > 1.0, (before, text)  # S148's finding: with no texts given the badge lies under the text
    after = offset_badge(sketch, link, texts)
    assert min(overlap(after, text)) <= 1.0, f"the offset badge {after} still lies under its dimension's text {text}"
    assert centre(after)[1] == pytest.approx(centre(before)[1]), "the badge left its line's direction"  # along the line (x on screen) only
    shift = abs(centre(after)[0] - centre(before)[0])
    assert 21.0 <= shift <= 26.0, f"the badge moved {shift} px: the nearest clear place is 22 px along (15 px of text and 8 of badge, a pixel of overlap allowed)"
    assert project(0.0, 0.0)[0] <= after[0] and after[2] <= project(40.0, 0.0)[0], f"the badge {after} left its line's length"
    x, y = centre(after)
    assert pick_badge(sketch, (x, y), project, None, texts) == link, "the badge is not picked where it is drawn"
    assert pick_badge(sketch, (centre(before)[0], centre(before)[1]), project, None, texts) is None, "the badge is still picked under the text"


def test_an_offset_badge_keeps_its_place_with_no_clear_place_on_its_line_and_with_its_dimension_gone():
    short, link, texts = offset_of_a_line_and_an_arc(length=6.0)  # 24 px of line: no place on it clear of 30 px of text
    assert offset_badge(short, link, texts) == offset_badge(short, link), "the badge left its line to clear the text"
    sketch, link, texts = offset_of_a_line_and_an_arc()
    before = offset_badge(sketch, link)
    assert offset_badge(sketch, link, {}) == before  # Show Dimensions off: no text is drawn, nothing to clear
    sketch.dimensions.clear()  # the dimension deleted (6.5): the badge is back at its own place whatever rectangles are passed
    assert offset_badge(sketch, link, texts) == before


def test_an_offset_badge_on_an_arc_moves_no_further_than_the_arc_reaches():
    """F21's review: a curved source bounds the move too. A lone quarter arc of 4 mm radius is 25 px long at this
    scale and its badge sits a quarter along it: a text dragged onto the badge leaves no clear place within the
    arc's reach, so the badge keeps its own place and is not sent 30 px away along the tangent."""
    from jjcad.core.sketch.offset import offset_entities

    sketch = Sketch()
    arc = sketch.add_arc((0.0, 0.0), 4.0, 0.0, math.pi / 2)
    result = offset_entities(sketch, arc.id, 8.0, 1)
    before = offset_badge(sketch, result.constraint_id)
    x, y = centre(before)
    texts = {result.dimension_id: (x - 15.0, y - 8.0, x + 15.0, y + 8.0)}  # the text dragged onto the badge
    assert offset_badge(sketch, result.constraint_id, texts) == before, "the badge left its arc to clear the text"
    long = Sketch()  # a 40 mm arc reaches far enough: the badge moves clear along it
    arc = long.add_arc((0.0, 0.0), 40.0, 0.0, math.pi / 2)
    result = offset_entities(long, arc.id, 8.0, 1)
    before = offset_badge(long, result.constraint_id)
    x, y = centre(before)
    text = (x - 15.0, y - 8.0, x + 15.0, y + 8.0)
    after = offset_badge(long, result.constraint_id, {result.dimension_id: text})
    assert min(overlap(after, text)) <= 1.0 and math.dist(centre(after), centre(before)) <= 40.0, (before, after)
