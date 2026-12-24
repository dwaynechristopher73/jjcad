"""The importer fuzz tests' shared parts (Phase 2.5 item E20; the ``.jjcad`` and STEP readers and three more
mutations since item E15, decision 586 (a)): the mutations, the reader that runs in a process of its own, and the
files kept.

A fuzz test takes the sample files under ``tests/data`` as seeds, changes each a little (``mutate``: a number made
huge, tiny, negative, not a number; a line or a run of bytes dropped, doubled or cut short; a byte flipped) and hands
every changed file to the importer in a reader process (``Reader``). The importer may do two things with a file: read
it (an ``ImportedDrawing`` whose every coordinate is a finite number) or refuse it with its own coded refusal
(``ImportFileError``, a sentence for the user). Anything else is a fault, and the file that showed it is kept under
``tests/data/fuzz/<kind>/`` (``keep``) and read again by the normal suite from then on:

- ``crash``: the importer raised something else, or the reader process died;
- ``hang``: no answer within the time limit (the reader process is stopped, and a new one started);
- ``slow``: it answered, but past the file's time budget (``SLOW_LIMIT``, below the hang's limit): a file that costs
  seconds is on its way to one that hangs, and is kept before it does (the STEP import's own time refusal,
  ``TIMED_OUT``, is a refusal: item E29 (d));
- ``bad``: it read the file into a coordinate that is not a finite number.

Four readers (``EXTENSION``): the DXF and SVG importers, the design file's (``fileformat.load``, a ``.jjcad`` read as
File > Open reads it: migrated, checked and rebuilt, or refused as ``FileFormatError``) and STEP's through its worker
(``importers.read_step_validated``: bodies, or ``StepImportError``, which is what a crash of OCCT's reader in the
worker is told as; the worker is a process a file, so STEP takes fewer files, ``COUNTS``).

Beside the changed files (``mutate``), each run hands every reader two families the random changes rarely make
(the method is SolidCraft's ``crates/testkit``'s; none of its code is here): each sample with garbage after its end
(``appended``), and each sample cut at every length up to ``SWEEP_BYTES`` (``truncated``: the suite's short profile
takes ``SWEEP_SHORT`` lengths of the smallest sample, the deep one every length).

The reader is a process of its own so that a hang can be stopped and a hard crash (ezdxf's and expat's compiled parts)
takes only the reader with it. It answers one line of JSON for each file named on its input.

Two profiles (``JJCAD_FUZZ_PROFILE``): ``short`` in the suite, from a fixed seed, so every run tries the same files;
``deep`` for the fuzz step run by event (``tools/nightly.py --only fuzz``, decision 333): a new seed each run (printed,
and ``JJCAD_FUZZ_SEED`` runs one again) and many more files.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import queue
import random
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DATA = REPO / "tests" / "data"
KEPT = DATA / "fuzz"
PROFILE = os.environ.get("JJCAD_FUZZ_PROFILE", "short")
COUNT = {"short": 120, "deep": 4000}.get(PROFILE, 120)  # changed files tried for each importer
COUNTS = {"step": {"short": 24, "deep": 400}}  # a reader whose every file costs a process: 0.7 s a file, measured at item E15
TIME_LIMIT = 20.0  # seconds one file may take: the samples read in milliseconds, so this is a hang, not a slow read
SLOW_LIMIT = {"step": 15.0}  # a file's time budget, below the hang's limit; ``SLOW_DEFAULT`` for a reader not named
SLOW_DEFAULT = 10.0  # the first file's time holds its reader process's start, some 2 s on a busy runner (run 974)
STEP_TIMEOUT = 17.0  # the STEP import's own limit in the fuzz: past its budget, inside the hang's
# The import's refusal at that limit: OCCT turns for ever on some damaged files, now and then on the same one, and the
# import's worker is stopped and the file refused in words, as architecture rule 10 means (item E29 (d))
TIMED_OUT = "job.timed_out"
NOT_SEEDS = frozenset({"unsteady.step"})  # such a file, a test's own (test_step_limits.py): each changed copy could wait out the limit
EXTENSION = {"dxf": ".dxf", "svg": ".svg", "jjcad": ".jjcad", "step": ".step"}
# The two designs of one free 2,000-segment outline are left out: a changed dimension on that piece is PlaneGCS's
# dense solve, 15.6 s (decision 445 (c), backlog row P100), which the deep profile's seed 777 met as a read of 17.6 s,
# over its budget, at item E15. It is the solver's known cost, not the reader's; the samples up to 64 KiB stay.
SEED_MOST = {"jjcad": 64 * 1024}
SWEEP_BYTES = 1024  # every truncation length up to this is tried
SWEEP_SHORT = 16  # the short profile's lengths, spread over the same span, of the smallest sample
GARBAGE = {"short": 1, "deep": 6}  # files with garbage after their end, for each sample

NASTY = (
    "0", "-0", "-1", "1e308", "-1e308", "1e-320", "1e999", "-1e999", "nan", "NaN", "inf", "-inf", "Infinity", "", " ", "1e", "--5", "0x10", "1,5",
    "999999999999999999999999", "-999999999999999999999999", "2147483648", "65536", "4294967296", "1.7976931348623157e308", "5e-324", "%", "\x00", "1" * 400,
    "é中", "0 0 0 0 0 0 0 0", "#", "url(#a)", "#a",
)  # fmt: skip
_NUMBER = re.compile(rb"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def seeds(kind: str) -> list[Path]:
    """The sample files of one kind the fuzz starts from: the tests' own, in name order, none larger than the
    kind's ``SEED_MOST``."""
    most = SEED_MOST.get(kind)
    return sorted(p for p in DATA.glob("*" + EXTENSION[kind]) if p.is_file() and p.name not in NOT_SEEDS and (most is None or p.stat().st_size <= most))


