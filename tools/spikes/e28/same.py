"""E28: the split as it was (.gate/pp75-keep) and as it is, on random drawings: the same regions, holes, keys and nodes.

same.py <first seed> <last seed>: lines, circles and arcs within about 50 mm (session PP75's 12,000).
same.py <first seed> <last seed> mixed: splines, whole and cut ellipses and a text's outlines among them, each drawing as it
is, at a ten thousandth of its size or at a hundred thousand times it (session PP79, S356 (10)). ``same.out`` holds its output."""

import importlib.util
import math
import random
import sys
from collections import Counter

sys.path.insert(0, "C:/Users/dwayn/Documents/jjcad")
from jjcad.core.sketch import profiles, regions  # noqa: E402
from jjcad.core.sketch.model import Sketch, SketchError  # noqa: E402
from jjcad.core.sketch.transform import Similarity, transformed  # noqa: E402

MIXED = "mixed" in sys.argv[3:]
SIZES = (1.0, 1e-4, 1e5)


def load(name):
    spec = importlib.util.spec_from_file_location(name, f"C:/Users/dwayn/Documents/jjcad/.gate/pp75-keep/{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


old_regions, old_profiles = load("regions-before"), load("profiles-before")


def drawing(rng, few=1, many=45):
    s = Sketch({"kind": "origin", "name": "XY"})
    grid = rng.random() < 0.5  # places on a grid: ends that meet, curves that overlap and touch

    def at(reach=50):
        x, y = rng.uniform(-reach, reach), rng.uniform(-reach, reach)
        return (round(x / 5) * 5.0, round(y / 5) * 5.0) if grid else (x, y)

    for _ in range(rng.randint(few, many)):
        kind = rng.random()
        if kind < 0.3:
            a, b = at(), at()
            if math.dist(a, b) > 0.1:
                s.add_line(a, b)
        elif kind < 0.5:
            s.add_circle(at(), rng.choice([0.5, 1, 2, 5, 10, 20, 45]))
        elif kind < 0.6:
            s.add_arc(at(), rng.choice([1, 5, 12.5, 20]), rng.uniform(0, 3), rng.uniform(3.2, 6))
        elif kind < 0.8:  # a rectangle, and others inside it
            x, y = at()
            w, h = rng.choice([5, 10, 40]), rng.choice([5, 10, 40])
            for inset in range(rng.randint(1, 3)):
                d = inset * 0.9
                p = [(x + d, y + d), (x + w - d, y + d), (x + w - d, y + h - d), (x + d, y + h - d)]
                for a, b in zip(p, p[1:] + p[:1]):
                    s.add_line(a, b)
        else:  # a chain, open or closed on itself
            p = [at(30) for _ in range(rng.randint(2, 9))]
            if rng.random() < 0.3:
                p.append(p[0])
            for a, b in zip(p, p[1:]):
                if math.dist(a, b) > 0.1:
                    s.add_line(a, b)
    return s


def glyphs(folder=[]):
    """A page of letters drawn glyph by glyph, read once: its curves as a drawing holds them."""
    if not folder:
        import tempfile
        from pathlib import Path

        from jjcad.core.sketch.svg import read_svg
        from tests.unit.sketch.test_import_work_counted import glyph_text

        with tempfile.TemporaryDirectory() as kept:
            path = Path(kept) / "page.svg"
            path.write_text(glyph_text(12)[0], encoding="utf-8")
            folder.append(read_svg(path).entities)
    return folder[0]


def mixed(rng):
    """The drawing of lines, circles and arcs, fewer of them, with each other kind among them, at one of ``SIZES``."""
    s = drawing(rng, 1, 14)

    def at(reach=40):
        return (rng.uniform(-reach, reach), rng.uniform(-reach, reach))

    for _ in range(rng.randint(1, 5)):
        poles = [at() for _ in range(rng.randint(3, 4))]
        degree = len(poles) - 1
        s.add_bspline(poles, [0.0, 1.0], [degree + 1, degree + 1], degree)
    for _ in range(rng.randint(0, 2)):
        major = rng.uniform(4, 30)
        s.add_ellipse(at(), major, major * rng.uniform(0.2, 0.95), rng.uniform(0, 3))
    for _ in range(rng.randint(1, 4)):
        major, start = rng.uniform(4, 30), rng.uniform(0, 3)
        s.add_ellipse_arc(at(), major, major * rng.uniform(0.2, 0.95), rng.uniform(0, 3), start, start + rng.uniform(0.5, 5.5))
    if rng.random() < 0.3:
        move = Similarity(1.0, rng.uniform(0, 6), False, at(20))
        for entity in glyphs():
            s._add(transformed(entity, move, s.new_id(entity.type)))
    size = rng.choice(SIZES)
    if size == 1.0:
        return s, size
    scaled = Sketch({"kind": "origin", "name": "XY"})
    for entity in s.entities.values():
        scaled._add(transformed(entity, Similarity(size), entity.id))
    return scaled, size


def told(found):
    return [
        (
            r.area,
            r.polygon,
            [(e.entity_id, e.index, e.start, e.end) for e in r.boundary],
            r.hole_polygons,
            [[(e.entity_id, e.index, e.start, e.end) for e in h] for h in r.holes],
        )
        for r in found
    ]


def split(module, sketch):
    """The split's regions, or the words of its refusal: the two must refuse alike too."""
    try:
        return module.regions(sketch), None
    except (SketchError, ArithmeticError, RuntimeError, ValueError, KeyError) as exc:
        return [], f"{type(exc).__name__}: {exc}"


differ = holes = total = refused = 0
kinds, sizes = Counter(), Counter()
for seed in range(int(sys.argv[1]), int(sys.argv[2])):
    rng = random.Random(seed)
    s, size = mixed(rng) if MIXED else (drawing(rng), 1.0)
    (a, no), (b, why) = split(old_regions, s), split(regions, s)
    kinds.update(e.type for e in s.entities.values())
    sizes[size] += 1
    refused += why is not None
    holes += sum(len(r.holes) for r in b)
    total += len(b)
    same = no == why and told(a) == told(b) and old_regions.profile_keys(a) == regions.profile_keys(b) and old_profiles._node_groups(s) == profiles._node_groups(s)
    if not same:
        differ += 1
        print("seed", seed, "size", size, len(a), len(b), no, why, told(a) == told(b), old_profiles._node_groups(s) == profiles._node_groups(s))
print(
    f"seeds {sys.argv[1]} to {sys.argv[2]}{' mixed' if MIXED else ''}: {int(sys.argv[2]) - int(sys.argv[1])} drawings, {total:,} regions, {holes:,} holes, "
    f"{refused} refused by both alike: {differ} differ; curves {dict(sorted(kinds.items()))}; sizes {dict(sorted(sizes.items()))}"
)
