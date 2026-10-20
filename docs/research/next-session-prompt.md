# Next session prompt (copy-paste)

Written by session 3c at its hand-off on 2026-10-20. Session 3c stopped early at the item 12 boundary, so the next session is **3d (item 13, the command line)**; session 4 (items 14, 15, 16 and the `p2c4` checklist) follows it.

```
[From: Session 3c hand-off | Step: Phase 2 chunk 4, session 3d (item 13, the command line) | phase-2-chunk-4 @ the session 3c hand-off commit (after 63eec67), the run on it to be checked green first]

WHERE YOU RUN. This session must run on Dwayne's Windows PC in C:\Users\dwayn\Documents\jjcad. Before anything else, print the output of `pwd`, `python -c "import platform; print(platform.platform())"` and `git remote -v`. If the platform is not Windows, or you are in a cloud container or a fresh clone, STOP and say so. Do nothing else.

SETUP (show the output of each command):
1. `git status -sb` and `git stash list`. Expected: on phase-2-chunk-4, no modified or untracked files, no stash. If anything is modified, untracked or stashed, STOP and list it. Do not discard, stash or commit it.
2. `git pull --ff-only`, then `git rev-parse HEAD`; it must be the session 3c hand-off commit (the commit after 63eec67, message "P2: chunk 4 session 3c hand-off at the item 12 boundary (docs only)"). If the pull is not a fast-forward or HEAD is anything else, STOP and report.
3. `git branch --show-current`: phase-2-chunk-4.
4. Check the Actions run on the hand-off commit is green with `gh run list --branch phase-2-chunk-4 --limit 3` and read its count with `gh run view <id> --log | findstr "passed"`; record it in STATUS.md. If it is red, its fix is the first commit (its own commit naming the run, cause from `gh run view <id> --log-failed` in STATUS.md).
5. Run the full local pytest with .venv\Scripts\python.exe -m pytest. Expected: 1111 passed, zero skips. If anything fails, stop and report before writing any code.
6. Read CLAUDE.md, STATUS.md (chunk 4: the build-state table, "Session 3c hand-off", the session 2b, 3, 3b and 3c decisions, the known issues), docs/PHASE2-PLAN.md (chunk 4 "Approved build order", item 13, and departures 1 to 32; 24 withdrawn) and docs/research/fusion-sketcher-reference.md section 16.

ITEM 13: the command line. One commit (spike first if the parser or the strip's keyboard handling needs measuring; figures in STATUS.md before any limit).
- A strip in the bottom dock above the timeline, hidden by default, its visibility remembered in preferences.json (answer 6), with a View menu entry and its tick (the menu grabbed on pixels).
- API 1.9 register_command_alias (L, C, REC, A, D, and the other sketch tools' aliases); an unknown alias gives a plain message.
- Coordinates in the display unit: absolute x,y; relative @dx,dy; polar @r<angle; an expression per part (the chunk 3 evaluator).
- Enter on an empty line repeats the last command, or acts as Enter inside a running tool; Up and Down step through the history; the strip shows the running tool's prompt.
- API 1.9 SketchTool.typed_point(point): a typed coordinate places the tool's next point as a click would, with no dimension and no Fix (departures 1 to 3).
- The strip takes keys only while it has the keyboard (answer 1): typing `s` in the strip types an s and opens no search box, judged on pixels; typing on the canvas still runs the tool keys.
- Real-input test: View menu Command line, type L, Enter, 0,0, Enter, @40,0, Enter, Esc: a 40 mm line is drawn (its projected length on screen) and no dimension or Fix is written; Enter on the empty strip repeats Line; `@30<90` gives a vertical 30 mm segment. Parser unit tests for the aliases, the three coordinate forms and the errors.
- The View menu and the bottom dock change: run the WHOLE UI suite at JJCAD_TEST_SCREEN=1024x728 before the commit, as well as every new UI test.
- Anything not in the reference or in departures 1 to 32 (24 withdrawn): stop and label it as departure 33 or higher. Never build it silently.

RULES FOR THE WHOLE SESSION:
- Every commit is pushed alone, and its run must be green before the next push.
- Every new test is seen failing first (feature stubbed or reverted), and the commit message says how.
- Every new UI test also runs at JJCAD_TEST_SCREEN=1024x728 before its commit.
- A red run gets its fix in its own commit naming the run, with the cause from `gh run view <id> --log-failed` recorded in STATUS.md.
- Edit files with the Edit tool or Python, never PowerShell Get-Content/Set-Content. A stub for a fail-first check is applied and restored by a script, then `git diff --stat` is checked unchanged.

HAND-OFF: after item 13, or earlier at an item boundary if your context passes about half its limit:
1. Record the hand-off in STATUS.md, and update CLAUDE.md's "Next step" line.
2. Write the complete copy-paste prompt for session 4 (items 14, 15, 16 and the p2c4 checklist, as approved; the plan's p2c4 list, with step 10 as changed on 2026-10-20 and step 12 covering departure 32) to docs/research/next-session-prompt.md, overwriting it.
3. Commit, push, and wait for that run to be green.
4. Report: branch, final sha, `git status -sb`, local Windows pytest count, and a table of every run this session (number, commit, attempt, result, "N passed" count read from the log).
5. END THE REPORT WITH THE NEXT-SESSION PROMPT INSIDE A FENCED CODE BLOCK.
```
