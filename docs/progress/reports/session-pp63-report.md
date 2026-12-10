# Build session PP63 report (Phase 2.5: method session two, M-R27 passed), 2026-12-10

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the start; route B, as the prompt named (decision 318).

Usage: session claude-opus-5-5 at xhigh: 89 requests, peak context 557910 tokens, cached re-reads 33501688 tokens, new input 1038149 tokens, output 142094 tokens; subagents claude-opus-5-5 at xhigh (5 agents): 62 requests, peak context 330637 tokens, cached re-reads 8688570 tokens, new input 781706 tokens, output 100493 tokens (python tools/usage_report.py --session e94b32c1; transcript <the user's folder>\.claude\projects\<this project>\e94b32c1-8a22-40b3-9414-c32db3f1871f.jsonl)

The session was opened on 2026-12-09 at 05:20 and held for remote use until the prompt came at 16:53 the same day; it had run nothing before the paste. Dwayne paused it after M-R27's pass and resumed it.

## Usage by stage (decision 579 (a))

`python tools/usage_report.py --session e94b32c1 --stages --name PP63`, read as the report was written, up to the request of 2026-12-10 08:43Z (the closing gate, commit and run come after it):

| Stage | Requests (the session's, its agents') | Cached re-reads | New input | Output | Context at its end |
|---|---|---|---|---|---|
| setup | 21 (21, 0) | 3868570 | 260260 | 13249 | 28 % |
| M-R27: build | 42 (42, 0) | 16631991 | 183304 | 90608 | 46 % |
| M-R27: item-check round 1 (wf_4c6d90ad-bf8) | 63 (1, 62) | 9152336 | 782023 | 100531 | 46 % |
| M-R27: after round 1 (fixes) | 17 (17, 0) | 8680961 | 72878 | 29550 | 54 % |
| the hand-off | 8 (8, 0) | 3856400 | 521390 | 8649 | 56 % |
| all stages | 151 (89, 62) | 42190258 | 1819855 | 242587 | |

The hand-off's new input is the pause's cost: the cache had gone, so the whole context was written again at the resume. `get_usage`'s weekly allowance read 51 percent (all models) at the end of setup, at M-R27's start and before item-check, and 52 percent before the last full gate, at the pass and at the hand-off; Fable 26 percent throughout.

## Setup

- WHERE YOU RUN: the main checkout on Dwayne's PC, `Windows-11-10.0.26300-SP0`, origin the project's GitHub repository; `git worktree list`: the main folder at `803d05d0` and Dwayne's record at `b1910ec7` (detached, S204); `tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5"; `git status -sb` clean, no stash; the reviewer agent type offered; the prompt's last line reached the session.
- `python tools/public_guard.py hooks check`: "git's own hooks are set: core.hooksPath reads tools/githooks and its shims (pre-commit, commit-msg, pre-push) are HEAD's; git's commit-msg hook ... refused it by its rule (private-address)", exit 0.
- HEAD `803d05d` level with origin, its subject PP62's closing commit, HEAD^ `ae9da26`; run 1294 (48313059509), attempt 1, green, 5322 passed (headless 4459 in 1051.68 s, ui 863: shard 1 286 in 685.73 s, shard 2 289 in 820.82 s, shard 3 288 in 829.24 s).
- Install clean ("Successfully installed jjcad-0.0.1"); renderer check: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti, orbit 57.9 fps, "3 passed in 17.59s"; quick gate: 13 passed in 14.94 s (docs only). No full gate at setup: `803d05d`'s tree `00a25d1` had its full record (5340 passed in 2384.74 s) and run 1294 green.
- The planner chat's file numbers decisions 579 and 580; `0e6b0ea` recorded both verbatim (sha256 `136cfe2a...`, by the method that gives decision 578's recorded `91e5aac8...`) and made the five edits they list.

## Items

| Item | Result | Commits | Evidence |
|---|---|---|---|
| M-R27 | **passed** (`items.py pass`, run from the base copy: "M-R27 passed: 26b2036, ff700b4; full 5360 passed in 2371.88 s") | `26b2036`, `ff700b4` | the full gate on `ff700b4`'s tree `31a1ed3`: "full: 5360 passed in 2371.88 s", "full: no trace written", the pointer at (-778, 795) before and after; run 1297 green; its usage row in `docs/progress/log.md` |
| M-R24, M-R28, M-R25, M-R26 | not started | none | M-R24 next: a `tools/gate.py` change judged at its base, with held full gates, a replay and CLAUDE.md's gate lines; at 54 percent of the context after M-R27's pass it did not fit before decision 324's line with the closing work |

