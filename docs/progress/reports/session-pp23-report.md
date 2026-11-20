# Build session PP23 report (Phase 2.5: M-R11 passed, E8 in progress), 2026-11-20

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-fable-5-2` at effort `xhigh` at the start (the session's stored setting; told to Dwayne before the first item); every request of the work ran on `claude-opus-5-5` at `xhigh`, route B under decision 318, as the usage line shows (the one earlier request, the "remote for later today" parking message, ran on Fable 5.2 at medium).

Usage: session claude-fable-5-2 at medium: 1 request, peak context 100221 tokens, cached re-reads 58670 tokens, output 44 tokens; session claude-opus-5-5 at xhigh: 286 requests, peak context 699980 tokens, cached re-reads 126563211 tokens, output 301480 tokens; subagents claude-opus-5-5 at xhigh (3 agents): 140 requests, peak context 200072 tokens, cached re-reads 15818326 tokens, output 174826 tokens (python tools/usage_report.py --session df138569; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\df138569-9b0d-44ec-ac84-f8c774cf6975.jsonl)

Context: 15 percent after setup and the Read first list (`get_usage` once, decision 340), 56 percent at E8's start, about 80 percent at the hand-off; no summary of the context. M-R4's line (decision 366): the first request held 100,221 tokens of a 1M window before anything was read.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `dwaynechristopher73/jjcad`; `tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5"; `git status -sb` clean, no stash. `git worktree list` also shows another session's scratch worktree (detached at `b1910ec`), not registered as a stream, left as it was.
- HEAD `fbf302b` ("P2.5: session PP22 hand-off: ..."), level with origin, `HEAD^` = `c3fbc44` as the prompt's header; its run 985 (44754890833), attempt 1, green: 3682 passed (headless 2918 in 400.06 s, ui 764: shard 1 257 in 524.56 s, shard 2 257 in 582.85 s, shard 3 250 in 746.16 s).
- Install: `pip install -e ".[dev,handson]"` clean; renderer check: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 7.13 s; quick gate (docs only): 13 passed in 11.39 s. No full gate at setup (the hand-off's tree had its full record and its green run).

## Items

| Item | Commits | Local gates | Actions runs | Review |
|---|---|---|---|---|
| Step 0: decisions 365 and 366 with their edits | `f95adc5` | quick (docs): 13 passed in 11.39 s | 986 (44762177202), attempt 1, green, 2918 passed in 666.66 s, ui skipped | none (docs) |
| M-R11 passed | `759d143`, `3b360f2`, `52f2c57` | full 3708 passed in 1224.45 s; full 3712 passed in 1238.83 s; full 3715 passed in 1248.03 s | 987 (44765064917), attempt 1, green, 2926 passed in 557.85 s; 988 (44772390354), attempt 1, green, 2930 passed in 774.13 s; 989 (44779172084), attempt 1, green, 2933 passed in 677.96 s; ui skipped each | round 1: 1 blocker; round 2 on the fix: 3 majors; each fixed test first |
| E8 in progress | `c1d0ba7`, `912eca0` | full 3722 passed in 1274.28 s; full 3725 passed in 1272.73 s | 990 (44792009510), attempt 1, green, 2939 passed in 665.88 s, ui skipped; 991 (44798852225), attempt 1, green, 2942 passed in 573.71 s, ui skipped | round 1: 1 blocker, 5 majors, fixed test first in `912eca0`; the blocker fix's own round is the next session's |

- **M-R11** (`python tools/items.py pass M-R11`: "M-R11 passed: 759d143, 3b360f2, 52f2c57; full 3715 passed in 1248.03 s"; "the counts that only rise, written in tests/rising_counts.txt: unit 2892 to 2907"): `tests/rising_counts.txt` holds the tests each suite collects (counted before any deselection) and the test and hands-on goldens, first figures PP22's hand-off's (unit 2892, golden 17, regen 9, ui 782, test goldens 18, hands-on goldens 712). `tools/gate_counts.py` measures them at full, screen and every code quick (11.01 s on the whole suite) and stops the level before its tests on a fall, a figure lowered with no line saying why, a hand raise past the measured count, a lowering line taken out, or the file removed; the change is read in order from its base, each commit and then the working tree against the state before it, from that state's figure raised to its tree's full-gate count. `items.py pass` writes the rise; `verify_report.py` lists each lowering with its commit. Its first real catch: E8's first gate stopped with "the collection of tests/ failed ... assert 7 == 6" (eight fixtures counted six built-in plugins). With it, the seven UI tests the full gate compared and the list lacked are listed, FLOOR 745 to 752 (`test_replay_parity.py` failed first on the old list).
- **E8 in progress**: `jjcad/plugins/mcp` serves JJ CAD over stdio on a design with no window (`python -m jjcad.plugins.mcp` or `python -m jjcad --mcp`, with `--folder`, `--allow-destructive`, `--read-only`): the fifteen tools, each with all four hints read from what it can reach and the host's always-ask mark where it can reach a destructive command; every command through `Session.execute` with source `mcp:<client>`; every file value inside the start's folders, strictly below them, links resolved, on every tool that runs a command; a read-only start lists the eight read tools; only MCP messages on stdout; the server ends when stdin closes. The `mcp` install group pins the SDK's tree (29 packages, each licence read at its version, all permissive; `docs/kb/licences.md`); the hosted workflow installs `.[dev,mcp]` and run 990 ran the MCP tests on the runner. Decision 362's reading of E5b to E5f's commands raised no version (S146 (8)). The registry's golden export was remade on purpose for the catalogue's two new codes (`permission.path_outside`, `permission.read_only`) and nothing else. Mutation on E8's two changed core lines: 2 mutants, 2 killed, 0 survived, 0 not run, 464.4 s (`.gate/review/E8-mutants.md`). Left for the next session: the review round on `912eca0` alone (decision 323), `p25c1` step 6 by real input, the pass.

## Decisions recorded

- Decisions 365 (no place or size in a sketch past 1e8 mm from its origin, built in E25; the Confirm row U134) and 366 (M-R4 closed at its measured share), verbatim with their edits in `f95adc5`.

## Session-settled entries

- S144 (M-R11's round 1), S145 (M-R11's round 2), S146 (how E8 was built where the SPEC leaves a choice; decision 362's reading), S147 (E8's round 1, and the carried notes for E8's builder answered).

## Minors decided

- M-R11 round 1 (S144): notes 3 (mixed line ends), 4 (a byte order mark), 5 (a collection timeout), 6 (the collection's failure tested), 7 (the report's line ending at HEAD's figure), 9 (the rise written before the pass is saved) taken; 1 (a docs-only quick measures nothing), 2 (quick's chosen base), 8 (a hand raise up to the count), 10 (a repeated line) answered.
- M-R11 round 2 (S145): notes 1 (wording), 2 (a byte order mark in a committed file), 5 (a repeated line refused), 6 (lower's write path tested) taken; 3 (git processes a commit), 4 (a chain below the count) answered.
- E8 round 1 (S147): the refusal's `default=str` taken; the screenshot through the server's own process, the `GL_INVALID_ENUM` lines, the `--mcp` dispatch and the per-request protocol form carried to E8's next session; the read-only refusal in `spec()`, a nested file value, the stdout test's proof answered; b.7 (3) for the planner chat.

## Method changes

- M22 (`759d143`): Before: the gate's levels counted only what passed; a test or a golden taken out went unseen unless a floor of its own covered it. After: every gate level but a docs-only quick measures the counts that only rise and stops before its tests on a fall without its line (item M-R11, decision 355). Evidence and risk in the decisions file's M22.

## Open points

- For E8's next session: the review round on `912eca0` alone (decision 323), then `p25c1` step 6 by real input (`--steps 6`), then the pass; S147's notes.
- For the planner chat: the audit's b.7 (3), the protocol's own question to the user, in neither E8's SPEC nor the backlog.
- For the next session: `test_mcp_screenshot.py`'s test compared and not on `tests/ui/replay_parity.txt` (FLOOR 752 to 753).
- For Dwayne: the scheduled task `jjcad-nightly` is switched on though decision 333 retired it; session marks in `.gate/sessions` and the tag `pin/pillow-12.3.0` are yours.

Red runs: one red run: 992 (44804185437), the closing commit `08f4f84`'s, 3706 passed and 1 failed: the replay check of `test_overall_and_center_point_slots_take_typed_values` differed only at `sketch/solve/probe_complete` (whether the constrained probe finished inside its time budget: the runner's speed, not the design; `gh run view 44804185437 --log-failed`); its fix `5f93ca2` leaves that field out of the comparison, test first, and a second closing commit follows it.

| Commit | Local gate | Actions run |
|---|---|---|
| `08f4f84` (first closing commit) | full: 3725 passed in 1276.65 s | 992 (44804185437), attempt 1, red: 3706 passed (headless 2942 in 709.45 s, ui 764: shard 1 254 in 739.23 s, shard 2 253 in 754.2 s, shard 3 257 in 710.04 s); 1 failed |
| `5f93ca2` (fix run 992) | quick: 68 passed in 39.47 s | 993 (44806922687), attempt 1, green, 3708 passed (headless 2943 in 737.32 s, ui 765: shard 1 255 in 579.47 s, shard 2 253 in 587.82 s, shard 3 257 in 575.88 s) |
