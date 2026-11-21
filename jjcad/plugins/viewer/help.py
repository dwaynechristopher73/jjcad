"""The viewer plugin's help records (Phase 2.5 item E17, decision 238): each command's one-liner, when to use it,
Fusion's command it matches (empty for a JJ CAD addition) and other words it is searched by."""

from __future__ import annotations

from jjcad.api import help_table


def _side(name: str, key: str) -> tuple[str, str, str, tuple[str, ...]]:
    return (
        f"Turns the camera to the {name.lower()} view and fits the model.",
        f"Use it to look square at the model from the {name.lower()}. The key {key} does the same from anywhere in the window.",
        f"ViewCube {name}",
        ("view", "orthographic", name.lower()),
    )


HELP = help_table(
    {
        "select.clear": (
            "Clears the selection.",
            "Use it to start a new selection from nothing. A navigation mode, and then an open command's dialog, are cleared first.",
            "",
            ("deselect", "escape", "select none"),
        ),
        "select.select": (
            "Selection is always on: click an object, and Ctrl-click or Shift-click for more.",
            "Use it to end a running tool and go back to picking. Drag a box on the canvas to select several objects at once.",
            "Select",
            ("pick", "choose"),
        ),
        "select.window": (
            "Drag a box: left to right selects what lies whole inside it, right to left what it touches.",
            "Use it to select many objects in one go. The direction of the drag decides whether touching the box is enough.",
            "Window Selection",
            ("box select", "crossing", "rubber band"),
        ),
        "view.back": _side("Back", "Ctrl+2"),
        "view.benchmark": (
            "Loads a one-million-triangle mesh and shows the frame rate.",
            "Use it to check that the graphics card draws a large model fast enough. The readout shows how many frames a second it draws.",
            "",
            ("performance", "fps", "speed test"),
        ),
        "view.bottom": _side("Bottom", "Ctrl+6"),
        "view.fit": (
            "Zooms and pans so the whole model fills the view.",
            "Use it when the model is lost off screen or too small to see. The strip under the navigation bar is kept clear.",
            "Fit",
            ("zoom to fit", "zoom extents", "frame"),
        ),
        "view.fps": (
            "Shows or hides the frame-rate readout.",
            "Use it to watch how fast the view draws while you turn a large model. Run it again to hide the readout.",
            "",
            ("frame rate", "performance"),
        ),
        "view.front": _side("Front", "Ctrl+1"),
        "view.grid_settings": (
            "Sets the sketch grid's spacing: adaptive with the zoom, or fixed with its major spacing and subdivisions.",
            "Use it when the grid's lines are too dense or too far apart for the sizes you draw. The setting is kept for the next start.",
            "Grid Settings",
            ("grid spacing", "snap grid"),
        ),
        "view.home": (
            "Returns the camera to the home view, the isometric corner, with the model fitted.",
            "Use it to get back to a known view after orbiting. With nothing to frame it shows the view the app starts with.",
            "Home",
            ("go home", "reset view"),
        ),
        "view.iso": (
            "Turns the camera to the isometric corner and fits the model.",
            "Use it to see three faces of the model at once. The key Ctrl+7 does the same from anywhere in the window.",
            "ViewCube corner",
            ("isometric", "3d view"),
        ),
        "view.isolate": (
            "Hides every body except the selected ones; run it again to show them all.",
            "Use it to work on one part of a crowded design. The hidden bodies are only out of sight and come back unchanged.",
            "Isolate",
            ("hide others", "show only", "unisolate"),
        ),
        "view.left": _side("Left", "Ctrl+3"),
        "view.look_at": (
            "Turns the camera to look straight at the selected flat face.",
            "Use it to see a face square on before sketching or measuring on it. Select one flat face first.",
            "Look At",
            ("face view", "normal to"),
        ),
        "view.orbit": (
            "Makes a left-button drag orbit the camera round the model.",
            "Use it when a mouse has no middle button to spare. A Shift and middle-button drag always orbits, whatever mode is on.",
            "Orbit",
            ("rotate view", "turn"),
        ),
        "view.pan": (
            "Makes a left-button drag slide the view without turning it.",
            "Use it to move the model across the screen. A middle-button drag always pans, whatever mode is on.",
            "Pan",
            ("move view", "scroll"),
        ),
        "view.right": _side("Right", "Ctrl+4"),
        "view.top": _side("Top", "Ctrl+5"),
        "view.zoom": (
            "Makes a left-button drag zoom the view in and out.",
            "Use it for a smooth zoom with the mouse button. The wheel always zooms, whatever mode is on.",
            "Zoom",
            ("magnify", "scale view"),
        ),
    }
)
