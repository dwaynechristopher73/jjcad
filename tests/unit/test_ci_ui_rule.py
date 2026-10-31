"""The ui job's ``if:`` in ``.github/workflows/tests.yml`` (decision 153, the Actions cost), headless: the expression is
read from the file and evaluated for each case the rule names, so the job runs on a hand-off commit, on a red run's fix
and by hand, and is skipped on any other push; the headless job runs on every push."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
WORKFLOW = REPO / ".github" / "workflows" / "tests.yml"
_TOKEN = re.compile(r"\s*(\|\||&&|==|!=|!|\(|\)|,|'(?:[^']|'')*'|[A-Za-z_][\w.-]*)")


def job_condition(job: str) -> str | None:
    """The ``if:`` line of a job (two-space indent) without a trailing YAML comment, None when it has none."""
    lines = WORKFLOW.read_text(encoding="utf-8").splitlines()
    start = lines.index(f"  {job}:")
    for line in lines[start + 1 :]:
        if line.startswith("  ") and not line.startswith("   "):
            break
        if line.startswith("    if:"):
            return line.split(":", 1)[1].split(" #", 1)[0].strip()
        if line.startswith("    steps:"):
            break
    return None


def evaluate(expression: str, context: dict[str, object]) -> object:
    """GitHub's expression syntax for the parts the rule uses: ``||``, ``&&``, ``==``, ``!=``, ``!``, brackets, string
    literals, context paths and ``contains`` (which, like ``==`` on strings, ignores case; null reads as '')."""
    tokens, pos = [], 0
    while pos < len(expression):
        match = _TOKEN.match(expression, pos)
        if not match:
            raise ValueError(f"cannot read the expression at: {expression[pos:]}")
        tokens.append(match.group(1))
        pos = match.end()
    stream = iter(tokens + [None])
    current = [next(stream)]

    def take(expected=None):
        token = current[0]
        if expected is not None and token != expected:
            raise ValueError(f"expected {expected}, found {token}")
        current[0] = next(stream)
        return token

    def text(value) -> str:
        return "" if value is None else str(value)

    def primary():
        token = take()
        if token == "(":
            value = either()
            take(")")
            return value
        if token == "!":
            return not primary()
        if token.startswith("'"):
            return token[1:-1].replace("''", "'")
        if token == "contains":
            take("(")
            haystack = either()
            take(",")
            needle = either()
            take(")")
            return text(needle).lower() in text(haystack).lower()
        return context.get(token)

    def compare():
        left = primary()
        while current[0] in ("==", "!="):
            op, right = take(), primary()
            same = text(left).lower() == text(right).lower()
            left = same if op == "==" else not same
        return left

    def both():
        value = compare()
        while current[0] == "&&":
            take()
            right = compare()
            value = bool(value) and bool(right)
        return value

    def either():
        value = both()
        while current[0] == "||":
            take()
            right = both()
            value = bool(value) or bool(right)
        return value

    result = either()
    if current[0] is not None:
        raise ValueError(f"unread tokens from {current[0]}")
    return result


def push(message: str) -> dict[str, object]:
    return {"github.event_name": "push", "github.event.head_commit.message": message}


@pytest.mark.parametrize(
    "context, runs",
    [
        (push("P2: chunk 6 harness session C6 hand-off: B10 and B11 built\n\nThe body.\n"), True),
        (push("P2: chunk 5 session 8f Hand-Off: decisions 85, 88 and 89 built"), True),
        (push("P2: fix run 346: mesh alone only the sketch shapes with a curved edge"), True),
        (push("P2: chunk 6 harness session C3: fix for run 411 (41095403219), the redisplay timing test keeps the better of two passes"), True),
        ({"github.event_name": "workflow_dispatch", "github.event.head_commit.message": None}, True),
        (push("P2: chunk 6 B10: the property test of the sketch editor"), False),
        (push("P2: chunk 6 session C6 step 0: the hands-on goldens promoted (decision 150)"), False),
        (push("P2: chunk 6 session C5: the startup failures on d29e182 recorded (run 423 and its push run; docs only)"), False),
    ],
    ids=[
        "a hand-off",
        "Hand-Off in capitals",
        "fix run N",
        "fix for run N",
        "workflow_dispatch",
        "a feature commit",
        "a step 0 commit",
        "a docs commit naming a run",
    ],
)
def test_the_ui_job_runs_only_where_decision_153_says(context, runs):
    condition = job_condition("ui")
    assert condition, "the ui job has no if: (decision 153)"
    assert bool(evaluate(condition, context)) is runs, condition


def test_the_headless_job_runs_on_every_push():
    assert job_condition("headless") is None
