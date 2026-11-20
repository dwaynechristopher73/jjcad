# Session PP22's report: Phase 2.5, decision 364 built, E21 and E23 passed, 2026-11-20

Model: Opus 5.5 (`claude-opus-5-5`) at effort xhigh as read from the session at its start (`mcp__ccd_session_mgmt__get_session` on `self`, 2026-11-20: model `claude-opus-5-5`, effort `xhigh`), route B under decision 318, the level the prompt's header names; no other model or level.

Usage: session claude-opus-5-5 at xhigh: 359 requests, peak context 774651 tokens, cached re-reads 165845573 tokens, output 326855 tokens; subagents claude-opus-5-5 at xhigh (3 agents): 155 requests, peak context 275962 tokens, cached re-reads 21508374 tokens, output 211939 tokens; subagents claude-opus-5-5 at high (1 agent): 14 requests, peak context 38088 tokens, cached re-reads 405699 tokens, output 7716 tokens (python tools/usage_report.py --session 1530ead4; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\1530ead4-c25e-4e07-9e6f-9344c9369730.jsonl)

M-R4's figures (decision 352): the session's first request (the pasted prompt) held 97,368 tokens (9.7 percent), read from the transcript by a scratch script; `get_usage` once, after setup and the Read first list (`.gate/read-first.md`, the KB index and the tricky-code index) and before the planner file, 128,046 tokens (12.8 percent): 30,678 tokens (3.1 percent) after the first request. Just over 3 percent: setup read HEAD's run by its short sha first (no answer) and again by its full sha, and its counts, before the list.

## For Dwayne first

| What | The line |
|---|---|
| Decision 364 built | a hands-on script that dies now takes its JJ CAD window with it: the driver starts the app inside a Windows job object (`7f52c88`, `fc5351b`, M21); reviewed before any real-input run; no real-input run was made this session |
| What the walk found | E23's walk asked every command 16680 hostile asks; nine faults were fixed, among them a hang: an ellipse 10 mm by 1e40 mm froze OCCT's face maker with no answer, and would have frozen the app |
| For the planner chat | far-out sketch geometry (circles 1e9 mm out) is refused late, after the rebuild, in coded words; refusing it up front needs a reach limit for sketch geometry, a product limit (S142) |

## Setup (decision 140)

