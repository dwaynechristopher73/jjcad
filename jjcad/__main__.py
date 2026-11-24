"""Entry point: ``python -m jjcad [--sample | --benchmark] [file]``.

``--export-registry [file]`` writes the command registry as JSON (every
command's typed record; Phase 2.5 item E1a) to ``file``, or to standard
output, and exits: no window is made and no event loop runs.

``--mcp [--folder <folder> ...] [--allow-destructive] [--read-only]`` serves
JJ CAD over MCP's stdio transport on a design with no window (the bundled MCP
add-on, Phase 2.5 item E8; ``python -m jjcad.plugins.mcp`` is the same).

``--job <kind>`` runs a job's worker instead of the app (``jjcad.core.jobs``,
Phase 2.5 item E11; the STEP import is the kind ``import.step``). It is
dispatched here, before any Qt import, so the same entry point serves a
frozen executable, where ``python -m`` is not available and the worker is
``app.exe --job <kind>``.
"""

import sys

JOB_FLAG = "--job"
EXPORT_REGISTRY_FLAG = "--export-registry"
MCP_FLAG = "--mcp"  # the MCP add-on's server (Phase 2.5 item E8), with its own options after the flag


def export_registry(args: list[str]) -> int:
    """Load the built-in plugins and the user's, as a launch does, and write the registry's export."""
    from jjcad import api
    from jjcad.core import logging_setup
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import Registry

    registry = Registry()
    PluginManager(registry).load_all(logging_setup.user_plugins_dir())
    text = Registry.dumps(api.registry_json(registry))
    if args and not args[0].startswith("-"):
        with open(args[0], "w", encoding="utf-8", newline="\n") as target:
            target.write(text)
    elif sys.stdout is None:  # a windowed build has no standard output: the export needs its file named
        return 2
    else:
        sys.stdout.reconfigure(encoding="utf-8", newline="\n")
        sys.stdout.write(text)
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = list(argv if argv is not None else sys.argv)
    if JOB_FLAG in argv:
        from jjcad.core.jobs import worker_main

        return worker_main(argv[argv.index(JOB_FLAG) + 1 :])
    if EXPORT_REGISTRY_FLAG in argv:
        return export_registry(argv[argv.index(EXPORT_REGISTRY_FLAG) + 1 :])
    if MCP_FLAG in argv:  # before any Qt import, as the worker is: the server has no window
        from jjcad.plugins.mcp.server import main as serve

        return serve(argv[argv.index(MCP_FLAG) + 1 :])
    from jjcad.core import logging_setup

    logging_setup.setup_logging()
    logging_setup.collect_native_crashes()
    logging_setup.install_native_crash_report()  # kept open while the app runs, for a crash no Python hook sees (item E13)
    from jjcad.ui.app import run

    try:
        return run(argv)
    finally:
        logging_setup.close_native_crash_report()


if __name__ == "__main__":
    sys.exit(main())
