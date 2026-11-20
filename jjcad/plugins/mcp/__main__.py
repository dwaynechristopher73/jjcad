"""``python -m jjcad.plugins.mcp``: the MCP add-on's server (``server.py``)."""

import sys

from jjcad.plugins.mcp.server import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
