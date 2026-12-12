---
paths:
  - "tests/ui/**"
  - "jjcad/ui/**"
  - "jjcad/plugins/**"
---

# UI and test rules

The rules for anything the user sees and for the tests that prove it (decision 151; origins in `docs/status/phase-2-chunk-6.md`, "Rules in force as STATUS.md held them until 2026-10-31"). CLAUDE.md's Tests rule holds the stub, timing and "Test changed:" rules.

- **Real input, real pixels.** UI tests drive real mouse and keyboard input (press, move, release, key presses) on the real window through QTest, never API calls; what the user sees is judged on rendered pixels (a grab or a screen dump), never on widget state; a grab compared for a change is polled for up to a second. New UI work has an end-to-end test on the real window.
- **The real pointer** moves only in `tests/ui/test_e2e_window.py` (`tests/ui/real_pointer.py`), which puts it back (decisions 59 and 67). When `real_pointer.py` changes, run `tools/spikes/canvas_grab/real_pointer_proof.py` with nobody at the mouse.
- **Reachable, plain, quiet.** Every feature has a reachable on-screen control (a button, a menu entry or a key in the shortcut list); error messages are plain English; anything drawn over the 3D canvas is an ordinary Qt widget, never a native child window. A Qt warning fails the test that produced it (`tests/conftest.py`).
- **The screen.** Never assume a screen larger than 1366 x 768. The quick gate reruns a changed UI test at 1024x728; a change to the toolbar, a panel or a dock runs the whole UI suite there (`python tools/gate.py screen`). At 1366 px the Sketch row scrolls: a hands-on script reaches a button with `show_button`, never by a fixed position.
- **Renderer tolerance.** A screenshot test compares through `tests/ui/imagecompare.py` or a golden's own profile, never exact pixels (Mesa in CI, NVIDIA on Dwayne's PC).
- **Modal boxes.** A modal box still open after 10 s is closed and fails its test; `@pytest.mark.real_dialog` gets a test the real box.
- **The blanked proof** (decision 330). Every pixel-judging check added or changed is seen failing on its own line with its subject drawn blank by a STUB that keeps the state and blanks only the drawing (a transparent colour, an empty pixmap, nothing painted); the commit message names the line and what it read. A check that still passes blank reads its subject's own region instead.
- **The stop rule** (invariant 9; `STATUS.md`, "Rules in force"). A canvas-grab test failing (`test_one_line_by_cursor_zone_with_the_preview_and_the_tool_repeats_until_escape_or_enter`, `test_center_point_arc_sweep_follows_the_cursor_both_ways`, `test_the_parameters_table_takes_a_sweep_as_an_angle`, and the end-to-end test's wait for the canvas) is a real fault: stop, root cause first, a fix in its own commit naming the run; a rerun is not evidence. `gate.py full` loads the trace plugin; no trace file means the fault did not show. An access violation in `render_frame` is an ordinary red-run fault (decision 166).
- **Hands-on.** Each chunk's check runs with `python tools/handson_check.py` (real input under the input guard) and its `handson_out/*/REPORT.md` is read screenshot by screenshot before the chunk is done. Verdicts come from pixels, or from a Qt control's text through UI Automation; OCR only for text painted on the canvas. A dialog that must be scrolled in the Command panel, or any use of View > Reset layout, is a FAIL of its step.
- **Plugins and commands.** `jjcad.api.ui` is the Qt-facing half of the API; headless plugins never import Qt; UI plugins import only `jjcad.api` and `jjcad.api.ui`. UI-invoked commands take the `Session` as their only positional argument (`Session.invoke()` opens the command's registered dialog if it has one, otherwise calls the callback).
- **Known faults are not flakes.** A test that failed once with no cause found is an open fault with a stop rule, never retried into green; a local run disturbed from the mouse is not evidence of a fault, and a job that never started is not a test result.