def start_seed() -> int:
    given = os.environ.get("JJCAD_FUZZ_SEED")
    if given:
        return int(given)
    return 20261119 if PROFILE != "deep" else random.SystemRandom().randrange(2**32)


def _nasty(rng: random.Random) -> bytes:
    return rng.choice(NASTY).encode("utf-8")


def _one_number(data: bytes, rng: random.Random) -> bytes:
    found = list(_NUMBER.finditer(data))
    if not found:
        return data
    m = rng.choice(found)
    return data[: m.start()] + _nasty(rng) + data[m.end() :]


def _one_line(data: bytes, rng: random.Random) -> bytes:
    lines = data.split(b"\n")
    i = rng.randrange(len(lines))
    way = rng.randrange(4)
    if way == 0:
        del lines[i]
    elif way == 1:
        lines.insert(i, lines[i])
    elif way == 2:
        lines[i] = _nasty(rng)
    else:
        j = rng.randrange(len(lines))
        lines[i], lines[j] = lines[j], lines[i]
    return b"\n".join(lines)


def _a_run(data: bytes, rng: random.Random) -> bytes:
    if not data:
        return data
    i = rng.randrange(len(data))
    n = rng.choice((1, 2, 8, 64, 512))
    way = rng.randrange(3)
    if way == 0:
        return data[:i] + data[i + n :]
    if way == 1:
        return data[:i] + data[i : i + n] * rng.choice((2, 3, 50)) + data[i + n :]
    return data[:i]  # cut short


def _a_byte(data: bytes, rng: random.Random) -> bytes:
    if not data:
        return data
    i = rng.randrange(len(data))
    return data[:i] + bytes([rng.choice((0, 9, 10, 13, 32, 34, 38, 60, 62, 255, data[i] ^ (1 << rng.randrange(8))))]) + data[i + 1 :]


MUTATIONS = (_one_number, _one_number, _one_number, _one_line, _one_line, _a_run, _a_byte)


def mutate(data: bytes, rng: random.Random) -> bytes:
    """``data`` with one to four small changes, each drawn from ``rng``."""
    for _ in range(rng.choice((1, 1, 1, 2, 2, 3, 4))):
        data = rng.choice(MUTATIONS)(data, rng)
    return data


