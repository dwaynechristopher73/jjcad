"""The ``timing`` marker (item M-R22): every test that compares a clock reading to a limit carries it, and
``docs/testing/timing-tests.md`` keeps the reading of every test file that reads a clock (``tools/timing_reading.py``)."""

from __future__ import annotations

import re
import textwrap
from pathlib import Path

import pytest

from tools import timing_reading

REPO = Path(__file__).resolve().parents[2]
READING = REPO / "docs" / "testing" / "timing-tests.md"
_ROW = re.compile(r"^\| `(?P<file>tests/[^`]+)` \| (?:`(?P<test>[^`]+)`|\(none\)) \| (?P<judges>yes|no) \| (?P<why>.+) \|$")


@pytest.fixture(scope="module")
def tree_reading() -> dict[str, list[timing_reading.Verdict]]:
    """Every test file's reading, read once for the module's two tree tests (item-check round 1, notes 9 and 15)."""
    return timing_reading.read_tree(REPO)


def test_every_test_that_compares_a_clock_reading_to_a_limit_carries_the_timing_marker(tree_reading):
    # The marker's registration (tests/conftest.py's pytest_configure) is not asserted here: the gate at the item's base
    # holds that file at the base, where the line is not (tools/base_judge.py), and the item's pass is judged there (S292).
    unmarked = timing_reading.unmarked(REPO, tree_reading)
    assert not unmarked, (
        f"{len(unmarked)} test(s) compare a clock reading to a limit without @pytest.mark.timing (add it, and the test's row "
        f"in {READING.relative_to(REPO).as_posix()}):\n" + "\n".join(unmarked)
    )


# Each form a scratch test can judge a time in: its source with the place for the marker, and the comparison's line.
JUDGING = {
    "a reading against a limit": """
        import time

        {mark}
        def test_it():
            t0 = time.perf_counter()
            sum(range(1000))
            assert time.perf_counter() - t0 < 0.5
        """,
    "the faster of two in a list, the clock imported bare": """
        from time import perf_counter

        {mark}
        def test_it():
            times = []
            for _ in range(2):
                t0 = perf_counter()
                sum(range(1000))
                times.append(perf_counter() - t0)
            best = min(times)
            assert best <= LIMIT
        """,
    "a helper of the file that returns the time": """
        import time as clock

        def timed(work):
            started = clock.monotonic()
            work()
            return clock.monotonic() - started

        {mark}
        def test_it():
            assert timed(lambda: None) < 1.0
        """,
    "a list the helper fills": """
        import time

        def faster_of_two(work, times):
            for _ in range(2):
                t0 = time.perf_counter()
                work()
                times.append(time.perf_counter() - t0)

        {mark}
        def test_it():
            times = []
            faster_of_two(lambda: None, times)
            assert min(times) <= 1.0
        """,
    "a helper that applies a nested timer": """
        import time

        def faster(case):
            return min(case() for _ in range(2))

        {mark}
        def test_it():
            def case():
                t0 = time.perf_counter()
                sum(range(10))
                return time.perf_counter() - t0

            assert faster(case) < 1.0
        """,
    "a pytest.fail on a slow run": """
        import time

        import pytest

        {mark}
        def test_it():
            start = time.time()
            sum(range(10))
            if time.time() - start > 2:
                pytest.fail("slow")
        """,
    "a comparing helper handed the time": """
        import time

        def within(seconds, limit):
            return seconds <= limit

        {mark}
        def test_it():
            t0 = time.perf_counter()
            assert within(time.perf_counter() - t0, 1.0)
        """,
    "a helper with no arguments that returns the time": """
        import time

        T0 = time.perf_counter()

        def elapsed():
            return time.perf_counter() - T0

        {mark}
        def test_it():
            assert elapsed() < 1.0
        """,
    "a nanosecond clock": """
        import time

        {mark}
        def test_it():
            t0 = time.time_ns()
            assert time.time_ns() - t0 < 10**9
        """,
    "a judging helper the test calls": """
        import time

        def hover():
            sent = time.monotonic()
            seen = time.monotonic()
            assert seen - sent < 1.5

        {mark}
        def test_it():
            hover()
        """,
}
METHOD = """
    import time

    import pytest

    {mark}
    class TestIt:
        def test_it(self):
            t0 = time.perf_counter()
            assert time.perf_counter() - t0 < 0.5
    """
NOT_JUDGING = {
    "a deadline for a wait": """
        import time

        def test_it():
            done = []
            deadline = time.perf_counter() + 5
            while not done and time.perf_counter() < deadline:
                done.append(1)
            assert done
        """,
    "a timestamp": """
        import time

        def test_it():
            mark = time.time() - 3600
            assert isinstance(mark, float) and mark != 0
        """,
}


