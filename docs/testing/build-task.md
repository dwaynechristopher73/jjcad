# The build task

The Claude Desktop scheduled task that starts a JJ CAD build session by itself (decisions 215 and 266). It lives outside the repository, in `C:\Users\dwayn\.claude\scheduled-tasks\jjcad-build\SKILL.md`; this page is its copy, as `docs/testing/nightly-task.md` is the nightly's, so it can be reviewed and made again. It is not switched on yet: Dwayne sets it up from the planner chat's steps once item M-K (`tools/session_start.py`, the start check) has passed, and watches its first run.

- Task id: `jjcad-build`; local, on `C:\Users\dwayn\Documents\jjcad`, Worktree off, Accept edits.
- Schedule: hourly. A local task runs only while the desktop app is open and the computer awake; a tick is skipped while the previous run is still in progress (Claude Code's page "Schedule recurring tasks in Claude Code Desktop", code.claude.com/docs/en/desktop-scheduled-tasks, read by the planner chat on 2026-11-10).
- Model: Opus 5.5 at xhigh (decision 143); the effort is set without a typed step, by the means Claude Code's model page documents, settled and written here when M-K is built; each run's report names its model and effort. Fable (decision 264) stays for sessions Dwayne starts by hand, since its consent prompt would stall an unattended run.
- A run stalled on a permission prompt is answered in that run's session; after creating the task, "Run now" once, watch for permission prompts and choose "always allow" for each.
- A session Dwayne starts by pasting a prompt is not held by the start check: the prompt's own SETUP stands.
- Prompt, verbatim:

```
JJ CAD build session (decisions 215 and 266). One fixed instruction.

1. In PowerShell, in the folder C:\Users\dwayn\Documents\jjcad, run exactly this command:

   .venv\Scripts\python.exe tools/session_start.py

2. If it prints STOP (exit code 1): print its sentence exactly as printed and end. Change nothing, run nothing else, and never retry with different arguments.

3. If it prints GO (exit code 0): carry out docs/research/next-session-prompt.md, from its first line to its last, as the session's prompt.
```
