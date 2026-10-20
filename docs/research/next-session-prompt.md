# Next session prompt (copy-paste)

Written by session 3b at its hand-off on 2026-10-20. Session 3b stopped early at the item 11 boundary, so the next session is **3c (items 12 and 13)**; session 4 (items 14, 15, 16 and the `p2c4` checklist) follows it.

```
[From: Project review chat | Step: Phase 2 chunk 4, session 3c (items 12–13) | phase-2-chunk-4 @ the session 3b hand-off commit (after 5d255d7), the run on it green]

Continue Phase 2 chunk 4 on branch phase-2-chunk-4, without re-approval. Read CLAUDE.md, STATUS.md (chunk 4 sections, "Session 3b hand-off" and the session 2b, 3 and 3b decisions) and docs/PHASE2-PLAN.md (chunk 4, "Approved build order" and departures 1 to 30) before any code. Print `git branch --show-current` before the first commit. Confirm the run on the session 3b hand-off commit is green before your first push.

Review result from the Project chat: Dwayne's decision on departures 24 to 30 (labelled in session 3b, item 11) is: <accepted as labelled / changes>. Record it (dated) in the plan's departures list and STATUS.md in your first commit with item 12, no separate commit needed.

Items 12 and 13 as approved (text; command line), one commit per item, each pushed alone and green before the next push. Every new test seen failing first, with the commit message saying how. Every new UI test also runs at JJCAD_TEST_SCREEN=1024x728 before its commit; when a new toolbar button is added (Text will be), re-run the whole UI suite at that size (run 152's lesson). Any red run: fix in its own commit naming the run, cause from --log-failed recorded in STATUS.md. Any behaviour not in the reference or departures 1 to 30: stop and label it as departure 31+, never build it silently.

Item 12 (Text): two corner clicks, the Text dialog in the Command panel (String, Font from the system list, Bold, Italic, Height, Spacing, Flip H and V, alignment, Angle), letters built on OK (kernel/text.py, item 4), the frame dimensionable, the height as a model parameter, Edit Text, Explode Text to fixed lines and B-splines (departures 9 and 10); the text-entry guard on the String field (`s` types an s, no search box). Run the text tests where Arial and Times New Roman are installed (Dwayne's PC or Actions); a Linux container without them fails five text tests on c77ea47 already (STATUS.md lists them).

Item 13 (command line): the strip above the timeline, hidden by default and remembered in preferences.json, the View menu entry with its tick, API 1.9 register_command_alias, x,y / @dx,dy / @r<angle in the display unit, Enter repeats or acts as Enter in a tool, Up/Down history, the tool's prompt, API 1.9 SketchTool.typed_point, keys only while it has the keyboard, no dimension or Fix from typed coordinates (departures 1 to 3).

Hand-off after item 13 (or earlier at an item boundary if context passes about half): record it in STATUS.md, commit, push, wait for that run. Then end your report with the complete copy-paste prompt for session 4 (items 14, 15, 16 and the p2c4 checklist) INSIDE A FENCED CODE BLOCK, and write the same prompt to docs/research/next-session-prompt.md (docs only, part of the hand-off commit). Report: branch, final sha, git status, local pytest count, and a table of every run (number, commit, attempt, result, count).
```
