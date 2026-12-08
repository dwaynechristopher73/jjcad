"""The ui job's ``if:`` in ``.github/workflows/tests.yml`` (decision 153, the Actions cost), headless: the expression is
read from the file and evaluated for each case the rule names, so the job runs on a hand-off commit, on a red run's fix,
on the commit that carries an item's pass (decision 572, item M-R31: "item pass <ID>" in its subject) and by hand, and is
skipped on any other push; the headless job runs on every push. Since Phase 2.5 item M-Q
(decisions 288 and 289) the ui job is a matrix of three shards and a gate job that needs them all."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
WORKFLOW = REPO / ".github" / "workflows" / "tests.yml"
_TOKEN = re.compile(r"\s*(\|\||&&|==|!=|!|\(|\)|,|'(?:[^']|'')*'|[A-Za-z_][\w.-]*)")
SHARDS = 3


def job_lines(job: str) -> list[str]:
    """A job's own lines (its two-space heading to the next job's), comment lines left out."""
    lines = WORKFLOW.read_text(encoding="utf-8").splitlines()
    assert f"  {job}:" in lines, f"the workflow has no {job} job"
    start = lines.index(f"  {job}:")
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("  ") and not lines[i].startswith("   ") and lines[i].strip()), len(lines))
    return [line for line in lines[start:end] if not line.strip().startswith("#")]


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
        if token == "always":
            take("(")
            take(")")
            return True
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
        (push("P2.5: M-R31: item-check round 1's rows; item pass M-R31\n\nThe body.\n"), True),
        (push("P2.5: M-R31: the guard's tests; the item passes once its gate does"), False),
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
        "an item's pass commit (decision 572)",
        "an item named with no pass words",
    ],
)
def test_the_ui_job_runs_only_where_decision_153_says(context, runs):
    condition = job_condition("ui")
    assert condition, "the ui job has no if: (decision 153)"
    assert bool(evaluate(condition, context)) is runs, condition


def test_the_headless_job_runs_on_every_push():
    assert job_condition("headless") is None


CASES = [
    push("P2: chunk 6 harness session C6 hand-off: B10 and B11 built\n\nThe body.\n"),
    push("P2: fix run 346: mesh alone only the sketch shapes with a curved edge"),
    {"github.event_name": "workflow_dispatch", "github.event.head_commit.message": None},
    push("P2: chunk 6 B10: the property test of the sketch editor"),
    push("P2.5: M-R31: item-check round 1's rows; item pass M-R31"),
]


def test_the_ui_job_is_three_shards_that_never_cancel_each_other():
    """Item M-Q: a matrix of three with ``fail-fast: false``, each leg running its own group of the same split."""
    lines = [line.strip() for line in job_lines("ui")]
    assert "strategy:" in lines and "fail-fast: false" in lines, "the ui job is not a matrix with fail-fast off"
    assert f"shard: [{', '.join(str(n) for n in range(1, SHARDS + 1))}]" in lines, "the ui job's matrix is not shards 1 to 3"
    runs = [line for line in lines if line.startswith("python -m pytest tests/ui")]
    assert len(runs) == 1, runs
    for flag in (f"--splits {SHARDS}", "--group ${{ matrix.shard }}", "--splitting-algorithm least_duration", "--durations-path tests/ui/.test_durations"):
        assert flag in runs[0], f"the shards' pytest line lacks {flag}: {runs[0]}"
    assert any('$store = @("--store-durations", "--clean-durations")' in line for line in lines), "a recording run must write each shard's own tests alone, or a re-recording can never lower a time"
    names = [line.split(":", 1)[1].strip() for line in lines if line.startswith("name: ") and "windows" in line]
    assert names and all(name.endswith("-${{ matrix.shard }}") for name in names), f"an artifact is not named per shard: {names}"


def test_every_hosted_pytest_run_prints_its_20_slowest_durations():
    """Item M-R8 (decision 326): the headless job and each ui shard print pytest's report of the 20 slowest phases in
    their logs, as the local gate does, so a hosted run's time is read test by test (``tools/gate_durations.py --log``)."""
    for job in ("headless", "ui"):
        runs = [line.strip() for line in job_lines(job) if line.strip().startswith("python -m pytest")]
        assert runs and all("--durations=20" in run for run in runs), f"the {job} job's pytest line does not print its 20 slowest: {runs}"


def test_the_gate_job_needs_every_shard_and_runs_where_the_ui_job_does():
    """GitHub counts a skipped job as passing, so ``ui-gate`` reads the shards' joint result and fails on anything
    but success; it runs (behind ``always()``, so after a failed shard too) exactly where the ui job runs."""
    lines = [line.strip() for line in job_lines("ui-gate")]
    assert "needs: ui" in lines
    gate, ui = job_condition("ui-gate"), job_condition("ui")
    assert gate and gate.startswith("always() && ("), gate
    for context in CASES:
        assert bool(evaluate(gate, context)) is bool(evaluate(ui, context)), (gate, context)
    body = "\n".join(lines)
    assert "${{ needs.ui.result }}" in body and '-ne "success"' in body and "exit 1" in body, "the gate does not fail on a result other than success"
