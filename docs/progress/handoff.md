# Hand-off note: build session PL16 (chunk 6b's sixteenth session: N18, N19, N20 begun), 2026-11-09

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 262, S1 to S109 and M1 to M3 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- N18 passed: 2-Tangent and 3-Tangent Circle refuse an arc or a circle in plain words naming it (Fusion's lines only, decision 211; departure 13 and backlog P4 closed; S106).
- N19 passed: an arc's middle is a midpoint snap Shift forces, and Midpoint takes a point and an arc (S107; round 1: 2 majors fixed in `cdc695e`, S108; Confirm row U100).
- p2c6b run whole by real input on `cdc695e`: every step PASS; steps 22 and 23's 10 new views read and promoted (`4566067`).
- N20 in progress: Grid Settings from the navigation bar's Grids and Snaps menu, Fixed's major and minor lines and snap, the grid's scale along an orbited view's short axis (Confirm row U101, backlog P62, S109); first commit `6210cb9` with the 18 screen goldens the wider bar moved.
- No red run. Hand-off gate: `python tools/gate.py full`, in the report.

## Items left

- N20 (in progress: its full gate, its review, hands-on step 24, and an `--all` run with every hands-on view the wider navigation bar moved read and promoted, decision 183), then N21 to N23 and N25 to N30, `tools/make_prompt.py` taking them in file order.

## Open points for Dwayne

- After the merge into `main`: dispatch the digest once (`gh workflow run upstream-digest.yml`) and read its issue.
- For the planner chat: Pillow 12.3.0's rollback tag `pin/pillow-12.3.0` is on this PC only (S103); push it by hand, or give `tests.yml` a branch filter, if a remote copy is wanted.
- For the planner chat: Confirm rows U100 (Shift over an arc in Line, the tangent kept) and U101 (Grid Settings' dialog, an app-wide preference); backlog P62 (the rest of the Grids and Snaps menu); the 18 screen goldens `6210cb9` promoted (the navigation bar, and 8 pixels where the ViewCube's letters cross a grid line, cause not traced).
- S66: p2c5's framing in one whole run of four. S68: `p2c3.step_00_sketch`'s origin hover by timing.

## Minors decided

- N18: no review round (a message's wording, decision 138); the refusal of a pick stays until the next message (decision 57), S106.
- N19's notes: case 183 taken; the Tangent badge after a press-drag from an arc's middle is N21's; the line form and a fixed point's move answered as before N19 (S108).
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

- None this session.
