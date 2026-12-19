"""Qt-free wrapper over the OCCT viewer (V3d_Viewer, V3d_View,
AIS_InteractiveContext).

The scene owns the graphic driver, one view and the interactive context. It
renders into an OpenGL context and framebuffer that the host (a
``QOpenGLWidget``) owns: ``attach_external`` binds the view to the host's GL
context, and ``render_frame`` wraps whatever framebuffer is bound when the
host paints. It shows the bodies of a document, answers picks with stable
element IDs, keeps the OCCT selection (faces, edges, vertices, bodies) in
Fusion-like highlight colours, selects by rectangle (box selection), drives
the camera (orbit, pan, zoom, fit, standard views, look at a face), hides
bodies (Isolate) and dumps frames to PNG. All pixel coordinates here are *physical* pixels; the
Qt widget converts from logical coordinates with the device pixel ratio.

Sketches (Phase 2): ``show_sketch`` displays one sketch as an ``AIS_Shape``
per display style (a compound of its edges in that colour and line style)
plus one presentation of hollow markers for its free endpoints. The sketch
being edited sits on the topmost Z layer, over the bodies (plan departure
1.2, the stand-in for Fusion's Slice); on Finish it goes back to the
default layer and is depth-tested like the bodies. Sketch presentations are
never pickable through OCCT in Phase 2 (hit testing is done in Python on
the projected geometry). ``show_sketch_grid`` draws the grid and in-plane
axes on the sketch plane, ``show_origin_planes`` the three translucent
squares a Create Sketch waits on (``pick_origin_plane`` says which one is
under a pixel), and ``save_camera`` / ``restore_camera`` keep the view to
go back to on Finish Sketch.

Redraws are requested, not performed: ``redraw()`` calls the host's
``request_redraw`` hook (``QWidget.update``), and the host paints when Qt
composites. Anything that needs the GL context outside a paint (dumps,
release) runs inside the host's ``make_current``/``done_current`` hooks.

Nothing in this module imports Qt, so it can be driven from tests and from
headless tools.
"""

from __future__ import annotations

import ctypes
import io
import logging
import math
import sys
from collections.abc import Callable
from typing import Any

from OCP.AIS import (
    AIS_InteractiveContext,
    AIS_InteractiveObject,
    AIS_NListOfEntityOwner,
    AIS_SelectionScheme,
    AIS_Shaded,
    AIS_Shape,
    AIS_Triangulation,
)
from OCP.BRep import BRep_Tool
from OCP.Aspect import (
    Aspect_DisplayConnection,
    Aspect_NeutralWindow,
    Aspect_TOHM_COLOR,
    Aspect_TOL_DASH,
    Aspect_TOL_SOLID,
    Aspect_TOM_BALL,
    Aspect_TOM_O,
    Aspect_TOM_O_POINT,
    Aspect_TOM_PLUS,
)
from OCP.Bnd import Bnd_Box
from OCP.BRep import BRep_Builder
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeVertex
from OCP.GeomAbs import GeomAbs_Line
from OCP.gp import gp_Dir, gp_Pnt
from OCP.Graphic3d import (
    Graphic3d_BT_RGB,
    Graphic3d_Camera,
    Graphic3d_DiagnosticInfo_Basic,
    Graphic3d_MaterialAspect,
    Graphic3d_NameOfMaterial,
    Graphic3d_ShaderObject,
    Graphic3d_ShaderProgram,
    Graphic3d_TOS_FRAGMENT,
    Graphic3d_TOS_VERTEX,
    Graphic3d_TypeOfReflection,
    Graphic3d_Vec2i,
    Graphic3d_ZLayerId_Default,
    Graphic3d_ZLayerId_Topmost,
    Graphic3d_ZLayerSettings,
)
from OCP.Image import Image_AlienPixMap
from OCP.OpenGl import OpenGl_Context, OpenGl_FrameBuffer, OpenGl_GraphicDriver
from OCP.Poly import Poly_Triangulation
from OCP.Prs3d import Prs3d_Drawer, Prs3d_LineAspect, Prs3d_PointAspect, Prs3d_TypeOfHighlight
from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
from OCP.SelectMgr import SelectMgr_EntityOwner
from OCP.StdPrs import StdPrs_ToolTriangulatedShape
from OCP.StdSelect import StdSelect_BRepOwner
from OCP.TCollection import TCollection_AsciiString
from OCP.TColStd import TColStd_IndexedDataMapOfStringString, TColStd_SequenceOfInteger
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_VERTEX
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS, TopoDS_Compound, TopoDS_Shape
from OCP.V3d import V3d_ImageDumpOptions, V3d_TypeOfOrientation, V3d_View, V3d_Viewer

from jjcad.core.document import Body, Document
from jjcad.core.errors import coded
from jjcad.core.selection import DEFAULT_FILTER, check_filter
from jjcad.core.sketch.display import base_style, shown_fixed_points, style_groups
from jjcad.core.sketch import shown as large_sketch
from jjcad.kernel.shown import Drawn, point_array
from jjcad.ui import theme

log = logging.getLogger(__name__)

# Standard views, Z up as in Fusion. "home" is the isometric default.
VIEWS: dict[str, V3d_TypeOfOrientation] = {
    "top": V3d_TypeOfOrientation.V3d_TypeOfOrientation_Zup_Top,
    "bottom": V3d_TypeOfOrientation.V3d_TypeOfOrientation_Zup_Bottom,
    "front": V3d_TypeOfOrientation.V3d_TypeOfOrientation_Zup_Front,
    "back": V3d_TypeOfOrientation.V3d_TypeOfOrientation_Zup_Back,
    "left": V3d_TypeOfOrientation.V3d_TypeOfOrientation_Zup_Left,
    "right": V3d_TypeOfOrientation.V3d_TypeOfOrientation_Zup_Right,
    "iso": V3d_TypeOfOrientation.V3d_TypeOfOrientation_Zup_AxoRight,
}
HOME_VIEW = "iso"
FIT_MARGIN = 0.05  # fraction of the view kept clear around the model on fit
BACKGROUND = (0.157, 0.157, 0.157)  # flat dark grey, matches the UI theme
BODY_COLOUR = (0.60, 0.63, 0.67)  # mid steel grey, Fusion-like
WHEEL_ZOOM_STEP = 1.15  # zoom factor per wheel notch
HOVER_COLOUR = (110 / 255, 190 / 255, 255 / 255)  # pale blue, Fusion-like pre-select
SELECTED_COLOUR = (0 / 255, 150 / 255, 215 / 255)  # Fusion blue
HIGHLIGHT_LINE_WIDTH = 3.0  # hovered and selected edges
HIGHLIGHT_POINT_SCALE = 3.0  # hovered and selected vertices (marker scale)
PICK_TOLERANCE = 4  # logical pixels around the cursor; the widget scales it
# OCCT selection modes of an AIS_Shape per element kind; 0 is the whole body.
SELECTION_MODES = {
    "face": AIS_Shape.SelectionMode_s(TopAbs_FACE),
    "edge": AIS_Shape.SelectionMode_s(TopAbs_EDGE),
    "vertex": AIS_Shape.SelectionMode_s(TopAbs_VERTEX),
    "body": 0,
}


# Sketch display styles -> (colour 0-255, dashed, line width); see core.sketch.display.
SKETCH_STYLES: dict[str, tuple[tuple[int, int, int], bool, float]] = {}
for _name, _rgb, _width in (
    ("under", theme.SKETCH_UNDER, theme.SKETCH_LINE_WIDTH),
    ("constrained", theme.SKETCH_CONSTRAINED, theme.SKETCH_LINE_WIDTH),
    ("fixed", theme.SKETCH_FIXED, theme.SKETCH_LINE_WIDTH),
    ("selected", theme.SKETCH_SELECTED, theme.SKETCH_SELECTED_WIDTH),
    ("conflicting", theme.SKETCH_CONFLICT, theme.SKETCH_LINE_WIDTH),
    ("hover", theme.SKETCH_HOVER, theme.SKETCH_HOVER_WIDTH),
):
    SKETCH_STYLES[_name] = (_rgb, False, _width)
    SKETCH_STYLES[f"{_name}_dashed"] = (_rgb, True, _width)
GRID_PRIORITY = 1  # drawn under the sketch edges within a Z layer
SKETCH_PRIORITY = 7
ORIGIN_PLANE_NAMES = ("XY", "XZ", "YZ")


class SceneError(RuntimeError):
    """The OpenGL view could not be created (no display, no usable driver)."""

    code = "viewer.scene"


def _colour(rgb: tuple[float, float, float]) -> Quantity_Color:
    return Quantity_Color(rgb[0], rgb[1], rgb[2], Quantity_TOC_sRGB)


def _rgb255(rgb: tuple[int, int, int]) -> Quantity_Color:
    return _colour((rgb[0] / 255, rgb[1] / 255, rgb[2] / 255))


