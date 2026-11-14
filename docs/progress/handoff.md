# Hand-off note: build session PL29 (chunk 6b's twenty-ninth session: step 0, F24, F25 held), 2026-11-13

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 292, S1 to S182 and M1 to M5 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge.
- The session ran on Fable 5.2 (`claude-fable-5-2`, decision 264). No summary of the context; the reading at the hand-off was 60 percent.
- Step 0: decisions 288 to 292 recorded with their edits; item F26 placed after F25 (S177).
- F24 passed (S178, S179): a point let go on a point is joined to it in one undo step; U111 to U115; p2c6b step 35, 6 goldens.
- F25 built and reviewed twice (S180 to S182), U109 amended, 1 golden; NOT passed: `gate.py full` is not green on `3b98d5d`.
- STOPPED on an open fault: the plain full gate fails `test_insert_dxf`'s one-sketch-per-layer test at Ctrl+Z, 3 of 3; cause not found (STATUS.md, Open known issues).
- Hands-on by real input: p2c6b whole twice, every step PASS; 134 views matched, 7 new ones read and promoted. No red run (803 to 808).

## Items left

- The root-cause session on the gate fault first; then F25's pass, F26, M-P; then the close-out when the planner chat releases its prompt.

## Open points for Dwayne

- The full-gate fault needs a root-cause session before F25 passes or anything merges.
- Backlog P75 is not placed: a Close on a mirrored, patterned or curvature-held spline is refused.
- Decision 285 (c): the longest wait was a 17-minute gate; none over an hour.
- F24: U111 to U115 are Confirm rows; Autodesk's page says only that the drop merges.
- For the planner chat: 7 hands-on goldens promoted (F24 6, F25 1), nothing replaced; S177 to S182.
- Session marks of parked sessions make `tools/session_start.py` print STOP: Dwayne's to delete.
- After the merge into `main`: `gh workflow run upstream-digest.yml` once; the tag `pin/pillow-12.3.0` is on this PC only (S103).
- Open by timing: S66, S68, S153; none seen in this session's runs.

## Minors decided

- F24: the reviewer's nine notes: seven taken in `6c3f7a6`, two answered (S179).
- F25: round one's six notes and round two's eight: taken or answered in `63eb491` and `3b98d5d` (S181, S182).
- Carried from PL28's note, unchanged: F21's and F22's notes, F15's and F20's notes, F16's and F23's notes, F17's and F19's minors, N30's, N29's, N26's, N27's and N28's minors, S49, S50, S51, S40, S46, S35, S36, the later script pass, the later method items, the next Pillow move, S115, S117, S120, S124's two promoted views, N23's and N25's minors.

## Method changes

- None in this session. Proposed for the root-cause session: the trace plugin could write the application's active window and the operating system's foreground window at a failure.