def count_of(kind: str) -> int:
    """The changed files tried for one reader on this profile."""
    return COUNTS.get(kind, {}).get(PROFILE if PROFILE in ("short", "deep") else "short", COUNT)


def _members(data: bytes) -> list[tuple[str, bytes]] | None:
    import io
    import zipfile

    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            return [(name, archive.read(name)) for name in archive.namelist()]
    except Exception:  # noqa: BLE001 - not an archive (any more): changed as bytes
        return None


def mutate_design(data: bytes, rng: random.Random) -> bytes:
    """A ``.jjcad`` file changed: half the time as its bytes (a damaged archive), half the time inside one of its
    members, the archive written again whole, so the change reaches the reader of the design and not only the
    archive's own check. The history and the manifest are picked three times in four: they are what is read."""
    import io
    import zipfile

    members = _members(data) if rng.random() < 0.5 else None
    if not members:
        return mutate(data, rng)
    first = [i for i, (name, _data) in enumerate(members) if name in ("history.json", "manifest.json")]
    pick = rng.choice(first) if first and rng.random() < 0.75 else rng.randrange(len(members))
    members[pick] = (members[pick][0], mutate(members[pick][1], rng))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, member in members:  # a set date: the same seed gives the same bytes on any day
            archive.writestr(zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0)), member, zipfile.ZIP_DEFLATED)
    return out.getvalue()


def changed_files(kind: str, count: int | None = None, seed: int | None = None, samples: list[tuple[str, bytes]] | None = None):
    """``count`` changed files of one kind, the same for the same seed: each a ``(name, bytes)`` pair, the name
    saying which sample it began as. ``samples`` are the files to start from (the tests' own samples of the kind)."""
    rng = random.Random(start_seed() if seed is None else seed)
    samples = [(p.name, p.read_bytes()) for p in seeds(kind)] if samples is None else samples
    change = mutate_design if kind == "jjcad" else mutate
    for n in range(count_of(kind) if count is None else count):
        name, data = samples[n % len(samples)]
        yield f"{n}-{name}", change(data, rng)


def appended(kind: str, seed: int | None = None, samples: list[tuple[str, bytes]] | None = None, each: int | None = None):
    """Each sample whole, with garbage after its end (``each`` files a sample): bytes of any value, a second copy of
    its own start, or a run of one byte. A reader that takes a file's end on trust reads on into it."""
    rng = random.Random((start_seed() if seed is None else seed) ^ 0x6A5B)
    samples = [(p.name, p.read_bytes()) for p in seeds(kind)] if samples is None else samples
    each = GARBAGE.get(PROFILE, GARBAGE["short"]) if each is None else each
    for name, data in samples:
        for n in range(each):
            size = rng.choice((1, 2, 16, 256, 4096))
            way = rng.randrange(3)
            garbage = rng.randbytes(size) if way == 0 else data[:size] if way == 1 else bytes([rng.choice((0, 10, 32, 60, 255))]) * size
            yield f"garbage{n}-{name}", data + (garbage or b"\x00")


def truncated(kind: str, samples: list[tuple[str, bytes]] | None = None, every: bool | None = None):
    """Each sample cut short at every length from nothing up to ``SWEEP_BYTES`` (or its whole length less one): where
    a file's head is read, every place it can break off. ``every`` False (the short profile) takes ``SWEEP_SHORT``
    lengths spread over that span, of the smallest sample alone."""
    samples = [(p.name, p.read_bytes()) for p in seeds(kind)] if samples is None else samples
    every = PROFILE == "deep" if every is None else every
    if not every:
        samples = sorted(samples, key=lambda sample: len(sample[1]))[:1]
    for name, data in samples:
        span = min(len(data), SWEEP_BYTES + 1)
        lengths = range(span) if every else sorted({round(k * (span - 1) / (SWEEP_SHORT - 1)) for k in range(SWEEP_SHORT)} if span > 1 else {0})
        for length in lengths:
            yield f"cut{length}-{name}", data[:length]