# A sketch point's marker (Aspect_TOM_O at 7/3 and Aspect_TOM_PLUS at 1.5, each a 13 x 13 px OCCT point sprite of 1 px
# strokes; Aspect_TOM_O_POINT for a marked point) samples its bitmap from gl_PointCoord with no snapping of its centre.
# A centre exactly on a pixel's edge, as every clicked point's is (a click's place is a whole pixel's corner, and the
# point projects back onto it: ``Scene.eye_ray``, ``V3d_View.ConvertWithProj`` before it), samples on texel edges, and the nearest lookup repeats or skips rows:
# the cross bar or the circle's bottom row went (chunk 6b item F14, ``tools/spikes/sketch_point_marker.py``). This
# program puts each sprite's centre on the pixel grid first, an odd sprite on a pixel's centre and an even one on its
# corner, which is where every other position already draws it, so only a marker on an exact edge changes. Its
# fragment stage is OCCT's own for an alpha bitmap sprite. GLSL 1.20 (every compatibility context; gl_PointCoord is
# 1.20's, and Mesa refuses it in the 1.10 a header-less program gets); the bitmap's alpha read as `.a`, which holds in
# the compatibility profile Qt's default format gives (a core profile stores it as GL_R8, read `.r`); no clip planes,
# which no JJ CAD view sets. A program that does not build leaves OCCT's own sprite program drawing, and its GLSL
# error printed (TKOpenGl), which the marker test fails on.
_SNAPPED_MARKER_VERTEX = """
uniform vec4 occViewport;
void main()
{
  vec4 aPos = occProjectionMatrix * occWorldViewMatrix * occModelWorldMatrix * occVertex;
  vec2 aWin = (aPos.xy / aPos.w * 0.5 + 0.5) * occViewport.zw;
  float anOdd = 0.5 * mod (occPointSize, 2.0);
  aWin = floor (aWin + vec2 (0.5 - anOdd)) + vec2 (anOdd);
  aPos.xy = (aWin / occViewport.zw * 2.0 - 1.0) * aPos.w;
  gl_Position = aPos;
}
"""
_SNAPPED_MARKER_FRAGMENT = """
uniform sampler2D occSamplerPointSprite;
void main()
{
  vec4 aColor = occColor;
  aColor.a = occTexture2D (occSamplerPointSprite, vec2 (gl_PointCoord.x, 1.0 - gl_PointCoord.y)).a;
  if (aColor.a <= 0.1) discard;
  occSetFragColor (aColor);
}
"""
_snapped_marker_program: Graphic3d_ShaderProgram | None = None


def _sketch_point_aspect(marker, colour: Quantity_Color, scale: float) -> Prs3d_PointAspect:
    """A sketch point's marker aspect (one of OCCT's bitmap markers), drawn whole at any sub-pixel place (F14)."""
    global _snapped_marker_program
    if _snapped_marker_program is None:
        program = Graphic3d_ShaderProgram()
        program.SetHeader(TCollection_AsciiString("#version 120"))
        program.AttachShader(Graphic3d_ShaderObject.CreateFromSource_s(Graphic3d_TOS_VERTEX, TCollection_AsciiString(_SNAPPED_MARKER_VERTEX)))
        program.AttachShader(Graphic3d_ShaderObject.CreateFromSource_s(Graphic3d_TOS_FRAGMENT, TCollection_AsciiString(_SNAPPED_MARKER_FRAGMENT)))
        _snapped_marker_program = program
    aspect = Prs3d_PointAspect(marker, colour, scale)
    aspect.Aspect().SetShaderProgram(_snapped_marker_program)
    return aspect


def _compound(shapes) -> TopoDS_Compound:
    builder = BRep_Builder()
    compound = TopoDS_Compound()
    builder.MakeCompound(compound)
    for shape in shapes:
        builder.Add(compound, shape)
    return compound


_MESH_DRAWER = Prs3d_Drawer()  # OCCT's defaults, as an AIS_Shape's: a deflection of 0.1 % relative to the shape's size, 20 degrees


def _mesh_each(shapes) -> None:
    """Mesh each sketch shape at its own size before the shapes go into one compound (decision 77(b)). OCCT meshes a
    compound whole at a deflection taken from its largest side and BRepMesh drops segments shorter than a tenth of
    that, so a 0.5 mm circle beside a 6 m line drew as a diamond (4 segments; 36 alone) and a small fillet arc as a
    chord. A shape already meshed that finely is left as it is, and the compound's own meshing keeps these finer
    meshes (measured: the circle draws round with the compound's auto-triangulation on). Only a shape with a curved
    edge is meshed here: a straight edge draws as its two ends at any deflection, and meshing 400 lines alone took
    6.5 ms a redisplay on this PC, which turned run 346's 400-edge redisplay limit red on the runner."""
    for shape in shapes:
        if _curved(shape):
            StdPrs_ToolTriangulatedShape.Tessellate_s(shape, _MESH_DRAWER)


def _curved(shape) -> bool:
    """Whether a shape has an edge that is not a straight line (0.9 ms for 400 edges on this PC)."""
    explorer = TopExp_Explorer(shape, TopAbs_EDGE)
    while explorer.More():
        if BRepAdaptor_Curve(TopoDS.Edge_s(explorer.Current())).GetType() != GeomAbs_Line:
            return True
        explorer.Next()
    return False


def _matte_material() -> Graphic3d_MaterialAspect:
    """A material whose colour reads the same from every angle: the default
    material with the specular reflection switched off."""
    material = Graphic3d_MaterialAspect(Graphic3d_NameOfMaterial.Graphic3d_NameOfMaterial_DEFAULT)
    material.SetSpecularColor(Quantity_Color(0.0, 0.0, 0.0, Quantity_TOC_sRGB))
    material.SetReflectionModeOff(Graphic3d_TypeOfReflection.Graphic3d_TOR_SPECULAR)
    return material


def configure_surface_format() -> None:
    """Default GL surface format for the application: depth and stencil
    buffers for OCCT. Must run before the QApplication is created."""
    from PySide6.QtGui import QSurfaceFormat

    fmt = QSurfaceFormat(QSurfaceFormat.defaultFormat())
    fmt.setDepthBufferSize(24)
    fmt.setStencilBufferSize(8)
    QSurfaceFormat.setDefaultFormat(fmt)


def native_handle_capsule(handle: int):
    """Wrap a native window handle (an HWND) as a PyCapsule, which is how the
    OCP bindings pass raw pointers (``WNT_Window(theHandle: capsule)``)."""
    new_capsule = ctypes.pythonapi.PyCapsule_New
    new_capsule.restype = ctypes.py_object
    new_capsule.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_void_p]
    return new_capsule(int(handle), None, None)


def native_handle(handle: int):
    """The native window handle in the form the platform binding expects:
    a PyCapsule holding the HWND on Windows, a plain int (X window) elsewhere."""
    return native_handle_capsule(handle) if sys.platform == "win32" else int(handle)


