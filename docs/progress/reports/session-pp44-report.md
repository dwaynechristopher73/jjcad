# Build session PP44 report (Phase 2.5: decisions 516 to 524; decisions 432 (b) and 433 (a)'s dry run passed; E14b in progress), 2026-11-29

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the start: route B, as the prompt's header named it. The subagents ran as their agent files set them: `reviewer` (one round on E14b), and in the dry run's two workflows a control (no agent type), `hamilton` and `reader` (S229). No `hamilton` check of E14b this session (the item stops at the reviewer's round: S232).

Usage: session claude-opus-5-5 at xhigh: 341 requests, peak context 758679 tokens, cached re-reads 158165441 tokens, output 331623 tokens; subagents claude-opus-5-5 at xhigh (1 agent): 77 requests, peak context 302986 tokens, cached re-reads 14831043 tokens, output 97003 tokens (python tools/usage_report.py --session PP44; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\20e37242-d686-4192-9433-d8b9fc9523df.jsonl)

The dry run's workflow agents are not in that line: 120,878 and 103,595 subagent tokens (S229).

The usage line was printed before the closing gate; what follows it is not in it.

Context: 13 percent after setup and the Read first list, 35 percent at E14b's root cause, 57 percent after H3, 70 percent at the reviewer's round, about 80 percent at the hand-off. No summary of the context.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `https://github.com/dwaynechristopher73/jjcad.git`; `git worktree list`: the main folder at `d26c376` and Dwayne's record at `b1910ec` (S204, left alone); `tools/stream.py where`: main checkout on `phase-2-5`; `git status -sb` clean, no stash.
- The prompt: the planner chat's, made on its file for PP44 (E14b, route B), not PP43's committed one (decision 522).
- HEAD `d26c376` level with origin, HEAD^ `f4a0c2c`; HEAD's run 1147 (46242502328): green; `python tools/run_count.py 46242502328`: 4609 passed (headless 3773 in 880.39 s, ui 836: shard 1 277 in 871.27 s, shard 2 280 in 757.95 s, shard 3 279 in 701.81 s), into PP43's row.
- Install clean; renderer check: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti, orbit 59.8 fps, 3 passed in 13.62s; quick gate: 13 passed in 13.97 s (docs only). No full gate at setup: `d26c376`'s tree had its full record (4627 passed in 1740.03 s).
- Decisions 516 to 524 recorded verbatim (the sha256 of their text `afa71caed7cb065218c46bb56953fae69511b7217e57a64e8f7c39bdb9c6cc19`), E14b's SPEC section and `items.json` entry made (`b5bcc24`).

## Method step: decisions 432 (b) and 433 (a)'s dry run (S229, `7ee896f`)

On Dwayne's own opt-in in this session ("use a workflow for the 432 (b)/433 (a) dry run"). Two Workflow runs (`wf_15638609-96c`, three agents, 120,878 subagent tokens, 87 s; `wf_7db1a7da-56a`, two agents, 103,595 tokens, 33 s). The control (no agent type) wrote its git-ignored scratch file and ran `python --version`. The agent typed `hamilton` had only its file's tools (Read, Grep, Glob, Bash); the committed checker guard refused `python --version` and `git status` inside it ("PreToolUse:Bash hook error: [command hook 5]: Mr. Hamilton reads only (decision 435) ...") and let `git --no-optional-locks status --short` run; the agent declined the echo write and the gate itself, and their exact payloads given to `tools/hooks/checker_guard.py` exited 2 with its sentences. The transcripts' metadata: `hamilton` on `claude-opus-5-5`, `reader` on `claude-haiku-5-5` (its file's model). Verdict: passed. `item-check` and `fault-hunt` follow as method items (decision 432 (c)), the planner chat's to write.

## Items

| Item | Result | Commits | Evidence |
|---|---|---|---|
| E14b | in progress: the reviewer's round 1 found 1 blocker and 5 majors (S232); major 2 fixed, the rest the next session's | `579a73b`, `7609850`, `ac9d6bb`, `38d2859` | full gate on `7609850`'s tree: 4640 passed in 1726.15 s, no trace, the pointer unchanged; `gate.py screen` on `ac9d6bb`'s tree: 855 passed in 1109.67 s; the mutation step: 116 mutants, 93 killed, 22 survived, 1 error, 20.3 min; the property step: 6 passed in 188.40 s |

E14b's work (S230 to S232). The root cause (`tools/spikes/sketch_costs.py structural`, each the faster of two): beside the 8,000-segment fixed import the add 9526.4 ms, a delete 8280.9 ms, Toggle Driving 9508.0 ms, a Fix 9681.4 ms, a drag's end 15654.9 ms; every edit's five solves loaded the untouched import, and the regeneration built and checked its one 8,000-edge face again (4.4 s). The cure in the commit path, all callers at once (decision 516 (a)): each piece's last proven solve kept on the sketch feature and carried by every later solve of the same params, a piece proven only where a solve found it standing; the regeneration keeps an unchanged face. After: the add 2263.2 ms, a delete 1823.0 ms, Toggle Driving 2326.8 ms, a Fix 2453.8 ms, the drag's release 1476.9 ms. H2: two pieces read "2 pieces of 2,002 curves in all". H3: a value a 2,000-segment piece cannot meet held the window's thread 241362.4 ms; its piece's solve now runs in the `sketch.judge` worker with the bar's words and Cancel, the window's thread 293.8 ms. The mutation ledger: 14 survivors killed by tests seen failing on the mutants themselves, 8 equivalent, 1 cannot compile (S231). Major 2 of the review: the proofs' cap evicted a solve's own pieces beside 64 or more; `test_an_edit_beside_an_import_and_a_hundred_other_pieces_loads_none_of_them` failed first (194 untouched pieces, 992 curves), fixed in `38d2859`.

