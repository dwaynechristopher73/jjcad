"""The ViewCube: OCCT's ``AIS_ViewCube`` drawn in the top-right corner of
the view. Registered as a view decoration (API 1.2), so it is built by the
canvas when the scene starts and removed with it."""

from __future__ import annotations

from OCP.AIS import AIS_ViewCube
from OCP.Aspect import Aspect_TOTP_RIGHT_UPPER
from OCP.Graphic3d import Graphic3d_TMF_TriedronPers, Graphic3d_TransformPers, Graphic3d_Vec2i
from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB

from jjcad.api import Session
from jjcad.ui.viewer import Scene

SIZE = 42.0  # cube edge in pixels
OFFSET = 90  # anchor offset from the top-right corner, pixels
DURATION = 0.4  # seconds for the view-change animation
BOX_COLOUR = (0.36, 0.36, 0.38)
TEXT_COLOUR = (0.92, 0.92, 0.92)
INNER_COLOUR = (0.22, 0.22, 0.24)


class ViewCube:
    def __init__(self, session: Session, scene: Scene) -> None:
        self.scene = scene
        cube = AIS_ViewCube()
        cube.SetSize(SIZE, True)
        cube.SetBoxColor(Quantity_Color(*BOX_COLOUR, Quantity_TOC_sRGB))
        cube.SetInnerColor(Quantity_Color(*INNER_COLOUR, Quantity_TOC_sRGB))
        cube.SetTextColor(Quantity_Color(*TEXT_COLOUR, Quantity_TOC_sRGB))
        cube.SetFontHeight(12.0)
        cube.SetDrawAxes(True)
        cube.SetDuration(DURATION)
        cube.SetFixedAnimationLoop(True)
        cube.SetTransformPersistence(
            Graphic3d_TransformPers(Graphic3d_TMF_TriedronPers, Aspect_TOTP_RIGHT_UPPER, Graphic3d_Vec2i(OFFSET, OFFSET))
        )
        self.ais = cube
        scene.context.Display(cube, False)

    def set_duration(self, seconds: float) -> None:
        self.ais.SetDuration(seconds)

    def teardown(self) -> None:
        self.scene.context.Remove(self.ais, False)
