"""Phase 2.5 item E20 (a): the importer fuzz tests' own parts (``tests/fuzzing.py``) do what the fuzz relies on: the
same seed gives the same files, a reader that hangs or dies is a fault and not the end of the run, and a file that
showed a fault is kept once under a name made from its bytes."""

from __future__ import annotations

import hashlib
import time

import pytest

from tests import fuzzing

ANSWERS_THEN = "import sys\nfor line in sys.stdin:\n    {then}\n"


def test_the_same_seed_gives_the_same_changed_files_and_another_seed_others():
    first = list(fuzzing.changed_files("svg", 30, seed=5))
    assert first == list(fuzzing.changed_files("svg", 30, seed=5))
    assert first != list(fuzzing.changed_files("svg", 30, seed=6))
    samples = {p.name: p.read_bytes() for p in fuzzing.seeds("svg")}
    assert len(samples) >= 5 and sum(data != samples[name.split("-", 1)[1]] for name, data in first) >= 25, "the changed files are the samples unchanged"


@pytest.mark.timing
def test_a_reader_that_does_not_answer_in_time_is_a_hang_and_the_next_file_is_still_read(tmp_path):
    reader = fuzzing.Reader(time_limit=1.5, serve=ANSWERS_THEN.format(then="import time; time.sleep(60)"))
    try:
        began = time.perf_counter()
        answer = reader.read("svg", tmp_path / "any.svg")
        assert answer["verdict"] == "hang" and fuzzing.a_fault(answer), answer
        assert time.perf_counter() - began < 10, "the hung reader was not stopped at its time limit"
        reader.serve = fuzzing.Reader.SERVE  # the real reader, started again after the hang
        # its first read includes its own start (Python and the importers), which took longer than the hang's 1.5 s on
        # run 974's runner: the real reader reads under the harness's own limit
        reader.time_limit = fuzzing.TIME_LIMIT
        path = fuzzing.seeds("svg")[0]
        answer = reader.read("svg", path)
        assert answer["verdict"] in ("read", "refused"), answer
    finally:
        reader.close()


def test_every_kept_file_is_the_bytes_that_showed_its_fault():
    """A kept file is named by its bytes: a checkout that changed a line end in one (git's autocrlf) is no longer the
    file that broke the importer (``tests/data/fuzz/.gitattributes`` keeps git from it)."""
    files = fuzzing.kept("dxf") + fuzzing.kept("svg")
    assert len(files) >= 20
    changed = [p.name for p in files if hashlib.sha256(p.read_bytes()).hexdigest()[:16] != p.stem]
    assert not changed, f"these kept files are not the bytes they were kept as: {changed}"


def test_a_reader_process_that_dies_is_a_crash():
    reader = fuzzing.Reader(time_limit=20, serve=ANSWERS_THEN.format(then="import os; os._exit(3)"))
    try:
        answer = reader.read("dxf", fuzzing.seeds("dxf")[0])
        assert answer["verdict"] == "crash" and "exit code 3" in answer["words"] and fuzzing.a_fault(answer), answer
    finally:
        reader.close()


def test_a_fault_keeps_its_file_once_and_the_fuzz_names_it(tmp_path):
    """A reader that calls every file a crash: the fuzz keeps the first file that showed it, under the bytes' name."""
    reader = fuzzing.Reader(serve=ANSWERS_THEN.format(then='print(\'{"verdict": "crash", "words": "Boom: x", "where": "a.py:1 in f"}\', flush=True)'))
    try:
        work = tmp_path / "work"
        work.mkdir()
        faults = fuzzing.fuzz("svg", work, count=6, seed=3, reader=reader, keep_in=tmp_path / "kept")
    finally:
        reader.close()
    files = sorted((tmp_path / "kept" / "svg").iterdir())
    assert len(faults) == 1 and len(files) == 1, "six files with one fault are one kept file"
    first = next(iter(fuzzing.changed_files("svg", 1, seed=3)))[1]
    assert files[0].read_bytes() == first and files[0].name in faults[0] and "Boom" in faults[0]
    assert fuzzing.keep("svg", first, tmp_path / "kept") == files[0] and len(list((tmp_path / "kept" / "svg").iterdir())) == 1
    # a reader that says every file is not there: the fuzz says it exercised nothing
    absent = fuzzing.Reader(
        serve=ANSWERS_THEN.format(then='print(\'{"verdict": "refused", "code": "import.file.invalid", "words": "x does not exist."}\', flush=True)')
    )
    try:
        (said,) = fuzzing.fuzz("svg", work, count=20, seed=3, reader=absent, keep_in=tmp_path / "kept")
    finally:
        absent.close()
    assert "did not exercise the importer" in said and "20 file(s) answered as not there" in said
    assert not fuzzing.a_fault({"verdict": "read"}) and not fuzzing.a_fault({"verdict": "refused"}) and fuzzing.a_fault({"verdict": "bad"})
