"""``tools/verify_report.py`` (chunk 6 item B6), headless: a report's claims checked against recorded ``git`` and
``gh`` outputs through an injectable runner. A true report passes every row; a wrong run id, a placeholder, an
unpushed commit, a count the log does not hold and an unnamed crash line each fail."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
spec = importlib.util.spec_from_file_location("verify_report", REPO / "tools" / "verify_report.py")
verify_report = importlib.util.module_from_spec(spec)
sys.modules["verify_report"] = verify_report
spec.loader.exec_module(verify_report)

SHA = "50f3a0b"
UNPUSHED = "9abcdef"
LOG = "headless\tRun the headless tests\t2026-10-29T11:00:00Z ===== 1142 passed in 131.25s (0:02:11) =====\nui\tRun the UI tests\t2026-10-29T11:12:00Z ===== 401 passed in 760.08s (0:12:40) =====\n"
BOTH_JOBS = [{"name": "headless", "conclusion": "success"}, {"name": "ui", "conclusion": "success"}]
RUN = {"number": 363, "databaseId": 40862017565, "attempt": 1, "status": "completed", "conclusion": "success", "headSha": "50f3a0b1d48ce9dabb4b213bed9f1fd4cecae116", "event": "push", "displayTitle": "P2: chunk 6 item B1", "jobs": BOTH_JOBS}
RUN_KEY = ("gh", "run", "view", "40862017565", "--json", "number,databaseId,attempt,status,conclusion,headSha,event,displayTitle,jobs")
GOOD = f"""| Commit | Run |
|---|---|
| `{SHA}` (B1) | run 363 (40862017565), attempt 1, green, 1543 passed (headless 1142 in 131.25 s, ui 401 in 760.08 s) |
"""


class Recorded:
    """Answers each command from a table; a command not in it fails, as an unknown sha or run would."""

    def __init__(self, changes=None):
        self.table = {
            ("git", "cat-file", "-t", SHA): "commit\n",
            ("git", "branch", "-r", "--contains", SHA): "  origin/phase-2-chunk-6\n",
            ("git", "log", "-1", "--format=%B", SHA): "P2: chunk 6 item B1\n",
            ("git", "cat-file", "-t", UNPUSHED): "commit\n",
            ("git", "branch", "-r", "--contains", UNPUSHED): "",
            ("git", "log", "-1", "--format=%B", UNPUSHED): "P2: local only\n",
            RUN_KEY: json.dumps(RUN),
            ("gh", "run", "view", "40862017565", "--log"): LOG,
            ("git", "rev-list", "--count", "origin/phase-2-chunk-6..phase-2-chunk-6"): "0\n",
        }
        self.table.update(changes or {})

    def __call__(self, args):
        try:
            return self.table[tuple(args)]
        except KeyError:
            raise RuntimeError(f"unknown: {' '.join(args)}") from None


def failed(rows):
    return [r for r in rows if not r.ok]


def test_a_true_report_passes_every_row():
    rows = verify_report.verify(GOOD, runner=Recorded(), branch="phase-2-chunk-6")
    assert not failed(rows), verify_report.table(rows)
    assert len(rows) >= 6


@pytest.mark.parametrize(
    "report, expected",
    [
        (GOOD.replace("40862017565", "40862017566"), "run 363 (40862017566)"),
        (GOOD + "\nThe hand-off commit's run: run FULL_COUNT.\n", "no placeholder in the report"),
        (GOOD + f"\nAlso `{UNPUSHED}`.\n", f"commit {UNPUSHED}"),
        (GOOD.replace("ui 401 in 760.08 s", "ui 402 in 760.08 s").replace("1543 passed", "1544 passed"), "1544 passed"),
    ],
    ids=["a wrong run id", "a placeholder", "an unpushed commit", "a count the log does not hold"],
)
def test_each_planted_error_fails_its_row(report, expected):
    rows = verify_report.verify(report, runner=Recorded(), branch="phase-2-chunk-6")
    bad = failed(rows)
    assert bad and any(expected in r.claim for r in bad), verify_report.table(rows)


def test_a_crash_line_in_a_runs_log_must_be_named_against_a_known_issue():
    crashed = Recorded({("gh", "run", "view", "40862017565", "--log"): LOG + "ui\tRun the UI tests\tWindows fatal exception: access violation\n"})
    rows = verify_report.verify(GOOD, runner=crashed)
    assert any("crash line" in r.claim and not r.ok for r in rows), verify_report.table(rows)
    named = GOOD + "\nRun 363's log: run 363 shows the Redraw fault's access violation (the known issue).\n"
    assert not failed(verify_report.verify(named, runner=crashed))


def test_a_skipped_ui_job_passes_on_a_feature_push_and_fails_on_a_hand_off():
    """Decision 153: a push that is not a hand-off or a red run's fix skips the ui job, and its count is the headless
    line; a hand-off commit's run (its subject the run's display title) keeps the ui job."""
    skipped = [{"name": "headless", "conclusion": "success"}, {"name": "ui", "conclusion": "skipped"}]
    headless_only = LOG.split("ui\t", 1)[0]
    report = GOOD.replace("1543 passed (headless 1142 in 131.25 s, ui 401 in 760.08 s)", "1142 passed in 131.25 s")
    feature = Recorded({RUN_KEY: json.dumps(RUN | {"jobs": skipped}), ("gh", "run", "view", "40862017565", "--log"): headless_only})
    rows = verify_report.verify(report, runner=feature, branch="phase-2-chunk-6")
    assert not failed(rows), verify_report.table(rows)
    assert any(r.claim.endswith("ui skipped") for r in rows), verify_report.table(rows)
    for title in ("P2: chunk 6 harness session C6 hand-off: B10 and B11", "P2: fix run 431: the gate's count"):
        kept = Recorded({RUN_KEY: json.dumps(RUN | {"jobs": skipped, "displayTitle": title}), ("gh", "run", "view", "40862017565", "--log"): headless_only})
        rows = verify_report.verify(report, runner=kept)
        assert [r.claim for r in failed(rows)] == ["run 363 (40862017565): ui skipped"], verify_report.table(rows)
