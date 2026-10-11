# JJ CAD status

## Phases completed

**Phase 0: Foundations** — merged to `main` 2026-10-11. 78 tests, green in GitHub Actions on `windows-latest`, Python 3.12. Hands-on check passed by Dwayne on Windows.

## Phase 1: Shell and viewer (in progress, branch `claude/peaceful-pasteur-95iikw`)

### Chunk 1 complete: shell host and UI registration API

- Tests: **109 passed** on the Windows GitHub Actions runner on the native `windows` Qt platform (run 10, commit `03e6009`). The Windows Actions run is the pass/fail evidence; the Linux dev container (offscreen) is only a fast local check. pytest-qt fails any test that emits a Qt warning.
- Hands-on check passed by Dwayne on Windows (100 tests at the time, all eight checks OK), then three fixes applied and pushed:
  1. App bar and toolbar span the full width above the docks; timeline spans the full width below the side docks (Fusion 360 arrangement), with geometry tests.
  2. Timeline dock has a visible default height when empty, with a test.
  4. On Dwayne's 1366 x 768 display the fixed 1440 x 900 window overflowed the screen and hid the timeline strip and status bar. The window now sizes itself to the available screen area (screen minus taskbar) and re-fits once the real frame is known after the first show. Confirmed by Dwayne on Windows. Tests check the frame stays inside a simulated 1366 x 768 screen and inside the real screen, and that the timeline strip has at least 40 px visible with the status bar fully inside the window.
  5. Those tests first failed on Windows (15 then 17 failures) because the shared fixture simulated a 1600 x 1000 screen larger than the real display; fixed by sizing test windows from the real screen (see decisions).
  3. `QFont::setPointSize: Point size <= 0 (-1)` at launch: caused by `font-size: 12px` in the stylesheet (a pixel-size font reports `pointSize()` -1, which the Windows style uses for dock titles, QTBUG-3555). Fonts are now point-sized; a launch test asserts zero Qt warnings. Dwayne's first Windows run of that test failed on the *offscreen* platform's own font-database message, so the suite now runs on the native `windows` platform on win32 (real dock title painting) and passes there in CI. Confirmed by Dwayne on Windows: 106 passed, no QFont warning, toolbar layout correct.

### Approved Phase 1 plan

| # | Chunk | Status |
|---|---|---|
| 1 | Plugin API 1.1 (UI registrations) + shell host window with six regions: app bar, workspace selector, toolbar tabs and panels, browser, timeline, command dialogs | **Done** |
| 2 | OCCT viewer widget: canvas, ViewCube (`AIS_ViewCube`), navigation bar, orbit/pan/zoom/fit, screenshot and picking tests, Mesa in CI | Next |
| 3 | Face/edge/vertex selection with highlighting, document wiring (real thumbnail on save), view-only STEP open (subprocess validated, reusable by Phase 4), one-million-triangle benchmark scene with FPS readout | Pending |
| 4 | Marking menu (right-click radial), S-key command search, shortcuts from `CommandSpec`, dock layout save and restore, STATUS update | Pending |

Viewer embedding: a plain `QWidget` with `WA_NativeWindow`, `WA_PaintOnScreen`, `WA_NoSystemBackground`; `winId()` wrapped in `WNT_Window` and handed to a `V3d_View` on an `OpenGl_GraphicDriver`. Canvas is the central widget and never docks. Event positions are multiplied by `devicePixelRatio`.

Dwayne's answers to the plan's open questions:

1. **Branch:** use the assigned branch `claude/peaceful-pasteur-95iikw`, no `phase-1-shell-viewer` branch.
2. **STEP in Phase 1:** view-only open (bodies shown, not in history, not saved). Still run the validity check on the loaded shape. Write the loader so Phase 4 can reuse it.
3. **Workspaces:** Design, plus greyed placeholders for Leather, Manufacture, Drawing, Simulate, all registered through the plugin API.
4. **Icons:** bundle Tabler Icons, tinted for the dark theme, licence file included.
5. **Marking menu:** Fit, Home, Look At, Isolate, Undo, Redo, Repeat Last, Delete. Grey out items that do not apply to the current selection.
6. **Display scale:** Dwayne's monitor is at 100 percent. Test picking at 100, 125 and 150 percent regardless.
7. **Mesa in CI:** approved for CI only. Pin a specific Mesa release and verify its checksum.

### Decisions made in Phase 1 so far

