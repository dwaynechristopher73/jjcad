# Tricky code, proven solutions. Part B: the UI, the tests and the tooling

**Who this is for:** a Claude Code session about to change the window, the canvas, a tool's keyboard handling, a test fixture, the hands-on scripts or the KB generator; Dwayne when a run goes red or a hands-on step misbehaves.
**Read this when:** before writing code in `jjcad/ui`, `jjcad/plugins/sketch` (the Qt side), `tests/ui`, `tools/handson` or `tools/kb_gen.py`, and before diagnosing a red Actions run or a failing screen-grab test.

Back to [INDEX.md](INDEX.md). The index page of this library is [07-tricky-code-solutions.md](07-tricky-code-solutions.md); the solver and geometry problems are in [07-tricky-code-solutions-a.md](07-tricky-code-solutions-a.md); entries B35 onward (chunk 6b) are in [07-tricky-code-solutions-c.md](07-tricky-code-solutions-c.md). Related: [09-testing-and-verification.md](09-testing-and-verification.md) (sections 6, 7 and 9), [05-scripts-and-tools.md](05-scripts-and-tools.md) (sections 2.2 and 4), [01-architecture.md](01-architecture.md) sections 11 and 12, [10-glossary.md](10-glossary.md).

How this page is made: hand-written from `git log --stat`, `STATUS.md` and its archives under `docs/status/` (the decisions, the known issues, every red or cancelled run), the spikes in `tools/spikes/`, the tests and the local hands-on reports, read at `phase-2-chunk-6b @ a6bc382` (2026-11-14). Every code line below is copied from the repository with its path and lines, or was written and run in a KB session with its output shown. Every entry is **BUILT** unless its heading says otherwise (B8 is an **OPEN** fault); the proof names the test (with its line), the Actions run or the report that shows it.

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
| B15 | Status-bar messages clipped at 1366 px; a label whose minimum width is its text | `jjcad/ui/main_window.py`, `jjcad/ui/elided_label.py`, `jjcad/core/session.py`, `jjcad/plugins/sketch/controller.py` |
| B16 | Qt dock sizing: a dialog's room, a minimized dock, the dock body | `jjcad/ui/main_window.py` |
| B17 | Qt test input quirks: double-clicks, combo boxes, menus, dock drags | `tests/ui/` |
| B18 | The dwell timer re-ran a stale event | `jjcad/plugins/sketch/tools.py` |
| B19 | OCCT viewer quirks: Ctrl+box toggled, a near-white highlight, menu ticks, the first-body fit | `jjcad/ui/viewer/scene.py`, `widget.py`, `jjcad/api/ui.py` |
| B20 | Grip clicks and the click slop: a press on a grip let go without a drag is a click | `jjcad/plugins/sketch/tools.py`, `move_tools.py`, `offset_tools.py`, `scale_tools.py` |
| B21 | `mm_per_pixel` reads whole pixels: the manipulator is 3 to 6 per cent off its nominal size | `jjcad/plugins/sketch/tools.py`, `tests/ui/sketch/test_sketch_chunk5_move.py` |
| B22 | The Scale grip's anchor: the point farthest from the scale point | `jjcad/plugins/sketch/scale_tools.py` |
| B23 | The Redraw fault on the runner's Mesa (**OPEN**), and the crash capture that found its own blockers | `.github/workflows/tests.yml`, `jjcad/kernel/step_worker.py` |
| B24 | The navigation test broken by P20 on the runner's canvas | `tests/ui/sketch/test_sketch_chunk1.py` |
| B25 | The KB's generated blocks go stale on any edit made after the last `kb_gen` run | `tools/kb_gen.py`, the working rules |
| B26 | A small circle drawn as a diamond beside a long line: each curved shape meshed alone, the lines not (run 346) | `jjcad/ui/viewer/scene.py`, `tests/ui/sketch/test_sketch_timing.py` |
| B27 | An unpinned test tool turned a docs-only commit red: pytest 9.2 and `pytest.approx` over nested data (run 329) | `pyproject.toml`, `tests/unit/sketch/test_curve_types.py` |
| B28 | The golden capture: the canvas host rendered into a 64-bit image, not `canvas.grab()` (spike T2a) | `tests/ui/golden.py` |
| B29 | Qt under UI Automation: a widget's AutomationId is its objectName chain, read through comtypes, never pywinauto's input (spike T3a) | `tools/handson/uia.py` |
| B30 | The push hook on Windows: exec form with no shell, the `Bash\|PowerShell` matcher, fail-closed for a push only | `.claude/settings.json`, `tools/hooks/push_gate.py` |
| B31 | Test selection for `gate.py quick`: the file-to-test map kept, pytest-testmon dropped (its tracing turned a timing test red) | `tools/gate.py`, `tools/gate_map.py` |
| B32 | A value box's caption swallowed the click below the cursor (p2c6's notch lost twice) | `jjcad/ui/value_box.py`, `jjcad/plugins/sketch/tool_boxes.py` |
| B33 | One wall-clock sample judged a timing test: runs 460, 464 and 485, and the faster of two timings (decision 168) | `tests/unit/sketch/test_snaps.py`, `test_solver_cases.py`, `test_pieces.py` |
| B34 | The runner is not this PC: no git identity (run 438) and a checkout `docs/streams.md` does not name (run 456) | `tests/unit/test_stream.py`, `tests/unit/test_session_brief.py`, `tools/stream.py` |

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

`Scene.attach_external` (`jjcad/ui/viewer/scene.py:343-351`) wraps Qt's current context in an `OpenGl_Context` and gives an `Aspect_NeutralWindow` to `V3d_View.SetWindow`; the driver options `buffersNoSwap`, `useSystemBuffer=False` and `sRGBDisable=True` (`scene.py:302-309`) because Qt owns the swap and its framebuffer is plain RGBA8 (with an sRGB texture format the background showed 5 instead of 40). Every dock has a `DockTitleBar` (`jjcad/ui/main_window.py:197`), which keeps floating docks frameless and routes drag and drop through Qt. The standing rule in `CLAUDE.md` follows from this: anything drawn over the 3D canvas is an ordinary Qt widget, never a native child window (the marking menu, the command search, the value boxes, the rubber band, the overlay).

