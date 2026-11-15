# Hand-off note: build session PP4 (Phase 2.5, group 2: E7 and E3a), 2026-11-15

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 308 and S1 to S34 of `docs/status/phase-2-5-decisions.md` in force; M1 and M2.
- The session ran on Fable 5.2 (`claude-fable-5-2`). No summary of the context; the reading at the hand-off was 62 percent.
- Step 0: decision 308 recorded with its listed edits (S28); its method fix (the digest's OCCT and OCP sources) was not done (S34).
- E7 passed: `query.summary`, `query.measure`, `query.snapshot`, `query.diff` in the plugin `query`; `Session.execute` and `Result` (`jjcad/core/execute.py`); `jjcad/kernel/measure.py`; `state.diff`; API 1.21.0.
- E3a passed: `Session.transaction`, `batch`, previews, `Group`, `UndoStack.mark/rollback/fold/hold/release`, `state.entity_keys`, `jjcad/core/values.py`; `solid.box`, `solid.fillet` and `parameters.set` (plugin `design`) have an `execute`; API 1.22.0.
- E7: one reviewer round (3 majors). E3a: two rounds (1 blocker and 2 majors, then 1 major). Every fix test first.
- `tools/handson/p25c1.py` made, with step 15; run by real input: PASS, its four views read and promoted. `--all` now runs eight chunks.
- No red run (847 to 852 green). No local gate failed; E3a's last full gate's pointer line read a move (a hand on the mouse, not a test: the closing gate's line is the check).

## Items left

- 21 build items, in the SPEC's order: E3b, E4, E1b; E5a to E5e; E5f, E6b, E8, E17, E9; E10, E11, E12, E13, E19; E14, E15; E16 in the close-out.

## Open points for Dwayne

- None for Dwayne. S26 (the layer-named sketch) is closed by the planner chat: left so.
- For the planner chat: decision 308's method fix was not done (S34): the next session's, or a session of its own.
- For E3b's builder: `Transaction.changed` and `Result.changed` hold the ids; a transaction's close is where a journal line is due.
- For E1b's and E5's builders: nothing guards `do_undo`, `withdraw`, `save` or a new document called inside an open transaction (S32).
- For E5f's builder: a `Group` is never provisional; Insert DXF's display sketch through `execute` needs it (S32).
- For E4's builder: decision 307's two cases are in the SPEC's E4; `execute.run` refuses file commands in a transaction already.
- For E5's builders: Box and Fillet are refused in a sketch by their `execute`, their search rows not greyed (S32); `needs` is the place.
- The metrics: two items passed again (the target is three); E3a took a second review round and a hands-on script of its own.
- Session marks in `.gate/sessions` are Dwayne's to delete; the tag `pin/pillow-12.3.0` is on this PC only (S103).
- Open by timing, unchanged: S66, S68, S153 of chunk 6b.

## Minors decided

- E7's notes: seven taken, four answered (S30).
- E3a's round one: six notes taken, six answered (S32); round two: two answered (S33).

## Method changes

- None this session. A scratch stub runner (a JSON list of edits and the tests each must fail) served the fail-first runs; not committed.
