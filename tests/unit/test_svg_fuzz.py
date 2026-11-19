"""Phase 2.5 item E20 (a): the SVG importer's fuzz test (``tests/fuzzing.py`` holds the mutations, the reader
process and the files kept; ``tools/nightly.py --only fuzz`` runs this file on the deep profile, decision 333).

The importer reads a file or refuses it in its own words (``ImportFileError``); it never raises anything else, never
hangs past the time limit and never reads a coordinate that is no finite number. Every file that ever showed
otherwise is under ``tests/data/fuzz/svg`` and is read again here on every run.
"""

from __future__ import annotations

import pytest

from tests import fuzzing

KIND = "svg"


@pytest.fixture(scope="module")
def reader():
    reader = fuzzing.Reader()
    yield reader
    reader.close()


@pytest.mark.parametrize("path", fuzzing.kept(KIND), ids=lambda p: p.name)
def test_a_file_that_once_broke_the_svg_importer_is_read_or_refused(reader, path):
    answer = reader.read(KIND, path)
    assert not fuzzing.a_fault(answer), (
        f"{path.name} was neither read nor refused in the importer's own words: {answer['verdict']}: {answer.get('words')} ({answer.get('where') or 'the drawing read'})"
    )


def test_changed_svg_files_are_each_read_or_refused(reader, tmp_path):
    faults = fuzzing.fuzz(KIND, tmp_path, reader=reader)
    assert not faults, fuzzing.told(KIND, faults)
