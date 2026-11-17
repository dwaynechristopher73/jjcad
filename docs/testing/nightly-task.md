Superseded 2026-11-16 (decision 333): the steps run by event; no scheduled task

# The nightly task

The Claude Desktop scheduled task that runs `tools/nightly.py` (chunk 6 item B10). It lives outside the repository, in `C:\Users\dwayn\.claude\scheduled-tasks\jjcad-nightly\SKILL.md`; this page is its copy, so it can be reviewed and made again (from a Claude Code session: the scheduled-tasks tool's `create_scheduled_task`, or the app's Scheduled section). The app runs it while it is open; a run missed while it was closed runs at its next launch. Its first run may stop to ask for approval of the PowerShell command: run it once from its page in the app ("Run now") to approve it.

- Task id: `jjcad-nightly`; title: JJ CAD nightly runs.
- Schedule: `30 2 * * *` (02:30 local, every day; the app adds a few minutes).
- Prompt, verbatim:

```
JJ CAD nightly runs (chunk 6 item B10, docs/specs/phase-2-chunk-6.md). This task only runs one script and reports what it printed.

1. In PowerShell, in the folder C:\Users\dwayn\Documents\jjcad, run exactly this command and wait for it to finish (it takes about 20 to 40 minutes: run it in the background and wait for its completion notice rather than with a short timeout):

   .venv\Scripts\python.exe tools/nightly.py

2. Do not edit, create, delete, stash, commit or push anything, do not run git commands that change the repository, and do not run any other command that changes files. The script itself writes only git-ignored files: under .gate\nightly, Hypothesis's .hypothesis folder and the timing figures in test-output.

3. When it ends, report its printed lines exactly as printed: the "nightly ... started" line, one line per step (property, random, mutation, fuzz), the night's summary line and the "written to" line, and its exit code (0 means no defect was found; 1 means a step failed: its question is in .gate\nightly\nights.jsonl and tools/items.py adds it to docs/decisions/queue.md at its next event). If a step failed, also quote the failing lines from .gate\nightly\<night>-<step>.txt (the lines starting with "E " and the "state" lines of the failing example), at most 15 lines.

4. If the command cannot start (the folder, .venv or tools\nightly.py missing), report the message it printed and stop. Never retry with different arguments.
```
