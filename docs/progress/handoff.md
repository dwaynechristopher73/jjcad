# Hand-off note: close-out session BC1 (Fable 5.1, Block C item C1, the Phase 2 close-out plan), 2026-11-03

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-closeout` from `main` at `1cbc166`; decisions 1 to 186 and S1 to S11 (`docs/status/phase-2-closeout-decisions.md`) in force. Step 0: `89d08d8` (the five research inputs), `9b53c4e` (decisions 184 to 186 recorded, backlog rows P37 and P38, CLAUDE.md's Goldens rule, the charter's section 5, build-method section 4, the item-done routine's step 5, item C1 added).
- C1 written and pushed, in progress: `9398417` holds the plan `docs/research/phase-2-closeout/ARCHITECTURE-UPDATE-PLAN.md` with its 473 gap rows in `ARCHITECTURE-UPDATE-PLAN-rows.md`; run 543 green, 1630 passed in 341.38 s, ui skipped. Its full gate failed twice on the same seven timing tiers with the same figures (2120 passed each time, about 870 s against 585 s for the same code at `1cbc166`) with the PC at a 68 to 85 percent CPU load from fifteen idle Claude Code session processes of earlier sessions; no code changed on the branch. `9398417` carries the quick gate's record (13 passed in 20.73 s).
- No merge into `main`: the plan's changes are approved one by one first, then applied by the next session.

## Items left

- C1, in progress: the next session runs `python tools/gate.py full` on `9398417`'s tree on a quiet PC (the idle sessions closed first) and records `python tools/items.py pass C1 --commit 9398417 --reviewer "no round: docs only (decision 138)" --explore "no pass: a plan, no UI change"`; the plan itself is finished. `tools/make_prompt.py` on `9398417`: "make_prompt: docs/status/phase-2-closeout-decisions.md holds no numbered decision".

## Open points for Dwayne

- Before the next full gate: close the idle Claude Code sessions (seventeen open on 2026-11-03 at 21:30, fifteen of their processes each over half a core; the "JJ CAD nightly runs" session of 2026-11-02 shows a turn still running), or restart the desktop app; the same seven timing tiers fail while they spin.
- The plan's section 8: Q1 the laser and knife lane (the thin lane in Phase 3's last chunk, the full lane as Phase 5.5); Q3 Phase 2.5's dependencies (the mcp SDK yes; jsonschema, defusedxml, the native and Rust toolchains no or later; PySide6 pinned); Q4 the large free piece's diagnosis bounded in own code; Q5 P37 and P38 as Confirm rows if Autodesk is silent; Q6 the OCCT 8 move at Phase 4's start; Q7 close P6, P15 and P21; Q8 the sketch rows P2, P7, P8, P13 to Phase 3 and P9 to P12, P16 to Phase 4.
- The plan's section 6: 33 changes (R1 to R19, C1 to C6, H1 to H4, K1 to K4), each with its before and after, each approvable alone; H2 and H3 touch the charter's section 4, so the applying commit carries `Invariants: decision N`.
- Carried to the research assistant: P25's corner rule, P28, P29, P31, P34, P37, P38, P40, U78, U79, KG23 (Insert DXF's preview before OK), the three stale cells of `fusion-vs-solidcraft-gaps.md` (lines 51, 61, 62), the per-phase re-score of the gap list.

## Minors decided

- The four critics' 18 minors: taken in the plan but two, answered (the rows in a companion file, S9; the report's path as the prompt names it). No reviewer round (decision 138).

## Method changes

- None this session.
