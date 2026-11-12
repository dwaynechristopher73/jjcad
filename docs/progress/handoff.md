# Hand-off note: build session PL24 (chunk 6b's twenty-fourth session: N30), 2026-11-12

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 270, S1 to S153 and M1 to M3 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- The session ran on Fable 5.2 (decision 264): the session tool read `claude-fable-5-2`, effort `medium`, after Dwayne's `/model claude-fable-5-2`; opened parked.
- N30 passed (KG23, Confirm row U108; S150 to S153): Insert DXF shows the drawing on the canvas before OK and the display is what OK inserts; with no sketch active it is held in a sketch on the picked plane, taken away on Cancel; p2c6b step 33.
- A fault fixed at its root (S152): the status bar kept a message cut short after a permanent label left the bar.
- Hands-on: every script by real input twice and p2c6 once more: every view PASS in the last run of each; 34 views read and promoted on purpose. One p2c6 run slipped at step 4 and was not seen again (S153). No red run.
- Every item of the chunk has passed. The planner chat's notes: no close-out and no merge until its Phase 2 close checks are done.

## Items left

- None; the chunk's close-out, when the planner chat releases its prompt.

## Open points for Dwayne

- Four findings logged for N30, none built: the display is not fitted to the view; its sketch step clears redo and a save in the dialog keeps an empty sketch (Insert SVG's too); the Command panel with no command left 28 to 136 px taller (two entries).
- Two stale session marks make `tools/session_start.py` print STOP (their processes are gone): Dwayne's to delete.
- The check box finding (S137), the offset badge (S148) and the self-joined spline (S147 note 5) are still with Dwayne or the planner chat.
- For the planner chat: 34 hands-on goldens promoted on purpose, 29 replaced and kept in `handson_golden/.replaced/`, 5 new; Confirm row U108 is new.
- For the planner chat: the session's context was summarised once by the app, against decision 155; the report says where.
- After the merge into `main`: `gh workflow run upstream-digest.yml` once; the tag `pin/pillow-12.3.0` is on this PC only (S103).
- Open by timing: S66 (p2c5's framing), S68 (`p2c3.step_00_sketch`), S116 (p2c6b step 19's lit origin squares), S153 (p2c6 step 4's slip).

## Minors decided

- N30: the reviewer's notes c, d and e taken, f and g answered, a and b logged as a finding (S151); the display is not fitted before OK, no manipulator, the camera turns square onto the picked plane as for any sketch entered (S150, U108).
- N30: the Command panel's extra height after the dialog is older than N30 and a layout call: logged, not fixed; the views it moved promoted with that cause (S152).
- Carried from PL23's note, unchanged: N29's minors, N26's, N27's and N28's minors, S49, S50, S51, S40, S46, S35, S36, the later script pass, the later method items, the next Pillow move, S115, S117, S120, S124's two promoted views, N23's and N25's minors.

## Method changes

- None this session.
