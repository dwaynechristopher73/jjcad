# Session PP5's report: Phase 2.5, the method items M-R3, M-R7 and M-R5 and decision 308's digest fix, 2026-11-15

Model: Fable 5.2 (`claude-fable-5-2`) at effort xhigh for the whole session, both read from the session at its start (`mcp__ccd_session_mgmt__get_session` on `self`: model `claude-fable-5-2`, effort `xhigh`; decisions 313 and 314, E3b being tier 1). Branch `phase-2-5`. Three items passed, each a method item (M-R3, M-R7, M-R5); decision 308's method fix made; E3b, E4 and E1b not started (S40 (b)). No summary of the context: 53 percent when the hand-off was written.

Usage: session claude-fable-5-2 at xhigh: 172 requests, peak context 545919 tokens, cached re-reads 60653313 tokens, output 240907 tokens; subagents claude-haiku-5-5 at medium (2 agents): 12 requests, peak context 110823 tokens, cached re-reads 966683 tokens, output 17354 tokens; subagents claude-opus-5-5 at xhigh (3 agents): 114 requests, peak context 169280 tokens, cached re-reads 10663959 tokens, output 109939 tokens; subagents claude-haiku-5-5 at low (1 agent): 7 requests, peak context 22971 tokens, cached re-reads 85869 tokens, output 4962 tokens (python tools/usage_report.py --session PP5; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\8ec941af-333b-4dda-ac98-114f56d5c745.jsonl)

## Setup (decision 140)

| Check | Result |
|---|---|
| WHERE YOU RUN | `pwd` C:\Users\dwayn\Documents\jjcad; platform Windows-11-10.0.26300-SP0; one remote, github.com/dwaynechristopher73/jjcad; one worktree, the main checkout; `tools/stream.py where` exit 0, "main checkout ... on phase-2-5" |
| The tree | `git status -sb` clean, no stash; the Agent tool offered `reviewer`; the prompt's last line was there |
| HEAD | level with origin at `fa64650`, "P2.5: session PP4 hand-off: ..."; its parent `a9dc227`, the header's branch sha |
| HEAD's run | 853 (43715231385), attempt 1, green, 2953 passed (headless 2212 in 519.37 s, ui 741: shard 1 246 in 445.0 s, shard 2 251 in 594.93 s, shard 3 244 in 687.32 s); written into STATUS.md's row for PP4's closing commit |
| Install | `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`: "Successfully installed jjcad-0.0.1" |
| Renderer | `python -m pytest tests/ui/test_benchmark.py -s -q`: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 7.13 s |
| Gate | `python tools/gate.py quick`: 13 passed in 10.38 s; no full gate at setup (STATUS.md's row for PP4's closing commit records its full gate, and its run is green) |
| The planner chat's file | `docs/research/planner-decisions.md` numbered decisions 309 to 315: recorded word for word in the first docs commit, with the edits it lists |
| Context after setup | 12 percent (`mcp__ccd_session_mgmt__get_usage`: 123,064 tokens) |

## The commits, their gates and their runs

Each commit was pushed alone by its full sha after its local gate; every run is attempt 1 and green; no run failed.