`python tools/base_judge.py status M-R27`: "base 0e6b0ea; 3 checker path(s) changed": `.claude/skills/item-done/SKILL.md` "item-check: held", `tools/item_check.py` "item-check: from the copy; items.py pass: from the copy", `tools/items.py` "items.py pass: from the copy"; no ordinary-addition line, since no file in `JUDGING_FILES` changed. No file a gate reads changed, so the ordinary full gates judge it.

Step 2a (decision 333): M-R27 changed no `jjcad/` line, no shared fixture and no importer: no mutation, property, random or fuzz step ran. Step 2c: the checkers' eval set was not run (S324; the first open point below).

## Commits and runs

| Commit | What | Local gate | Actions run |
|---|---|---|---|
| `0e6b0ea` | setup: decisions 579 and 580 and their edits, run 1294's counts | quick (docs): 13 passed in 14.51 s | 1295 (48415843208), attempt 1, green, 4459 passed in 1060.08 s, ui skipped |
| `26b2036` | M-R27: the records; S323, S324 | quick: 1124 passed in 597.75 s; full (tree `7369ef3`): 5354 passed in 2371.74 s | 1296 (48422014033), attempt 1, green, 4473 passed in 1239.25 s, ui skipped |
| `ff700b4` | M-R27: item-check round 1's rows; S323 to S325, M54 | quick: 329 passed in 206.23 s; full (tree `31a1ed3`): 5360 passed in 2371.88 s | 1297 (48432832570), attempt 1, green, 4479 passed in 1166.15 s, ui skipped |
| the closing commit | hand-off; carries M-R27's pass (its subject names `item pass M-R27`, decision 572) | full on its tree before the commit (`.gate/records`) | read after the push, in the session's reply |

## M-R27: what changed

- (a) `item_check.py record` counts an agent's tokens through `usage_report.py`'s reading, once a request: PP62's run `wf_47779593-c78`, recorded at 24,989,692 tokens in, counts 13,540,507, the sum of `--workflow`'s rows. The old count was not "about twice" throughout: this item's round 1 reads 47,958,117 by it and 9,470,276 by its requests.
- (b) `items.py pass` writes the item's usage row into the progress log (`usage_report.py --by-item --item`, in a process of its own) with the allowance `--allowance` gives; the row names the sessions whose part it does not hold. M-R27's own pass ran the base's `items.py`, so its row was written by the item's own function right after it.
- (c) `items.py metrics` leaves `held` out of decision 113's mean as it does `waited`, and the log line carries both: the longest full gate reads 40.1 min (463.3 before: the run of 2026-12-08 03:39 was held 424.2 min). The quick level's mean still holds PP47's 465.4-minute run, logged before `held` was kept.
- (d) The record names an agent that ran below its agent file's effort, from the as-run record, its transcript and the run record: a note, never a refusal. None in round 1.
- (e) An item's earlier rounds stay in its record, each with its tokens and its rows.
- (f) The item routine's step 2b carries `base_judge.py status`'s ordinary-addition lines into each item-check prompt and the report's row; step 6 names `--allowance` and the stage table.
- (g) `usage_report.py --session <id> --stages` prints the table above and checks it against the usage line, which now counts a workflow's agents: the reports of PP56 to PP62 each say "no subagent" of a session that ran item-check.

Every new test was seen failing first, each part stubbed alone (`.gate/pp63-mr27-failfirst.txt`, `.gate/pp63-mr27-r1-failfirst.txt`, `.gate/pp63-mr27-r1-stubs.txt`), each file restored from its copy; `git grep -n --untracked STUB -- jjcad tests tools` empty after each run.

**PP56 to PP62 by stage**, for the planner chat's running table (579 (c)), from their finished transcripts (`.gate/pp63-stages-pp56-pp62.txt`; tokens in, millions):

| Session | All | Setup | Build | item-check | After a round | After the pass |
|---|---|---|---|---|---|---|
| PP56 | 107.7 | 4.1 | 39.8 | 19.4 | 18.6 | 25.9 |
| PP57 | 151.0 | 2.4 | 73.8 | 24.8 | 26.8 | 23.2 |
| PP58 | 117.8 | 2.2 | 33.4 | 16.4 | 10.8 | 55.0 |
| PP59 | 108.1 | 2.9 | 32.9 | 7.5 | 9.8 | 53.5 |
| PP60 | 153.9 | 2.8 | 42.7 | 34.0 | 58.2 | 16.2 |
| PP61 | 111.4 | 2.5 | 47.3 | 22.1 | 19.1 | 20.5 |
| PP62 | 85.1 | 3.5 | 34.5 | 14.4 | 18.3 | 14.3 |

PP59's build column holds M-R30's and M-R24's; PP60's last column is its hand-off inside M-R31. item-check is 7 to 22 percent, not the largest share; the session's own re-reads while it builds, fixes and closes are.

