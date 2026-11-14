"""``tools/ui_durations.py`` (Phase 2.5 item M-Q): the timings file the hosted ui job's three shards are dealt out by.
The shards' recorded files merge into one table written as pytest-split writes it, and the committed file names at
least nine tenths of the UI tests pytest collects (a test it does not name is dealt out at the average duration)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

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


def test_the_committed_file_names_at_least_nine_tenths_of_the_collected_ui_tests():
    """Recorded on the runner by a manual run (``tools/ui_durations.py``'s first lines). The runner deselects the
    goldens its renderer profile does not match, so those are among the missing; the count is printed every run."""
    path = ui_durations.DURATIONS
    assert path.exists(), "tests/ui/.test_durations is missing: the hosted ui job's shards would be dealt out by count, not by time"
    durations = json.loads(path.read_text(encoding="utf-8"))
    assert durations and all(isinstance(seconds, (int, float)) and seconds >= 0 for seconds in durations.values()), "a duration is not a number of seconds"
    ids = ui_durations.collected()
    named, missing = ui_durations.coverage(ids, durations)
    print(f"the durations file names {named} of {len(ids)} collected UI tests; {len(missing)} missing (dealt out at the average)")
    assert named >= ui_durations.NEEDED * len(ids), (
        f"the durations file names only {named} of {len(ids)} collected UI tests: record it again (tools/ui_durations.py)"
    )


def test_a_run_with_a_shards_file_missing_is_refused(monkeypatch, tmp_path):
    """A shard whose upload failed would leave a third of the suite at the average: the merge wants all three files."""

    def download(args, check):
        assert args[:3] == ["gh", "run", "download"] and check
        for shard in (1, 3):
            (tmp_path / f"ui-durations-{shard}").mkdir()
            (tmp_path / f"ui-durations-{shard}" / ".test_durations").write_text('{"tests/ui/test_a.py::test_one": 1.0}', encoding="utf-8")

    monkeypatch.setattr(ui_durations.subprocess, "run", download)
    with pytest.raises(RuntimeError, match="2 of the 3 shards' files"):
        ui_durations.fetch("42", tmp_path)
