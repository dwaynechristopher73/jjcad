import logging
import sys

from jjcad.core import logging_setup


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
    # calling again does not add a second handler
    logging_setup.setup_logging()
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