**Proof.** `tests/ui/test_e2e_window.py:114` (dock drags by press, move and release on the title bars; the navigation bar's on-screen pixels compared with its own `grab()`); `tests/ui/test_launch.py:29` (zero Qt warnings at launch); the renderer-tolerant screenshot golden (`tests/ui/imagecompare.py`). Hands-on: Dwayne's third check, `docs/status/phase-1.md` as above.

**Pitfalls.** `render_frame` takes a new canvas size only at the next paint (`scene.py:385-389`): between a resize and that paint, `at()` in a test and the app's own mouse mapping use the old size (the canvas-grab fault, B8, starts here). `QOpenGLWidget` adds one composited blit per frame; the benchmark figures include it. Qt's `TOC_RGB` colours are treated as linear by OCCT and lightened; use `Quantity_TOC_sRGB`.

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

`SketchPainter.has_content` (`jjcad/plugins/sketch/painter.py:170`) is true while a tool has a preview, a grip or a manipulator to draw, or badges or dimensions are drawn. The sketch itself is one `AIS_Shape` per display style, updated with `SetShape` plus `Redisplay` on every change (the spike measured a new `AIS_Shape` per frame and `SetShape` at the same cost, 0.5 ms for 50 edges and 3.0 ms for 400 on top of the 16.6 ms frame).

**Proof.** `tests/ui/test_benchmark.py:78` (`test_benchmark_navigation_frame_rate`, 30 fps on a GPU); `tests/ui/sketch/test_sketch_timing.py:41` (`test_redisplaying_the_active_sketch_per_frame_stays_within_the_spike_limits`, build plus display of 400 edges in two tiers, 15 ms on a GPU and 60 ms on a software renderer, after runs 89 to 91) and `:94` (the dimension paint, 40 ms and 160 ms).

**Pitfalls.** Inside a sketch the overlay always has content (badges), so the rate halves there by design; dimension text adds no new frame cost beyond its paint. A regrid or a redisplay that happens *inside* a painted-frame handler shows one or two frames later: a test settles again before it grabs (B8). `QWidget` already has a `painters` attribute, so the list is `overlay_painters`. The dimension paint test's figure is twice the spike's because it paints through the full layout path; its limit keeps the same headroom rule. Since decision 77(b) a shape with a curved edge is meshed alone before it joins its style's compound, which the 400-edge figure includes (B26).

---

## B3. Text entry over the GL canvas: the text-entry guard

**Problem.** Every command's key is a window-wide `QAction` (Ctrl+S, S for the search, L for Line, Esc, Ctrl+Z), so typing an `s` into a field opened the command search, Esc cleared the selection and Ctrl+Z undid the document instead of the field's own typing.

**Why it is tricky.** Qt asks the focused widget first with a `ShortcutOverride` event; only when nothing accepts it does the window's shortcut fire. A `QLineEdit` does not accept it for keys that are bound as shortcuts, so the guard has to accept on the field's behalf, and only for the keys a field should keep.

**What was tried.** Phase 1 chunk 4 built the guard on the shortcut list's filter field, the app's only text field then (`2263498`; `docs/status/phase-1.md`, "Phase 1", chunk 4, "Text entry (addition D)"), with the note that Phase 2 must re-run the check on its own fields; chunk 3's value boxes and chunk 4's command line did.

**Proven solution.** `jjcad/ui/shortcuts.py:34-52` and `:83-98`:

```python
TEXT_ENTRY_TYPES = (QLineEdit, QTextEdit, QPlainTextEdit, QAbstractSpinBox)
TEXT_ENTRY_PROPERTY = "jjcad_text_entry"  # set to True on a custom widget that edits text
KEEPS_KEYBOARD_PROPERTY = "jjcad_keeps_keyboard"  # a field the app must not take the keyboard from (the command line)
# A field whose Ctrl+Z and Ctrl+Y undo and redo the document while it is empty, its own text once something is typed
# (the command line strip, decision 64; AutoCAD undoes from its command line, U74)
UNDO_WHEN_EMPTY_PROPERTY = "jjcad_undo_when_empty"
UNDO_KEYS = {
    (Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier),
    (Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier),
    (Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier),
}
# Keys a text field keeps for itself even when a command is bound to them.
GUARDED_KEYS = {
    (Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier),
    *UNDO_KEYS,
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
            if (key_event.key(), modifiers) in UNDO_KEYS and undoes_when_empty(watched) and not watched.text():
                event.ignore()  # not the field's: the window's Undo or Redo takes the key (decision 64)
                return True
            if typing or (key_event.key(), modifiers) in GUARDED_KEYS:
                event.accept()
                return True
        return False
```

The command line strip's field also carries `jjcad_undo_when_empty` (`UNDO_WHEN_EMPTY_PROPERTY`, decision 64 of 2026-10-27, Confirm row U74): while it is empty the guard ignores Ctrl+Z, Ctrl+Y and Ctrl+Shift+Z and filters the override out (`event.ignore()`, return True, so the field cannot accept it either), and the window's Undo and Redo take the keys; with text typed they stay the field's (`tests/ui/sketch/test_sketch_chunk5_keyboard.py`, three stubs). A custom editor sets the `jjcad_text_entry` property (`jjcad/ui/value_box.py:32`); the command line's field also carries `jjcad_keeps_keyboard` (`keeps_keyboard`, `shortcuts.py:66-69`), so the tools' value boxes leave the keyboard with it (B4). The Parameters table takes F2 the same way, by accepting that `ShortcutOverride` while it has a current cell and no editor open (F2 is the window's Pan key; `docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4)", item 14).

**Proof.** `tests/ui/test_shortcuts.py:208` (`test_text_field_keeps_typing_and_its_own_undo_redo_and_escape`); `tests/ui/sketch/test_sketch_chunk3_value_box.py:270` (tool letters typed into a box stay letters, no tool or search opens); `tests/ui/sketch/test_sketch_chunk4_command_line.py:192` (an `s` in the strip is an `s`, the canvas keeps the tool keys). Hands-on: Phase 1 chunk 5 step 8 (`handson_out/chunk5/REPORT.md`, 2026-10-17, local), `p2c4` step 14.

**Pitfalls.** Return is bound to a hidden `sketch.accept` command, so fields keep Return only through `GUARDED_KEYS`; a new key bound to a command that a field also needs must join that set. A custom widget that edits text and forgets the property loses its keys to the commands. The Parameters table once edited on *any* key press (`AnyKeyPressed`), so a tool letter typed with the table focused went into a cell; it now edits on double-click and F2 only.

---

## B4. Value boxes and keyboard focus

**Problem.** Four focus problems in one widget. After Enter or Esc in the dimension value box the keyboard stayed off the canvas, so with the Change Parameters table open the next D went into a table cell (found by `p2c3`). Tab moved the focus to the next widget instead of locking the value. The tools' boxes took the keyboard back on every sync, so a pointer move between two typed command-line points put the second into the Length box. And the box opened in the middle of the canvas when a dimension had just been placed, because the painter had not drawn its text yet.

**Why it is tricky.** Qt's own rules fight the sketch's: Tab is focus navigation, a closed widget hands the focus to whatever Qt picks next, and a field that opens takes the keyboard. The canvas is where the tool keys live, so every box has to give the keyboard back deliberately.

**Proven solution.** Tab reaches the box's own key handler, `jjcad/ui/value_box.py:163-164` and `:181-186`:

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

The keyboard goes back to the canvas when a box closes, `jjcad/plugins/sketch/dimension_box.py:133-145` (`close`: `view.setFocus()` when the box had the focus) and `jjcad/plugins/sketch/tool_boxes.py:233-241` (`hide`, the same for the tools' boxes); a tool box takes the keyboard only when the focus widget does not keep it, `tool_boxes.py:205-206`:

```python
        if not widget.hasFocus() and not keeps_keyboard(QApplication.focusWidget()):
            widget.take_focus()
```

The dimension box computes its layout on the spot instead of waiting for the painter's text (`docs/status/phase-2-chunk-3.md`, "Chunk 3 build state", session 3: the two app defects `p2c3` found).

**Proof.** `tests/ui/sketch/test_sketch_chunk3_value_box.py:360` (`test_the_keyboard_goes_back_to_the_canvas_when_the_box_closes_so_a_tool_key_still_works_with_the_parameters_table_open`), `:229` (Tab locks with the padlock, Shift+Tab goes back, Ctrl+Z undoes the typing only); `tests/ui/sketch/test_sketch_chunk4_command_line.py:120` (a pointer move between typed points leaves the keys with the strip). Hands-on: `p2c3` steps 1 and 10 (`handson_out/p2c3/REPORT.md`, 2026-10-18, local), `p2c4` step 14.

**Pitfalls.** The padlock shows a frame later than the Tab that locks it: the chunk 3 test that grabbed the screen straight after Tab failed 3 runs of 4 at 1024 x 728 (fixed in `cadd13f` by polling the grab for up to a second; B8). A box near the canvas edge is pulled inside the canvas host, so it may not cover the text (a known issue). Ctrl+Z inside a box is the field's own undo, kept from the document's Undo by the guard (B3).

---

## B5. Modal dialogs in tests: the answer hook and the watchdog

**Problem.** Run 117 (`48f8920`, the over-constraint dialog's first commit) hung 33 minutes on the runner until it was cancelled; run 118 (`1134838`, the first fix) failed because the dialog's own test cleared the hook *after* its over-constraining action.

**Why it is tricky.** A modal box blocks its test for ever with nobody to click it. Locally no test reached the dialog; on the runner's small canvas whole-pixel clicks over-constrain by surprise, and the offending step is still not known (`docs/status/phase-2-chunk-3.md`, "Dwayne's hands-on check of chunk 3", finding 1 and the runs 117 and 118).

**What was tried.** `48f8920` (the dialog), `1134838` (the hook, cleared too late in the dialog's test), `e1d8750` (the clear moved above the over-constraining action; its message does not say so), then chunk 4 item 6 (`ce03892`): the watchdog, the `real_dialog` marker and the Actions timeout.

**Proven solution.** The hook, `jjcad/plugins/sketch/controller.py:63` (`DIALOG_ANSWER: Any = None`) and `:484-492`:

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

The fixture sets it for every sketch UI test and clears it *before the body* for a test marked `real_dialog`, `tests/ui/sketch/conftest.py:69-88`:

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

The watchdog, `tests/ui/watchdog.py:46-65`, polls `QApplication.activeModalWidget()` every 250 ms and closes a modal box still open 10 s after it was first seen (`JJCAD_MODAL_TIMEOUT`); the autouse fixture `modal_watchdog` (`tests/ui/conftest.py:34-45`) fails the test with the box's title and text. The Actions UI test step has `timeout-minutes: 50` (`.github/workflows/tests.yml:170`; it was 30 until run 774 was cut off at it, the suite having outgrown it, M4), the headless one 15 (`.github/workflows/tests.yml:58`).

**Proof.** `tests/ui/sketch/test_dialog_hook.py:15` and `:23` (the hook set for an unmarked test, cleared before a marked one's body); `tests/ui/test_modal_watchdog.py:37`, `:51`, `:62` (a child pytest at a 1 s timeout fails in seconds naming the box); `tests/ui/sketch/test_sketch_chunk3_dimension_tool.py:289` (the real dialog clicked). Runs 121 onwards green (`docs/status/phase-2-chunk-3.md`, "Actions runs of the fix session").

**Pitfalls.** Clear the hook before the action, never after it. Any new modal box needs the same two things: a hook the fixture can answer, and the watchdog's cover. The unsaved-changes prompt and the file dialogs are handled their own way (each button clicked for real inside the modal box; the native file dialogs stubbed, since test input cannot drive them).

---

## B6. The 1024 x 728 runner screen: toolbar overflow, scrolled buttons, whole-pixel clicks

**Problem.** Four red runs with one cause: the runner's screen is smaller than Dwayne's 1366 x 768. Chunk 2's hand-off left Windows Actions red from `838ca53` to `3851c05` because the Sketch tab's row (Create plus eleven Constraints buttons plus Finish Sketch, about 1200 px) forced the window past the screen edge and Finish Sketch out of the grab. Run 152 (`e76eb21`) failed on `QImage::pixelColor: coordinate (1156,85) out of range`: item 10's three new buttons pushed the Horizontal/Vertical button out of the row's viewport. Run 146 (`6acd63e`): two test lines crossed at their midpoints, and on the smaller canvas the whole-pixel clicks put a midpoint nearer the cursor than the crossing, so the midpoint snap won. Runs on `4300bb3`, `80475cd` and `696e5ad`: a circle clicked at a nominal radius 10 came out 10.114 on the smaller canvas, outside a 0.1 tolerance.

**Why it is tricky.** Neither the local run nor Dwayne's display shows any of it, and a test that assumes a button is in view, or that a click lands where its millimetres say, passes everywhere but the runner.

**What was tried.** `3851c05` (the row scrolls), `0796c35` (`JJCAD_TEST_SCREEN`), `b37b07a` (the test geometry), `2f7b755` (compare with the circle actually drawn), `77f42fb` (scroll the button into view), `444f6e3` (the dock body, B16); the rules in [09-testing-and-verification.md](09-testing-and-verification.md) section 6.

**Proven solution.** At first (`3851c05`) the panels sat in a horizontal scroll area with Finish Sketch outside it. Since chunk 6b item N22 (decisions 44 and 263) a toolbar tab's row never scrolls: in a window too narrow for it, icons hide from the right end of the longest panel first until the row fits, and each hidden tool still runs from its panel's drop-down (`PanelRow.fit`, `jjcad/plugins/shell/panels.py:194-209`). Only the app bar's row keeps the horizontal scroll area, and Finish Sketch still stays outside it, `jjcad/plugins/shell/panels.py:1-17` (the module note) and `:135-145` (the horizontal bar is off for a row that fits; the row never takes the keyboard since decision 53: a scroll area takes click focus by default):

```python
        self.scroll = QScrollArea(self)
        self.scroll.setObjectName("panel_scroll")
        # a click on a toolbar button never takes the keyboard: a scroll area takes click focus by default, so the
        # row held it after every button click and Qt passed it on to the command line strip when the tool started
        # (Dwayne's finding F2, decision 53); the wheel still scrolls the row
        self.scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setWidgetResizable(True)
        bar = Qt.ScrollBarPolicy.ScrollBarAlwaysOff if fit else Qt.ScrollBarPolicy.ScrollBarAsNeeded
        self.scroll.setHorizontalScrollBarPolicy(bar)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
```

The runner's screen on a bigger display, `tests/ui/sketch/conftest.py:58-66`:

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

Since N22 a test scrolls nothing into view: `constraint_button` (`tests/ui/sketch/test_sketch_chunk2_constraints.py:49-52`) returns the Constraints panel's icon for a constraint type, or None where the row has none, and on a screen too narrow for the row the icon may be hidden; a test that runs a hidden tool goes through `toolbar_run` (`tests/ui/sketch/conftest.py:187`), a click on its panel's name and then on its entry in the drop-down. The rule since run 152: the whole UI suite is run at `JJCAD_TEST_SCREEN=1024x728` before any commit that changes a menu, dock, panel or toolbar, and every new UI test is run there before its commit.

**Proof.** `tests/ui/sketch/test_toolbar_panels.py:267` (`test_a_narrow_window_hides_icons_from_the_longest_panel_first_and_a_hidden_tool_runs_from_its_drop_down`: on a 1024 px screen the window stays on the screen, the row has no scroll bar, the Constraints panel loses icons from its right end, Finish Sketch is on screen in the accent colour, read from a screen grab, and a hidden tool runs from its drop-down; it took the place of `test_toolbar_overflow.py`, which N22's `515de4d` deleted); `tests/ui/sketch/test_sketch_window_fits_screen.py:77`, `:132`, `:160` (the window and the status bar on screen at both sizes); `tests/ui/test_status_bar.py:23`. Runs 147, 153 and 39145837657 green after the fixes.

**Pitfalls.** Compare a result with the clicked coordinates, not the nominal ones. Pixel samples at whole-millimetre positions land on the adaptive grid's lines (5 mm apart at the test zoom): sample at 2.5 mm offsets or take the median over a 1 mm lattice. The simulated screen is clamped to the real one, never larger (the native window manager clamps oversized windows and Qt warns). Since N22 a narrow row hides an icon from a test that clicks it: run the tool with `toolbar_run`. The toolbar rebuilds its rows only when its tab set changes (entering or leaving a sketch, a workspace change, a registry change); since chunk 6b item N14 a tool's start or end keeps the row, marks the running tool's button (in view wherever it shows since N22, the row fitting its window), so re-fetch the buttons after a sketch starts or ends, not after a tool does.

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

and `:121-139` (each gesture timed in `PASSES` passes, the better one kept, the slowest single frame of either still printed). A headless test has no renderer, so its tier is the shared runner, read from the environment, `tests/unit/sketch/test_solver_cases.py:43-45`:

```python
RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
MAX_SOLVE_S = 0.250 if RUNNER else 0.050  # ROADMAP: a fully constrained sketch solves in under 50 ms (on a PC)
MAX_PROBE_S = 0.500 if RUNNER else 0.050  # the constrained-flag probe on these small sketches
```

Every figure is printed in the pytest output and appended to a file under `test-output/` (in the `screenshots-windows` artifact).

**Proof.** Runs 93 to 96 (`docs/status/phase-2-chunk-2.md`, "Chunk 2 known issues", "Runner timing limits fixed"), run 161 (`657cc34`) and run 186 (`1134874`, its slowest single frame 679 ms, the kind of pause run 185 failed on). Each fix was checked with a stub that still fails on a stall of the code path (a pause in the first frame after every orbit start, 1116 ms) and passes on a one-off pause ([09-testing-and-verification.md](09-testing-and-verification.md) section 7).

**Pitfalls.** Measure with a spike before writing a limit (`CLAUDE.md`, "Report library behaviour before fixing tests"; the memory note of the same name). The headless tiers key on `GITHUB_ACTIONS` or `CI`, not on a renderer. A fixed budget inside a test's reference computation is a timing limit in disguise (run 183; [07-tricky-code-solutions-a.md](07-tricky-code-solutions-a.md), A4). A run that needs a rerun to pass is a failing test to fix.

---

## B8. Screen-grab tests and the canvas-grab fault (**OPEN**)

**Problem.** Three screen-grab tests have each failed once or twice reading no sketch blue where the geometry should be, and passed alone and in reruns: `tests/ui/sketch/test_sketch_chunk3_dimension_tool.py:69` (`test_one_line_by_cursor_zone_...`) and `tests/ui/sketch/test_sketch_chunk4_arcs.py:128` (`test_center_point_arc_sweep_follows_the_cursor_both_ways`) in session 4's baseline run, and `test_sketch_chunk4_arcs.py:220` (`test_the_parameters_table_takes_a_sweep_as_an_angle`) in session 4c. Dwayne made the three one open fault under the stop rule (2026-10-22): the root cause is not found.

**Why it is tricky.** The OCCT view takes a new canvas size only at the next paint (`jjcad/ui/viewer/scene.py:385-389`), so between a canvas resize and the next painted frame `at()` and the app's own mouse mapping both use the old size, and screen positions move by half the size change once painted; every sketch test's canvas is resized twice on entering a sketch and again when a dock opens. `grab_canvas` grabs by window handle, so a window lying over the canvas does not show in it (measured: a red tool-tip window over the centre left the grab's pixel unchanged).

**What was tried** (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4c)" and "(session 4d)"). The three tests 12 times each under CPU load with every grab compared to one 500 ms later (no grab differed); 12 more each logging every `at()`, mouse event and grab made while the view size was stale (none); 25 more each with a per-test trace; 30 fresh processes running the zone test first under load; 5 UI-suite and 4 full runs with the trace: no failure. Ruled out: a stale grab, a stale view size at the moments measured, a covering window for the grab, a camera animation, a second monitor. The dwell lead (run 181's mechanism) ruled out in session 4d: none of the three tests ever rests the cursor on a snap candidate, so the dwell never starts in them (15 runs under four stubs). The tools are kept in `tools/spikes/canvas_grab/` ([05-scripts-and-tools.md](05-scripts-and-tools.md) section 4): `trace_diag.py`, `grab_diag.py`, `stale_diag.py`, `rep_canvas_grab.py`, `burn.py`.

**What stands (not a solution).** The trace plugin is on for every local full run until it catches one: `$env:PYTHONPATH = "tools\spikes\canvas_grab"; $env:TRACE_DIAG_LOG = "<a log path>"; .venv\Scripts\python.exe -m pytest -p trace_diag`; it writes its log and two PNGs only for a failing test, so "no trace written" is part of a run's result ([09-testing-and-verification.md](09-testing-and-verification.md) section 3). If any of the three fails again: stop, root cause first, a fix in its own commit, test first; a rerun is not evidence. The helpers the tests use, `tests/ui/sketch/conftest.py:113-121` and `:324-330`:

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

**Proof that a local run is clean.** The close-out of chunk 4: a first traced run disturbed by Dwayne at the mouse with the Claude window in front of the test window failed 4 tests (the three `test_sketch_window_fits_screen.py` tests read 0.00 of the status bar's grey off the screen, and the real-cursor test named the pointer moved 3 px), and the untouched rerun was 1217 passed, no trace (`docs/status/phase-2-chunk-4.md`, "Actions runs of chunk 4", close-out). Every traced run since session 4d has passed with no trace written, the KB build's local runs of 2026-10-23 among them (the build's Actions runs are tabled in [09-testing-and-verification.md](09-testing-and-verification.md) section 11) and every chunk 5 session's of 2026-10-24 and 2026-10-25 (`docs/status/phase-2-chunk-5.md`, each hand-off's opening paragraph; the only local failures were the KB's freshness tests, B25). The runner's own crash of runs 265 to 267 is a different fault with its own stop rule, B23.

**Pitfalls.** A full local run needs the PC untouched: no mouse, no window over the test window (the memory note "full local run needs the PC untouched"). A grab compared for a *change* is polled for up to a second (the chunk 3 padlock lesson, `cadd13f`); a grab compared for a *position* must come after a `settle` that follows the last resize. Never call one of the three tests a flake. Session 4c's throwaway tools stay in the kit; `rep_canvas_grab.py` is copied into `tests/ui/sketch/` to run and deleted after.

---

## B9. Real-pointer tests: the helper that says what took the pointer

**Problem.** `tests/ui/test_e2e_window.py:114` moves the real OS pointer with `QCursor.setPos` by design (Phase 1 chunk 2: hover events must travel through the window system) and timed out silently twice (`waitUntil timed out in 3000 milliseconds` at line 113) while waiting for the canvas to see the pointer. Dwayne made it a real fault under the stop rule (2026-10-22).

**Why it is tricky.** The pointer and the foreground are shared with whoever sits at the PC and with every other window. A bare timeout says nothing about which of three causes it was, and the test passed 15 of 15 undisturbed.

**What was tried.** Session 4d proved the cause on demand with `tools/spikes/canvas_grab/interfere.py` (the pointer moved every 20 ms, or a topmost window brought to the front mid-wait: each gave the same bare timeout), then built the helper from session 4c's draft (`f186e2f`). Its own test caused red run 192 (the cover window was not yet on top when the hover started; `b739377` waits for `WindowFromPoint` to report it) and was moved out of the suite on Dwayne's review (`5d68b97`): it broke the approved rule that no new test moves the real pointer.

**Proven solution.** `tests/ui/real_pointer.py:47-69`:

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

**Pitfalls.** No new test moves the real pointer (the approved rule; every other UI test is `qtbot`/`QTest` input on the real window). `QTest.mouseMove` on a widget with no button held moves the real pointer with PySide6 6.12 (measured per test in chunk 5 session 8c; with a button held by `QTest.mousePress` it did not), so a test sends the synthesized move, `move_mouse` (`tests/ui/conftest.py:146`), and a subprocess helper inlines the same event (decision 67). Since chunk 6b a headless guard holds the rule: `tests/unit/test_no_real_pointer_moves.py:15` fails on any `QTest.mouseMove` call under `tests/` (S76, `38ada77`: a test of item F7 called it, and every local full run after it left the pointer moved). The end-to-end test puts the real pointer back where it found it when it ends, pass or fail, and asserts it is back (decision 59, session 8: it used to leave it at screen (684, 308), over the next test window's canvas, the lead in session 7c's one unexplained local failure); a stub of the restore fails that assertion only when the pointer started elsewhere, so park it on the other monitor first. The window system can put a new window on top a little after it is shown (run 192). The disturbed close-out run of chunk 4 (B8) is what the sentence looks like in practice: "the pointer moved 3 px during the test".

---

## B10. pyautogui hands-on checks and the limits of Windows OCR

**Problem.** The hands-on scripts drive the real app with OS-level input and judge from pixels and Windows' OCR, and several things did not behave as their documentation suggests: pyautogui's zero-interval double-click is not seen as a double-click by Windows; `pyautogui.scroll(n)` passes `n` straight to `mouse_event` as the wheel delta, so the first runs never zoomed; OCR of a three-letter label ("Fit") is unreliable at one scale and cannot read a 12 px dimension label of one or two digits at all; digits in the selection label come back as I, l and O; a run with Caps Lock on typed WIDTH and 2 IN; the OCR word API needs `winrt-Windows.Foundation.Collections`; the probe reported "no origin planes" as an empty dict, so a wait returned at once; the report folder was resolved one level too high after the package split.

**Why it is tricky.** The script must never read the app's own data for a verdict (verdicts are pixels and OCR only; the probe gives positions), so every reading goes through the screen, with everything the screen adds: timing, scale, fonts and whatever lies under the pointer.

**What was tried.** Three runs to settle `p2c1` (`c352064`; `docs/status/phase-2-chunk-1.md`, "Chunk 1", "Automated hands-on check"), four for `p2c3`, three for the session 4e `p2c4` and the fix 8 rerun (`b5776d3`: a before-pause shot taken before the app had caught up was a false pass).

**Proven solution.** `tools/handson/driver.py:487-497` and `:1161-1167`:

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

A double-click is `pyautogui.click(clicks=2, interval=0.12)` (`tools/handson/p2c1.py:394`, the same in `p2c3.py`); the driver's `caps_lock_on` (`tools/handson/driver.py:181`) switches Caps Lock off for every chunk inside `start_input` (`driver.py:829`) and says so in the report. A 12 px label the OCR cannot read gets a glyph-pixel check and a NEEDS-HUMAN row with the screenshot (`SketchRun.reads`, `p2c3`). A shot that must show the app caught up waits for the probe's value first, then settles 0.1 s, and samples clear of every open value box, its caption and its padlock (`p2c4.py` step 4, fix 8). Verdicts from pixels only; `JJCAD_HANDSON_RECTS` gives the script the widgets' rectangles for click points and crops ([05-scripts-and-tools.md](05-scripts-and-tools.md) sections 2.1 and 2.2).

**Proof.** The reports on this PC (local, not in git), by path and run date: `handson_out/p2c1/REPORT.md` 2026-10-17 (10 PASS, 0 FAIL, 8 NEEDS-HUMAN), `handson_out/p2c2/REPORT.md` 2026-10-18, `handson_out/p2c3/REPORT.md` 2026-10-18, `handson_out/p2c4/REPORT.md` 2026-10-22 (17 PASS, 0 FAIL, 22 NEEDS-HUMAN); the totals `STATUS.md` records where a local file differs ([09-testing-and-verification.md](09-testing-and-verification.md) section 9.1). The step 4 rerun of fix 8: PASS, and FAIL with the dwell defect stubbed back.

**Pitfalls.** A right click lands on whatever is under the pointer, so the script zooms out until the corner it right-clicks is empty canvas. A badge or a line end under a label is picked before the text, so a double-click aimed at a label may select that instead (`p2c3` step 10 tries the next plain label). The `handson` extra in `pyproject.toml` does not declare `numpy` or `Pillow` ([05-scripts-and-tools.md](05-scripts-and-tools.md) section 2.2). pyautogui's fail-safe stays on: the mouse in the top-left corner aborts. **Input can leave the app** (session 8: in the rebuilt `p2c5`'s first run, step 19's clicks and keys reached Windows Settings and opened its Rename your PC dialog; nothing was renamed): `driver.guard_input(pid)`, switched on by `p2c5` once JJ CAD is in front, makes every pyautogui click, drag, scroll and key first check that the app's process owns the window in front and, for a pointer action, the window under the point, and raises `OutsideApp` (a `FailSafeException`, so every script's handler stops the whole run) naming the window it found instead. Until chunk 6b a new document kept the camera of the one before it (backlog P28), so a step that zoomed a fixed number of wheel notches after Ctrl+N landed at a different scale each time: `p2c5`'s step 19 put a click at (820, 767), off the canvas, until it zoomed to step 0's scale (`a8e083e`, session 8b). Since items F12 and N24 (decision 249, Confirm row U95) a new design opens on the default home view, the view the app launches with, whatever the document before it showed.

---

## B11. Fail-first stubs: the stub runner, and what killed its restore

**Problem.** The chunk 2 undo test checked an attribute that did not exist and passed for a week without testing anything. Later, a stub run piped into PowerShell's `Select-Object -First 4` stopped the pipeline and killed the stub runner before its `finally` restored the files, so three stubs stayed in the tree and the next runs failed.

**Why it is tricky.** A test that passes proves nothing until it has been seen failing for the right reason, and the stubs that make it fail are edits to the repository that must be undone exactly. PowerShell's `Select-Object -First` ends the upstream process early by design.

**Proven solution.** The working rule (`CLAUDE.md`): a new test counts only once it has been seen failing, with the fix reverted or the feature stubbed out, and the commit message says so. The routine that holds: a stub script written in the scratchpad (never in the repository) applies each stub, runs the test, and restores the file byte for byte in `finally`; every stub carries the word `STUB` in its text; the run's output is captured whole (`Out-String`) and filtered afterwards, never piped into `Select-Object -First`; `git grep -n STUB -- jjcad tests` is checked after every stub run and `git diff --stat` before the commit. A behaviour that must be stubbed in the *test's* process without touching the repository (a 1 ms dwell, a slow move, a fast clock) is a runtime pytest plugin loaded with `-p` from the scratchpad (session 4d; `tools/spikes/canvas_grab/` holds the committed examples). A commit made locally while a run was still going is taken back out of the history and put back after the red-run fix, unchanged but for `docs/status/phase-2-chunk-4.md`'s run lines (session 4d, runs 183 and 185).

**Proof.** The commit messages name the failing assertion: `07482a0` ("failed at `assert text.endswith(end marker + tail)`"), `398d1e3` ("`AttributeError: module 'kb_gen' has no attribute 'line_references'`"), `5f6af97` (six stubs applied and restored by a script, `git grep STUB` empty after; `docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4g)", fix 6). The memory note "Select-Object -First kills the stub restore" and `docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4d)", Fix D, record the pipeline fault.

