"""The bundled MCP add-on (Phase 2.5 item E8): JJ CAD served over MCP's stdio transport, on a design with no window.

The server runs in a process of its own (``python -m jjcad.plugins.mcp``, or ``python -m jjcad --mcp``), which alone
imports the MCP SDK and its tree (decision 303: the ``mcp`` install group); loaded in the app, as every built-in
plugin is, the add-on registers nothing and imports nothing of the SDK. Its tools are ``tools.py``, the SDK's glue
``server.py`` and the off-screen picture ``screenshot.py``.
"""

from __future__ import annotations

from jjcad.api import Plugin, PluginContext


class McpPlugin(Plugin):
    name = "mcp"
    version = "1.0.0"

    def activate(self, ctx: PluginContext) -> None:
        """Nothing in the app: the server is a process of its own, serving the commands the other plugins register."""
