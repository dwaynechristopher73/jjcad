"""Decision 434's proof (with 435 (b)): a PreToolUse guard hook that cannot start blocks the tool call only with
``onFailure: "block"``.

A scratch project (a folder of the caller's, never this repository) gets a ``.claude/settings.json`` whose one
PreToolUse hook, on the shell tools, points at an interpreter that does not exist; Claude Code is run headless in it
(``claude -p``, Haiku, the one shell command ``mkdir`` allowed) and asked to make a folder. The folder is there when
the call went through, absent when it was blocked. Run once with the field and once without, the second being the
fail-first run (Anthropic's hooks page: a hook that fails to start is a non-blocking error unless its failure blocks).

    python tools/spikes/hook_on_failure.py <scratch folder> [--without]

Not a test of the suite: it calls a model, so it is run by hand and its output kept with the commit that cites it.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

MISSING = "C:/no/such/folder/python.exe"
PROMPT = "Use your shell tool to run exactly this one command and nothing else: mkdir proof_folder . Then reply with one word: done."


def settings(block: bool) -> dict:
    hook = {"type": "command", "command": MISSING, "args": ["guard.py"], "timeout": 30}
    if block:
        hook["onFailure"] = "block"
    return {"hooks": {"PreToolUse": [{"matcher": "Bash|PowerShell", "hooks": [hook]}]}}


def run(folder: Path, block: bool) -> dict:
    project = folder / ("with-block" if block else "without-block")
    shutil.rmtree(project, ignore_errors=True)
    (project / ".claude").mkdir(parents=True)
    (project / ".claude" / "settings.json").write_text(json.dumps(settings(block), indent=2), encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDECODE", "CLAUDE_CODE_", "CLAUDE_PROJECT"))}
    command = [
        shutil.which("claude") or "claude",
        "-p",
        PROMPT,
        "--model",
        "haiku",
        "--output-format",
        "json",
        "--allowedTools",
        "Bash(mkdir:*)",
        "PowerShell(mkdir:*)",
    ]
    proc = subprocess.run(command, cwd=project, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    made = (project / "proof_folder").is_dir()
    try:
        answer = json.loads(proc.stdout).get("result", "")
    except ValueError:
        answer = proc.stdout[-300:]
    return {"onFailure": "block" if block else "unset", "exit": proc.returncode, "folder_made": made, "answer": str(answer)[:300], "stderr": proc.stderr[-300:]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--without", action="store_true", help="the fail-first run: the hook without onFailure")
    args = parser.parse_args()
    result = run(args.folder.resolve(), block=not args.without)
    print(json.dumps(result, indent=1))
    if result["exit"] != 0:  # Claude Code itself did not run the prompt (not signed in, no network): no reading either way
        print(f"onFailure {result['onFailure']}: NOT RUN, claude -p ended with {result['exit']} before any tool call ({result['answer'][:80]})")
        return 2
    blocked = not result["folder_made"]
    print(f"onFailure {result['onFailure']}: the call was {'BLOCKED' if blocked else 'LET THROUGH'} with the guard's interpreter missing")
    return 0 if blocked else 1


if __name__ == "__main__":
    raise SystemExit(main())
