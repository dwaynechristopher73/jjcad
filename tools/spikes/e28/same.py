"""E28: the split as it was (.gate/pp75-keep) and as it is, on random drawings: the same regions, holes, keys and nodes."""

import importlib.util
import math
import random
import sys

sys.path.insert(0, "C:/Users/dwayn/Documents/jjcad")
from jjcad.core.sketch import profiles, regions  # noqa: E402
from jjcad.core.sketch.model import Sketch  # noqa: E402


def load(name):
    spec = importlib.util.spec_from_file_location(name, f"C:/Users/dwayn/Documents/jjcad/.gate/pp75-keep/{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


old_regions, old_profiles = load("regions-before"), load("profiles-before")


def drawing(rng):
    s = Sketch({"kind": "origin", "name": "XY"})
    grid = rng.random() < 0.5  # places on a grid: ends that meet, curves that overlap and touch

    def at(reach=50):
        x, y = rng.uniform(-reach, reach), rng.uniform(-reach, reach)
        return (round(x / 5) * 5.0, round(y / 5) * 5.0) if grid else (x, y)

    for _ in range(rng.randint(1, 45)):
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


differ = holes = total = 0
for seed in range(int(sys.argv[1]), int(sys.argv[2])):
    s = drawing(random.Random(seed))
    a, b = old_regions.regions(s), regions.regions(s)
    holes += sum(len(r.holes) for r in b)
    total += len(b)
    same = told(a) == told(b) and old_regions.profile_keys(a) == regions.profile_keys(b) and old_profiles._node_groups(s) == profiles._node_groups(s)
    if not same:
        differ += 1
        print("seed", seed, len(a), len(b), told(a) == told(b), old_profiles._node_groups(s) == profiles._node_groups(s))
print(f"{int(sys.argv[2]) - int(sys.argv[1])} drawings, {total:,} regions, {holes:,} holes: {differ} differ")
