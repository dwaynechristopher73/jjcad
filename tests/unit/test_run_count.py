"""``tools/run_count.py`` (chunk 6 item B3): a split run's count is the sum of its two jobs' summary lines, read
from a saved log excerpt (the shape ``gh run view <id> --log`` prints: job, step, timestamp, text)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("run_count", REPO / "tools" / "run_count.py")
run_count = importlib.util.module_from_spec(spec)
sys.modules["run_count"] = run_count
spec.loader.exec_module(run_count)

SPLIT_LOG = """headless\tRun the headless tests\t2026-10-29T12:01:10.1000000Z tests/unit/test_units.py::test_inch_round_trip_is_exact_to_a_micron PASSED [100%]
headless\tRun the headless tests\t2026-10-29T12:01:10.2000000Z ======================= 1142 passed in 131.25s (0:02:11) =======================
ui\tRun the UI tests\t2026-10-29T12:12:40.3000000Z tests/ui/test_viewer.py::test_fit_all PASSED [100%]
ui\tRun the UI tests\t2026-10-29T12:12:40.4000000Z ================= 1 failed, 400 passed in 760.08s (0:12:40) =================
"""
ONE_JOB_LOG = "test\tRun the tests\t2026-10-29T10:50:38.9896545Z ====================== 1536 passed in 1177.64s (0:19:37) ======================\n"


def test_a_split_runs_count_is_the_sum_of_both_jobs_lines():
    counts = run_count.count_lines(SPLIT_LOG)
    assert [(c.job, c.passed, c.seconds, c.failed) for c in counts] == [("headless", 1142, 131.25, 0), ("ui", 400, 760.08, 1)]
    assert run_count.describe(counts) == "1542 passed (headless 1142 in 131.25 s, ui 400 in 760.08 s)"
    one = run_count.count_lines(ONE_JOB_LOG)
    assert run_count.describe(one) == "1536 passed in 1177.64 s"


def test_a_push_whose_ui_job_was_skipped_counts_its_headless_line_and_names_the_skip():
    """Decision 153: a push that is not a hand-off or a red run's fix skips the ui job; its count is the headless line."""
    headless_only = run_count.count_lines(SPLIT_LOG.split("ui\t", 1)[0])
    assert run_count.describe(headless_only) == "1142 passed in 131.25 s"
    jobs = [{"name": "headless", "conclusion": "success"}, {"name": "ui", "conclusion": "skipped"}]
    assert run_count.skipped_jobs(jobs) == ["ui"]
    assert run_count.skipped_jobs([{"name": "headless", "conclusion": "success"}, {"name": "ui", "conclusion": "failure"}]) == []


def test_a_digest_run_is_refused_as_no_shas_run(monkeypatch, capsys):
    """Decision 235 (item M-I): an upstream-digest run counts no tests and is no sha's run; nothing past it is read."""

    def gh(*args):
        if args[:2] == ("run", "view") and "--json" in args:
            return '{"jobs": [{"name": "digest", "conclusion": "success"}], "workflowName": "upstream-digest"}'
        raise AssertionError(f"read past the refusal: {args}")

    monkeypatch.setattr(run_count, "gh", gh)
    assert run_count.main(["42"]) == 1
    assert "belongs to the upstream-digest workflow, not tests" in capsys.readouterr().out