**Pitfalls.** A check can be vacuous without a stub showing it (item 15 found two first drafts that way and changed them). A stub whose effect no test reaches proves nothing; the stub must fail the test at the assertion the fix is for. Restoring "by hand" is how a stub survives; the script's `finally` is the restore. Working copies are mixed CRLF and LF since the Edit tool's edits (chunk 5 session 2b, open point (s): the index is LF throughout, so commits are clean), so a stub script detects each file's own newline before matching its target (the memory note "Stub targets must match the file's newline").

---

## B12. PowerShell quoting, UTF-8, CRLF and commit messages through files

**Problem.** Windows PowerShell 5.1 splits a `git commit -m "..."` message at its double quotes; `Get-Content`/`Set-Content` read a UTF-8 file as ANSI and write a BOM (a `°` in a test became `Â°`, and `d81912c`'s spike script carried a BOM until `70ad420`); long bash heredocs holding triple-quoted Python failed to parse several times; the paint spike printed nothing through a shell pipe and did not end within three minutes; `&&` is not an operator in 5.1.

**Why it is tricky.** Three shells with three quoting rules meet in one session (PowerShell for the terminal, Git Bash for the tools, Python for the scripts), and the symptoms (a mangled commit message, a changed byte in a test file) show up far from their cause.

**Proven solution.** The rules that hold, each from a session that paid for it: a commit message is written to a file and committed with `git commit -F <file>` (the pass 1 to 4 commits, `git log`); repository files are edited with the Edit tool or a Python script, never `Get-Content`/`Set-Content` (`docs/status/phase-2-chunk-4.md`, "Chunk 4 known issues (session 1)"); a long script is written with the Write tool to the scratchpad and run with the venv's Python by absolute path, never pasted into a bash heredoc (the chunk 2 first-session lessons, `docs/status/phase-2-chunk-2.md`, "Chunk 2 build state"); a spike that prints its progress runs with `python -u` (the spike docstrings say so); the KB generator writes LF and its staleness check reads files with universal newlines, so a CRLF working copy still checks fresh and git's "LF will be replaced by CRLF" warnings are harmless (`rewrite`, `tools/kb_gen.py:917`, reads each file with `Path.read_text`, which opens it with universal newlines; found in pass 1).

**Proof.** The commits of this branch and `STATUS.md` as cited; `tests/unit/test_kb_gen.py:62` (`test_rendering_twice_gives_the_same_text`).

**Pitfalls.** `Select-Object -First` on a running command (B11). An edit that races a commit: `db23ada`'s message reads "the full suite FULL_COUNT" because an edit of the message file failed while the commit ran beside it, and the pushed message was not rewritten (no force push). `Set-Content` without `-Encoding utf8` writes the system code page. The memory notes "PowerShell text edits mangle UTF-8", "Commit messages through a file" and "Bash heredocs break; write patch files" are this entry.

---

## B13. The KB generator dropped the text after an empty block

**Problem.** The first rewrite of `docs/kb/08-fusion-parity.md` lost its last section: everything after a generated block that had been drafted empty was gone.

**Why it is tricky.** `rewrite_text` sliced each block out with `str.partition` on the start marker plus a newline and on a newline plus the end marker. A block drafted empty (its end marker straight under its start marker, the way a new page is laid out) has no newline between the two markers, so the second partition found nothing and dropped the rest of the file.

**What was tried.** `9431b9a` (the generator) then `07482a0` (the fix, with the test seen failing first at `assert text.endswith(end marker + tail)`).

**Proven solution.** Blocks are located by the marker regex's positions and only the bodies are replaced, `tools/kb_gen.py:850-872` (`block_spans`) and `:880-896`:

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

**Proven solution.** The record is a `NamedTuple`, `tools/kb_gen.py:944-955`:

```python
class LineReference(NamedTuple):
    """One ``path:line`` or ``path:first-last`` citation in the hand-written text
    (a NamedTuple, not a dataclass: the test loads this module from its file
    without a ``sys.modules`` entry, which a dataclass's string annotations need);
    with ``count`` set, a test count ("3 tests", "2 passed") named beside a test file instead of a line."""

    kb_line: int
    path: str  # as written: a repo path, or a bare file name
    first: int
    last: int
    kb_file: str = ""
    count: str = ""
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

**Proven solution.** `jjcad/ui/main_window.py:130-134`:

```python
    def showMessage(self, text: str, timeout: int = 0) -> None:  # noqa: N802 - Qt override
        self._full, self._timeout = text, timeout
        shown = self.shortened(text) if text and self.isVisible() else text  # before the bar is on screen its width is not real
        self.setToolTip(text if shown != text else "")
        super().showMessage(shown, timeout)
```

The shortening rule, shared with the command line's prompt, `jjcad/ui/elided_label.py:22-36` (`shorten`: whole, else the first sentence, else cut at a word with an ellipsis, never mid-word); `ElidedLabel` keeps its whole text, draws it shortened to its width with the whole text as its tooltip, and asks for an ellipsis's width as its minimum; the strip's field keeps a 240 px minimum (`FIELD_MIN_WIDTH`). The message is shortened again on resize (`resizeEvent`, `main_window.py:178`).

How long a sketch message stays (decision 57, session 7c; Dwayne's finding F5: Rotate's 37-word message, about 9 s to read, was gone between 3 and 5 s, because `_status` showed every sketch message for a fixed 4000 ms): no timer. The sketch's `_status` (`jjcad/plugins/sketch/controller.py:74-84`) shows it with `show_until_next_command`, and `Session.invoke` (`jjcad/core/session.py:101-103`), the one path of a toolbar button, a key, the S search, the strip, the marking menu and a double-click on the canvas, tells the window a command starts, which clears it (`main_window.py:136-146, 868-873`):

```python
    def show_until_next_command(self, text: str) -> None:
        """A message no timer clears (decision 57, Dwayne's finding F5: Rotate's 37 words were gone in 4 s): it stays
        until the next message replaces it or the next command starts (``command_started``)."""
        self.showMessage(text, 0)
        self._until_command = text

    def command_started(self) -> None:
        """A command started: a message shown until then goes."""
        if getattr(self, "_until_command", ""):
            self._until_command = ""
            self.clearMessage()
```

A message with its own time (`_status(..., ms)`, the plane prompt with 0) is shown as before.

Ending a tool from inside it is not a command starting (decisions 77(c) and 85, sessions 8d and 8f; decision 55's explore pass, finding 2). Enter on the canvas is the window-wide shortcut of the hidden command `sketch.accept`, run through `run_safely` and `Session.invoke` like any command, so it cleared "Filleted ..." as it ended Fillet (traced by a scratchpad test that recorded every `StatusBar.clearMessage` with its stack); Esc (`select.clear`) and the marking menu's OK and Cancel (`sketch.ok_tool`, `sketch.cancel_tool`) did the same. A command registered with `within_command=True` (API 1.10; `CommandSpec.within_command`, `jjcad/core/registry.py:50-53`) is not announced, `jjcad/core/session.py:101-103`:

```python
        starting = getattr(self.ui, "command_starting", None)
        if callable(starting) and not spec.within_command:  # Enter inside a running tool starts nothing (decision 77(c))
            starting(command_id)  # the window clears a message shown until the next command (decision 57)
```

The four register with it (`jjcad/plugins/sketch/__init__.py:425-431`, `jjcad/plugins/viewer/__init__.py:210-215`), and so do chunk 6b's Select and Window Selection (`select.select`, `select.window`, decision 268; `:216-222`). Enter in the command line strip calls `editor.enter()` directly and kept the message before the fix too.

**Proof.** `tests/ui/test_status_bar.py:23` (`test_status_bar_labels_fit_without_overlap_at_1366_by_768`: the first sentence when it fits, a word cut with the ellipsis when it does not, and a third message whose first sentence is itself too long); `tests/ui/sketch/test_sketch_window_fits_screen.py:132` (a 30-letter unknown alias: the prompt shortened, the whole message in the tooltip, the window on screen; seen failing with a plain `QLabel`, frame (8, 8, 1813, 704)). Runs 124 and 187 green. Decision 57: `tests/ui/sketch/test_sketch_chunk5_status.py:57` (Rotate's message still drawn in the bar's message area 8 s after OK, gone once L starts the Line tool; seen failing with the 4000 ms timer put back and with the clear on a command start taken out). Decisions 77(c) and 85: `tests/ui/sketch/test_sketch_chunk5_status.py:102` (a fillet made, then Enter with nothing pending ends Fillet: "Filleted ..." stays in the bar's text and on the screen, from the canvas and from the strip; seen failing with each part stubbed in turn, "Enter on the canvas ended Fillet and the status bar reads ''") and `:300` (the same for Esc and the marking menu's OK and Cancel, one case each; seen failing with each registration put back to `within_command=False`, and the pixel check shown to bite by a stub that kept the text only in the tooltip). Run 335 green; decision 85's tests passed in run 346, red on the timing test alone (B26), and run 347 is green.

**Pitfalls.** The sketch UI tests read the *full* text through `full_status` (`tests/ui/sketch/conftest.py:383`), not the bar's shown text. Any new label that can carry a long message in a dock or a strip needs the elided form, or it grows the window. A message's first sentence may itself not fit on the runner's narrower window (run 123). A sketch message has no timer since decision 57: a test that waits for one to go waits for ever; start a command or post another message. A command started outside `Session.invoke` (a plugin calling a callback itself) does not clear it. A new command that acts inside the running tool (an answer, an end) registers with `within_command=True`, or it clears the message the user is reading; one that starts something new must not.

---

## B16. Qt dock sizing: a dialog's room, a minimized dock, the dock body

**Problem.** Four dock-sizing problems in chunk 4. The Text dialog opened in the right column's Command panel, which kept 146 px under an expanded Sketch Palette, so only its String row showed and OK had to be scrolled to (`p2c4` step 12). The side docks' minimums added up past the screen with the command line and Parameters shown (706 px of the 689 available), so the window grew to 737 px tall. Hiding a minimized dock's body made Qt size the dock to its title's own width (110 px in a 280 px column), moving the canvas. And a resizable scroll area sized the Parameters region by its height-for-width layout (284 px in a 219 px dock), so the lower rows went under the scroll.

**Why it is tricky.** Qt shares a single dock's resize its own way: asking for one dock's height alone left the palette 158 px (and 182 or 209 px of its 273 on expanding). A dock's widest comes from its content. A height-for-width layout (a word-wrapped label) tells a scroll area its *wanted* height, not its minimum.

**What was tried.** Fix B roots 1 to 3 (`ff31540`, `89dd01e`, `444f6e3`), session 4e step 0(c) (`985d1e4`), session 4f fix 1 (`0919853`, backlog P19) and fix 5 (`f4f640d`), chunk 5's decision 43 (`848b7f6`, session 8: the palette collapsed for a tall dialog) and decision 63 (`645065d`, session 8b: the dock grows with a dialog's message line), each measured first with a throwaway probe at both screen sizes (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4d)", "(session 4e)", "(session 4f)").

**Proven solution.** Ask every dock of the column in one `resizeDocks` call, `jjcad/ui/main_window.py:814-833`:

```python
    def _give_dialog_room(self, region_id: str, column_total: int) -> None:
        dock, widget = self.docks[region_id], self.regions[region_id]
        if dock.isFloating() or self.dockWidgetArea(dock) not in (Qt.DockWidgetArea.LeftDockWidgetArea, Qt.DockWidgetArea.RightDockWidgetArea):
            return
        dock.widget().updateGeometry()  # the body's least height follows the dialog's buttons
        QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
        # Qt shares out a single dock's resize its own way (the palette kept half); asking the others
        # for their least height gives this one all the column can spare, up to the dialog's whole height
        others = [d for d in self._column_heights(dock) if d is not dock]
        wanted = widget.sizeHint().height() + DOCK_TITLE_HEIGHT
        # Decision 43 (P19 as extended, U71): a dialog the column cannot hold beside the others' least heights takes a
        # minimizable dock's body too (the Sketch Palette down to its title bar), expanded again when the dialog closes.
        # The column's height is the one before the dialog opened: just after, its dock reports its new least height
        # while the docks beside it still report their old heights
        if wanted > column_total - sum(self._least_height(d) for d in others):
            for rid, other in self.docks.items():
                if other in others and getattr(self.regions.get(rid), "dock_minimizes", False):
                    self.set_dock_minimized(rid, True, for_dialog=True)  # one the user minimized stays the user's
            QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
        self.resizeDocks([dock, *others], [wanted, *(self._least_height(d) for d in others)], Qt.Orientation.Vertical)
```

Since decision 43 (Confirm row U71) a dialog the column cannot hold beside the other docks' least heights also takes a minimizable dock's body: the Sketch Palette collapses to its title bar for it (`for_dialog=True`) and comes back expanded when the dialog closes, a palette the user minimized staying minimized (`_least_height`, lines 835-837, reads a minimized dock as its title bar). The column is given back as it was when the dialog closes (`_dialog_closed`, `main_window.py:839-866`). A minimized dock's body is squeezed to no height, not hidden, `main_window.py:1106-1113`:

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

Every side dock's region sits in a `DockBody`, a frameless vertical scroll area whose least height is 40 px (`DOCK_BODY_MIN_HEIGHT`), so a column's minimum is never the sum of its panels' minimums (`main_window.py:298-341`); its holder layout reports no height-for-width (`_NoHeightForWidthLayout`, `:287-295`), so a region is sized by its own minimum as it was straight in its dock. The Command panel declares `dock_keeps_minimum`, so its header and a dialog's OK and Cancel (the `button_row`, under the scrolling part) never scroll away. A scroll area filters its widget's events (`setWidget` installs it) but never passes the widget's new hints up, so when such a region's least height grows while it is shown (a dialog's message line appearing beside OK, decision 63) `DockBody.eventFilter` answers the holder's `LayoutRequest` with `updateGeometry()`, and the dock takes the new least height from the docks beside it; without it OK went under the dock's own scroll (session 8b, the stub seen failing at both screen sizes). `set_dock_visible` is a no-op when the dock is already in that state (the palette asked on every mode event and squeezed the other right docks each time; chunk 3).

**Proof.** `tests/ui/sketch/test_sketch_window_fits_screen.py:77` (OK and Cancel whole in view, the column back within 2 px after Cancel; five stubs), `:160` (the side docks never add up past the screen); `tests/ui/sketch/test_sketch_chunk2_palette.py:85` (the palette minimizes to its title bar across the whole column and comes back by a click, Reset layout or the View menu; ten stubs), `:208` (minimized across a restart); decision 43: `tests/ui/sketch/test_sketch_chunk5_dialog_fit.py:106` (each modify dialog's rows and OK and Cancel in view at both screen sizes, the palette collapsed only when the column cannot hold the dialog), `:172` (a palette the user minimized stays minimized; Change Parameters keeps its rows), `:248` (a refusal in view beside OK and Cancel, decision 63). Hands-on: `p2c4` step 12 after fix 1 (local report, 2026-10-22); Dwayne's check of 2026-10-23, steps 1 and 5.

**Pitfalls.** Send the posted `LayoutRequest` events before `resizeDocks`, or Qt resizes against stale hints. The layout file gained `minimized_docks` as an optional list (its own `schema_version` stays 1; a file without it has none). Fusion's command dialogs float over the canvas; docked here, the palette gives way while a dialog is open, which is P19 built, not a departure. The window is fitted to the screen only when shown and on Reset layout, so a dock must never ask for more than the column has.

---

## B17. Qt test input quirks: double-clicks, combo boxes, menus, dock drags

**Problem.** Several Qt behaviours make a straightforward test do something else: the first click of a double-click places a point (Qt sends press and release, then `MouseButtonDblClick`); `QTest.mouseDClick` on an item view only reports a double-click after a preceding click on the row; a QTest click on a `QComboBox` opens and closes its list at once on Windows, and a click on a row of the open list is swallowed; a menu runs a nested event loop, so a test cannot click its entry in line; dock separator drags sent to the widget under the pointer go to the canvas once the pointer is over it; window-wide shortcuts reach only the active window.

**Proven solution.** The patterns in the suite. A combo box is opened with a real press and driven with the arrow keys and Return, `tests/ui/sketch/test_sketch_chunk4_shapes.py:104-119`:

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

Since chunk 6b's S183 the shared helper is `choose_in_list(qtbot, combo, text)` in `tests/ui/sketch/conftest.py`: the same press, then a wait until the list is open (`view.isVisible()` and `QApplication.activePopupWidget()`), the keys to the list, and a wait until it has closed. The wait for the open list is the point: where Windows slides a list open ("Slide open combo boxes", `Qt.UIEffect.UI_AnimateCombo`; Qt's roll effect, 150 ms; on on Dwayne's PC) the list is not open until the slide ends, so a key sent straight after the press or click lands on the closed box and changes its text, and the list then opens behind the test and stays open. An open pop-up takes the window's keys: a shortcut sent to the window after it does nothing. The sketch tests' `key()` raises, naming the pop-up, when one is open, and the trace plugin (`tools/spikes/canvas_grab/trace_diag.py`) writes the pop-up, the focus, the active window and Windows' foreground window when a test fails.

A Browser row is clicked before it is double-clicked (`tests/ui/sketch/test_sketch_chunk1.py:513`); a menu entry is clicked from a `QTimer.singleShot` scheduled before the menu opens (`tests/ui/test_save.py:37-42`); dock separator drags deliver press, move and release to the main window, which owns the separator, and dock title drags are press, move and release on the title bar (`tests/ui/test_e2e_window.py`); the shared UI fixture activates the window (`tests/ui/conftest.py:96`, `activate`), because Qt delivers window shortcuts only to the active window; the status bar keeps an ordinary message a few seconds, so a test reads it right after the action it belongs to (a sketch message stays until the next message or command since decision 57, B15); a palette widget below the dock's visible part is scrolled to first (the test window is 673 px tall).

**Proof.** The tests named above; `docs/status/phase-2-chunk-1.md`, "Chunk 1 decisions" ("Double-click in Qt"), `docs/status/phase-2-chunk-2.md`, "Chunk 2 build state" (the first-session lessons), `docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 2b)" (item 8, "Test input"), `docs/status/phase-1.md`, "Decisions made in Phase 1 so far" (the dock separator drags, `before_close_func=discard_changes`).

