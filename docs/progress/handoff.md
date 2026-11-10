# Hand-off note: build session PL18 (chunk 6b's eighteenth session: N22 built, in progress), 2026-11-10

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 265, S1 to S120 and M1 to M3 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- The session ran on Fable 5.2 at its default effort (decision 264); decision 265 recorded with its edits (`b0c578b`).
- N22 is in progress, handed off mid-item at its commit `515de4d` (the session's context passed 69 percent; decision 155). Built and tested: Fusion's toolbar panels (plugin API 1.14, S117), the overlay on its geometry (S118), `p2c6.frame` and the hands-on scripts' way to a tool (S119), p2c6b's step 26; the 18 screen goldens read and promoted.
- N22 has had its quick gate (2396 passed), this hand-off's full gate and the screen gate, and nothing else of the item routine: no reviewer round, no real-input run.
- No hands-on script has run since N22's change: every chunk's script reaches tools another way now (`driver.run_from_toolbar`, `run_from_menu`, p2c4's `pick_dropdown`), `frame` zooms to its aim, and four checks were rewritten (S120). Expect script failures in the first `--all` run; they are the scripts' until read otherwise.
- Every hands-on view of p2c1 to p2c6b moves with N22 (the canvas 27 px taller, the toolbar row, the overlay a row or two lower, `frame`'s zoom), on top of S110's views of N20 and N21: none is read or promoted.
- No red run. Hand-off gate: `python tools/gate.py full` and `python tools/gate.py screen`, in the report.

## Items left

- N22, in progress: (1) the reviewer's one round on `b0c578b..515de4d` (`.gate/review/N22.diff`); (2) `python tools/handson_check.py --all`, the scripts' failures fixed, every moved view read by its cause (the planner's note: N20's wider navigation bar, N21's badges, S112 and S113's theme looks, N22's row, canvas height, overlay and `frame`) and promoted, then a whole run PASS; (3) step 26's views; (4) `items.py pass N22`. Then N23 and N25 to N30.

## Open points for Dwayne

- For the planner chat: N22's drop-downs hold a family's variants as a submenu (Autodesk's "Create > Rectangle > 2-Point Rectangle"), not decision 263's flat list with separators (S117). Say if the flat list is wanted all the same.
- For the planner chat: no Inspect panel and no Select panel are shown: JJ CAD has no Curvature Comb Analysis (N17 built the sketch's Toggle Curvature Display) and no Select command, so each would open an empty list (S117). Say if their names should show anyway, or if a Select command should be built.
- For the planner chat: icons alone on every toolbar tab, the Solid tab's too (S117); the 18 screen goldens promoted; Confirm row U102; the planner's note on `step_18`'s 26 px status box is not checked yet (no real-input run this session).
- A real-input run needs Google Drive's "Folder location changed" window answered or Drive quiet (S112).
- After the merge into `main`: dispatch the digest once (`gh workflow run upstream-digest.yml`) and read its issue. Pillow 12.3.0's rollback tag `pin/pillow-12.3.0` is on this PC only (S103).
- S66: p2c5's framing in one whole run of four. S68: `p2c3.step_00_sketch`'s origin hover by timing. S116: `p2c6b.step_19_new_design`'s origin squares lit in one whole run of two.

## Minors decided

- None new: N22's review is the next session's.
- Carried notes:
  - Body IDs are numbered at each regeneration (S49): ROADMAP's Phase 2.5 E2 carries it.
  - After a value box's refusal is answered the bar stays empty while the tool waits (S50, S51).
  - Text, Edit Text and the Insert dialogs keep their messages until OK or Cancel (S40). Where two fields do not read, the words stay the first's until all read (S46).
  - Older, carried: a copy's side is judged for one-to-one links in a Translate only (S35, S36); a row goes to the bottom on a rename and on a delete's undo; the Browser's sketch row goes unlit after a step that keeps it (S49).
  - For a later script pass: p2c3 step 2's `FAIL:` line inside a NEEDS-HUMAN step; p2c3 step 8's new line; the Length box's caret in `p2c3.step_07_boxes` and `step_07_padlock` (S4); `p2c5.step_13_distance_d` (S8); p2c5 step 12's note expecting schema 8 (the file is 9). U85 stays for the research assistant.
  - Later method items, not reached: `--steps` on p2c4 or p2c5 clears that chunk's other views; a change to the tools the whole suite reaches runs the quick gate at the full level (20 minutes for N22's); the gate's record names no Pillow version (UP1's review); the full gate does not run a changed UI test at 1024 x 728 (N21).
  - For the next Pillow move: 13.0.0 deprecates `Image.getdata()` (gone in 14) at five hands-on call sites (`docs/kb/licences.md`).
  - A badge of a stack chooses its side at the canvas's edge alone, so a column right at the edge can split (S115).
  - New, N22's: the app bar's row still scrolls in a window under about 800 px wide, its bar over the buttons' foot (S117); the hand-written KB pages (02, 06, 07-B6, 09) still describe the scrolling row, for the chunk's close-out update; a QTest click on a family's entry opened no submenu in one whole UI run, cause not found, the tests use the arrow keys (S120).

## Method changes

- None this session.
