# Hand-off note: build session PL25 (chunk 6b's twenty-fifth session: F17, F19), 2026-11-12

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 281, S1 to S158 and M1 to M4 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- The session ran on Fable 5.2 (decision 264): the session tool read `claude-fable-5-2`, effort `medium`.
- Step 0: decisions 271 to 281 recorded with their edits; six items placed (F17, F19, F16, M-M, F15, F20).
- F17 passed (S154, S155, Confirm row U109): a spline whose two ends are joined to each other rebuilds as a closed profile of one curve; Coincident, drag, Trim and Offset work on it; p2c6b step 34.
- F19 passed (S156, S157): Insert DXF's and Insert SVG's display sketch is a provisional step: Cancel gives the redo list back, a save leaves the sketch out, the changed flag follows what changed since the save. No hands-on step (S156).
- Hands-on: p2c6b whole five times and p2c6 whole three times by real input; every view PASS in the last run of each; 4 new views promoted on purpose (step 34's). S116's lit origin squares seen in two runs (S158), not promoted.
- One red run, 774, the closing commit `eac2e86`'s: the hosted ui step outgrew its 30-minute limit (721 UI tests); fixed in `ea9895e` (the limit is 50 minutes, M4), its run 775 green with the ui job (703 passed, the step 29 min 45 s). HEAD is a docs-only commit on top that records M4 and run 775.

## Items left

- F16, M-M, F15, F20, in that order; then the chunk's close-out, when the planner chat releases its prompt.

## Open points for Dwayne

- Two session marks of parked sessions make `tools/session_start.py` print STOP: Dwayne's to delete.
- S116 and S158: the origin planes drawn lit in p2c6b steps 19 and 30, one run in three; open for the close-out.
- Three findings logged, none built: a drag's drop joins nothing; Close Spline on a joined spline; the display before OK is drawn coarser than what OK inserts.
- For the planner chat: the context was summarised once by the app, against decision 155; the report says where.
- For the planner chat: 4 hands-on goldens promoted on purpose, all new (p2c6b step 34); Confirm row U109 is new.
- After the merge into `main`: `gh workflow run upstream-digest.yml` once; the tag `pin/pillow-12.3.0` is on this PC only (S103).
- Open by timing: S66 (p2c5's framing), S68 (`p2c3.step_00_sketch`), S153 (p2c6 step 4's slip).

## Minors decided

- F17: the reviewer's eight notes read and settled in S155; a curve of fewer than four poles or fit points may not join its own ends (it would collapse to a line).
- F19: the reviewer's five notes taken in `b3de709` (S157); the API note is under 1.17.0, with no version change.
- Carried from PL24's note, unchanged: N30's minors, N29's, N26's, N27's and N28's minors, S49, S50, S51, S40, S46, S35, S36, the later script pass, the later method items, the next Pillow move, S115, S117, S120, S124's two promoted views, N23's and N25's minors.

## Method changes

- M4: the hosted ui step's limit raised from 30 to 50 minutes (run 774's fix).
