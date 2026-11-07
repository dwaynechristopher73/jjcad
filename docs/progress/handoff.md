# Hand-off note: build session PL7 (chunk 6b's seventh session: M-F, N13), 2026-11-07

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 229, S1 to S61 and M1, M2 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- Step 0 recorded decisions 210 to 229 and made the planner chat's section B edits; M-F, F9, M-H and M-G are on the item list.
- M-F passed: `make_prompt.py` and the template take the standing-rules range, the 30-second line, five open-point lines, the merge block with a chunk's last open items, and the planner chat's new decisions from the git-ignored `docs/research/planner-decisions.md`; the header carries the body's digest, so `lint_prompt.py` fails a hand edit (S56, S57).
- N13 passed: badges at one point in a row, the grid on its own Z layer under the active sketch, the value boxes on the side that covers least of the rubber band, the table's column at 352 px, the strip shared two to one (S58, S60).
- Step 14's five views read PASS, not promoted from a lone `--steps` run (S61); hand-off gate: `python tools/gate.py full`, in the report.

## Items left

- First the whole p2c6b script and `python tools/handson_check.py --all` (S61), then N14, N15, F7, F8, F9, M-H, M-G and on, `tools/make_prompt.py` taking them in file order.

## Open points for Dwayne

- First, before N14: run the whole p2c6b script and `handson_check.py --all`; N13 moves views in every chunk (the table 12 px wider, the boxes' side, the grid tinted under fills, the strip); read each changed view at full size and promote it with its cause (S61).
- For Dwayne (S59): with Change Parameters open in a sketch at 1366 x 768 the Sketch Palette shrinks to its title and two rows; Fusion shows Change Parameters as a dialog of its own. Keep it docked, or float it as Fusion does?
- From M-F: the planner chat writes new decisions to `docs/research/planner-decisions.md` (git-ignored, numbered lines as in `pl7-decisions.md`); the generated prompt asks the first docs commit to record those above the last.
- Until M-G, keep each replaced golden in `.gate/` as PL6 did (decision 209). The other notes are under Minors decided in `docs/progress/handoff.md`.

## Minors decided

- M-F's and N13's reviewer notes: taken or answered in S57 and S60, one line each in the report.
- Carried notes, kept here so the prompt has room for its items:
  - For N14: S39's five views of Trim's and Fillet's button out of the row (`p2c5` steps 1 and 4).
  - M-H will meet the linter's word check: decision 215's own words say "5 minutes idle"; `lint_prompt.py` lets "idle-input" and "idle input" through, not "idle" alone (S56).
  - Body IDs are numbered at each regeneration (S49): ROADMAP's Phase 2.5 E2 now carries it.
  - `badges.py` reads a direction over one millimetre, so a badge below a pixel a millimetre is offset the wrong way: for N21 (S54).
  - After a value box's refusal is answered the bar stays empty while the tool waits (S50, S51).
  - `p2c6.frame` stops at the first wheel notch inside 0.8 of its aim (S55): with decision 209's `frame` work, N22.
  - Enter with nothing picked and Move/Copy: F8 (decision 208). Text, Edit Text and the Insert dialogs keep their messages until OK or Cancel (S40). Where two fields do not read, the words stay the first's until all read (S46).
  - Older, carried: for N22 the Sketch row's scroll bar hides its panel names; a copy's side is judged for one-to-one links in a Translate only (S35, S36); a row goes to the bottom on a rename and on a delete's undo; the Browser's sketch row goes unlit after a step that keeps it (S49).
  - For N15: p2c3 step 2's `FAIL:` line inside a NEEDS-HUMAN step; p2c3 step 8's new line; p2c3 step 10's 1.5 mm tolerance; p2c5 step 3's hover reading; the Length box's caret in `p2c3.step_07_boxes` and `step_07_padlock` (S4). `p2c5.step_13_distance_d` (S8). U85 stays for the research assistant.
  - Later method items, not reached: a commit of `tools/handson/goldens.json` alone runs about 930 tests in the quick gate; `--steps` on p2c4 or p2c5 clears that chunk's other views.

## Method changes

- None this session (M-F is an item, decision 218).