# -- the reader process ------------------------------------------------------------------------------------------------


_PLUGINS: list = []  # the built-in plugins, loaded once in the reader process: a design's features are theirs


def read_design(path: str) -> dict:
    """A ``.jjcad`` file as File > Open reads it: a design, or the reader's own refusal."""
    from jjcad.core import fileformat
    from jjcad.core.document import RegenError

    if not _PLUGINS:
        from jjcad.core.plugins import PluginManager
        from jjcad.core.registry import registry

        manager = PluginManager(registry)
        manager.discover_builtin()
        _PLUGINS.append(manager)
    try:
        document = fileformat.load(path)
    except (fileformat.FileFormatError, RegenError) as exc:  # the file's refusal, or a feature's that cannot be rebuilt: both in words
        return {"verdict": "refused", "code": exc.code, "words": str(exc)}
    return {"verdict": "read", "entities": len(document.features)}


def read_step(path: str) -> dict:
    """A STEP file through the import's worker, as File > Open reads it: its bodies, or the import's own refusal (a
    crash of OCCT's reader in the worker is one, by design: architecture rule 10)."""
    from jjcad.core.importers import StepImportError, read_step_validated

    try:
        result = read_step_validated(path, timeout=STEP_TIMEOUT)
    except StepImportError as exc:
        return {"verdict": "refused", "code": exc.code, "words": str(exc)}
    return {"verdict": "read", "entities": len(result.bodies)}


OTHER_READERS = {"jjcad": read_design, "step": read_step}


def read_once(kind: str, path: str) -> dict:
    """What the importer does with one file, as the reader answers it: ``read`` with its count, ``refused`` with the
    refusal's code and sentence, ``bad`` (a coordinate that is no finite number) or ``crash`` with what was raised."""
    from jjcad.core.sketch.imported import ImportFileError, entity_points

    if kind in OTHER_READERS:
        try:
            return OTHER_READERS[kind](path)
        except BaseException as exc:  # noqa: BLE001 - whatever came out of the reader is what the fuzz is looking for
            import traceback

            last = traceback.extract_tb(exc.__traceback__)[-1]
            return {"verdict": "crash", "words": f"{type(exc).__name__}: {str(exc)[:200]}", "where": f"{Path(last.filename).name}:{last.lineno} in {last.name}"}
    try:
        if kind == "dxf":
            from jjcad.core.sketch.dxf import read_dxf as read
        else:
            from jjcad.core.sketch.svg import read_svg as read
        drawing = read(path)
        for entity in drawing.entities:
            for x, y in entity_points(entity):
                if not (math.isfinite(x) and math.isfinite(y)):
                    return {"verdict": "bad", "words": f"a {entity.type} with the coordinate ({x}, {y})"}
        return {"verdict": "read", "entities": len(drawing.entities)}
    except ImportFileError as exc:
        return {"verdict": "refused", "code": exc.code, "words": str(exc)}
    except BaseException as exc:  # noqa: BLE001 - whatever came out of the importer is what the fuzz is looking for
        import traceback

        last = traceback.extract_tb(exc.__traceback__)[-1]
        return {"verdict": "crash", "words": f"{type(exc).__name__}: {str(exc)[:200]}", "where": f"{Path(last.filename).name}:{last.lineno} in {last.name}"}


def _serve() -> None:
    """The reader process: one answer line for each ``kind<TAB>path`` line."""
    import logging

    logging.disable(logging.CRITICAL)  # the importers log each refusal; the fuzz reads thousands
    sys.setrecursionlimit(1000)
    for line in sys.stdin:
        kind, _, path = line.rstrip("\n").partition("\t")
        sys.stdout.write(json.dumps(read_once(kind, path)) + "\n")
        sys.stdout.flush()


