# JJ CAD status

## Phases completed

**Phase 0: Foundations** — merged to `main` 2026-10-11. 78 tests, green in GitHub Actions on `windows-latest`, Python 3.12. Hands-on check passed by Dwayne on Windows.

## Phase 1: Shell and viewer (in progress, branches `claude/peaceful-pasteur-95iikw` then `claude/hopeful-knuth-emu1hk`)

### Chunk 1 complete: shell host and UI registration API

- Tests: **109 passed** on the Windows GitHub Actions runner on the native `windows` Qt platform (run 10, commit `03e6009`). The Windows Actions run is the pass/fail evidence; the Linux dev container (offscreen) is only a fast local check. pytest-qt fails any test that emits a Qt warning.
- Hands-on check passed by Dwayne on Windows (100 tests at the time, all eight checks OK), then three fixes applied and pushed:
  1. App bar and toolbar span the full width above the docks; timeline spans the full width below the side docks (Fusion 360 arrangement), with geometry tests.
  2. Timeline dock has a visible default height when empty, with a test.
  4. On Dwayne's 1366 x 768 display the fixed 1440 x 900 window overflowed the screen and hid the timeline strip and status bar. The window now sizes itself to the available screen area (screen minus taskbar) and re-fits once the real frame is known after the first show. Confirmed by Dwayne on Windows. Tests check the frame stays inside a simulated 1366 x 768 screen and inside the real screen, and that the timeline strip has at least 40 px visible with the status bar fully inside the window.
  5. Those tests first failed on Windows (15 then 17 failures) because the shared fixture simulated a 1600 x 1000 screen larger than the real display; fixed by sizing test windows from the real screen (see decisions).
  3. `QFont::setPointSize: Point size <= 0 (-1)` at launch: caused by `font-size: 12px` in the stylesheet (a pixel-size font reports `pointSize()` -1, which the Windows style uses for dock titles, QTBUG-3555). Fonts are now point-sized; a launch test asserts zero Qt warnings. Dwayne's first Windows run of that test failed on the *offscreen* platform's own font-database message, so the suite now runs on the native `windows` platform on win32 (real dock title painting) and passes there in CI. Confirmed by Dwayne on Windows: 106 passed, no QFont warning, toolbar layout correct.

### Chunk 2: OCCT viewer (second round after a failed hands-on check)

