"""The importer fuzz tests' shared parts (Phase 2.5 item E20): the mutations, the reader that runs in a process of
its own, and the files kept.

A fuzz test takes the sample files under ``tests/data`` as seeds, changes each a little (``mutate``: a number made
huge, tiny, negative, not a number; a line or a run of bytes dropped, doubled or cut short; a byte flipped) and hands
every changed file to the importer in a reader process (``Reader``). The importer may do two things with a file: read
it (an ``ImportedDrawing`` whose every coordinate is a finite number) or refuse it with its own coded refusal
(``ImportFileError``, a sentence for the user). Anything else is a fault, and the file that showed it is kept under
``tests/data/fuzz/<kind>/`` (``keep``) and read again by the normal suite from then on:

- ``crash``: the importer raised something else, or the reader process died;
- ``hang``: no answer within the time limit (the reader process is stopped, and a new one started);
- ``bad``: it read the file into a coordinate that is not a finite number.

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
TIME_LIMIT = 20.0  # seconds one file may take: the samples read in milliseconds, so this is a hang, not a slow read
EXTENSION = {"dxf": ".dxf", "svg": ".svg"}

NASTY = (
    "0", "-0", "-1", "1e308", "-1e308", "1e-320", "1e999", "-1e999", "nan", "NaN", "inf", "-inf", "Infinity", "", " ", "1e", "--5", "0x10", "1,5",
    "999999999999999999999999", "-999999999999999999999999", "2147483648", "65536", "4294967296", "1.7976931348623157e308", "5e-324", "%", "\x00", "1" * 400,
    "é中", "0 0 0 0 0 0 0 0", "#", "url(#a)", "#a",
)  # fmt: skip
_NUMBER = re.compile(rb"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def seeds(kind: str) -> list[Path]:
    """The sample files of one kind the fuzz starts from: the tests' own, in name order."""
    return sorted(p for p in DATA.glob("*" + EXTENSION[kind]) if p.is_file())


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


def changed_files(kind: str, count: int = COUNT, seed: int | None = None):
    """``count`` changed files of one kind, the same for the same seed: each a ``(name, bytes)`` pair, the name
    saying which sample it began as."""
    rng = random.Random(start_seed() if seed is None else seed)
    samples = [(p.name, p.read_bytes()) for p in seeds(kind)]
    for n in range(count):
        name, data = samples[n % len(samples)]
        yield f"{n}-{name}", mutate(data, rng)


# -- the reader process ------------------------------------------------------------------------------------------------


def read_once(kind: str, path: str) -> dict:
    """What the importer does with one file, as the reader answers it: ``read`` with its count, ``refused`` with the
    refusal's code and sentence, ``bad`` (a coordinate that is no finite number) or ``crash`` with what was raised."""
    from jjcad.core.sketch.imported import ImportFileError, entity_points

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

    def __init__(self, time_limit: float = TIME_LIMIT, serve: str = SERVE) -> None:
        self.time_limit = time_limit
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
        return self.send(f"{kind}\t{path}")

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
    """The files that ever showed a fault in this importer, in name order."""
    return sorted(p for p in (KEPT / kind).glob("*" + EXTENSION[kind]) if p.is_file())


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


def fuzz(kind: str, folder: Path, count: int = COUNT, seed: int | None = None, reader: Reader | None = None, keep_in: Path | None = None) -> list[str]:
    """Hand ``count`` changed files to one importer; the faults, one line each, the first file that showed each kept.
    ``folder`` is where each changed file is written to be read (a temporary folder of the test's)."""
    seed = start_seed() if seed is None else seed
    own = reader is None
    reader = reader or Reader()
    faults: list[str] = []
    seen: set[tuple[str, str, str]] = set()
    verdicts: dict[str, int] = {}
    missing = 0
    try:
        for name, data in changed_files(kind, count, seed):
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
        f"\n{kind} fuzz ({PROFILE}): {count} changed files from seed {seed}: {verdicts}; the slowest read {reader.slowest:.2f} s (limit {reader.time_limit:g} s)"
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
