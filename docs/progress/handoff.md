# Hand-off note: build session PL3 (chunk 6b's third session: F2, N4, N5, N6), 2026-11-05

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 203, S1 to S31 and M1, M2 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- F2 passed: a bare number typed in a numeric row's Expression takes the row's own unit, a number changing kind by the Unit list, Apply taking the row's waiting unit.
- N4 passed: a refused Move/Copy is no longer previewed; the dialog keeps what was typed, Enter keeps the tool.
- N5 passed: a tool's own prompt and refusal go when it ends, what it did stays; a new document empties the selection label.
- N6 passed, docs only: the refusal kept (U79), U19 corrected, P46 raised.
- 39 hands-on views promoted, each with its cause; hand-off gate: `python tools/gate.py full`, in the report.

## Items left

- N9, then F3, N10 and on, `tools/make_prompt.py` taking them in file order. N9's design, from S166: `relocate.seat_dragged` called in `move_entities`' `place` for a step with no turn: a trial sketch with the offset links dropped, the selection held, solved, each unselected source taken from it, then the copies re-seated with `raw_offset` at the link's distance (`seat`'s exact case, factored out); test: `editor.offset("L1", 2.0, -1, "one", "2")` on `line_and_tangent_arc("right")`, A1 moved 30 mm up reaches 30.

## Open points for Dwayne

- N9 carried over, so `tools/make_prompt.py` puts N9 before F3, where decision 203 has F3 lead PL4: the planner chat may swap them in the prompt.
- For the planner chat to place: P46, Fillet between 2 parallel lines and at a point at 2 intersecting lines: Autodesk's help lists both, JJ CAD refuses them on U19's old reading.
- Mirror's, Scale's, Pattern's and Offset's Enter end the tool on a refusal, where OK keeps the dialog (Move/Copy's was fixed in N4, S27): older, a question for the planner chat.
- An undo that removes a selected face or body leaves its selection label: older, read not run (N5's review, round 2).
- For N11: Move/Copy's dialog line keeps the refusal beside a live preview after a drag or a type (decision 92).
- For N15: p2c3 step 8's new line starts about 8 px from step 7's line start (move the click clear); p2c3 step 10's 1.5 mm tolerance cannot tell an aligned dimension from a horizontal one; p2c5 step 3's hover reading "at the origin" was wrong, its verdict unchanged; the Length box's caret in `p2c3.step_07_boxes` and `step_07_padlock` shows in one capture and not another (S4).
- `p2c5.step_13_distance_d` (S8): not a status-bar matter, so N5 left it. U85 stays for the research assistant.
- A later method item: a commit of `tools/handson/goldens.json` alone runs about 930 tests in the quick gate, 7 to 9 minutes.

## Minors decided

- F2's, N4's and N5's reviewer notes: taken or answered in S25, S27 and S31, one line each in the report.

## Method changes

- None this session.