- **Plugin API 1.1.0** (minor bump, no deprecations): `Session`; `icon`, `tooltip`, `shortcut` on `CommandSpec`; `register_workspace`, `register_toolbar_tab`, `register_panel`, `add_to_panel`, `register_region`, `register_command_dialog`. All owner-tracked; `unregister_owner` strips them.
- **`jjcad.api.ui`** is the Qt-facing half of the API (`Region`, `CommandButton`, `icon`, `theme`). Headless plugins never import Qt. UI plugins import only `jjcad.api` and `jjcad.api.ui`.
- **UI-invoked commands take the `Session`** as their only positional argument. `Session.invoke()` opens the command's registered dialog if it has one, otherwise calls the callback. Phase 0's `solid.box` and `solid.fillet` keep their programmatic signatures and are not placed on the toolbar until Phase 4 gives them dialogs.
- **Session events** (`document`, `history`, `selection`, `dirty`, `workspace`) are how regions refresh; `core` never imports Qt.
- **Main window is a host of slots** (`app_bar`, `workspace_selector`, `toolbar`, `left_dock`, `center`, `overlay_top_right`, `overlay_bottom`, `bottom_dock`, `right_dock`) and rebuilds from the registry when a plugin loads or unloads. Region factories are `factory(session, parent) -> QWidget`.
- **App bar buttons are panels** under the pseudo-tab `app_bar` (workspace `""`), so any plugin can add a button there with `add_to_panel`.
- **Panels with no items are hidden**; an empty tab shows "No tools in this tab yet".
- **Window size on launch:** `MainWindow.fit_to_screen()` prefers 1440 x 900, bounded to the available screen area less an 8 px margin, centred. `MainWindow(session, available_geometry=QRect)` lets tests simulate a display.
- **Layout tests never depend on the real display size.** The shared UI fixture sizes the window from the real available screen. A simulated screen (`tests/ui/conftest.py::simulated_screen`) is clamped to the real one: it may be smaller than the display, never larger, because the native Windows window manager clamps oversized windows and Qt warns (the GitHub runner's display is only about 1044 px wide; Dwayne's is 1366 x 768).
- **Windows Actions is the evidence.** A change is done only when the Windows runner is green; Linux container results are not reported as proof.
- **Theme:** colours in `jjcad/ui/theme.py`; font sizes in points only (see fix 3). Tabler Icons v3.31.0 subset in `jjcad/ui/assets/tabler`, MIT licence alongside.
- **Qt test platform per OS** (`tests/conftest.py`): native `windows` on win32 so tests exercise the real window system and style; `offscreen` elsewhere. `QT_QPA_PLATFORM` overrides. CI no longer forces offscreen.
- **Platform noise is scoped**: the offscreen plugin's own messages (`propagateSizeHints`, `raise`, `QFontDatabase: Cannot find font directory`) are ignored only when offscreen is in use, through a per-test `qt_log_ignore` marker. Nothing is ignored on Windows; font warnings are never blanket-ignored.
- **Linux dev container** can run the whole suite (Python 3.12 venv, `cadquery-ocp` Linux wheel, offscreen Qt). Windows remains the target; CI runs on Windows only.

### Known issues and shortcuts

- The canvas slot shows "No canvas region registered" until chunk 2. Three of the nine regions (canvas, ViewCube, navigation bar) do not exist yet.
- Toolbar tabs Solid, Surface, Mesh, Sheet Metal, Utilities exist but are empty until later phases register commands.
- Timeline transport buttons (first, previous, play, next, last) are present but disabled; rollback is Phase 4.
- Keyboard shortcuts are declared on commands but not yet bound to the window (chunk 4).
- Dock layout and window size are not saved between runs yet (chunk 4); every launch fits the window to the screen afresh.
- Thumbnail in `.jjcad` is still the placeholder PNG until chunk 3.
- On the native `windows` platform in CI, test windows open briefly on the runner's desktop session; harmless, but the run is not headless there.
- Phase 0 items still open: `load(path, regenerate=False)` bodies have no element names; fillet on a tangent edge reports OCCT's own error text.

## Next step

**Phase 1 chunk 2: OCCT viewer.** Add `jjcad/ui/viewer/` (native-window `ViewerWidget`, Qt-free `Scene` wrapper over V3d/AIS), a built-in `viewer` plugin registering the `canvas`, `viewcube` and `navbar` regions and the view commands (fit, home, six standard views, orbit/pan/zoom modes); CI step that downloads a pinned Mesa `opengl32.dll` with checksum verification and runs with `QT_QPA_PLATFORM=windows`; tests: viewer opens with a box and renders a non-blank frame, picking at a known pixel returns `F:Box1:top` at 100, 125 and 150 percent scale, screenshot of the reference scene matches `tests/golden/viewer/reference_scene.png` within tolerance. Show pytest output, then stop for Dwayne's hands-on check (orbit, pan, zoom, fit, ViewCube, navigation bar, resize without flicker).