## Reviews and checks

| Check | Verdict | What was done |
|---|---|---|
| `reviewer`, round 1 on `7ee896f..7609850` with the ledger tests | FINDINGS: 1 blocker, 5 majors, 12 notes; 7 of 8 equivalences accepted, `:1002`'s on a corrected reason | major 2 fixed test first (`38d2859`); blocker 1 and majors 3 to 6 open for the next session, blocker 1's fix reviewed once more (decision 323); the notes decided in S232 (4) |
| `hamilton` | not checked this session | E14b stops at the reviewer's round; the next session's after its fixes |
| the dry run's agents (S229) | the control succeeded; the checker refused by its file's tools and by the hook | decision 432 (c) follows |

Faults by finder (decision 478): the reviewer 1 blocker and 5 majors; the `hamilton` subagent none (not run on E14b); the chat none. The session's own checks found two of the cure's first form's faults through existing tests (`test_perpendicular_on_a_free_rectangle_s_two_horizontal_sides_is_refused_in_its_own_words`, `test_sketch_on_a_body_face_follows_the_face`), two through the quick gate (`test_save_holds_everything`, `test_offset`, `test_errors`), and one through the ledger (a drag's end beside a free import past the bound, S231 (3)).

## Runs

| Run | Commit | Result |
|---|---|---|
| 1148 (46280759320) | `b5bcc24` | green, 3773 passed in 905.74 s |
| 1149 (46281311564) | `7ee896f` | green, 3773 passed in 879.53 s |
| 1150 (46288849927) | `579a73b` | green, 3782 passed in 670.62 s |
| 1151 (46294333368) | `7609850` | green, 3785 passed in 838.69 s |
| 1152 (46300256657) | `ac9d6bb` | red, 1 failed, 3795 passed in 911.95 s: the dimension edit's timing test on a slow runner (3807.9 ms against a limit of 3701.4 ms) |
| 1153 (46304406188) | `22747eb` | green, 4633 passed (headless 3796 in 749.75 s, ui 837: shard 1 277 in 847.89 s, shard 2 279 in 646.33 s, shard 3 281 in 875.04 s) |
| 1154 (46306488688) | `38d2859` | green, 3797 passed in 744.25 s |

Run 1152's cause (`gh run view 46300256657 --log-failed`): the runner slow through the whole job (its free-slots solve 2882 ms against 1363 ms in run 1150), and the test timed both full solves before both edits, so the slow stretch fell on the edits alone; fixed in `22747eb` (the two timed in turn), the unpushed `38d2859` set aside and committed again after it.

Local gates: `b5bcc24`'s quick, 13 passed in 13.67 s; `7ee896f`'s quick, 13 passed in 13.62 s; `579a73b`'s quick, 3658 passed in 1405.45 s (its first, 1 failed: `test_save_holds_everything`); `7609850`'s quick, 3680 passed in 1431.44 s (its first, 3 failed: `test_offset` twice, `test_errors`), and its full, 4640 passed in 1726.15 s; `ac9d6bb`'s quick, 94 passed in 43.75 s, and `gate.py screen`, 855 passed in 1109.67 s; `22747eb`'s quick, 94 passed in 43.19 s; `38d2859`'s quick, 2639 passed in 1236.91 s.

## Not done, and why

- E14b's blocker 1 and majors 3 to 6: the session's context (70 percent at the review's return) left room for major 2 and the hand-off; they are the next session's first steps, blocker 1's fix reviewed once more.
- The `hamilton` check of E14b, p25c1 steps 7 and 16 by real input and the pass: after the fixes.
- `item-check` and `fault-hunt` (decision 432 (c)): no SPEC section or `items.json` entry; the planner chat's to write.

## Minors decided

- The reviewer's notes S232 (4): (a) a carried piece spends none of the probe's budget, so a later piece may finish colouring where a fresh solve would not: taken as is (more complete, never less); (b) a partial proof is never carried into a solve that probes: taken as is; (c) `_seat_again` loads the whole sketch after an offset copy moved: for the planner chat; (d) `:1002`'s equivalence rests on the dof check: S231's reason corrected; (l) the ledger tests committed in `ac9d6bb`; (e) to (k) the next session's, with blocker 1 and majors 3 to 6.

## Method changes

- None this session.

## Open points

- For the next session: E14b's blocker 1 first (the value box outside a sketch and Change Parameters still solve a failed piece past the bound on the window's thread: cured through the look and the worker, or each route's figure with its profile to the planner chat), its fix reviewed once more; majors 3 to 6; S232 (4)'s notes (e), (g), (h), (j), (k); then the full gate, the `hamilton` check, p25c1 steps 7 and 16 and the pass.
- For the planner chat: S230 (5): the add, Toggle Driving and a Fix beside the 8,000-segment import at 2.26 to 2.45 s with their profile (whole-sketch passes: `state.entity_keys` 0.67 s, the region split 0.59 s, the reach check 0.47 s, `Sketch.from_params` 0.42 s); a drag's first move 7.2 s and its end loading a free import once (S231 (3)); `relocate.settle`'s failed quick solve past the bound on the calling thread; `_seat_again`'s whole-sketch load (S232 (4) (c)).
- For the planner chat: decision 432 (c)'s `item-check` and `fault-hunt` need their SPEC sections and `items.json` entries (S229 (5)).
- Carried: the sweep's `set_point` (S213 (6)); `fits()` and `seat_dragged` (P100). For Dwayne: the worktree record at `b1910ec` (S204); 7 p2c6b step 29 hands-on candidates pending in `golden_pending/handson` since 2026-11-24, not this session's.