| What | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decisions 309 to 315 recorded, their listed edits, run 853's counts | `aaaef8c` | quick: 13 passed in 11.41 s | 854 (43722565714), attempt 1, green, 2212 passed in 507.97 s, ui skipped |
| M-R3: the three subagents, the reviewer's effort, the Fable effort line | `9ef26f8` | quick: 214 passed in 110.57 s; full: 2977 passed in 1030.64 s | 855 (43723181125), attempt 1, green, 2218 passed in 508.44 s, ui skipped |
| M-R3: the review's notes; M3, S36 | `e55344a` | full: 2977 passed in 1028.19 s | 856 (43727180037), attempt 1, green, 2218 passed in 518.68 s, ui skipped |
| M-R7: the PreCompact hook; the report guard's matcher reading | `3252fa1` | full: 2987 passed in 1027.98 s | 857 (43729159757), attempt 1, green, 2228 passed in 508.74 s, ui skipped |
| M-R7: the review's notes; M4, S37 | `d80cb49` | full, twice on the one tree: 2990 passed in 1028.06 s, then 2990 passed in 1030.58 s | 858 (43732488883), attempt 1, green, 2231 passed in 459.46 s, ui skipped |
| M-R5: `tools/usage_report.py`, the report's usage line | `1eb4c4f` | full: 2997 passed in 1029.15 s | 859 (43736213158), attempt 1, green, 2238 passed in 510.39 s, ui skipped |
| M-R5: the review's major and notes; M5, S39 | `0f42913` | full: 2998 passed in 1029.39 s | 860 (43739155570), attempt 1, green, 2239 passed in 276.99 s, ui skipped |
| Decision 308's method fix (the digest's sources, the tag read); M6 | `a0d71f3` | quick: 162 passed in 85.71 s | 861 (43739500025), attempt 1, green, 2242 passed in 493.40 s, ui skipped |
| The closing commit | made after this report | full on its tree before this report's copy and one word put right in STATUS.md (three reviewer rounds, where it said four): 3001 passed in 1030.13 s (record `c814405ebaf9`), no trace, the pointer where it was, (-801, 684) before and after; quick on the closing tree | read after the push, in the session's reply |

No local gate failed a test. Three full gates printed a moved pointer: the two on the tree of `d80cb49` ("(-463, 361) before and (-198, 688) after", then "(-198, 688) before and (-1732, -166) after") and the one before `1eb4c4f` ("(-1732, -166) before and (-801, 684) after"). Each place is on the second monitor (-1920, -222 to 0, 858), where no test puts the pointer; the pointer rested on a Chrome window holding the planner chat; two of the three gates had waited 7.2 and 1.6 minutes for input to stop; and Windows' last input before the second gate's end fell in its final half-minute, when only headless unit tests run. So a person was at the PC, and by the planner chat's line for this session (a moved pointer with nobody at the PC is a finding) it is none (S38, S39 (f)). The gate on the tree of `d80cb49` was run a second time for a clean line and moved again; the items were then passed as session PP4 passed E3a. The four other item gates printed the pointer where it was, the last of them (before `0f42913`: "(-801, 684) before and (-801, 684) after") on the code of all three items. Where a full gate ran on the tree before its commit, it served the commit as well: no separate quick gate was run for `e55344a`, `3252fa1`, `d80cb49`, `1eb4c4f` and `0f42913`.

## The three items and the digest fix

