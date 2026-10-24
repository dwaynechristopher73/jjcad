# Tricky code, proven solutions. Part B: the UI, the tests and the tooling

**Who this is for:** a Claude Code session about to change the window, the canvas, a tool's keyboard handling, a test fixture, the hands-on scripts or the KB generator; Dwayne when a run goes red or a hands-on step misbehaves.
**Read this when:** before writing code in `jjcad/ui`, `jjcad/plugins/sketch` (the Qt side), `tests/ui`, `tools/handson` or `tools/kb_gen.py`, and before diagnosing a red Actions run or a failing screen-grab test.

Back to [INDEX.md](INDEX.md). The index page of this library is [07-tricky-code-solutions.md](07-tricky-code-solutions.md); the solver and geometry problems are in [07-tricky-code-solutions-a.md](07-tricky-code-solutions-a.md). Related: [09-testing-and-verification.md](09-testing-and-verification.md) (sections 6, 7 and 9), [05-scripts-and-tools.md](05-scripts-and-tools.md) (sections 2.2 and 4), [01-architecture.md](01-architecture.md) sections 11 and 12, [10-glossary.md](10-glossary.md).

How this page is made: hand-written from `git log --stat`, `STATUS.md` and its archives under `docs/status/` (the decisions, the known issues, every red or cancelled run), the spikes in `tools/spikes/`, the tests and the local hands-on reports, read at `main @ 55ad577` (2026-10-23). Every code line below is copied from the repository with its path and lines, or was written and run in a KB session with its output shown. Every entry is **BUILT** unless its heading says otherwise (B8 is an **OPEN** fault); the proof names the test (with its line), the Actions run or the report that shows it.

**Words used on this page.** A *badge* is the small pictogram drawn beside a curve for a constraint (a rule the solver keeps). A *hollow dot* marks a free end. A *value box* is the small field beside the cursor that takes a typed length or angle while a tool runs; the *padlock* beside it shows the typed value is locked. A dimension's text reads *fx:* before its value when the value comes from an expression, and sits in parentheses when the dimension is *driven* (it only reads a measurement). The *Actions run* is the GitHub-hosted Windows test run; the *runner* is its machine, with a software renderer (Mesa llvmpipe) and a screen about 1044 px wide. A *grab* is a screenshot of the window taken by a test. ([10-glossary.md](10-glossary.md) has the rest.)

## Entries

| # | Problem | Where it lives |
|---|---|---|
| B1 | The canvas is a `QOpenGLWidget`, never a native child window | `jjcad/ui/viewer/widget.py`, `scene.py`, `jjcad/ui/main_window.py` |
| B2 | The overlay repaints only while it has content; redisplay per frame | `jjcad/ui/viewer/sketch_overlay.py`, `jjcad/plugins/sketch/painter.py` |
| B3 | Text entry over the GL canvas: the text-entry guard | `jjcad/ui/shortcuts.py` |
| B4 | Value boxes and keyboard focus | `jjcad/ui/value_box.py`, `jjcad/plugins/sketch/tool_boxes.py`, `dimension_box.py` |
| B5 | Modal dialogs in tests: the answer hook and the watchdog | `jjcad/plugins/sketch/controller.py`, `tests/ui/watchdog.py`, `tests/ui/sketch/conftest.py` |
| B6 | The 1024 x 728 runner screen: toolbar overflow, scrolled buttons, whole-pixel clicks | `jjcad/plugins/shell/panels.py`, `tests/ui/sketch/conftest.py` |
| B7 | Two-tier timing limits and the better of two passes | `tests/ui/test_benchmark.py`, the headless tiers |
| B8 | Screen-grab tests and the canvas-grab fault (**OPEN**) | `tests/ui/sketch/conftest.py`, `tools/spikes/canvas_grab/` |
| B9 | Real-pointer tests: the helper that says what took the pointer | `tests/ui/real_pointer.py` |
| B10 | pyautogui hands-on checks and the limits of Windows OCR | `tools/handson/` |
| B11 | Fail-first stubs: the stub runner, and what killed its restore | the working rules, the commit messages |
| B12 | PowerShell quoting, UTF-8, CRLF and commit messages through files | the working rules |
| B13 | The KB generator dropped the text after an empty block | `tools/kb_gen.py` |
| B14 | A dataclass in a module loaded from its file | `tools/kb_gen.py`, `tests/unit/test_kb_gen.py` |
| B15 | Status-bar messages clipped at 1366 px; a label whose minimum width is its text | `jjcad/ui/main_window.py`, `jjcad/ui/elided_label.py` |
| B16 | Qt dock sizing: a dialog's room, a minimized dock, the dock body | `jjcad/ui/main_window.py` |
| B17 | Qt test input quirks: double-clicks, combo boxes, menus, dock drags | `tests/ui/` |
| B18 | The dwell timer re-ran a stale event | `jjcad/plugins/sketch/tools.py` |
| B19 | OCCT viewer quirks: Ctrl+box toggled, a near-white highlight, menu ticks, the first-body fit | `jjcad/ui/viewer/scene.py`, `widget.py`, `jjcad/api/ui.py` |

---

## B1. The canvas is a `QOpenGLWidget`, never a native child window

**Problem.** Phase 1 chunk 2's first round (run 15, 154 tests green) failed Dwayne's hands-on check: after dragging the timeline dock the navigation bar was smeared with a stuck highlight, the status bar was gone and hover IDs never showed; a floated dock would not re-dock by drag.

**Why it is tricky.** The canvas was a native child window (its own HWND, `642b511` passed it to `WNT_Window` as a PyCapsule) that OCCT drew into. Qt paints native children from the top-level backing store and cannot repaint them reliably over a surface it does not own, so every overlay beside the GL window had to be a native sibling too, and the native canvas covered the status bar. Floating docks got Windows' native frame (`QDockWidgetLayout::wmSupportsNativeWindowDeco()` is true on Windows), whose drag runs through the native window move, where re-docking failed. Green tests proved nothing here: the end-to-end test re-docked with `setFloating(False)`, the API path, so Qt's drop logic never ran.

**What was tried.** `642b511` (the native HWND), `4e947f4` (the `QOpenGLWidget`), `0f747f2` (the end-to-end window test on real pixels), `9fba21a` (dark Qt-drawn title bars on every dock, the Timeline locked), passed by Dwayne on the third round at `f2c9dd8` (`docs/status/phase-1.md`, "Phase 1", "Chunk 2: OCCT viewer (second round after a failed hands-on check)").

**Proven solution.** OCCT renders into Qt's framebuffer and Qt composites everything, so overlays are ordinary widgets. `jjcad/ui/viewer/widget.py:146-151` (the context is attached once, to the top-level window's native handle, the surface Qt's context is current on) and `:178-186`:

```python
    def initializeGL(self) -> None:  # noqa: N802 - Qt override
        if self.scene is None or self.scene.is_attached:
            return
        ratio = self.devicePixelRatioF()
        try:
            self.scene.attach_external(int(self.window().winId()), round(self.width() * ratio), round(self.height() * ratio))
```

```python
    def paintGL(self) -> None:  # noqa: N802
        if self.scene is None or not self.scene.is_attached:
            return
        animating = self.scene.render_frame()
        self.frame_count += 1
        self._frame_times.append(time.perf_counter())
        self.frame_painted.emit()
        if animating:
            self.update()  # a decoration animation wants the next frame
```

`Scene.attach_external` (`jjcad/ui/viewer/scene.py:253-261`) wraps Qt's current context in an `OpenGl_Context` and gives an `Aspect_NeutralWindow` to `V3d_View.SetWindow`; the driver options `buffersNoSwap`, `useSystemBuffer=False` and `sRGBDisable=True` (`scene.py:215-222`) because Qt owns the swap and its framebuffer is plain RGBA8 (with an sRGB texture format the background showed 5 instead of 40). Every dock has a `DockTitleBar` (`jjcad/ui/main_window.py:140`), which keeps floating docks frameless and routes drag and drop through Qt. The standing rule in `CLAUDE.md` follows from this: anything drawn over the 3D canvas is an ordinary Qt widget, never a native child window (the marking menu, the command search, the value boxes, the rubber band, the overlay).

