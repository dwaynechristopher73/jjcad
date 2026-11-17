# Session PP13's report: Phase 2.5, decisions 328 to 339, M-R4 blocked again, decision 329's fix, E5b's fix for decision 338, M-R9 and M-R10, 2026-11-17

Model: Opus 5.5 (`claude-opus-5-5`) at effort xhigh as read from the session at its start (`mcp__ccd_session_mgmt__get_session` on `self`, 2026-11-17: model `claude-opus-5-5`, effort `xhigh`), route B under decision 318, the level the prompt's header names; every reviewer round ran on the item routine's own `reviewer` subagent.

Usage: session claude-opus-5-5 at xhigh: 351 requests, peak context 708143 tokens, cached re-reads 149821685 tokens, output 322022 tokens; subagents claude-opus-5-5 at xhigh (9 agents): 372 requests, peak context 227945 tokens, cached re-reads 36858047 tokens, output 400079 tokens (python tools/usage_report.py --session 91265d92; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\91265d92-3407-4fa7-a265-9829bb9de623.jsonl)

after setup: 25 percent

Context: the first request held 97,523 tokens (9.75 percent) before anything was read (the transcript's first request); `mcp__ccd_session_mgmt__get_usage` read 100,650 tokens (10 percent) after the guard's one command, beside PP12's 69,865 (decision 339: the same five lines sum to 70,833 here); 25 percent after setup and the planner file's reading, 43 after E5b's round 1, 55 after M-R9's round 1, 63 at M-R10's start, about 76 at the hand-off; no summary of the context.

## Setup (decision 140)

| Check | Result |
|---|---|
| WHERE YOU RUN | `pwd` C:\Users\dwayn\Documents\jjcad; platform Windows-11-10.0.26300-SP0; one remote, github.com/dwaynechristopher73/jjcad; one worktree, the main checkout; `tools/stream.py where` exit 0, "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5" |
| The tree | `git status -sb` clean, no stash; the Agent tool offered `reviewer`; the prompt's last line was there |
| HEAD | level with origin at `96fc2c0`, "P2.5: session PP12 hand-off: ..."; its parent `f32bc22`, the header's branch sha |
| HEAD's run | 906 (44018970825), attempt 1, green, 3132 passed (headless 2381 in 529.09 s, ui 751: shard 1 252 in 624.67 s, shard 2 252 in 539.68 s, shard 3 247 in 525.71 s); written into STATUS.md's row for PP12's closing commit |
| Install | `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`: no error |
| Renderer | `python -m pytest tests/ui/test_benchmark.py -s -q`: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 7.13 s |
| Gate | `python tools/gate.py quick`: 13 passed in 11.0 s; no full gate at setup (PP12's closing commit has its full-gate record on the tree before the report's copy, `.gate/records/c88692e28bda5fe6abc0a37ade20673df6c7ffee.json`, 3150 passed in 1061.78 s, and its green run) |
| The planner chat's file | decisions 328 to 339, two fix jobs (329, 338) |

## The commits, their gates and their runs

Each commit was pushed alone by its full sha after its local gate; every run is attempt 1 and green; no run failed (907 to 917).

| What | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decisions 328 to 339 and their edits; Q17 answered; M-R4 blocked on Q18 (S72); S71 | `345348d` | quick (docs): 13 passed in 11.11 s; the record tests 196 passed in 66.62 s | 907 (44051657728), attempt 1, green, 2381 passed in 498.72 s, ui skipped |
| Decision 329: the seven drop-down label checks | `06aa352` | quick: 604 passed in 642.1 s; full: 3150 passed in 1051.78 s | 908 (44054171646), attempt 1, green, 2381 passed in 483.27 s, ui skipped |
| E5b: decision 338's limit; S73, S74 | `6c4771c` | quick: 1493 passed in 748.82 s; full: 3151 passed in 1049.88 s | 909 (44059305934), attempt 1, green, 2382 passed in 457.86 s, ui skipped |
| E5b: the review's round 1; S75 | `313ffa2` | quick: 469 passed in 467.21 s; full: 3157 passed in 1068.38 s | 910 (44065126719), attempt 1, green, 2388 passed in 292.11 s, ui skipped |
| E5b: the review's round 2; S76 | `628dbbc` | quick: 133 passed in 76.42 s; full: 3161 passed in 1051.05 s | 911 (44069659147), attempt 1, green, 2392 passed in 429.15 s, ui skipped |
| M-R9: mutation on the changed core lines; M13 | `1754584` | quick: 698 passed in 780.11 s; full: 3167 passed in 1061.65 s; screen: 769 passed in 727.62 s | 912 (44075977216), attempt 1, green, 2398 passed in 522.69 s, ui skipped |
| M-R9: the review's round 1; S78 | `332b55b` | quick: 154 passed in 171.71 s; full: 3170 passed in 1069.57 s | 913 (44085692308), attempt 1, green, 2401 passed in 469.56 s, ui skipped |
| M-R9: the review's round 2; S79 | `eaab5e2` | quick: 99 passed in 120.42 s; full: 3173 passed in 1072.31 s | 914 (44090827123), attempt 1, green, 2404 passed in 357.82 s, ui skipped |
| M-R10: the commit guard's report; M14 | `aac762b` | quick: 234 passed in 110.17 s; full: 3175 passed in 1079.66 s | 915 (44095384454), attempt 1, green, 2406 passed in 424.86 s, ui skipped |
| M-R10: the review's round 1; S81 | `23793d3` | quick: 52 passed in 42.61 s; full: 3177 passed in 1078.17 s | 916 (44100839373), attempt 1, green, 2408 passed in 595.95 s, ui skipped |
| M-R10: the review's round 2; S82 | `43025fc` | quick: 52 passed in 42.75 s; full: 3177 passed in 1079.0 s | 917 (44106076977), attempt 1, green, 2408 passed in 601.05 s, ui skipped |
| The closing commit | the closing commit | full on its tree before the report's copy: 3177 passed in 1082.71 s, no trace, the real pointer at (-781, 591) before and after (.gate/records/b245f107b08d7d022f2ec0c515c59d70d6d3230d.json); quick on the closing tree, its result in the session's reply | read after the push, in the session's reply |

The pointer lines: every full and screen gate read the real pointer where it was before and after and wrote no trace, but one: `313ffa2`'s full gate read (-1710, -152) before and (-781, 591) after, "moved during the run", every test passed; Dwayne's own input (no test moves the real pointer but the end-to-end test, which puts it back), not rerun.

## The items and jobs

### M-R4: blocked again (Q18, S72)

Decision 339 kept the target. The first request held 97,523 tokens (9.75 percent) before anything was read; with CLAUDE.md, the memory index, the prompt and the brief all at nothing, about 7.85 percent would stay before setup reads a line. The listings that remain are named in Q18 and S72. Switching the plug-ins off took about 1,000 tokens of skill listings.

### Decision 329's fix job: the seven drop-down label checks (`06aa352`)

`toolbar_run` counted the whole row, where the icon alone passed a blank label; it now counts the label's own columns (the icon fills columns 1 to 15, the label starts at 33). With every label drawn blank (a STUB style sheet in `panels.py`) the six test functions fail on their label lines, `assert 0 >= 20`; shapes:132 failed alone with only the Circle submenu blank; the old helper with the same stub: 6 passed. The planner's line 160 (the Feature Options selector) already failed blank and is unchanged; arcs:64 was the seventh (S74). Its round: PASS, 4 notes (1 answered: the blanked-proof rule re-proves the margin; 2 to 4 taken in M-R9's commit: one helper `label_pixels` for both drop-down readers, the count printed, drawn labels 79 to 304 bright pixels against 20).

### E5b: decision 338's degenerate limit (passed again; three rounds)

Every size a create operation given no `scale` checks reads the solver's `DEGENERATE_LENGTH` (1e-7 mm): the Line's ends, the rectangles' sides, the tangent circles' radius (both branches), the slots' half-width, inner radius and end arcs, the Tangent Arc's radius; a given `scale` never puts the 2-pixel floor under it. A 5e-8 mm Line is refused with "Line: its two ends are too close together" where the solve refused it as `sketch.edit.unsolved`. The decision's "a line of 2e-7 mm made" cannot hold: a line under `JOIN_TOLERANCE` (1e-6 mm) is refused when the sketch is rebuilt, so the test holds the limit with a circle from both sides and makes a 2e-6 mm line (S73, for the planner chat). Rounds: 1 on `6c4771c`, 1 blocker 2 majors 5 notes (S75); 2 on `313ffa2`, 1 blocker 1 major 5 notes (S76; with it two mutants of `session.py` that M-R9's first run found, killed by a stand-in window test); 3 on `628dbbc`, PASS, 3 notes (S77).

### M-R9: the tests shown able to fail (passed; three rounds)

Step 2a: `python tools/nightly.py --only mutation --lines-since <base> --item <id>` (`tools/mutate_lines.py`, `tools/line_hits.py`): one mutant a changed core line (mutmut 2.5.1's own rules), each run only against the tests that reach its line, a line run at import or in a wider fixture's set-up against the whole set, tests failing in the copy left out and named; survivors to the file the reviewer reads first. The close-out's MERGE blocks run the four deep steps before the merge; a run that names its steps keeps the session's mark, and CLAUDE.md's row names only those forms. Evidence: on E5b's 44 changed core lines, 14 mutants, 13 killed, 1 survived (an annotation's `|` made `&`, equivalent), 550.6 s (9.2 minutes): over decision 330's about 5 minutes, so the budget is the planner chat's (M13). Step 2a ran nothing for this item (no core line). Rounds: 1 on `1754584`, 1 blocker (a session's mark released by its own step) 4 majors 12 notes (S78); 2 on `332b55b`, 1 blocker (CLAUDE.md's bare command) 2 majors 5 notes (S79); 3 on `eaab5e2`, PASS, 7 notes (S80).

### M-R10: the tests guarded from their builder (passed; two rounds)

The commit guard notes HEAD before a commit; a new PostToolUse entry reads each new commit with `--after`, and `commit_guard.py --range <base>` (step 3, before the reviewer) reads an item's commits whatever hook fired: an existing test's assertion (assert, the repository's `assert_...(` and `_assert...(` helpers, `pytest.raises`, `approx`, `fail`, `waitUntil`) changed or removed, a deleted or moved test file included, together with code under `jjcad/` and no "Test changed:" line with its reason, is reported, never blocked, into `.gate/review/test-changes/`. The reviewer reads those first and names the four routes of a bent test; CLAUDE.md's tests rule: stop on a test that disagrees with the SPEC, bend neither. The PostToolUse entry is live from the next session (settings load at a session's start); the before-commit half ran live here. Step 2a ran nothing (no core line). Rounds: 1 on `aac762b`, 1 blocker (a deleted or moved test file unread) 5 majors 11 notes (S81); 2 on `23793d3`, 0 blockers 3 majors 6 notes (S82), fixed in `43025fc` with no further round (decision 138).

## The deep steps by event (decision 333)

Mutation on changed core lines: run as M-R9's evidence on E5b's lines (550.6 s, above); not run for decision 329's job, M-R9 or M-R10 (no core line), and E5b's fix changed `jjcad/plugins` only. The deep property run, the random-order run and the importer fuzz: not run (no item changed the sketch model, the solver, undo, transactions, the file format, a shared fixture or an importer).

## Method changes

- M13 (`1754584`, `332b55b`, `eaab5e2`): step 2a's mutation on an item's changed core lines; nightly.py's steps by event, which keep the session's mark; the blanked proof for pixel checks.
- M14 (`aac762b`, `23793d3`, `43025fc`): the commit guard's report of an existing test bent with the code; step 3's `--range`; the reviewer's four routes.

## S-entries

S71 (the close-out rows in the MERGE blocks), S72 (M-R4 blocked on Q18), S73 (the 2e-7 mm line and `JOIN_TOLERANCE`), S74 (decision 329's list of seven), S75 to S77 (E5b's three rounds), S78 to S80 (M-R9's three rounds), S81 and S82 (M-R10's two rounds); each in `docs/status/phase-2-5-decisions.md`.

## Minors decided

Decision 329's round: 4 notes, 3 taken, 1 answered. E5b: 5, 5 and 3 notes (S75 to S77). M-R9: 12, 5 and 7 notes (S78 to S80). M-R10: 11 and 6 notes (S81, S82). Each note is answered or taken one line each in its S-entry.

## Goldens

None added or changed.

## Open points

- For Dwayne: queue row Q18 (M-R4's target: the start reads 9.75 percent before anything).
- For Dwayne: the scheduled task `jjcad-nightly` is switched on (it ran 2026-11-17 02:32, next 2026-11-18 02:31) though decision 333 retired it; no night is recorded in this checkout; switching it off is his.
- For the planner chat: M-R9's step took 9.2 minutes on E5b's lines (M13); a line from 1e-7 to 1e-6 mm is refused as unsolved (S73).
- The builders' points carried in `docs/progress/handoff.md`.
