# Tricky code, proven solutions. Part C: the UI, the tests and the tooling, from chunk 6b (B35 onward)

**Who this is for:** as part B: a Claude Code session about to change the window, the canvas, a tool's keyboard handling, a test fixture, the hands-on scripts or the KB generator; Dwayne when a run goes red or a hands-on step misbehaves.
**Read this when:** with part B, before writing code in `jjcad/ui`, `jjcad/plugins/sketch` (the Qt side), `tests/ui` or `tools/handson`, and before diagnosing a red Actions run or a failing screen-grab test.

Back to [INDEX.md](INDEX.md). The index page of this library is [07-tricky-code-solutions.md](07-tricky-code-solutions.md); entries B1 to B34 are in [07-tricky-code-solutions-b.md](07-tricky-code-solutions-b.md), the solver and geometry problems in [07-tricky-code-solutions-a.md](07-tricky-code-solutions-a.md). This page continues part B's numbering: part B passed 1,500 lines at chunk 6b's close-out ([UPDATE.md](UPDATE.md) step 3). Related: [09-testing-and-verification.md](09-testing-and-verification.md), [05-scripts-and-tools.md](05-scripts-and-tools.md).

How this page is made: as part B, hand-written from `git log --stat`, the chunk's decisions file `docs/status/phase-2-chunk-6b-decisions.md` (its S-entries), `STATUS.md`'s runs, the tests and the local hands-on reports, read at `phase-2-chunk-6b @ a6bc382` (2026-11-14, close-out session PL31). Every code line below is copied from the repository with its path and lines. Every entry is **BUILT**; the proof names the test, the Actions run or the report that shows it.

## Entries

| # | Problem | Where it lives |
|---|---|---|
| B35 | A clicked sketch point's marker lost a row: the sprite's centre put on the pixel grid by a custom OCCT program, which needs a GLSL version line (F14, run 682) | `tools/spikes/sketch_point_marker.py`, `jjcad/ui/viewer/scene.py`, `tests/ui/sketch/test_chunk6b_point_marker.py` |
| B36 | The overlay stood one to two pixels above its geometry: `V3d_View.Convert` is one row off, canvas places are pixel corners (N22, decision 209) | `jjcad/ui/viewer/scene.py`, `jjcad/ui/viewer/widget.py`, `tests/ui/sketch/conftest.py` |
| B37 | An empty design's Home, Fit and new document: OCCT's `FitAll` frames nothing, the default home view is the launch camera (F12, N24, decision 249) | `jjcad/ui/viewer/scene.py`, `jjcad/ui/viewer/widget.py`, `tests/ui/sketch/test_chunk6b_empty_home.py` |
| B38 | The hands-on probe's own question left the origin planes lit: a pick that moves OCCT's detection puts it back (F23) | `jjcad/ui/handson_probe.py`, `jjcad/ui/viewer/scene.py`, `tests/ui/sketch/test_probe.py` |
| B39 | A hands-on view failed on what is not the app: the desktop behind the window, a blinking caret, the taskbar's strip; and a test that imported the driver (N1, run 555, M-P) | `tools/handson/driver.py`, `tools/handson/views.py`, `jjcad/ui/handson_probe.py` |
| B40 | A hidden dock's `height()` is stale: the height Qt keeps for its next show is the window's own record (F20) | `jjcad/ui/main_window.py`, `tests/ui/sketch/test_chunk6b_dialog_column.py` |
| B41 | A widget kind new to the app is not themed: a chosen radio button drew no mark, switched-off fields looked live, check boxes were near-black on the dark panel (N20, F15) | `tools/handson/marks.py`, `jjcad/ui/theme.py`, `tests/ui/sketch/test_chunk6b_grid_settings.py` |
| B42 | A small shown circle looked sixteen-sided: the overlay's `to_screen` rounds to the pixel grid, so a preview curve is a `smooth` item (F22) | `jjcad/plugins/sketch/insert_display.py`, `jjcad/plugins/sketch/painter.py`, `jjcad/ui/viewer/widget.py` |
| B43 | The hosted ui job's step outgrew its 30-minute limit: run 774 was a cut, not a hang, and the cut hides the errors' text (M4) | `tests/ui/test_selection.py`, `.github/workflows/tests.yml`, `tests/ui/watchdog.py` |

## B35. A clicked sketch point's marker lost a row: the sprite's centre put on the pixel grid by a custom OCCT program, which needs a GLSL version line (F14, run 682)

**Problem.** A sketch point's marker (a circle with a plus) was drawn without its cross bar or its bottom row in seven p2c4 views (steps 5, 8 and 11; S96), and 17 of 84 moved views of N20's run differed by 8 to 15 pixels, one row of a marker each (S112). The fix's own test then turned run 682 (42566781647) red on the runner.

