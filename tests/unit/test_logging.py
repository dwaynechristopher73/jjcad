import errno
import logging
import os
import subprocess
import sys
from pathlib import Path

import pytest

from jjcad.core import logging_setup

ROOT = Path(__file__).resolve().parents[2]


def test_app_data_dir_honours_override(tmp_path, monkeypatch):
    monkeypatch.setenv("JJCAD_DATA_DIR", str(tmp_path / "data"))
    assert logging_setup.app_data_dir() == tmp_path / "data"
    assert logging_setup.logs_dir().is_dir()
    assert logging_setup.crashes_dir().is_dir()
    assert logging_setup.user_plugins_dir().is_dir()


def test_setup_logging_writes_a_file():
    path = logging_setup.setup_logging()
    logging.getLogger("jjcad.test").info("hello log")
    for handler in logging.getLogger().handlers:
        handler.flush()
    text = path.read_text(encoding="utf-8")
    assert "JJ CAD" in text and "hello log" in text
    # calling again does not add a second handler, and names the log that is written
    assert logging_setup.setup_logging(name="another.log") == path
    assert sum(getattr(h, "_jjcad", False) for h in logging.getLogger().handlers) == 1


def test_crash_report_contents(monkeypatch):
    monkeypatch.setattr(logging_setup, "current_document_path", "C:/parts/bracket.jjcad")
    try:
        raise ValueError("kaboom")
    except ValueError as exc:
        path = logging_setup.write_crash_report(type(exc), exc, exc.__traceback__)
    text = path.read_text(encoding="utf-8")
    assert path.parent == logging_setup.crashes_dir()
    assert "ValueError: kaboom" in text
    assert "jjcad:" in text and "python:" in text and "OCP:" in text
    assert "bracket.jjcad" in text
    assert "test_crash_report_contents" in text


@pytest.mark.parametrize("fault", ["the lock", "its file"])
def test_a_folder_that_takes_no_lock_gets_its_log_as_ever_and_the_launch_goes_on(monkeypatch, fault):
    """A lock refused for any other reason than a JJ CAD that holds it (a network folder with no byte locks)."""
    tried = []

    def refuse(*args):
        tried.append(args)
        assert len(tried) < 5, "the search for a free name does not end"
        raise OSError(errno.EINVAL, "Invalid argument")

    monkeypatch.setattr(logging_setup, "take_lock", refuse)
    if fault == "its file":
        (logging_setup.logs_dir() / "part.lock").mkdir()  # nothing opens it as a file
    assert logging_setup._log_of_its_own("part.log") == (logging_setup.logs_dir() / "part.log", None)
    assert len(tried) == (fault == "the lock") and len(list(logging_setup.logs_dir().glob("*.lock"))) == 1


UNLOCKED = (
    "import errno; from jjcad.core import logging_setup as l\n"
    "def refuse(fd): raise OSError(errno.EINVAL, 'Invalid argument')\n"
    "l.take_lock = refuse; print(l.setup_logging().name)"
)


def test_a_launch_whose_folder_takes_no_lock_writes_its_log_and_ends_without_a_word():
    done = subprocess.run([sys.executable, "-c", UNLOCKED], env=dict(os.environ), cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert (done.returncode, done.stdout, done.stderr) == (0, "jjcad.log\n", "")
    assert "JJ CAD" in (logging_setup.logs_dir() / "jjcad.log").read_text(encoding="utf-8")


WRITER = (
    "import logging, sys; from jjcad.core import logging_setup; path = logging_setup.setup_logging(name='shared.log'); print(path.name, flush=True); "
    "sys.stdin.readline(); [logging.info('line %s %06d', path.name, n) for n in range(2000)]"
)


def test_two_processes_at_once_each_write_a_log_of_their_own_with_no_line_lost_and_the_next_takes_the_first_again():
    """Two MCP servers, or two windows, at once (item E8d; decision 589)."""
    logs = logging_setup.logs_dir()

    def start():
        proc = subprocess.Popen([sys.executable, "-c", WRITER], env=dict(os.environ), cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        return proc, proc.stdout.readline().strip()

    (first, one), (second, two) = start(), start()
    assert (one, two) == ("shared.log", "shared-2.log")
    for proc in (first, second):  # both write at once
        proc.stdin.write("go\n")
        proc.stdin.flush()
    assert [proc.wait(60) for proc in (first, second)] == [0, 0]
    for name in (one, two):
        said = [line.split()[-1] for line in (logs / name).read_text(encoding="utf-8").splitlines() if f" line {name} " in line]
        assert said == [f"{n:06d}" for n in range(2000)], f"{name} lost lines or holds another process's"
    third, name = start()
    third.communicate("go\n", timeout=60)
    assert name == "shared.log", "a log whose process has ended is taken again"


def test_a_launch_s_crash_reports_are_the_native_one_the_hook_and_what_shows_a_report(monkeypatch):
    made = []
    for name in ("collect_native_crashes", "install_native_crash_report"):
        monkeypatch.setattr(logging_setup, name, lambda name=name: made.append(name))
    monkeypatch.setattr(logging_setup, "install_crash_handler", made.append)
    logging_setup.install_crash_reports(print)
    assert made == ["collect_native_crashes", "install_native_crash_report", print]


def test_a_process_stopped_from_its_terminal_writes_no_crash_report(monkeypatch):
    seen = []
    monkeypatch.setattr(sys, "excepthook", lambda *a: seen.append(a[0]))
    logging_setup.install_crash_handler(lambda path, exc: seen.append(path))
    sys.excepthook(KeyboardInterrupt, KeyboardInterrupt(), None)
    assert seen == [KeyboardInterrupt] and list(logging_setup.crashes_dir().iterdir()) == []


def test_install_crash_handler_calls_back_and_chains(monkeypatch):
    seen = {}
    monkeypatch.setattr(sys, "excepthook", lambda *a: seen.setdefault("previous", a))
    logging_setup.install_crash_handler(lambda path, exc: seen.setdefault("report", (path, exc)))
    try:
        raise RuntimeError("unhandled")
    except RuntimeError as exc:
        sys.excepthook(type(exc), exc, exc.__traceback__)
    path, exc = seen["report"]
    assert path.exists() and "unhandled" in path.read_text(encoding="utf-8")
    assert seen["previous"][1] is exc