def scratch(root: Path, source: str) -> list[str]:
    path = root / "tests" / "unit" / "test_scratch.py"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(source).lstrip("\n"), encoding="utf-8")
    return timing_reading.unmarked(root)


@pytest.mark.parametrize("form", sorted(JUDGING))
def test_a_scratch_test_that_compares_a_clock_reading_to_a_limit_is_refused_without_the_marker_and_passed_with_it(tmp_path, form):
    refused = scratch(tmp_path, JUDGING[form].replace("{mark}", ""))
    assert len(refused) == 1 and refused[0].startswith("tests/unit/test_scratch.py::test_it "), refused
    assert scratch(tmp_path, JUDGING[form].replace("{mark}", "@pytest.mark.timing")) == []
    assert scratch(tmp_path, "import pytest\n\npytestmark = [pytest.mark.timing]\n" + textwrap.dedent(JUDGING[form].replace("{mark}", ""))) == []
    for name, source in NOT_JUDGING.items():  # a clock read that judges no time is not refused
        assert scratch(tmp_path, source) == [], name
    # a test method: refused, then passed with its class marked
    assert [line.split(" ")[0] for line in scratch(tmp_path, METHOD.replace("{mark}", ""))] == ["tests/unit/test_scratch.py::TestIt::test_it"]
    assert scratch(tmp_path, METHOD.replace("{mark}", "@pytest.mark.timing")) == []


def test_a_test_file_saved_with_a_byte_order_mark_is_read(tmp_path):
    """PowerShell's Set-Content writes one, and pytest imports such a file (item-check round 1, notes 7 and 13)."""
    path = tmp_path / "tests" / "unit" / "test_scratch.py"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"\xef\xbb\xbf" + textwrap.dedent(JUDGING["a reading against a limit"].replace("{mark}", "")).lstrip("\n").encode("utf-8"))
    assert [line.split(" ")[0] for line in timing_reading.unmarked(tmp_path)] == ["tests/unit/test_scratch.py::test_it"]
    assert timing_reading.clock_files(tmp_path) == ["tests/unit/test_scratch.py"]


@pytest.mark.parametrize("source", ["time.perf_counter_ns()", "time.monotonic_ns()", "time.time_ns()", "from time import time\n", "import time as clock\n"])
def test_a_file_that_reads_any_clock_the_reading_follows_is_a_clock_file(source):
    """The file set and the clock set read the same clocks (item-check round 1, notes 6 and 13)."""
    assert timing_reading.CLOCK_FILE.search(source), source


def reading_rows() -> list[dict[str, str]]:
    rows = []
    for line in READING.read_text(encoding="utf-8").splitlines():
        if line.startswith("| `tests/"):
            match = _ROW.match(line)
            assert match, f"a row of {READING.name} not in its form: {line}"
            rows.append(match.groupdict())
    return rows


def test_the_reading_names_every_file_that_reads_a_clock_and_says_yes_exactly_where_a_test_carries_the_marker(tree_reading):
    rows = reading_rows()
    files = timing_reading.clock_files(REPO)
    missing = sorted(set(files) - {row["file"] for row in rows})
    assert not missing, f"files that name a clock with no row in the reading: {missing}"
    named = {(row["file"], row["test"]): row["judges"] for row in rows if row["test"]}
    wrong = [f"{file}: no such test file" for file in sorted({row["file"] for row in rows}) if file not in tree_reading]
    for rel, found in tree_reading.items():
        verdicts = {v.test: v for v in found}
        wrong += [f"{rel}::{test}: no such test" for (file, test) in named if file == rel and test not in verdicts]
        for v in verdicts.values():
            if v.marked and named.get((rel, v.test)) != "yes":
                wrong.append(f"{rel}::{v.test}: carries the marker, but its row does not say yes")
            elif (v.reads or v.judges) and (rel, v.test) not in named:
                wrong.append(f"{rel}::{v.test}: reads a clock and has no row")
            elif v.budget and (rel, v.test) not in named:
                wrong.append(f"{rel}::{v.test}: reads the probe's figures or compares solve reports, and has no row")
            elif (rel, v.test) in named and named[(rel, v.test)] == "yes" and not v.marked:
                wrong.append(f"{rel}::{v.test}: its row says yes, but it carries no marker")
    none_rows = {row["file"] for row in rows if not row["test"]}
    wrong += [f"{file}: a (none) row beside rows naming its tests" for file in none_rows if any(f == file for f, _ in named)]
    assert not wrong, f"{len(wrong)} wrong:\n" + "\n".join(wrong)
