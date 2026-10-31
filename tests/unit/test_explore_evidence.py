"""The explore pass's evidence helper (``tools/explore/evidence.py``, chunk 6 item T4): a name without its ``NN-``
number is refused, and the summary line is built from the saved dump; ``main`` with the capture replaced writes the
two files and prints their paths and the line. Standard library only, so it runs on the runner."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))

from explore import evidence  # noqa: E402

SKETCH_DUMP = {
    "schema": "jjcad.state/1",
    "mode": "sketch",
    "selection": [],
    "sketch": {
        "name": "Sketch1",
        "tool": "sketch.line",
        "entities": {"L1": {"type": "line"}, "L2": {"type": "line"}, "C1": {"type": "circle"}},
        "solve": {"status": "ok", "dof": 7, "label": "Sketch1: 7 degrees of freedom"},
    },
}


def test_a_name_without_its_number_is_refused():
    assert evidence.check_name("03-fillet-undo") == "03-fillet-undo"
    for bad in ("fillet-undo", "3-fillet-undo", "03_fillet", "03-Fillet", "03-"):
        with pytest.raises(evidence.Refused) as caught:
            evidence.check_name(bad)
        assert "NN-short-name" in caught.value.sentence and bad in caught.value.sentence


def test_the_summary_line_is_built_from_the_saved_dump(tmp_path, monkeypatch, capsys):
    assert evidence.summary(SKETCH_DUMP) == "sketch: Sketch1, sketch.line, 3 entities, Sketch1: 7 degrees of freedom"
    assert evidence.summary({"mode": "model", "selection": ["F:Box1:top"], "sketch": None}) == "model: no sketch open, 1 selected"
    state_path = tmp_path / "state.json"
    state_path.write_text(json.dumps(SKETCH_DUMP), encoding="utf-8")
    monkeypatch.setattr(evidence, "OUT_ROOT", tmp_path / "handson_out")
    grabbed: list[Path] = []

    def grab(dest: Path, pid: int | None) -> tuple[int, str]:
        dest.write_bytes(b"png")
        grabbed.append(dest)
        return 1234, "Untitled - JJ CAD 0.0.1"

    assert evidence.main(["03-fillet-undo", "--chunk", "p2c6", "--state", str(state_path)], grab=grab) == 0
    folder = tmp_path / "handson_out" / "p2c6" / "explore"
    assert grabbed == [folder / "03-fillet-undo.png"] and (folder / "03-fillet-undo.png").read_bytes() == b"png"
    assert json.loads((folder / "03-fillet-undo.state.json").read_text(encoding="utf-8")) == SKETCH_DUMP
    out = capsys.readouterr().out.splitlines()
    assert out == [
        str(folder / "03-fillet-undo.png"),
        str(folder / "03-fillet-undo.state.json"),
        "sketch: Sketch1, sketch.line, 3 entities, Sketch1: 7 degrees of freedom",
    ]
    # the refusals go through main as exit code 2 with the sentence on stderr, and nothing is captured or left behind
    assert evidence.main(["fillet-undo", "--state", str(state_path)], grab=grab) == 2
    assert evidence.main(["04-no-dump", "--state", str(tmp_path / "missing.json")], grab=grab) == 2
    monkeypatch.delenv("JJCAD_STATE_DUMP", raising=False)
    assert evidence.main(["05-default-dump", "--chunk", "p2c7"], grab=grab) == 2  # the template's default path, not written yet
    (tmp_path / "bad.json").write_text("{not json", encoding="utf-8")
    assert evidence.main(["06-bad-dump", "--state", str(tmp_path / "bad.json")], grab=grab) == 2

    def refusing(dest: Path, pid: int | None) -> tuple[int, str]:
        raise evidence.Refused("The window in front belongs to process 1, not to JJ CAD (process 2)")

    assert evidence.main(["07-covered", "--state", str(state_path)], grab=refusing) == 2
    err = capsys.readouterr().err
    assert "NN-short-name" in err and "No state dump at" in err and "could not be read as JSON" in err and "in front" in err
    assert str(evidence.OUT_ROOT / "p2c7" / "explore" / "state.json") in err
    assert len(grabbed) == 1 and sorted(p.name for p in folder.iterdir()) == ["03-fillet-undo.png", "03-fillet-undo.state.json"]


def window(pid: int, title: str = "Untitled - JJ CAD 0.0.1", rect=(100, 50, 1200, 700), minimized: bool = False) -> evidence.Window:
    return evidence.Window(hwnd=pid * 10, pid=pid, title=title, rect=rect, minimized=minimized)


def test_the_app_to_capture_is_one_process_in_front_and_not_minimized():
    """The input guard's rule for the capture (the SPEC's named risk: another program's window saved as evidence):
    no window, two apps without --pid, a minimized window or another process in front are refused; one process's
    windows (the main window and a crash box) are captured together as the union of their frames."""
    main, box = window(7), window(7, "JJ CAD crashed", rect=(500, 300, 400, 200))
    assert evidence.choose([main], None, 7) == (7, "Untitled - JJ CAD 0.0.1", (100, 50, 1200, 700))
    assert evidence.choose([main, box], None, 7) == (7, "Untitled - JJ CAD 0.0.1 + JJ CAD crashed", (100, 50, 1200, 700))
    assert evidence.choose([main, window(7, "JJ CAD crashed", rect=(1200, 600, 400, 300))], None, 7)[2] == (100, 50, 1500, 850)
    assert evidence.choose([main, window(9)], 9, 9)[0] == 9
    for windows, pid, front, words in (
        ([], None, 7, "No JJ CAD window is open"),
        ([main], 9, 9, "for process 9"),
        ([main, window(9)], None, 7, "2 JJ CAD apps are open"),
        ([window(7, minimized=True)], None, 7, "is minimized"),
        ([main], None, 4242, "belongs to process 4242, not to JJ CAD (process 7)"),
    ):
        with pytest.raises(evidence.Refused) as caught:
            evidence.choose(windows, pid, front)
        assert words in caught.value.sentence
    assert evidence.clip((-20, -10, 1400, 800), (0, 0, 1366, 768)) == (0, 0, 1366, 768)
    assert evidence.clip((1366, 0, 1920, 1080), (0, 0, 3286, 1080)) == (1366, 0, 1920, 1080)
    with pytest.raises(evidence.Refused):
        evidence.clip((-32000, -32000, 160, 28), (0, 0, 1366, 768))
