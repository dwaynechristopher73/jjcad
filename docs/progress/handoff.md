# Hand-off note: build session PL11 (chunk 6b's eleventh session: F10, F11), 2026-11-08

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 250, S1 to S92 and M1 to M3 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- Step 0 recorded decisions 249 (Q15 answered: the default home view, U95) and 250 (P61 in Phase 2.5); F12 and N24 now follow F11 (S87).
- F10 passed: Change Parameters is Fusion's Parameters dialog, modal, over the canvas, a `dialog` region slot, plugin API 1.13.0 (S88, S89).
- F11 passed: a Fix on a point greens that point, not its curve, open or finished sketch; p2c2 step 5's views promoted (S91, S92).
- F10 moved views in every chunk: the table views and every region view holding the Command panel (the right column re-split); read and promoted in F12's whole run (S90).
- The first closing commit's run 666 went red on a test helper that read the keyboard's widget for the Unit drop-down (S94); fixed by `a9ca7e1`, run 667 green.
- Hand-off gate: `python tools/gate.py full`, in the report.

## Items left

- F12 with N24 (decision 249), then M-H, M-I, N16 to N23 and N25 to N30, `tools/make_prompt.py` taking them in file order.

## Open points for Dwayne

- F12's whole `--all` run also reads and promotes F10's moved views with S90's causes; F10's reordered table steps in p2c4 (4, 15) and p2c6 (9, 20) run there first by real input.
- For the planner chat: PL11's 3 kept hands-on goldens (`python tools/golden.py kept --handson`): p2c2 step 5's fixed, conflict and redundant views (F11).
- Until F12: a whole run still loses p2c6b steps 16 and 17's line (S80).
- S66: p2c5's framing in one whole run of four. S68: `p2c3.step_00_sketch`'s origin hover by timing.

## Minors decided

- F10's reviewer notes taken or answered in S89; F11's in S92, one line each in the report.
- Carried notes, kept here so the prompt has room for its items:
  - M-H will meet the linter's word check: decision 215's own words say "5 minutes idle"; `lint_prompt.py` lets "idle-input" and "idle input" through, not "idle" alone (S56).
  - Body IDs are numbered at each regeneration (S49): ROADMAP's Phase 2.5 E2 carries it.
  - `badges.py` reads a direction over one millimetre, so a badge below a pixel a millimetre is offset the wrong way: for N21 (S54).
  - After a value box's refusal is answered the bar stays empty while the tool waits (S50, S51).
  - `p2c6.frame` stops at the first wheel notch inside 0.8 of its aim, or at 16 notches short of it (S55, S83): with decision 209's `frame` work, N22.
  - Text, Edit Text and the Insert dialogs keep their messages until OK or Cancel (S40). Where two fields do not read, the words stay the first's until all read (S46).
  - Older, carried: for N22 the Sketch row's scroll bar hides its panel names; a copy's side is judged for one-to-one links in a Translate only (S35, S36); a row goes to the bottom on a rename and on a delete's undo; the Browser's sketch row goes unlit after a step that keeps it (S49).
  - For a later script pass: p2c3 step 2's `FAIL:` line inside a NEEDS-HUMAN step; p2c3 step 8's new line; p2c3 step 10's 1.5 mm tolerance and its "60" text (the dragged label is d1 now); p2c5 step 3's hover reading; the Length box's caret in `p2c3.step_07_boxes` and `step_07_padlock` (S4); `p2c5.step_13_distance_d` (S8). U85 stays for the research assistant.
  - Later method items, not reached: a commit of `tools/handson/goldens.json` alone runs about 120 tests in the quick gate now; `--steps` on p2c4 or p2c5 clears that chunk's other views, and `handson_check.py --chunk p2c6b --steps` ran the whole script (S90); a quick gate that reaches `jjcad/core` or a hands-on script runs about 1960 tests in 12 minutes.

## Method changes

- None this session.
