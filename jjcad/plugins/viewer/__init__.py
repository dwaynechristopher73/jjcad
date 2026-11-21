"""Built-in viewer plugin: the canvas (OCCT view), the ViewCube, the
navigation bar and the view commands. Registered through the public API
like any add-on (rule 2).

Regions: ``canvas`` (center slot), ``navbar`` (overlay_bottom slot).
View decoration: ``viewcube``.
Commands: ``view.fit``, ``view.home``, ``view.orbit``, ``view.pan``,
``view.zoom`` (modes), ``view.top`` ... ``view.iso`` (standard views),
``select.clear``, ``view.benchmark`` (load the one-million-triangle mesh and
show the frame rate), ``view.fps`` (toggle the frame-rate label),
``view.look_at`` (face the selected planar face square on) and
``view.isolate`` (hide every body but the selected ones; Unisolate when
something is isolated) and ``view.grid_settings`` (Grid Settings, from the
navigation bar's Grids and Snaps menu; chunk 6b item N20). Marking menu
wedges (API 1.5): Fit at NE, Home at NW, Look At at SE, Isolate at SW.

Since Phase 2.5 item E5f the view commands, Look At, Isolate, Benchmark and Clear selection are typed operations of
class read: ``session.execute("view.top")`` turns the view, and with no 3D view it is refused with ``needs.view`` and
its sentence, never an exception. A button, a key and the marking menu reach the same ``execute`` through
``Session.invoke``; the callbacks stay for ``Session.run``'s old calls.
"""

from __future__ import annotations

from OCP.GeomAbs import GeomAbs_Plane

from typing import Any

from jjcad.api import ExecuteContext, Plugin, PluginContext, Session, coded
from jjcad.core.selection import kind_of_id
from jjcad.kernel import topo
from jjcad.plugins.viewer import grid_settings
from jjcad.plugins.viewer.navbar import NavBar
from jjcad.plugins.viewer.viewcube import ViewCube
from jjcad.ui.viewer import ViewerWidget
from jjcad.plugins.viewer.help import HELP
from jjcad.plugins.viewer.records import RECORDS

# Standard views with SolidWorks' keys (Fusion's default preset has none):
# Ctrl+1 front, Ctrl+2 back, Ctrl+3 left, Ctrl+4 right, Ctrl+5 top,
# Ctrl+6 bottom, Ctrl+7 isometric.
STANDARD_VIEWS = [
    # command id, label, view name, shortcut
    ("view.front", "Front", "front", "Ctrl+1"),
    ("view.back", "Back", "back", "Ctrl+2"),
    ("view.left", "Left", "left", "Ctrl+3"),
    ("view.right", "Right", "right", "Ctrl+4"),
    ("view.top", "Top", "top", "Ctrl+5"),
    ("view.bottom", "Bottom", "bottom", "Ctrl+6"),
    ("view.iso", "Isometric", "iso", "Ctrl+7"),
]


def _view(session: Session):
    if session.view is None or getattr(session.view, "scene", None) is None:
        raise coded(RuntimeError("No 3D view is available"), "needs.view")
    return session.view


