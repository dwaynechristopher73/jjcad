"""Phase 2.5 item E15 (decision 586 (a)), moved to a file of its own by item M-R35 (S340 (8)): the design file reader's
fuzz test (``tests/fuzzing.py`` holds the mutations, the reader process and the files kept; ``tools/nightly.py --only
fuzz`` runs this file on the deep profile, decision 333).

``fileformat.load`` gives a design or refuses the file in words (``FileFormatError``, a feature's ``RegenError``); it
never raises anything else, hangs, or answers past its time budget. Every file that ever showed otherwise is under
``tests/data/fuzz/jjcad`` and is read again here on every run.
"""

from __future__ import annotations

import pytest

from tests import fuzzing

KIND = "jjcad"


@pytest.fixture(scope="module")
def reader():
    reader = fuzzing.Reader()
    yield reader
    reader.close()


@pytest.mark.parametrize("path", fuzzing.kept(KIND), ids=lambda p: p.name)
def test_a_file_that_once_broke_the_design_reader_is_read_or_refused(reader, path):
    answer = reader.read(KIND, path)
    assert not fuzzing.a_fault(answer), (
        f"{path.name} was neither read nor refused in the reader's own words: {answer['verdict']}: {answer.get('words')} ({answer.get('where') or 'the file read'})"
    )


def test_changed_design_files_are_each_read_or_refused(reader, tmp_path):
    faults = fuzzing.fuzz(KIND, tmp_path, reader=reader)
    assert not faults, fuzzing.told(KIND, faults)
