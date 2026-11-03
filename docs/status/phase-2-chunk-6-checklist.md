# Phase 2 chunk 6: Dwayne's hands-on checklist

What this is: chunk 6 item X10's short checklist for Dwayne (build session M8, 2026-11-02), in plain words, each step with what you should see. It covers what chunk 6 changed that you see (the document's units, Insert and Export DXF and SVG, the notch's profile, from item X12 in build session M9 the modify tools on an arc turning right, and from items X13 to X15 in build session M10 the phase-close pass's Fillet, Break, Scale and Move fixes, and from items X16 and X17 in build session M11 its import, dimension, dialog and Parameters fixes) and the Confirm rows decision 169 named (DX23 to DX25) and S120's "40.0 mm". The phase-close explore pass's defects are all fixed (decision 175); the merge waits for your word.

## Start

Open a PowerShell window in `C:\Users\dwayn\Documents\jjcad` and run, one at a time:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
python -m jjcad --sample
```

JJ CAD opens with the sample box. Press **Ctrl+N** for a new empty document before step 1 (choose Don't Save if asked).

## The steps

1. **The notch's profile (X11, decision 170).** Click **Create Sketch**, then the **XY** square. Press **L** and click these corners in turn, counting 10 mm grid squares from the origin: (-100, 10), (-10, 10), (-10, 65), (-45, 65), (-45, 55). From that last point, press and **drag** to (-65, 55) and let go: a half-circle arc dipping down to y = 45. Click (-65, 65), (-100, 65), then (-100, 10) to close; press **Esc**.
   - Expected: the card is shaded light grey; the notch is not: above the arc, between its two straight sides, you see the dark background and the grid, and the half circle below the arc's ends is background too. Before the fix the whole circle was grey.
2. **Change Active Units (X2).** In the Browser, under **Document Settings**, rest the pointer on **Units: mm**: a small ruler button appears at the row's right end. Click it, choose **Inch**, click **OK**.
   - Expected: the row reads **Units: in**; nothing on the canvas moves. Press **D**, click the card's bottom line and place the dimension: it reads about **3.54** (90 mm). Press **Ctrl+Z** twice: the dimension goes, then the row reads **Units: mm** again.
3. **S120's "40.0 mm" (a confirm step).** Switch to **Inch** again (step 2). Draw a new line, dimension it (**D**, click it, place it) and press **Enter** without typing. Open **Change Parameters** (the fx button on the Solid tab, or press **S** and type `parameters`).
   - Expected as built: the dimension's expression reads its millimetres written out (for example **40.0 mm**), not a bare number in inches. Confirm or tell the planner chat: does Fusion write the measured value in the document's unit (inches) instead? Switch back to **mm** afterwards.
4. **Insert DXF with no sketch open (X4; DX1, DX2, DX23).** Click **Finish Sketch**. On the **Solid** tab click **Insert DXF**, click the **XY** square, click **Select DXF File...** and pick `tests\data\r12_bracket.dxf`. Click **OK**.
   - Expected: Insert Mode starts at **Single Sketch** (DX1); the bracket's curves appear in the Fix green, their ends joined without badges (DX2); the new sketch is left **closed**: it is listed in the Browser and you are not editing it (DX23). The status bar says how many curves came in and that the file has no units.
   - Then: click **Insert DXF** again and press **Esc** (or **Cancel**) before OK: nothing is added, no new sketch, no new timeline step (DX23).
5. **Insert SVG (X7; DX24, DX25).** On the **Solid** tab click **Insert SVG**.
   - Expected: the file selection opens first (DX25); pick `tests\data\insert_flag.svg`, then click the **XY** square. A manipulator appears on the flag. Tick **Horizontal Flip**: the flag mirrors about its own box centre, and a **Z Angle** typed afterwards turns the mirrored flag (DX24). Drag the **Y** arrow **up**: **Y Distance** gets smaller (Autodesk's help: positive Y is down; DX24). Click **OK**: the curves arrive fixed in a new sketch, left closed.
6. **Export DXF and Export SVG (X5, X8).** Right-click **Sketch1** in the Browser, choose **Export DXF...**, click **OK**, save to your Desktop. Then, with Sketch1 still selected in the Browser, click the **Export SVG** button beside Save on the Quick Access bar (after Export DXF): its **Sketch** box shows Sketch1; click **OK** and save beside it.
   - Expected: both files are written. Double-click the `.svg` file: your browser shows the card holder's outline at its true size (92 x 57 mm with its 1 mm margin, if you print or measure it).
7. **Open a DXF (X4).** Press **Ctrl+O**, set the file type to DXF, open the `.dxf` you exported in step 6.
   - Expected: a new document with one sketch on XY holding the same outline, fixed (green).
8. **The golden batch.** Open `golden_pending\handson\REVIEW.md` and the contact sheets beside it (`contact_sheet_p2c1.png` to `contact_sheet_p2c6.png`). 476 older views differ only where chunk 6 changed the window frame (the two new buttons, the Insert panel, the Units row), and three are the retaken notch views (step 1's fix on screen).
   - Expected: if they read right to you, tell the planner chat "approve the batch"; the next session runs `python tools/golden.py promote --handson` with their names.
   - Answered by decision 173 (2026-11-02): all 479 views approved and promoted by session M9 (`python tools/golden.py promote --handson --all`); nothing left to do for this step.
9. **Trim an arc turning right (X12, decision 174).** Press **Ctrl+N** (Don't Save), click **Create Sketch**, then the **XY** square. Press **L**, click (-40, 0) and (-10, 0); from (-10, 0) press and **drag** down to (0, -10) and let go: a quarter arc leaving the line to the right and curving down (it turns clockwise). Press **Esc**. Press **L** again, click (-5, 5) and (-5, -15), press **Esc**: a short line across the arc. Press **T** and rest the pointer on the arc to the right of that line, about (-1.3, -5).
   - Expected: only that piece of the arc, from the line to the arc's end at (0, -10), turns red; the rest stays blue. Click: that piece is gone, and the arc from the corner to the line keeps its curve down to the right. Before the fix Trim said "The arc meets other curves only at its ends, so there is nothing to trim" and nothing turned red.

10. **Fillet keeps to the corner you picked (X13, decision 177).** Press **Ctrl+N** (Don't Save), **Create Sketch**, **XY**. Press **L**, click (0, 0), (40, 0), (40, 40), **Esc**: an L. Press **F**, click the bottom line 5 mm from the corner at (35, 0), then the right line at (40, 5), type `20`, **Enter**.
    - Expected: an R20 arc rounds the corner; the bottom line now ends at (20, 0) and the right line starts at (40, 20). Before the fix: "The fillet does not fit on the line: it would reach past its far end".
    - Then draw two lines that do not meet, (0, -20) to (20, -20) and (30, -15) to (30, 10); **F**, click both: refused, "The lines do not meet: the fillet would touch ... beyond its near end, and Fillet does not lengthen a line" (decision 177). Confirm or tell the planner chat whether Fusion lengthens them instead (no Autodesk page settles it, U79).
11. **Break at a touch and at a junction (X14).** In a new sketch: a circle at (0, 0) of radius 10 (**C**); a line from (-8, 10) to (8, 10), touching its top; a line from (0, -10) to (30, -10), ending tangent at its bottom; a line from (5, -15) to (5, 15). Click **Break**, click the circle.
    - Expected: "Broke this circle into 3 pieces": cut where the vertical line crosses it twice and at the bottom, where the long line ends on it; not at the top, where the short line only touches and runs on.
12. **Scale an offset source alone (X15).** In a new sketch: **L** from (-30, 10) to (10, 10), then press and drag from (10, 10) a tangent arc curving down and round; **Esc**. Press **O**, click the line (its chain of two is picked), move the cursor above the line, type `2`, **OK**. Then **Scale**: click the arc alone, **Point**: the sketch origin, Scale Factor `0.5`, **OK**.
    - Expected: "Scaled this arc by 0.5 about the sketch origin" and nothing removed; the line still meets the arc and follows it; the offset copies follow, 2 mm out. Before the fix the joint, the offset and its dimension were removed.
13. **A held move goes whole or not at all (X15).** In a new sketch: **L** from (-45, 40) to (-25, 40), **Esc**; **D**, click the sketch origin, then the line's left end, place a vertical dimension (40), **Esc**. Select the line, **M**, Translate, Y Distance `10`, **OK**.
    - Expected: refused, "This line cannot move that way: its constraints hold it where it is", nothing moves. With X Distance `10` instead the line moves 10 mm right, its length kept. Before the fix it turned and grew to 22.36 mm.
14. **Imports and dimensions (X16, decision 176).** Press **Ctrl+N** (Don't Save). On the **Solid** tab click **Insert DXF**, click the **XY** square, pick `tests\data\no_units.dxf`, set **Units** to **in**, **OK**. Double-click the new sketch in the Browser.
    - Expected: the status bar reads "...: Fully constrained" (it held an elliptical arc; before the fix "1 degree of freedom").
    - Then in a new sketch: two lines; **D** on the first, type `40`, **Enter**; **D** on the second, type `d1`, **Enter** (it reads **fx: 40**). Click d1's text and press **Del**: the status bar says "d2 used d1 and now holds its value, 40 mm" and d2 reads **40** without fx:. **Ctrl+Z**: d1 is back and d2 reads fx: 40 again. Confirm or tell the planner chat whether Fusion refuses the delete instead (no Autodesk page settles it, U78).
    - Step 3's **Enter** with nothing typed now keeps the measured value exactly, as **Esc** does; before, it wrote the box's rounded inch figure back.
15. **Dialogs and Parameters (X17).** Press **S**, type `units`, **Enter**; choose **Inch**; press **Esc**. Then open it again, click on the canvas, press **Esc**; then the same inside a sketch. Then click **Export DXF** on the app bar, click inside its dialog, press **Esc**; then **Export SVG**, **Esc**.
    - Expected: each dialog closes on the first Esc and nothing changes (the Browser still reads **Units: mm**, no file is asked for). Before the fix each stayed open.
    - Then with no sketch open: **Solid** tab, **Insert SVG**, pick `tests\data\insert_flag.svg`, click the **XY** square; press **Ctrl+Z**: the dialog closes and the sketch is gone; press **Ctrl+Y**: nothing comes back (before the fix an empty sketch came back).
    - Then **Change Parameters**, **Add**, `w`, **Tab**, `25`, **Enter**: the row reads Unit **mm**, Value **25 mm**. Change Active Units to **Inch**: the row still reads **25 mm** (before: 0.9843 in). A new parameter typed `25` in the inch design means 25 inches and reads **635 mm**: Fusion's own parameter units (Unit **in** for it) are backlog row P36.

Tell the planner chat PASS or FAIL for each step, with a screenshot of anything that looks wrong.
