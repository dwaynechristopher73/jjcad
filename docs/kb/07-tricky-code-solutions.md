# Tricky code, proven solutions: the index

**Who this is for:** every Claude Code session, before it writes code; Dwayne, when a report names a problem that has been solved before.
**Read this when:** `CLAUDE.md` says to: at session start after [INDEX.md](INDEX.md), always before writing code. Then open only the part that covers your area.

Back to [INDEX.md](INDEX.md). The two parts: [07-tricky-code-solutions-a.md](07-tricky-code-solutions-a.md) (the solver, the geometry and the core model) and [07-tricky-code-solutions-b.md](07-tricky-code-solutions-b.md) (the UI, the tests and the tooling). Related: [09-testing-and-verification.md](09-testing-and-verification.md), [05-scripts-and-tools.md](05-scripts-and-tools.md), [UPDATE.md](UPDATE.md) step 3 (adding a chunk's entries).

## What this library is

One entry per problem that took more than one commit, a red Actions run, a spike or a hands-on finding to solve, mined from `git log --stat`, `STATUS.md` and its archives under `docs/status/` (the decisions, the known issues, every red or cancelled run), the spikes in `tools/spikes/`, the tests and the local hands-on reports, read at `main @ 55ad577` (2026-10-23). It exists so that the next session does not solve the same problem again, or undo a fix that looks odd out of context. Every entry is **BUILT** and proven unless its heading says **OPEN** (one does: the canvas-grab fault, B8).

## How an entry is laid out

Each entry has the same six headings, in this order. **Problem**: one line. **Why it is tricky**: the mechanism, what the library or the system does that is not obvious. **What was tried**: the commits by their sha and the Actions runs by their number. **Proven solution**: the code as it stands, copied from the repository with its path and lines (or written and run in the session with its output shown). **Proof**: the test with its line, the run, or the hands-on report by its local path and date. **Pitfalls**: what breaks it again. A new entry (at a chunk close-out, [UPDATE.md](UPDATE.md) step 3) goes into part A or part B in that format, and gets its line in the tables below.

## Part A: the solver, the geometry and the core model

| # | Entry |
|---|---|
| [A1](07-tricky-code-solutions-a.md#a1-tangency-at-a-shared-point-the-distance-form-is-degenerate-there) | Tangency at a shared point uses the angle-via-point form: the distance form is degenerate there and PlaneGCS calls it redundant |
| [A2](07-tricky-code-solutions-a.md#a2-computed-angles-and-pairings-and-the-degeneracy-check-after-a-solve) | Angles and pairings are read from the geometry, never assumed, and a solved result is checked for degeneracy (a collapsed line is a conflict) |
| [A3](07-tricky-code-solutions-a.md#a3-redundancy-and-the-dof-diagnose-at-the-solution-judge-by-the-dof-not-the-id) | Redundancy shows only at the solution and PlaneGCS names one member of a group: diagnose after the solve, judge by the DOF, not the ID |
| [A4](07-tricky-code-solutions-a.md#a4-which-curves-are-constrained-the-set-splitting-probe-with-a-time-budget) | Which curves are constrained: the set-splitting probe with a time budget (the per-parameter probe took 31 s at 400 lines) |
| [A5](07-tricky-code-solutions-a.md#a5-fixed-geometry-held-as-solver-constants-exploded-text-in-7-ms-not-351) | Fixed geometry nothing else refers to is held as solver constants (exploded text in 7 ms, not 351); holding everything hid conflicts |
| [A6](07-tricky-code-solutions-a.md#a6-direct-drag-the-pinned-hybrid-and-the-residual-check) | Direct drag: pin the dragged point, fall back to a plain solve, and judge a solve without a diagnosis by its residuals |
| [A7](07-tricky-code-solutions-a.md#a7-driven-dimensions-stay-out-of-the-solver-the-value-only-solve-path) | Driven dimensions are measured in core, never loaded into the solver; a value change solves without a diagnosis or a probe |
| [A8](07-tricky-code-solutions-a.md#a8-splines-in-planegcs-the-form-the-periodic-start-held-fit-points-the-handle-knot) | Splines: the B-spline form with fit points held on the curve, the start on fit point 0, the other fit points pinned in a drag, the handle knot |
| [A9](07-tricky-code-solutions-a.md#a9-curved-slots-the-parametric-composite-and-the-seating-before-the-first-solve) | Curved slots: a composite with shared parameters instead of tangent joints, and every member seated before the first solve |
| [A10](07-tricky-code-solutions-a.md#a10-the-region-split-tangent-contacts-the-hash-grid-and-exact-areas) | The region split: a tangent contact is one cut decided in millimetres, half-edges ordered by curvature, a hash grid for nodes, Gauss areas |
| [A11](07-tricky-code-solutions-a.md#a11-picking-priority-badge-dimension-text-point-curve-profile) | Picking priority: a spline handle, then a badge, dimension text, a point, a curve, the smallest profile |
| [A12](07-tricky-code-solutions-a.md#a12-text-through-occt-find-the-font-first-refuse-a-missing-letter-by-name) | Text through OCCT: look the font up first (a missing one crashed the process), refuse a missing letter by name, check every glyph |
| [A13](07-tricky-code-solutions-a.md#a13-the-sketch-origin-as-a-snap-and-join-target-departure-38) | The sketch origin is a fixed point every sketch has, snapped to and joined but never drawn, and it yields to geometry lying on it |
| [A14](07-tricky-code-solutions-a.md#a14-typed-points-join-exact-hits-only-departure-33-as-changed) | A typed point is a Ctrl-click that joins only a point it hits within a millionth of a millimetre |
| [A15](07-tricky-code-solutions-a.md#a15-schema-migrations-and-the-old-schema-sample-makers) | Schema migrations: never rely on a saved object's order, and write an old-schema sample with the old code and the editable finder removed |
| [A16](07-tricky-code-solutions-a.md#a16-replacing-a-built-in-snap-finder-by-its-id-api-19) | An add-on's snap finder replaces a built-in under the same ID whichever loads first; the built-in comes back when it leaves |

## Part B: the UI, the tests and the tooling

| # | Entry |
|---|---|
| [B1](07-tricky-code-solutions-b.md#b1-the-canvas-is-a-qopenglwidget-never-a-native-child-window) | The canvas is a `QOpenGLWidget` and everything over it is an ordinary Qt widget: the native child window smeared the overlays |
| [B2](07-tricky-code-solutions-b.md#b2-the-overlay-repaints-only-while-it-has-content-redisplay-per-frame) | The overlay repaints with a frame only while it has content: repainting every frame halved the frame rate |
| [B3](07-tricky-code-solutions-b.md#b3-text-entry-over-the-gl-canvas-the-text-entry-guard) | The text-entry guard keeps typing, Esc, Return and Ctrl+Z inside a field; a custom editor sets `jjcad_text_entry` |
| [B4](07-tricky-code-solutions-b.md#b4-value-boxes-and-keyboard-focus) | Value boxes: Tab locks instead of moving the focus, the keyboard goes back to the canvas on close, the command line keeps it |
| [B5](07-tricky-code-solutions-b.md#b5-modal-dialogs-in-tests-the-answer-hook-and-the-watchdog) | A modal box in a test needs an answer hook cleared before the body and the watchdog behind it (run 117 hung 33 minutes) |
| [B6](07-tricky-code-solutions-b.md#b6-the-1024-x-728-runner-screen-toolbar-overflow-scrolled-buttons-whole-pixel-clicks) | The runner's 1024 x 728 screen: the toolbar row scrolls, a test scrolls a button into view, clicks land on whole pixels |
| [B7](07-tricky-code-solutions-b.md#b7-two-tier-timing-limits-and-the-better-of-two-passes) | Timing limits take two renderer tiers and keep the better of two passes; the figure is printed every run |
| [B8](07-tricky-code-solutions-b.md#b8-screen-grab-tests-and-the-canvas-grab-fault-open) | **OPEN.** Three screen-grab tests failed once or twice with no cause found: what is known, what was ruled out, the trace plugin on every local run |
| [B9](07-tricky-code-solutions-b.md#b9-real-pointer-tests-the-helper-that-says-what-took-the-pointer) | The one test that moves the real pointer fails with a sentence naming what took it, never a bare timeout |
| [B10](07-tricky-code-solutions-b.md#b10-pyautogui-hands-on-checks-and-the-limits-of-windows-ocr) | pyautogui and Windows OCR: the double-click interval, the wheel delta, OCR at three scales, a 12 px label it cannot read, Caps Lock |
| [B11](07-tricky-code-solutions-b.md#b11-fail-first-stubs-the-stub-runner-and-what-killed-its-restore) | A test counts once seen failing against a stub; the stub runner restores in `finally`, and `Select-Object -First` kills it |
| [B12](07-tricky-code-solutions-b.md#b12-powershell-quoting-utf-8-crlf-and-commit-messages-through-files) | PowerShell 5.1: commit messages through a file, edits with the Edit tool or Python, no bash heredocs, LF and CRLF |
| [B13](07-tricky-code-solutions-b.md#b13-the-kb-generator-dropped-the-text-after-an-empty-block) | The KB generator located blocks by partitioning on a marker plus a newline and dropped the text after an empty block |
| [B14](07-tricky-code-solutions-b.md#b14-a-dataclass-in-a-module-loaded-from-its-file) | A dataclass in a module loaded from its file without a `sys.modules` entry fails at import; the record is a NamedTuple |
| [B15](07-tricky-code-solutions-b.md#b15-status-bar-messages-clipped-at-1366-px-a-label-whose-minimum-width-is-its-text) | A long message is shortened to its first sentence, then at a word, with the whole text as a tooltip; a plain label grows the window |
| [B16](07-tricky-code-solutions-b.md#b16-qt-dock-sizing-a-dialogs-room-a-minimized-dock-the-dock-body) | Qt dock sizing: resize every dock of a column in one call, squeeze a minimized body rather than hide it, a scrolling dock body |
| [B17](07-tricky-code-solutions-b.md#b17-qt-test-input-quirks-double-clicks-combo-boxes-menus-dock-drags) | Qt test input: a combo box by a press and the arrow keys, a menu entry from a timer, a Browser row clicked before its double-click |
| [B18](07-tricky-code-solutions-b.md#b18-the-dwell-timer-re-ran-a-stale-event) | The dwell timer re-runs the last move, recorded by `move`, never the last snapped event |
| [B19](07-tricky-code-solutions-b.md#b19-occt-viewer-quirks-ctrlbox-toggled-a-near-white-highlight-menu-ticks-the-first-body-fit) | OCCT and Qt defaults: an Add selection scheme toggles, the default highlight has a specular peak, a menu icon hides the tick, the first-body fit |
