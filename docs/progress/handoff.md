# Hand-off note: build session PL8 (chunk 6b's eighth session: M-G, N14, N15), 2026-11-07

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 231, S1 to S69 and M1, M2 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- Step 0 recorded decisions 230 (F10, Change Parameters as Fusion's dialog) and 231 (M-G first).
- M-G passed: hands-on views are region views with a state check; `golden.py read --handson` records a full-size reading before `promote --handson`, which keeps each replaced golden in `handson_golden/.replaced/` (S62 to S64). 609 region goldens.
- N14 passed: a tool's start keeps the Sketch row and scrolls its lit button into view; a split button no longer stays hover-grey after its menu (S65, S67, S68).
- N15 passed: the mirror selector test, Q13's three minors in `App.descendants`, the solver-case floor at 100, p2c4 step 9's caption re-read (S69).
- Hand-off gate: `python tools/gate.py full`, in the report.

## Items left

- F7, F8, F9, F10, M-H, then N16 to N30, `tools/make_prompt.py` taking them in file order.

## Open points for Dwayne

- For the planner chat: check the 697 hands-on goldens PL8 replaced (602 views) (`python tools/golden.py kept --handson`; clear the checked with `checked --handson`), each change's cause in S64 and S68.
- S66: p2c5's framing differed in one whole run of four (every canvas view panned 0.027 mm in x; an open known issue in STATUS.md); fix the script keeping the goldens' framing, proven by two whole runs alike.
- For the planner chat (S64): a Fix on a line's end draws the whole line green (`display.fixed_entities`); the reference's "geometry turns green" does not settle it: a Confirm row if no Autodesk source does.
- `p2c3.step_00_sketch`'s origin point is hover-lit or not by the pointer's timing after the zoom (S68): its golden can flip between runs; park the pointer off the origin in the script.
- `.gate/pl6-replaced-goldens/` (PL6's hand copies) is now superseded by the tool's own kept goldens; the planner chat may clear it after its check.

## Minors decided

- M-G's, N14's and N15's reviewer notes: taken or answered in S63, S65 and S69, one line each in the report.
- Carried notes, kept here so the prompt has room for its items:
  - M-H will meet the linter's word check: decision 215's own words say "5 minutes idle"; `lint_prompt.py` lets "idle-input" and "idle input" through, not "idle" alone (S56).
  - Body IDs are numbered at each regeneration (S49): ROADMAP's Phase 2.5 E2 now carries it.
  - `badges.py` reads a direction over one millimetre, so a badge below a pixel a millimetre is offset the wrong way: for N21 (S54).
  - After a value box's refusal is answered the bar stays empty while the tool waits (S50, S51).
  - `p2c6.frame` stops at the first wheel notch inside 0.8 of its aim (S55): with decision 209's `frame` work, N22.
  - Text, Edit Text and the Insert dialogs keep their messages until OK or Cancel (S40). Where two fields do not read, the words stay the first's until all read (S46).
  - Older, carried: for N22 the Sketch row's scroll bar hides its panel names; a copy's side is judged for one-to-one links in a Translate only (S35, S36); a row goes to the bottom on a rename and on a delete's undo; the Browser's sketch row goes unlit after a step that keeps it (S49).
  - For a later script pass: p2c3 step 2's `FAIL:` line inside a NEEDS-HUMAN step; p2c3 step 8's new line; p2c3 step 10's 1.5 mm tolerance and its "60" text (the dragged label is d1 now); p2c5 step 3's hover reading; the Length box's caret in `p2c3.step_07_boxes` and `step_07_padlock` (S4); `p2c5.step_13_distance_d` (S8). U85 stays for the research assistant.
  - Later method items, not reached: a commit of `tools/handson/goldens.json` alone runs about 120 tests in the quick gate now; `--steps` on p2c4 or p2c5 clears that chunk's other views.

## Method changes

- None this session (M-G is an item, decision 216).
