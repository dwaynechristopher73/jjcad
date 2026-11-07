# Hand-off note: build session PL6 (chunk 6b's sixth session: F5, F6, N12), 2026-11-06

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 209, S1 to S55 and M1, M2 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- F5 passed: a step takes what it removes out of the selection, its label with it, on all four roads (S48, S49, U90).
- F6 passed: a placed dimension puts the first prompt back; a commit the safety net refused keeps its words and opens no box (S50, S51).
- S52, found reading a view: a dimension was not drawn below about a pixel a millimetre, and read a few degrees off above it; its direction is read over a span now.
- N12 passed: a closed spline smooth all the way round, in the same form (S53, U91); the right column given back when Change Parameters closes (S53, S54).
- 162 hands-on views and 1 test golden promoted, each read at full size (S55); hand-off gate: `python tools/gate.py full`, in the report.

## Items left

- N13, N14, N15, F7, F8 and on, `tools/make_prompt.py` taking them in file order. N13's nine cosmetics are read in the source: `docs/status/phase-2-chunk-4-decisions.md`, line 133, finding (d).

## Open points for Dwayne

- Fix item wanted: Create Sketch on an opened STEP file empties the view, with no way back but opening it again; the file is not touched (S49).
- Before N22: `golden.py` must keep each replaced golden (decision 209); this session's 159 are in `.gate/pl6-replaced-goldens/` (S55).
- For N14: S39's five views of Trim's and Fillet's button. For N13: the Sketch Palette squeezed while the table is open.
- The other notes are under Minors decided in `docs/progress/handoff.md`.

## Minors decided

- F5's, F6's and N12's reviewer notes: taken or answered in S49, S51 and S54, one line each in the report.
- Carried notes, kept here so the prompt has room for its items (`make_prompt.py` cuts items to fit its open points):
  - Body IDs are numbered at each regeneration, so removing Box1 drops a selected `Body2` that lives on as `Body1`, and a selected `Body1` comes to name the other body: no UI reaches it yet, Delete and Suppress do in Phase 4 (S49).
  - `badges.py` reads a direction over one millimetre, so a badge below a pixel a millimetre is offset the wrong way: for N21, which rebuilds badge placement (S54).
  - After a value box's refusal is answered the bar stays empty while the tool waits; bringing the prompt back touches `_drop_refusal`, two tests that pin it and every tool's `take_back` (S50, S51).
  - `p2c6.frame` stops at the first wheel notch inside 0.8 of its aim, so nine promoted views sit one notch from their old zoom (S55): with decision 209's `frame` work, N22.
  - For N14: S39's five views of Trim's and Fillet's button out of the row (`p2c5` steps 1 and 4) are N14's to put right. For N13: the Sketch Palette is squeezed to its title while the table is open at 1366 px (`p2c6b.step_13_table_open`).
  - Enter with nothing picked and Move/Copy: F8 (decision 208). Text, Edit Text and the Insert dialogs keep their messages until OK or Cancel: decision 92 came from a modify dialog (S40). Where two fields do not read, the words stay the first's until all read (S46).
  - Older, carried: for N22 the Sketch row's scroll bar hides its panel names; a copy's side is judged for one-to-one links in a Translate only (S35, S36); a row goes to the bottom on a rename and on a delete's undo; the Browser's sketch row goes unlit after a step that keeps it (S49).
  - For N15: p2c3 step 2's `FAIL:` line inside a NEEDS-HUMAN step; p2c3 step 8's new line; p2c3 step 10's 1.5 mm tolerance; p2c5 step 3's hover reading; the Length box's caret in `p2c3.step_07_boxes` and `step_07_padlock` (S4). `p2c5.step_13_distance_d` (S8): a very large preview circle, older. U85 stays for the research assistant.
  - Later method items, not reached: `make_prompt.py` gives items room before open points; a commit of `tools/handson/goldens.json` alone runs about 930 tests in the quick gate; `--steps` on p2c4 or p2c5 clears that chunk's other views.

## Method changes

- None this session.