## item-check

| Round | Run | Agents, tokens | Reviewer | Mr. Hamilton | Outcome |
|---|---|---|---|---|---|
| 1, held at the base, on `26b2036` | `wf_4c6d90ad-bf8` | 5; in 9,470,276, out 100,493 by the requests (the base's record: 47,958,117 and 540,149) | PASS: 0 blocker, 0 major, 1 minor (row 7), notes 8 to 14 | FLAG, no FAIL: FLAGs rows 1 to 6, notes 15 to 19, row 20 not checked, PASS rows 21 to 24 | rows 2 to 7 fixed in `ff700b4`, each test seen failing first; row 1 to the planner chat |

Three verifiers ran (rows 1 to 3, each "stands"); rows 4 to 6 were past the cap. No round 2: round 1 found no blocker and no FAIL (decision 323). Mr. Hamilton's verdict per item: M-R27 FLAG, no FAIL. His findings the reviewer did not raise: FLAG rows 1, 2, 4 and 5 and notes 15 to 17, 19 and 20 (rows 3, 6 and 18 the reviewer noted too); rows 2 to 6 confirmed real and fixed in `ff700b4`.

Minors and notes, one line each:
- 7 (an open window read "to the session end"): fixed, it reads to the last request read.
- 8, 13, 21 to 24: nothing asked, or row 1's point.
- 9 (the eval tool read keys the record never had): fixed with row 6, its test on a record `item_check.merge` makes.
- 10 (PP47's run still in the quick mean): said above and in S325.
- 11 (rounds numbered by the session): fixed with row 3, "of this session".
- 12 and 22 (`tools/usage_report.py` runs inside the record's process, on no judge's list): for the planner chat, S323 (1) and S325.
- 14 and 18 (the baselines page said two things): corrected.
- 15 (a resumed run's restarted call counted once in the record, twice by `--workflow`): S323 (1) reworded.
- 16 (what a stage's name holds): the names changed, and the table says up to when it was read.
- 17 (`make_prompt.py` by another path): fixed.
- 19 (no M-entry): M54 written.
- 20 (not checked: the runs and PP56 to PP62's figures): the runs are above, the seven tables in `.gate/pp63-stages-pp56-pp62.txt`.

## Session-settled entries

- S323: how the records count: one rule, the usage line's missing agents, the past sessions by stage, where a stage begins, what an item's row covers, the effort note's sources, the earlier rounds' rows.
- S324: step 2c's eval set not run, its reason and its cost; the planner chat's to confirm or refuse.
- S325: item-check round 1's rows and how each was decided.

## Method changes

- **M54** (session PP63, item M-R27). Before: the record counted every transcript line and each round replaced the last; an agent below its file's effort was merged without a word; no step wrote an item's tokens or allowance; decision 113's mean held the minutes a gate was held; the usage line left out a workflow's agents; no table said where a session's tokens went. After: the record counts once a request, keeps every round and names such an agent; `items.py pass` writes the usage row; `held` is out of the mean; the usage line counts every subagent; `--stages` prints the table; steps 2b and 6 of the item routine say so. Evidence: 13,540,507 against 24,989,692 for PP62's run, 40.1 against 463.3 min, seven past sessions' stages adding up to their usage lines. Risk: a figure read wrongly would mislead the efficiency table; the guards: the table is checked against the usage line each time it prints, the record's verdict reads only the journal and `meta.json`, and `item_check.py` and `items.py` stay on M-R15's list. Commit: `26b2036`.

Goldens: none promoted; the full gates' 18 goldens compared, 0 NEW-VIEW. No hands-on step (no item changes what the user sees).

## Open points

- For the planner chat (S324): M-R27 changed `tools/item_check.py` and the item routine's step 2b, which step 2c names, and the checkers' eval set was not run. No lens or verifier is told anything new for any case of the set, but the waiver is not the builder's to give: confirm it or refuse it. The two cases whose change touches a listed file, twice before and twice after, are an estimated 110 million tokens, 2 to 3 points of the weekly allowance.
- For the planner chat (S323, S325): whether `tools/usage_report.py`, which now runs inside `item_check.py record`, joins M-R15's list (M-R20's precedent) or stays off it (S270's); it gives figures and notes, no verdict.
- For the planner chat (decisions 578 (e), 580 (a)): S313 to S316's, S319's and S320's points stay open for a later item.
- For Dwayne: git's own hooks run on every commit and push in the jjcad folder, his own included, and a real shim change is his to commit by hand (decisions 577 and 578 (c)); the worktree record at `b1910ec` (S204); candidates pending (decision 536 (b)).
