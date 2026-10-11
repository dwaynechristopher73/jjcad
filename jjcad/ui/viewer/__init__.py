"""The OCCT viewer: a Qt-free ``Scene`` over V3d/AIS and the ``ViewerWidget``,
a ``QOpenGLWidget`` the scene renders into, so Qt composites the canvas
like any other widget (overlays, docks and status bar included)."""

from jjcad.ui.viewer.scene import VIEWS, Scene, SceneError, configure_surface_format
from jjcad.ui.viewer.widget import ViewerWidget

__all__ = ["Scene", "SceneError", "VIEWS", "ViewerWidget", "configure_surface_format"]