**Pitfalls.** pytest-qt closes test windows at teardown, which would block on the unsaved-changes prompt: fixtures pass `before_close_func=discard_changes` and subprocess helpers mark the document clean before closing. The `test_probe.py` test fails in a hand-picked subset right after `test_launch.py` (the toolbar snapshot comes back empty) and passes alone and in the full run; not chased (chunk 3 known issues). `Session.unsubscribe` compared by identity and a bound method is a new object on each access, so regions never unsubscribed (fixed in Phase 1 chunk 2 with a test; it compares by equality now). Never `mouseClick` a combo box and send a key at once (`QApplication.focusWidget() or combo`): with the slide on, the keys change the closed box, the test passes on the box's text, and the list opens about 170 ms later with nothing to close it; the test then passes or fails by whether its next window shortcut comes before that (the full gate's fault of 2026-11-13: a Ctrl+Z under 20 ms ahead of the list alone, behind it in the plain full gate; S183). Nor take `QApplication.focusWidget()` for a box whose list is open: on the runner the open list (a `QListView`) held the keyboard, and the helper that read it for the box failed (run 666, S94; fixed in `a9ca7e1`, the helper finding the open editor among the table's own children). A `qtbot.wait` put in to look at such a fault hides it: its nested event loop deletes the closed dialog, and the list never opens; run events with `QApplication.processEvents()` in a loop instead. A pytest plugin added to look at it can hide it too (it changes the run's speed): watch from another process.

---

## B18. The dwell timer re-ran a stale event

**Problem.** Center Point Arc's sweep jumped from 270 to 359.5 degrees after the cursor rested 600 ms; Line's press-drag tangent arc went back to the chain's end when the button was held still and the release placed a straight line; and run 181's 400-entity Line-move test counted one move too many on the slow runner.

**Why it is tricky.** The dwell is a 400 ms single-shot timer (`DWELL_MS`, `jjcad/plugins/sketch/tools.py:80`): a point or a curve under the cursor that long joins the tool's inference set, and the last move is re-run so the new hints show at once. `resnap` re-ran `last_event`, which only `find_snap` set, so it was the last *snapped* event, not the last move; in a stage whose moves never snap (the sweep, the press-drag arc) the dwell started on the previous stage's candidate and fired up to 400 ms later on that stale event.

**What was tried.** Run 181 (`710c049`) was fixed on the test side first (`799c2db`: the wrapper records only the move each `move_to` sent); session 4d found the app defect on the way and reported it; Dwayne decided; session 4e step 0(b) (`ef0bbd1`) fixed the root, measured first with a throwaway probe (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4e)").

**Proven solution.** `tools.py:524-526`, `:269-276` and `:204-212`:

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

**Proof.** `tests/ui/sketch/test_sketch_chunk4_arcs.py:159` (`test_center_point_arc_preview_holds_its_sweep_through_a_pause_after_an_endpoint_snap`), `tests/ui/sketch/test_sketch_chunk4_inference.py:288` (the press-drag arc held still past the dwell) and `:512` (the 400-entity move, also with `DWELL_MS` set to 1 ms by a runtime plugin); seen failing with the old behaviour put back by a stub script. Hands-on: `p2c4` step 4 after fix 8 (local report, 2026-10-22: 208.93 degrees in the Angle box before and after the pause; FAIL with the defect stubbed back).

**Pitfalls.** A timer that re-runs an event must re-run the *current* state, never a saved one from another stage. A test that counts handler calls fails when a timer can add one (run 181: the 60-move pass took over 400 ms on the runner). A hands-on check of this defect must sweep *inside* the dwell's 400 ms (seven 30 degree steps with pyautogui's pause off), or the dwell fires during the walk and the later moves hide it.

---

## B19. OCCT viewer quirks: Ctrl+box toggled, a near-white highlight, menu ticks, the first-body fit

**Problem.** Four Phase 1 and chunk 4 findings from hands-on checks. Ctrl plus a crossing box toggled instead of adding (two overlapping boxes gave their symmetric difference). A selected face looked at square on rendered near white. The View menu showed no tick marks although `isChecked()` was right. And in a document with no body, every sketch commit re-fitted the view (the camera jumped from 7.7 to 0.5 px/mm after the first line).

**Why it is tricky.** Each is a library default doing what it says: OCCT's `AIS_SelectionScheme_Add` in `SelectRectangle` toggles owners that are already selected; OCCT's default highlight styles carry a material with a strong specular term, so a face whose normal faces the camera catches the headlight's peak; Qt's stylesheet renderer draws a menu entry's icon in the indicator column and then never draws the check mark; and the Phase 1 "fit on the first body" rule read as "fit while the scene has no body".

**Proven solution.** The union, `jjcad/ui/viewer/scene.py:1056-1094` (`select_rectangle` runs the rectangle with Replace and sets the selection to the previous IDs plus the new ones); the matte material, `scene.py:257-263`:

```python
def _matte_material() -> Graphic3d_MaterialAspect:
    """A material whose colour reads the same from every angle: the default
    material with the specular reflection switched off."""
    material = Graphic3d_MaterialAspect(Graphic3d_NameOfMaterial.Graphic3d_NameOfMaterial_DEFAULT)
    material.SetSpecularColor(Quantity_Color(0.0, 0.0, 0.0, Quantity_TOC_sRGB))
    material.SetReflectionModeOff(Graphic3d_TypeOfReflection.Graphic3d_TOR_SPECULAR)
    return material
```

The tick is the entry's icon, `jjcad/api/ui.py:30-40` (`set_check_mark`: the bundled check glyph when checked, no icon when not; a checkable menu entry must carry no other icon). The fit, `jjcad/ui/viewer/widget.py:237-239`:

```python
            first_body = was_empty and self.scene.body_count() > 0  # not every edit of a document with no body yet: a sketch commit there keeps the view
            if (new_document or first_body) and not self.scene.fit(self._reserve_px()):  # a different document, or the first body: frame it
                self.scene.default_home(self._reserve_px())  # a new design with nothing to frame: the default home view, never the last one's (N24)
```

**Proof.** `tests/ui/test_box_selection.py:175` (`test_two_overlapping_ctrl_boxes_select_the_union`); `tests/ui/test_selection.py:122` (`test_selected_face_is_blue_from_every_angle`: (0, 97, 217) in the top view, (0, 64, 143) in the isometric); `tests/ui/test_menu_ticks.py:88` (drawn pixels counted in the indicator column of a screen grab of the open menu); `tests/ui/sketch/test_sketch_new_document_view.py:28` and `:51` (the origin's canvas position and the pixels per millimetre unchanged after each click; the first body still framed). Hands-on: Phase 1 chunk 5 steps 9 and 10 (`handson_out/chunk5/REPORT.md`, 2026-10-17, local), Dwayne's chunk 4 re-check (`docs/status/phase-1.md`, Phase 1 chunk 4, "Tick mark fix"), `p2c4` step 0.

**Pitfalls.** Look At uses `Graphic3d_Camera.SetEyeAndCenter`: `SetCenter` alone keeps the eye and turns the camera off the normal (direction off by 0.03, caught by the test). OCCT's rectangle selection selects through hidden geometry and tests triangles, segments and points, not bounding boxes (`docs/status/phase-1.md`, Phase 1 chunk 5, "What OCCT's rectangle selection does"). `Session.save` once sent the `"document"` event and made the viewer refit on every save; it sends only `"dirty"` now.
---

## B20. Grip clicks and the click slop: a press on a grip let go without a drag is a click

**Problem.** Three faults, one rule. With two sides of a rectangle selected, Move/Copy's ring round their centre ate the click on the third side: the ring covered the geometry it was there to move (item 9's first UI run, 2026-10-25). Offset's and Scale's grips ate a click meant for the curve under them: Offset's grip sits on the preview, which can lie on another curve, and Scale's on the image of the selection's far point (session 8c's `p2c5` reading, open point (jjjjjj), decision 71). And a real click on any grip changed its value before the release picked, since a hand moves 1 to 3 px between press and release (session 8d's open point (qqqqqq), decision 83): 2 px moved Offset's distance from 10 to 10.34 mm, Scale's factor from 2 to 2.008, Fillet's radius from 6.0 to 6.92 mm and Move/Copy's X arrow 0.38 mm.

**Why it is tricky.** A grip is grabbed within 8 px (`HANDLE_PIXELS`) and the ring anywhere round it, so the grips sit over geometry the dialog must still let the user pick, and a tool's grip press normally swallows the click. `SketchTool.let_go` clears `press_pos` and `dragging` as it ends a grip's drag, so a release that asks `let_go` first can no longer tell a click from a drag. Every move with a grip held went to `drag_handle`, inside `CLICK_SLOP` too, and QTest's clicks have no movement between press and release, so no test met the hand's few pixels until the tests moved 2 px with the button held.

**What was tried.** `c863863` (item 9b, run 287): the ring as a grip through the tool's own `handle_at`, and Move/Copy's release deciding between a drag and a click. `433269d` (session 8d, decision 71, run 331): Offset's and Scale's releases take Move/Copy's order; Fillet's was left as it was, since its grip exists only while a pair is pending, when a click does nothing (U49; decision 82 keeps it). `81e65d0` (session 8e, decision 83, run 343): the shared grip handling starts a grip's drag only past the click slop, for every grip.

**Proven solution.** A grip's drag waits for the click slop (3 px, `CLICK_SLOP`, `jjcad/plugins/sketch/tools.py:73`), `jjcad/plugins/sketch/tools.py:524-531` (`SketchTool.move`):

```python
    def move(self, event) -> bool:
        self.track(event)
        self.last_event = event  # every tool's move calls this: what the dwell re-runs (``resnap``)
        if self.press_pos is not None and not self.dragging and math.dist(self.press_pos, event.xy) > CLICK_SLOP:
            self.dragging = True
        if self.grabbed is not None and self.dragging and event.plane_point is not None:
            self.drag_handle(self.grabbed, event.plane_point)  # the grip's drag (API 1.10), only past the click slop (decision 83)
        return True
```

Each tool's release computes the click before `let_go` and returns only when a grip was dragged; Move/Copy's, `jjcad/plugins/sketch/move_tools.py:310-314`, and Offset's and Scale's the same way (`offset_tools.py:217-221`, `scale_tools.py:186-190`):

```python
    def release(self, event) -> bool:
        super().release(event)
        click = self.press_pos is not None and not self.dragging
        if self.let_go() and not click:  # a grip or the ring dragged; a press on one let go without a drag is a click, and picks
            return True
```

The ring is a grip through Move/Copy's own `handle_at`, `move_tools.py:249-257` (a grip as any tool's, or the ring anywhere round it):

```python
    def handle_at(self, xy: tuple[float, float]) -> str | None:
        """A grip as any tool's, or the ring anywhere round it (``HANDLE_PIXELS`` either side)."""
        name = super().handle_at(xy)
        if name is not None:
            return name
        hub = self.hub() if self.shows_ring() else None
        if hub is not None and abs(math.dist(self.project(*hub), xy) - RING_PIXELS) <= HANDLE_PIXELS:
            return "ring"
        return None
```

`SketchTool.let_go` (`jjcad/plugins/sketch/tools.py:360-371`) ends a grip's drag and says whether one was held; a press let go within the click slop is a click, which goes on to pick what is under it, the value unchanged. Fillet's release still returns on `let_go` (`jjcad/plugins/sketch/modify_tools.py:145-148`). The ring's drag turns the preview by the angle from the hub (`drag_handle`, `move_tools.py:271-288`).

**Proof.** `tests/unit/test_api_1_10.py:316` (the ring is grabbed anywhere round it); `tests/ui/sketch/test_sketch_chunk5_move.py:68` (four sides clicked with the manipulator already showing after the first; Create Copy by a drag of the X arrow) and `:119` (Rotate a slot by a drag of the ring; the status bar names the dropped Horizontal). Decision 71: `tests/ui/sketch/test_sketch_chunk5_offset.py:193` (two lines 10 mm apart, the grip on the lower one: a click on it picks the lower line, drawn selected) and `tests/ui/sketch/test_sketch_chunk5_scale.py:80` (the grip at (10, 20), where a fifth line crosses: a click with Entities active adds it), each seen failing with its guard put back to `if self.let_go():`. Decision 83: a press on the grip, a 2 px move with the button held (the value checked during the hold) and a release, then a 6 px drag that moves the value, `test_sketch_chunk5_offset.py:231`, `test_sketch_chunk5_scale.py:123`, `tests/ui/sketch/test_sketch_chunk5_fillet.py:162` and `test_sketch_chunk5_move.py:306`, all four seen failing before the fix and with the old condition stubbed back (the four figures above). Runs 287, 331 and 343 green.