**Proof.** `tests/ui/test_e2e_window.py:111` (real dock drags by press, move and release on the title bars; the navigation bar's on-screen pixels compared with its own `grab()`); `tests/ui/test_launch.py:29` (zero Qt warnings at launch); the renderer-tolerant screenshot golden (`tests/ui/imagecompare.py`). Hands-on: Dwayne's third check, `docs/status/phase-1.md` as above.

**Pitfalls.** `render_frame` takes a new canvas size only at the next paint (`scene.py:295-299`): between a resize and that paint, `at()` in a test and the app's own mouse mapping use the old size (the canvas-grab fault, B8, starts here). `QOpenGLWidget` adds one composited blit per frame; the benchmark figures include it. Qt's `TOC_RGB` colours are treated as linear by OCCT and lightened; use `Quantity_TOC_sRGB`.

---

## B2. The overlay repaints only while it has content; redisplay per frame

**Problem.** The first sketch overlay updated itself on every painted 3D frame, which made Qt composite the window a second time per frame and halved the Phase 1 benchmark to 29.9 fps at the 60 Hz vsync (caught by the benchmark test's 30 fps hardware threshold); 56 to 58 fps after the fix.

**Why it is tricky.** The overlay is the transparent child widget that draws the rubber band, badges and dimension text over the canvas (B1). Its repaint is a second composite of the whole window; done per frame it costs a frame. But while it *has* something to draw it must follow every frame, or its drawing lags the geometry under it.

**What was tried.** `04bcca5` (the overlay updating on every frame) then `7078704` (repaint only while a painter has content); the chunk 1 spike `tools/spikes/sketch_redisplay.py` measured the redisplay strategies first (`docs/status/phase-2-chunk-1.md`, "Chunk 1 spike").

**Proven solution.** `jjcad/ui/viewer/sketch_overlay.py:48-53`:

```python
    def _on_frame_painted(self) -> None:
        """Repaint with the 3D frame only while a painter has something on
        screen: an update on every frame would composite the window a
        second time per frame and halve the frame rate at vsync."""
        if any(getattr(painter, "has_content", lambda: True)() for _name, painter in self.overlay_painters):
            self.update()
```

`SketchPainter.has_content` (`jjcad/plugins/sketch/painter.py:152`) is true while a tool has a preview, or badges or dimensions are drawn. The sketch itself is one `AIS_Shape` per display style, updated with `SetShape` plus `Redisplay` on every change (the spike measured a new `AIS_Shape` per frame and `SetShape` at the same cost, 0.5 ms for 50 edges and 3.0 ms for 400 on top of the 16.6 ms frame).

**Proof.** `tests/ui/test_benchmark.py:78` (`test_benchmark_navigation_frame_rate`, 30 fps on a GPU); `tests/ui/sketch/test_sketch_timing.py:37` (`test_redisplaying_the_active_sketch_per_frame_stays_within_the_spike_limits`, build plus display of 400 edges in two tiers, 15 ms on a GPU and 60 ms on a software renderer, after runs 89 to 91) and `:84` (the dimension paint, 40 ms and 160 ms).

**Pitfalls.** Inside a sketch the overlay always has content (badges), so the rate halves there by design; dimension text adds no new frame cost beyond its paint. A regrid or a redisplay that happens *inside* a painted-frame handler shows one or two frames later: a test settles again before it grabs (B8). `QWidget` already has a `painters` attribute, so the list is `overlay_painters`. The dimension paint test's figure is twice the spike's because it paints through the full layout path; its limit keeps the same headroom rule.

---

## B3. Text entry over the GL canvas: the text-entry guard

**Problem.** Every command's key is a window-wide `QAction` (Ctrl+S, S for the search, L for Line, Esc, Ctrl+Z), so typing an `s` into a field opened the command search, Esc cleared the selection and Ctrl+Z undid the document instead of the field's own typing.

**Why it is tricky.** Qt asks the focused widget first with a `ShortcutOverride` event; only when nothing accepts it does the window's shortcut fire. A `QLineEdit` does not accept it for keys that are bound as shortcuts, so the guard has to accept on the field's behalf, and only for the keys a field should keep.

**What was tried.** Phase 1 chunk 4 built the guard on the shortcut list's filter field, the app's only text field then (`2263498`; `docs/status/phase-1.md`, "Phase 1", chunk 4, "Text entry (addition D)"), with the note that Phase 2 must re-run the check on its own fields; chunk 3's value boxes and chunk 4's command line did.

**Proven solution.** `jjcad/ui/shortcuts.py:34-46` and `:72-84`:

```python
TEXT_ENTRY_TYPES = (QLineEdit, QTextEdit, QPlainTextEdit, QAbstractSpinBox)
TEXT_ENTRY_PROPERTY = "jjcad_text_entry"  # set to True on a custom widget that edits text
KEEPS_KEYBOARD_PROPERTY = "jjcad_keeps_keyboard"  # a field the app must not take the keyboard from (the command line)
# Keys a text field keeps for itself even when a command is bound to them.
GUARDED_KEYS = {
    (Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier),
    (Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier),
    (Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier),
    (Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier),
    (Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier),
    (Qt.Key.Key_Enter, Qt.KeyboardModifier.NoModifier),
    (Qt.Key.Key_Enter, Qt.KeyboardModifier.KeypadModifier),
}
```

```python
class TextEntryGuard(QObject):
    """Application event filter: keeps typing and editing keys inside text fields."""

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 - Qt override
        if event.type() == QEvent.Type.ShortcutOverride and is_text_entry(watched):
            key_event: QKeyEvent = event  # type: ignore[assignment]
            modifiers = key_event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
            plain = modifiers in (Qt.KeyboardModifier.NoModifier, Qt.KeyboardModifier.ShiftModifier)
            typing = plain and bool(key_event.text()) and key_event.text().isprintable()
            if typing or (key_event.key(), modifiers) in GUARDED_KEYS:
                event.accept()
                return True
        return False
```

A custom editor sets the `jjcad_text_entry` property (`jjcad/ui/value_box.py:32`); the command line's field also carries `jjcad_keeps_keyboard` (`keeps_keyboard`, `shortcuts.py:55-58`), so the tools' value boxes leave the keyboard with it (B4). The Parameters table takes F2 the same way, by accepting that `ShortcutOverride` while it has a current cell and no editor open (F2 is the window's Pan key; `docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4)", item 14).

**Proof.** `tests/ui/test_shortcuts.py:208` (`test_text_field_keeps_typing_and_its_own_undo_redo_and_escape`); `tests/ui/sketch/test_sketch_chunk3_value_box.py:247` (tool letters typed into a box stay letters, no tool or search opens); `tests/ui/sketch/test_sketch_chunk4_command_line.py:172` (an `s` in the strip is an `s`, the canvas keeps the tool keys). Hands-on: Phase 1 chunk 5 step 8 (`handson_out/chunk5/REPORT.md`, 2026-10-17, local), `p2c4` step 14.

**Pitfalls.** Return is bound to a hidden `sketch.accept` command, so fields keep Return only through `GUARDED_KEYS`; a new key bound to a command that a field also needs must join that set. A custom widget that edits text and forgets the property loses its keys to the commands. The Parameters table once edited on *any* key press (`AnyKeyPressed`), so a tool letter typed with the table focused went into a cell; it now edits on double-click and F2 only.

---

## B4. Value boxes and keyboard focus

**Problem.** Four focus problems in one widget. After Enter or Esc in the dimension value box the keyboard stayed off the canvas, so with the Change Parameters table open the next D went into a table cell (found by `p2c3`). Tab moved the focus to the next widget instead of locking the value. The tools' boxes took the keyboard back on every sync, so a pointer move between two typed command-line points put the second into the Length box. And the box opened in the middle of the canvas when a dimension had just been placed, because the painter had not drawn its text yet.

**Why it is tricky.** Qt's own rules fight the sketch's: Tab is focus navigation, a closed widget hands the focus to whatever Qt picks next, and a field that opens takes the keyboard. The canvas is where the tool keys live, so every box has to give the keyboard back deliberately.

**Proven solution.** Tab reaches the box's own key handler, `jjcad/ui/value_box.py:161-162` and `:179-184`:

```python
    def focusNextPrevChild(self, _next: bool) -> bool:  # noqa: N802 - Qt override
        return False  # Tab reaches keyPressEvent instead of moving the focus
```

```python
        if key == Qt.Key.Key_Tab:
            if self.typed:
                self.lock()
            self.tabbed.emit(True)
            event.accept()
            return
```

The keyboard goes back to the canvas when a box closes, `jjcad/plugins/sketch/dimension_box.py:104-116` (`close`: `view.setFocus()` when the box had the focus) and `jjcad/plugins/sketch/tool_boxes.py:113-121` (`hide`, the same for the tools' boxes); a tool box takes the keyboard only when the focus widget does not keep it, `tool_boxes.py:108-109`:

```python
        if not widget.hasFocus() and not keeps_keyboard(QApplication.focusWidget()):
            widget.take_focus()
```

The dimension box computes its layout on the spot instead of waiting for the painter's text (`docs/status/phase-2-chunk-3.md`, "Chunk 3 build state", session 3: the two app defects `p2c3` found).

**Proof.** `tests/ui/sketch/test_sketch_chunk3_value_box.py:337` (`test_the_keyboard_goes_back_to_the_canvas_when_the_box_closes_so_a_tool_key_still_works_with_the_parameters_table_open`), `:206` (Tab locks with the padlock, Shift+Tab goes back, Ctrl+Z undoes the typing only); `tests/ui/sketch/test_sketch_chunk4_command_line.py:100` (a pointer move between typed points leaves the keys with the strip). Hands-on: `p2c3` steps 1 and 10 (`handson_out/p2c3/REPORT.md`, 2026-10-18, local), `p2c4` step 14.

**Pitfalls.** The padlock shows a frame later than the Tab that locks it: the chunk 3 test that grabbed the screen straight after Tab failed 3 runs of 4 at 1024 x 728 (fixed in `cadd13f` by polling the grab for up to a second; B8). A box near the canvas edge is pulled inside the canvas host, so it may not cover the text (a known issue). Ctrl+Z inside a box is the field's own undo, kept from the document's Undo by the guard (B3).

---

## B5. Modal dialogs in tests: the answer hook and the watchdog

**Problem.** Run 117 (`48f8920`, the over-constraint dialog's first commit) hung 33 minutes on the runner until it was cancelled; run 118 (`1134838`, the first fix) failed because the dialog's own test cleared the hook *after* its over-constraining action.

**Why it is tricky.** A modal box blocks its test for ever with nobody to click it. Locally no test reached the dialog; on the runner's small canvas whole-pixel clicks over-constrain by surprise, and the offending step is still not known (`docs/status/phase-2-chunk-3.md`, "Dwayne's hands-on check of chunk 3", finding 1 and the runs 117 and 118).

**What was tried.** `48f8920` (the dialog), `1134838` (the hook, cleared too late in the dialog's test), `e1d8750` (the clear moved above the over-constraining action; its message does not say so), then chunk 4 item 6 (`ce03892`): the watchdog, the `real_dialog` marker and the Actions timeout.

**Proven solution.** The hook, `jjcad/plugins/sketch/controller.py:63` (`DIALOG_ANSWER: Any = None`) and `:443-451`:

```python
    def confirm_driven(self) -> bool:
        """The over-constraint question (reference 9.3; Dwayne's chunk 3 finding
        1: the status-bar warning went unnoticed): a modal dialog in plain
        English; "Create driven" makes the parenthesised dimension, "Cancel"
        makes nothing and leaves the Dimension tool active."""
        from PySide6.QtWidgets import QMessageBox

        if DIALOG_ANSWER is not None:
            return bool(DIALOG_ANSWER())
```

The fixture sets it for every sketch UI test and clears it *before the body* for a test marked `real_dialog`, `tests/ui/sketch/conftest.py:68-87`:

```python
@pytest.fixture
def dialog_answers(request):
    """The over-constraint dialog is answered "Create driven" without showing, and every
    such answer is recorded here, so a test that over-constrains by surprise (whole-pixel
    clicks on a small canvas) never blocks the suite on a modal box. A test that wants
    the real box is marked ``@pytest.mark.real_dialog``: the hook is cleared here, before
    the test body runs (chunk 4 item 6; `1134838` cleared it in the body after the
    over-constraining click, so the auto-answer took that dialog and run 118 failed)."""
    from jjcad.plugins.sketch import controller as ctl

    answers: list[bool] = []

    def answer() -> bool:
        answers.append(True)
        return True

    previous = ctl.DIALOG_ANSWER
    ctl.DIALOG_ANSWER = None if request.node.get_closest_marker("real_dialog") else answer
    yield answers
    ctl.DIALOG_ANSWER = previous
```

The watchdog, `tests/ui/watchdog.py:46-64`, polls `QApplication.activeModalWidget()` every 250 ms and closes a modal box still open 10 s after it was first seen (`JJCAD_MODAL_TIMEOUT`); the autouse fixture `modal_watchdog` (`tests/ui/conftest.py:27-38`) fails the test with the box's title and text. The Actions test step has `timeout-minutes: 30` (`.github/workflows/tests.yml:56`).

**Proof.** `tests/ui/sketch/test_dialog_hook.py:15` and `:23` (the hook set for an unmarked test, cleared before a marked one's body); `tests/ui/test_modal_watchdog.py:37`, `:51`, `:62` (a child pytest at a 1 s timeout fails in seconds naming the box); `tests/ui/sketch/test_sketch_chunk3_dimension_tool.py:288` (the real dialog clicked). Runs 121 onwards green (`docs/status/phase-2-chunk-3.md`, "Actions runs of the fix session").

**Pitfalls.** Clear the hook before the action, never after it. Any new modal box needs the same two things: a hook the fixture can answer, and the watchdog's cover. The unsaved-changes prompt and the file dialogs are handled their own way (each button clicked for real inside the modal box; the native file dialogs stubbed, since test input cannot drive them).

---

## B6. The 1024 x 728 runner screen: toolbar overflow, scrolled buttons, whole-pixel clicks

**Problem.** Four red runs with one cause: the runner's screen is smaller than Dwayne's 1366 x 768. Chunk 2's hand-off left Windows Actions red from `838ca53` to `3851c05` because the Sketch tab's row (Create plus eleven Constraints buttons plus Finish Sketch, about 1200 px) forced the window past the screen edge and Finish Sketch out of the grab. Run 152 (`e76eb21`) failed on `QImage::pixelColor: coordinate (1156,85) out of range`: item 10's three new buttons pushed the Horizontal/Vertical button out of the row's viewport. Run 146 (`6acd63e`): two test lines crossed at their midpoints, and on the smaller canvas the whole-pixel clicks put a midpoint nearer the cursor than the crossing, so the midpoint snap won. Runs on `4300bb3`, `80475cd` and `696e5ad`: a circle clicked at a nominal radius 10 came out 10.114 on the smaller canvas, outside a 0.1 tolerance.

**Why it is tricky.** Neither the local run nor Dwayne's display shows any of it, and a test that assumes a button is in view, or that a click lands where its millimetres say, passes everywhere but the runner.

**What was tried.** `3851c05` (the row scrolls), `0796c35` (`JJCAD_TEST_SCREEN`), `b37b07a` (the test geometry), `2f7b755` (compare with the circle actually drawn), `77f42fb` (scroll the button into view), `444f6e3` (the dock body, B16); the rules in [09-testing-and-verification.md](09-testing-and-verification.md) section 6.

**Proven solution.** The panels sit in a horizontal scroll area and Finish Sketch stays outside it, `jjcad/plugins/shell/panels.py:1-10` (the module note) and `:70-75`:

```python
        self.scroll = QScrollArea(self)
        self.scroll.setObjectName("panel_scroll")
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
```

The runner's screen on a bigger display, `tests/ui/sketch/conftest.py:57-65`:

```python
def simulated_test_screen():
    """``JJCAD_TEST_SCREEN=1024x728`` runs the sketch UI tests in a window
    fitted to that screen (clamped to the real one), to reproduce the
    Windows Actions runner's small canvas on a bigger display."""
    spec = os.environ.get("JJCAD_TEST_SCREEN", "")
    if not spec:
        return None
    width, height = (int(v) for v in spec.lower().split("x"))
    return simulated_screen(width, height)
```

A test that reads a toolbar button's pixels scrolls it into view first with real clicks on the scroll bar (`tests/ui/sketch/test_sketch_chunk2_constraints.py:49-63`, `constraint_button`). The rule since run 152: the whole UI suite is run at `JJCAD_TEST_SCREEN=1024x728` before any commit that changes a menu, dock, panel or toolbar, and every new UI test is run there before its commit.

**Proof.** `tests/ui/sketch/test_toolbar_overflow.py:30` (`test_sketch_tab_row_scrolls_on_a_1024_screen_and_finish_stays_on_screen`, real clicks on the scroll bar, verdicts from the screen); `tests/ui/sketch/test_sketch_window_fits_screen.py:78`, `:128`, `:156` (the window and the status bar on screen at both sizes); `tests/ui/test_status_bar.py:23`. Runs 147, 153 and 39145837657 green after the fixes.

**Pitfalls.** Compare a result with the clicked coordinates, not the nominal ones. Pixel samples at whole-millimetre positions land on the adaptive grid's lines (5 mm apart at the test zoom): sample at 2.5 mm offsets or take the median over a 1 mm lattice. The simulated screen is clamped to the real one, never larger (the native window manager clamps oversized windows and Qt warns). A row that scrolls hides a button from a test that does not scroll. The toolbar rebuilds its rows on a mode change, so re-fetch its buttons afterwards.

---

## B7. Two-tier timing limits and the better of two passes

**Problem.** Runs 89, 90 and 91 (documentation-only commits after the green run 88) failed the redisplay test at 19.62, 20.30 and 21.74 ms for 400 edges against a fixed 15 ms; run 88's first attempt had failed the box-drag test at exactly its fixed 500 ms. Later, run 160 failed the Line-move test on one 22.452 ms move among 60 (0.8 ms here), and run 185 failed the benchmark on one 1007 ms orbit frame on a runner running at half its usual rate.

**Why it is tricky.** The runner draws through Mesa llvmpipe on a shared CPU: a slower path every time, not a load spike, so a limit measured on the RTX 3060 Ti is wrong there by a constant factor. On top of that the runner pauses now and then, so the slowest single sample of a gesture is noise, while a stall in the code path shows in every sample. Two tiers alone do not separate those.

**What was tried.** `9561146` and `713b219` (the two tiers on the redisplay and the selection limits, after runs 89 to 91; four consecutive greens 93 to 96 on `ci-fix`), `657cc34` (run 160: the best of two moves per position), `1134874` (run 185: the better of two passes per gesture), `d5e1c7f` (run 140: the headless tiers for the solver cases), `e19603a` (run 183: no budget on a reference path). The rule joined `CLAUDE.md`: timing limits take the benchmark's two tiers or are measured against a baseline taken in the same run, with the figure printed every run; a rerun is not evidence.

**Proven solution.** The tiers and the passes, `tests/ui/test_benchmark.py:31-47`:

```python
MIN_FPS_HARDWARE = 30.0
# Software threshold set from the Windows runner's measurement (run 23, Mesa
# llvmpipe 26.2.4, 4 vCPU): orbit 4.8 fps, zoom 5.4, pan 6.3, worst frame
# 250 ms. Half the slowest figure rounded down absorbs runner variance; the
# frame cap is four times the worst frame seen. A stall or a dropped frame
# path fails; ordinary runner noise does not.
MIN_FPS_SOFTWARE = 2.0
MAX_FRAME_S_SOFTWARE = 1.0
MAX_FRAME_S_HARDWARE = 0.5
MOVES = 30
PASSES = 2  # each gesture timed twice, the better pass kept (run 185)
SOFTWARE_RENDERERS = ("llvmpipe", "softpipe", "swrast", "gdi generic", "microsoft", "software", "mesa")


def is_software_renderer(name: str) -> bool:
    lowered = name.lower()
    return any(key in lowered for key in SOFTWARE_RENDERERS)
```

and `:121-139` (each gesture timed in `PASSES` passes, the better one kept, the slowest single frame of either still printed). A headless test has no renderer, so its tier is the shared runner, read from the environment, `tests/unit/sketch/test_solver_cases.py:38-40`:

```python
RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
MAX_SOLVE_S = 0.250 if RUNNER else 0.050  # ROADMAP: a fully constrained sketch solves in under 50 ms (on a PC)
MAX_PROBE_S = 0.250 if RUNNER else 0.050  # the constrained-flag probe on these small sketches
```

Every figure is printed in the pytest output and appended to a file under `test-output/` (in the `screenshots-windows` artifact).

**Proof.** Runs 93 to 96 (`docs/status/phase-2-chunk-2.md`, "Chunk 2 known issues", "Runner timing limits fixed"), run 161 (`657cc34`) and run 186 (`1134874`, its slowest single frame 679 ms, the kind of pause run 185 failed on). Each fix was checked with a stub that still fails on a stall of the code path (a pause in the first frame after every orbit start, 1116 ms) and passes on a one-off pause ([09-testing-and-verification.md](09-testing-and-verification.md) section 7).

**Pitfalls.** Measure with a spike before writing a limit (`CLAUDE.md`, "Report library behaviour before fixing tests"; the memory note of the same name). The headless tiers key on `GITHUB_ACTIONS` or `CI`, not on a renderer. A fixed budget inside a test's reference computation is a timing limit in disguise (run 183; [07-tricky-code-solutions-a.md](07-tricky-code-solutions-a.md), A4). A run that needs a rerun to pass is a failing test to fix.

---

## B8. Screen-grab tests and the canvas-grab fault (**OPEN**)

**Problem.** Three screen-grab tests have each failed once or twice reading no sketch blue where the geometry should be, and passed alone and in reruns: `tests/ui/sketch/test_sketch_chunk3_dimension_tool.py:69` (`test_one_line_by_cursor_zone_...`) and `tests/ui/sketch/test_sketch_chunk4_arcs.py:127` (`test_center_point_arc_sweep_follows_the_cursor_both_ways`) in session 4's baseline run, and `test_sketch_chunk4_arcs.py:219` (`test_the_parameters_table_takes_a_sweep_as_an_angle`) in session 4c. Dwayne made the three one open fault under the stop rule (2026-10-22): the root cause is not found.

**Why it is tricky.** The OCCT view takes a new canvas size only at the next paint (`jjcad/ui/viewer/scene.py:295-299`), so between a canvas resize and the next painted frame `at()` and the app's own mouse mapping both use the old size, and screen positions move by half the size change once painted; every sketch test's canvas is resized twice on entering a sketch and again when a dock opens. `grab_canvas` grabs by window handle, so a window lying over the canvas does not show in it (measured: a red tool-tip window over the centre left the grab's pixel unchanged).

**What was tried** (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4c)" and "(session 4d)"). The three tests 12 times each under CPU load with every grab compared to one 500 ms later (no grab differed); 12 more each logging every `at()`, mouse event and grab made while the view size was stale (none); 25 more each with a per-test trace; 30 fresh processes running the zone test first under load; 5 UI-suite and 4 full runs with the trace: no failure. Ruled out: a stale grab, a stale view size at the moments measured, a covering window for the grab, a camera animation, a second monitor. The dwell lead (run 181's mechanism) ruled out in session 4d: none of the three tests ever rests the cursor on a snap candidate, so the dwell never starts in them (15 runs under four stubs). The tools are kept in `tools/spikes/canvas_grab/` ([05-scripts-and-tools.md](05-scripts-and-tools.md) section 4): `trace_diag.py`, `grab_diag.py`, `stale_diag.py`, `rep_canvas_grab.py`, `burn.py`.

**What stands (not a solution).** The trace plugin is on for every local full run until it catches one: `$env:PYTHONPATH = "tools\spikes\canvas_grab"; $env:TRACE_DIAG_LOG = "<a log path>"; .venv\Scripts\python.exe -m pytest -p trace_diag`; it writes its log and two PNGs only for a failing test, so "no trace written" is part of a run's result ([09-testing-and-verification.md](09-testing-and-verification.md) section 3). If any of the three fails again: stop, root cause first, a fix in its own commit, test first; a rerun is not evidence. The helpers the tests use, `tests/ui/sketch/conftest.py:112-120` and `:201-207`:

```python
def settle(qtbot, canvas, frames: int = 2) -> None:
    """Let the canvas paint: events, then a wait for painted frames."""
    app = QApplication.instance()
    for _ in range(frames):
        target = canvas.frame_count + 1
        canvas.update()
        app.processEvents()
        qtbot.waitUntil(lambda: canvas.frame_count >= target or not canvas.isVisible(), timeout=3000)
    app.processEvents()
```

```python
def grab_canvas(window, canvas) -> tuple[QImage, float]:
    """A screen grab of the canvas area (device pixels) and the device ratio."""
    screen = window.screen() or QGuiApplication.primaryScreen()
    top_left = canvas.mapTo(window, QPoint(0, 0))
    ratio = canvas.devicePixelRatioF()
    pixmap = screen.grabWindow(window.winId(), top_left.x(), top_left.y(), canvas.width(), canvas.height())
    return pixmap.toImage().convertToFormat(QImage.Format.Format_RGB888), ratio
```

**Proof that a local run is clean.** The close-out of chunk 4: a first traced run disturbed by Dwayne at the mouse with the Claude window in front of the test window failed 4 tests (the three `test_sketch_window_fits_screen.py` tests read 0.00 of the status bar's grey off the screen, and the real-cursor test named the pointer moved 3 px), and the untouched rerun was 1217 passed, no trace (`docs/status/phase-2-chunk-4.md`, "Actions runs of chunk 4", close-out). Every traced run since session 4d has passed with no trace written, the KB build's local runs of 2026-10-23 among them (the build's Actions runs are tabled in [09-testing-and-verification.md](09-testing-and-verification.md) section 11).

**Pitfalls.** A full local run needs the PC untouched: no mouse, no window over the test window (the memory note "full local run needs the PC untouched"). A grab compared for a *change* is polled for up to a second (the chunk 3 padlock lesson, `cadd13f`); a grab compared for a *position* must come after a `settle` that follows the last resize. Never call one of the three tests a flake. Session 4c's throwaway tools stay in the kit; `rep_canvas_grab.py` is copied into `tests/ui/sketch/` to run and deleted after.

---

## B9. Real-pointer tests: the helper that says what took the pointer

**Problem.** `tests/ui/test_e2e_window.py:111` moves the real OS pointer with `QCursor.setPos` by design (Phase 1 chunk 2: hover events must travel through the window system) and timed out silently twice (`waitUntil timed out in 3000 milliseconds` at line 113) while waiting for the canvas to see the pointer. Dwayne made it a real fault under the stop rule (2026-10-22).

**Why it is tricky.** The pointer and the foreground are shared with whoever sits at the PC and with every other window. A bare timeout says nothing about which of three causes it was, and the test passed 15 of 15 undisturbed.

**What was tried.** Session 4d proved the cause on demand with `tools/spikes/canvas_grab/interfere.py` (the pointer moved every 20 ms, or a topmost window brought to the front mid-wait: each gave the same bare timeout), then built the helper from session 4c's draft (`f186e2f`). Its own test caused red run 192 (the cover window was not yet on top when the hover started; `b739377` waits for `WindowFromPoint` to report it) and was moved out of the suite on Dwayne's review (`5d68b97`): it broke the approved rule that no new test moves the real pointer.

**Proven solution.** `tests/ui/real_pointer.py:47-70`:

```python
def top_window_at(widget, point: QPoint) -> int:
    """The top-level window the OS has under ``point`` (global), as an HWND number (0 for none)."""
    ratio = widget.screen().devicePixelRatio()
    under = _root(user32().WindowFromPoint(wintypes.POINT(round(point.x() * ratio), round(point.y() * ratio))))
    return int(under) if under else 0


def why_not_seen(canvas, target: QPoint, moved_to: QPoint | None, what: str = "") -> str:
    """The plain-English reason the canvas did not see the pointer at ``target`` (global)."""
    window = canvas.window()
    own = int(window.winId())
    where = (target.x(), target.y())
    if moved_to is not None:
        return f"The pointer was moved outside the test: the test put it on the canvas at {where} and found it at {(moved_to.x(), moved_to.y())}"
    foreground = _root(user32().GetForegroundWindow())
    if foreground and int(foreground) != own:
        return f"Another window took the foreground during the wait: '{_title(foreground)}'"
    under = top_window_at(window, target)
    if under and under != own:
        return f"Another window lies over the canvas at {where}: '{_title(under)}'"
    if what:
        return f"The canvas saw the real pointer at {where} but never showed {what}, though nothing else took the pointer or the window"
    return f"The canvas did not see the real pointer at {where}, though the pointer is there and the window is in front"
```

`hover_with_real_cursor` (`real_pointer.py:72`) moves the pointer, waits for the canvas to see it and then for the test's condition, and fails with one of those sentences; `check_still_seen` (`:103`) does the same for a later check that still needs the pointer (the status bar's hovered ID, which the proof found failing with a bare `'' == 'F:Box1:top'`).

**Proof.** The on-demand proof `tools/spikes/canvas_grab/real_pointer_proof.py:65` (three cases: the pointer kept moving, the foreground taken, a window lying over; run with `.venv\Scripts\python.exe -m pytest -p tests.conftest -p tests.ui.conftest tools/spikes/canvas_grab/real_pointer_proof.py`, nobody at the mouse: 3 passed in session 4e); seen failing with the wait stubbed back to the bare `waitUntil`. Under the same interference the end-to-end test now fails with the sentence.

**Pitfalls.** No new test moves the real pointer (the approved rule; every other UI test is `qtbot`/`QTest` input on the real window). The window system can put a new window on top a little after it is shown (run 192). The disturbed close-out run of chunk 4 (B8) is what the sentence looks like in practice: "the pointer moved 3 px during the test".

---

## B10. pyautogui hands-on checks and the limits of Windows OCR

**Problem.** The hands-on scripts drive the real app with OS-level input and judge from pixels and Windows' OCR, and several things did not behave as their documentation suggests: pyautogui's zero-interval double-click is not seen as a double-click by Windows; `pyautogui.scroll(n)` passes `n` straight to `mouse_event` as the wheel delta, so the first runs never zoomed; OCR of a three-letter label ("Fit") is unreliable at one scale and cannot read a 12 px dimension label of one or two digits at all; digits in the selection label come back as I, l and O; a run with Caps Lock on typed WIDTH and 2 IN; the OCR word API needs `winrt-Windows.Foundation.Collections`; the probe reported "no origin planes" as an empty dict, so a wait returned at once; the report folder was resolved one level too high after the package split.

**Why it is tricky.** The script must never read the app's own data for a verdict (verdicts are pixels and OCR only; the probe gives positions), so every reading goes through the screen, with everything the screen adds: timing, scale, fonts and whatever lies under the pointer.

**What was tried.** Three runs to settle `p2c1` (`c352064`; `docs/status/phase-2-chunk-1.md`, "Chunk 1", "Automated hands-on check"), four for `p2c3`, three for the session 4e `p2c4` and the fix 8 rerun (`b5776d3`: a before-pause shot taken before the app had caught up was a false pass).

**Proven solution.** `tools/handson/driver.py:89-99` and `:406-412`:

```python
def ocr_best(image: Image.Image, expected: str, scales=(2, 3, 4), threshold: float = 0.7) -> str:
    """OCR at several scales; the first reading that matches ``expected``
    wins, else the longest reading (short words such as 'Fit' read at one
    scale and not another)."""
    readings = []
    for scale in scales:
        text = ocr(image, scale)
        if text_matches(text, expected, threshold):
            return text
        readings.append(text)
    return max(readings, key=len) if readings else ""
```

```python
    def wheel(self, notches: int, at=None) -> None:
        """Turn the wheel by whole notches. pyautogui's Windows backend hands
        its argument to mouse_event as the raw delta, so one notch is 120."""
        if at is not None:
            pyautogui.moveTo(*at, duration=0.2)
        pyautogui.scroll(notches * 120)
        time.sleep(0.3)
```

A double-click is `pyautogui.click(clicks=2, interval=0.12)` (`tools/handson/p2c1.py:337`, the same in `p2c3.py`); `p2c3.py:295` (`caps_lock_on`) switches Caps Lock off at the start and says so in the report. A 12 px label the OCR cannot read gets a glyph-pixel check and a NEEDS-HUMAN row with the screenshot (`SketchRun.reads`, `p2c3`). A shot that must show the app caught up waits for the probe's value first, then settles 0.1 s, and samples clear of every open value box, its caption and its padlock (`p2c4.py` step 4, fix 8). Verdicts from pixels only; `JJCAD_HANDSON_RECTS` gives the script the widgets' rectangles for click points and crops ([05-scripts-and-tools.md](05-scripts-and-tools.md) sections 2.1 and 2.2).

**Proof.** The reports on this PC (local, not in git), by path and run date: `handson_out/p2c1/REPORT.md` 2026-10-17 (10 PASS, 0 FAIL, 8 NEEDS-HUMAN), `handson_out/p2c2/REPORT.md` 2026-10-18, `handson_out/p2c3/REPORT.md` 2026-10-18, `handson_out/p2c4/REPORT.md` 2026-10-22 (17 PASS, 0 FAIL, 22 NEEDS-HUMAN); the totals `STATUS.md` records where a local file differs ([09-testing-and-verification.md](09-testing-and-verification.md) section 9.1). The step 4 rerun of fix 8: PASS, and FAIL with the dwell defect stubbed back.

**Pitfalls.** A right click lands on whatever is under the pointer, so the script zooms out until the corner it right-clicks is empty canvas. A badge or a line end under a label is picked before the text, so a double-click aimed at a label may select that instead (`p2c3` step 10 tries the next plain label). The `handson` extra in `pyproject.toml` does not declare `numpy` or `Pillow` ([05-scripts-and-tools.md](05-scripts-and-tools.md) section 2.2). pyautogui's fail-safe stays on: the mouse in the top-left corner aborts.

---

## B11. Fail-first stubs: the stub runner, and what killed its restore

**Problem.** The chunk 2 undo test checked an attribute that did not exist and passed for a week without testing anything. Later, a stub run piped into PowerShell's `Select-Object -First 4` stopped the pipeline and killed the stub runner before its `finally` restored the files, so three stubs stayed in the tree and the next runs failed.

**Why it is tricky.** A test that passes proves nothing until it has been seen failing for the right reason, and the stubs that make it fail are edits to the repository that must be undone exactly. PowerShell's `Select-Object -First` ends the upstream process early by design.

**Proven solution.** The working rule (`CLAUDE.md`): a new test counts only once it has been seen failing, with the fix reverted or the feature stubbed out, and the commit message says so. The routine that holds: a stub script written in the scratchpad (never in the repository) applies each stub, runs the test, and restores the file byte for byte in `finally`; every stub carries the word `STUB` in its text; the run's output is captured whole (`Out-String`) and filtered afterwards, never piped into `Select-Object -First`; `git grep -n STUB -- jjcad tests` is checked after every stub run and `git diff --stat` before the commit. A behaviour that must be stubbed in the *test's* process without touching the repository (a 1 ms dwell, a slow move, a fast clock) is a runtime pytest plugin loaded with `-p` from the scratchpad (session 4d; `tools/spikes/canvas_grab/` holds the committed examples). A commit made locally while a run was still going is taken back out of the history and put back after the red-run fix, unchanged but for `docs/status/phase-2-chunk-4.md`'s run lines (session 4d, runs 183 and 185).

**Proof.** The commit messages name the failing assertion: `07482a0` ("failed at `assert text.endswith(end marker + tail)`"), `398d1e3` ("`AttributeError: module 'kb_gen' has no attribute 'line_references'`"), `5f6af97` (six stubs applied and restored by a script, `git grep STUB` empty after; `docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4g)", fix 6). The memory note "Select-Object -First kills the stub restore" and `docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4d)", Fix D, record the pipeline fault.

**Pitfalls.** A check can be vacuous without a stub showing it (item 15 found two first drafts that way and changed them). A stub whose effect no test reaches proves nothing; the stub must fail the test at the assertion the fix is for. Restoring "by hand" is how a stub survives; the script's `finally` is the restore.

---

## B12. PowerShell quoting, UTF-8, CRLF and commit messages through files

**Problem.** Windows PowerShell 5.1 splits a `git commit -m "..."` message at its double quotes; `Get-Content`/`Set-Content` read a UTF-8 file as ANSI and write a BOM (a `°` in a test became `Â°`, and `d81912c`'s spike script carried a BOM until `70ad420`); long bash heredocs holding triple-quoted Python failed to parse several times; the paint spike printed nothing through a shell pipe and did not end within three minutes; `&&` is not an operator in 5.1.

**Why it is tricky.** Three shells with three quoting rules meet in one session (PowerShell for the terminal, Git Bash for the tools, Python for the scripts), and the symptoms (a mangled commit message, a changed byte in a test file) show up far from their cause.

**Proven solution.** The rules that hold, each from a session that paid for it: a commit message is written to a file and committed with `git commit -F <file>` (the pass 1 to 4 commits, `git log`); repository files are edited with the Edit tool or a Python script, never `Get-Content`/`Set-Content` (`docs/status/phase-2-chunk-4.md`, "Chunk 4 known issues (session 1)"); a long script is written with the Write tool to the scratchpad and run with the venv's Python by absolute path, never pasted into a bash heredoc (the chunk 2 first-session lessons, `docs/status/phase-2-chunk-2.md`, "Chunk 2 build state"); a spike that prints its progress runs with `python -u` (the spike docstrings say so); the KB generator writes LF and its staleness check reads files with universal newlines, so a CRLF working copy still checks fresh and git's "LF will be replaced by CRLF" warnings are harmless (`read_text`, `tools/kb_gen.py:851`, opens the file with universal newlines; found in pass 1).

**Proof.** The commits of this branch and `STATUS.md` as cited; `tests/unit/test_kb_gen.py:62` (`test_rendering_twice_gives_the_same_text`).

**Pitfalls.** `Select-Object -First` on a running command (B11). An edit that races a commit: `db23ada`'s message reads "the full suite FULL_COUNT" because an edit of the message file failed while the commit ran beside it, and the pushed message was not rewritten (no force push). `Set-Content` without `-Encoding utf8` writes the system code page. The memory notes "PowerShell text edits mangle UTF-8", "Commit messages through a file" and "Bash heredocs break; write patch files" are this entry.

---

## B13. The KB generator dropped the text after an empty block

**Problem.** The first rewrite of `docs/kb/08-fusion-parity.md` lost its last section: everything after a generated block that had been drafted empty was gone.

**Why it is tricky.** `rewrite_text` sliced each block out with `str.partition` on the start marker plus a newline and on a newline plus the end marker. A block drafted empty (its end marker straight under its start marker, the way a new page is laid out) has no newline between the two markers, so the second partition found nothing and dropped the rest of the file.

**What was tried.** `9431b9a` (the generator) then `07482a0` (the fix, with the test seen failing first at `assert text.endswith(end marker + tail)`).

**Proven solution.** Blocks are located by the marker regex's positions and only the bodies are replaced, `tools/kb_gen.py:794-816` (`block_spans`) and `:824-840`:

```python
def rewrite_text(text: str, ctx: Context) -> tuple[str, list[str]]:
    """The text with every block regenerated, and the names of the blocks that
    changed. Only the bodies between the markers are replaced; the text
    before, between and after the blocks is copied through untouched."""
    changed: list[str] = []
    out: list[str] = []
    position = 0
    for name, body_start, body_end in block_spans(text):
        old = text[body_start:body_end]
        new = render(name, ctx) + "\n"
        if new != old:
            changed.append(name)
        out.append(text[position:body_start])
        out.append(new)
        position = body_end
    out.append(text[position:])
    return "".join(out), changed
```

`block_spans` refuses markers that do not pair up ("is never closed", "ends without starting").

**Proof.** `tests/unit/test_kb_gen.py:90` (`test_empty_block_keeps_the_text_after_it`); run 213 (39951431368) green. ([05-scripts-and-tools.md](05-scripts-and-tools.md) section 6 describes the generator.)

**Pitfalls.** A new page places its blocks as an empty pair of markers and runs the generator; a block name must be in `BLOCKS` or the run is refused. `python tools/kb_gen.py --check` after a rewrite, and a second run must change nothing.

---

## B14. A dataclass in a module loaded from its file

**Problem.** The first `--refs` commit broke every KB test at import: `'NoneType' object has no attribute '__dict__'`.

**Why it is tricky.** `tests/unit/test_kb_gen.py` loads `tools/kb_gen.py` from its file with `importlib.util.spec_from_file_location` and never registers the module in `sys.modules`. The module uses `from __future__ import annotations`, so a dataclass's field annotations are strings, and `dataclasses` resolves them through `sys.modules[cls.__module__].__dict__`, which is `None` for a module loaded that way.

**Proven solution.** The record is a `NamedTuple`, `tools/kb_gen.py:876-885`:

```python
class LineReference(NamedTuple):
    """One ``path:line`` or ``path:first-last`` citation in the hand-written text
    (a NamedTuple, not a dataclass: the test loads this module from its file
    without a ``sys.modules`` entry, which a dataclass's string annotations need)."""

    kb_line: int
    path: str  # as written: a repo path, or a bare file name
    first: int
    last: int
    kb_file: str = ""
```

The loader, `tests/unit/test_kb_gen.py:24-29`:

```python
def kb_gen():
    spec = importlib.util.spec_from_file_location("kb_gen", REPO / "tools" / "kb_gen.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module
```

**Proof.** `398d1e3` (its message: the first try failed every test at import; with the NamedTuple 10 passed); `tests/unit/test_kb_gen.py:172` and `:201`; run 218 (40014983503) green, 1227 passed.

**Pitfalls.** Any dataclass added to `tools/kb_gen.py` breaks every KB test the same way. The alternative is to register the module in `sys.modules` before `exec_module`; the NamedTuple was chosen so the loader stays as it is.

---

## B15. Status-bar messages clipped at 1366 px; a label whose minimum width is its text

**Problem.** Dwayne's chunk 3 finding 4: the long sketch messages ended "...Delete or change one" at 1366 px and the over-constraint warning went unnoticed three times. Session 4b's `p2c4` step 14: the command line's unknown-alias message widened the window to 1406 px and pushed the field out of the strip.

**Why it is tricky.** `QStatusBar` clips its message label at the first permanent widget, and before the bar is on screen its width is not real (the first build cut the layout fallback message to "Saved..." during construction). A plain `QLabel`'s minimum width is its whole text, 1445 px for that message, so the window grew to 1511 px.

**What was tried.** `a278f5f` (the `StatusBar`) and `19f44c2` (run 123: the test expected the first sentence to fit, which holds at 1366 px and not on the runner); Fix B root 2 (`89dd01e`, built in session 4c, held back as a patch while the canvas-grab fault was investigated, applied in 4d).

**Proven solution.** `jjcad/ui/main_window.py:127-131`:

```python
    def showMessage(self, text: str, timeout: int = 0) -> None:  # noqa: N802 - Qt override
        self._full, self._timeout = text, timeout
        shown = self.shortened(text) if text and self.isVisible() else text  # before the bar is on screen its width is not real
        self.setToolTip(text if shown != text else "")
        super().showMessage(shown, timeout)
```

The shortening rule, shared with the command line's prompt, `jjcad/ui/elided_label.py:22-36` (`shorten`: whole, else the first sentence, else cut at a word with an ellipsis, never mid-word); `ElidedLabel` keeps its whole text, draws it shortened to its width with the whole text as its tooltip, and asks for an ellipsis's width as its minimum; the strip's field keeps a 240 px minimum (`FIELD_MIN_WIDTH`). The message is shortened again on resize (`resizeEvent`, `main_window.py:133`).

**Proof.** `tests/ui/test_status_bar.py:23` (`test_status_bar_labels_fit_without_overlap_at_1366_by_768`: the first sentence when it fits, a word cut with the ellipsis when it does not, and a third message whose first sentence is itself too long); `tests/ui/sketch/test_sketch_window_fits_screen.py:128` (a 30-letter unknown alias: the prompt shortened, the whole message in the tooltip, the window on screen; seen failing with a plain `QLabel`, frame (8, 8, 1813, 704)). Runs 124 and 187 green.

**Pitfalls.** The sketch UI tests read the *full* text through `full_status` (`tests/ui/sketch/conftest.py:260`), not the bar's shown text. Any new label that can carry a long message in a dock or a strip needs the elided form, or it grows the window. A message's first sentence may itself not fit on the runner's narrower window (run 123).

---

## B16. Qt dock sizing: a dialog's room, a minimized dock, the dock body

**Problem.** Four dock-sizing problems in chunk 4. The Text dialog opened in the right column's Command panel, which kept 146 px under an expanded Sketch Palette, so only its String row showed and OK had to be scrolled to (`p2c4` step 12). The side docks' minimums added up past the screen with the command line and Parameters shown (706 px of the 689 available), so the window grew to 737 px tall. Hiding a minimized dock's body made Qt size the dock to its title's own width (110 px in a 280 px column), moving the canvas. And a resizable scroll area sized the Parameters region by its height-for-width layout (284 px in a 219 px dock), so the lower rows went under the scroll.

**Why it is tricky.** Qt shares a single dock's resize its own way: asking for one dock's height alone left the palette 158 px (and 182 or 209 px of its 273 on expanding). A dock's widest comes from its content. A height-for-width layout (a word-wrapped label) tells a scroll area its *wanted* height, not its minimum.

**What was tried.** Fix B roots 1 to 3 (`ff31540`, `89dd01e`, `444f6e3`), session 4e step 0(c) (`985d1e4`), session 4f fix 1 (`0919853`, backlog P19) and fix 5 (`f4f640d`), each measured first with a throwaway probe at both screen sizes (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4d)", "(session 4e)", "(session 4f)").

**Proven solution.** Ask every dock of the column in one `resizeDocks` call, `jjcad/ui/main_window.py:674-684`:

```python
    def _give_dialog_room(self, region_id: str) -> None:
        dock, widget = self.docks[region_id], self.regions[region_id]
        if dock.isFloating() or self.dockWidgetArea(dock) not in (Qt.DockWidgetArea.LeftDockWidgetArea, Qt.DockWidgetArea.RightDockWidgetArea):
            return
        dock.widget().updateGeometry()  # the body's least height follows the dialog's buttons
        QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
        # Qt shares out a single dock's resize its own way (the palette kept half); asking the others
        # for their least height gives this one all the column can spare, up to the dialog's whole height
        others = [d for d in self._column_heights(dock) if d is not dock]
        wanted = widget.sizeHint().height() + DOCK_TITLE_HEIGHT
        self.resizeDocks([dock, *others], [wanted, *(d.minimumSizeHint().height() for d in others)], Qt.Orientation.Vertical)
```

The column is given back as it was when the dialog closes (`_dialog_closed`, `main_window.py:686-701`). A minimized dock's body is squeezed to no height, not hidden, `main_window.py:802-809`:

```python
        # The body is squeezed to no height, not hidden: a hidden body leaves the dock only as wide as
        # its title's text (Qt takes a dock's widest from its content) and the column narrows
        body = dock.widget()
        if minimized:
            self._minimized.add(region_id)
            self._open_heights[region_id] = self._column_heights(dock)
            body.setMaximumHeight(0)
            dock.setMaximumHeight(DOCK_TITLE_HEIGHT)
```

Every side dock's region sits in a `DockBody`, a frameless vertical scroll area whose least height is 40 px (`DOCK_BODY_MIN_HEIGHT`), so a column's minimum is never the sum of its panels' minimums (`main_window.py:234-270`); its holder layout reports no height-for-width (`_NoHeightForWidthLayout`, `:223-231`), so a region is sized by its own minimum as it was straight in its dock. The Command panel declares `dock_keeps_minimum`, so its header and a dialog's OK and Cancel (the `button_row`, under the scrolling part) never scroll away. `set_dock_visible` is a no-op when the dock is already in that state (the palette asked on every mode event and squeezed the other right docks each time; chunk 3).

**Proof.** `tests/ui/sketch/test_sketch_window_fits_screen.py:78` (OK and Cancel whole in view, the column back within 2 px after Cancel; five stubs), `:156` (the side docks never add up past the screen); `tests/ui/sketch/test_sketch_chunk2_palette.py:85` (the palette minimizes to its title bar across the whole column and comes back by a click, Reset layout or the View menu; ten stubs), `:208` (minimized across a restart). Hands-on: `p2c4` step 12 after fix 1 (local report, 2026-10-22); Dwayne's check of 2026-10-23, steps 1 and 5.

**Pitfalls.** Send the posted `LayoutRequest` events before `resizeDocks`, or Qt resizes against stale hints. The layout file gained `minimized_docks` as an optional list (its own `schema_version` stays 1; a file without it has none). Fusion's command dialogs float over the canvas; docked here, the palette gives way while a dialog is open, which is P19 built, not a departure. The window is fitted to the screen only when shown and on Reset layout, so a dock must never ask for more than the column has.

---

## B17. Qt test input quirks: double-clicks, combo boxes, menus, dock drags

**Problem.** Several Qt behaviours make a straightforward test do something else: the first click of a double-click places a point (Qt sends press and release, then `MouseButtonDblClick`); `QTest.mouseDClick` on an item view only reports a double-click after a preceding click on the row; a QTest click on a `QComboBox` opens and closes its list at once on Windows, and a click on a row of the open list is swallowed; a menu runs a nested event loop, so a test cannot click its entry in line; dock separator drags sent to the widget under the pointer go to the canvas once the pointer is over it; window-wide shortcuts reach only the active window.

**Proven solution.** The patterns in the suite. A combo box is opened with a real press and driven with the arrow keys and Return, `tests/ui/sketch/test_sketch_chunk4_shapes.py:103-119`:

```python
def choose_feature_type(qtbot, window, label: str) -> None:
    """Open the palette's Feature Options list with a real press on the selector, move to ``label`` with the
    arrow keys and press Enter (a QTest click on the open list's row is swallowed by the popup on Windows)."""
    combo = window.region("sketch_palette").feature_types
    assert combo.isVisible()
    window.region("sketch_palette").scroll.ensureWidgetVisible(combo)  # the user scrolls the palette to it
    QTest.qWait(50)
    qtbot.mousePress(combo, Qt.MouseButton.LeftButton)  # the press opens the list (a click's release would close it again)
    view = combo.view()
    qtbot.waitUntil(lambda: view.isVisible(), timeout=3000)
    QTest.qWait(250)
    target = next(i for i in range(combo.count()) if combo.itemText(i) == label)
    for _ in range(abs(target - combo.currentIndex())):
        QTest.keyClick(view, Qt.Key.Key_Down if target > combo.currentIndex() else Qt.Key.Key_Up)
    QTest.keyClick(view, Qt.Key.Key_Return)
    qtbot.waitUntil(lambda: not view.isVisible(), timeout=3000)
```

A Browser row is clicked before it is double-clicked (`tests/ui/sketch/test_sketch_chunk1.py:511`); a menu entry is clicked from a `QTimer.singleShot` scheduled before the menu opens (`tests/ui/test_save.py:37-42`); dock separator drags deliver press, move and release to the main window, which owns the separator, and dock title drags are press, move and release on the title bar (`tests/ui/test_e2e_window.py`); the shared UI fixture activates the window (`tests/ui/conftest.py:89`, `activate`), because Qt delivers window shortcuts only to the active window; the status bar keeps a 4 s message, so a test reads it right after the action it belongs to; a palette widget below the dock's visible part is scrolled to first (the test window is 673 px tall).

**Proof.** The tests named above; `docs/status/phase-2-chunk-1.md`, "Chunk 1 decisions" ("Double-click in Qt"), `docs/status/phase-2-chunk-2.md`, "Chunk 2 build state" (the first-session lessons), `docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 2b)" (item 8, "Test input"), `docs/status/phase-1.md`, "Decisions made in Phase 1 so far" (the dock separator drags, `before_close_func=discard_changes`).

**Pitfalls.** pytest-qt closes test windows at teardown, which would block on the unsaved-changes prompt: fixtures pass `before_close_func=discard_changes` and subprocess helpers mark the document clean before closing. The `test_probe.py` test fails in a hand-picked subset right after `test_launch.py` (the toolbar snapshot comes back empty) and passes alone and in the full run; not chased (chunk 3 known issues). `Session.unsubscribe` compared by identity and a bound method is a new object on each access, so regions never unsubscribed (fixed in Phase 1 chunk 2 with a test; it compares by equality now).

---

## B18. The dwell timer re-ran a stale event

**Problem.** Center Point Arc's sweep jumped from 270 to 359.5 degrees after the cursor rested 600 ms; Line's press-drag tangent arc went back to the chain's end when the button was held still and the release placed a straight line; and run 181's 400-entity Line-move test counted one move too many on the slow runner.

**Why it is tricky.** The dwell is a 400 ms single-shot timer (`DWELL_MS`, `jjcad/plugins/sketch/tools.py:76`): a point or a curve under the cursor that long joins the tool's inference set, and the last move is re-run so the new hints show at once. `resnap` re-ran `last_event`, which only `find_snap` set, so it was the last *snapped* event, not the last move; in a stage whose moves never snap (the sweep, the press-drag arc) the dwell started on the previous stage's candidate and fired up to 400 ms later on that stale event.

**What was tried.** Run 181 (`710c049`) was fixed on the test side first (`799c2db`: the wrapper records only the move each `move_to` sent); session 4d found the app defect on the way and reported it; Dwayne decided; session 4e step 0(b) (`ef0bbd1`) fixed the root, measured first with a throwaway probe (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4e)").

**Proven solution.** `tools.py:463-465`, `:262-269` and `:197-205`:

```python
    def move(self, event) -> bool:
        self.track(event)
        self.last_event = event  # every tool's move calls this: what the dwell re-runs (``resnap``)
```

```python
    def resnap(self) -> None:
        """The inference set grew: run the last move again so its hints show at
        once. The last move, recorded by ``move``, not the last snapped event:
        a stage whose moves never snap (Center Point Arc's sweep, Line's
        press-drag arc) would otherwise re-run the previous stage's event and
        move the preview back to where the cursor was then (session 4e)."""
        if self.last_event is not None and self.editor.tool is self:
            self.move(self.last_event)
```

```python
        pointer_move = self.last_event
        try:
            self.move(InteractionEvent(pos, pos, Qt.MouseButton.NoButton, ctrl, exact))
            click = InteractionEvent(pos, pos, Qt.MouseButton.LeftButton, ctrl, exact)
            self.press(click)
            self.release(click)
        finally:
            self.typing_point = None
            self.last_event = pointer_move  # the dwell re-runs the pointer's last move, never the typed point's
```

**Proof.** `tests/ui/sketch/test_sketch_chunk4_arcs.py:158` (`test_center_point_arc_preview_holds_its_sweep_through_a_pause_after_an_endpoint_snap`), `tests/ui/sketch/test_sketch_chunk4_inference.py:288` (the press-drag arc held still past the dwell) and `:512` (the 400-entity move, also with `DWELL_MS` set to 1 ms by a runtime plugin); seen failing with the old behaviour put back by a stub script. Hands-on: `p2c4` step 4 after fix 8 (local report, 2026-10-22: 208.93 degrees in the Angle box before and after the pause; FAIL with the defect stubbed back).

**Pitfalls.** A timer that re-runs an event must re-run the *current* state, never a saved one from another stage. A test that counts handler calls fails when a timer can add one (run 181: the 60-move pass took over 400 ms on the runner). A hands-on check of this defect must sweep *inside* the dwell's 400 ms (seven 30 degree steps with pyautogui's pause off), or the dwell fires during the walk and the later moves hide it.

---

## B19. OCCT viewer quirks: Ctrl+box toggled, a near-white highlight, menu ticks, the first-body fit

**Problem.** Four Phase 1 and chunk 4 findings from hands-on checks. Ctrl plus a crossing box toggled instead of adding (two overlapping boxes gave their symmetric difference). A selected face looked at square on rendered near white. The View menu showed no tick marks although `isChecked()` was right. And in a document with no body, every sketch commit re-fitted the view (the camera jumped from 7.7 to 0.5 px/mm after the first line).

**Why it is tricky.** Each is a library default doing what it says: OCCT's `AIS_SelectionScheme_Add` in `SelectRectangle` toggles owners that are already selected; OCCT's default highlight styles carry a material with a strong specular term, so a face whose normal faces the camera catches the headlight's peak; Qt's stylesheet renderer draws a menu entry's icon in the indicator column and then never draws the check mark; and the Phase 1 "fit on the first body" rule read as "fit while the scene has no body".

**Proven solution.** The union, `jjcad/ui/viewer/scene.py:887-895` (`select_rectangle` runs the rectangle with Replace and sets the selection to the previous IDs plus the new ones); the matte material, `scene.py:170-176`:

```python
def _matte_material() -> Graphic3d_MaterialAspect:
    """A material whose colour reads the same from every angle: the default
    material with the specular reflection switched off."""
    material = Graphic3d_MaterialAspect(Graphic3d_NameOfMaterial.Graphic3d_NameOfMaterial_DEFAULT)
    material.SetSpecularColor(Quantity_Color(0.0, 0.0, 0.0, Quantity_TOC_sRGB))
    material.SetReflectionModeOff(Graphic3d_TypeOfReflection.Graphic3d_TOR_SPECULAR)
    return material
```

The tick is the entry's icon, `jjcad/api/ui.py:29-39` (`set_check_mark`: the bundled check glyph when checked, no icon when not; a checkable menu entry must carry no other icon). The fit, `jjcad/ui/viewer/widget.py:236-238`:

```python
            first_body = was_empty and self.scene.body_count() > 0  # not every edit of a document with no body yet: a sketch commit there keeps the view
            if new_document or first_body:
                self.scene.fit(self._reserve_px())  # a different document, or the first body: frame it
```

**Proof.** `tests/ui/test_box_selection.py:154` (`test_two_overlapping_ctrl_boxes_select_the_union`); `tests/ui/test_selection.py:122` (`test_selected_face_is_blue_from_every_angle`: (0, 97, 217) in the top view, (0, 64, 143) in the isometric); `tests/ui/test_menu_ticks.py:88` (drawn pixels counted in the indicator column of a screen grab of the open menu); `tests/ui/sketch/test_sketch_new_document_view.py:28` and `:51` (the origin's canvas position and the pixels per millimetre unchanged after each click; the first body still framed). Hands-on: Phase 1 chunk 5 steps 9 and 10 (`handson_out/chunk5/REPORT.md`, 2026-10-17, local), Dwayne's chunk 4 re-check (`docs/status/phase-1.md`, Phase 1 chunk 4, "Tick mark fix"), `p2c4` step 0.

**Pitfalls.** Look At uses `Graphic3d_Camera.SetEyeAndCenter`: `SetCenter` alone keeps the eye and turns the camera off the normal (direction off by 0.03, caught by the test). OCCT's rectangle selection selects through hidden geometry and tests triangles, segments and points, not bounding boxes (`docs/status/phase-1.md`, Phase 1 chunk 5, "What OCCT's rectangle selection does"). `Session.save` once sent the `"document"` event and made the viewer refit on every save; it sends only `"dirty"` now.
