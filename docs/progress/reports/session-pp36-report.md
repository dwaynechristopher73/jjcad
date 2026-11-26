# Build session PP36 report (Phase 2.5: E27 passed), 2026-11-26

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the start: route B, as the prompt's header named it. The subagents ran as their agent files set them (the reader on Haiku 5.5 at low, once; the reviewer on Opus 5.5 at xhigh, two rounds).

Usage: session claude-opus-5-5 at xhigh: 260 requests, peak context 605219 tokens, cached re-reads 98953594 tokens, output 229766 tokens; subagents claude-haiku-5-5 at low (1 agent): 7 requests, peak context 36430 tokens, cached re-reads 154422 tokens, output 4884 tokens; subagents claude-opus-5-5 at xhigh (2 agents): 112 requests, peak context 202360 tokens, cached re-reads 14141119 tokens, output 126088 tokens (python tools/usage_report.py --session PP36; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\ff04791c-85fb-4870-b6cf-96b759f96603.jsonl)

The usage line was printed before the closing gate; what follows it is not in it.

Context: 13 percent after setup and the Read first list, 37 percent when E27's first code and tests were written, 48 percent at the first review, 59 percent at E27's last commit. No summary of the context. E14 was not started: E27 took about 45 points, and E14 (five costs, spikes and timing tests) is larger than what was left before the 90 percent line.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `dwaynechristopher73/jjcad`; `tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5"; `git status -sb` clean, no stash. `git worktree list` also lists a detached worktree at `b1910ec` in another session's scratchpad (left as it is). The Agent tool offered `reviewer`.
- HEAD `c9f2af3`, level with origin, `HEAD^` = `513aaf2`; its run 1089 (45822063011), attempt 1, green: 4305 passed (headless 3504 in 727.48 s, ui 801: shard 1 267 in 895.01 s, shard 2 265 in 713.71 s, shard 3 269 in 808.02 s).
- Install; renderer check "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 12.80s; quick gate (docs only): 13 passed in 13.48 s. No full gate at setup: HEAD's tree had its record (4323 tests in 1718.79 s) and its green run.

## Items

| Item | Commits | Local gates | Runs | Verdict |
|---|---|---|---|---|
| Setup: decisions 402 to 405; backlog rows P95 and P96; run 1089's counts | `af1f1dc` | quick (docs): 13 passed in 13.2 s | 1090 (45828648862) green, 4305 passed | recorded |
| E27 | `8aeb1b2`, `8d220de`, `704320b`, `27d1f98`, `04c0ce9`, `1f726ee` | quick: 3524 passed in 1447.41 s; full: 4347 passed in 1715.79 s; quick: 442 passed in 181.55 s; full: 4349 passed in 1718.97 s; quick: 3469 passed in 1409.53 s; full: 4353 passed in 1717.95 s; quick: 443 passed in 180.19 s; full: 4353 passed in 1718.61 s; quick: 3468 passed in 1413.65 s; full: 4355 passed in 1719.42 s; screen: 822 passed in 1083.88 s; quick: 111 passed in 42.1 s; full: 4355 passed in 1720.63 s | 1091 (45835905057) green, 3525 passed; 1092 (45843870282) green, 3527 passed; 1093 (45856813525) green, 3531 passed; 1094 (45863804099) green, 3531 passed; 1095 (45872341623) green, 3533 passed; 1096 (45880530657) green, 3533 passed | passed |
| E14 | none | none | none | not started (context) |
| Hand-off, closing commit | the closing commit | full on its tree before the commit | read after the push, in the session's reply | the hand-off |

Gates that failed: none. No red run.

- **E27, measured first.** A spike with an add-on's Tangent that takes a spline (registered through API 1.7) put a Tangent between a line and a spline that share no end second in a batch of three: the third proposal was refused with the second's sentence ('K2: a line and a spline can be made tangent only where they meet; ...'), and after the batch the working copy still held the refused Tangent while the design did not. The built-in Tangent tool takes lines, circles and arcs alone, every pair of which has a tangent form, so through it the SPEC's batch passes today; the test uses the add-on's Tangent (S200 (1)).
- **E27 (a), every refusing path.** Read whole: Fix and UnFix, the prepare, the model's refusal of the references, the solver's raise (a touching Tangent's ends parted, the new constraint's curves with no end joined, any other fault), a conflict or a collapse, already satisfied, the commit refusing, the commit raising; and Fix on several items, which the typed batch reaches too. Each refusal takes the working copy back from the params taken before the constraint's own move; a fault puts the working copy, its report and its words back before it is raised, unless the commit kept the change; Fix's and UnFix's refused commit answers False (it answered True). One parametrized test compares the working copy whole before and after on 15 paths.
- **E27 (b), the plain words.** Before: the solver's 'K5: a line and a spline can be made tangent only where they meet; join them at a point first'. After: 'Tangent cannot be added: this line and this spline can be tangent only where an end of one is joined to the other, and none is. Join their nearest ends with Coincident first.', code `sketch.constraint.conflict`, the two curves as its ids, its fix the Coincident of the nearest ends, executed as its command in the test and the Tangent then taken. A circle: 'Put an end of this spline on this circle first.', its fix the nearer end on the circle; an ellipse the same words, no fix (the Coincident tool takes no ellipse); a closed spline: 'is closed, so it has no end where Tangent can hold it.'; two curves with no end: '... and neither has an end.'
- **E27 (c), the three sentences.** Delete Coincident: 'These ends stay together: the Tangent constraint between the line and the spline holds them. Delete it to part the ends.' (plural for two), naming only the constraints the solver holds at the two points it parted (`SolveResult.holding`). The parting refusal: '... needs an end of each curve to meet, and they would not after this edit, so nothing changed. Delete the constraint first, or move both curves at once.' A closed arc: 'The solution would close the arc into a full circle; the change was not applied.', and a constraint's and a drop's words likewise (`SolveResult.closed`); a Coincident whose own move takes an arc's end onto its start collapses it and keeps 'collapse ... to nothing'. Each shown on the status bar is read as words and on the bar's pixels (`tests/ui/sketch/test_e27_words.py`).
- **Each new test seen failing first.** On the product files before the change: `.gate/pp36-e27-failfirst.log` (30 tests), `.gate/pp36-e27-survivors-failfirst.log`, `.gate/pp36-e27-round1-failfirst.log` (7), `.gate/pp36-e27-round1-survivor-failfirst.log`, `.gate/pp36-e27-round2-failfirst.log`, `.gate/pp36-e27-round2-split-failfirst.log`. On stubs, one at a time, each file restored by bytes and `git grep -n --untracked STUB -- jjcad tests tools` empty after each: A (the take-back), B (the commit's put-back), D (Fix on several items' guard), E (a refused commit answering True), C (the status bar's paintEvent blanked, its text kept: the three pixel checks failing on their own lines, `.gate/pp36-e27-stub-c.log` and `-stub-c2.log`).
- **Deep steps.** Mutation, because the item changes `jjcad/core` and `jjcad/solver`, on each commit's changed lines: 62 mutants, 53 killed, 9 survived (`8aeb1b2`); 3 killed of 3 (`8d220de`); 23 mutants, 20 killed, 3 survived (`704320b`); 3 killed of 3 (`27d1f98`); and on `04c0ce9`'s lines 4 survived. Every survivor is killed by a test (each mutant rebuilt and run: `.gate/pp36-e27-survivors.log`, `-survivors-3a.log`, `-survivors-3b.log`), taken out with an unreachable guard, or named as changing nothing (the `holding` fields' defaults, confirmed by the review's round 2). The longest mutant run alone 6.2 s; the longest step 11.6 min. Property, because the sketch solver changed: 5 passed in 236.63s, the deep profile. Random order did not run (no shared fixture changed); the importer fuzz did not run (no importer changed).
- **Review.** Round 1 on `af1f1dc..8d220de`: FINDINGS, 1 blocker (a circle's or an ellipse's refusal said it had no end and offered nothing, though the solver takes a Tangent where an end of one curve is put on the other), 2 majors (Delete Coincident's hold guessed from point joints; Fix on several items untested), 11 notes; all fixed test first in `704320b` (S201). Round 2 on the blocker's fix, `8d220de..27d1f98` (decision 323): FINDINGS, no blocker, 1 major (a hold at another touching pair of the same curves was named), 7 notes; fixed test first in `04c0ce9` (S202). Item's rounds: two.
- **Hands-on.** No script steps: E27 changes the core's words and its working copy, not a tool, and its SPEC section names no hands-on step; the sentences on the status bar are held by the window tests.

## Decisions recorded

- Decisions 402 to 405 verbatim (`af1f1dc`), with their edits: backlog row P95 placed at Phase 3 chunk 1, row P96 added.

## Session-settled entries

- S200 (E27: the fault measured, every path, the sentences before and after), S201 (the review's round 1), S202 (the review's round 2).

## Minors decided

- Round 1's 11 notes (S201): n1 (the guard compares the design by value), n2 (a fault keeps the sketch's words), n3 (the narrower words), n4 (the fix executed as its command), n6 (the closed-arc test's baseline after the tool's prompt) and n10 (backlog row P97) taken; n5 (closed against collapsed by the sweep), n7 (the report's and the drop's forms read as text), n8 (a commit message's line numbers), n9 (`_shared_point`'s order, older than E27) and n11 ('neither has an end' is JJ CAD's limit, in P97) answered.
- Round 2's 7 notes (S202): n1 and n2 (one test per case, each seen failing), n4 (backlog row P98) and n5 (the circle's exact distance) taken; n3 (a Curvature's words broader than the solver, add-on only), n6 (a circle and an elliptical arc, add-on only) and n7 (an axis among a Tangent's refs, unreachable) answered.

## Method changes

- None.

## Goldens

- None made, moved or promoted. `p2c6b` step 18's four views and step 29's two are still moved and not promoted (a whole run of p2c6b, at the next `--all`).

## Open points

- For Dwayne: the canvas-grab stop rule's hover fault has its cause and fix (S182, `c266189`): yours to close.
- For the planner chat: backlog rows P97 (the Tangent tool takes no spline, ellipse or elliptical arc, where Fusion's takes any curve) and P98 (the Coincident tool puts no point on an ellipse, an elliptical arc or a spline) are not placed.
- For the planner chat: the solver reads a curve's end put on the other before a joint as a Tangent's point (`_shared_point`, older than E27, beside P94); for a Curvature the never-met refusal's words are broader than the solver (add-on only).
- For E14's builder: decision 400's drag measurement is part of the item (PP36's planner file).
- For Dwayne: the scheduled task `jjcad-nightly` is still switched on; `.gate/sessions` and `pin/pillow-12.3.0` are yours.

## Hand-off

- STATUS.md's hand-off table and Next step; `docs/progress/handoff.md`; the next prompt by `python tools/make_prompt.py` on the pushed, green HEAD `1f726ee` (run 1096): route B, E14, 20 claims checked, 0 FAIL.
- The closing gate and the closing commit's run are read after this report was written, in the session's reply.