class Reader:
    """The importers in a process of their own: ``read`` answers what one file did, a hang and a dead process
    included, and starts the process again after either."""

    SERVE = "from tests.fuzzing import _serve; _serve()"

    def __init__(self, time_limit: float = TIME_LIMIT, serve: str = SERVE, slow_limit: float | None = None) -> None:
        self.time_limit = time_limit
        self.slow_limit = slow_limit  # a file's time budget; None: the kind's own (``SLOW_LIMIT``)
        self.serve = serve  # the reader process's program (a test of this class gives one that hangs or dies)
        self._process: subprocess.Popen | None = None
        self._answers: queue.Queue = queue.Queue()
        self.slowest = 0.0
        self.cwd: str = str(REPO)  # the process's folder and environment (item E23's walk gives its own)
        self.env: dict[str, str] | None = None

    def _start(self) -> None:
        self._process = subprocess.Popen(
            [sys.executable, "-X", "utf8", "-c", self.serve],  # utf8: a path with any letter reaches the reader as it is
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            cwd=self.cwd,
            env=self.env,
            text=True,
            encoding="utf-8",
        )
        self._answers = queue.Queue()
        threading.Thread(target=self._pump, args=(self._process, self._answers), daemon=True).start()

    @staticmethod
    def _pump(process: subprocess.Popen, answers: queue.Queue) -> None:
        assert process.stdout is not None
        for line in process.stdout:
            answers.put(line)
        answers.put(None)  # the process ended

    def read(self, kind: str, path: Path) -> dict:
        """What the reader did with one file; an answer that came past the file's time budget is ``slow``."""
        began = time.perf_counter()
        answer = self.send(f"{kind}\t{path}")
        took = time.perf_counter() - began
        budget = SLOW_LIMIT.get(kind, SLOW_DEFAULT) if self.slow_limit is None else self.slow_limit
        if took > budget and not a_fault(answer) and answer.get("code") != TIMED_OUT:
            return {
                "verdict": "slow",
                "words": f"over its time budget of {budget:g} s",
                "where": f"the read, {answer.get('verdict')}",
                "seconds": round(took, 2),
            }
        return answer

    def send(self, line: str) -> dict:
        """One line to the process and its one answer line, read as JSON; a hang or a dead process said as such."""
        if self._process is None or self._process.poll() is not None:
            self._start()
        assert self._process is not None and self._process.stdin is not None
        began = time.perf_counter()
        try:
            self._process.stdin.write(f"{line}\n")
            self._process.stdin.flush()
            line = self._answers.get(timeout=self.time_limit)
        except queue.Empty:
            self.close()
            return {"verdict": "hang", "words": f"no answer within {self.time_limit:g} s"}
        except OSError:
            line = None
        self.slowest = max(self.slowest, time.perf_counter() - began)
        if line is None:
            code = self._process.wait()
            self._process = None
            return {"verdict": "crash", "words": f"the reader process ended with exit code {code}", "where": "the process"}
        return json.loads(line)

    def close(self) -> None:
        if self._process is not None:
            self._process.kill()
            self._process.wait()
            self._process = None


# -- the files kept ------------------------------------------------------------------------------------------------------


def kept(kind: str) -> list[Path]:
    """The files that ever showed a fault in this importer, in name order. STEP's also holds the short profile's files
    that crash OCCT's reader in the import's worker: a refusal by design (architecture rule 10), not a fault, kept so
    that every run reads them and shows the crash leaves no dump (decision 614 (b))."""
    return sorted(p for p in (KEPT / kind).glob("*" + EXTENSION[kind]) if p.is_file())