class Scene:
    def __init__(self) -> None:
        try:
            self.display = Aspect_DisplayConnection()
            self.driver = OpenGl_GraphicDriver(self.display, False)
        except Exception as exc:  # OCCT raises Standard_Failure subclasses
            raise coded(SceneError("Cannot start the OpenGL driver"), "viewer.scene", detail=f"{type(exc).__name__}: {exc}") from exc
        # The host owns the GL context and the framebuffer: OCCT must not
        # swap buffers or draw to the system buffer.
        caps = self.driver.ChangeOptions()
        caps.buffersNoSwap = True
        caps.buffersOpaqueAlpha = True
        caps.useSystemBuffer = False
        # Qt's framebuffer is plain RGBA8 and its blit to the screen does not
        # decode sRGB, so OCCT writes gamma-space colours directly; on-screen
        # pixels then equal the offscreen dump (an sRGB texture format showed
        # the background at 5 instead of 40 on screen).
        caps.sRGBDisable = True
        self.viewer = V3d_Viewer(self.driver)
        self.viewer.SetDefaultLights()
        self.viewer.SetLightOn()
        self.context = AIS_InteractiveContext(self.viewer)
        self.grid_layer = self._add_grid_layer()
        drawer = self.context.DefaultDrawer()
        drawer.SetFaceBoundaryDraw(True)
        self.selection_filter: frozenset[str] = DEFAULT_FILTER
        self.pick_tolerance = PICK_TOLERANCE
        self._last_pointer: tuple[int, int] | None = None  # last detect position, to restore hover after a dump
        self._style_highlights()
        self.view: V3d_View = self.viewer.CreateView()
        self.view.SetBackgroundColor(_colour(BACKGROUND))
        self.view.SetImmediateUpdate(False)
        self._default_camera = self.save_camera()  # the camera the view starts with: the default home view's (decision 249)
        self.window: Aspect_NeutralWindow | None = None
        self._bodies: dict[str, tuple[AIS_Shape, Body]] = {}
        self.hidden_bodies: set[str] = set()  # Isolate: bodies erased from the view (kept across regeneration)
        self._meshes: dict[str, tuple[AIS_Triangulation, int]] = {}  # name -> presentation, triangle count
        self._sketches: dict[str, dict[str, Any]] = {}  # sketch name -> {"styles": {style: AIS_Shape}, "points": AIS_Shape | None, "active": bool}
        self._previews: list[Drawn] = []  # drawings shown before they are the design's (``show_preview``, item E28)
        self._grid: AIS_Shape | None = None
        self._grid_axes: AIS_Shape | None = None
        self._grid_minor: AIS_Shape | None = None  # a Fixed grid's minor lines (chunk 6b item N20)
        self._origin_planes: dict[str, AIS_Shape] = {}
        self._decorations: list[tuple[str, Any]] = []
        self.renderer: dict[str, str] = {}
        # Host hooks (set by the widget).
        self.request_redraw: Callable[[], None] | None = None
        self.make_current: Callable[[], None] = lambda: None
        self.done_current: Callable[[], None] = lambda: None
        self._default_fbo: OpenGl_FrameBuffer | None = None

    # -- host GL context ------------------------------------------------------
    def attach_external(self, handle: int, width: int, height: int) -> None:
        """Bind the view to the GL context that is current right now (the
        host widget's). ``handle`` is the native handle of the host's
        top-level window, which that context can be made current on."""
        try:
            gl_context = OpenGl_Context()
            if not gl_context.Init(False):
                raise SceneError("OpenGL context could not be wrapped")
            self.window = Aspect_NeutralWindow()
            self.window.SetVirtual(True)
            self.window.SetNativeHandle(native_handle(handle))
            self.window.SetSize(max(int(width), 1), max(int(height), 1))
            self.view.SetWindow(self.window, gl_context.RenderingContext())
        except SceneError:
            self.window = None
            raise
        except Exception as exc:
            self.window = None
            raise coded(SceneError("Cannot attach the OpenGL view to the host context"), "viewer.scene", detail=f"{type(exc).__name__}: {exc}") from exc
        self.renderer = self._read_renderer()
        log.info(
            "OpenGL vendor=%s renderer=%s version=%s",
            self.renderer.get("vendor", "?"), self.renderer.get("renderer", "?"), self.renderer.get("version", "?"),
        )

    def render_frame(self) -> bool:
        """Draw one frame into the framebuffer bound in the current GL
        context (called from the host's paint). Returns True when a
        decoration animation wants another frame."""
        if self.window is None:
            return False
        gl_window = self.view.View().GlWindow()
        if gl_window is None:
            return False
        gl_context = gl_window.GetGlContext()
        fbo = gl_context.DefaultFrameBuffer()
        if fbo is None:
            fbo = OpenGl_FrameBuffer()
            gl_context.SetDefaultFrameBuffer(fbo)
        if not fbo.InitWrapper(gl_context):
            log.error("Could not wrap the host framebuffer")
            return False
        size = fbo.GetVPSize()
        if (size.x(), size.y()) != self.size():
            self.window.SetSize(size.x(), size.y())
            self.view.MustBeResized()
            self.view.Invalidate()
        self.view.InvalidateImmediate()
        self.view.Redraw()
        animating = False
        for _name, decoration in self._decorations:
            tick = getattr(decoration, "tick", None)
            if callable(tick) and tick():
                animating = True
        return animating

    def _read_renderer(self) -> dict[str, str]:
        info = TColStd_IndexedDataMapOfStringString()
        self.view.DiagnosticInformation(info, Graphic3d_DiagnosticInfo_Basic)
        raw = {info.FindKey(i).ToCString(): info.FindFromIndex(i).ToCString() for i in range(1, info.Extent() + 1)}
        return {
            "vendor": raw.get("GLvendor", ""),
            "renderer": raw.get("GLdevice", ""),
            "version": raw.get("GLversion", ""),
        }

    @property
    def is_attached(self) -> bool:
        return self.window is not None

    def size(self) -> tuple[int, int]:
        """Physical pixel size of the render target."""
        if self.window is None:
            return (0, 0)
        width, height = self.window.Size()
        return (int(width), int(height))

    def redraw(self) -> None:
        """Ask the host to paint a new frame."""
        if self.window is not None and self.request_redraw is not None:
            self.request_redraw()

    def release(self) -> None:
        """Drop everything that holds GL resources. Runs inside the host's
        context so OCCT can free them. The OCCT objects themselves die here
        too, under this scene's own context, never later: a scene some Python
        frame still holds (a failed test's assertion kept ``canvas.scene``,
        S124) would otherwise carry them to the garbage collector, where
        OCCT's context destructor deletes its GL objects by name in whatever
        context is current at that moment, the next window's, whose buffers
        of the same names then vanish under its next draw (the Redraw fault,
        fault session R1)."""
        if "driver" not in vars(self):
            return  # released already
        self.make_current()
        try:
            self._teardown_decorations()
            self.context.RemoveAll(False)
            for entry in self._sketches.values():
                self._remove_arrays(entry)
            for drawn in self._previews:
                drawn.remove()
            self._previews.clear()
            self._bodies.clear()
            self._meshes.clear()
            self._sketches.clear()
            self._origin_planes.clear()
            self._grid = self._grid_axes = self._grid_minor = None
            if self.window is not None:
                self.view.Remove()
        finally:
            # Under the widget's context even when a decoration or OCCT raised above: dropping the
            # handles here is what keeps the destructors out of the garbage collector.
            self.window = None
            for name in ("context", "view", "viewer", "driver", "display"):
                vars(self).pop(name, None)
            self.done_current()

    def _teardown_decorations(self) -> None:
        """Each decoration drops what it holds, its OCCT objects among them (a clicked ViewCube's
        animation holds the view); one that raises is logged and the rest still run. A method of
        its own, so no local keeps a decoration alive past the handles' deletion in ``release``."""
        for name, decoration in self._decorations:
            teardown = getattr(decoration, "teardown", None)
            if callable(teardown):
                try:
                    teardown()
                except Exception:  # noqa: BLE001 - one bad decoration must not keep the GL objects alive
                    log.exception("Could not tear down view decoration %s", name)
        self._decorations.clear()

    # -- content ------------------------------------------------------------
    def show_document(self, document: Document, fit: bool = False) -> None:
        """Display every body of ``document`` as a shaded solid."""
        for ais, _body in self._bodies.values():
            self.context.Remove(ais, False)
        self._bodies.clear()
        for body in document.bodies.values():
            ais = AIS_Shape(body.shape)
            ais.SetColor(_colour(BODY_COLOUR))
            ais.SetMaterial(Graphic3d_MaterialAspect(Graphic3d_NameOfMaterial.Graphic3d_NameOfMaterial_DEFAULT))
            ais.SetDisplayMode(AIS_Shaded)
            self.context.Display(ais, False)
            self._activate_modes(ais)
            self._bodies[body.id] = (ais, body)
            if body.id in self.hidden_bodies:
                self.context.Erase(ais, False)
        self.hidden_bodies &= set(self._bodies)
        # Sketches of the document, depth-tested; the one being edited is
        # shown again on the topmost layer by the sketch plugin.
        active = {name for name, entry in self._sketches.items() if entry["active"]}
        for name in list(self._sketches):
            if name not in document.sketches:
                self.remove_sketch(name)
        for name, result in document.sketches.items():
            if name in active:
                continue
            self.show_sketch_result(result)
        if fit:
            self.fit()
        else:
            self.redraw()

    def body_count(self) -> int:
        return len(self._bodies)

    def body_ids(self) -> list[str]:
        return list(self._bodies)

    def body_of(self, element_id: str) -> str | None:
        """The body an element ID (or body ID) belongs to, or None."""
        if element_id in self._bodies:
            return element_id
        for body_id, (_ais, body) in self._bodies.items():
            if element_id in body.names:
                return body_id
        return None

    def set_hidden_bodies(self, ids) -> None:
        """Erase ``ids`` from the view and show every other body (Isolate).
        Hidden bodies are not pickable and are not part of a fit."""
        self.hidden_bodies = {i for i in ids if i in self._bodies}
        for body_id, (ais, _body) in self._bodies.items():
            if body_id in self.hidden_bodies:
                self.context.Erase(ais, False)
            else:
                self.context.Display(ais, False)
        self.redraw()

    # -- meshes ---------------------------------------------------------------
    def show_mesh(self, name: str, mesh: Poly_Triangulation, fit: bool = False) -> None:
        """Display a triangle mesh (not part of the document; not pickable).
        The same name replaces the previous mesh."""
        self.remove_mesh(name)
        ais = AIS_Triangulation(mesh)  # one display mode (0): shaded with normals
        ais.SetColor(_colour(BODY_COLOUR))
        ais.SetMaterial(Graphic3d_MaterialAspect(Graphic3d_NameOfMaterial.Graphic3d_NameOfMaterial_DEFAULT))
        self.context.Display(ais, False)
        self._meshes[name] = (ais, mesh.NbTriangles())
        if fit:
            self.fit()
        else:
            self.redraw()

    def remove_mesh(self, name: str) -> None:
        entry = self._meshes.pop(name, None)
        if entry is not None:
            self.context.Remove(entry[0], False)
            self.redraw()

    def mesh_names(self) -> list[str]:
        return list(self._meshes)

    def triangle_count(self) -> int:
        """Triangles on screen: meshes plus the tessellation of every body."""
        total = sum(count for _ais, count in self._meshes.values())
        location = TopLoc_Location()
        for _ais, body in self._bodies.values():
            explorer = TopExp_Explorer(body.shape, TopAbs_FACE)
            while explorer.More():
                triangulation = BRep_Tool.Triangulation_s(TopoDS.Face_s(explorer.Current()), location)
                if triangulation is not None:
                    total += triangulation.NbTriangles()
                explorer.Next()
        return total

    # -- sketches (Phase 2) ---------------------------------------------------------
    def show_sketch(self, name: str, styled_edges: dict[str, list[TopoDS_Shape]], free_points, active: bool = False, point_rgb: tuple[int, int, int] | None = None, marked_points: dict[str, list] | None = None, faces=(), selected_faces=(), arrays: large_sketch.SketchArrays | None = None) -> None:
        """Display (or replace) one sketch: ``styled_edges`` maps a style of
        ``SKETCH_STYLES`` to the edges (or vertices) drawn in it, and
        ``free_points`` are the 3D points drawn as hollow dots. ``active``
        puts the sketch on the topmost layer, over the bodies.
        ``marked_points`` maps a style (``fixed``, ``selected``, ``hover``) to
        3D points drawn as a ring with a centre dot in that style's colour (a
        fixed, selected or hovered endpoint or centre, chunks 2 and 6b F11; the
        selected and hovered over the fixed). ``faces`` are the closed
        profiles, shaded in the translucent fill under the edges;
        ``selected_faces`` take the accent fill (a picked profile).
        ``arrays`` is a large sketch made ready to draw beforehand
        (``core.sketch.shown``, item E28): all of it is shown from them, the
        edges and points given beside them over it (what is selected or
        hovered), and the same arrays given again cost nothing."""
        entry = self._sketches.get(name)
        if entry is None:
            entry = {"styles": {}, "points": None, "marked": {}, "active": active}
            self._sketches[name] = entry
        entry.setdefault("marked", {})
        entry["active"] = active
        layer = Graphic3d_ZLayerId_Topmost if active else Graphic3d_ZLayerId_Default
        self._show_arrays(entry, arrays, layer, point_rgb)
        over = 0 if arrays is None else 1  # what is selected or hovered is drawn over the arrays
        for style, ais in list(entry["styles"].items()):
            if style not in styled_edges or not styled_edges[style]:
                self.context.Remove(ais, False)
                del entry["styles"][style]
        for style, shapes in styled_edges.items():
            if not shapes:
                continue
            if style not in SKETCH_STYLES:
                raise ValueError(f"Unknown sketch style {style!r}")
            rgb, dashed, width = SKETCH_STYLES[style]
            _mesh_each(shapes)
            compound = _compound(shapes)
            ais = entry["styles"].get(style)
            if ais is None:
                ais = AIS_Shape(compound)
                self._style_sketch_shape(ais, rgb, dashed, width)
                self.context.Display(ais, 0, -1, False)
                self.context.Deactivate(ais)  # never picked through OCCT in Phase 2
                entry["styles"][style] = ais
            else:
                ais.SetShape(compound)
                self.context.Redisplay(ais, False)
            self.context.SetZLayer(ais, layer)
            self.context.SetDisplayPriority(ais, SKETCH_PRIORITY + over)
        points = [BRepBuilderAPI_MakeVertex(gp_Pnt(*p)).Vertex() for p in free_points]
        if entry["points"] is not None and not points:
            self.context.Remove(entry["points"], False)
            entry["points"] = None
        elif points:
            compound = _compound(points)
            ais = entry["points"]
            rgb = point_rgb or theme.SKETCH_UNDER
            if ais is None:
                ais = AIS_Shape(compound)
                self.context.Display(ais, 0, -1, False)
                self.context.Deactivate(ais)
                entry["points"] = ais
            else:
                ais.SetShape(compound)
            ais.Attributes().SetPointAspect(_sketch_point_aspect(Aspect_TOM_O, _rgb255(rgb), theme.SKETCH_POINT_SIZE / 3.0))
            ais.SetColor(_rgb255(rgb))
            self.context.Redisplay(ais, False)
            self.context.SetZLayer(ais, layer)
            self.context.SetDisplayPriority(ais, SKETCH_PRIORITY + 1)
        entry.setdefault("fill", {})
        for key, shapes_, rgb, alpha in (("plain", list(faces), theme.SKETCH_PROFILE_FILL, theme.SKETCH_PROFILE_FILL_ALPHA), ("selected", list(selected_faces), theme.SKETCH_SELECTED, theme.SKETCH_PROFILE_SELECTED_ALPHA)):
            ais = entry["fill"].get(key)
            if not shapes_:
                if ais is not None:
                    self.context.Remove(ais, False)
                    del entry["fill"][key]
                continue
            _mesh_each(shapes_)
            compound = _compound(shapes_)
            if ais is None:
                ais = self._fill_shape(compound, rgb, alpha)
                self.context.Display(ais, AIS_Shaded, -1, False)  # mode 0 here would draw the face as wireframe
                self.context.Deactivate(ais)
                entry["fill"][key] = ais
            else:
                ais.SetShape(compound)
                self.context.Redisplay(ais, False)
            self.context.SetZLayer(ais, layer)
            self.context.SetDisplayPriority(ais, SKETCH_PRIORITY - 1)  # under the edges
        marked_points = marked_points or {}
        for style, ais in list(entry["marked"].items()):
            if not marked_points.get(style):
                self.context.Remove(ais, False)
                del entry["marked"][style]
        for style, pts in marked_points.items():
            if not pts:
                continue
            if style not in SKETCH_STYLES:
                raise ValueError(f"Unknown sketch style {style!r}")
            rgb = SKETCH_STYLES[style][0]
            compound = _compound([BRepBuilderAPI_MakeVertex(gp_Pnt(*p)).Vertex() for p in pts])
            ais = entry["marked"].get(style)
            if ais is None:
                ais = AIS_Shape(compound)
                self.context.Display(ais, 0, -1, False)
                self.context.Deactivate(ais)
                entry["marked"][style] = ais
            else:
                ais.SetShape(compound)
            ais.Attributes().SetPointAspect(_sketch_point_aspect(Aspect_TOM_O_POINT, _rgb255(rgb), theme.SKETCH_MARKED_POINT_SIZE / 3.0))
            ais.SetColor(_rgb255(rgb))
            self.context.Redisplay(ais, False)
            self.context.SetZLayer(ais, layer)
            self.context.SetDisplayPriority(ais, SKETCH_PRIORITY + (1 if style == "fixed" else 2))  # a selected or hovered dot over a fixed one
        self.redraw()

    def _show_arrays(self, entry: dict[str, Any], arrays: large_sketch.SketchArrays | None, layer: int, point_rgb: tuple[int, int, int] | None = None) -> None:
        """A large sketch's arrays on the screen, each part under the very aspect its shape would have (a shape with
        nothing in it, styled as ``show_sketch`` styles one, is asked for it); those already shown stay as they are."""
        if entry.get("arrays") is arrays:
            for drawn in entry.get("drawn", []):
                drawn.set_layer(layer)
            return
        self._remove_arrays(entry)
        if arrays is None:
            return
        empty = _compound(())
        curves: list[tuple[Any, list[Any]]] = []
        for style in {**arrays.lines, **arrays.dots}:
            rgb, dashed, width = SKETCH_STYLES[style]
            styled = AIS_Shape(empty)
            self._style_sketch_shape(styled, rgb, dashed, width)
            curves.append((styled.Attributes().WireAspect().Aspect(), arrays.lines.get(style, [])))
            curves.append((styled.Attributes().PointAspect().Aspect(), [arrays.dots[style]] if style in arrays.dots else []))
        free = _sketch_point_aspect(Aspect_TOM_O, _rgb255(point_rgb or theme.SKETCH_UNDER), theme.SKETCH_POINT_SIZE / 3.0)
        fixed = _sketch_point_aspect(Aspect_TOM_O_POINT, _rgb255(theme.SKETCH_FIXED), theme.SKETCH_MARKED_POINT_SIZE / 3.0)
        filled = self._fill_shape(empty, theme.SKETCH_PROFILE_FILL, theme.SKETCH_PROFILE_FILL_ALPHA)
        entry["arrays"] = arrays
        entry["drawn"] = [
            Drawn(self.viewer, parts, layer, SKETCH_PRIORITY + above)
            for parts, above in (
                ([(filled.Attributes().ShadingAspect().Aspect(), arrays.fill)], -1),
                (curves, 0),
                ([(free.Aspect(), [a for a in (arrays.free,) if a is not None]), (fixed.Aspect(), [a for a in (arrays.fixed,) if a is not None])], 1),
            )
            if any(made for _aspect, made in parts)
        ]

    @staticmethod
    def _remove_arrays(entry: dict[str, Any]) -> None:
        for drawn in entry.pop("drawn", []):
            drawn.remove()
        entry.pop("arrays", None)

    @staticmethod
    def _fill_shape(compound: TopoDS_Shape, rgb: tuple[int, int, int], alpha: float) -> AIS_Shape:
        """A profile's fill: translucent, matte, with no outline of its own."""
        ais = AIS_Shape(compound)
        ais.SetColor(_rgb255(rgb))
        ais.SetMaterial(_matte_material())
        ais.SetDisplayMode(AIS_Shaded)
        ais.SetTransparency(1.0 - alpha)
        ais.Attributes().SetFaceBoundaryDraw(False)
        return ais

    @staticmethod
    def _style_sketch_shape(ais: AIS_Shape, rgb: tuple[int, int, int], dashed: bool, width: float) -> None:
        colour = _rgb255(rgb)
        aspect = Prs3d_LineAspect(colour, Aspect_TOL_DASH if dashed else Aspect_TOL_SOLID, width)
        drawer = ais.Attributes()
        for setter in (drawer.SetLineAspect, drawer.SetWireAspect, drawer.SetFreeBoundaryAspect, drawer.SetUnFreeBoundaryAspect, drawer.SetSeenLineAspect):
            setter(aspect)
        drawer.SetPointAspect(_sketch_point_aspect(Aspect_TOM_PLUS, colour, 1.5))
        ais.SetColor(colour)
        ais.SetWidth(width)

    def show_sketch_result(self, result, selection=()) -> None:
        """Display a regenerated sketch (``core.sketch.SketchResult``) on the
        default layer, styled from its solve report. A large one
        (``LARGE_SKETCH`` curves or more, item E28) is shown by arrays, made
        here when no job made them beforehand."""
        if len(result.edges) >= large_sketch.LARGE_SKETCH and not selection:
            if result.shown is None:
                result.shown = large_sketch.arrays_of(result)
            self.show_sketch(result.name, {}, [], active=False, arrays=result.shown)
            return
        groups = style_groups(result.sketch, result.report, selection)
        styled = {style: [result.edges[eid] for eid in ids if eid in result.edges] for style, ids in groups.items()}
        # a finished sketch shows its free points as inside it, by its own Show Points (Fusion: a sketch's
        # points show in the design until its palette's Show Points is turned off; session 4f fix 3)
        free = [result.plane.to_3d(*result.sketch.point(ref)) for ref in result.sketch.free_endpoints()] if result.sketch.options.get("show_points", True) else []
        faces = list(result.profiles) if result.sketch.options.get("show_profile", True) else []
        fixed = {"fixed": [result.plane.to_3d(*result.sketch.point(ref)) for ref in shown_fixed_points(result.sketch)]}  # a point's Fix, as its curve's (F11)
        self.show_sketch(result.name, styled, free, active=False, marked_points=fixed, faces=faces)

    def show_preview(self, lines: list[Any], points: list[tuple[float, float, float]]) -> Drawn:
        """A large drawing shown before it is the design's (an Insert dialog's, item E28): its curves' arrays and its
        points in the preview's colour, over the sketch being edited; the caller places it (``Drawn.place``) and takes
        it away (``remove_preview``)."""
        styled = AIS_Shape(_compound(()))
        self._style_sketch_shape(styled, theme.SKETCH_UNDER, False, theme.SKETCH_LINE_WIDTH)
        dot = _sketch_point_aspect(Aspect_TOM_O, _rgb255(theme.SKETCH_UNDER), theme.SKETCH_POINT_SIZE / 3.0)
        dots = point_array(points)
        parts = [(styled.Attributes().WireAspect().Aspect(), lines), (dot.Aspect(), [dots] if dots is not None else [])]
        drawn = Drawn(self.viewer, parts, Graphic3d_ZLayerId_Topmost, SKETCH_PRIORITY)
        self._previews.append(drawn)
        self.redraw()
        return drawn

    def remove_preview(self, drawn: Drawn) -> None:
        if drawn in self._previews:
            self._previews.remove(drawn)
            drawn.remove()
            self.redraw()

    def remove_sketch(self, name: str) -> None:
        entry = self._sketches.pop(name, None)
        if entry is None:
            return
        self._remove_arrays(entry)
        for ais in entry["styles"].values():
            self.context.Remove(ais, False)
        if entry["points"] is not None:
            self.context.Remove(entry["points"], False)
        for ais in list(entry.get("marked", {}).values()) + list(entry.get("fill", {}).values()):
            self.context.Remove(ais, False)
        self.redraw()

    def set_sketch_active(self, name: str, active: bool) -> None:
        """Move a sketch between the topmost layer (being edited) and the default one."""
        entry = self._sketches.get(name)
        if entry is None or entry["active"] == active:
            return
        entry["active"] = active
        layer = Graphic3d_ZLayerId_Topmost if active else Graphic3d_ZLayerId_Default
        for ais in list(entry["styles"].values()) + list(entry.get("marked", {}).values()) + list(entry.get("fill", {}).values()) + ([entry["points"]] if entry["points"] is not None else []):
            self.context.SetZLayer(ais, layer)
        for drawn in entry.get("drawn", []):
            drawn.set_layer(layer)
        self.redraw()

    def sketch_names(self) -> list[str]:
        return list(self._sketches)

    def sketch_is_active(self, name: str) -> bool:
        return bool(self._sketches.get(name, {}).get("active"))

    def sketch_styles(self, name: str) -> list[str]:
        entry = self._sketches.get(name, {})
        arrays = entry.get("arrays")
        return sorted({*entry.get("styles", {}), *((*arrays.lines, *arrays.dots) if arrays is not None else ())})

    def sketch_fills(self, name: str) -> list[str]:
        """Which fills a sketch shows: ``plain``, ``selected`` (for the tests)."""
        entry = self._sketches.get(name, {})
        arrays = entry.get("arrays")
        return sorted({*entry.get("fill", {}), *(("plain",) if arrays is not None and arrays.fill else ())})

    # -- the sketch grid ------------------------------------------------------------
    def _add_grid_layer(self) -> int:
        """A Z layer of its own for the active sketch's grid, drawn after the bodies with its own depth (a body under
        the plane does not hide the grid) and before the topmost layer, where the active sketch is, so a profile's
        translucent fill is drawn over the grid and tints it. Sharing the topmost layer, the grid's lines won the
        depth test against the fill, which OCCT pushes back by its offset for faces, and were drawn over the fill in
        their own grey (chunk 4 finding (d), chunk 6b item N13). OCP drops the new id (an out argument), so it is
        read as the one layer the viewer did not have before."""
        def layers() -> set[int]:
            sequence = TColStd_SequenceOfInteger()
            self.viewer.GetAllZLayers(sequence)
            return {sequence.Value(i) for i in range(1, sequence.Length() + 1)}

        before = layers()
        settings = Graphic3d_ZLayerSettings()
        settings.SetClearDepth(True)
        settings.SetEnableDepthTest(True)
        settings.SetEnableDepthWrite(True)
        if not self.viewer.InsertLayerBefore(0, settings, Graphic3d_ZLayerId_Topmost):
            raise RuntimeError("OCCT refused the sketch grid's Z layer")
        (layer,) = layers() - before
        return layer

    def show_sketch_grid(
        self, plane, extent: float = 100.0, spacing: float = 10.0, active: bool = True, minor: float = 0.0, minor_window: tuple[float, float, float, float] | None = None
    ) -> None:
        """Grid lines every ``spacing`` mm out to ``extent`` on ``plane`` (a
        ``SketchPlane``), the in-plane axes brighter, and with ``minor`` a
        fainter line every ``minor`` mm between them (Grid Settings' Fixed,
        chunk 6b item N20), built over ``minor_window`` (x0, y0, x1, y1 on the
        plane: the part of it the view shows, ``grid.minor_window``; None: the
        whole extent); on the grid's own layer, so a body under the plane
        does not hide it and the active sketch's fills are drawn over it
        (``_add_grid_layer``)."""
        self.hide_sketch_grid()
        lines = []
        axes = []
        minors = []
        n = int(extent // spacing)
        for i in range(-n, n + 1):
            v = i * spacing
            target = axes if i == 0 else lines
            target.append(BRepBuilderAPI_MakeEdge(plane.pnt(v, -extent), plane.pnt(v, extent)).Edge())
            target.append(BRepBuilderAPI_MakeEdge(plane.pnt(-extent, v), plane.pnt(extent, v)).Edge())
        if minor > 0:
            per = round(spacing / minor)
            x0, y0, x1, y1 = minor_window if minor_window is not None else (-extent, -extent, extent, extent)
            for i in range(math.ceil(x0 / minor - 1e-9), math.floor(x1 / minor + 1e-9) + 1):
                if i % per:  # a major line stands on every ``per``-th
                    minors.append(BRepBuilderAPI_MakeEdge(plane.pnt(i * minor, y0), plane.pnt(i * minor, y1)).Edge())
            for i in range(math.ceil(y0 / minor - 1e-9), math.floor(y1 / minor + 1e-9) + 1):
                if i % per:
                    minors.append(BRepBuilderAPI_MakeEdge(plane.pnt(x0, i * minor), plane.pnt(x1, i * minor)).Edge())
        layer = self.grid_layer if active else Graphic3d_ZLayerId_Default  # under the active sketch's layer (N13)
        styles = [(minors, theme.SKETCH_GRID_MINOR, 1.0, "_grid_minor")] if minors else []
        styles += [(lines, theme.SKETCH_GRID, 1.0, "_grid"), (axes, theme.SKETCH_AXES, 1.5, "_grid_axes")]
        for shapes, rgb, width, attr in styles:
            ais = AIS_Shape(_compound(shapes))
            self._style_sketch_shape(ais, rgb, False, width)
            self.context.Display(ais, 0, -1, False)
            self.context.Deactivate(ais)
            self.context.SetZLayer(ais, layer)
            self.context.SetDisplayPriority(ais, GRID_PRIORITY)
            setattr(self, attr, ais)
        self.redraw()

    def hide_sketch_grid(self) -> None:
        for attr in ("_grid", "_grid_axes", "_grid_minor"):
            ais = getattr(self, attr)
            if ais is not None:
                self.context.Remove(ais, False)
                setattr(self, attr, None)
        self.redraw()

    @property
    def grid_shown(self) -> bool:
        return self._grid is not None

    # -- origin planes (while Create Sketch waits for a plane) ----------------------
    def show_origin_planes(self, size: float = 40.0) -> None:
        """Three translucent squares centred on the origin, pickable with
        ``pick_origin_plane`` and highlighted on hover by OCCT."""
        from jjcad.core.sketch.profiles import origin_plane

        self.hide_origin_planes()
        half = size / 2
        for name in ORIGIN_PLANE_NAMES:
            plane = origin_plane(name)
            from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon

            polygon = BRepBuilderAPI_MakePolygon(plane.pnt(-half, -half), plane.pnt(half, -half), plane.pnt(half, half), plane.pnt(-half, half), True)
            face = BRepBuilderAPI_MakeFace(polygon.Wire(), True).Face()
            ais = AIS_Shape(face)
            ais.SetColor(_rgb255(theme.ORIGIN_PLANE))
            ais.SetMaterial(_matte_material())
            ais.SetDisplayMode(AIS_Shaded)
            ais.SetTransparency(theme.ORIGIN_PLANE_ALPHA)
            self.context.Display(ais, False)
            self.context.SetSelectionModeActive(ais, 0, True)
            self.context.SetZLayer(ais, Graphic3d_ZLayerId_Topmost)
            self._origin_planes[name] = ais
        self.redraw()

    def hide_origin_planes(self) -> None:
        for ais in self._origin_planes.values():
            self.context.Remove(ais, False)
        self._origin_planes.clear()
        self.redraw()

    @property
    def origin_planes_shown(self) -> bool:
        return bool(self._origin_planes)

    def pick_origin_plane(self, px: int, py: int) -> str | None:
        """The origin plane square under a physical pixel, or None."""
        if not self._origin_planes:
            return None
        _element_id, detected = self.detect(px, py)
        if detected is None:
            return None
        for name, ais in self._origin_planes.items():
            if ais is detected or ais == detected:
                return name
        return None

    def origin_plane_pixel(self, name: str, size: float = 40.0) -> tuple[int, int]:
        """A pixel on the given origin plane square where that square is the
        one in front (the three squares overlap in an oblique view): the
        first quadrant centre whose pick answers ``name``, else the first.

        A question, not a pointer move: the pick point goes back where the
        pointer left it, so no square is left in its hover colour (chunk 6b
        item F23: the hands-on probe asks every 100 ms, and the next frame
        drew a square lit with the pointer resting elsewhere)."""
        from jjcad.core.sketch.profiles import origin_plane

        plane = origin_plane(name)
        q = size / 4
        candidates = [self.project(*plane.to_3d(sx * q, sy * q)) for sx in (1, -1) for sy in (-1, 1)]
        pointer = self._last_pointer
        try:
            for px, py in candidates:
                if self.pick_origin_plane(px, py) == name:
                    return (px, py)
            return candidates[0]
        finally:
            self._restore_pick_point(pointer)

    def _restore_pick_point(self, pointer: tuple[int, int] | None) -> None:
        """Put OCCT's pick point back at ``pointer`` (the last place the real pointer was detected at), or drop the
        detection when there was none; nothing is redrawn, since nothing on screen is meant to change."""
        if self.window is None:
            return
        if pointer is None:
            self.context.ClearDetected()
        else:
            self.context.MoveTo(pointer[0], pointer[1], self.view, False)
        self._last_pointer = pointer

    # -- camera memory ---------------------------------------------------------------
    def save_camera(self) -> Graphic3d_Camera:
        saved = Graphic3d_Camera()
        saved.Copy(self.view.Camera())
        return saved

    def restore_camera(self, saved: Graphic3d_Camera) -> None:
        """The saved view on the canvas as it is now: the aspect stays today's, or the part is drawn out of proportion until
        the next resize (decision 145)."""
        camera = self.view.Camera()
        aspect = camera.Aspect()
        camera.Copy(saved)
        camera.SetAspect(aspect)
        self.view.Invalidate()
        self.redraw()

    def add_decoration(self, name: str, factory: Callable[..., Any], *args: Any) -> Any:
        decoration = factory(*args)
        self._decorations.append((name, decoration))
        return decoration

    def decoration(self, name: str) -> Any:
        for decoration_name, decoration in self._decorations:
            if decoration_name == name:
                return decoration
        raise KeyError(name)

    def decorations_visible(self, visible: bool) -> None:
        for _name, decoration in self._decorations:
            obj = getattr(decoration, "ais", None)
            if isinstance(obj, AIS_InteractiveObject):
                if visible:
                    self.context.Display(obj, False)
                else:
                    self.context.Erase(obj, False)

    # -- selection styles and modes ------------------------------------------
    def _style_highlights(self) -> None:
        """Hover (dynamic) and selected highlight styles: Fusion-like blues,
        shaded faces, thick edges and large vertex markers. ``Local`` styles
        apply to sub-shapes (faces, edges, vertices), the others to whole
        objects (bodies).

        The highlight's shaded faces get a material without specular
        reflection. OCCT's default highlight material is user-defined with
        a strong specular term (0.99, 0.94, 0.81, shininess 0.65), so a
        highlighted face that faces the camera caught the headlight's
        specular peak and rendered near white instead of blue (found by the
        chunk 5 hands-on check after Look At on the top face)."""
        for kind, rgb in (
            (Prs3d_TypeOfHighlight.Prs3d_TypeOfHighlight_Dynamic, HOVER_COLOUR),
            (Prs3d_TypeOfHighlight.Prs3d_TypeOfHighlight_LocalDynamic, HOVER_COLOUR),
            (Prs3d_TypeOfHighlight.Prs3d_TypeOfHighlight_Selected, SELECTED_COLOUR),
            (Prs3d_TypeOfHighlight.Prs3d_TypeOfHighlight_LocalSelected, SELECTED_COLOUR),
        ):
            colour = _colour(rgb)
            style = self.context.HighlightStyle(kind)
            style.SetMethod(Aspect_TOHM_COLOR)
            style.ShadingAspect().SetMaterial(_matte_material())
            style.SetColor(colour)
            style.SetDisplayMode(AIS_Shaded)
            style.SetTransparency(0.0)
            for setter in (style.SetLineAspect, style.SetWireAspect, style.SetFreeBoundaryAspect, style.SetUnFreeBoundaryAspect):
                setter(Prs3d_LineAspect(colour, Aspect_TOL_SOLID, HIGHLIGHT_LINE_WIDTH))
            style.SetPointAspect(Prs3d_PointAspect(Aspect_TOM_BALL, colour, HIGHLIGHT_POINT_SCALE))

    def set_pick_tolerance(self, pixels: int) -> None:
        """Physical pixels around the cursor within which an element is picked
        (OCCT adds each entity's own sensitivity on top)."""
        self.pick_tolerance = max(1, int(pixels))
        self.context.SetPixelTolerance(self.pick_tolerance)

    def _activate_modes(self, ais: AIS_Shape) -> None:
        for kind, mode in SELECTION_MODES.items():
            self.context.SetSelectionModeActive(ais, mode, kind in self.selection_filter)

    def set_selection_filter(self, kinds) -> None:
        """Restrict what the cursor can pick: a subset of ``face``, ``edge``,
        ``vertex``, ``body``. OCCT picks the most specific allowed element
        under the cursor (vertex over edge over face)."""
        self.selection_filter = check_filter(kinds)
        for ais, _body in self._bodies.values():
            self._activate_modes(ais)
        self.redraw()

    # -- picking ------------------------------------------------------------
    def _owner_id(self, owner: SelectMgr_EntityOwner | None) -> str | None:
        """Stable element ID (or body ID) behind a selection owner."""
        if not isinstance(owner, StdSelect_BRepOwner) or not owner.HasShape():
            return None
        sub = owner.Shape()
        for body_id, (_ais, body) in self._bodies.items():
            if sub.IsSame(body.shape):
                return body_id
            element_id = body.names.id_of(sub)
            if element_id is not None:
                return element_id
        return None

    def _is_decoration(self, obj: AIS_InteractiveObject | None) -> bool:
        if obj is None:
            return False
        for _name, decoration in self._decorations:
            ais = getattr(decoration, "ais", None)
            if ais is not None and (ais is obj or ais == obj):
                return True
        return False

    def detect(self, px: int, py: int) -> tuple[str | None, AIS_InteractiveObject | None]:
        """Move the pick point to physical pixel (px, py). Returns the stable
        element ID under it (or None) and the detected interactive object."""
        if self.window is None:
            return None, None
        self._last_pointer = (int(px), int(py))
        self.context.MoveTo(int(px), int(py), self.view, False)
        if not self.context.HasDetected():
            return None, None
        return self._owner_id(self.context.DetectedOwner()), self.context.DetectedInteractive()

    def pick(self, px: int, py: int) -> str | None:
        return self.detect(px, py)[0]

    def clear_hover(self) -> None:
        """Drop the dynamic (hover) highlight, as when a sketch opens and body
        elements stop being hovered (plan 1.2 departure)."""
        if self.window is None:
            return
        self.context.ClearDetected()
        self._last_pointer = None
        self.redraw()

    def click(self, px: int, py: int) -> bool:
        """Left click at a physical pixel. Decorations (the ViewCube) handle
        their own clicks. Returns True when something was under the cursor."""
        element_id, detected = self.detect(px, py)
        if detected is None:
            return False
        self.context.SelectDetected()
        self.redraw()
        return True

    # -- selection ----------------------------------------------------------
    def select(self, px: int, py: int, add: bool = False) -> list[str]:
        """Select what is under physical pixel (px, py): replace the
        selection, or with ``add`` toggle the element in it (Ctrl+click).
        A click on empty space clears the selection (unless adding). A click
        on a decoration (the ViewCube) goes to the decoration and leaves the
        selection alone. Returns the selected IDs."""
        _element_id, detected = self.detect(px, py)
        if self._is_decoration(detected):
            self.context.SelectDetected()
        elif detected is not None:
            scheme = AIS_SelectionScheme.AIS_SelectionScheme_XOR if add else AIS_SelectionScheme.AIS_SelectionScheme_Replace
            self.context.SelectDetected(scheme)
        elif not add:
            self.context.ClearSelected(False)
        self.redraw()
        return self.selected_ids()

    def select_rectangle(self, x0: int, y0: int, x1: int, y1: int, add: bool = False, crossing: bool = False) -> list[str]:
        """Box selection between two physical pixels. Without ``crossing``
        an element is selected when all of it lies inside the rectangle
        (OCCT tests every triangle of a face, every segment of an edge,
        hidden ones included); with ``crossing`` touching the rectangle is
        enough. ``add`` keeps the current selection (Ctrl): the result is the
        union of what was selected and what the box picks, never a toggle.
        (OCCT's own Add scheme toggles owners that are already selected, so
        two overlapping Ctrl boxes ended up as their symmetric difference;
        found by the chunk 5 hands-on check.) A rectangle with nothing in
        it replaces the selection with nothing, as a click on empty space
        does, unless adding. Decorations (the ViewCube) are never selected
        this way. Returns the selected IDs."""
        previous = self.selected_ids() if add else []
        selector = self.context.MainSelector()
        selector.AllowOverlapDetection(bool(crossing))
        try:
            self.context.SelectRectangle(
                Graphic3d_Vec2i(min(int(x0), int(x1)), min(int(y0), int(y1))),
                Graphic3d_Vec2i(max(int(x0), int(x1)), max(int(y0), int(y1))),
                self.view, AIS_SelectionScheme.AIS_SelectionScheme_Replace,
            )
        finally:
            selector.AllowOverlapDetection(False)
        # Drop anything that is not a body element (a decoration caught in the box).
        stray: list[SelectMgr_EntityOwner] = []
        self.context.InitSelected()
        while self.context.MoreSelected():
            owner = self.context.SelectedOwner()
            if self._owner_id(owner) is None:
                stray.append(owner)
            self.context.NextSelected()
        for owner in stray:
            self.context.AddOrRemoveSelected(owner, False)
        if previous:
            picked = self.selected_ids()
            self.set_selection(previous + [i for i in picked if i not in previous])
        self.redraw()
        return self.selected_ids()

    def selected_ids(self) -> list[str]:
        ids: list[str] = []
        self.context.InitSelected()
        while self.context.MoreSelected():
            element_id = self._owner_id(self.context.SelectedOwner())
            if element_id is not None and element_id not in ids:
                ids.append(element_id)
            self.context.NextSelected()
        return ids

    def clear_selection(self) -> None:
        self.context.ClearSelected(False)
        self.redraw()

    def _owners_by_id(self) -> dict[str, SelectMgr_EntityOwner]:
        """Every active selection owner, keyed by element or body ID."""
        owners = AIS_NListOfEntityOwner()
        self.context.MainSelector().ActiveOwners(owners)
        by_id: dict[str, SelectMgr_EntityOwner] = {}
        for owner in owners:
            element_id = self._owner_id(owner)
            if element_id is not None:
                by_id.setdefault(element_id, owner)
        return by_id

    def set_selection(self, ids) -> None:
        """Make the view's selection ``ids`` (from the session: the browser,
        a command, undo). Body IDs select the whole body; element IDs select
        the face, edge or vertex. IDs the filter does not allow are skipped."""
        ids = list(ids)
        if ids == self.selected_ids():
            return
        self.context.ClearSelected(False)
        owners = self._owners_by_id()
        for element_id in ids:
            owner = owners.get(element_id)
            if owner is not None:
                self.context.AddOrRemoveSelected(owner, False)
            elif element_id in self._bodies:
                self.context.AddOrRemoveSelected(self._bodies[element_id][0], False)
            else:
                log.debug("Cannot show selection of %s (not pickable under the current filter)", element_id)
        self.redraw()

    # -- camera -------------------------------------------------------------
    def fit(self, reserve_bottom: int = 0) -> bool:
        """Frame the model. ``reserve_bottom`` physical pixels along the
        bottom edge (the navigation bar) are kept clear: the model is zoomed
        out to fit the remaining height and centred in it. The sketch grid
        is left out of the framing: it is sized from the view's own scale
        (the controller's adaptive spacing), so framing it kept the view as it
        was and Fit inside a sketch never reached the geometry (chunk 6 item
        X4: an inserted DXF stayed a speck). With nothing to frame (an empty
        design, or one whose only geometry is a point, a box OCCT's FitAll
        cannot frame either) the view is left as it is and False returned:
        FitAll leaves the camera there, and the reserve's zoom-out and pan
        once ran all the same, so each Fit, Home or new document zoomed an
        empty design out a little further (chunk 6b item F12, S80)."""
        grid = [ais for ais in (self._grid, self._grid_axes) if ais is not None]
        for ais in grid:
            self.context.Erase(ais, False)
        bounds = self.view.View().MinMaxValues(False)  # the ViewCube, transform-persistent, is left out
        framed = not bounds.IsVoid() and not bounds.CornerMin().IsEqual(bounds.CornerMax(), 1e-9)
        if framed:
            self.view.FitAll(FIT_MARGIN, False)
        for ais in grid:
            self.context.Display(ais, 0, -1, False)
            self.context.Deactivate(ais)
        if framed:
            self._keep_clear(reserve_bottom)
        self.view.ZFitAll()
        self.redraw()
        return framed

    def fit_box(self, corners: list[tuple[float, float, float]], reserve_bottom: int = 0) -> bool:
        """Frame the box that holds ``corners`` (model coordinates), kept clear of ``reserve_bottom`` as ``fit``
        does: for a drawing shown over the canvas that is no geometry of the scene yet, Insert DXF's and Insert
        SVG's display (chunk 6b item F22, decision 283). False, the view left as it is, for fewer than two
        distinct points."""
        box = Bnd_Box()
        for corner in corners:
            box.Add(gp_Pnt(*corner))
        if box.IsVoid() or box.CornerMin().IsEqual(box.CornerMax(), 1e-9):
            return False
        self.view.FitAll(box, FIT_MARGIN, False)
        self._keep_clear(reserve_bottom)
        self.view.ZFitAll()
        self.redraw()
        return True

    def _keep_clear(self, reserve_bottom: int) -> None:
        """Zoom out so the view's height fits above ``reserve_bottom`` physical pixels and centre it there."""
        _width, height = self.size()
        if reserve_bottom > 0 and height > reserve_bottom:
            self.view.SetZoom((height - reserve_bottom) / height, True)
            self.view.Pan(0, int(reserve_bottom // 2), 1.0, True)

    def set_view(self, name: str, fit: bool = True, reserve_bottom: int = 0) -> None:
        self.view.SetProj(VIEWS[name])
        if fit:
            self.fit(reserve_bottom)
        else:
            self.redraw()

    def home(self, reserve_bottom: int = 0) -> None:
        """Fusion's Go Home ("Returns the camera to the home view", Autodesk's ViewCube reference): the home corner with
        the model framed; with nothing to frame, the default home view (decision 249)."""
        self.view.SetProj(VIEWS[HOME_VIEW])
        if not self.fit(reserve_bottom):
            self.default_home(reserve_bottom)

    def default_home(self, reserve_bottom: int = 0) -> None:
        """The default home view (decision 249, Confirm row U95): the view the app launches with on an empty design, the
        same each time, whatever the user or the last document left: the camera the view started with (its scale, the
        origin at its centre) turned to the home corner, then kept clear of the navigation bar as at launch, which puts
        the origin in the middle of the canvas above it. ``SetProj`` alone keeps the origin where it stands on the
        screen and the scale as it is (chunk 6b items F12 and N24, S86)."""
        self.restore_camera(self._default_camera)
        self.view.SetProj(VIEWS[HOME_VIEW])
        self._keep_clear(reserve_bottom)
        self.view.ZFitAll()
        self.redraw()

    def look_at(self, centre: tuple[float, float, float], normal: tuple[float, float, float]) -> None:
        """Turn the camera to face a planar face square on and centre it,
        keeping the zoom (Fusion's Look At). Screen-up is world Z, or world
        Y for a horizontal face, matching the standard views."""
        nx, ny, nz = normal
        length = (nx * nx + ny * ny + nz * nz) ** 0.5
        if length == 0:
            raise ValueError("Look At needs a non-zero face normal")
        nx, ny, nz = nx / length, ny / length, nz / length
        up = (0.0, 1.0, 0.0) if abs(nz) > 0.999 else (0.0, 0.0, 1.0)
        camera = self.view.Camera()
        # The eye sits on the outward side of the face, the same distance
        # from the target as now, so the zoom is unchanged. (SetCenter alone
        # would keep the eye and turn the camera off the normal.)
        distance = camera.Distance()
        cx, cy, cz = centre
        eye = gp_Pnt(cx + nx * distance, cy + ny * distance, cz + nz * distance)
        camera.SetEyeAndCenter(eye, gp_Pnt(cx, cy, cz))
        camera.SetUp(gp_Dir(*up))
        camera.OrthogonalizeUp()
        self.view.ZFitAll()
        self.view.Invalidate()
        self.redraw()

    def camera_direction(self) -> tuple[float, float, float]:
        d = self.view.Camera().Direction()
        return (d.X(), d.Y(), d.Z())

    def camera_eye(self) -> tuple[float, float, float]:
        e = self.view.Camera().Eye()
        return (e.X(), e.Y(), e.Z())

    def camera_scale(self) -> float:
        return self.view.Camera().Scale()

    def camera_up(self) -> tuple[float, float, float]:
        u = self.view.Camera().Up()
        return (u.X(), u.Y(), u.Z())

    def camera_center(self) -> tuple[float, float, float]:
        c = self.view.Camera().Center()
        return (c.X(), c.Y(), c.Z())

    def start_orbit(self, px: int, py: int) -> None:
        self.view.StartRotation(int(px), int(py))

    def orbit(self, px: int, py: int) -> None:
        self.view.Rotation(int(px), int(py))
        self.redraw()

    def pan(self, dx: int, dy: int) -> None:
        """Pan by a pixel delta where +dy is downwards on screen."""
        self.view.Pan(int(dx), -int(dy), 1.0, True)
        self.redraw()

    def zoom(self, factor: float) -> None:
        self.view.SetZoom(factor, True)
        self.redraw()

    def zoom_at(self, px: int, py: int, factor: float) -> None:
        """Zoom by ``factor`` keeping the model point under (px, py) fixed."""
        # Convert(int, int) gives the view-plane point under the pixel;
        # Convert(float, float) maps a view-plane point back to a pixel.
        xv, yv = self.view.Convert(int(px), int(py))
        self.view.SetZoom(factor, True)
        nx, ny = self.view.Convert(float(xv), float(yv))
        self.view.Pan(int(px) - nx, ny - int(py), 1.0, True)
        self.redraw()

    def zoom_drag(self, dy: int) -> None:
        """Zoom from a vertical drag: up zooms in."""
        if dy:
            self.zoom(WHEEL_ZOOM_STEP ** (-dy / 20.0))

    def project(self, x: float, y: float, z: float) -> tuple[float, float]:
        """Model point to its place on the render target in physical pixels, measured from the top-left corner, where
        OCCT draws it: pixel column 3 runs from 3.0 to 4.0, so the pixel a place lies in is its floor.

        The camera's own projection, kept as it comes. ``V3d_View.Convert(x, y, z)`` cuts it to whole pixels after
        taking one row off (``height - 1 - y``): measured on a 782 x 450 canvas, the sketch origin's place is (391.0,
        225.0) with the axes drawn on rows 224 and 225 and columns 390 and 391, and ``Convert`` gave (391, 224); a line
        drawn on rows 156 and 157 came back as row 155. So everything the overlay draws (dimensions, badges, glyphs,
        value boxes) stood one to two pixels above the geometry it belongs to, in y only (S39; decision 209, chunk 6b
        item N22)."""
        width, height = self.size()
        point = self.view.Camera().Project(gp_Pnt(float(x), float(y), float(z)))
        return ((point.X() + 1.0) * 0.5 * width, (1.0 - point.Y()) * 0.5 * height)

    def eye_ray(self, px: float, py: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        """The eye ray through a place on the render target, in ``project``'s pixels: a point on it and its direction
        (unit length, towards the eye, as ``V3d_View.ConvertWithProj`` gives it). ``project``'s own inverse: the model
        point the ray meets projects back to (px, py). ``ConvertWithProj(px, py)`` answers for the place one row down,
        (px, py + 1), the same row off as ``Convert`` (S39)."""
        width, height = self.size()
        nx, ny = 2.0 * px / width - 1.0, 1.0 - 2.0 * py / height
        camera = self.view.Camera()
        near, far = camera.UnProject(gp_Pnt(nx, ny, -1.0)), camera.UnProject(gp_Pnt(nx, ny, -11.0))
        dx, dy, dz = near.X() - far.X(), near.Y() - far.Y(), near.Z() - far.Z()
        length = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
        return (near.X(), near.Y(), near.Z()), (dx / length, dy / length, dz / length)

    # -- frames -------------------------------------------------------------
    def dump(self, width: int, height: int, decorations: bool = True, fit: bool = False, highlights: bool = True) -> bytes:
        """Render the scene offscreen at ``width`` x ``height`` and return PNG bytes.

        With ``fit`` the model is framed for the dump's own aspect ratio, so
        the image is independent of the window size, the display scale and
        the shape of the canvas (a plain dump inherits the window's framing,
        which differs between a wide and a narrow canvas). Without
        ``highlights`` the selection and hover highlights are left out of the
        picture (thumbnails). The camera, the selection and the hover are
        restored afterwards, so the screen is unchanged."""
        if self.window is None:
            raise SceneError("No view to dump")
        if not decorations:
            self.decorations_visible(False)
        selected: list[str] | None = None
        rehover = False
        if not highlights:
            selected = self.selected_ids()
            # A hovered element that is also selected shows the selected
            # colour (the click replaced its hover highlight), so only an
            # unselected hovered element gets its hover highlight back.
            hovered = self._owner_id(self.context.DetectedOwner()) if self.context.HasDetected() else None
            rehover = self._last_pointer is not None and (hovered is None or hovered not in selected)
            self.context.ClearSelected(False)
            self.context.ClearDetected()
        camera = self.view.Camera()
        saved = Graphic3d_Camera()
        saved.Copy(camera)
        self.make_current()
        try:
            if fit:
                camera.SetAspect(float(width) / float(height))
                self.view.FitMinMax(camera, self.view.View().MinMaxValues(False), FIT_MARGIN)
            options = V3d_ImageDumpOptions()
            options.Width = int(width)
            options.Height = int(height)
            options.BufferType = Graphic3d_BT_RGB
            image = Image_AlienPixMap()
            if not self.view.ToPixMap(image, options):
                raise SceneError("View dump failed")
            buffer = io.BytesIO()
            if not image.Save(buffer, TCollection_AsciiString(".png")):
                raise SceneError("PNG encoding failed")
            return buffer.getvalue()
        finally:
            camera.Copy(saved)
            self.done_current()
            if not decorations:
                self.decorations_visible(True)
            if selected is not None:
                self.set_selection(selected)
                if rehover:
                    self.context.MoveTo(*self._last_pointer, self.view, False)
            self.redraw()
