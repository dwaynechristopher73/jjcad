"""``tools/model_out.py`` (Phase 2.5 item M-R2, decision 318), headless: the mark a session leaves when its model's
weekly usage is out, read until its reset passes, refused for a reset with no zone, a reset passed or another model."""

from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("model_out", REPO / "tools" / "model_out.py")
model_out = importlib.util.module_from_spec(spec)
sys.modules["model_out"] = model_out
spec.loader.exec_module(model_out)

NOW = datetime(2026, 11, 16, 1, 0, tzinfo=timezone.utc)


def test_a_mark_holds_its_model_and_reset_and_stands_until_the_reset(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s-1")
    path = model_out.mark(tmp_path, "claude-fable-5-2", "2026-11-20T06:00:00.236Z", now=NOW)
    assert path == tmp_path / ".gate" / "fable-out"
    body = json.loads(path.read_text(encoding="utf-8"))
    assert body["model"] == "claude-fable-5-2" and body["reset"] == "2026-11-20T06:00:00.236000+00:00" and body["session"] == "s-1"
    assert model_out.standing(tmp_path, NOW) == {"fable": datetime(2026, 11, 20, 6, 0, 0, 236000, tzinfo=timezone.utc)}
    assert model_out.standing(tmp_path, datetime(2026, 11, 20, 6, 1, tzinfo=timezone.utc)) == {}, "a mark past its reset is read as gone"
    model_out.mark(tmp_path, "opus", "2026-11-17T03:00:00-05:00", now=NOW)  # an offset is read in its own zone
    assert model_out.standing(tmp_path, NOW)["opus"] == datetime(2026, 11, 17, 8, 0, tzinfo=timezone.utc)
    assert model_out.clear(tmp_path, "claude-opus-5-5") and not model_out.clear(tmp_path, "opus")
    assert set(model_out.standing(tmp_path, NOW)) == {"fable"}


@pytest.mark.parametrize(
    ("model", "reset", "words"),
    [
        ("claude-sonnet-5-5", "2026-11-20T06:00:00Z", "not a model a mark is kept for"),
        ("fable", "2026-11-20T06:00:00", "names no time zone"),
        ("fable", "next Thursday", "is not a time"),
        ("fable", "2026-11-15T06:00:00Z", "has passed"),
        ("opus", "2026-12-01T06:00:00Z", "more than 8 days away"),  # a weekly window resets within a week (M-R2's review)
    ],
)
def test_a_mark_is_refused_for_another_model_a_reset_with_no_zone_or_one_passed(tmp_path, model, reset, words):
    with pytest.raises(model_out.MarkError, match=words):
        model_out.mark(tmp_path, model, reset, now=NOW)
    assert not (tmp_path / ".gate").exists(), "a refused mark writes nothing"


def test_an_unreadable_mark_raises_so_the_start_check_fails_closed(tmp_path):
    path = tmp_path / ".gate" / "opus-out"
    path.parent.mkdir(parents=True)
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(model_out.MarkError, match=r"\.gate/opus-out cannot be read"):
        model_out.standing(tmp_path, NOW)


def test_the_command_line_marks_lists_and_clears(tmp_path, capsys):
    later = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    assert model_out.main(["mark", "claude-opus-5-5", "--reset", later], repo=tmp_path) == 0
    assert capsys.readouterr().out.startswith("marked: .gate/opus-out, claude-opus-5-5's usage out until ")
    assert model_out.main(["list"], repo=tmp_path) == 0
    listed = capsys.readouterr().out.splitlines()
    assert listed[0] == "fable-out: none" and listed[1].startswith("opus-out: claude-opus-5-5 out until ") and listed[1].endswith("(stands)")
    assert model_out.main(["clear", "opus"], repo=tmp_path) == 0 and capsys.readouterr().out == "cleared opus-out\n"
    assert model_out.main(["mark", "fable", "--reset", "2026-01-01T00:00:00Z"], repo=tmp_path) == 1
    assert "has passed" in capsys.readouterr().out
    assert model_out.main(["mark", "fable"], repo=tmp_path) == 2