| Item | What it leaves | Tests seen failing first | Review |
|---|---|---|---|
| M-R3 | `.claude/agents/reader.md` (Haiku 5.5 at low), `view-reader.md` (Opus 5.5 at medium), `researcher.md` (Opus 5.5 at high); the reviewer at xhigh; `.claude/settings.json` pins Fable 5.2 at high; CLAUDE.md's Subagents rule says which work goes to which | 7 on the tree before the change (three files missing, the reviewer's effort, the folder, the rule, the settings line); then 1 on the draft's unquoted colon and 4 plants (a `Bash` among a subagent's tools, a tools line removed, the reviewer's hook script renamed, the rule's effort changed) | one round: PASS, no blocker, no major, 9 notes: 6 taken, 3 answered (S36) |
| M-R7 | `tools/hooks/no_compact.py`, a `PreCompact` hook in `.claude/settings.json` with no matcher and `onFailure` block: exit 2 and one line for every compaction and every input; CLAUDE.md's hand-off rule names it; `verify_report.py`'s guard reads a matcher put on a hook that ran for every case, and a hook given `async` or `asyncRewake`, as weakened | 9 with no hook file; then stubs: the exit, the `except` branch, a planted matcher, `onFailure` dropped; the guard's two readings each on the guard reporting nothing; a deeply nested input (exit 1 before the fix) | one round: PASS, no blocker, no major, 8 notes: 4 taken, 4 answered (S37) |
| M-R5 | `tools/usage_report.py`: `--session <name>` prints one line (requests, peak context, cached re-reads, output by model and effort, subagents apart, the command and the transcript as its source), else a table; a CSV only inside the repository's `.gate/`; `verify_report.py`'s command line wants the line among a report's first twelve lines; CLAUDE.md's hand-off rule asks for it | all with no tool; then 6 stubs (a subagent's requests as the session's, one effort, a message's lines as two requests, the folder check, the two report rows); for the review: the lookup's three cases on the tool as first committed, and 3 more stubs | one round: FINDINGS, no blocker, 1 major (a name could take another session's transcript), fixed test first in `0f42913`; 8 notes: 5 taken, 3 answered (S39) |
| The digest fix | `tools/upstream_watch.toml`: OCCT's and OCP's issues as the first lessons sources, solidcore's two known-failing lists under `crates/`; `tools/upstream_digest.py`: `title_words`, `with_label`, the tag read by the recorded tag's kind; the page's line naming decision 308 | 3 on today's tool and list; then 2 stubs (a beta named as newer; "Filleting" read as fillet) | none: decision 308's method fix is a commit of its own and no build item |

Sources read through research subagents on 2026-11-15, the quotes as the page reader returned them: Claude Code's sub-agents, settings, settings-reference, model-config and hooks pages (code.claude.com/docs/en). Read on GitHub through `gh api` the same day: the labels of Open-Cascade-SAS/OCCT and CadQuery/OCP, solidcore's tree and tags, ezdxf's tags; and the digest's new searches, live: OCCT's "1. Modeling" with "2. Bug" gives 14 issues updated since 2026-06-01, none in the last 8 days. No Autodesk page was opened: no item of this session is a product item, and E3b, for which the planner chat names Fusion's pages, was not started.

## The hands-on scripts and the goldens

No hands-on script was run and no golden was promoted or changed: no change of this session touches the app or anything a script drives. `handson_check.py --all` was not run (it was not run after E3a either; the next item that touches what every script runs through runs it).

## The S-entries (`docs/status/phase-2-5-decisions.md`)

| Entry | What it settles |
|---|---|
| S35 | the first docs commit: how each listed edit of decisions 309 to 315 was made; the session's level as read; the order taken |
| S36 | M-R3: what the SPEC leaves open, the review and its nine notes |
| S37 | M-R7: the hook's exit on every path, `onFailure`, the guard's two readings, what is not documented (the idle summary) and not proved live; the review's eight notes; corrects the message of `3252fa1` |
| S38 | M-R7's pass on two full gates whose pointer line read a move, with the readings that show a person at the PC |
| S39 | M-R5: the price table left out, the line's form, the report's row, the major and its fix, the review's eight notes, the tool's first real run |
| S40 | the hand-off: the digest fix's choices, why E3b was not started, the session's count, the pointer lines, a subagent added in the session being live in it |

## Method changes

| Entry | Change | Commit |
|---|---|---|
| M3 | three committed read-only subagents with their own models and efforts, the reviewer at xhigh, Fable 5.2 pinned at high in the settings (item M-R3) | `9ef26f8` |
| M4 | a committed `PreCompact` hook refuses every compaction; the report guard reads a narrowed or backgrounded hook (item M-R7) | `3252fa1` |
| M5 | a session's usage line, read from this PC's transcripts, in every report's first lines, checked by `verify_report.py` (item M-R5) | `1eb4c4f` |
| M6 | the weekly digest reads OCCT's and OCP's issues first, by words in a title and one label; solidcore's lists where they are; a tag read by the recorded tag's kind (decision 308) | `a0d71f3` |

Not committed: a scratch plant runner (a JSON list of one-text edits, the test each must fail and the words expected, each file put back from its bytes in `finally`) served the fail-first runs; its logs are under `.gate/`.

## Minors and notes

One line each; "taken" is in the item's own second commit, "answered" is in the S-entry named.

| Item | Note | Decided |
|---|---|---|
| M-R3 | `reader`'s description held an unquoted colon and space | taken: reworded, a test line holds it |
| M-R3 | the test's read-only line and no-tools-line check were never seen red | taken: each seen red on a plant |
| M-R3 | the reviewer's guard was looked for in the whole file | taken: in the frontmatter only |
| M-R3 | the aliases `haiku` and `opus` move to a newer model by themselves | answered (S36); the usage line shows claude-haiku-5-5 and claude-opus-5-5 |
| M-R3 | CLAUDE.md's models and efforts were tied to no file | taken: the test compares them |
| M-R3 | `view-reader`'s verdict words are not `golden.py`'s | taken: the mapping is in the agent file |
| M-R3 | `build-task.md` still said a Fable session keeps its default effort | taken |
| M-R3 | `reader`'s KB look-up paragraph beside CLAUDE.md's rule | answered (S36): it is M-R4's means |
| M-R3 | the M-entry is due before the pass | answered: M3 logged before it |
| M-R7 | only `ValueError` was caught, so some inputs ended in exit 1 | taken: every fault ends in exit 2, seen failing first |
| M-R7 | `onFailure` on `PreCompact` rests on no quote | answered (S37 (b)) from the hooks page |
| M-R7 | nothing sourced says the idle summary runs `PreCompact` | answered (S37 (d)): not documented, decision 285's switch stays its guard; for the planner chat |
| M-R7 | nothing proves the hook live | answered (S37 (e)); for Dwayne, not needed for the build |
| M-R7 | the first commit's message overstated which stub ran | taken: run again with the exit stubbed, corrected in the second commit's message and S37 (f) |
| M-R7 | `hook_changes`' docstring | taken |
| M-R7 | the guard reads nothing of a hook's `type`, `timeout` or background fields | taken for `async` and `asyncRewake`; `type` and `timeout` answered (S37): no page says either stops a hook blocking |
| M-R7 | the M-entry is due before the pass and covers the guard's change | answered: M4 |
| M-R5 | the `.gate/` check followed the working directory; a missing folder gave a traceback | taken: the repository's own, made when missing |
| M-R5 | `verify_report.py` imported `usage_report.py`, so the commit guard ran its top-level code | taken: the pattern lives in `verify_report.py` |
| M-R5 | no test held a subagent's line inside the session's own file | taken: in the fixture, seen red |
| M-R5 | the usage row fails a report written before the item | answered (S39) |
| M-R5 | a title-less session started with a typed command is not found by name | answered (S39): refused, not misread |
| M-R5 | the command line's row was tested by the source's text | taken: through `main` |
| M-R5 | `--since` and `--project` had no test | taken |
| M-R5 | the M-entry is due before the pass | answered: M5 |

## What was not done, not verified, or went otherwise than planned

- E3b, E4 and E1b, the prompt's first three items, were not started, nor E5a and E5b: the planner chat's file put M-R3, M-R7, M-R5 and the digest fix first, and the reading after them (51 percent) left no room for an item of E3a's size (S40 (b)). The next prompt holds E3b, E4 and E1b only (`make_prompt.py --max-items 3`, decision 314's tier).
- The session passed three items, each a method item; no engine item.
- The no-compaction hook is not proved live: no compaction was tried. Whether the idle summary runs `PreCompact` hooks is not documented (S37 (d)).
- The quotes from Claude Code's pages came through a page reader and were not checked word for word against the pages.
- The message of `3252fa1` says the exit stub was run on the five-input test; it was not until the second commit (S37 (f)).
- Three full gates printed a moved pointer (above); the gate on the tree of `d80cb49` was run twice.
- The three new subagents: `reader` was called once, at the hand-off, and answered (its answer ran past its own 15-line limit); `view-reader` and `researcher` were not called.
- The digest's whole run was not made locally (it needs the workflow's token for about 21 searches); its new searches were run one by one through `gh`.
- No hands-on run, no screen gate: no UI change.

## For Dwayne and the planner chat

- For Dwayne: before pasting the next prompt, `/model claude-fable-5-2` and then `/effort xhigh` (decisions 313 and 314).
- For Dwayne: a full gate needs the mouse left still; `.gate/dwayne-here` holds a gate while you work at the PC.
- For Dwayne, not needed for the build: `/compact` typed once in the folder would show the hook's line.
- For the planner chat: whether `"idleCompaction": false` belongs in the committed settings file (S37 (d)); the report guard's remaining gap (`type`, `timeout`); the digest's proposals section still lists a class from a SolidCraft issue alone (S40 (a)); M-R4 waits for two sessions' usage lines, this report's being the first; no golden was promoted, so nothing is kept for its check.
- The metrics: three items passed (the target is three), each a method item; three reviewer rounds in all (one for each item), one major.
