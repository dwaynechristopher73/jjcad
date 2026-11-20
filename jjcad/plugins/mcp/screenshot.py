"""The ``screenshot`` tool's picture: the design drawn off screen through the viewer's own scene (Phase 2.5 item E8).

The scene (``jjcad.ui.viewer.scene.Scene``) draws into whatever GL context is current, as it does for the window's
canvas. Here that context belongs to a native window that is created and never shown, and the frame goes into a
framebuffer object of the size asked for, read back as a PNG: the same styles, lights and colours as the canvas, framed to
fit the design (an empty design shows the launch camera, decision 249). The scene is released under its own context
before the context goes (the Redraw fault's lesson, KB B23), so nothing it held outlives it.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QBuffer, QByteArray, QIODevice
from PySide6.QtGui import QGuiApplication, QOpenGLContext, QSurface, QWindow
from PySide6.QtOpenGL import QOpenGLFramebufferObject, QOpenGLFramebufferObjectFormat

from jjcad.api import coded


def application() -> QGuiApplication:
    """The process's Qt application: the window's, when there is one (a test), else one made for the picture."""
    from jjcad.ui.viewer.scene import configure_surface_format

    app = QGuiApplication.instance()
    if app is not None:
        return app  # type: ignore[return-value]
    configure_surface_format()  # depth and stencil for OCCT, as the app sets them before its application starts
    return QGuiApplication([])


def render_png(document: Any, width: int, height: int) -> bytes:
    """``document`` drawn off screen at ``width`` x ``height`` pixels, as PNG bytes."""
    from jjcad.ui.viewer.scene import Scene

    application()
    window = QWindow()
    window.setSurfaceType(QSurface.SurfaceType.OpenGLSurface)
    window.resize(width, height)
    window.create()  # a native window, never shown: the context is made current on it
    context = QOpenGLContext()
    context.setFormat(window.requestedFormat())
    try:
        if not context.create() or not context.makeCurrent(window):
            raise coded(RuntimeError("No OpenGL context could be made for the picture."), "viewer.scene")
        try:
            fmt = QOpenGLFramebufferObjectFormat()
            fmt.setAttachment(QOpenGLFramebufferObject.Attachment.CombinedDepthStencil)
            fbo = QOpenGLFramebufferObject(width, height, fmt)
            if not fbo.isValid() or not fbo.bind():
                raise coded(RuntimeError(f"No {width} x {height} framebuffer could be made for the picture."), "viewer.scene")
            scene = Scene()
            try:
                scene.attach_external(int(window.winId()), width, height)
                scene.show_document(document, fit=False)
                if not scene.fit():
                    scene.default_home()
                fbo.bind()  # bound again: the frame goes into the framebuffer bound when it is drawn, as in the canvas's paint
                scene.render_frame()
                image = fbo.toImage()
            finally:
                scene.release()
            fbo.release()
            del fbo
        finally:
            context.doneCurrent()
    finally:
        window.destroy()
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    buffer.close()
    return bytes(data.data())
