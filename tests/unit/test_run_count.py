"""``tools/run_count.py`` (chunk 6 item B3): a split run's count is the sum of its two jobs' summary lines, read
from a saved log excerpt (the shape ``gh run view <id> --log`` prints: job, step, timestamp, text)."""

from __future__ import annotations

import importlib.util
import json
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


# Run 819's order (the fault of the audit's a.3): the ui job's lines come before the headless job's in the log.
UI_FIRST_LOG = "".join(reversed(SPLIT_LOG.partition("ui\t")[0:1] + (SPLIT_LOG[SPLIT_LOG.index("ui\t") :],)))
SHARD_LOG = """ui (2)\tRun the UI tests\t2026-11-14T12:12:40.4000000Z ================= 245 passed, 6 deselected in 590.20s (0:09:50) =================
headless\tRun the headless tests\t2026-11-14T12:01:10.2000000Z ======================= 2052 passed in 380.86s (0:06:20) =======================
ui (3)\tRun the UI tests\t2026-11-14T12:12:50.4000000Z ================= 240 passed, 6 deselected in 600.50s (0:10:00) =================
ui (1)\tRun the UI tests\t2026-11-14T12:12:30.4000000Z ================= 250 passed, 6 deselected in 610.25s (0:10:10) =================
"""


def test_the_jobs_are_listed_in_one_fixed_order_whichever_the_log_lists_first():
    """``tools/verify_report.py`` reads "headless ..., ui ..."; two of three closing runs printed "ui ..., headless ..."."""
    assert UI_FIRST_LOG.startswith("ui\t") and "headless\t" in UI_FIRST_LOG
    counts = run_count.count_lines(UI_FIRST_LOG)
    assert [c.job for c in counts] == ["headless", "ui"]
    assert run_count.describe(counts) == "1542 passed (headless 1142 in 131.25 s, ui 400 in 760.08 s)"


def test_a_sharded_runs_count_is_the_headless_line_and_the_shards_sum_with_each_shards_line():
    """Item M-Q: three ui shards; the total, the ui sum and each shard's count, in shard order whatever the log's."""
    counts = run_count.count_lines(SHARD_LOG)
    assert [(c.job, c.passed, c.seconds) for c in counts] == [("headless", 2052, 380.86), ("ui (1)", 250, 610.25), ("ui (2)", 245, 590.2), ("ui (3)", 240, 600.5)]
    assert run_count.describe(counts) == "2787 passed (headless 2052 in 380.86 s, ui 735: shard 1 250 in 610.25 s, shard 2 245 in 590.2 s, shard 3 240 in 600.5 s)"
    assert run_count.ui_total(counts) == "ui: 735 passed in 3 shards (250 + 245 + 240)"
    assert run_count.ui_total(run_count.count_lines(SPLIT_LOG)) is None, "a one-job ui run has no shard line"


def test_a_shard_with_no_summary_line_is_named(monkeypatch, capsys):
    """A shard cut off before pytest's summary leaves no count: the tool names it and exits 1, never a short sum."""
    jobs = [{"name": "headless", "conclusion": "success"}, {"name": "ui (1)", "conclusion": "success"}, {"name": "ui (2)", "conclusion": "failure"}, {"name": "ui (3)", "conclusion": "success"}, {"name": "ui-gate", "conclusion": "failure"}]
    cut = "\n".join(line for line in SHARD_LOG.splitlines() if not line.startswith("ui (2)"))

    def gh(*args):
        if args[:2] == ("run", "view") and "--json" in args:
            return json.dumps({"jobs": jobs, "workflowName": "tests"})
        if args[:2] == ("run", "view"):
            return cut
        return '{"artifacts": []}'

    monkeypatch.setattr(run_count, "gh", gh)
    assert run_count.main(["42"]) == 1
    out = capsys.readouterr().out
    assert "ui (2): no pytest summary line in its log (failure)" in out
    assert "ui-gate" not in out, "the gate job runs no tests and has no line to miss"
    assert "headless: 2052 passed" in out and "ui (1): 250 passed" in out and "ui (3): 240 passed" in out, "the jobs that have a line keep it"
    assert "passed (" not in out and "ui: " not in out, f"a sum was printed with a shard missing from it: {out}"
    assert "run 42: no sum: ui (2) left no summary line" in out
