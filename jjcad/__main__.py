"""Entry point: ``python -m jjcad``."""

import sys

from jjcad.core import logging_setup


def main(argv: list[str] | None = None) -> int:
    logging_setup.setup_logging()
    from jjcad.ui.app import run

    return run(argv if argv is not None else sys.argv)


if __name__ == "__main__":
    sys.exit(main())