- First round (run 15, 154 tests green) **failed Dwayne's hands-on check on Windows** (RTX 3060 Ti, 1366 x 768, 100 percent): after dragging the timeline dock the navigation bar was smeared with a stuck highlight, the timeline sat under the browser, the status bar was gone and hover IDs never showed; fit left the model's corner behind the navigation bar.
- Root cause: the canvas was a native child window (own HWND) that OCCT drew into, which forced the navigation bar to be a native sibling HWND. Qt paints native children from the top-level backing store and cannot repaint them reliably over a surface it does not own (the GL window), and the native canvas covered the status bar. The timeline problem was separate: docks had no allowed-area limits, so a drag could drop the timeline into the left area.
- Fix: the canvas is now a `QOpenGLWidget` (the fallback named in the plan). OCCT renders into Qt's framebuffer and Qt composites everything, so overlays are ordinary widgets again. Details under decisions.
- Tests: **156 passed** on the Windows GitHub Actions runner (run 17, commit `0f747f2`), Mesa llvmpipe. Linux dev container under Xvfb: 156 passed; offscreen (no display): 116 passed, 40 viewer tests skipped. On win32 a skipped viewer, picking, screenshot or end-to-end test fails the run.
- Evidence beyond green: the end-to-end test (`tests/ui/test_e2e_window.py`) drives the real window through the same interactions and checks the on-screen pixels; the runner's screenshot is the `screenshots-windows` artifact of every run (`e2e_window.png`, plus the navigation bar crop and its clean rendering). Run 17's artifact: https://github.com/dwaynechristopher73/jjcad/actions/runs/38156408873/artifacts/11708925374 (the dev container's egress policy blocks the artifact host, so Claude could not open it; Dwayne can).
- Second hands-on check (Dwayne, commit `5416f7f`): 10 of 11 passed. Failed: a floated Timeline would not re-dock by drag (only double-click re-docked it). Cosmetic: renderer text touched the window edge; floating docks had a white native title bar.
- Third round fixes: the Timeline is **locked** (no move, float or close, as in Fusion 360); every dock has a dark Qt-drawn title bar, which also removes the native frame and makes floating-dock drags and drops go through Qt's own logic; the renderer label keeps a margin. Tests now drag docks with real press, move and release on the title bars.
- Tests: **160 passed** on the Windows GitHub Actions runner (run 19, commit `9fba21a`, `160 passed in 87.60s`, zero skips; screenshot artifact https://github.com/dwaynechristopher73/jjcad/actions/runs/38159579708/artifacts/11709334979). Linux dev container under Xvfb: 160 passed; offscreen: 116 passed, 44 viewer tests skipped (never on win32).
- Hands-on check: pending (third checklist).

### Approved Phase 1 plan

| # | Chunk | Status |
|---|---|---|
| 1 | Plugin API 1.1 (UI registrations) + shell host window with six regions: app bar, workspace selector, toolbar tabs and panels, browser, timeline, command dialogs | **Done** |
| 2 | OCCT viewer widget: canvas, ViewCube (`AIS_ViewCube`), navigation bar, orbit/pan/zoom/fit, screenshot and picking tests, Mesa in CI | **Done** (hands-on pending) |
| 3 | Face/edge/vertex selection with highlighting, document wiring (real thumbnail on save), view-only STEP open (subprocess validated, reusable by Phase 4), one-million-triangle benchmark scene with FPS readout and a timed navigation test | Next |
| 4 | Marking menu (right-click radial), S-key command search, shortcuts from `CommandSpec`, dock layout save and restore, STATUS update | Pending |

The ROADMAP's "smooth navigation on a one-million-triangle model" criterion is chunk 3 (benchmark scene, FPS readout, timed test, hands-on step).

Viewer embedding (as built, second round): ``ViewerWidget`` is a `QOpenGLWidget`. In `initializeGL` an `OpenGl_Context` wraps Qt's current context, an `Aspect_NeutralWindow` (virtual, native handle of the top-level window) is given to `V3d_View.SetWindow` together with that context; in `paintGL` an `OpenGl_FrameBuffer` wraps Qt's bound framebuffer as OCCT's default FBO and the view redraws into it. The first round's native-window embedding (`WA_PaintOnScreen` + `WNT_Window`) is gone: see the root cause above. Mouse positions are multiplied by `devicePixelRatioF()`.

Dwayne's answers to the plan's open questions:

1. **Branch:** use the assigned branch `claude/peaceful-pasteur-95iikw`, no `phase-1-shell-viewer` branch. Chunk 2 continued on the session branch `claude/hopeful-knuth-emu1hk`, created from the chunk 1 tip.
2. **STEP in Phase 1:** view-only open (bodies shown, not in history, not saved). Still run the validity check on the loaded shape. Write the loader so Phase 4 can reuse it.
3. **Workspaces:** Design, plus greyed placeholders for Leather, Manufacture, Drawing, Simulate, all registered through the plugin API.
4. **Icons:** bundle Tabler Icons, tinted for the dark theme, licence file included.
5. **Marking menu:** Fit, Home, Look At, Isolate, Undo, Redo, Repeat Last, Delete. Grey out items that do not apply to the current selection.
6. **Display scale:** Dwayne's monitor is at 100 percent. Test picking at 100, 125 and 150 percent regardless.
7. **Mesa in CI:** approved for CI only. Pin a specific Mesa release and verify its checksum.

Chunk 2 answers:

8. **ViewCube registration:** API 1.2.0 `register_view_decoration` (the cube is drawn inside the OCCT view, not as a Qt widget).
9. **Mouse mapping:** middle drag pans, Shift + middle drag orbits, wheel zooms about the cursor, left button reserved for selection (chunk 3); the navigation bar arms orbit/pan/zoom modes for the left button, Esc clears.
10. **`--sample`** launch flag approved: `python -m jjcad --sample` opens the box-with-fillet sample part.
11. **Mesa 26.2.4** (pal1000/mesa-dist-win, release-msvc) with the hash computed from the download; CI only.
12. **Linux container** tests run under Xvfb (xcb) and skip without a display; on win32 any such skip fails the run.
13. **Screenshot test on a real GPU:** the comparison is renderer-tolerant (silhouette and coarse colour regions) rather than forcing software rendering, so the same golden must pass on the NVIDIA card. See decisions.
14. **GPU readout:** OpenGL vendor, renderer and version are logged at startup (`jjcad.ui.viewer.scene`, INFO) and the renderer name sits at the right end of the status bar.

### Decisions made in Phase 1 so far

- **Plugin API 1.1.0** (minor bump, no deprecations): `Session`; `icon`, `tooltip`, `shortcut` on `CommandSpec`; `register_workspace`, `register_toolbar_tab`, `register_panel`, `add_to_panel`, `register_region`, `register_command_dialog`. All owner-tracked; `unregister_owner` strips them.
- **Plugin API 1.2.0** (chunk 2, minor bump): `register_view_decoration(id, factory, order)`. A decoration is built by the canvas when its scene starts, `factory(session, scene)`, and may offer `teardown()`. `Session.set_document(doc)` and the `"view"` session event (navigation mode changed, renderer ready) were added.
- **`jjcad.api.ui`** is the Qt-facing half of the API (`Region`, `CommandButton`, `icon`, `theme`). Headless plugins never import Qt. UI plugins import only `jjcad.api` and `jjcad.api.ui`.
- **UI-invoked commands take the `Session`** as their only positional argument. `Session.invoke()` opens the command's registered dialog if it has one, otherwise calls the callback. Phase 0's `solid.box` and `solid.fillet` keep their programmatic signatures and are not placed on the toolbar until Phase 4 gives them dialogs.
- **Session events** (`document`, `history`, `selection`, `dirty`, `workspace`, `view`) are how regions refresh; `core` never imports Qt.
- **Subscriber removal compares by equality.** `Session.unsubscribe` and `Registry.unsubscribe` used identity; a bound method is a new object on each access, so regions never unsubscribed and torn-down widgets kept receiving events (surfaced when the viewer rebuilt). Fixed in chunk 2 with a test.
- **Main window is a host of slots** (`app_bar`, `workspace_selector`, `toolbar`, `left_dock`, `center`, `overlay_top_right`, `overlay_bottom`, `bottom_dock`, `right_dock`) and rebuilds from the registry when a plugin loads or unloads. Region factories are `factory(session, parent) -> QWidget`. Overlay widgets sit outside any layout, so the host sizes them to their `sizeHint` and anchors them (chunk 2 fix).
- **App bar buttons are panels** under the pseudo-tab `app_bar` (workspace `""`), so any plugin can add a button there with `add_to_panel`.
- **Panels with no items are hidden**; an empty tab shows "No tools in this tab yet".
- **Window size on launch:** `MainWindow.fit_to_screen()` prefers 1440 x 900, bounded to the available screen area less an 8 px margin, centred. `MainWindow(session, available_geometry=QRect)` lets tests simulate a display.
- **Layout tests never depend on the real display size.** The shared UI fixture sizes the window from the real available screen. A simulated screen (`tests/ui/conftest.py::simulated_screen`) is clamped to the real one: it may be smaller than the display, never larger, because the native Windows window manager clamps oversized windows and Qt warns (the GitHub runner's display is only about 1044 px wide; Dwayne's is 1366 x 768).
- **Windows Actions is the evidence.** A change is done only when the Windows runner is green; Linux container results are not reported as proof.
- **Theme:** colours in `jjcad/ui/theme.py`; font sizes in points only (see fix 3). Tabler Icons v3.31.0 subset in `jjcad/ui/assets/tabler`, MIT licence alongside.
- **Qt test platform per OS** (`tests/conftest.py`): native `windows` on win32 so tests exercise the real window system and style; `xcb` on Linux when `DISPLAY` is set (Xvfb in the dev container, which gives Qt a real GL context); `offscreen` otherwise. `QT_QPA_PLATFORM` overrides. CI no longer forces offscreen.
- **Platform noise is scoped**: the offscreen plugin's own messages (`propagateSizeHints`, `raise`, `QFontDatabase: Cannot find font directory`, and `QOpenGLWidget is not supported on this platform` / `Failed to create context`, since offscreen has no OpenGL) are ignored only when offscreen is in use, through a per-test `qt_log_ignore` marker. Nothing is ignored on Windows; font warnings are never blanket-ignored.
- **Linux dev container** can run the whole suite (Python 3.12 venv, `cadquery-ocp` Linux wheel, Xvfb + Mesa for the viewer: `QT_QPA_PLATFORM=xcb xvfb-run -a -s "-screen 0 1366x768x24" python -m pytest`). Windows remains the target; CI runs on Windows only.
- **Viewer architecture (chunk 2):** `jjcad/ui/viewer/scene.py` is a Qt-free `Scene` over `V3d_Viewer`/`V3d_View`/`AIS_InteractiveContext` (bodies as `AIS_Shape` with face selection active, fit, standard views, orbit/pan/zoom, `pick(px, py)` returning a stable element ID through the body's `NameMap`, `dump(w, h)` to PNG via `ToPixMap`, renderer diagnostics via `DiagnosticInformation`). `ViewerWidget` wraps it as the `canvas` region and is `session.view`. Standard views are the OCCT `Zup_*` orientations; "home" is `Zup_AxoRight`. Colours use `Quantity_TOC_sRGB` (OCCT treats `TOC_RGB` as linear and would lighten them).
- **Scene and host GL contract (second round):** the scene never redraws by itself; `redraw()` calls the host's `request_redraw` hook (`QWidget.update`) and the host paints when Qt composites. Dumps and release run inside the host's `make_current`/`done_current` hooks. Driver options `buffersNoSwap`, `buffersOpaqueAlpha`, `useSystemBuffer=False` because Qt owns the swap. `sRGBDisable=True`: Qt's framebuffer is plain RGBA8 and its blit does not decode sRGB textures (with `setTextureFormat(GL_SRGB8_ALPHA8)` the screen showed the background at 5 instead of 40), so OCCT writes gamma-space colours and the screen equals the dump. The default `QSurfaceFormat` requests depth 24 and stencil 8 (`configure_surface_format()`, called in `app.run` and by the pytest `qapp_args` fixture). The native handle given to the neutral window is the top-level window's: that is the surface Qt's context has been made current on.
- **ViewCube animation** is not OCCT's blocking fixed loop: `SetFixedAnimationLoop(False)`, and the canvas advances it one step per painted frame (`ViewCube.tick` from `Scene.render_frame`), scheduling the next frame until it ends. Input stays live during the animation.
- **Overlays and the fit reserve:** the host sizes overlay widgets and tells the canvas how many logical pixels the bottom overlay covers (`set_reserved_bottom`); `Scene.fit(reserve_bottom)` zooms out to the remaining height and centres the model in it, so fit/home/standard views never put the model behind the navigation bar.
- **Dock allowed areas and features:** timeline bottom only and locked (`NoDockWidgetFeatures`); browser and command dialogs left or right, movable and floatable, not closable until chunk 4 manages layouts. Enforced with `setAllowedAreas`/`setFeatures`, tested.
- **Dock title bars are Qt widgets** (`DockTitleBar` in `main_window.py`). Qt's `QDockWidgetLayout::wmSupportsNativeWindowDeco()` is true on Windows, so a floating dock without a title bar widget gets the native frame (white title bar) and its drag runs through the native window move, where re-docking by drag failed. A title bar widget keeps floating docks frameless and themed on every platform and routes drag and drop through Qt. The widget reports its fixed height as its size hint, or the dock content slides under it.
- **Why the first end-to-end test missed the re-dock failure:** it re-docked with `setFloating(False)`, the API path; Qt's hover-and-plug drop logic and the Windows native-frame drag never ran. Dock drags in `test_e2e_window.py` are now press, move and release sequences on the title bars.
- **Status bar:** permanent labels get a 10 px margin (`STATUS_LABEL_MARGIN`) and `QStatusBar::item` has no frame.
- **End-to-end evidence:** `tests/ui/test_e2e_window.py` uses the real cursor (`QCursor.setPos`) for hover so events travel through the window system, compares the navigation bar's on-screen pixels (`QScreen.grabWindow`) with its own `grab()`, checks the timeline and status bar geometry and the hover message, and writes `test-output/e2e_window.png`. CI uploads `test-output/` on every run as `screenshots-windows`.
- **Picking reports faces by stable ID** (`F:Box1:top`), resolved from the `StdSelect_BRepOwner` sub-shape through the body's `NameMap`. Front view looks at OCCT's `left` (-Y) box face; the tests encode that.
- **Screenshot comparison is renderer-tolerant** (`tests/ui/imagecompare.py`): silhouette IoU >= 0.97 against the flat background plus a 16 x 12 grid of mean colours within 40 per cell and 12 on average. Chosen over forcing software rendering because the test must also prove Dwayne's NVIDIA driver draws the scene correctly, and per-pixel equality would tie the golden to one driver's anti-aliasing and gamma. The golden was produced on Mesa llvmpipe; `JJCAD_UPDATE_GOLDEN=1` rewrites it (say so in the commit). A companion test proves a wrong view or zoom still fails.
- **Picking at display scale** runs `tests/ui/_pick_at_scale.py` in a subprocess per scale (`QT_SCALE_FACTOR` 1, 1.25, 1.5) with the real host window, docks hidden so the canvas fits a small runner display; the parent asserts the device pixel ratio, the native window size and the picked IDs, and that no Qt warning was printed.
- **CI Mesa:** `mesa3d-26.2.4-release-msvc.7z` from pal1000/mesa-dist-win, SHA-256 `351fc8c8b695878ffb3eaa044b3ead08672a48b1a045e3c3e3975811df0f6695` (computed from the download on 2026-10-11; the project publishes no hashes), `opengl32.dll`, `libgallium_wgl.dll` and `dxil.dll` copied next to `python.exe` and into `Scripts`, archive cached. `GALLIUM_DRIVER=llvmpipe`. On failure `test-output/` (actual screenshot and silhouette diff) is uploaded as an artifact.
- **Two GPUs on Dwayne's PC** (NVIDIA RTX 3060 Ti and AMD Radeon integrated). Windows picks the GPU per executable; a Python process may land on the integrated one. To force NVIDIA: Windows Settings > System > Display > Graphics > Add desktop app > browse to the venv's `python.exe` (and `pythonw.exe`) > Options > High performance; or NVIDIA Control Panel > Manage 3D settings > Program Settings > add `python.exe` > "High-performance NVIDIA processor". The status bar shows which renderer is in use; the startup log line `OpenGL vendor=... renderer=... version=...` records it.

### Known issues and shortcuts

- Toolbar tabs Solid, Surface, Mesh, Sheet Metal, Utilities exist but are empty until later phases register commands.
- Timeline transport buttons (first, previous, play, next, last) are present but disabled; rollback is Phase 4.
- Keyboard shortcuts are declared on commands (`view.fit` is F6) but not yet bound to the window (chunk 4).
- Dock layout and window size are not saved between runs yet (chunk 4); every launch fits the window to the screen afresh.
- Thumbnail in `.jjcad` is still the placeholder PNG until chunk 3.
- Hovering shows the element ID in the status bar (left) and OCCT's own dynamic highlight outlines the face; selection is chunk 3.
- Body shading uses OCCT's default material with the viewer's default lights in gamma space; a Fusion-like environment look is for later.
- `QOpenGLWidget` adds one composited blit per frame; the one-million-triangle benchmark in chunk 3 measures the cost.
- On the native `windows` platform in CI, test windows open briefly on the runner's desktop session; harmless, but the run is not headless there.
- Phase 0 items still open: `load(path, regenerate=False)` bodies have no element names; fillet on a tangent edge reports OCCT's own error text.

## Next step

Wait for Dwayne's third chunk 2 hands-on check (locked Timeline, dock float and re-dock by drag, dark floating title bars, renderer label margin). Then **Phase 1 chunk 3**: face/edge/vertex selection with highlighting, real thumbnail on save, view-only STEP open validated in a subprocess, the one-million-triangle benchmark scene with FPS readout and a timed navigation test. State the plan and wait for approval.
