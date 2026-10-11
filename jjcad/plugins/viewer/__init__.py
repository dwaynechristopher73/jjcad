"""Built-in viewer plugin: the canvas (OCCT view), the ViewCube, the
navigation bar and the view commands. Registered through the public API
like any add-on (rule 2).

Regions: ``canvas`` (center slot), ``navbar`` (overlay_bottom slot).
View decoration: ``viewcube``.
Commands: ``view.fit``, ``view.home``, ``view.orbit``, ``view.pan``,
``view.zoom`` (modes), ``view.top`` ... ``view.iso`` (standard views),
``select.clear``, ``view.benchmark`` (load the one-million-triangle mesh and
show the frame rate), ``view.fps`` (toggle the frame-rate label).
"""

from __future__ import annotations

from jjcad.api import Plugin, PluginContext, Session
from jjcad.plugins.viewer.navbar import NavBar
from jjcad.plugins.viewer.viewcube import ViewCube
from jjcad.ui.viewer import ViewerWidget

STANDARD_VIEWS = [
    # command id, label, view name
    ("view.top", "Top", "top"),
    ("view.bottom", "Bottom", "bottom"),
    ("view.front", "Front", "front"),
    ("view.back", "Back", "back"),
    ("view.left", "Left", "left"),
    ("view.right", "Right", "right"),
    ("view.iso", "Isometric", "iso"),
]


def _view(session: Session):
    if session.view is None or getattr(session.view, "scene", None) is None:
        raise RuntimeError("No 3D view is available")
    return session.view


def fit(session: Session) -> None:
    _view(session).fit()


def home(session: Session) -> None:
    _view(session).home()


def clear_selection(session: Session) -> None:
    session.set_selection([])


def benchmark(session: Session) -> int:
    return _view(session).show_benchmark()


def toggle_fps(session: Session) -> None:
    _view(session).toggle_fps()


def _mode_command(mode: str):
    def command(session: Session) -> None:
        _view(session).set_mode(mode)

    command.__name__ = f"mode_{mode}"
    return command


def _view_command(name: str):
    def command(session: Session) -> None:
        _view(session).set_view(name)

    command.__name__ = f"view_{name}"
    return command


class ViewerPlugin(Plugin):
    name = "viewer"
    version = "0.1.0"

    def activate(self, ctx: PluginContext) -> None:
        ctx.register_command("view.fit", "Fit", fit, "View", icon="zoom-scan", tooltip="Fit the model in the view", shortcut="F6")
        ctx.register_command("view.home", "Home", home, "View", icon="home", tooltip="Home view (isometric)")
        ctx.register_command("view.orbit", "Orbit", _mode_command("orbit"), "View", icon="rotate-360", tooltip="Orbit with the left button (Shift + middle drag always orbits)")
        ctx.register_command("view.pan", "Pan", _mode_command("pan"), "View", icon="hand-move", tooltip="Pan with the left button (middle drag always pans)")
        ctx.register_command("view.zoom", "Zoom", _mode_command("zoom"), "View", icon="zoom-in", tooltip="Zoom with the left button (wheel always zooms)")
        for command_id, label, view_name in STANDARD_VIEWS:
            ctx.register_command(command_id, label, _view_command(view_name), "View", icon="cube", tooltip=f"{label} view")
        ctx.register_command("select.clear", "Clear selection", clear_selection, "Select", icon="x", tooltip="Deselect everything", shortcut="Esc")
        ctx.register_command("view.benchmark", "Benchmark", benchmark, "View", icon="bolt", tooltip="Load the one-million-triangle benchmark mesh and show the frame rate")
        ctx.register_command("view.fps", "Frame rate", toggle_fps, "View", icon="adjustments", tooltip="Show or hide the frame-rate readout")
        ctx.register_region("canvas", "center", ViewerWidget, "Canvas", order=0)
        ctx.register_region("navbar", "overlay_bottom", NavBar, "Navigation bar", order=0)
        ctx.register_view_decoration("viewcube", ViewCube, order=0)
