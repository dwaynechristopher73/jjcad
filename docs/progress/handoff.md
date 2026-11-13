# Hand-off note: build session PL27 (chunk 6b's twenty-seventh session: F15, F20), 2026-11-13

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 287, S1 to S171 and M1 to M4 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- The session ran on Opus 5.5 (`claude-opus-5-5`, Dwayne's choice). No summary of the context; the reading at the hand-off was 62 percent (decision 285: no new item past 60).
- Step 0: decisions 285 to 287 recorded with their edits; M-O, F24 and F25 placed.
- F15 passed (S167, S168): a ticked check box is a white square with a dark tick (Autodesk's screenshot of Fusion), the rest after the radio button; the row keeps its 24 px; 180 hands-on goldens promoted.
- F20 passed (S169 to S171): a dock hidden when a dialog opened gets the height Qt kept for it back at the close; two review rounds, each blocker fixed; 29 p2c6 goldens promoted.
- Hands-on: `--all` twice (692 views PASS in the second), p2c6 and p2c6b twice (every view PASS in the second), by real input. No red run.

## Items left

- F21, F22 and M-O, in that order; then F24 and F25 (decision 287), the session after; then the chunk's close-out, when the planner chat releases its prompt.

## Open points for Dwayne

- Decision 285 (c) stands: no wait of over an hour has passed yet.
- F15: a ticked box is white, not decision 272's accent (S167, Autodesk's screenshot).
- A finding: a whole-screen view's taskbar weather is not masked.
- For the planner chat: 209 hands-on goldens promoted (F15 180, F20 29), the replaced copies kept.
- Session marks of parked sessions make `tools/session_start.py` print STOP: Dwayne's to delete.
- After the merge into `main`: `gh workflow run upstream-digest.yml` once; the tag `pin/pillow-12.3.0` is on this PC only (S103).
- Open by timing: S66 (p2c5's framing), S68 (`p2c3.step_00_sketch`), S153 (p2c6 step 4's slip; not seen in this session's runs).

## Minors decided

- F15: the reviewer's six notes: four taken in `b49a3a5`, one stub run added, one answered (a disabled radio button's words, S168).
- F20: round one's notes answered or taken (S170); round two's four notes: two taken in `54ecc1c`, two answered (S171).
- Carried from PL26's note, unchanged: F16's and F23's notes, F17's and F19's minors, N30's, N29's, N26's, N27's and N28's minors, S49, S50, S51, S40, S46, S35, S36, the later script pass, the later method items, the next Pillow move, S115, S117, S120, S124's two promoted views, N23's and N25's minors.

## Method changes

- M5 (`64d7bf7`): the prompt lint's idle check reads below the header, which quotes HEAD's commit subject word for word (`e656be9`'s "the idle Command panel's room" failed the prompt made on it); the word stays refused in the body. Decision 285 (Dwayne's) set the context line and switched idle summarising off.
