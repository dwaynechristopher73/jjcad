"""Phase 2.5 item E20 (a): the importer fuzz tests' own parts (``tests/fuzzing.py``) do what the fuzz relies on: the
same seed gives the same files, a reader that hangs or dies is a fault and not the end of the run, and a file that
showed a fault is kept once under a name made from its bytes."""

from __future__ import annotations

import hashlib
import sys
import time

import pytest

from tests import fuzzing

ANSWERS_THEN = "import sys\nfor line in sys.stdin:\n    {then}\n"


def test_the_same_seed_gives_the_same_changed_files_and_another_seed_others():
    first = list(fuzzing.changed_files("svg", 30, seed=5))
    assert first == list(fuzzing.changed_files("svg", 30, seed=5))
    assert first != list(fuzzing.changed_files("svg", 30, seed=6))
    designs = list(fuzzing.changed_files("jjcad", 30, seed=5))  # written again as archives: with a set date (item E15)
    assert designs == list(fuzzing.changed_files("jjcad", 30, seed=5)) and designs != list(fuzzing.changed_files("jjcad", 30, seed=6))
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
    tried = 20 + len(fuzzing.seeds("svg")) + fuzzing.SWEEP_SHORT  # the changed files, each sample with garbage after it, the smallest cut short (item E15)
    assert "did not exercise the importer" in said and f"{tried} file(s) answered as not there" in said
    assert not fuzzing.a_fault({"verdict": "read"}) and not fuzzing.a_fault({"verdict": "refused"}) and fuzzing.a_fault({"verdict": "bad"})


# -- item E15 (decision 586 (a)): two more readers, three more mutations ---------------------------------------------

SAMPLE = b'<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm" viewBox="0 0 10 10">' + b'<path d="M0 0 L5 5"/>' * 9 + b"</svg>"
PLANTED = """import json, sys, time
SAMPLE = {sample!r}
for line in sys.stdin:
    kind, _, path = line.rstrip("\\n").partition("\\t")
    data = open(path, "rb").read()
    {before}
    fault = {fault}
    print(json.dumps({{"verdict": "crash", "words": "Planted: x", "where": "p.py:1 in f"}} if fault else {{"verdict": "read", "entities": 1}}), flush=True)
"""


def planted(tmp_path, fault: str, before: str = "pass", **options) -> tuple[list[str], list]:
    """The fuzz's two families alone (no changed file) on one sample, against a reader with one planted fault: the
    fault lines and the files kept."""
    reader = fuzzing.Reader(serve=PLANTED.format(sample=SAMPLE, fault=fault, before=before), slow_limit=options.pop("slow_limit", None))
    work = tmp_path / "work"
    work.mkdir(exist_ok=True)
    try:
        faults = fuzzing.fuzz(
            "svg", work, count=options.pop("count", 0), seed=3, reader=reader, keep_in=tmp_path / "kept", samples=[("plain.svg", SAMPLE)], **options
        )
    finally:
        reader.close()
    folder = tmp_path / "kept" / "svg"
    return faults, sorted(folder.iterdir()) if folder.is_dir() else []


def test_garbage_after_a_file_s_end_finds_a_reader_that_reads_on_past_it(tmp_path):
    """The planted fault shows only on the sample whole with more after it, which no cut makes."""
    faults, files = planted(tmp_path, "len(data) > len(SAMPLE) and data.startswith(SAMPLE)")
    assert len(faults) == 1 and faults[0].startswith("garbage0-plain.svg: crash: Planted"), faults
    assert len(files) == 1 and files[0].read_bytes().startswith(SAMPLE) and len(files[0].read_bytes()) > len(SAMPLE)


def test_the_sweep_cuts_a_file_at_every_length_and_finds_the_one_that_breaks_the_reader(tmp_path):
    """The planted fault shows at one length alone, 41 bytes: the spread of sixteen lengths the suite's short profile
    takes misses it, every length finds it."""
    assert len(SAMPLE) == 282
    assert [len(data) for _name, data in fuzzing.truncated("svg", [("plain.svg", SAMPLE)], every=True)] == list(range(282))
    assert len(list(fuzzing.truncated("svg", [("long.svg", SAMPLE * 10)], every=True))) == fuzzing.SWEEP_BYTES + 1 == 1025
    spread = [len(data) for _name, data in fuzzing.truncated("svg", [("plain.svg", SAMPLE), ("long.svg", SAMPLE * 10)], every=False)]
    assert len(spread) == fuzzing.SWEEP_SHORT and spread[0] == 0 and spread[-1] == 281 and 41 not in spread, "sixteen lengths of the smallest sample"
    faults, files = planted(tmp_path, "len(data) == 41", every=True)
    assert len(faults) == 1 and faults[0].startswith("cut41-plain.svg: crash: Planted"), faults
    assert [f.read_bytes() for f in files] == [SAMPLE[:41]]
    (tmp_path / "spread").mkdir()
    assert planted(tmp_path / "spread", "len(data) == 41", every=False) == ([], [])


