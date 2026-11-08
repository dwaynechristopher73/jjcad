# Hand-off note: build session PL9 (chunk 6b's ninth session: F7, F8), 2026-11-07

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 247, S1 to S78 and M1 to M3 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- Step 0 recorded decisions 232 to 247 and made their edits (S70); F11 and M-I joined `items.json`.
- F7 passed: the status bar in Fusion's words (U94), Look At in words, the S list's shortcut whole, the bar emptied on another document, no hover id (S71 to S73). F8 passed: Enter with nothing picked ends Move/Copy (S74, S75).
- S76: a test of F7's moved the real pointer through `QTest.mouseMove`; removed, and `tests/unit/test_no_real_pointer_moves.py` guards decision 67.
- M3 (decision 247): the session's report rides in the closing commit at `docs/progress/reports/session-<name>-report.md`.
- Hand-off gate: `python tools/gate.py full`, in the report.

## Items left

- F9, F10, F11, M-H, M-I, then N16 to N30, `tools/make_prompt.py` taking them in file order.

## Open points for Dwayne

- First, before F9 (S77): `python tools/handson_check.py --all`; read each FAIL and NEW-VIEW at full size and promote it with its cause: F7's words, Look At, the S list, the emptied bar and the hover; F8's Move/Copy; p2c6b steps 16 and 17's new views.
- For the planner chat: place backlog row P60, Fusion's default measure (decision 217 rule 2), and list it for Dwayne.
- For the planner chat: check the 697 hands-on goldens PL8 replaced (`python tools/golden.py kept --handson`, then `checked --handson`); `.gate/pl6-replaced-goldens/` may go after it.
- S66: p2c5's framing differed in one whole run of four; fix the script keeping the goldens' framing, two whole runs alike.
- `p2c3.step_00_sketch`'s origin point is hover-lit or not by the pointer's timing after the zoom (S68): park the pointer off the origin in the script.

## Minors decided

- F7's and F8's reviewer notes: taken or answered in S72, S73 and S75, one line each in the report.
- Carried notes, kept here so the prompt has room for its items:
  - M-H will meet the linter's word check: decision 215's own words say "5 minutes idle"; `lint_prompt.py` lets "idle-input" and "idle input" through, not "idle" alone (S56).
  - Body IDs are numbered at each regeneration (S49): ROADMAP's Phase 2.5 E2 carries it.
  - `badges.py` reads a direction over one millimetre, so a badge below a pixel a millimetre is offset the wrong way: for N21 (S54).
  - After a value box's refusal is answered the bar stays empty while the tool waits (S50, S51).
  - `p2c6.frame` stops at the first wheel notch inside 0.8 of its aim (S55): with decision 209's `frame` work, N22.
  - Text, Edit Text and the Insert dialogs keep their messages until OK or Cancel (S40). Where two fields do not read, the words stay the first's until all read (S46).
  - Older, carried: for N22 the Sketch row's scroll bar hides its panel names; a copy's side is judged for one-to-one links in a Translate only (S35, S36); a row goes to the bottom on a rename and on a delete's undo; the Browser's sketch row goes unlit after a step that keeps it (S49).
  - For a later script pass: p2c3 step 2's `FAIL:` line inside a NEEDS-HUMAN step; p2c3 step 8's new line; p2c3 step 10's 1.5 mm tolerance and its "60" text (the dragged label is d1 now); p2c5 step 3's hover reading; the Length box's caret in `p2c3.step_07_boxes` and `step_07_padlock` (S4); `p2c5.step_13_distance_d` (S8). U85 stays for the research assistant.
  - Later method items, not reached: a commit of `tools/handson/goldens.json` alone runs about 120 tests in the quick gate now; `--steps` on p2c4 or p2c5 clears that chunk's other views.

## Method changes

- M3 (decision 247): the session report committed in the closing commit; `make_prompt.py` refuses a template that does not say so.
