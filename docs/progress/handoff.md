# Hand-off note: build session PP11 (Phase 2.5: E5b), 2026-11-16

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 325 and S1 to S66 of `docs/status/phase-2-5-decisions.md` in force; M1 to M11. Decisions 324 and 325 recorded with their edits (`73a044e`); M11 (the prompt template's 90 percent line).
- The session read Opus 5.5 (`claude-opus-5-5`) at effort xhigh at its start, route B under decision 318. No summary of the context; the reading at the hand-off was about 70 percent.
- E5b passed: the create tools are typed operations (`jjcad/plugins/sketch/create_ops.py`, API 1.27.0); each canvas tool collects and calls `SketchTool.operate`; `build_given` builds on a tool instance with no view (`0e4460c`). Review round 1: a blocker (a taken-back transaction's counters put back after its put-backs), fixed in `b00d912` (S65); round 2: a major (a test with no teeth), fixed in `8e50383` (S66).
- The counted list: 9 push, 33 commit, 1 mark-changed in 19 files. The replay-parity list: 261 compared UI tests. No red run (893 to 896 green).
- M-R4 not started (64 percent read after E5b; its design, gate and review could cross 90 before its last commit).

## Items left

- 17 items, in `docs/progress/items.json`'s order: M-R4, E5c to E5f, E6b, E8, E17, E9, E10 (route B); E11 (F); E12 (B); E13, E19 (F); E14 (B); E15 (F); E16 (B) in the close-out.

## Open points for Dwayne

- For E5c's builder: the Dimension half of E5b's first test (a headless Line and Dimension equal to the window's) is E5c's (S62).
- For E5c and E5d's builders: copy E5b's shape: `SketchTool.operate`, `build_given`, `create_ops`; S63 to S66 hold its traps.
- For E5d's builder: a d-number a window tool takes outside a transaction for an edit it refuses (Offset's two sides) stays held until the tool is typed (S66).
- For M-R4's builder: decision 325: passed on its own measured evidence; two later sessions' readings are the planner chat's.
- For E8's builder: Undo's `Result.changed` is empty (its line holds it); a typed STEP open waits on the caller's thread (S58, notes 3 and 10); `permission.py` trusts `_asked_for` alone and a risk with no `.param` passes its question on (S60, notes 1 and 2).
- For E6b's builder: a fix offered with no values (`file.save_as`) should start the command's collector (S58, note 8); Text's refused solve is `sketch.text.invalid` until each refusal is coded (S65).
- For E5's builders: a non-edit command with a dialog is asked at `invoke`; its collector passes `asked` (S57 (b)); Repeat Last keeps no values and a run on values is never remembered (S58, major 3).
- For E5d's builder: a pattern tool refused at its dialog would stay connected to the canvas's frame signal (S56 (11)); a typed step acting on the selection meets a preview's bare editor with none (S61, note 2).
- For E5's builders: nothing guards `do_undo`, `withdraw`, `save` or a new document called inside an open transaction (S32); a `Group` is never provisional (S32).
- For E12's builder: `p25c1` step 3's other half, a machine-class command of a test add-on typed by its alias (S53 (i)).
- For the planner chat: carry `planner_check.py answer`'s decisions into a new planner's file (S50 (c)).
- For the close-out: the KB's `file:line` citations into the files E3b, E4, E1b, E5a and E5b changed (`python tools/kb_gen.py --refs d007070`).
- For Dwayne: no scheduled task is on; leave the mouse still during a full gate (`.gate/dwayne-here` holds one); session marks in `.gate/sessions` and the tag `pin/pillow-12.3.0` (this PC only, S103) are yours.
- Open by timing, unchanged: S66, S68, S153 of chunk 6b.

## Minors decided

- E5b's round 1, 10 notes: 4 taken, 6 answered (S65). Round 2, 5 notes: 2 taken, 3 answered (S66).

## Method changes

- M11: the prompt template's standing rules name a hand-off past 90 percent (decision 324); `no_compact.py`'s docstring names 70 and 90.
