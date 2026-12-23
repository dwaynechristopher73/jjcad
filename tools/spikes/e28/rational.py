"""PP79 (S356 (9), Mr. Hamilton's J6): a DXF of rational splines in model space, by its size on the disk.

rational.py <megabytes>: quarter circles as rational splines of degree 2 (three control points, the middle one's weight
half the root of two), each approximated within a millionth of a millimetre as it is read. Timed: the read on this thread, as a
typed command makes it (``read_dxf``), and the dialog's by its worker (``sketch.read``), with that worker's memory; beside
them the same count of plain arcs, so what the splines add is told from what any file that size costs."""

import math
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, "C:/Users/dwayn/Documents/jjcad")
import ezdxf  # noqa: E402

from jjcad.core.jobs import Jobs  # noqa: E402
from jjcad.core.sketch.dxf import read_dxf  # noqa: E402

megabytes = float(sys.argv[1])
HALF = math.sqrt(0.5)


def spline(space, n):
    x, y, r = 12.0 * (n % 200), 12.0 * (n // 200), 5.0
    made = space.add_spline(degree=2)
    made.control_points = [(x + r, y, 0), (x + r, y + r, 0), (x, y + r, 0)]
    made.knots = [0, 0, 0, 1, 1, 1]
    made.weights = [1, HALF, 1]


def arc(space, n):
    space.add_arc((12.0 * (n % 200), 12.0 * (n // 200)), 5.0, 0, 90)


def written(path, add, count):
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4
    space = doc.modelspace()
    for n in range(count):
        add(space, n)
    doc.saveas(path)
    return path.stat().st_size / 1e6


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    folder = Path(folder)
    few = written(folder / "few.dxf", spline, 1000) - written(folder / "none.dxf", spline, 0)
    count = int(1000 * megabytes / few)
    for name, add in (("rational splines", spline), ("arcs", arc)):
        path = folder / f"{name.split()[0]}.dxf"
        size = written(path, add, count)
        began = time.perf_counter()
        drawing = read_dxf(path)
        here = time.perf_counter() - began
        out = folder / f"{name.split()[0]}-out"
        out.mkdir()
        began = time.perf_counter()
        job = Jobs().start("sketch.read", {"reader": "dxf", "file": str(path), "out_dir": str(out)})
        job.wait(600)
        there = time.perf_counter() - began
        print(
            f"{size:6.1f} MB, {count:,} {name}: read here {here:.2f} s ({here / size:.2f} s a MB); by the dialog's worker {there:.2f} s, {job.state}, "
            f"{job.peak / 1e9:.2f} GB at its peak; {drawing.size:,} entities; {' '.join(drawing.notes)}",
            flush=True,
        )
