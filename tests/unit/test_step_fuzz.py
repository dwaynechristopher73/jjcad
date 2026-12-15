"""Phase 2.5 item E15 (decision 586 (a)), moved to a file of its own by item M-R35 (S340 (8)): the STEP reader's fuzz
test (``tests/fuzzing.py`` holds the mutations, the reader process and the files kept; ``tools/nightly.py --only fuzz``
runs this file on the deep profile, decision 333).

``importers.read_step_validated`` gives bodies or refuses the file in words (``StepImportError``, which a crash of
OCCT's reader in its worker is told as); it never raises anything else, hangs, or answers past its time budget. Every
file that ever showed otherwise is under ``tests/data/fuzz/step`` and is read again here on every run.
"""

from __future__ import annotations

import sys
import time

import pytest

from tests import fuzzing

KIND = "step"


@pytest.fixture(scope="module")
def reader():
    reader = fuzzing.Reader()
    yield reader
    reader.close()


@pytest.mark.parametrize("path", fuzzing.kept(KIND), ids=lambda p: p.name)
def test_a_file_that_once_broke_the_step_reader_is_read_or_refused(reader, path):
    answer = reader.read(KIND, path)
    assert not fuzzing.a_fault(answer), (
        f"{path.name} was neither read nor refused in the reader's own words: {answer['verdict']}: {answer.get('words')} ({answer.get('where') or 'the file read'})"
    )


@pytest.mark.skipif(sys.platform != "win32", reason="Windows Error Reporting is a Windows service")
def test_the_kept_step_files_that_crash_occt_leave_no_crash_dump():
    """Decision 614 (b): the import's worker dying in OCCT on a damaged file is the import's refusal in words
    (architecture rule 10), so it leaves no dump in the crash-dump folder, where a dump then means a crash nobody
    expected. Each kept STEP file is read through the import's worker under the error mode the hosted run gives its
    tests (Windows Error Reporting on): those that crash OCCT are refused as a crash, and no worker of theirs leaves a
    dump."""
    import ctypes

    from jjcad.core.importers import StepImport, StepImportError

    kernel32 = ctypes.windll.kernel32
    before = kernel32.GetErrorMode()
    files = fuzzing.kept("step")
    crashed: dict[str, int] = {}
    statuses: list[str] = []
    try:
        kernel32.SetErrorMode(before & ~0x0002)  # as the hosted run's pytest step: a crash is reported (chunk 5 decision 34)
        for path in files:
            read = StepImport(path, timeout=fuzzing.STEP_TIMEOUT).start()
            assert read.wait(60) and read.job is not None, f"{path.name}: the read did not end"
            try:
                read.finish()
            except StepImportError as exc:
                if getattr(exc, "code", "") == "job.worker_crashed" and read.job.process is not None:
                    crashed[path.name] = read.job.process.pid
                    statuses.append(f"0x{read.job.exit_code or 0:08X}")
    finally:
        kernel32.SetErrorMode(before)
    folder = fuzzing.crash_dump_folder()
    print(f"\n{len(crashed)} of {len(files)} kept STEP files crash OCCT in the import's worker ({', '.join(statuses)}); dumps looked for in {folder}")
    assert crashed, "no kept STEP file crashes OCCT any more, so this test shows nothing: keep one that does"
    if folder is None:  # Mr. Hamilton's FLAG (session PP70): with nowhere dumps are kept, there is nothing to look in
        pytest.skip("this PC keeps no crash dumps (no Windows Error Reporting LocalDumps setting), so none can be left")
    left: list[str] = []
    for _look in range(10):  # a dump is written before its process ends; a second's grace all the same
        left = [f"{name} (python.exe.{pid}.dmp)" for name, pid in crashed.items() if (folder / f"python.exe.{pid}.dmp").exists()]
        if left:
            break
        time.sleep(0.1)
    assert not left, f"the import's worker left a crash dump in {folder} for: {', '.join(left)}"


def test_changed_step_files_are_each_read_or_refused(reader, tmp_path):
    faults = fuzzing.fuzz(KIND, tmp_path, reader=reader)
    assert not faults, fuzzing.told(KIND, faults)