def crash_dump_folder(program: str = "python.exe") -> Path | None:
    """Where Windows Error Reporting writes a crashed ``program``'s dump, by its ``LocalDumps`` setting: the program's
    own key's folder, else the key's, else ``%LOCALAPPDATA%\\CrashDumps``; None where there is no such setting and no
    dump is written. The hosted run sets the key's folder (``CRASH_DUMP_DIR``); a dump is named ``<program>.<pid>.dmp``."""
    if sys.platform != "win32":
        return None
    import winreg

    def folder_of(key) -> str:
        try:
            value, _kind = winreg.QueryValueEx(key, "DumpFolder")
        except OSError:
            return ""
        return winreg.ExpandEnvironmentStrings(str(value)) if value else ""

    try:
        settings = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\Windows Error Reporting\LocalDumps")
    except OSError:
        return None
    with settings:
        try:
            with winreg.OpenKey(settings, program) as own:
                folder = folder_of(own)
        except OSError:
            folder = ""
        folder = folder or folder_of(settings)
    return Path(folder or os.path.expandvars(r"%LOCALAPPDATA%\CrashDumps"))


def keep(kind: str, data: bytes, folder: Path | None = None) -> Path:
    """Keep a file that showed a fault, under a name made from its bytes (the same file is kept once)."""
    folder = (folder or KEPT) / kind
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (hashlib.sha256(data).hexdigest()[:16] + EXTENSION[kind])
    if not path.exists():
        path.write_bytes(data)
    return path


def a_fault(answer: dict) -> bool:
    return answer.get("verdict") not in ("read", "refused")


def _signature(answer: dict) -> tuple[str, str, str]:
    """What tells one fault from another: a run keeps one file for each, not one for each file that shows it."""
    words = str(answer.get("words", ""))
    return (str(answer.get("verdict")), str(answer.get("where", "")), words.split(":")[0].split(" with the coordinate")[0])


def fuzz(
    kind: str,
    folder: Path,
    count: int | None = None,
    seed: int | None = None,
    reader: Reader | None = None,
    keep_in: Path | None = None,
    samples: list[tuple[str, bytes]] | None = None,
    every: bool | None = None,
) -> list[str]:
    """Hand ``count`` changed files to one importer, then each sample with garbage after its end and each cut short
    (``appended``, ``truncated``); the faults, one line each, the first file that showed each kept. ``folder`` is
    where each file is written to be read (a temporary folder of the test's); ``samples`` and ``every`` are
    ``changed_files``' and ``truncated``'s."""
    import itertools

    seed = start_seed() if seed is None else seed
    count = count_of(kind) if count is None else count
    own = reader is None
    reader = reader or Reader()
    faults: list[str] = []
    seen: set[tuple[str, str, str]] = set()
    verdicts: dict[str, int] = {}
    missing = tried = 0
    try:
        for name, data in itertools.chain(changed_files(kind, count, seed, samples), appended(kind, seed, samples), truncated(kind, samples, every)):
            tried += 1
            path = folder / ("changed" + EXTENSION[kind])
            path.write_bytes(data)
            answer = reader.read(kind, path)
            verdicts[answer["verdict"]] = verdicts.get(answer["verdict"], 0) + 1
            missing += "does not exist" in str(answer.get("words", ""))
            if a_fault(answer) and _signature(answer) not in seen:
                seen.add(_signature(answer))
                saved = keep(kind, data, keep_in)
                faults.append(f"{name}: {answer['verdict']}: {answer.get('words', '')} ({answer.get('where') or 'the drawing read'}); kept as {saved.name}")
    finally:
        if own:
            reader.close()
    print(
        f"\n{kind} fuzz ({PROFILE}): {tried} files ({count} changed from seed {seed}, the rest with garbage after their end or cut short): {verdicts}; "
        f"the slowest read {reader.slowest:.2f} s (limit {reader.time_limit:g} s)"
    )
    if count >= 20 and not faults and (not verdicts.get("read") or not verdicts.get("refused") or missing):
        # a fuzz whose files never reached the importer (none read, none refused, or a file "does not exist") proves nothing
        faults.append(f"the fuzz did not exercise the importer: {verdicts}; {missing} file(s) answered as not there")
    return faults


def told(kind: str, faults: list[str]) -> str:
    return (
        f"The {kind.upper()} importer met {len(faults)} kind(s) of file it neither read nor refused in its own words "
        f"(each kept under tests/data/fuzz/{kind} and read again by the suite from now on):\n  " + "\n  ".join(faults)
    )
