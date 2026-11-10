# Hand-off note: build session PL17 (chunk 6b's seventeenth session: N20 finished, N21), 2026-11-10

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 264, S1 to S116 and M1 to M3 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- The session ran on Fable 5.2 at its default effort (decision 264); decisions 263 and 264 recorded with their edits (`cb8fd21`).
- N20 passed: Grid Settings with hands-on step 24; review round 1: 2 majors fixed in `5cb222e` (minor lines built round the view only; the orbited grid on the window), S111; two gaps found by reading step 24's views and fixed in the theme: the chosen mode's mark (`8d8e705`, S112), a switched-off field drawn dim (`a930b9d`, S113).
- N21 passed: each badge near what it ties (`3c5bb16`, S114); review round 1: 3 majors fixed in `f446aed` (S115); screen goldens `mirror_result`, `sketch_curves`, `fillet_result` promoted.
- p2c6b whole by real input: 92 views promoted for N20 (`0230331`) and 10 for N21; after N21's promote one complete run had 24 of 25 steps PASS (step 19's first view with the origin squares lit, not N21's) and a second, stopped by the input guard after 21 steps, had those 21 PASS, step 19 among them (S116).
- The views of p2c1 to p2c6 that the wider navigation bar (N20), the badges' places (N21) and the theme's two fixes moved are not read or promoted: they go with N22's `--all` run, which moves them all again (S110).
- No red run. Hand-off gate: `python tools/gate.py full`, in the report.

## Items left

- N22 (decision 263's row of 25 icons and drop-downs; decision 209's changes; its `--all` run carries S110's views), then N23 and N25 to N30, `tools/make_prompt.py` taking them in file order.

## Open points for Dwayne

- After the merge into `main`: dispatch the digest once (`gh workflow run upstream-digest.yml`) and read its issue.
- For the planner chat: Pillow 12.3.0's rollback tag `pin/pillow-12.3.0` is on this PC only (S103); push it by hand, or give `tests.yml` a branch filter, if a remote copy is wanted.
- For the planner chat: decision 212's "never under the navigation bar" is built as the mirror line's column staying inside the line's length (S114); a mirror line shorter than its badges shows them closed up and overlapping (S115). Say if the bar itself should push badges away.
- For the planner chat: the theme now draws a radio button's chosen mark and a switched-off field dim in every dialog (S112, S113); U101 gained clauses on the minor lines' window and on a Fixed grid's major lines never being thinned.
- For the planner chat: 102 p2c6b hands-on goldens and three screen goldens promoted this session, the replaced hands-on copies kept for the check; S110 leaves p2c1 to p2c6's hands-on goldens behind the code until N22's `--all` run.
- A real-input run was stopped by the input guard when Google Drive showed "Folder location changed" (S112); a run needs that window answered or Drive quiet.
- S66: p2c5's framing in one whole run of four. S68: `p2c3.step_00_sketch`'s origin hover by timing. S116: `p2c6b.step_19_new_design`'s origin squares lit in one whole run of two.

## Minors decided

- N20's review notes: 1, 2, 4 and 6 taken, 3, 5 and 7 answered, 8 corrected (S111). N21's review notes: all five answered (S115).
- Carried notes:
  - Body IDs are numbered at each regeneration (S49): ROADMAP's Phase 2.5 E2 carries it.
  - After a value box's refusal is answered the bar stays empty while the tool waits (S50, S51).
  - `p2c6.frame` stops at the first wheel notch inside 0.8 of its aim, or at 16 notches short of it (S55, S83): with decision 209's `frame` work, N22.
  - Text, Edit Text and the Insert dialogs keep their messages until OK or Cancel (S40). Where two fields do not read, the words stay the first's until all read (S46).
  - Older, carried: for N22 the Sketch row's scroll bar hides its panel names; a copy's side is judged for one-to-one links in a Translate only (S35, S36); a row goes to the bottom on a rename and on a delete's undo; the Browser's sketch row goes unlit after a step that keeps it (S49).
  - For a later script pass: p2c3 step 2's `FAIL:` line inside a NEEDS-HUMAN step; p2c3 step 8's new line; the Length box's caret in `p2c3.step_07_boxes` and `step_07_padlock` (S4); `p2c5.step_13_distance_d` (S8); p2c5 step 12's note expecting schema 8 (the file is 9). U85 stays for the research assistant.
  - Later method items, not reached: `--steps` on p2c4 or p2c5 clears that chunk's other views; a quick gate that reaches `jjcad/ui/viewer` runs about 1,340 tests in 11 minutes; a change to the tools the whole suite reaches runs the quick gate at the full level (13 minutes); the gate's record names no Pillow version (UP1's review); the full gate does not run a changed UI test at 1024 x 728, so a new UI test can pass it and fail the screen gate (N21).
  - For the next Pillow move: 13.0.0 deprecates `Image.getdata()` (gone in 14) at five hands-on call sites (`docs/kb/licences.md`).
  - A badge of a stack chooses its side at the canvas's edge alone, so a column right at the edge can split (S115).

## Method changes

- None this session.
