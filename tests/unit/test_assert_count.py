"""Phase 2.5 item E20 (d): ``tools/assert_count.py`` counts what a source file checks about itself."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("assert_count", REPO / "tools" / "assert_count.py")
assert spec is not None and spec.loader is not None
assert_count = importlib.util.module_from_spec(spec)
sys.modules["assert_count"] = assert_count  # the module holds a dataclass (KB entry B14)
spec.loader.exec_module(assert_count)

SOURCE = """
import math
from OCP.BRepCheck import BRepCheck_Analyzer


def checked(x, shape):
    assert x > 0, "a length"
    if not math.isfinite(x):
        raise ValueError("not a number")
    try:
        return BRepCheck_Analyzer(shape).IsValid()
    except RuntimeError:
        raise


def plain(x):
    return x + 1


class Thing:
    def method(self):
        def inner():
            raise KeyError("gone")

        return inner
"""


def test_a_source_file_is_counted_by_kind_and_by_function():
    count = assert_count.count_source(SOURCE)
    assert (count.asserts, count.raises, count.reraises, count.finite, count.shape) == (1, 2, 1, 1, 1)
    # checked, plain, method (which holds inner's raise) and inner: only plain holds no check
    assert (count.functions, count.unchecked) == (4, 1)
    assert (count.files, count.lines) == (1, len(SOURCE.splitlines()))


def test_the_table_names_each_package_and_their_sum(tmp_path):
    for package, text in (("jjcad/core", SOURCE), ("jjcad/kernel", "def f():\n    return 1\n"), ("jjcad/solver", "")):
        (tmp_path / package).mkdir(parents=True)
        (tmp_path / package / "a.py").write_text(text, encoding="utf-8")
    rows = assert_count.table(tmp_path, files=True).splitlines()
    assert [row.split()[0] for row in rows[1:]] == ["jjcad/core", "a.py", "jjcad/kernel", "a.py", "jjcad/solver", "all"]
    assert rows[-1].split()[1:] == ["3", str(len(SOURCE.splitlines()) + 2), "1", "2", "1", "1", "1", "5", "2"]