**Pitfalls.** Compute the click before `let_go()`, which clears `press_pos` and `dragging`. A test that drags a grip or the ring must press on it (`RING_PIXELS` from the hub, scaled by `mm_per_pixel`, B21) and travel past the click slop, or it is a click and picks; a drag follows the pointer from the press, so its first 3 px are not lost. A click on a grip picks what lies under it: with Scale at factor 1 and the Point selector active, the grip sits on the selection's far point and a click there picks that point as the scale point (decision 84, as built). The hub is not a grip. The arrows' tips are grips as any tool's (`HANDLE_PIXELS`), found by `super().handle_at` first. `let_go`'s docstring still says the tool's own release then does nothing else; Offset, Scale and Move/Copy go on to pick on a click.

---

## B21. `mm_per_pixel` read whole pixels: the manipulator was 3 to 6 per cent off its nominal size (fixed by X21)

**Problem.** Until X21 the manipulator's arrows (60 px) and ring (44 px) were drawn 3 to 6 per cent off those pixel sizes, so a test that expected a tip or the ring at its nominal distance from the hub missed it (the session 5 hand-off's note, then called not a defect).

**Why it is tricky.** `SketchTool.mm_per_pixel` projected one millimetre and read the pixel distance between the two projections, which are whole pixels: at the test zoom 5.29 px/mm read as 5, and the sizes in millimetres the tool asked for were off by that much. The drags themselves use the real plane points and land exactly; far out the error was a defect (below).

**What stands.** Until X21, `jjcad/plugins/sketch/tools.py`'s `mm_per_pixel` read `a, b = self.project(0.0, 0.0), self.project(1.0, 0.0)`; since X21 it reads over a span (`jjcad/plugins/sketch/tools.py:233-235`, the read at `jjcad/core/sketch/hittest.py:37`):

```python
    def mm_per_pixel(self) -> float:
        pixels = pixels_per_mm(self.project)  # read over a span: one millimetre in whole pixels shrank the snaps' reach far out (X21)
        return 1.0 / pixels if pixels > 1e-9 else 1.0
```

The Create Copy test measures its millimetres per pixel over 100 mm for that reason, and the ring test asks the tool for its own figure (`tests/ui/sketch/test_sketch_chunk5_move.py:98-99`, `:142`):

```python
    mm = 100.0 / (at(canvas, session, 50.0, 0.0).x() - at(canvas, session, -50.0, 0.0).x())  # millimetres per pixel, measured over 100 mm
    assert abs(dx - 100 * mm) <= 2 * mm and ed.tool.dy == 0.0 and ed.tool.angle == 0.0, (dx, mm)  # the tip followed the pointer along X
```

**Proof.** The two UI tests above pass at 1366 x 768 and at `JJCAD_TEST_SCREEN=1024x728` (run 287); `docs/status/phase-2-chunk-5.md`, "Session 5 hand-off", the note after (ttt).

**Pitfalls.** Measure a scale over a long base, or use the tool's own `mm_per_pixel`, never the nominal pixel size; the Scale grip and the Offset grip place themselves in millimetres (neither through `mm_per_pixel`), so a test converts them over a long base too.

**Since X21 (session M13, 2026-11-03, S188, S189): a defect after all, and fixed.** Zoomed out under a pixel a millimetre the same read gave 0 or 1 px, so the sketch grid fell back to its 10 mm default (a dense patch round the origin, p2c6 steps 19 and 20) and every snap's reach shrank to a few pixels. One shared read, `jjcad/core/sketch/hittest.py` `pixels_per_mm`, now measures the projection over a span at least 100 px long, for the grid (`SketchController.pixels_per_mm`), `mm_per_pixel` and the spline comb; the manipulator is drawn at its nominal size; `tests/ui/sketch/test_sketch_chunk2_palette.py`'s two far-zoom tests.

---

## B22. The Scale grip's anchor: the point farthest from the scale point

**Problem.** Item 8's first draft anchored the Scale grip on the first entity's first point, which in the UI test was the very corner being scaled about, so the grip lay on the fixed point, slid nowhere and was not drawn at all (found by the UI test's first run, 2026-10-25; design point (ddd)).

**Why it is tricky.** The grip must lie on the image of a point that moves under the scale, and its distance from the scale point over that point's distance is the factor; a point at the scale point has no such ratio. A circle or an arc scaled about its own centre has no point off the centre at all.

**What was tried.** `bdec707` (item 8, run 283), the anchor changed before the commit.

**Proven solution.** `jjcad/plugins/sketch/scale_tools.py:131-147` (`_anchor`) and `:149-154` (`handles`):

```python
        px, py = sketch.point(self.point_ref)
        points = [p for eid in self.entities if eid in sketch.entities for p in sketch.entities[eid].points().values()]
        far = max(points, key=lambda p: math.dist(p, (px, py)), default=None)
        if far is not None and math.dist(far, (px, py)) >= 1e-9:
            return far
        first = sketch.entities.get(self.entities[0]) if self.entities else None
        radius = getattr(first, "radius", None)
        center = getattr(first, "center", None)
        if radius and center is not None:
            return (center[0] + float(radius), center[1])
        return None
```

The grip sits on the anchor's image, `(px + (anchor - p) * factor)`, and a drag reads the factor as the grip's travel along the ray over the anchor's distance, floored at `MIN_FACTOR` (`drag_handle`, lines 156-172).

**Proof.** `tests/ui/sketch/test_sketch_chunk5_scale.py:34` (a square by 2 about its corner, the grip on the far corner); Dwayne's item 8 checklist, step 3 ("an amber grip appears on the far corner"), `docs/status/phase-2-chunk-5.md`, "Session 4 hand-off".

**Pitfalls.** An anchor that can coincide with the fixed point gives no grip and no error; the UI test, not a headless one, found it. A factor typed as an expression keeps the grip in step (`set_factor_text`); the dialog's `typed` flag is cleared by a grip drag so the field follows the grip.

---

## B23. The Redraw fault on the runner's Mesa (**OPEN**), and the crash capture that found its own blockers

**Rooted and fixed by fault session R1 (2026-11-01; S125, S127, S128 in `docs/status/phase-2-chunk-6-decisions.md`; `1685c3a`, `b0690a3`).** Not Mesa's and not the driver's: a `Scene` held past its window's close (a failed assertion's frame kept `canvas.scene` through pytest's rewritten `@py_assert` temporaries, S124) carried its OCCT objects to a later garbage collection, where OCCT's `OpenGl_Context` destructor deleted their GL objects by name in whatever GL context was current, the next window's; that window's buffers of the same names vanished under its next draw (on NVIDIA the driver's worker thread read a null table; on Mesa a `glDeleteBuffers` of a live name nulls the vertex array's binding, the frame below). Proven both ways on `tools/spikes/redraw_fault/repro_m4.py`: nothing current at the dead scene's finalization, 0 of 3 died; the victim's context made current at it, 3 of 3 died. The fix: `Scene.release` destroys `context`, `view`, `viewer`, `driver` and `display` under the widget's own context, in its `finally`, after each decoration's teardown in its own `try`; `ViewCube.teardown` drops its `AIS_ViewCube`, whose camera animation holds the view; a decoration's `teardown()` must drop every OCCT object it holds (API 1.2's docstring). Tests: `tests/ui/test_redraw_fault.py` and `tests/ui/redraw_fault_scenario.py` (the scenarios in a child pytest with its own `--basetemp`, since their failure is the process dying). The stop rule stays until Dwayne closes it (decision 164). The heading keeps its name for the links into it; what follows is the fault as the chunk 5 session left it.

**Problem.** Runs 265, 266 and 267 (2026-10-25; `ccacfc6`, `689c95b`, `6fde5ab`) each died with "Windows fatal exception: access violation" inside OCCT's `V3d_View::Redraw` (`jjcad/ui/viewer/scene.py:391`, from `ViewerWidget.paintGL`) during `tests/ui/sketch/test_sketch_chunk4_inference.py::test_a_line_tool_move_at_400_entities_stays_within_the_spike_limits`, the 132nd test, at the first redraw after its 400-entity "Mix" commit, on the runner's Mesa 26.2.4 llvmpipe. Never on NVIDIA, never on this PC.

**Why it is tricky.** The faulting frame is in Mesa, not JJ CAD: `libgallium_wgl!setup_arrays` (`st_atom_array.cpp:454`) in `glDrawElements` from OCCT's primitive-array draw, a null vertex-buffer binding on the buffer-object path; OCCT (OCP) and PySide carry export symbols only. Nothing reproduced on this PC under llvmpipe in 70 loops (the test alone 30 times, its file 30 times, the sketch files in run order 10 times). The three crashing runs each had the navigation test fail earlier in the same process (B24), and no run since that fix has crashed. Getting a dump at all took three attempts: ProcDump attached as a debugger slowed the suite about twenty-fold (runs 268 and 269 hit the 30-minute timeout at about 160 tests); Windows Error Reporting's LocalDumps wrote nothing (run 272) because the runner's shell carries process error mode 0x8003, whose `SEM_NOGPFAULTERRORBOX` bit makes the system end a crashing child without WER, and a child inherits its parent's mode; and once that was cleared the capture caught the step worker's deliberate test crashes too (run 275's 269 MB artifact), which would have fired the stop rule on every green run.

**What was tried.** The fault session (decisions 23 to 25): Mesa, ProcDump and cdb into the scratchpad and `.venv` only; `6fde5ab` (ProcDump in the workflow; run 267 crashed and left a 1.47 GB dump, read to the faulting frame); the differential `79420fc` on `fault-265-differential` (the code before P20 plus the capture: 162 passed, the crash test among them, no crash, run 268); `2c113f1` (the navigation test, run 269: 161 passed under ProcDump, no crash); `c940185` (WER LocalDumps in place of ProcDump, run 270 green in 882.90 s). Session 3c's step 0: `7e5535b` on `wer-proof` (run 272: a deliberate crash, no dump), `cdbfde3` on `wer-diag` (run 273: AeDebug, the WER keys, the error mode 0x8003, eight trials; (g) and (h) wrote dumps once `SetErrorMode(0)` ran first), `b9e2859` (the pytest step clears the mode; run 275, red for B25's reason), `1952dca` (the worker's crash hides itself; run 280's artifacts `screenshots-windows` only). Dwayne's decisions 32 to 37 (2026-10-25): the fault stays open, the Mesa-level cause not chased, the capture accepted on trial (h), the two deliberate-crash artifacts of runs 275 and 276 deleted.

**What stands (not a solution).** The UI job's pytest step, `.github/workflows/tests.yml:168-179` (the headless job's step clears the mode the same way):

```yaml
      - name: Run the UI tests
        shell: pwsh
        timeout-minutes: 50
        env:
          GALLIUM_DRIVER: llvmpipe
        run: |
          $PSNativeCommandUseErrorActionPreference = $false
          Add-Type -Namespace Diag -Name Native -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetErrorMode(uint mode);'
          $previous = [Diag.Native]::SetErrorMode(0)
          Write-Host ("process error mode cleared for the tests: was 0x{0:X}" -f $previous)
          python -m pytest tests/ui -v
          exit $LASTEXITCODE
```

The worker's deliberate crash declares itself so WER writes no dump of it, `jjcad/kernel/step_worker.py:45-52`:

```python
            import ctypes

            ctypes.windll.kernel32.SetErrorMode(0x0002)
            try:
                ctypes.cdll.ucrtbase._set_abort_behavior(0, 0x2)  # _CALL_REPORTFAULT off
            except (AttributeError, OSError):
                pass
        os.abort()
```

The stop rule (`STATUS.md`, "Rules in force"): if the message shows in any run again, download that run's `crash-dumps-windows` artifact, read it with cdb and Mesa's debug-info PDBs (the recipe: cdb from the WinDbg appinstaller bundle, the PDBs from pal1000's `mesa3d-26.2.4-debug-info-msvc.7z`, `_NT_SYMBOL_PATH` with the Microsoft symbol server, `cdb -z <dump> -c ".exr -1; !analyze -v; .ecxr; kv 60; ~*k 40; lm; q"`; `docs/status/phase-2-chunk-5.md`, "Fault session hand-off", "Reading a dump"), root cause first, a fix in its own commit naming the run; a rerun is not evidence; a run that shows it with no earlier failure is new information.

**Proof.** Run 273's trial (h): the real pytest path with the mode cleared wrote `python.exe.4820.dmp`, 131,692,205 bytes, where trials (a) to (f) under the inherited mode wrote none (decision 36); run 280 and every run since list `screenshots-windows` only; runs 269 to 287 passed the crash point. `tests/unit/test_step.py` (the worker's crash, hang and cancel tests still pass with the crash hidden from WER).

**Pitfalls.** ProcDump as a debugger on the runner (twentyfold). `ctypes.string_at(0)` is caught by ctypes and raised as `OSError`, so it is no crash; `ctypes.c_int.from_address(0).value` ends the process. `.venv\Scripts\python.exe` is a launcher that runs the base interpreter, so Mesa DLLs copied beside it are not loaded: load them by full path from a `-p` pytest plugin before Qt asks for `opengl32.dll` and confirm the test reports the software tier. A `crash-dumps-windows` artifact on a green run meant nothing until `1952dca`; now it means a real crash. A full dump is large (1.47 GB from ProcDump, 131 MB from WER) and kept a week.

---

## B24. The navigation test broken by P20 on the runner's canvas

**Problem.** After P20 made the sketch origin pickable (`ccacfc6`, decision 22), `tests/ui/sketch/test_sketch_chunk1.py::test_phase_1_navigation_and_selection_keep_working_inside_a_sketch` failed on the runner in every crashing run (265 to 267) and nowhere else: its click on the body's top face, meant to select nothing inside a sketch, selected the origin.

**Why it is tricky.** After the test's wheel, pan and orbit, `view.top` is a rotation only, no fit (Fusion's ViewCube face, decision 33), and on the runner's smaller canvas (B6) it leaves the 40 mm body about 10 px wide, the top-face point 5.8 px from the sketch origin, inside `PICK_PIXELS`; on Dwayne's canvas the same point is clear of it. P20 touches no GL path, so the failure was the only effect of P20 before the crash test in those runs, which is why the fault session's differential had to separate the two.

**What was tried.** The fault session's differential on the runner (`79420fc`, run 268: the code before P20 passes the test) and the fix in the test, `2c113f1` (run 269, passed the point under ProcDump; run 270 green).

**Proven solution.** `tests/ui/sketch/test_sketch_chunk1.py:573-584`:

```python
    # body elements are not pickable inside a sketch (chunk 2, plan 1.2 departure until
    # Phase 4's Project tool): a click on the body's top face selects nothing. view.top
    # leaves the body about 10 px wide on the runner's canvas, with the top-face point
    # 5.8 px from the sketch origin, which P20 (chunk 5 decision 22) made pickable: runs
    # 265 to 267 selected the origin here. Zoom in on the origin first, so the click lands
    # on the face, clear of the origin, and say so.
    origin_px = canvas.to_device(canvas.project_to_screen(0, 0, 0))
    canvas.scene.zoom_at(origin_px[0], origin_px[1], 8.0)
    settle(qtbot, canvas)
    top = canvas.project_to_screen(20, 10, 10).toPoint()
    clearance = math.dist(top.toTuple(), canvas.project_to_screen(0, 0, 0).toTuple())
    assert clearance > 4 * PICK_PIXELS, f"the top-face click is {clearance:.1f} px from the sketch origin"
```