def _typed(action):
    """A view command's ``execute`` (item E5f): the action on the session, answering nothing; a value it gives back
    goes in the answer under ``value``."""

    def execute(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
        value = action(ctx.session)
        return {} if value is None else {"value": value}

    execute.__name__ = f"execute_{getattr(action, '__name__', 'view')}"
    return execute


def fit(session: Session) -> None:
    _view(session).fit()


def home(session: Session) -> None:
    _view(session).home()


def clear_selection(session: Session) -> None:
    """Esc: disarm a navigation mode first; then a command's dialog with no
    sketch tool behind it is cancelled (X17); then the canvas interaction
    (a sketch tool exits with its dialog, a plane pick cancels, a sketch
    selection clears, never leaving the sketch, reference 14.1); otherwise
    clear the selection."""
    view = session.view
    if view is not None and getattr(view, "mode", None) is not None:
        view.set_mode(None)
        return
    editor = session.active_sketch if session.mode == "sketch" else None
    if getattr(editor, "tool", None) is None:
        # Change Active Units, Export DXF and SVG, Insert DXF: Esc ends the command as its Cancel (FUSION-REFERENCE
        # section 11; KB 12.1 "Cancel, Esc or the panel's x close the dialog and change nothing"); the window shortcut
        # takes Esc before any of them could see it, wherever the keyboard is
        cancel = getattr(session.ui, "cancel_command_dialog", None)
        if callable(cancel) and cancel():
            return
    interaction = getattr(view, "interaction", None)
    escape = getattr(interaction, "escape", None)
    if callable(escape) and escape():
        return
    session.set_selection([])


def select(session: Session) -> None:
    """Select and Window Selection, Fusion's SELECT panel (decision 268; Autodesk's "Selection in Fusion": "Selection is
    always active", "Window selection is the default selection mode"). With no tool running nothing changes, the
    selection included; while a sketch tool runs it ends that tool as Esc does (Confirm row U102: no Autodesk page
    found says what the click does then), and an armed navigation mode (Orbit, Pan or Zoom on the left button), which
    Esc disarms first, goes with it: after Select the left button selects."""
    view = session.view
    if view is not None and getattr(view, "mode", None) is not None:
        view.set_mode(None)
    editor = session.active_sketch if session.mode == "sketch" else None
    if getattr(editor, "tool", None) is not None:
        editor.escape()


def _status(session: Session, text: str, timeout_ms: int = 4000) -> None:
    status_bar = getattr(session.ui, "statusBar", None)
    if callable(status_bar):
        status_bar().showMessage(text, timeout_ms)


LOOK_AT_NEEDS = "Look At needs one flat face selected"
LOOKING_AT = "Looking at the selected face"  # plain words, never the face's own name such as F:Box1:top (chunk 6b item F7)


def planar_face_in_selection(session: Session):
    """``(body, face shape, face ID)`` when the selection is exactly one
    planar face, else None."""
    if len(session.selection) != 1 or kind_of_id(session.selection[0]) != "face":
        return None
    face_id = session.selection[0]
    for body in session.document.bodies.values():
        if face_id in body.names:
            face = body.names.shape_of(face_id)
            if topo.face_surface_type(face) == GeomAbs_Plane:
                return body, face, face_id
            return None
    return None


def look_at_enabled(session: Session):
    return True if planar_face_in_selection(session) is not None else LOOK_AT_NEEDS


def look_at(session: Session) -> None:
    """Fusion's Look At: turn the view square on to the selected flat face
    and centre it, keeping the zoom."""
    found = planar_face_in_selection(session)
    if found is None:
        raise ValueError(LOOK_AT_NEEDS)
    _body, face, _face_id = found
    _view(session).look_at(topo.face_centroid(face), topo.plane_normal(face))
    _status(session, LOOKING_AT)


def isolate_label(session: Session) -> str:
    return "Unisolate" if getattr(session.view, "isolated", False) else "Isolate"


def isolate_enabled(session: Session):
    view = session.view
    if view is None or getattr(view, "scene", None) is None:
        return False
    if view.isolated:
        return True
    if len(session.document.bodies) < 2:
        return "Isolate needs more than one body in the document"
    if not view.bodies_in_selection():
        return "Isolate needs a body, or a face, edge or vertex of one, selected"
    return True


def isolate(session: Session) -> None:
    """Hide every body except the selected ones; run again (Unisolate) to
    show them all. A view state, not part of the history, as in Fusion."""
    view = _view(session)
    if view.isolated:
        view.unisolate()
        _status(session, "All bodies shown")
        return
    kept = view.isolate()
    hidden = len(session.document.bodies) - len(kept)
    others = "body" if hidden == 1 else "bodies"
    _status(session, f"{', '.join(kept)} isolated, {hidden} other {others} hidden. Right-click, Unisolate shows them again")


def benchmark(session: Session) -> int:
    return _view(session).show_benchmark()


def toggle_fps(session: Session) -> None:
    _view(session).toggle_fps()


def fps_visible(session: Session) -> bool:
    return bool(getattr(session.view, "fps_visible", False))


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
        ctx.register_command("view.fit", "Fit", fit, "View", icon="zoom-scan", tooltip="Fit the model in the view", shortcut="F6", execute=_typed(fit))
        ctx.register_command("view.home", "Home", home, "View", icon="home", tooltip="Home view (isometric)", execute=_typed(home))
        # Navigation modes take the keys of Fusion's Inventor preset (F2 pan, F3 zoom, F4 orbit).
        ctx.register_command("view.orbit", "Orbit", _mode_command("orbit"), "View", icon="rotate-360", tooltip="Orbit with the left button (Shift + middle drag always orbits)", shortcut="F4")
        ctx.register_command("view.pan", "Pan", _mode_command("pan"), "View", icon="hand-move", tooltip="Pan with the left button (middle drag always pans)", shortcut="F2")
        ctx.register_command("view.zoom", "Zoom", _mode_command("zoom"), "View", icon="zoom-in", tooltip="Zoom with the left button (wheel always zooms)", shortcut="F3")
        for command_id, label, view_name, shortcut in STANDARD_VIEWS:
            ctx.register_command(command_id, label, _view_command(view_name), "View", icon="cube", tooltip=f"{label} view", shortcut=shortcut,
                                 execute=_typed(_view_command(view_name)))
        # Esc clears the selection (and ends a tool): a selection action, never what the marking menu's Repeat
        # repeats, which is the last command the user ran (reference 12; session 4f fix 4: after a spline and
        # Esc the top wedge read "Repeat Clear selection"); nor a new command, so a message shown until the next
        # command stays (decision 85)
        ctx.register_command("select.clear", "Clear selection", clear_selection, "Select", icon="x", tooltip="Deselect everything (a navigation mode, then an open command's dialog, is cleared first)", shortcut="Esc", repeatable=False,
                             within_command=True, execute=_typed(clear_selection))
        # Fusion's SELECT panel (decision 268): Select, and Window Selection, the one selection mode JJ CAD has (Freeform
        # and Paint selection, the Selection Tools, Selection Priority and the filters are backlog P10 and P11). Neither is
        # a new command to the status bar or the marking menu's Repeat: each ends the running tool as Esc does
        ctx.register_command("select.select", "Select", select, "Select", icon="select-window", repeatable=False, within_command=True,
                             tooltip="Selection is always on: click an object, Ctrl-click or Shift-click for more, drag a box for several. Clicked while a tool runs, ends that tool")
        ctx.register_command("select.window", "Window Selection", select, "Select", icon="select-window", repeatable=False, within_command=True,
                             tooltip="Drag a box on the canvas: left to right selects what lies whole inside it, right to left what it touches")
        ctx.register_command("view.benchmark", "Benchmark", benchmark, "View", icon="bolt", tooltip="Load the one-million-triangle benchmark mesh and show the frame rate",
                             execute=_typed(benchmark))
        ctx.register_command("view.fps", "Frame rate", toggle_fps, "View", icon="adjustments", tooltip="Show or hide the frame-rate readout", checked=fps_visible)
        ctx.register_command("view.look_at", "Look At", look_at, "View", icon="eye", tooltip="Look straight at the selected flat face", enabled=look_at_enabled,
                             execute=_typed(look_at))
        ctx.register_command(
            "view.isolate", "Isolate", isolate, "View", icon="eye-off",
            tooltip="Hide every body except the selected ones (again: show them all)",
            enabled=isolate_enabled, dynamic_label=isolate_label, repeatable=False, execute=_typed(isolate),
        )
        ctx.register_command(
            grid_settings.COMMAND, grid_settings.TITLE, grid_settings.grid_settings, "View", icon="grid-pattern",
            tooltip="Adaptive or Fixed grid spacing, Fixed's major spacing and subdivisions", repeatable=False,
        )
        ctx.register_command_dialog(grid_settings.COMMAND, grid_settings.grid_dialog)
        ctx.register_marking_menu_item("ne", "view.fit")
        ctx.register_marking_menu_item("nw", "view.home")
        ctx.register_marking_menu_item("se", "view.look_at")
        ctx.register_marking_menu_item("sw", "view.isolate")
        ctx.register_region("canvas", "center", ViewerWidget, "Canvas", order=0)
        ctx.register_region("navbar", "overlay_bottom", NavBar, "Navigation bar", order=0)
        ctx.register_view_decoration("viewcube", ViewCube, order=0)
        ctx.describe_commands(RECORDS)  # every command's typed record (API 1.18)
        ctx.describe_commands(HELP)  # every command's help record (item E17, decision 238; API 1.33)
