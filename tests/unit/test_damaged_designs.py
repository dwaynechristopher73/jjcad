"""Phase 2.5 item E29: opening a design file whose spline or arc is damaged is refused in words, the open design and its
unsaved work as they were (S358 (1); Q31; decision 643 (a)).

``f14f95eedfbc4bed.jjcad`` ended the process inside PlaneGCS (a spline with five multiplicities for four knots) and
``bef7ea1c57e4545b.jjcad`` never answered (an arc of 683 million turns), so each is opened in a process of its own, which
answers what became of the session."""

from __future__ import annotations

import json
import sys

import pytest

from tests import fuzzing

CRASHED, HUNG = "f14f95eedfbc4bed.jjcad", "bef7ea1c57e4545b.jjcad"


def _serve() -> None:
    """The process: one session with a saved design and an unsaved change in it; each line a file to open over it."""
    import time

    from jjcad.core.errors import code_of
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import registry
    from jjcad.core.session import Session
    from jjcad.core.sketch import Sketch
    from jjcad.plugins.sketch.feature import SketchFeature
    from jjcad.core.commands import AddFeature

    PluginManager(registry).discover_builtin()
    session = Session()
    drawn = Sketch()
    drawn.add_line((0.0, 0.0), (40.0, 0.0))
    session.push(AddFeature(session.document, SketchFeature("Sketch1", drawn.to_params())))
    for line in sys.stdin:
        path = line.rstrip("\n").partition("\t")[2]
        document, history, mark = session.document, json.dumps(session.document.serialize(), sort_keys=True), session.undo.mark()
        answer: dict = {"verdict": "opened"}
        took = []
        for _ in range(2):
            began = time.perf_counter()
            try:
                session.open(path)
            except Exception as exc:  # noqa: BLE001 - told as it came: the test asks for the file's own refusal
                answer = {"verdict": "refused", "code": code_of(exc), "words": str(exc)}
            took.append(time.perf_counter() - began)
        same = session.document is document and json.dumps(session.document.serialize(), sort_keys=True) == history and session.undo.mark() == mark
        answer.update(kept=same and session.dirty, seconds=min(took))
        sys.stdout.write(json.dumps(answer) + "\n")
        sys.stdout.flush()


@pytest.fixture(scope="module")
def app():
    reader = fuzzing.Reader(serve="from tests.unit.test_damaged_designs import _serve; _serve()")
    yield reader
    reader.close()


@pytest.mark.timing
@pytest.mark.parametrize(
    ("name", "says"),
    [
        (CRASHED, "Sketch1: S1's curve is damaged: it has 5 multiplicities for its 4 knots."),
        (HUNG, "is damaged: it turns 683,565,27"),
    ],
)
def test_a_damaged_curve_s_design_is_refused_in_words_within_a_second_and_the_open_design_is_kept(app, name, says):
    answer = app.read("open", fuzzing.KEPT / "jjcad" / name)
    assert answer["verdict"] == "refused" and answer["code"] == "file.check", answer
    assert answer["words"].startswith(f"{name} was not opened: the design in it is wrong inside. Sketch1: ") and says in answer["words"], answer["words"]
    assert answer["kept"], "the open design or its unsaved change was not as it was"
    assert answer["seconds"] < 1.0, f"{answer['seconds']:.2f} s, the faster of two"