| Check | Result |
|---|---|
| WHERE YOU RUN | `pwd` C:\Users\dwayn\Documents\jjcad; platform Windows-11-10.0.26300-SP0; one remote, github.com/dwaynechristopher73/jjcad; the main checkout on `phase-2-5` at `d2f02d1`, and a second worktree, detached at `b1910ec`, in an earlier session's scratchpad folder (left as found); `tools/stream.py where`: main checkout |
| The tree | `git status -sb` clean, no stash; the Agent tool offered `reviewer`; the prompt's last line was there |
| HEAD | level with origin at `d2f02d1`, "P2.5: session PP21 hand-off: ..."; its parent `42c2c72`, the header's branch sha |
| HEAD's run | 977 (44676809729), attempt 1, green, 3514 passed (headless 2750 in 434.48 s, ui 764: shard 1 257 in 653.98 s, shard 2 257 in 669.9 s, shard 3 250 in 678.71 s), read with `python tools/run_count.py 44676809729` |
| Renderer | `python -m pytest tests/ui/test_benchmark.py -s -q`: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 7.16s |
| Gate | `python tools/gate.py quick`: 13 passed in 11.64 s; no full gate at setup (PP21's closing commit has its full-gate record and its green run) |

## The commits, their gates and their runs

| Commit | What | Local gate | Actions run |
|---|---|---|---|
| `ab1ea52` | decisions 362 to 364 and their edits; run 977's counts | quick (docs): 13 passed in 11.54 s | 978 (44712958934), green, 2750 passed in 431.45 s |
| `7f52c88` | decision 364: the app's life tied to its script's; M21 | quick: 145 passed in 67.29 s | 979 (44714229677), green, 2751 passed in 620.7 s |
| `fc5351b` | decision 364: the review's round (release, a refused launch) | quick: 148 passed in 69.18 s | 980 (44716759703), green, 2754 passed in 645.06 s |
| `f840071` | E21: the replay check past files; S141 | full: 3538 passed in 1207.15 s; screen: 782 passed in 792.67 s | 981 (44717405567), green, 2756 passed in 639.56 s |
| `69737f6` | E23: the walk; seven faults fixed; S142 | full: 3688 passed in 1217.52 s | 982 (44731510576), green, 2906 passed in 550.87 s |
| `24e5ef0` | E23: the review's round 1; S143 | full: 3699 passed in 1210.26 s | 983 (44742326573), green, 2917 passed in 658.39 s |
| `c3fbc44` | E23: a test for Scale's guard (the final mutation run) | full: 3700 passed in 1208.74 s | 984 (44748121026), green, 2918 passed in 539.57 s |
| the closing commit | STATUS, the hand-off note, the prompt, this report | full on its tree before the report's copy (`.gate/records`, tree `84f110a`): 3700 passed in 1211.75 s; quick on the closing tree | read after the push, in the session's reply |

No red run. No summary of the context.

## Decision 364 (before any item)

The driver's `App` starts the app through `tools/handson/tied.py`'s `launch`: suspended, joined to a job object set to end its processes when its last handle closes, then resumed; App.close releases the job. Test first: a made script launches a stand-in app and dies of an access violation; with `launch` stubbed to the old Popen, "AssertionError: the script died (exit code 0xC0000005) and the app it launched was still running 10 s later". The reviewer (before any real-input run): 0 blockers, 2 majors (no test held `release`; none held a refused launch), each fixed test first in `fc5351b` (seen failing with release a no-op and with the refusal not ending its process); notes 1, 3, 4 taken, 2, 5, 6 answered, 7 shown by run 979 (the job test on the hosted runner). M21.

## E21: the replay check past files (passed)

`python tools/items.py pass E21`: "E21 passed: f840071; full 3538 passed in 1207.15 s". A save or an export is passed over (path and changed mark left out for that test); a design is set up as it began, watched at `Journal.start` (a file opened again when unchanged, a model imported again, a handed-in design from its form). Survey of run 977's 74 file, start and save tests: 72 now compared (FLOOR 673 to 745); groups file 26 to 1 (a planted destructive command), start 42 to 1 (a start holding an unregistered feature type), save gone; each with its words in the report. One UI test's setup typed (`feature.delete` for `del session.document.features[:]`, decision 346). Tests seen failing first with the pass-over stubbed ("assert 'file' == 'compared'") and the set-up stubbed ("assert 'start' == 'compared'", "DID NOT RAISE"). No reviewer round (a test-only change, decision 138); screen 782 passed; random order 3 passed in 853.53 s; no mutation (no core line). S141.

## E23: every command meets hostile values (passed)

`python tools/items.py pass E23`: "E23 passed: 69737f6, 24e5ef0, c3fbc44; full 3700 passed in 1208.74 s". Research first: photocraft (MIT or Apache-2.0) and craft-contrib (no licence file, read for ideas only; RFC-0047 renumbered RFC-0071); no point needed a Confirm row (S142). The walk: `tests/hostile.py` in a child process (E20's `Reader`), 16680 asks deep in 89 s, 145 tests short; each judged done (no non-finite number left) or a coded refusal leaving the state dump, the saved design, the open sketch, the undo list and the changed mark as they were; kept asks replayed. The SPEC's failing tests: the planted commands, the walk seen missing them with its fault check and its comparison stubbed. Faults found and fixed (kept asks seen failing first): `file.open` on a NUL path; Insert SVG's angle; the inserts' overflow at 1e308 and kernel failure at a scale of 1e50; the Spline at 1e50; Box past OCCT's confusion and infinite (1e100); a needle ellipse hanging OCCT's face maker; Scale and Fillet writing infinity; and the typed Line Length and Ellipse Major under `LINE_LIMIT` (S139 (1), S140 (2)). Review: round 1 on `69737f6`, 1 blocker and 4 majors, each fixed test first in `24e5ef0`; round 2 on the blocker's fix: PASS. Mutation (decision 363): all 25 mutants of the 60 changed core lines run, 22 killed, two killed by `c3fbc44`'s test, one equivalent. Property 4 passed in 220.91 s, random order 3 passed in 867.33 s, fuzz 167 passed in 118.32 s. S142, S143.

## Decisions recorded, S-entries, method changes

- Decisions 362 to 364 recorded verbatim (`ab1ea52`).
- S141 (E21), S142 and S143 (E23).
- M20 (`ab1ea52`): the item routine's mutation step runs every mutant (decision 363). M21 (`7f52c88`): the hands-on app's life tied to its script's (decision 364).

## Reviewer minors decided

- Decision 364's round: notes 1 (the launched process held too), 3 (a timed-out wait keeps the sentence), 4 (a refused launch removes its data folder) taken; 2 (the suspended start untested), 5 (no breakaway), 6 (the no-window child untied) answered; 7 shown by run 979.
- E23 round 1: S142's code, Insert DXF's sentence, `path` by its schema taken; the needle as a hole, `points()` centres only, the snapshot's bodies and preferences, no per-command count past the schema, the fuzz step's name, the typed-size words, `snaps.py`'s grid, Box at 1e-7 exactly, the needle rule's root cause answered (S143). Round 2's note (no box just under 1e100) answered.

## Open points

- For the planner chat: S142's reach class (create operations 1e9 mm out refused late, coded); S143's notes (the needle rule's root cause, a needle as a hole, the window's snap grid far out).
- For the next session: seven UI tests compared and not listed (FLOOR 745 to 752).
- Carried: E8's builder points; E6b's carried notes; `jjcad-nightly`, `.gate/sessions` and `pin/pillow-12.3.0` are Dwayne's.

## Hand-off

The next prompt: `docs/research/next-session-prompt.md`, M-R11 and E8, route B (`python tools/make_prompt.py`: 20 claims checked, 0 FAIL). STATUS.md's PP22 section and Next step, `docs/progress/handoff.md` rewritten.