@pytest.mark.timing
def test_a_file_read_past_its_time_budget_is_kept_as_slow(tmp_path):
    """The planted reader takes 0.8 s over its first file and answers that it read it: under a budget of 0.3 s that
    is a fault of its own kind and the file is kept; under a roomy budget it is none."""
    slow_first = "n = globals().get('n', 0) + 1; time.sleep(0.8 if n == 1 else 0)"
    faults, files = planted(tmp_path, "False", before=slow_first, count=2, slow_limit=0.3)
    assert len(faults) == 1 and ": slow: over its time budget of 0.3 s (the read, read); kept as " in faults[0], faults
    assert len(files) == 1 and fuzzing.a_fault({"verdict": "slow"})
    (tmp_path / "roomy").mkdir()
    assert planted(tmp_path / "roomy", "False", before=slow_first, count=1, every=False, slow_limit=30.0) == ([], [])
    assert fuzzing.SLOW_DEFAULT < fuzzing.TIME_LIMIT and all(limit < fuzzing.TIME_LIMIT for limit in fuzzing.SLOW_LIMIT.values()), (
        "a budget below the hang's limit"
    )


def test_a_design_file_is_changed_inside_its_members_as_well_as_in_its_bytes():
    """A change to an archive's bytes fails the archive's own check and reaches nothing behind it: half the changed
    designs are archives that still open, one member changed."""
    import io
    import random
    import zipfile

    data = (fuzzing.DATA / "box_v1.jjcad").read_bytes()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        before = {name: archive.read(name) for name in archive.namelist()}
    rng = random.Random(11)
    inside = 0
    for _ in range(60):
        changed = fuzzing.mutate_design(data, rng)
        try:
            with zipfile.ZipFile(io.BytesIO(changed)) as archive:
                after = {name: archive.read(name) for name in archive.namelist()}
        except Exception:  # noqa: BLE001 - a damaged archive: the other half
            continue
        inside += set(after) == set(before) and sum(after[name] != before[name] for name in before) == 1
    assert 15 <= inside <= 45, f"{inside} of 60 changed designs open as archives with one member changed"


def test_the_two_new_readers_have_their_samples_their_counts_and_their_kept_files():
    assert {"dxf", "svg", "jjcad", "step"} <= set(fuzzing.EXTENSION)  # and any kind another test file adds (tests/hostile.py's: run 1325)
    assert len(fuzzing.seeds("jjcad")) >= 15 and len(fuzzing.seeds("step")) >= 2
    assert fuzzing.count_of("step") < fuzzing.count_of("jjcad") == fuzzing.count_of("svg") == fuzzing.COUNT, "a STEP file costs a worker process"
    files = fuzzing.kept("jjcad") + fuzzing.kept("step")
    assert len(fuzzing.kept("jjcad")) >= 7, "the files the design reader's first fuzz kept"
    changed = [p.name for p in files if hashlib.sha256(p.read_bytes()).hexdigest()[:16] != p.stem]
    assert not changed, f"these kept files are not the bytes they were kept as: {changed}"


# The two readers' own fuzz, as ``test_dxf_fuzz.py`` and ``test_svg_fuzz.py`` are the importers': every file that
# ever showed a fault read again, then the suite's short profile. They are here, and not in a file each, until the
# route B item that names two more files on ``tools/gate_tree_readers.txt`` (a checker's file: decision 613 (e)); the
# deep profile (``tools/nightly.py --only fuzz`` reads ``test_*_fuzz.py``) reaches them with that item.
NEW_READERS = ("jjcad", "step")


@pytest.fixture(scope="module")
def real_reader():
    reader = fuzzing.Reader()
    yield reader
    reader.close()


@pytest.mark.parametrize(
    ("kind", "path"), [(kind, path) for kind in NEW_READERS for path in fuzzing.kept(kind)], ids=lambda value: getattr(value, "name", value)
)
def test_a_file_that_once_broke_the_design_or_the_step_reader_is_read_or_refused(real_reader, kind, path):
    answer = real_reader.read(kind, path)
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


@pytest.mark.parametrize("kind", NEW_READERS)
def test_changed_design_and_step_files_are_each_read_or_refused(real_reader, tmp_path, kind):
    """``fileformat.load`` gives a design or refuses in words (``FileFormatError``, a feature's ``RegenError``);
    ``importers.read_step_validated`` gives bodies or ``StepImportError``, which a crash of OCCT's reader in its
    worker is told as. Neither raises anything else, hangs, or answers past its time budget."""
    faults = fuzzing.fuzz(kind, tmp_path, reader=real_reader)
    assert not faults, fuzzing.told(kind, faults)
