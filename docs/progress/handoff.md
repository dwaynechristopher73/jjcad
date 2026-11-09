# Hand-off note: build session PL15 (chunk 6b's fifteenth session: UP1, M-J, N16, N17), 2026-11-09

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 262, S1 to S105 and M1 to M3 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- Step 0 recorded decisions 259 to 262 (Pillow 13.0.0, the digest's read permission, the quick gate's idle-input wait, the installers' notices file) and added items UP1 and M-J.
- UP1 passed: Pillow 13.0.0 through decision 236's steps; every chunk's hands-on script on it, 619 of 622 views unchanged, the three others F14's point marker (S103: the rollback tag stays local, the root `CHANGELOG.md`).
- M-J passed: a quick gate whose run reaches a UI test takes the desktop lock and waits for idle input first; the minutes waited are logged apart from decision 113's mean.
- N16 passed: Line's press-drag from inside a line (its midpoint too) draws a perpendicular line, from an arc a tangent one (Confirm row U98, S104). N17 passed: Toggle Curvature Display opens Setup Curvature Display, Density and Scale (Confirm row U99, S105).
- No red run. Hand-off gate: `python tools/gate.py full`, in the report.

## Items left

- N18 to N23 and N25 to N30, `tools/make_prompt.py` taking them in file order.

## Open points for Dwayne

- After the merge into `main`: dispatch the digest once (`gh workflow run upstream-digest.yml`) and read its issue.
- For the planner chat: Pillow 12.3.0's rollback tag `pin/pillow-12.3.0` is on this PC only, since a pushed tag starts a tests run (S103); push it by hand, or give `tests.yml` a branch filter, if a remote copy is wanted.
- For the planner chat: Confirm rows U98 (N16's press-drags) and U99 (Setup Curvature Display's controls) built to the least mechanism; the three hands-on goldens UP1's promotion replaced, kept in `handson_golden/.replaced` (`golden.py kept --handson`); N16's and N17's ten views were new.
- S66: p2c5's framing in one whole run of four. S68: `p2c3.step_00_sketch`'s origin hover by timing.

## Minors decided

- UP1's, M-J's, N16's and N17's review notes taken in their commits or answered in S103 to S105, one line each in the report.
- Carried notes:
  - Body IDs are numbered at each regeneration (S49): ROADMAP's Phase 2.5 E2 carries it.
  - `badges.py` reads a direction over one millimetre, so a badge below a pixel a millimetre is offset the wrong way: for N21 (S54). N16's tangent line has its point-on-curve badge half under a Tangent badge: for N21 too.
  - After a value box's refusal is answered the bar stays empty while the tool waits (S50, S51).
  - `p2c6.frame` stops at the first wheel notch inside 0.8 of its aim, or at 16 notches short of it (S55, S83): with decision 209's `frame` work, N22.
  - Text, Edit Text and the Insert dialogs keep their messages until OK or Cancel (S40). Where two fields do not read, the words stay the first's until all read (S46).
  - Older, carried: for N22 the Sketch row's scroll bar hides its panel names; a copy's side is judged for one-to-one links in a Translate only (S35, S36); a row goes to the bottom on a rename and on a delete's undo; the Browser's sketch row goes unlit after a step that keeps it (S49).
  - For a later script pass: p2c3 step 2's `FAIL:` line inside a NEEDS-HUMAN step; p2c3 step 8's new line; the Length box's caret in `p2c3.step_07_boxes` and `step_07_padlock` (S4); `p2c5.step_13_distance_d` (S8); p2c5 step 12's note expecting schema 8 (the file is 9). U85 stays for the research assistant.
  - Later method items, not reached: `--steps` on p2c4 or p2c5 clears that chunk's other views; a quick gate that reaches `jjcad/ui/viewer` runs about 1,340 tests in 11 minutes; a change to the tools the whole suite reaches runs the quick gate at the full level (13 minutes); the gate's record names no Pillow version (UP1's review).
  - For the next Pillow move: 13.0.0 deprecates `Image.getdata()` (gone in 14) at five hands-on call sites (`docs/kb/licences.md`).

## Method changes

- None this session (M-J is a method item built to its decision; no M-entry).
