"""Entry point: ``python -m jjcad [--sample | --benchmark] [file]``.

``--step-worker <file> <out_dir>`` runs the STEP import worker instead of
the app (see ``jjcad.kernel.step_worker``). It is dispatched here, before
any Qt import, so the same entry point serves a frozen executable, where
``python -m`` is not available and the worker is ``app.exe --step-worker``.
"""

import sys

STEP_WORKER_FLAG = "--step-worker"


def main(argv: list[str] | None = None) -> int:
    argv = list(argv if argv is not None else sys.argv)
    if STEP_WORKER_FLAG in argv:
        from jjcad.kernel.step_worker import main as worker_main

        return worker_main(argv[argv.index(STEP_WORKER_FLAG) + 1 :])
    from jjcad.core import logging_setup

    logging_setup.setup_logging()
    from jjcad.ui.app import run

    return run(argv)


if __name__ == "__main__":
    sys.exit(main())