**Why it is tricky.** The markers (`Aspect_TOM_O` at 7/3, `Aspect_TOM_PLUS` at 1.5) are 13 x 13 px OCCT point sprites of 1 px strokes, sampled from `gl_PointCoord` with no snapping of the centre. Points at every hundredth of a pixel stayed whole (100 of 100), but a clicked point lies exactly on the corner of the pixel clicked, where every fragment samples on a texel edge and the nearest lookup repeats or skips rows: 35 of 45 pixels, the cross bar gone. OCCT's bitmap path (`caps.pntSpritesDisable`) draws nothing in the app's GLSL context (S99). The second trap: a custom `Graphic3d_ShaderProgram` with no header compiles as GLSL 1.10. It built with no error on this PC; Mesa (the runner's llvmpipe) refuses `gl_PointCoord` there, and OCCT then draws on with its own program and says so only on stdout (S99). No Mesa runs on this PC (decision 258), and the hosted ui job runs only on a closing or a fix-run commit.

**What was tried.** The spike `tools/spikes/sketch_point_marker.py` measured the app's window and GL path first (S99). `f52a744` built the program; its run 681 went red on an unrelated import timing, and that fix's run 682 ran the ui job on the program without a version: "5 of 20 clicked points' markers are not whole: {'P4': '11 x 10 px, not 11 x 11', ...}", with Mesa's "Failed to compile Fragment Shader [Graphic3d_ShaderProgram_5]" and "error: `gl_PointCoord' undeclared". F14's reviewer had named the missing version as its one major; `a9fdef7`, pushed while run 682 went, declares it, and `29f348d` names the run (run 684 green, ui 610, "the marker test passing on llvmpipe"; `STATUS.md`, session PL13's table). `7d3ca28` promoted p2c4's seven marker views (S100).

**Proven solution.** The vertex stage puts each sprite's centre on the pixel grid, an odd sprite on a pixel's centre and an even one on its corner, `jjcad/ui/viewer/scene.py:183-194`:

```python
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
```

The fragment stage is OCCT's own for an alpha bitmap sprite (`scene.py:195-204`). The program declares its version, `scene.py:211-216`:

```python
    if _snapped_marker_program is None:
        program = Graphic3d_ShaderProgram()
        program.SetHeader(TCollection_AsciiString("#version 120"))
        program.AttachShader(Graphic3d_ShaderObject.CreateFromSource_s(Graphic3d_TOS_VERTEX, TCollection_AsciiString(_SNAPPED_MARKER_VERTEX)))
        program.AttachShader(Graphic3d_ShaderObject.CreateFromSource_s(Graphic3d_TOS_FRAGMENT, TCollection_AsciiString(_SNAPPED_MARKER_FRAGMENT)))
        _snapped_marker_program = program
```

**Proof.** `tests/ui/sketch/test_chunk6b_point_marker.py:54` (`test_a_clicked_points_marker_is_drawn_whole_wherever_it_stands`): it counts a whole marker's 45 pixels and fails on any OCCT GLSL error printed while it draws (`:19`, `:74-75`, "TKOpenGl | Type: Error" read from `capfd`), seen failing with the version made unbuildable ("error C0201: unsupported version 999", S99); run 684; p2c4 step 11's check of each point's marker (S100).

**Pitfalls.** Every custom OCCT program gets a `SetHeader` version and a test that fails on "TKOpenGl | Type: Error": a program that does not build is silent on screen. The program body declares `occViewport` and `occSamplerPointSprite` itself. The bitmap's alpha is read as `.a`, which holds in the compatibility profile Qt's default format gives; a core profile would read `.r`; no clip planes (the comment at `scene.py:171-182`). The highlight's `TOM_BALL` keeps OCCT's program (S99). A plus without its circle once passed the check: count the whole marker. Only a marker on an exact pixel edge changes (S99); the views that held a broken marker were promoted on purpose (S100; `6bbb139` for p2c6b step 14's three).

## B36. The overlay stood one to two pixels above its geometry: `V3d_View.Convert` is one row off, canvas places are pixel corners (N22, decision 209)

**Problem.** Everything the overlay draws (dimensions, badges, glyphs, value boxes, a tool's highlight) stood one to two pixels above the curve OCCT drew, in y only (S39's measurement; decision 209 placed the fix on item N22).

**Why it is tricky.** `V3d_View.Convert(x, y, z)` cuts a place to whole pixels after taking one row off (`height - 1 - y`). Measured in the app's window on a 782 x 450 canvas: the sketch origin's place by the camera's own projection is (391.0, 225.0), the axes are drawn on rows 224 and 225 and columns 390 and 391, and `Convert` returned (391, 224); a line whose place is row 156.995 is drawn on rows 156 and 157 and came back as row 155. `ConvertWithProj`, the other way, answers for the place one row down (S118). The first try gave the overlay the unrounded place: its 1.5 px strokes then fell on the pixel grid differently from point to point, and a dimension line read as text in one test. So the rounding stays, but to the right place.

**What was tried.** The library's behaviour was measured first (S118). `515de4d` (run 727 green) built the three helpers and corrected seven tests that leaned on the old bias or the old canvas height, each with its reason in a comment: three ring probes 4 px above a free end, a radius read as exactly R10 from two clicks, a Move test whose arrow tip stood 4 px from a line, an Offset of exactly half the rectangle's height, a grab taken before the first paint. The 18 screen goldens changed with it (the commit's subject), and N22's whole runs moved 652 hands-on views, read and promoted in `e43b488` (S124).

**Proven solution.** `Scene.project` returns the camera's projection as it comes, `jjcad/ui/viewer/scene.py:1303-1305` (`Scene.eye_ray`, `:1307-1318`, is its inverse, used for a click's pixel):

```python
        width, height = self.size()
        point = self.view.Camera().Project(gp_Pnt(float(x), float(y), float(z)))
        return ((point.X() + 1.0) * 0.5 * width, (1.0 - point.Y()) * 0.5 * height)
```

Every overlay painter, hit test and probe reading takes a sketch point on the nearest pixel corner, where OCCT centres the two-pixel stroke it draws through the point, `jjcad/ui/viewer/widget.py:449-450`:

```python
        px, py = self.scene.project(*plane.to_3d(x, y))
        return self.from_device(round(px), round(py))
```

The UI tests' `at` takes the pixel a place lies in, `tests/ui/sketch/conftest.py:286-287`:

```python
    p = canvas.project_to_screen(*editor(session).plane.to_3d(x, y))
    return QPoint(math.floor(p.x()), math.floor(p.y()))
```

**Proof.** `tests/ui/sketch/test_overlay_on_geometry.py:28` (`test_trims_highlight_stands_on_the_piece_it_would_remove`: Trim's highlight centred on the line OCCT draws, level and upright; 155.66 against 157.00 with `Convert` put back, S118); run 727; the three whole runs of 2026-11-10 with no failed functional check in the third (S124).

**Pitfalls.** Never go back to `Convert` or `ConvertWithProj` for a place. A click's model point moved one row with this, so a value made by clicks is within a pixel of its round figure: compare with a tolerance, never an exact text. A probe of a free end's ring reads 6 px above the point, not 4 (the ring's stroke is 6 px up, S118). A one-pixel grid line is on the floor pixel and a two-pixel stroke covers it, which is why `at` floors and `plane_to_screen` rounds. A preview curve drawn through the rounded place looks many-sided (the F22 entry). Any change here moves every screen golden and nearly every hands-on view: decision 209 put it with N22's other changes "so the views move once".

## B37. An empty design's Home, Fit and new document: OCCT's `FitAll` frames nothing, the default home view is the launch camera (F12, N24, decision 249)

**Problem.** In an empty design each Home, Fit or new document zoomed out a little further, Home kept the place the user or the last document left, and a new design opened on the last design's camera (backlog P28; `STATUS.md`, "A new empty document keeps the camera of the document before it"). In whole hands-on runs p2c6b steps 16 and 17 lost their framing to it (S80).

**Why it is tricky.** `Scene.fit` called OCCT's `FitAll`, which leaves the camera when nothing displayed has extent, then zoomed out by the navigation bar's reserve and panned for it all the same. Home is `SetProj` plus that fit, and `V3d_View::SetProj` keeps the origin where it stands on the screen and the scale as it is (S95). A design whose only geometry is one point has bounds with no extent, which `FitAll` cannot frame either (`Graphic3d_Camera::FitMinMax` returns false, S85). The plain fix (skip the zoom-out) could not stand alone: the reserve's pan had been lifting Create Sketch's origin plane squares clear each time, and without it the XY square's pick point stood at (754, 648), under the navigation bar, so p2c6 steps 14 to 20 could not start their sketches (S86). And which view an empty design's Home returns to is Fusion behaviour no Autodesk source in hand settled (S86; queue row Q15).

**What was tried.** `3b31028` (S84) and its review `c8f7684` (S85, 3 majors) kept the scale; the whole run on it moved 427 views and lost p2c6's sketches, so `d877127` put the app back and blocked F12 on queue row Q15 (S86). Decision 249 (Dwayne, 2026-11-08) named the default home view. `33c6972` and `2615d65` built F12 and N24 together (S95; runs 670 and 671 green). The whole run on `2615d65` read 127 PASS, 486 FAIL, 9 NEW-VIEW; four checks failed, all the scripts' fit to the new scale, fixed in `7f7dd60` and `64e8cfd`; 487 views were read and promoted in `8a836e1` (S96).

**Proven solution.** `fit` frames only bounds with extent and says whether it framed, `jjcad/ui/viewer/scene.py:1157-1160`:

```python
        bounds = self.view.View().MinMaxValues(False)  # the ViewCube, transform-persistent, is left out
        framed = not bounds.IsVoid() and not bounds.CornerMin().IsEqual(bounds.CornerMax(), 1e-9)
        if framed:
            self.view.FitAll(FIT_MARGIN, False)
```

With nothing to frame, Home shows the camera the view started with (kept at `scene.py:324`), turned to the home corner and kept clear of the navigation bar, which is the launch's own path, `scene.py:1203-1205` and `:1213-1217`:

```python
        self.view.SetProj(VIEWS[HOME_VIEW])
        if not self.fit(reserve_bottom):
            self.default_home(reserve_bottom)
```

```python
        self.restore_camera(self._default_camera)
        self.view.SetProj(VIEWS[HOME_VIEW])
        self._keep_clear(reserve_bottom)
        self.view.ZFitAll()
        self.redraw()
```

A new design with nothing to frame takes the same view (`jjcad/ui/viewer/widget.py:238-239`).

**Proof.** `tests/ui/sketch/test_chunk6b_empty_home.py:115`, `:125`, `:134` and `:156` (Home after a wheel zoom and a middle-button pan, Fit, Ctrl+N after a framed box and after a moved empty design, a lone point's Home), each seen failing with one STUB line (`framed = True`, the old fit) on the defect it names (S95). Measured on the test canvas (782 x 423): the launch view at 0.29 px a millimetre, the origin at (391, 181); before, a new document after the sample stood at 7.4 px a millimetre (S95). p2c6b step 19 runs both by real input.

**Pitfalls.** A change to `Scene.fit`, Home or a new document's camera moves every hands-on view framed after a new document (427, then 486): decide the target view first, run `--all`, and list the failed checks check by check before reading views; a row-level filter hid two (S96). A script's zoom that must fit a drawing goes notch by notch, judged from the probe after each notch: p2c5's fixed 17 notches assumed the old zoom-out (S96), and `p2c6.frame` read the scale before the probe had the new one (S119). Fit with nothing to frame leaves the view. Two tests that opened their sketch through Ctrl+N at the last design's scale now zoom in themselves, 20 and 10 times (S95). The view itself is Confirm row U95.

## B38. The hands-on probe's own question left the origin planes lit: a pick that moves OCCT's detection puts it back (F23)

**Problem.** In about one whole p2c6b run in three, one view of an empty design waiting in Create Sketch failed its golden with the three origin plane squares drawn in their hover colour: 102 pixels on `step_19_new_design` (S116), then `step_19_new_again` and `step_30_waiting` in two runs of one day, every other view PASS (S158).

**Why it is tricky.** It looked like the pointer: S116 and S158 both put it down to where the script parks the pointer, and step 19 was moved to rest on the canvas's empty corner for it (`64e8cfd`, S96). It was the probe. `jjcad/ui/handson_probe.py` runs a timer every 100 ms in a hands-on run only and asks `Scene.origin_plane_pixel` for a pixel on each square while Create Sketch waits; the question went through `detect`, and `detect` moves OCCT's pick point (`AIS_InteractiveContext.MoveTo`). The squares were left detected and were drawn lit at the next frame. A resting pointer sends no move to take that back, so a view showed them lit only when some other repaint of the canvas fell between a probe tick and the screenshot. In the sample's view the same sequence measures 0, which is why only the empty design's steps showed it (S165).

**What was tried.** S116 and S158 recorded it as an open point and promoted nothing. Session PL26 measured it in a scratch test on an empty design's launch view, the pointer resting on the canvas's lower left corner, screen grabs against the first: nothing done, 0 pixels; `origin_plane_pixel` for the three planes, 108; the pointer moved to the corner again, 0; the probe's `snapshot()`, 108; the timer left to run 450 ms, 108; the timer stopped and the corner again, 0 (S165). `309391e` fixed the question, not the script; the review `b69c1e0` added the branch with no pointer place (S166; runs 783 and 784 green).

**Proven solution.** The question puts the pick point back where the pointer left it and redraws nothing, `jjcad/ui/viewer/scene.py:877-895`:

```python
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
```

**Proof.** `tests/ui/sketch/test_probe.py:230` (`test_the_probe_reading_the_origin_planes_leaves_no_origin_plane_lit`, seen failing on the code before the fix: "108 pixels of the canvas changed after the probe read the origin planes") and `:246` (the scene with no pointer place, seen failing with the `ClearDetected` line a STUB); both run at `JJCAD_TEST_SCREEN=1024x728`; the after-grab is polled, five grabs over half a second (S166).

**Pitfalls.** Any reading that goes through `detect` or `MoveTo` is a pointer move as far as OCCT knows: a probe, a test helper or a tool that asks "what is at this pixel" must put the pick point back. The restore detects again at the pointer's last place against the scene as it now is, so a square that has come under a pointer that has not moved can still light: the scripts rest or park the pointer before such a view (S166, note a). A view lit in about one run in three is a cause to measure, not a flake to rerun (`.claude/rules/ui-and-tests.md`). Found by the same measurement and not built: with the pointer on a square, a Leave event leaves it lit until the pointer comes back (`ViewerWidget.leaveEvent` clears its own `hovered`, not the scene's detection); a user can meet that one, and it is the planner chat's to place (S165). A user never meets F23 itself: the probe runs only with `JJCAD_HANDSON_RECTS` set.

## B39. A hands-on view failed on what is not the app: the desktop behind the window, a blinking caret, the taskbar's strip; and a test that imported the driver (N1, run 555, M-P)

**Problem.** N1's first `--all` run failed 537 of 553 views, 241 of them by the window's edge alone: 1086 pixels, 0.114 per cent of a window shot and just over P (S5). Two views flipped with the text caret's blink, which no approved golden can hold (S4; `hide_text_caret`'s docstring). The item's own test then turned run 555 (41831837447) red. Later a reading of two pictures said the taskbar's weather was not masked (S186).

**Why it is tricky.** A window shot's top row and rounded corners show what is behind the window: black when the goldens were approved, the wallpaper now. A menu that opens at the window's right end fails the same way by its last column and corners, and a whole-screen shot by everything round the window (S5, S9). The harness that grabs is another process, so the app must hide the caret itself; a flash time of 0 would leave the caret on, not off; and the style's metric reaches only line fields, a plain-text field keeping its own width (S4, the review's blocker in S9). The test passed every local gate and failed on the runner because `tools/handson/driver.py` imports pyautogui (`:38` today, `:36` in the run's log), which the hosted headless job does not install (`STATUS.md`, "Runs"). And a difference seen between two pictures is not a difference the comparison counts: the whole taskbar strip was masked already (S186).

**What was tried.** `f993aa5` hid the caret (run 554 green). `82f2ef8` masked the window's edge; its run 555 went red, "ModuleNotFoundError: No module named 'pyautogui'"; `fbec10c` took the driver part out of the test (run 556 green). The review `a2061eb` (1 blocker, 3 majors, S9; run 558 green): the Text dialog's String field kept its caret; `p2c4.step_12_dialog_full_screen` was the wallpaper (`views.outside_window_masks`); the View menu's two views had the wallpaper's brown in their last column, so the outer ring is masked for every region shot. `2094953` promoted 296 goldens, each read (S6). M-P (`4513f97`, run 814 green) measured first: `Run.shot_region` had masked every band outside the screen's work area since chunk 6's T3 (`f87066f`); it made that one function and gave it to region shots too (S186).

**Proven solution.** The edge of any window, dialog or popup shot, `tools/handson/views.py:108-111` (`WINDOW_CORNER` is 8, `:49`):

```python
    width, height = size
    corner = WINDOW_CORNER
    ring = [(0, 0, width, 1), (0, height - 1, width, 1), (0, 0, 1, height), (width - 1, 0, 1, height)]
    return ring + [(0, 0, corner, corner), (width - corner, 0, corner, corner), (0, height - corner, corner, corner), (width - corner, height - corner, corner, corner)]
```

`views.off_work_area_masks` (`views.py:123-134`) leaves out the taskbar's band, fed by `driver.work_area()` (read from Windows, never a typed figure). The caret, by a style given to the application before the window is built and only when `JJCAD_HANDSON_RECTS` is set, `jjcad/ui/handson_probe.py:674-682`:

```python
    def pixelMetric(self, metric, option=None, widget=None) -> int:
        if metric == QStyle.PixelMetric.PM_TextCursorWidth:
            return 0
        return super().pixelMetric(metric, option, widget)

    def polish(self, target):
        if isinstance(target, (QPlainTextEdit, QTextEdit)):
            target.setCursorWidth(0)
        return super().polish(target)
```

**Proof.** `tests/unit/test_handson_report.py:156` (`test_a_window_shot_leaves_out_what_shows_behind_the_window_and_nothing_else`); `tests/ui/test_handson_caret.py:25` (`test_a_field_with_the_keyboard_blinks_only_without_the_probe`, both kinds of field, both ways); `tests/unit/test_handson_guard.py:1165` (two pictures that differ only inside the strip compare equal, a change above it still fails; seen failing with the mask stubbed out: "64010 pixels differ", "7624 pixels differ"). On the real golden of `p2c4.step_12_dialog_full_screen`: 271 pixels differing inside the strip, none above it, and the view matched (S186).

**Pitfalls.** A mask is not part of a golden: no golden moves when one is added, and three goldens promoted before the review hold the desktop in pixels the comparison now leaves out (S5). A unit test of the hands-on tools must not import `driver` or a script: use `tests/unit/test_handson_guard.py`'s fake pyautogui (run 555); `tools/handson/marks.py` was kept free of pyautogui for the same reason (S168). Before building a mask for something seen in two pictures, run the comparison on the real golden with the masks as built (S186). The app the user gets keeps its caret.

## B40. A hidden dock's `height()` is stale: the height Qt keeps for its next show is the window's own record (F20)

**Problem.** After Insert DXF or Insert SVG was opened with no sketch, the next sketch showed the Sketch Palette at 228 px where it would stand at 334, and the idle Command panel 218 px tall where it would be 112 (S169, on S152's finding).

**Why it is tricky.** A shown dock is fitted by one dock's `resizeDocks`, which Qt shares out only part of the way from the height the dock was hidden at, so even with no dialog a sketch's palette depends on the last one's (launch 30 px, then 281, 314, 334, 347). Insert DXF with no sketch shows the palette for its display sketch squeezed beside the dialog to 68 px, and the palette hides at 68 (S169). `resizeDocks` on a hidden dock does change the size Qt keeps for its next show, but the hidden widget's `height()` stays its geometry from the last layout pass, so reading it after a give-back records the wrong figure (S170). A dock hidden from the launch on has no true record at all: its kept height can be read only as its show lays it out, before its fit (S171). And a Reset layout or a layout's load puts Qt's sizes in place and makes every record stale (S171).

**What was tried.** `1683a68` (run 790 green): the dialog's opening records the column's hidden docks' heights and its close gives a dock still hidden its height back while hidden (measured: 112 and 334, then 99 and 347, as the run with no dialog). Review round one's blocker, `8c40167` (run 791 green): a second dialog opened before the palette showed again recorded the squeezed 68 px and undid the fix; the test with the second dialog failed on the committed fix, "(218, 228) px tall ... (171, 275) px". Round two's blocker and major, `54ecc1c` (run 792 green): a dock hidden with no record, and a stale record after Reset layout, the test failing on `8c40167` with "(132, 314) px ... (165, 281) px". `e656be9` promoted p2c6's 29 moved views.

**Proven solution.** The window keeps its own record, `_hidden_at`: written when `set_dock_visible` hides a dock, `jjcad/ui/main_window.py:1027-1029`, dropped when it shows (`:1006`), cleared by a layout's load and a Reset layout (`:1203`, `:1272`):

```python
            if not dock.isFloating():
                QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)  # a resize asked for this turn laid out first
                self._hidden_at[dock] = dock.height()  # laid out and shown until now: the height Qt keeps for its next show
```

The dialog's close gives it back while the dock is hidden and writes the record again, `main_window.py:856-859`:

```python
        for other, height in (hidden or {}).items():
            if shiboken6.isValid(other) and other.isHidden() and not other.isFloating():
                self.resizeDocks([other], [height], Qt.Orientation.Vertical)
                self._hidden_at[other] = height
```

A dock with no record has its kept height read when the open dialog first shows it, before its fit (`main_window.py:1009-1014`); `_hidden_heights` (`:1075-1084`) reads the record alone.

**Proof.** `tests/ui/sketch/test_chunk6b_dialog_column.py:66` (`test_after_insert_dxf_with_no_sketch_the_next_sketch_shows_the_column_as_it_would_with_no_dialog`, with the second dialog) and `:118` (`test_the_first_insert_dxf_after_a_reset_gives_the_palette_its_kept_height_back`), each fix's line marked STUB in turn: the reset's clear "(132, 314)", the reading at the show "(218, 228)" (S171); the p2c6 and p2c6b runs by real input.

**Pitfalls.** Never read `height()` of a hidden dock for the size it will show at. Send the posted layout requests before reading a height in the turn a resize was asked (S171's note). The Command panel deletes a closed dialog with `deleteLater` and `_dialog_closed` runs on its `destroyed` signal (`main_window.py:791`): a test waits for it with `qtbot.waitUntil`, as the app's own loop deletes it (`test_chunk6b_dialog_column.py:80-82`; S170's note). A dock hidden at the opening and still shown at the close keeps today's fit (S169). This entry stands beside B16 (resize every dock of a column in one call).

## B41. A widget kind new to the app is not themed: a chosen radio button drew no mark, switched-off fields looked live, check boxes were near-black on the dark panel (N20, F15)

**Problem.** Grid Settings, the app's first dialog with radio buttons, showed no mark on the chosen one of Adaptive and Fixed (S112). With Adaptive chosen its two switched-off fields were drawn exactly as fields that take input (text 216 on field 60, S113). Every check box was the style's default on the dark panel: unticked, a near-black outline (RGB 24 on 43); greyed, fainter still (36 on 43); ticked, a light tick with no box (S137's look finding).

**Why it is tricky.** The UI tests read the widgets' state, which was right; the views were wrong. `theme.DARK_STYLESHEET` holds rules only for the kinds and states earlier dialogs used, and the Windows style's checked radio button draws nothing visible on the dark theme (S112). Each fault showed only when a hands-on view was read at full size against its step's words, a whole p2c6b run apart (S112, S113). Styling the indicator has its own cost: the Windows 11 style made a check box 24 px tall with its words at x 27, and a style-sheet indicator alone made it 14 to 16 px and moved every row below a box (the first full gate's 9 failures, S167). And the hands-on scripts read a check box from its pixels by the old look, so after F15 an empty box read "ticked": checks for "clear" could not pass and checks for "ticked" could not fail (S168).

**What was tried.** `8d8e705` gave the radio button its mark (run 719 green) and `a930b9d` the switched-off look for a line edit, a spin box and a list (run 720 green), each found by the next whole p2c6b run. F15 (decision 272) took the check boxes: `885ee38` (run 787 green), a ticked box a white square with a dark tick as Autodesk's own screenshot of Fusion's Preferences shows it, a 5 px margin, 8 px spacing and 5 px right padding keeping the 24 px height and the words' x (S167). The review `b49a3a5` (run 788 green) moved the scripts' reading to `tools/handson/marks.py`, recalibrated (S168). `53431a1` promoted the 180 hands-on goldens the new look moved.

**Proven solution.** The rules, `jjcad/ui/theme.py:66-67`, `:69-70` and `:90`:

```python
QRadioButton::indicator {{ width: 12px; height: 12px; border-radius: 7px; border: 1px solid {TEXT_DIM}; background-color: {BG_RAISED}; }}
QRadioButton::indicator:checked {{ width: 6px; height: 6px; border: 4px solid {ACCENT}; background-color: white; }}
```

```python
QCheckBox::indicator, QAbstractItemView::indicator {{ width: 12px; height: 12px; border-radius: 0px; border: 1px solid {TEXT_DIM}; background-color: {BG_RAISED}; }}
QCheckBox::indicator:checked, QAbstractItemView::indicator:checked {{ border-color: white; background-color: white; image: url("{TICK_IMAGE}"); }}
```

```python
QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled, QComboBox:disabled {{ color: {TEXT_DIM}; background-color: {BG_PANEL}; }}
```

The scripts' reading of a check box, `tools/handson/marks.py:17-28` (`tick_state`): ticked at 60 or more white pixels, clear at a light outline and no white.

**Proof.** `tests/ui/sketch/test_chunk6b_grid_settings.py:250` (`test_the_chosen_mode_shows_its_mark`) and `:272` (`test_fixeds_two_fields_are_drawn_dim_while_adaptive_is_chosen`, seen failing against a STUB), both on the screen's pixels; `tests/ui/sketch/test_check_boxes.py:98` and `:125` (a check box and a list's check box, unticked, ticked and disabled); `tests/unit/test_handson_marks.py:47`, `:51`, `:55`, seen failing with the old reading put back: "assert 'ticked' == 'clear'" (S168).

**Pitfalls.** When a dialog uses a widget kind or a state (checked, disabled, read-only) new to the app, grab it and look before the first real-input run, and hold the state by a pixel test: `isChecked()` is not what the user sees. A style sheet's indicator draws no tick of its own: the tick is an image by its file's path (`jjcad/ui/assets/check-tick.svg`, S167). A look change to a common widget moves hundreds of hands-on views (237 of 692 held a check box, S167): it is an item of its own. No radio button of the app is ever disabled, so its disabled words were left as they are (S168). The pattern dialogs' copy boxes over the canvas paint themselves and keep their look (S167).

## B42. A small shown circle looked sixteen-sided: the overlay's `to_screen` rounds to the pixel grid, so a preview curve is a `smooth` item (F22)

**Problem.** In Insert DXF's display before OK a circle 50 px across looked some sixteen-sided, though its 33-sided polyline stands only 0.1 px off the true circle there (S174, call 6; the finding was session PL25's).

**Why it is tricky.** Two causes look alike. One is the sampling: a curve drawn large in too few pieces. The other is `SketchPainter.to_screen`, which rounds every point to the pixel grid. That is right for a sketch point, where OCCT centres its stroke (the N22 entry), and wrong for a curve's polyline, whose vertices each move up to half a pixel. With the sampling made fine the circle "still looked some sixteen-sided" (S174). The same views were also misread once: first as the drawing hanging over the canvas's edge, when the scale and the canvas size were the window test's own (9.31 px a millimetre on 782 x 450) and an L-shaped bracket and an older sketch's line had been taken for it; the refit on a canvas resize written for that reading was taken out unbuilt, its test never having failed without it (S174).

**What was tried.** `a3ece64` (run 799 green; 14 hands-on goldens promoted on purpose) built the fineness (a curve large on the canvas drawn in as many pieces as keep within a quarter pixel of it, at most 2048 a curve, sampled once per doubling of the scale and kept, never per frame) and the `smooth` item. Measured on the grab: the stroke's middle 0.65 px off the true circle before, 0.37 after (S174). The review `ee031db` (run 800 green; 0 blockers, 2 majors, S175) kept the items of the view last asked, so an unchanged view costs nothing a call.

**Proven solution.** The display's curves go out as a `smooth` preview item (`jjcad/plugins/sketch/insert_display.py:75` and `:81`), its lines as `polyline` items on the grid. The painter draws a `smooth` item through its points' own places, `jjcad/plugins/sketch/painter.py:675-679` (dispatched at `:440-441`):

```python
        project = self.canvas.project_to_screen
        path = QPainterPath(project(*plane.to_3d(*points[0])))
        for p in points[1:]:
            path.lineTo(project(*plane.to_3d(*p)))
        painter.drawPath(path)
```

`project_to_screen` is the unrounded place (`jjcad/ui/viewer/widget.py:439-442`); `plane_to_screen` (`:444-450`) stays the rounded one for sketch points.

**Proof.** `tests/ui/sketch/test_chunk6b_insert_display_fit.py:224` (`test_a_small_shown_circle_has_no_flat_sides`) and `:193` (`test_a_shown_circle_is_round_at_a_close_zoom`), on the grab; p2c6's and p2c6b's views by real input (S174).

**Pitfalls.** A preview curve never goes through `to_screen`; a line does. A line on the pixel grid and a smooth curve can stand up to 0.7 px apart at a tangent joint: accepted for a preview (S175, note 6). Judge roundness by the stroke's distance from the true circle on the grab, not by eye at full size. Trace a view's reading before fixing it: a fix whose test passes with the fix stubbed out is dropped (S174). A long spline across the canvas is drawn whole, off-canvas parts included, up to the cap; clipping a curve to the canvas is not built (S175).

## B43. The hosted ui job's step outgrew its 30-minute limit: run 774 was a cut, not a hang, and the cut hides the errors' text (M4)

**Problem.** Run 774 (43247781572, `eac2e86`, a closing commit, docs only) went red with the headless job green (2007 passed): "The action 'Run the UI tests' has timed out after 30 minutes.", at 91 per cent of the suite, in `tests/ui/test_selection.py` (`STATUS.md`, "Runs").

**Why it is tricky.** It reads like a hang and was not one. The limit was set when the UI tests took about 13 minutes (M4). The hosted ui job runs only on a closing or a fix-run commit, so the suite's growth shows nowhere between them: run 768's step took 29 min 58 s for 679 tests, two seconds inside the limit, and F17 and F19 then added 42 UI tests (721). The cut also takes the evidence with it: pytest prints an error's text in its closing summary, which the cut came before, so the five `ERROR` lines in `test_selection.py` in the 14 seconds before the cut have no traceback, no `E ` line and no failure picture in the run's `screenshots-windows` artifact (S161).

**What was tried.** `ea9895e`, its own commit naming the run, raised the step's limit from 30 to 50 minutes (M4); run 775 (43260246814) green, ui 703 passed in 1773.21 s, the step 29 min 45 s. Session PL26 read run 774's log again and corrected M4's "no test failed before the cut" by a dated note: what the five errors were cannot be told from run 774, and run 775 ran all five PASSED on the same code (S161). Decisions 288 and 289 (Dwayne, 2026-11-13) then split the job into three parallel shards cut by `pytest-split` 0.11.0, to be built as Phase 2.5's first method item, not in chunk 6b.

**Proven solution.** `.github/workflows/tests.yml:168-170`:

```yaml
      - name: Run the UI tests
        shell: pwsh
        timeout-minutes: 50
```

The hang guard stays: the step's limit itself, and `tests/ui/watchdog.py`, which closes a modal box after 10 s (M4; B5).

**Proof.** Run 775; `STATUS.md`, "Runs", and session PL25's table; M4 and its note in `docs/status/phase-2-chunk-6b-decisions.md`.

**Pitfalls.** Read the ui step's duration from each closing run and compare it with the limit: two seconds of room is a red run waiting for the next UI tests. A real hang now costs 50 minutes of a runner in place of 30 (M4's stated risk). If a hosted run shows an `ERROR` in `tests/ui/test_selection.py` again, its text is read before anything else (S161). Once the shards are built, a hand-off's run is green only when every shard is green, a test that fails only once split is a real fault (root cause first, never a move back to one job), and a shard is added by an M-entry when the suite grows (decisions 288, 289).
