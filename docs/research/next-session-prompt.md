# Next session prompt (copy-paste)

Written by session 4d at its hand-off on 2026-10-22. Session 4d tested the canvas-grab lead (not the cause), fixed the real-cursor fault, red runs 183, 185 and 192, Fix B roots 2 and 3, Fix C (two commits) and Fix D, and stopped at the item boundary before the `p2c4` rerun (the context had grown past half its limit). The next session is **4e**.

```
[From: Session 4d hand-off | Step: Phase 2 chunk 4, session 4e (the p2c4 rerun, the screenshot review, the checklist) | phase-2-chunk-4 @ the run 192 fix]

WHERE YOU RUN. This session must run on Dwayne's Windows PC in C:\Users\dwayn\Documents\jjcad. Before anything else, print the output of `pwd`, `python -c "import platform; print(platform.platform())"` and `git remote -v`. If the platform is not Windows, or you are in a cloud container or a fresh clone, STOP and say so. Do nothing else.

SETUP (show the output of each command):
1. `git status -sb` and `git stash list`. Expected: on phase-2-chunk-4, nothing modified or untracked, no stash. If anything is, STOP and list it. Do not discard, stash or commit it.
2. `git pull --ff-only`, then `git rev-parse HEAD`: it must be the run 192 fix ("P2: run 192 fix, ..."), right after the session 4d hand-off commit and the last commit on origin/phase-2-chunk-4. If the pull is not a fast-forward, STOP and report.
3. `git branch --show-current` must print phase-2-chunk-4.
4. Confirm the Actions run on the run 192 fix is green and read its "N passed" from the log (`gh run view <id> --log`); record it in STATUS.md (a red one: its own fix commit first, the cause from `--log-failed`).
5. Run the full local pytest WITH THE TRACE PLUGIN (Dwayne's decision, session 4d: on for every local full run until the canvas-grab fault is caught): in a new PowerShell terminal inside .venv, `$env:PYTHONPATH = "tools\spikes\canvas_grab"; $env:TRACE_DIAG_LOG = "<a scratch path>\trace.log"; .venv\Scripts\python.exe -m pytest -p trace_diag`, nothing else running, nobody touching the mouse (two tests move the real pointer). Expected: 1203 passed, no skip, no trace written. If anything fails, STOP and report it with the failure lines (and the trace and its two PNGs if one is written).
6. Read CLAUDE.md, STATUS.md (chunk 4: the session 4d decisions, the build table's session 4d rows, the session 4d runs, the session 4d hand-off), handson_out/p2c4/REPORT.md (session 4b's run), tools/handson/p2c4.py, docs/PHASE2-PLAN.md (the p2c4 steps and Confirm rows, departure 36), docs/research/fusion-parity-backlog.md, reference sections 9.3 and 5.11.

ORDER OF WORK:

1. BRING tools/handson/p2c4.py UP TO THE FIXES (its own commit, before the run): step 12 also checks that the exploded letters show no free-end rings (no sketch-blue pixel at the piece ends, as tests/ui/sketch/test_sketch_chunk4_text.py's new test judges it) and that the selection label is empty after Explode Text; add a Confirm row for departure 36 (the View menu's Sketch Palette entry; a palette closed with its X stays closed for the rest of the sketch). The script's "View > Reset layout" fallback stays, but any use of it is now a FAIL of that step, not a note. Probe additions only if a check needs one (positions only).

2. RERUN p2c4 IN FULL with tools/handson_check.py (steps 0 to 16 and the Confirm rows; steps 2, 12, 14 and 15 expected to PASS). Nobody at the mouse or keyboard while it runs. Review the report screenshot by screenshot (all of them; a subagent may open them at full size, then you go through contact sheets and open every FAIL at full size yourself), update STATUS.md with the result (PASS / FAIL / NEEDS-HUMAN counts), give Dwayne the short numbered p2c4 checklist with expected results, and STOP. A new FAIL is reported with its root cause and the Fusion behaviour it should match; not fixed unless Dwayne says so. Do not merge.

OPEN FOR DWAYNE (from session 4d; report, do not act on them unasked):
- The dwell defect found in session 4d (STATUS.md, session 4d decisions): in Center Point Arc's sweep (and Line's press-drag arc) the 400 ms dwell can re-run a stale event and send the preview back (measured: 270 degrees became 359.5 after a 600 ms pause). Fix or not is his decision.
- Departure 36 (the View menu's Sketch Palette entry; closed stays closed for the rest of the sketch): his review.
- The canvas-grab fault stays open under the stop rule, the trace plugin on for every local full run.

RULES FOR THE WHOLE SESSION:
- Every commit is pushed alone, and its run must be green before the next push. Keep working locally while a run goes.
- Every new test is seen failing first (feature stubbed or reverted by a script, then restored and `git diff --stat` checked; match CRLF line endings), and the commit message says how. Capture a stub run's output whole (`$out = ... | Out-String`) and filter it afterwards: `Select-Object -First` kills the stub runner before it restores the files (session 4d). Mark stubs `STUB` and check `git grep -n STUB -- jjcad tests` is empty after each stub run. Right-sized tests; new UI tests also at JJCAD_TEST_SCREEN=1024x728, the WHOLE UI suite there when a menu, dock or panel changes.
- A red run gets its fix in its own commit naming the run, with the cause from `gh run view <id> --log-failed` recorded in STATUS.md.
- Fusion-first; anything not in the reference or departures 1 to 36 is labelled departure 37 or higher; a Fusion behaviour found missing goes into the parity backlog; a new defect found on the way is reported to Dwayne before it is fixed.
- Edit files with the Edit tool or a Python script file; never PowerShell Get-Content/Set-Content, long quoted heredocs or quoted python -c one-liners. Commit messages through a file (`git commit -F`), checked for placeholder text.

HAND-OFF: after the checklist, or earlier at an item boundary if your context passes about half its limit: record it in STATUS.md, update CLAUDE.md's "Next step", write the next prompt to docs/research/next-session-prompt.md if you stop early, commit, push, wait for the run, and report: branch, final sha, `git status -sb`, the local pytest count, the p2c4 PASS / FAIL / NEEDS-HUMAN counts, and a table of every run of the session (number, commit, attempt, result, "N passed" from the log). If you stopped early, END THE REPORT WITH THE NEXT-SESSION PROMPT IN A FENCED CODE BLOCK.
```
