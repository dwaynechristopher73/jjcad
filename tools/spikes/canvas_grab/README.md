# Canvas-grab fault and real-cursor fault: session 4c tools

Kept by session 4c (2026-10-22) for the next session, which carries on the two root-cause investigations recorded in `STATUS.md` (chunk 4, session 4c decisions). Nothing here is imported by the app or the test suite.

| File | What it is |
|---|---|
| `trace_diag.py` | pytest plugin: per test, the canvas resizes, painted frames, the projection (where the origin and a 100 mm X point land) at every `at()` call, presses and grabs, the overlay's paints, and (decision 373) each move over the canvas with the hovered element before it, the pointer's Enter and Leave and every pick's answer; written only for a failing test, with a fresh grab 500 ms after the failure compared to the test's last grab (both saved as PNG beside the log). |
| `grab_diag.py` | pytest plugin: every `grab_canvas` compared with a grab 500 ms later; logs any grab whose sketch-blue count differs (a grab taken before the screen caught up). |
| `stale_diag.py` | pytest plugin: logs an `at()` call, a mouse event or a grab made while the canvas widget's size and the OCCT view's size disagree (the view takes the new size only at the next paint, `scene.render_frame`). |
| `rep_canvas_grab.py` | The three canvas-grab tests repeated (`REP` times each). Copy it into `tests/ui/sketch/` to run it (it needs the sketch fixtures), then delete it. |
| `burn.py` | CPU load: one spinning process per core but one, for N seconds. |
| `interfere.py` | For the real-cursor proof: `pointer` keeps moving the OS pointer away; `window` puts a topmost window titled "Interfering window" over the screen centre and brings it to the front. `python interfere.py pointer|window DELAY SECONDS`. |
| `real_pointer_draft.py` | A draft for the real-cursor fix (not built, not tested): the hover helper that, when the canvas never sees the pointer, says why: the pointer moved, another window took the foreground or lies over the canvas, or (none of those) the canvas missed a real hover. |
| `real_pointer_proof.py` | On-demand proof that `tests/ui/real_pointer.py` names what took the pointer (moved out of the suite in session 4e); run it whenever that helper changes, nobody at the mouse: `.venv\Scripts\python.exe -m pytest -p tests.conftest -p tests.ui.conftest tools/spikes/canvas_grab/real_pointer_proof.py`. |

Session 4d applied and committed Fix B root 2 (the patch that was kept here) and built the real-cursor fix from `real_pointer_draft.py` as `tests/ui/real_pointer.py`; the trace plugin is on for every local full run until the canvas-grab fault is caught.

Running a plugin: `$env:PYTHONPATH = "tools\spikes\canvas_grab"; $env:TRACE_DIAG_LOG = "<a log path>"; .venv\Scripts\python.exe -m pytest -p trace_diag ...` (in a new PowerShell terminal inside `.venv`); remove `PYTHONPATH` afterwards.
