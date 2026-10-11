"""Qt-free wrapper over the OCCT viewer (V3d_Viewer, V3d_View,
AIS_InteractiveContext).

The scene owns the graphic driver, one view and the interactive context. It
renders into an OpenGL context and framebuffer that the host (a
``QOpenGLWidget``) owns: ``attach_external`` binds the view to the host's GL
context, and ``render_frame`` wraps whatever framebuffer is bound when the
host paints. It shows the bodies of a document, answers picks with stable
element IDs, drives the camera (orbit, pan, zoom, fit, standard views) and
dumps frames to PNG. All pixel coordinates here are *physical* pixels; the
Qt widget converts from logical coordinates with the device pixel ratio.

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
import sys
from collections.abc import Callable
from typing import Any

from OCP.AIS import AIS_InteractiveContext, AIS_InteractiveObject, AIS_Shaded, AIS_Shape
from OCP.Aspect import Aspect_DisplayConnection, Aspect_NeutralWindow
from OCP.Graphic3d import (
    Graphic3d_BT_RGB,
    Graphic3d_Camera,
    Graphic3d_DiagnosticInfo_Basic,
    Graphic3d_MaterialAspect,
    Graphic3d_NameOfMaterial,
)
from OCP.Image import Image_AlienPixMap
from OCP.OpenGl import OpenGl_Context, OpenGl_FrameBuffer, OpenGl_GraphicDriver
from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
from OCP.StdSelect import StdSelect_BRepOwner
from OCP.TCollection import TCollection_AsciiString
from OCP.TColStd import TColStd_IndexedDataMapOfStringString
from OCP.TopAbs import TopAbs_FACE
from OCP.V3d import V3d_ImageDumpOptions, V3d_TypeOfOrientation, V3d_View, V3d_Viewer

from jjcad.core.document import Body, Document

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


class SceneError(RuntimeError):
    """The OpenGL view could not be created (no display, no usable driver)."""


def _colour(rgb: tuple[float, float, float]) -> Quantity_Color:
    return Quantity_Color(rgb[0], rgb[1], rgb[2], Quantity_TOC_sRGB)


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
            raise SceneError(f"Cannot start the OpenGL driver: {exc}") from exc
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
        drawer = self.context.DefaultDrawer()
        drawer.SetFaceBoundaryDraw(True)
        self.view: V3d_View = self.viewer.CreateView()
        self.view.SetBackgroundColor(_colour(BACKGROUND))
        self.view.SetImmediateUpdate(False)
        self.window: Aspect_NeutralWindow | None = None
        self._bodies: dict[str, tuple[AIS_Shape, Body]] = {}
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
            raise SceneError(f"Cannot attach the OpenGL view to the host context: {exc}") from exc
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
        context so OCCT can free them."""
        self.make_current()
        try:
            for _name, decoration in self._decorations:
                teardown = getattr(decoration, "teardown", None)
                if callable(teardown):
                    teardown()
            self._decorations.clear()
            self.context.RemoveAll(False)
            self._bodies.clear()
            if self.window is not None:
                self.view.Remove()
            self.window = None
        finally:
            self.done_current()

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
            self.context.Activate(ais, AIS_Shape.SelectionMode_s(TopAbs_FACE))
            self._bodies[body.id] = (ais, body)
        if fit:
            self.fit()
        else:
            self.redraw()

    def body_count(self) -> int:
        return len(self._bodies)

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

    # -- picking ------------------------------------------------------------
    def detect(self, px: int, py: int) -> tuple[str | None, AIS_InteractiveObject | None]:
        """Move the pick point to physical pixel (px, py). Returns the stable
        element ID under it (or None) and the detected interactive object."""
        if self.window is None:
            return None, None
        self.context.MoveTo(int(px), int(py), self.view, False)
        if not self.context.HasDetected():
            return None, None
        owner = self.context.DetectedOwner()
        detected = self.context.DetectedInteractive()
        if isinstance(owner, StdSelect_BRepOwner) and owner.HasShape():
            sub = owner.Shape()
            for _ais, body in self._bodies.values():
                element_id = body.names.id_of(sub)
                if element_id is not None:
                    return element_id, detected
        return None, detected

    def pick(self, px: int, py: int) -> str | None:
        return self.detect(px, py)[0]

    def click(self, px: int, py: int) -> bool:
        """Left click at a physical pixel. Decorations (the ViewCube) handle
        their own clicks. Returns True when something was under the cursor."""
        element_id, detected = self.detect(px, py)
        if detected is None:
            return False
        self.context.SelectDetected()
        self.redraw()
        return True

    # -- camera -------------------------------------------------------------
    def fit(self, reserve_bottom: int = 0) -> None:
        """Frame the model. ``reserve_bottom`` physical pixels along the
        bottom edge (the navigation bar) are kept clear: the model is zoomed
        out to fit the remaining height and centred in it."""
        self.view.FitAll(FIT_MARGIN, False)
        _width, height = self.size()
        if reserve_bottom > 0 and height > reserve_bottom:
            self.view.SetZoom((height - reserve_bottom) / height, True)
            self.view.Pan(0, int(reserve_bottom // 2), 1.0, True)
        self.view.ZFitAll()
        self.redraw()

    def set_view(self, name: str, fit: bool = True, reserve_bottom: int = 0) -> None:
        self.view.SetProj(VIEWS[name])
        if fit:
            self.fit(reserve_bottom)
        else:
            self.redraw()

    def home(self, reserve_bottom: int = 0) -> None:
        self.set_view(HOME_VIEW, reserve_bottom=reserve_bottom)

    def camera_direction(self) -> tuple[float, float, float]:
        d = self.view.Camera().Direction()
        return (d.X(), d.Y(), d.Z())

    def camera_eye(self) -> tuple[float, float, float]:
        e = self.view.Camera().Eye()
        return (e.X(), e.Y(), e.Z())

    def camera_scale(self) -> float:
        return self.view.Camera().Scale()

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

    def project(self, x: float, y: float, z: float) -> tuple[int, int]:
        """Model point to physical pixel."""
        return self.view.Convert(float(x), float(y), float(z))

    # -- frames -------------------------------------------------------------
    def dump(self, width: int, height: int, decorations: bool = True, fit: bool = False) -> bytes:
        """Render the scene offscreen at ``width`` x ``height`` and return PNG bytes.

        With ``fit`` the model is framed for the dump's own aspect ratio, so
        the image is independent of the window size, the display scale and
        the shape of the canvas (a plain dump inherits the window's framing,
        which differs between a wide and a narrow canvas). The camera is
        restored afterwards."""
        if self.window is None:
            raise SceneError("No view to dump")
        if not decorations:
            self.decorations_visible(False)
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
            self.redraw()