**Proof.** Runs 269 to 287 green on the runner; `docs/status/phase-2-chunk-5.md`, "Fault session hand-off" (the table's navigation row) and decision 33.

**Pitfalls.** Any test that clicks near the sketch origin now picks it; assert the clearance, as this test does, rather than trusting the layout on one screen. `view.top` is not to be changed to fit (decision 33).

---

## B25. The KB's generated blocks go stale on any edit made after the last `kb_gen` run

**Problem.** Step 0c's commit `b9e2859` renamed the workflow's pytest step and added lines to `.github/workflows/tests.yml` without running `python tools/kb_gen.py`, and run 275 went red on `test_every_committed_block_is_fresh`: the scripts block lists the workflow with its line count (101 before, 116 after). Twice before, a local full run failed the same way: item 5b's registration written into the working tree while `3ac379e`'s run went (two freshness tests failed; the committed tables were fresh for that commit's code), and item 8's edits made after its tables were regenerated (the module map's line counts).

**Why it is tricky.** The `CLAUDE.md` rule names commands, menus, toolbars, shortcuts and aliases, but the blocks also record every script's and module's line count (`render_scripts`, `tools/kb_gen.py:778-784`, lists the workflow by line count; the module map and the test inventory count lines and tests), so any edit of a listed file changes a block, and the test compares the committed tables with the working tree as it is when the test runs.

**What was tried.** `c4606a0` (run 276, green): the scripts block regenerated for `b9e2859`'s tree, as its own commit naming the run; the two commits made locally while run 275 ran (schema 8, the pattern model) were taken out of the history and put back on top of the fix, unchanged but for their regenerated tables (`9a3449b`, `ff129f9`); item 8's run was repeated with the tables regenerated (1433 passed).

**Proven solution.** Two working rules, now memory notes as well: run `python tools/kb_gen.py` before *every* code commit, not only a command change (the diff of `docs/kb` then shows which block moved); and make no code edit in the working tree during a local full run, since the freshness test runs last and reads the tree as it is then. The fix for a red run is its own commit naming the run (`CLAUDE.md`).

**Proof.** Run 276 (40200555706) green, 1378 passed; `docs/status/phase-2-chunk-5.md`, "Session 3c hand-off" ("A process slip, recorded as it happened") and the session 2c and 4 hand-offs' opening paragraphs; `tests/unit/test_kb_gen.py` (`test_every_committed_block_is_fresh`).

**Pitfalls.** A registration added to the tree while a run goes fails that run's last tests even though the commit under test is clean. The generator writes LF (B12), so its diff on a CRLF working copy can look larger than it is; `git diff --stat docs/kb` names the files that really changed.

---

## B26. A small circle drawn as a diamond beside a long line: each curved shape meshed alone, the lines not (run 346)

**Problem.** After a Scale by 1,000,000 a small circle drew as a diamond and a fillet arc as its chord (decision 55's explore pass; decision 77(b)): a 0.5 mm circle beside a 6 m line drew with 5 points. The first fix then made every redisplay of a sketch slower, and run 346 went red on the 400-edge redisplay limit.

**Why it is tricky.** `show_sketch` draws each display style's edges, and the profile fills, as one `AIS_Shape` compound with OCCT's drawer defaults (a deflection relative to the shape's size, 0.001, and 20 degrees, auto-triangulation on). OCCT meshes the compound whole with BRepMesh at a deflection of 0.4 % of its largest side and drops segments shorter than a tenth of that, so a small curve's picture depends on the largest thing drawn in its style. Measured by a scratchpad spike of OCCT's own tessellation call: a 0.5 mm circle drew with 37 points alone, 21 beside a 200 mm line, 9 at 1000 mm and 5, a diamond, from 2000 mm on (the explore pass's 1e6 scale gave a deflection of 400 km); a small fillet arc drew as its chord or a few segments. Nothing fails: the geometry is exact, only its picture is coarse. And meshing more on every redisplay costs time, which the runner's software renderer feels first.

**What was tried.** `5888c48` (session 8e item 1, run 339 green): `scene._mesh_each`, every sketch shape meshed alone with OCCT's default drawer before it joins its style's compound; the compound's own meshing keeps the finer meshes (37 points beside a 100 mm to 100 m line and in the 1e6 case; 800 shapes meshed in 14.8 ms the first time, 0.6 ms again). A second part, the compound's auto-triangulation off, passed the test alone too and was taken out (its stub failed nothing). It meshed straight lines too: the 400-edge figure `tests/ui/sketch/test_sketch_timing.py` appends to `test-output/sketch_redisplay.txt`, read from each run's `screenshots-windows` artifact, went from 18.48 and 19.47 ms in runs 337 and 338 to 31.55 to 34.19 ms in runs 339 to 345 (22.56 in run 341), the margin under the software tier's 60 ms down from about 3 times to 1.8. Run 346 (`9bbe845`, which changes only how three commands register) met a slow runner, its frame 114.96 ms against the usual 43, and went red at 72.63 ms. `10073b8` (run 346's fix): only a shape with a curved edge is meshed alone (`_curved`); a straight edge draws as its two ends at any deflection, and the compound's own meshing gives it that. On this PC, headless: 400 lines meshed in 6.45 ms before, 1.66 ms after; 400 circles 9.53 ms; the test's 400-edge figure on the RTX 3060 Ti 13.52 ms before, against the hardware tier's 15 ms, and 9.54 ms after. Run 347's figure: 25.23 ms. No limit was changed.

**Proven solution.** `jjcad/ui/viewer/scene.py:231-253`:

```python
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
```

`show_sketch` calls it on each style's shapes before `_compound` (`scene.py:593`) and on the profile faces (`scene.py:635`).

**Proof.** `tests/ui/sketch/test_sketch_chunk5_scale.py:174` (`test_a_half_millimetre_circle_and_arc_beside_a_6_m_line_are_drawn_round`: a 0.5 mm circle and a quarter arc of 0.25 mm radius beside a 6 m line at about 254 px per mm; on the screen grab 25 rim points drawn and none of 15 chord points; seen failing first, "22 of the 25 rim points are not drawn", and the chord check shown to bite with the rim check left out, "12 of the 15 chord points are drawn"); `tests/ui/sketch/test_sketch_timing.py:41` (`test_redisplaying_the_active_sketch_per_frame_stays_within_the_spike_limits`: 400 edges built and redisplayed within 15 ms on a GPU and 60 ms on a software renderer, B7, the figure printed and appended every run). Run 339 green with the first fix; run 346 red as above; run 347 (`10073b8`) green.

**Pitfalls.** Read a timing test's figure across runs, not only its pass or fail: here it rose 13 ms three runs before the red one. Do not mesh straight lines alone again, and mesh each shape before `_compound`, not after: the compound keeps a finer mesh made before it is built. A shape already meshed that finely is left as it is, so a repeat costs little (0.6 ms for 800). A test of a coarse picture samples points on the true curve and off it (the rim and the chord) at a zoom where the difference is several pixels.

---

## B27. An unpinned test tool turned a docs-only commit red: pytest 9.2 and `pytest.approx` over nested data (run 329)

**Problem.** Run 329 (`14b48dc`, decisions 70 to 81 recorded, docs only) went red: `tests/unit/sketch/test_curve_types.py::test_two_and_three_fit_points_make_a_spline_too` raised "TypeError: pytest.approx() does not support nested data structures: (0.0, 0.0) at index 0".

**Why it is tricky.** Nothing in the commit touched code. The runner installs the `dev` extra fresh on every run and the extra said `pytest>=8`: run 328's log reads pytest 9.1.1, run 329's pytest 9.2.0, published between the two, which refuses `pytest.approx` over a list of tuples. This PC still had 9.1.1, so the local run passed.

**What was tried.** `c1f88f9` (run 330, green): the assertion compares the fit points' coordinates as one flat list with the same 1e-9 mm tolerance, and this PC's `.venv` took pytest 9.2.0 to match the runner. Dwayne then had the test tools pinned (session 8d's open point (tttttt), decision 86): `7d38d6b` (run 338, green), the versions run 336's log shows.

**Proven solution.** `pyproject.toml:31-32` (the `dev` extra):

```toml
    "pytest==9.2.0",
    "pytest-qt==4.5.0",
```

and `tests/unit/sketch/test_curve_types.py:203`:

```python
        assert [c for i in range(len(fit)) for c in s.point(f"S1.p{i}")] == pytest.approx([float(c) for p in fit for c in p], abs=1e-9)  # flat: pytest 9.2 refuses nested data (run 329)
```

**Proof.** Run 330 green, 1511 passed, with the flat comparison; with the expected coordinates shifted by 1e-6 mm by a stub it fails, so the check still bites (`c1f88f9`'s message). Run 338 green on the pins. The dependency table in [01-architecture.md](01-architecture.md) section 13 regenerates from `pyproject.toml` and reads `pytest==9.2.0`.

**Pitfalls.** An upgrade of pytest or pytest-qt is a deliberate commit of its own (decision 86), run on this PC first. Install with `.venv\Scripts\python.exe -m pip`: the system Python's `pip` can come first on the PATH, and session 8e's first install of the dev extra went there. Compare nested numbers with `pytest.approx` flattened, or element by element. A docs-only commit can still go red: read the failing log (`gh run view <id> --log-failed`) before calling it a flake.

## B28. The golden capture: the canvas host rendered into a 64-bit image, not `canvas.grab()` (spike T2a)

**Problem.** T2's golden images need one capture of the canvas that shows what the user sees (the OpenGL view, the sketch overlay's dimensions and badges, the value boxes and check boxes over the canvas), gives the same pixels every run, and never goes through the screen grab of the canvas-grab fault (B8). The SPEC named `canvas.grab()` as the expected choice (`docs/specs/phase-2-chunk-6.md`, T2, "Expected choice: (1), never (3)").

**Why it is tricky.** The overlay and the widgets over the canvas are children of the canvas *host*, not of the canvas (`jjcad/ui/viewer/sketch_overlay.py`), so `canvas.grab()` renders the canvas's framebuffer and leaves them out. The host's own `grab` shows them but paints every text with ClearType's coloured fringes, where the screen draws the overlay's text (a translucent layer over the GL texture) in greyscale, so its pictures differ from the screen by over a hundred pixels a view. And the tolerance has to be measured, not guessed: a threshold too loose hides a missing badge, too tight makes goldens flap.

**What was tried.** Spike T2a, `tools/spikes/golden_capture.py` (session B3, `bb38e56`; S33): five views (the part at home, a sketch in mixed constraint colours, dimensions, a 3 x 2 pattern with its copy check boxes, the Move/Copy manipulator), each built in 20 fresh windows at the simulated 1024 x 728 screen (canvas 440 x 423) and captured by five methods (`grab`, `host`, `render64`, `framebuffer`, `screen`; `golden_capture.py:7-12, 38`), the differing pixels counted at thresholds 0, 8 and 16 between repeats and between methods (`golden_capture.py:231-272`); then the three canvas-grab fault tests 12 times each by the chosen method under `burn.py`'s load. Measured: `grab` equals `framebuffer` and is 0.47 to 1.35 % of the canvas off the screen grab at 16 (the widgets missing); `host` is 106 to 173 px off (ClearType), and under load it failed `test_the_parameters_table_takes_a_sweep_as_an_angle` 12 of 12 on its grey-glyph count (the arc's blue present each time, so not the fault's symptom); `render64`, the host rendered over the canvas rectangle into a transparent `Format_RGBA64_Premultiplied` image, draws every text greyscale and is at most 6 px (0.003 %) off the screen grab, the fault tests 36 of 36 under load with no trace written. Repeats differed by 0 px even at threshold 0 for every view and method, so T 16, P 0.1 % and A 40 stay at their starting values (the rule: four times the worst repeat or the start, whichever is larger). No stop rule fired. Recorded beside it: no method gives the screen's mix exactly (an opaque widget's text, a value box's, is ClearType on the screen).

**Proven solution.** `tests/ui/golden.py:59-66`:

```python
def capture(canvas) -> QImage:
    """The canvas as the user sees it, as RGB888 (spike T2a's ``render64``)."""
    ratio = canvas.devicePixelRatioF()
    image = QImage(round(canvas.width() * ratio), round(canvas.height() * ratio), QImage.Format.Format_RGBA64_Premultiplied)
    image.setDevicePixelRatio(ratio)
    image.fill(Qt.GlobalColor.transparent)
    canvas.parentWidget().render(image, QPoint(0, 0), QRegion(canvas.geometry()))
    return image.convertToFormat(QImage.Format.Format_RGB888)
```

The comparison's settings and the profile keys, `tools/golden.py:41-46`:

```python
T = 16  # a channel difference above this makes a pixel differ
P = 0.1  # per cent of the region
A = 40  # pixels in one eight-connected cluster
MATCH_KEYS = ("renderer", "screen", "device_pixel_ratio")  # a golden test runs only where these match (D1)
SOFTWARE_RENDERERS = ("llvmpipe", "softpipe", "swrast", "Microsoft Basic Render", "GDI Generic")
VERSION_KEYS = ("gl_version", "qt", "pyside6", "ocp")  # a change here still compares; a failure names it
```

A pixel differs when any channel differs by more than T; an image fails when the differing pixels pass P % of the region or any eight-connected cluster passes A pixels (`tools/golden.py:125-151`; the cluster rule catches a missing badge the percentage would hide: 0.1 % of the 440 x 423 canvas is about 190 pixels). Mesa against NVIDIA is not tolerated, it is excluded: the profile `tests/golden/screen/<name>.json` (`tests/ui/golden.py:98-118`) holds the GL renderer and version strings, the screen size, the pixel ratio, the simulated screen and the Qt, PySide6 and OCP versions, and a golden test runs only where the renderer, the screen and the ratio match (`tools/golden.py:174-182`); on the runner's llvmpipe the 18 are deselected at collection with one line naming both renderers (`tests/ui/golden.py:126-156`). A changed Qt, driver or OCP version still compares, and a failure names the change (`tools/golden.py:185-187`). The window is built for the simulated 1024 x 728 screen whatever the display (`tests/ui/golden.py:160-174`), so the canvas has one size every run.

**Proof.** `tests/unit/test_golden_compare.py:57` (a channel off by 17 counts at T 16, one off by 16 does not), `:65` (0.2 % scattered fails on P), `:73` (a 50-pixel cluster at 0.02 % fails on A), `:81` (a mask hides a difference), `:101` (the profile match and a named version change), `:222` (no golden yet: never on a software renderer); `tests/ui/sketch/test_golden_harness.py:21` (NEW-VIEW, promotion, a pass, then a changed canvas fails with before, after and diff), `:81` (the collection rule); each seen failing against the comparison stubbed to pass, the mask stubbed out and a channel equal to T counted (`bb38e56`'s message). Run 389 green (1707 passed) with the 18 as NEW-VIEW; the 18 approved as one batch (decision 127, `1ab0575`, run 395 green); from session C2's setup gate on, "18 collected and 18 compared, 0 NEW-VIEW" on every local full run, and the runner's ui job "412 with 18 deselected" (run 415; `docs/status/phase-2-chunk-6.md`, the setup gates).

**Pitfalls.** Capture through the *host*, over the canvas's rectangle: `canvas.grab()` and `grabFramebuffer()` miss the overlay, and the host's `grab()` gives ClearType text the screen does not. Never the screen grab (B8). The golden region is the canvas alone, so a value typed into a dock's field is outside it (S34). The pending folder is rewritten every run, so `promote` takes only a picture whose sha256 `review` recorded (`tools/golden.py:217-229`); nothing a test does writes under `tests/golden/screen/`. The offscreen route (a hidden window) is not a shortcut: 4 of 20 sample tests passed, shortcuts never fire on a window that was never active and the canvas came out 31 px taller (S36, decision 126).

## B29. Qt under UI Automation: a widget's AutomationId is its objectName chain, read through comtypes, never pywinauto's input (spike T3a)

**Problem.** The hands-on scripts read Qt controls' text by OCR, which misread selectors and fields (p2c5's steps 14 to 19 failed only on OCR in session 8f). T3 moves those readings to UI Automation, but the layer must never send input past the input guard (B10), and whether Qt 6.12 exposes a usable AutomationId and Name at all had to be measured first (SPEC T3, "still to be measured for Qt 6.12").

**Why it is tricky.** Three things about the environment, none visible from the docs. `.venv\Scripts\python.exe` is a launcher: the window belongs to its child process, so a UI Automation client scoped to the launched pid finds nothing. Importing *any* pywinauto module runs its package `__init__`, which loads `pywinauto.mouse` and `pywinauto.keyboard` (27 modules), so a "read-only" layer built on pywinauto would carry the input functions the SPEC's unit test forbids. And a UI Automation walk is not scoped by default: a popup menu's window holds 2,552 elements and walking it took 1,116 ms, where the main window takes about 40.

**What was tried.** Spike T3a, `tools/spikes/uia_names.py` (three runs on this PC; `4a1343a`; S38): raw UI Automation through pywinauto's `IUIA` with a cache request, run beside p2c5's own steps under the input guard, one table row per control (type, Name, AutomationId, rectangle, the probe's rectangle, the find time; `uia_names.py:112-136`). The first run found nothing (the launcher's pid, S38). Measured: Qt 6.12 gives each widget an AutomationId of its objectName chain from `QApplication` down (`QApplication.MainWindow.StatusBar.status:sketch`; an unnamed widget adds its class name) and a Name from its text (a form field's from its row label); a toolbar button is a Button named by its label; a dropdown is a Window `menu:<id>` holding MenuItems `action:<id>`; the dock title label names the dialog ('Rectangular Pattern', 'Text'); a selector is a CheckBox whose toggle state is its pressed state ('Select' 1, 'X axis' 0); a field an Edit with its value, a combo box its current item, a command-search row a TreeItem; the native file dialog keeps Windows' own ids (1148 the file name, 2 Cancel). A cached walk of the main window took 34 to 58 ms, one find by AutomationId 1 to 11 ms (about 60 in the file dialog); rectangles equal the probe's. Attaching changed nothing: no stderr line, p2c5's step 0 PASS, the window in front unchanged by a read; pywinauto 0.6.9 imports on Python 3.12.10. Wrong first: S40 kept OCR for the status bar's message because "UI Automation gives the StatusBar no Name"; a read-only probe found the StatusBar element named by its current message ('JJ CAD 0.0.1' at launch), so `Run.status_text` reads it by name and OCR stays only for painted text (S43). T3's first review (finding 9) found `controls(within=...)` walking every window and filtering in Python; `dcb1572` scopes the search from the named element (19 controls in `dock:browser` in 9 ms, the whole tree 121 in 33 ms, an absent name none in 7 ms).

**Proven solution.** `tools/handson/uia.py:90-103, 126-139`: comtypes' `UIAutomationCore`, no pywinauto, a cache request for eight properties, and a `within` scope found by UI Automation's own substring condition under the main window first:

```python
class Uia:
    def __init__(self, pid: int) -> None:
        import comtypes.client

        comtypes.client.GetModule("UIAutomationCore.dll")
        from comtypes.gen import UIAutomationClient as client

        self.pid = pid
        self.automation = comtypes.client.CreateObject(client.CUIAutomation, interface=client.IUIAutomation)
        self.request = self.automation.CreateCacheRequest()
        for prop in (BOUNDS, CONTROL_TYPE, NAME, AUTOMATION_ID, CLASS_NAME, OFFSCREEN, VALUE, TOGGLE):
            self.request.AddProperty(prop)
    ...
    def _scope(self, tops: list, within: str):
        condition = self.automation.CreatePropertyConditionEx(AUTOMATION_ID, "." + within, MATCH_SUBSTRING)
        mains = sorted(tops, key=lambda t: not self._control(t).automation_id.endswith("MainWindow"))
        for top in mains:
            try:
                element = top.FindFirstBuildCache(DESCENDANTS, condition, self.request)
                if element and named(self._control(element).automation_id, within):
                    return element
            except Exception:  # noqa: BLE001 - a box or a menu that closed during the search (T3's second review, finding 8)
                continue
        return None
```

A control is "named" when its chain ends with the objectName (`uia.py:63-65`; objectNames may hold dots, `cmd:sketch.line`); the windows come from `EnumWindows` for the window owner's pid (`uia.py:73-87`; `App.window_pid`). The driver reads through `Run.control`, `control_text`, `controls_named` and `control_at` (`tools/handson/driver.py:891-919`); every click stays pyautogui at the found rectangle through `guard_input`.

**Proof.** `tests/unit/test_handson_report.py:78` (`uia.py` imports no pywinauto module, and a fresh interpreter importing it loads none; seen failing with a `STUB` import of `pywinauto.mouse`), `:90` (every attribute `uia.py` reaches is on the reviewed list of reading calls; no `getattr`, no new import), `:68` (the four pins in the `handson` extra); `tests/unit/test_handson_guard.py:943` (the readers by name pick the control the probe points at; `status_text` reads the StatusBar's Name, `tab_names` the TabItems not the bar); `tests/ui/test_handson_names.py:14, 23, 44` (the names the spike asked for, open point 17). On the real app with nobody at the PC: p2c5 `--steps 14` read 'Select', '1 selected', '2 selected' by name and FAIL against a `STUB` leaving the selector unpressed (`4a1343a`); p2c4 step 12 read the Command panel's title 'Text' and the Text dialog's fields; p2c5 in full 20 of 20 steps PASS in 14.0 min against about 15 before; the second `--all` run, p2c5's 270 views PASS against their goldens (`docs/status/phase-2-chunk-6.md`, session C2's and C4's hand-offs).

**Pitfalls.** Scope to the window owner's pid, not the launcher's. Do not import pywinauto in the read-only layer; it stays pinned for the spike only (S39). Search a scope from its own element, never walk a popup's window and filter after. A read-only layer through comtypes and user32 can still act (Invoke, SetValue, SetFocus, SendInput), so the allowed-calls test lists what it may reach and a new call fails until a review adds it. No `setAccessibleName`: it would replace the very text the script reads (SPEC T3). Another JJ CAD on the PC must not be taken for the app: ownership is by process and title, the processes those started after the launcher (S51, S52). Text painted by QPainter or on the GL canvas (dimension labels, badges, the marking menu, a Text entity's letters) has no element and stays OCR (S44).

## B30. The push hook on Windows: exec form with no shell, the `Bash|PowerShell` matcher, fail-closed for a push only

**Problem.** Decision 100's push rule (one commit per push, by sha, after its local gate; no push on a red branch until its fix) was a working rule only, and a two-commit push had given the first commit no run (the memory note). B2 makes it a `PreToolUse` hook that blocks a `git push` the gate has not passed, and the hook must fire for every shell tool this PC's sessions push through, cost nothing on every other command, and never block ordinary work when it breaks.

**Why it is tricky.** The plan's hook was a shell string, `"$CLAUDE_PROJECT_DIR/.venv/Scripts/python.exe" ".../push_gate.py"`, to run under Git Bash (installed here but not on the PATH), with a `"shell": "powershell"` fallback and `&` call syntax if the live test showed PowerShell instead (`docs/research/test-harness-plan.md:67`; the SPEC's B2 text, `docs/specs/phase-2-chunk-6.md:82-101`): two shells, two quoting rules (B12) and a path placeholder each expands differently. The prompt's text named the matcher `Bash`, and this PC's sessions push through the PowerShell tool, so half the pushes would have gone ungated (the plan's open point 9, `test-harness-plan.md:321`). A hook that reads the command text sees it before the shell expands it, so `git push origin $sha:refs/heads/x` names no commit the hook can find. And a hook that exits 2 on its own fault would block every shell command the moment `gh` or git misbehaves.

**What was tried.** Decision 108 corrected B2 before the build: every hook in exec form, `command` the `.venv`'s `python.exe` and `args` the script, so no shell is involved, with `"onFailure": "block"` (`test-harness-plan.md:338`; S10). The hooks reference (read 2026-10-29) says exec form resolves `command` as an executable and substitutes `${CLAUDE_PROJECT_DIR}` into `command` and each `args` element as plain strings, that `onFailure` needs Claude Code 2.1.295 or later (this PC's 2.1.309), and to match `Bash|PowerShell` in hooks that inspect shell commands; hook edits apply to the running session, so the live proof ran in session A (S10). `dff0752` was committed before its gate on purpose: the first push, through the PowerShell tool, was blocked with the hook's sentence; `python tools/gate.py quick` ran on exactly that tree and the same push went (`docs/status/phase-2-chunk-6.md`, session A's hand-off). That gate run found the gate's own defect: pytest's `-q` prints "81 passed in 27.38s" without the `=` borders, the summary pattern missed it and the record said 0 passed (`6bdecd3`, run 366 green). Cost on a command with no push: 69 ms median, 72 at most, over ten starts (S10).

**Proven solution.** `.claude/settings.json:22-32`:

```json
    "PreToolUse": [
      {
        "matcher": "Bash|PowerShell",
        "hooks": [
          {
            "type": "command",
            "command": "${CLAUDE_PROJECT_DIR}/.venv/Scripts/python.exe",
            "args": ["${CLAUDE_PROJECT_DIR}/tools/hooks/push_gate.py"],
            "timeout": 60,
            "onFailure": "block"
          },
```

`tools/hooks/push_gate.py:280-301`, fail-closed only once a push is found:

```python
def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        command = (payload.get("tool_input") or {}).get("command") or ""
        push = find_push(command)
    except Exception:
        return 0
    if push is None:
        return 0
    try:
        start = Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd())
        if push.repo:
            start = (Path(payload.get("cwd") or start) / push.repo).resolve()
        root = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=start, capture_output=True, text=True, check=True).stdout.strip())
        message = decide(command, GitRepo(root), warn=lambda text: print(text, file=sys.stderr))
    except Exception as exc:
        print(f"push_gate: the push could not be checked ({type(exc).__name__}: {exc}); fix that, then push again.", file=sys.stderr)
        return 2
    if message:
        print(f"push_gate: {message}", file=sys.stderr)
        return 2
    return 0
```

`find_push` splits the command at `;`, `&&`, `||`, `|` and new lines outside quotes, skips `&`, `call` and `exec`, takes `git` after any `-C path` or `-c key=value`, and treats `2>&1` and `> file` as redirections, not refspecs (`push_gate.py:55-133`). A refspec naming a shell variable is blocked asking for the sha itself (`push_gate.py:214`). The six checks are `_check_push` (`push_gate.py:235-277`): a gate record for the pushed tree (`full` for `main`), a clean tree, one commit ahead, the red-run stop (a fix naming "run N" on the branch or in this commit; `gh` unreachable warns and lets a branch push go, blocks a push to `main`), a green run before a merge, no force push or remote delete ("ask Dwayne").

**Proof.** `tests/unit/test_push_gate.py:97-160` on a stand-in repository: `:97` a quoted "git push" inside a commit message is not a push; `:102` no record blocked, a record on a clean tree passes; `:109` a dirty tree, two commits, `-f`, `--force`, `--force-with-lease`, `+sha`, `--delete` and `:branch` each blocked; `:122` a red run blocks until a commit naming it; `:134` `main` needs `full` and a green run, and `gh` down blocks there; `:148` a push after `git commit -F msg.txt &&` (Bash), after `; ... 2>&1 | Out-String` (PowerShell) and behind `git -C path -c key=value` is found; `:155` `gh` down lets a branch push go with a warning. Seen failing against `decide` returning None for every command (6 of 7 failed) and against the splitter keeping only the first command of a chain (`dff0752`'s message). Live: the push of `dff0752` blocked then allowed (run 365 green); the commit hook beside it refused a step 0 command in session B2 (S24), proof the entries load in a running session.

**Pitfalls.** Exec form: a shell string would need Git Bash's or PowerShell's quoting and neither is on every path. Match both shell tools. Write the sha itself in the push command, never `$sha`. Fail closed only after a push is found: an error before that exits 0, so a broken hook never blocks ordinary work, and an error after it names itself. A push to `main` is a fast-forward of several commits, each already pushed and run on its chunk branch, so there the rule is "every commit already on origin", not "one ahead" (S11). The gate's record is keyed by the tested *tree*, so a commit made from the gated files matches it, and any edit after the gate (a new file too) needs the gate again (B5's edit guard, decision 114). Two hooks on one matcher are written one at a time, the push gate first, so a hook that cannot start never blocks the shell and the edit tools at once (S10).

## B31. Test selection for `gate.py quick`: the file-to-test map kept, pytest-testmon dropped (its tracing turned a timing test red)

**Since chunk 6b item N2.** Every UI test builds the whole window, so the map reached every UI test from almost any module, and `quick`'s base was the whole chunk. `tools/gate_reach.py` now cuts the map's list to the test files that ran the changed functions, recorded on every `gate.py full` by `sys.monitoring`'s function-start event, switched off once seen and on again at the next file, so a test pays per function per file, with none of testmon's line tracing. Do not sample the widely run functions to go faster: a sample read 1.1 minutes a commit and let two of five planted regressions through. Do not trust the record past what it saw: an exact cut read 3.9 but failed open, so what the record cannot place, a constant, a field default, a memoised function, goes to the import map, 6.1 minutes (S11, S13). E11's workers: the recorder hears `subprocess.Popen` alone.

**Problem.** `gate.py quick` (B1) runs "the tests the change can reach" before every mid-session push, and the plan's first choice was pytest-testmon 2.2.0 (coverage-based selection), kept only if reliable beside the trace plugin, OCCT and Qt (decision 102; `docs/specs/phase-2-chunk-6.md`, B1, "Which tests a change can reach"), else a file-to-test map, `tools/gate_map.py`.

**Why it is tricky.** testmon selects by coverage, which means `sys.settrace` on every test, and the suite has timing tests with hardware-tier limits (B7): tracing slows the measured code, not only the harness. Its measurement protocol also had a trap: the measuring script passed `-p no:cacheprovider` (as every run here does) and testmon 2.2.0 then stops with `KeyError: 'lf'`, so no database was built. A static map, on the other hand, has to follow more than `import` lines: a conftest fixture's imports count only for the tests that ask for it, plugins are loaded by name (`"jjcad.plugins.sketch"`, `f"jjcad.plugins.{name}"`), `discover_builtin` reaches every plugin, and data files, assets and scripts run as subprocesses are imported by nothing.

**What was tried.** Session A, S1: measurement (1), the traced full run with `--testmon` at `ffa45ae` (coverage 7.17.0): 1 failed, 1535 passed in 432.30 s, 5 % over the plain traced run's 411.81 s at `fb9e3c5` the same morning (within the 20 % ceiling), but `tests/ui/sketch/test_sketch_timing.py::test_redisplaying_the_active_sketch_per_frame_stays_within_the_spike_limits` failed: "400 edges: build+redisplay 17.22 ms" against the hardware tier's 15 ms, under the tracing (the plain run passed it). A gate level with testmon could never pass on this PC, whatever its selection, so it failed decision 102's "reliable" and the five-commit replay (measurement 2, about 70 minutes of Dwayne's desktop) was not run again after its `KeyError` stop. The map was checked against the same five chunk 5 fix commits instead (`433269d`, `fb87a44`, `e4b82fc`, `aa8af0f`, `10073b8`), each tree extracted with `git archive`: the test files each commit added or changed (seen failing first against the fix) and, for `10073b8`, the timing test run 346 turned red are all among the files its code changes reach. pytest-xdist 3.8.0 was measured and dropped too (S2): the headless tier 79.5 to 80.0 s serial, 42.3 to 42.9 s with `-n 8`, but the solver figures rose from 71.3 % of their 50 ms limit to 89.7 %, past the plan's 70 % ceiling. Both uninstalled, nothing pinned. Dwayne confirmed as decisions 112 and 113.

**Proven solution.** `tools/gate.py:372-389`, `quick` selects through the map, its list cut since N2 by `gate_reach.narrowed`, and runs the full level when a change reaches the whole suite (S6):

```python
    if select is None:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from gate_map import ImportMap, reachable
        from gate_reach import narrowed

        imports = ImportMap(repo)
        reached, cut_notes = narrowed(repo, base, changed, lambda r, c: reachable(r, c, imports))
    else:
        reached = select(repo, changed)
    if reached is None:
        if not static_check(repo, base):  # the full level does not run them, so they run here first (B9)
            print("quick: FAILED (the static checks): the full level was not started; no record written.")
            log_run(repo, "quick", False, 0, 0.0, "the static checks failed")
            return 1
        print("quick: the change reaches the whole suite (pyproject.toml, .github or tests/conftest.py): the full level runs instead, and its record stands for quick")
        return full(repo, runner=runner, wait=wait, desktop=desktop)
    with run_lock(repo, "quick"):
        return code_quick(repo, base, changed, reached, runner, cut_notes, wait=wait, desktop=desktop)
```

`tools/gate_map.py:178-210`, the rules in order (the whole suite, docs, assets, golden data, a conftest, a test module, then imports):

```python
def reachable(repo: Path, changed: list[str], imports: ImportMap | None = None) -> list[str] | None:
    """The test files (repo paths) the changed files can reach; None when a change reaches the whole suite. ``imports``:
    a map already read, for a caller that asks about one file at a time."""
    imports = imports or ImportMap(repo)
    tests = {name: imports.files[name] for name in imports.test_modules()}
    ...
    for rel in changed:
        rel = rel.replace("\\", "/")
        if rel in ("pyproject.toml", "tests/conftest.py") or rel.startswith(".github/"):
            return None
        if rel.endswith(".md") or rel.startswith("docs/"):
            continue
        ...
        if rel.startswith("jjcad/ui/assets/"):
            selected.update(n for n in tests if n.startswith("tests.ui."))
            continue
        if rel.startswith("tests/golden/") and not rel.endswith(".py"):
            selected.update(n for n in tests if n.startswith("tests.golden."))
            continue
        ...
        if name:
            hits = {t for t in tests if name in imports.reach(t)}
```

`ImportMap.reach` (`gate_map.py:130-155`) is a test module's import closure plus each conftest above it and the imports of every fixture it asks for (through other fixtures, `usefixtures`, `autouse`; `qtbot` asks for `qapp_args`). `code_quick` (`gate.py:407-444`) adds every changed test file and the smoke set `tools/gate_smoke.txt`, runs a changed UI test again at 1024x728, and gives the random-order test one seed when the change does not reach it (S4).

**Proof.** `tests/unit/test_gate.py:109` (a changed module selects the test importing it and the smoke set, and not a test that cannot reach it; seen failing against `reachable` returning `[]`), `:98` (docs-only against a `.py` change; seen failing against `is_docs_only` returning True), `tests/unit/test_tiers.py:44, 54` (the tiers by folder); `50f3a0b`'s message, run 363 green (1543 passed). Measured reach on that tree: `tests/unit/test_units.py`'s module 4 test files; a change to the sketch plugin, `jjcad/ui/theme.py`, `jjcad/ui/viewer/scene.py` or `jjcad/core/sketch` reaches 83 to 127 of the 140 test files (S1).

**Since item M-R25** (decision 549 (b)) pytest-xdist 3.8.0 is pinned and used where it was dropped: what failed it then was a timing test beside seven busy workers, so `tools/gate.py`'s `run_tests` makes two pytest runs, the headless tests not marked `timing` across eight workers and, once they have ended, the headless timing tests and then the UI tests in one process. What it took: a plugin runs in every worker, so each file a plugin writes is a worker's own, joined by the main process (`tools/gate_reach.py`'s `union`; a merge that keeps one worker's set loses the functions of a test file two workers shared), or the main process's alone (the durations); `--dist load`, which hands tests out in the suite's order, and never `worksteal`, so a function a file runs first in one process (a cache filled, a lazy import) is still run first by it on its worker; a worker's standard output goes nowhere (execnet's channel has its place), and it is told from a process its test started by execnet's start line, since the child inherits `PYTEST_XDIST_WORKER`; a judged gate's start-up hook takes its settings out of the environment, so the main process puts them back for each worker as it starts (`tools/gate_judged.py`); and a job's whole memory needs a limit of its own. It also showed `test_occt_written_inch_file_is_scaled_to_mm` had passed only after another STEP test in its process: OCCT drops `write.step.unit` until the first STEP writer or reader is made.

**Pitfalls.** Any coverage-tracing or parallel tool is measured against the timing tests' figures before it is kept, not only against its count: both candidates passed the count and failed the figures. A product-code change reaches most of the suite, so `quick` after one is near a full run; decision 113 reopens selection if `quick` averages over 5 minutes in chunk 6's DXF and SVG work (for example testmon with the timing tests run outside it), and the progress log records every gate run's level and minutes. A new kind of data file or a script run as a subprocess needs a rule, or the text search for its file name (`gate_map.py:211-216`) is what finds it. `pyproject.toml`, `.github/**` and `tests/conftest.py` mean the full level, which opens windows for about 7 minutes (S6). `.testmondata` is not in `.gitignore` because nothing writes it.

---

## B32. A value box's caption swallowed the click below the cursor (p2c6's notch lost twice)

**Problem.** `tools/handson/p2c6.py`'s second and third real-input runs lost the card holder's thumb notch: the click on the notch's lower corner and the tangent-arc drag after it never reached the canvas (`.gate/session-m7-report.md`, 2026-11-02).

**Why it is tricky.** A create tool's Length and Angle boxes stand 26 px right of the cursor "so the pointer never sits over them" (`OFFSET_X`, `jjcad/plugins/sketch/tool_boxes.py:40`), but each box's caption stands left of its box (`jjcad/ui/value_box.py:114`), so the captions cover the cursor's own column 8 to 54 px below it. A pointer moving down faster than the boxes follow (pyautogui's 11 px steps, a hand's quick move) comes to rest on a caption: the canvas gets no more moves, the boxes stop following, and the next click goes to the label. The notch's lower corner, 10 mm (46 px) below the last point, fell on the Angle caption (`c5d138f`'s message). No UI test could see it: the tests' `click` helper sends its event to the canvas widget itself (`qtbot.mouseClick(canvas, ...)`, `tests/ui/sketch/conftest.py:130-133`), so a widget lying over the canvas never takes it (the memory note "Real input differs from QTest").

**What was tried.** p2c6's earlier runs (none counted): the first found the notch under the ViewCube, which covers the canvas's top right corner, and a dimension text placed on its own badge (the card holder moved left of the origin and the texts placed clear of badges, S144); the second and third lost the notch to the Angle caption. `c5d138f` (run 500 green; the quick gate 756 passed) made the caption transparent for mouse events, a defect against the boxes' own rule and reference 5.1 (a click on the canvas places the point), not a behaviour choice (S145). X9's review read the fix and its window-routed test: PASS (S146).

**Proven solution.** `jjcad/ui/value_box.py:59-63`; the box itself keeps its clicks:

```python
        self.caption = QLabel(parent)  # the field's name to the left of the box ("Length"), for a tool's boxes
        self.caption.setObjectName("value_box_caption")
        # the caption covers the cursor's own column below it (left of the box): a click there is the canvas's (X9, p2c6)
        self.caption.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.caption.hide()
```

The sketch overlay and the rubber band carry the same attribute (`jjcad/ui/viewer/sketch_overlay.py:30`, `jjcad/ui/viewer/rubber_band.py:26`).

**Proof.** `tests/ui/sketch/test_sketch_chunk3_tool_boxes.py:424` (`test_a_click_on_a_box_caption_reaches_the_canvas_so_a_short_line_drawn_straight_down_ends_where_clicked`), the click sent through the window so Qt routes it to the widget under the point as the OS does, lines 436-441:

```python
    captions = [w.caption for w in open_boxes(window).values() if w.caption.isVisible()]
    assert len(captions) == 2, "the Length and Angle boxes show their captions"
    caption = max(captions, key=lambda c: c.mapTo(window, c.rect().center()).y())  # Angle, the lower one
    target = caption.mapTo(window, caption.rect().center())
    assert canvas.rect().contains(canvas.mapFrom(window, target))
    QTest.mouseClick(window.windowHandle(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, target)
```

Written before the fix and seen failing on the tree without it: "AssertionError: the click on the caption placed no line end ... where 0 = len([])"; with the fix the line ends within 3 px of the click. The run that counts, p2c6 by real input on 2026-11-02 (`handson_out/p2c6/REPORT.md`; `1c171c5`'s message): 6 PASS, 0 FAIL, 3 NEEDS-HUMAN.

**Pitfalls.** A widget shown over the canvas near the cursor (a caption, a hint, an overlay) is transparent for mouse events unless it takes clicks itself, and its place is checked against the cursor's path as well as the cursor's point. A test of a click that could land on a child widget sends the event to `window.windowHandle()`, never to the canvas, or Qt never routes it. Replay a hands-on sequence in QTest with real input's timing before a real-input run (the memory note "Real input differs from QTest"); a hands-on script's fast moves find what a hand's quick move does.

---

## B33. One wall-clock sample judged a timing test: runs 460, 464 and 485, and the faster of two timings (decision 168)

**Problem.** Three headless runs went red on commits that did not touch the code they timed. Run 460 (`d5beb39`, docs only): `tests/unit/sketch/test_snaps.py::test_snap_timing_stays_within_the_spike_limits[400]`, "a move 0.195 ms median, 11.896 ms worst (limit 8), runner tier". Run 464 (`4b1b733`): solver case 174, "probe=250.68 ms ... (runner tier, limits 250 ms)". Run 485 (`6bfcf61`, X6, no solver code): solver case 169, "probe=649.88 ms" against the runner's 500 ms (`STATUS.md`, "Runs").

**Why it is tricky.** B7's better of two passes had reached the UI gestures, but not every timing test: the snap test asserted the slowest of 300 single samples, and each solver case timed one solve and one probe. The probe's 50 ms budget is itself wall-clock (A4), so a pause inside it stops the probe and reports it incomplete: an assert on the probe's result is a timing assert too. Two causes look alike in the log and need opposite fixes: run 464 drew a machine about 2.2 times slower over all 80 recorded cases, where a best of two cannot help; run 485's runner matched run 484 case by case (median ratio 1.00) with one case jumping from 79.04 to 649.88 ms, a single pause. Only the run's `headless-output-windows` artifact (`sketch_solve.txt`) compared against the previous run's tells them apart. And a second pass that reuses what the first built (the curves `SnapContext.curve2d` makes on demand) hides a slowdown in building it.

**What was tried.** Run 411 (`cd3aa3f`, goldens only) had already failed the redisplay test judged on one pass's median; `8328d32` kept the better of two passes (run 415 green). Run 460 (41240955494): `fdd2b01` (red-run fix session F1; S113, S114, run 461 green) swept every `perf_counter` use under `tests/` (24 files) for an assert on the slowest of many samples, found the snap test alone, and timed its 300 queries twice, each pass on a fresh context, each query's faster time kept; checked with stubs on both tiers: a single 25 ms pause on the 90th query failed the old assert (25.154 ms against 2 ms) and passed the new (0.222 ms worst of the faster passes, 25.139 ms the slowest single query), and every query 10 ms slower failed the new one (10.244 ms against 2 ms). Run 464 (41251457052): `39f0616` (S117, run 465 green) raised the runner's probe tier from 250 to 500 ms, ten times the PC's 50, the PC tier and the solve's 250 ms unchanged. Run 485 (41322078381): `9fe3249` (S133, run 486 green) solves each case twice on a fresh backend and keeps the faster, reproduced first with a scratch pytest plugin pausing the first probe 0.6 s at the runner tier ("probe=626.85 ms", failed; with the fix "total=26.61 ms, the faster of 2 (the slower 627.82 ms)", passed). Dwayne's decision 168 (2026-11-01) made it the standing rule, and `9394475` (S136, test-only, run 491 green) converted every timing test still on one sample.

**Proven solution.** The rule, `CLAUDE.md`'s Tests rule: "timing tests only for what could stall, each judging the faster of two timings of the same work (each query or case timed twice, the slowest single sample printed), never one wall-clock sample (decision 168)". The snap timing, `tests/unit/sketch/test_snaps.py:347-357`:

```python
    passes = []
    for _ in range(2):  # the same 300 queries twice: each query keeps its faster time (run 460, as run 160)
        fresh = build_context(sketch)  # each pass on a fresh context: its curves are made on demand (curve2d)
        times = []
        for query in queries:
            start = time.perf_counter()
            find(fresh, query)
            times.append(time.perf_counter() - start)
        passes.append(times)
    best = sorted(min(pair) for pair in zip(*passes))
    worst, raw = best[-1], max(max(p) for p in passes)
```

The solver cases, `tests/unit/sketch/test_solver_cases.py:260-272`, with the tiers at `:43-45`:

```python
    # Run 485 (41322078381): one pause of the shared runner made case 169's probe 650 ms against its 79 ms on run 484,
    # while every other case ran at its usual speed (the two runs' sketch_solve.txt, median ratio 1.0), and the probe
    # stopped at its budget. Each case is solved twice, each time on a fresh backend, and the faster kept: run 160's
    # method for the snap timing (fdd2b01, S113); the slower total is printed too (S133).
    runs = []
    for _attempt in range(2):
        backend = create_backend()
        load_case(backend, case)
        t0 = time.perf_counter()
        result = backend.solve(probe_budget_s=MAX_PROBE_S)
        runs.append((time.perf_counter() - t0, backend, result))
    runs.sort(key=lambda run: run[0])
    (elapsed, backend, result), slower = runs[0], runs[1][0]
```

```python
RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
MAX_SOLVE_S = 0.250 if RUNNER else 0.050  # ROADMAP: a fully constrained sketch solves in under 50 ms (on a PC)
MAX_PROBE_S = 0.500 if RUNNER else 0.050  # the constrained-flag probe on these small sketches
```

A test that asserts the probe's result judges the faster of two solves, `tests/unit/sketch/test_pieces.py:29-39`:

```python
def faster_of_two(sketch: Sketch, times: list[float] | None = None, write: bool = False):
    """``solve_sketch`` run twice and the faster run's report: its probe's 50 ms budget is wall-clock, so a report is
    judged on the faster of two runs, never one (decision 168); each run's seconds go to ``times`` when given."""
    runs = []
    for _ in range(2):
        t0 = time.perf_counter()
        report = solve_sketch(sketch, write=write)
        runs.append((time.perf_counter() - t0, report))
    if times is not None:
        times.extend(t for t, _report in runs)
    return min(runs, key=lambda run: run[0])[1]
```

**Proof.** Runs 461, 465, 486 and 491 green (`docs/status/phase-2-chunk-6.md`, the session tables; `STATUS.md`, "Runs"); the stub results above, from S114 and S133. S136 lists every test converted: the fully constrained probe, the parameter change on 50 and 400 segments, the text plate's build, the drag's moves, the benchmark mesh, the modify tools in random order, the box drag, the mid-drag frames and the dimension paint, with the best-of-N tests that printed no slower sample now printing it.

**Pitfalls.** The faster of two absorbs a pause, not a slow machine: a whole job on a slower runner needs a tier, chosen from the run's recorded figures compared case by case with the last green run's, never from the failing sample alone (run 464). Each pass on fresh state (a fresh `build_context`, a fresh backend), or the second pass reuses the first's work (S114). A budget inside the code under test, such as the probe's 50 ms, makes its result a timing assert (S136). Deadlines a timer must meet stay single (the layout written within 4 s of a dock close, the modal watchdog within 3 s, a hung STEP worker stopped within 20 s and a cancel within 15 s; S136). The doubling costs time: the modify tools' random-order test runs each seed twice, about 25 s more a full run (S136). A red timing run on a commit that touched no code is still a red run: its own fix commit naming the run (decision 100), and a rerun is not evidence.

---

## B34. The runner is not this PC: no git identity (run 438) and a checkout `docs/streams.md` does not name (run 456)

**Problem.** Two headless runs went red on tests the local gate had passed. Run 438 (41201683279, `55b6953`, B11): `tests/unit/test_stream.py::test_merge_rebases_the_side_and_stages_it_as_one_change_then_rejoin_moves_the_branch`, StreamError "rebasing side-branch on chunk stopped at a conflict" (1 failed, 1411 passed). Run 456 (41234500531, `8c812f7`, M-E): `tests/unit/test_session_brief.py::test_the_hook_is_registered_at_session_start_in_exec_form_with_the_venv_s_python` (1 failed, 1444 passed in 265.31 s).

**Why it is tricky.** Every local gate level runs on Dwayne's PC, whose global git config holds an identity and whose checkout is the folder `docs/streams.md` names, so both tests passed here. Run 438: the fixture's helper passes `-c user.name=... -c user.email=...` on each of its own git calls (`tests/unit/test_stream.py:46-48`), but `tools/stream.py`'s merge runs `git rebase` itself, which commits and needs an identity the `-c` options never reach; and the tool read the failed rebase as a conflict, so its message pointed away from the cause. Run 456: the test ran the real `tools/session_brief.py` on the real checkout and asserted "WHERE YOU RUN (tools/stream.py where): main checkout", which `stream.py where` gives only in `C:\Users\dwayn\Documents\jjcad`; on the runner's `D:\a\jjcad\jjcad` it says the folder "belongs to a checkout at ..., not the main checkout ... names ...: a clone or a copy, STOP" (`tools/stream.py:136`), which is right there and in a side-stream worktree too.

**What was tried.** Run 438: reproduced here first with `GIT_CONFIG_GLOBAL` at an empty file and `GIT_CONFIG_NOSYSTEM=1` (1 failed, 6 passed); `8ab110a` (test only, run 439 green) gives the test repository its own identity, 7 passed under the same environment; B11's review listed it as minor 1 (S92), and B11's review round `cac7099` (run 440 green) made a stopped rebase name git's own first line instead of "at a conflict". Run 456: M-E's reviewer named the assertion as its one blocker before the run finished (S111); `cd211d0` (run 457 green), its own commit naming the run, asserts the where line's prefix and keeps the wording tested on a temporary repository; the second review round, on the fix alone, passed.

**Proven solution.** The test repository carries the identity, which its worktrees share, `tests/unit/test_stream.py:56-69`:

```python
@pytest.fixture
def repo(tmp_path) -> Path:
    main = tmp_path / "jjcad"
    write(main / "docs" / "streams.md", TABLE.format(main=main.resolve()))
    write(main / ".gitignore", ".claude/settings.local.json\n/.tmp/\n.gate/\n")
    write(main / "README.md", "main\n")
    git(main, "init", "-q", "-b", "chunk")
    # the repository's own identity, which its worktrees share: the runner has no global one, and stream.py's rebase
    # commits (run 438)
    git(main, "config", "user.name", "t")
    git(main, "config", "user.email", "t@example.invalid")
    git(main, "add", "-A")
    git(main, "commit", "-q", "-m", "start")
    return main
```

The real tool on the real checkout asserts only what holds on every checkout, `tests/unit/test_session_brief.py:212-215`:

```python
    context = json.loads(proc.stdout)["hookSpecificOutput"]["additionalContext"]
    # the where line's prefix only: on the hosted runner (D:\a\jjcad\jjcad) and in a side-stream worktree the line is
    # not "main checkout ..." (run 456); that wording is tested on the temporary repository above
    assert "Branch " in context and "WHERE YOU RUN (tools/stream.py where): " in context and "Items (docs/progress/items.json):" in context
```

A stopped rebase says why, `tools/stream.py:216-222`:

```python
    rebase = git(["rebase", main_branch], folder)
    if rebase.returncode:
        git(["rebase", "--abort"], folder)
        why = ((rebase.stdout + rebase.stderr).strip().splitlines() or ["no output"])[0]
        raise StreamError(
            f"rebasing {stream.branch} on {main_branch} stopped ({why}) and was taken back: the stream's session rebases and resolves it, then merge again"
        )
```

**Proof.** Runs 439 and 457 green (`STATUS.md`, "Runs"); `8ab110a`'s message (the runner's environment reproduced, 1 failed then 7 passed); `tests/unit/test_session_brief.py:114` keeps the "main checkout ... on work" wording tested on a temporary repository (`:118`).

**Pitfalls.** A test whose tool runs a git command that commits (a rebase, a merge, a commit) sets `user.name` and `user.email` in its temporary repository's config, not as `-c` options on the test's own calls (the memory note "The runner has no git identity"); reproduce the runner by setting `GIT_CONFIG_GLOBAL` to an empty file and `GIT_CONFIG_NOSYSTEM` to 1 in the test's own environment (`monkeypatch.setenv`) before pushing, never in a shell command, which the Claude hooks refuse since item M-R31's amendment (decision 577). A test of a real tool on the real checkout asserts only what holds on the runner's `D:\a\jjcad\jjcad` and in a side-stream worktree as well as here; the wording belongs to a test on a temporary repository. A tool's error names git's own message, or the red run points at the wrong cause. The local full gate is not the runner: a red run there is a red run (decision 100), fixed in its own commit naming the run.
