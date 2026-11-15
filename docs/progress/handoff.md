# Hand-off note: build session PP5 (Phase 2.5: the method items M-R3, M-R7, M-R5 and the digest fix), 2026-11-15

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 315 and S1 to S40 of `docs/status/phase-2-5-decisions.md` in force; M1 to M6.
- The session ran on Fable 5.2 (`claude-fable-5-2`) at effort xhigh, as read. No summary of the context; the reading at the hand-off was 53 percent.
- Step 0: decisions 309 to 315 recorded with their listed edits; the method items M-R1 to M-R7 are in the SPEC and the item list; each open item has its route and effort tier (S35).
- M-R3 passed: `.claude/agents/reader.md`, `view-reader.md`, `researcher.md`; the reviewer at xhigh; `modelSettings` pins Fable 5.2 at high (a typed `/effort` outranks it).
- M-R7 passed: `tools/hooks/no_compact.py`, a `PreCompact` hook that refuses every compaction; the report guard reads a narrowed or backgrounded hook.
- M-R5 passed: `tools/usage_report.py --session <name>` prints the usage line; `verify_report.py`'s command line wants it in a report's first lines.
- Decision 308's method fix made (`a0d71f3`, M6): the digest reads OCCT's and OCP's issues first.
- Each item: one reviewer round (M-R3 PASS, M-R7 PASS, M-R5 1 major, fixed test first). No red run (854 to the closing run green).
- No local gate failed a test; three full gates printed a moved pointer, a person at the PC each time (S38); the closing gate printed it where it was.
- E3b, E4 and E1b were not started (S40 (b)): 51 percent after the digest fix, and E3b is of E3a's size.

## Items left

- 25 items, in `docs/progress/items.json`'s order: E3b, E4, E1b (tier 1); E5a, E5b, M-R4, E5c to E5f, E6b, E8, E17, E9, E10, E11, E12, E13, E19, E14, E15; M-R1, M-R2, M-R6; E16 in the close-out.

## Open points for Dwayne

- For Dwayne: before the paste, `/model claude-fable-5-2` then `/effort xhigh` (decisions 313 and 314).
- For Dwayne: leave the mouse still during a full gate (S38); `.gate/dwayne-here` holds a gate while you work.
- For E3b's builder: `Transaction.changed` and `Result.changed` hold the ids; a transaction's close is where a journal line is due.
- For E1b's and E5's builders: nothing guards `do_undo`, `withdraw`, `save` or a new document called inside an open transaction (S32).
- For E3b's builder: the data folder is `app_data_dir()` (`jjcad/core/logging_setup.py:32`), so the journal's is that with `journal`; every test has its own (`tests/conftest.py:133`).
- For Dwayne, not needed for the build: `/compact` typed once in the folder would show the hook's line, its live proof (S37 (e)).
- For the planner chat: whether `"idleCompaction": false` belongs in the committed settings; no page says the idle summary runs `PreCompact` hooks (S37 (d)).
- For the planner chat: the report guard reads nothing of a hook's `type` or `timeout`; the digest's proposals still list a SolidCraft-only class (S40 (a)).
- For the planner chat: M-R4 waits for two sessions' usage lines; this session's report carries the first.
- For E5f's builder: a `Group` is never provisional; Insert DXF's display sketch through `execute` needs it (S32).
- For E4's builder: decision 307's two cases are in the SPEC's E4; `execute.run` refuses file commands in a transaction already.
- For E5's builders: Box and Fillet are refused in a sketch by their `execute`, their search rows not greyed (S32); `needs` is the place.
- `handson_check.py --all` was not run after E3a nor in this session: an item that touches what every script runs through runs it.
- Session marks in `.gate/sessions` are Dwayne's to delete; the tag `pin/pillow-12.3.0` is on this PC only (S103).
- Open by timing, unchanged: S66, S68, S153 of chunk 6b.

## Minors decided

- M-R3's notes: six taken, three answered (S36). M-R7's: four taken, four answered (S37). M-R5's: five taken, three answered (S39).

## Method changes

- M3 (M-R3: the subagents and the effort lines), M4 (M-R7: the no-compaction hook and the report guard), M5 (M-R5: the usage line), M6 (decision 308's digest fix).
- Not committed: a scratch plant runner (a JSON list of one-text edits and the test each must fail, the file put back in `finally`) served the fail-first runs.
