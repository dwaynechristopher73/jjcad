# Hand-off note: build session PL13 (chunk 6b's thirteenth session: F13, F14), 2026-11-09

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 257, S1 to S100 and M1 to M3 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- Step 0 recorded decisions 251 to 257 (JJ Control, the `.jjjob` package, platforms, controllers, safety lines, placement, kept goldens) with their ROADMAP, charter, CLAUDE.md and KB edits, and committed the research doc they rest on.
- F13 passed: a driven row of the Parameters dialog reads the design as it now stands after each automatic update; regeneration still replays the stored values (review blocker fixed; S97, S98). Confirm row U97: an expression naming a driven dimension.
- F14 passed: a sketch point's marker is drawn whole wherever it stands (a custom OCCT program puts each sprite's centre on the pixel grid, GLSL 1.20; S99, S100).
- Runs 681 (a runner timing tier) and 682 (Mesa refused the first marker program) red, each fixed by its own commit (S99; the run-681 commit).
- Hand-off gate: `python tools/gate.py full`, in the report.

## Items left

- M-H, M-I, N16 to N23 and N25 to N30, `tools/make_prompt.py` taking them in file order.

## Open points for Dwayne

- For the planner chat: the 9 hands-on goldens this session replaced (`python tools/golden.py kept --handson`; decision 257: the planner chat clears them).
- Confirm row U97 (F13's review): whether Fusion gives an expression naming a driven dimension the same compute's measurement.
- Mesa is not on this PC (a download is yours to allow): the marker program was checked on llvmpipe by the hosted ui job only.
- S66: p2c5's framing in one whole run of four. S68: `p2c3.step_00_sketch`'s origin hover by timing.

## Minors decided

- F13's review notes (rounds 1 and 2) and F14's (round 1) taken in their commits or answered in S97 and S99, one line each in the report.
- Other chunks' hands-on goldens of clicked points may hold the broken marker F14 fixed: within tolerance in p2c4's other 99 views; the next whole run reads any that move (S100).
- M-H, for its builder: the gate's 30-second countdown and the hands-on 5-second one become one check, Windows' last-input time (`GetLastInputInfo`) waited on until 300 s quiet, `.gate/dwayne-here` holding it; the hands-on input guard calls the same pause before every input, pointer moves too. The prompt linter lets "idle-input" through, not "idle" alone (S56).
- Carried notes:
  - Body IDs are numbered at each regeneration (S49): ROADMAP's Phase 2.5 E2 carries it.
  - `badges.py` reads a direction over one millimetre, so a badge below a pixel a millimetre is offset the wrong way: for N21 (S54).
  - After a value box's refusal is answered the bar stays empty while the tool waits (S50, S51).
  - `p2c6.frame` stops at the first wheel notch inside 0.8 of its aim, or at 16 notches short of it (S55, S83): with decision 209's `frame` work, N22.
  - Text, Edit Text and the Insert dialogs keep their messages until OK or Cancel (S40). Where two fields do not read, the words stay the first's until all read (S46).
  - Older, carried: for N22 the Sketch row's scroll bar hides its panel names; a copy's side is judged for one-to-one links in a Translate only (S35, S36); a row goes to the bottom on a rename and on a delete's undo; the Browser's sketch row goes unlit after a step that keeps it (S49).
  - For a later script pass: p2c3 step 2's `FAIL:` line inside a NEEDS-HUMAN step; p2c3 step 8's new line; the Length box's caret in `p2c3.step_07_boxes` and `step_07_padlock` (S4); `p2c5.step_13_distance_d` (S8); p2c5 step 12's note expecting schema 8 (the file is 9). U85 stays for the research assistant.
  - Later method items, not reached: a commit of `tools/handson/goldens.json` alone runs about 140 tests in the quick gate; `--steps` on p2c4 or p2c5 clears that chunk's other views; a quick gate that reaches `jjcad/ui/viewer` runs about 1,340 tests in 11 minutes.

## Method changes

- None this session.
