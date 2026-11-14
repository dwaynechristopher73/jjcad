"""``tools/ui_durations.py`` (Phase 2.5 item M-Q): the timings file the hosted ui job's three shards are dealt out by.
The shards' recorded files merge into one table written as pytest-split writes it."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("ui_durations", REPO / "tools" / "ui_durations.py")
ui_durations = importlib.util.module_from_spec(spec)
sys.modules["ui_durations"] = ui_durations
spec.loader.exec_module(ui_durations)


def test_three_shards_files_merge_into_one_sorted_table_keeping_the_longer_time(tmp_path):
    one = {"tests/ui/test_b.py::test_two": 2.5, "tests/ui/test_a.py::test_one": 4.0}
    two = {"tests/ui/test_c.py::test_three[case]": 0.25}
    three = {"tests/ui/test_a.py::test_one": 1.0}  # a test two files name (an earlier file carried along): the longer time stays
    merged = ui_durations.merge([one, two, three])
    assert list(merged) == ["tests/ui/test_a.py::test_one", "tests/ui/test_b.py::test_two", "tests/ui/test_c.py::test_three[case]"]
    assert merged["tests/ui/test_a.py::test_one"] == 4.0
    target = tmp_path / ".test_durations"
    ui_durations.write(merged, target)
    assert json.loads(target.read_text(encoding="utf-8")) == merged
    assert target.read_bytes().endswith(b"\n") and b"\r" not in target.read_bytes(), "the file is written with plain newlines on every machine"


def test_the_coverage_counts_the_collected_tests_the_file_names():
    ids = ["tests/ui/test_a.py::test_one", "tests/ui/test_a.py::test_new", "tests/ui/test_b.py::test_two"]
    named, missing = ui_durations.coverage(
        ids, {"tests/ui/test_a.py::test_one": 1.0, "tests/ui/test_b.py::test_two": 2.0, "tests/ui/test_gone.py::test_old": 3.0}
    )
    assert (named, missing) == (2, ["tests/ui/test_a.py::test_new"])
