# Hand-off note: build session PL2 (chunk 6b's second session: N3, N7, N8), 2026-11-04

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 200, S1 to S23 and M1, M2 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- N3 passed: the merge block goes only into the close-out's own prompt, which `tools/make_prompt.py` writes once every item of the branch's chunk has passed; the verifier leaves its own table and a record's id out of its claims.
- N7 passed: a parameter's own unit, schema 9, API 1.12.0, `tools/handson/p2c6b.py` begun and in `--all`.
- N8 passed: a number through the API is a value in database units with its equivalent expression.
- 48 hands-on goldens promoted, each read; hand-off gate: `python tools/gate.py full`, in the report.

## Items left

- N4, N5, N6, N9, N10 (decision 199's session 2), `tools/make_prompt.py` taking them in file order. N4, N5 and N6 want the research assistant's notes, else their Confirm rows (decision 191).

## Open points for Dwayne

- PL1's open point on N7 was wrong: Autodesk's API reference does speak (`fusion_Parameter_expression.htm`: a plain number reads in the document's default units), so a bare number reads in the document's unit, not the parameter's own (S16). The API page files carry a `fusion_` prefix; the plain names 404.
- For the research assistant: U84 (does the table's own cell write the row's unit after a bare number?) and U85 (which unit does the equivalent expression of an API value carry?). Both are built to the least mechanism.
- For the planner chat to place: P45, the rest of the Unit list and of Text; `DeleteParameter`, `RenameParameter`, `SetModelParameterExpression` and `SetParameter` regenerate outside any rollback, and `UndoStack` pops before `undo` (S22, S23).
- A later method item: a module constant read name by name would take the cut from 6.1 to about 3.9 minutes a code commit (S11).
- For N15: p2c3 step 8's new line starts about 8 px from step 7's line start (move the click clear); p2c3 step 10's 1.5 mm tolerance cannot tell an aligned dimension from a horizontal one; p2c5 step 3's hover reading "at the origin" was wrong, its verdict unchanged.
- `p2c5.step_13_distance_d`: with `d` in Offset position the preview stays at the cursor's distance (S8). Worth a look at N5.

## Minors decided

- N3's, N7's and N8's reviewer notes: taken or answered in S15, S15a, S21, S22 and S23, one line each in the report.

## Method changes

- M2: a close-out session's hand-off makes no prompt and its merge comes after it (CLAUDE.md's hand-off rule).
