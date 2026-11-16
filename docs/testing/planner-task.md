# The planner check task

The Claude Desktop scheduled task that checks a finished build session's hand-off as the planner chat does (Phase 2.5 item M-R6; decisions 267, 271, 295 and 311). It lives outside the repository, in `C:\Users\dwayn\.claude\scheduled-tasks\jjcad-planner-check\SKILL.md`; this page is its copy, as `docs/testing/build-task.md` is the build task's, so it can be reviewed and made again. It is not switched on: Dwayne sets it up and watches its first runs before it is left alone (decision 311; decisions 266 and 269 for the build task).

- Task id: `jjcad-planner-check`; local, on `C:\Users\dwayn\Documents\jjcad`, Worktree off, Accept edits; the model picked in the task form's toolbar: Opus 5.5. The SPEC asks for effort high; the project's settings file pins Opus 5.5 at xhigh (`modelSettings`, decision 143), which a scheduled run takes unless a level is picked on the form, so the first watched run reads its own level and Dwayne decides whether high is worth a separate setting (S50).
- Schedule: hourly, like the build tasks. A tick with no new hand-off prints one line and ends (`status` says NONE or WAIT).
- What it checks (decision 267's list, `python tools/planner_check.py verify`): the session's report committed at `docs/progress/reports/session-<name>-report.md`; `tools/verify_report.py` passing it on the branch; every run of `tests.yml` on the commits since the last checked hand-off (`.gate/planner-ok`) green at attempt 1; the hand-off's run counted in every job (`tools/run_count.py`). What it reads for itself: the S- and M-entries the chunk's decisions file gained, the kept hands-on goldens (`golden.py kept --handson`, each read at full size against its golden and its recorded reading), the hand-off note's open points and the queue's open rows.
- What it answers (decision 311): a question an open point, an S-entry, the report or the queue puts to Dwayne or the planner chat is answered by decision 295's rule (the option best for the project that works as intended, equal to Fusion or known to be better, never one that gains one thing by compromising another), recorded as a numbered decision in the planner's file, `docs/research/planner-decisions.md`, with its reason and the option not taken (`planner_check.py answer`), so the next session's first docs commit records it; and listed for Dwayne in `.gate/planner-answers.md` as an unread A line. What decision 295 keeps for Dwayne (a real trade-off, money, scope, a risk to his files, his machines and purchases, and a promoted view the check finds doubtful) is listed as an unread K line with no decision (`planner_check.py keep`).
- `.gate/planner-ok` (the one-ahead cap of the build task's tenth stop) is written only when every row passes and no K line is unread (`planner_check.py ok`). The build stops three sessions past an A line Dwayne has not marked read, and at once on an unread K line (`tools/session_start.py`'s thirteenth stop). Dwayne marks lines read in the file (`[ ]` to `[x]`) or with `python tools/planner_check.py read A1` (`--all` for every line); `list` shows them.
- What it never does: commit, push, edit a tracked file, clear a kept golden (decision 257 keeps that for the planner chat with Dwayne), or answer what decision 295 keeps for Dwayne. Decision 101's stop list still stops the build session itself, and the planner chat still checks at every message from Dwayne (decision 271).
- The planner chat, when it writes a new planner's file, carries over the decisions the task numbered in the old one, or the next session never records them.
- Its session leaves a mark in `.gate/sessions/` at its start, as every session in the folder does (item M-L); the instruction releases it before the end on every path, or the build task's eleventh stop would read the check as a session at work.
- Prompt, verbatim:

```
JJ CAD planner check (decisions 267, 295 and 311). One fixed instruction.

1. In PowerShell, in the folder C:\Users\dwayn\Documents\jjcad, run exactly this command:

   .venv\Scripts\python.exe tools/planner_check.py status

2. If it prints NONE or WAIT: print its line, run .venv\Scripts\python.exe tools/session_mark.py release in that folder, and end. Run nothing else.

3. If it prints NEW: run .venv\Scripts\python.exe tools/planner_check.py verify and read what it prints: each row's PASS or FAIL; each S- and M-entry listed (does it give its reason and its source?); each kept view, read at full size against its golden and its recorded reading (the view-reader subagent may read them, a view it calls UNSURE read by you); each open point and each queue row.

4. For each question that an open point, an S-entry, the report or a queue row puts to Dwayne or the planner chat:
   - if it is a real trade-off, money, scope, a risk to Dwayne's files, his machines or purchases, or a kept view that reads doubtful, run .venv\Scripts\python.exe tools/planner_check.py keep --question "<the question>" --why <trade-off, money, scope, files, machines or view>;
   - otherwise answer it by decision 295's rule (the option best for the project that works as intended, equal to Fusion or known to be better, never one that gains one thing by compromising another) and run .venv\Scripts\python.exe tools/planner_check.py answer --question "<the question>" --answer "<the answer>" --reason "<its reason and evidence>" --not-taken "<the option not taken>".

5. If every row read PASS and nothing was kept for Dwayne: run .venv\Scripts\python.exe tools/planner_check.py ok. Otherwise do not.

6. Run .venv\Scripts\python.exe tools/session_mark.py release in that folder. Then print a few lines: the hand-off checked, each row's verdict, each A and K line with what it printed, and whether .gate/planner-ok was written. Change nothing else: no commit, no push, no edit of a tracked file, no golden cleared.
```

Set-up, for the planner chat's steps to Dwayne (once M-R6 has passed): (1) in the app's Scheduled section, a new local task named `jjcad-planner-check` on the folder above, Worktree off, hourly, the prompt above pasted whole, and in the instructions box's toolbar Accept edits and Opus 5.5; (2) "Run now" once on a hand-off the planner chat has already checked, with Dwayne watching: each permission prompt answered "always allow", the run's lines read against the planner chat's own check of that hand-off; (3) the first runs after a new hand-off watched before the task is left alone (decision 311).
