"""The workflows' rules (item M-R31, decision 566 (c), rule 9): every file in ``.github/workflows`` read by
``tools/workflow_rules.py`` holds them, and a made workflow breaking any one of them is caught."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))

import workflow_rules  # noqa: E402

GOOD = """name: made
on:
  push:
  workflow_dispatch:
    inputs:
      flag:
        type: boolean
  schedule:
    - cron: "17 6 * * 1"  # a comment that names write-all and pull_request_target is no rule

permissions:
  contents: read

jobs:
  build:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v7
      - name: Upload
        if: always()
        uses: actions/upload-artifact@v7
        with:
          name: out
          path: out/
          retention-days: 14
      - name: Read with the token
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: python tools/x.py
"""


def test_every_workflow_holds_rule_9():
    files = workflow_rules.workflow_files()
    assert [p.name for p in files] == sorted(p.name for p in (REPO / ".github" / "workflows").iterdir() if p.suffix in (".yml", ".yaml")), (
        "a workflow file left unread"
    )
    assert files, "no workflow read"
    found = {path.name: workflow_rules.problems(path.read_text(encoding="utf-8"), path.name) for path in files}
    assert not any(found.values()), found


def test_a_made_workflow_that_keeps_the_rules_passes():
    assert workflow_rules.problems(GOOD, "made.yml") == []


BAD = [
    ("pull_request_target", GOOD.replace("  workflow_dispatch:\n", "  pull_request_target:\n  workflow_dispatch:\n", 1), "the trigger pull_request_target"),
    ("workflow_run", GOOD.replace("  push:\n", "  workflow_run:\n    workflows: [tests]\n", 1), "the trigger workflow_run"),
    ("issue_comment", GOOD.replace("  push:\n", "  issue_comment:\n", 1), "the trigger issue_comment"),
    ("an inline trigger list", GOOD.replace("on:\n  push:\n", "on: [push, pull_request_target]\n", 1), "the trigger pull_request_target"),
    ("no top-level permissions", GOOD.replace("permissions:\n  contents: read\n", "", 1), "no top-level permissions:"),
    ("write-all", GOOD.replace("permissions:\n  contents: read\n", "permissions: write-all\n", 1), "write-all"),
    ("a write scope no decision names", GOOD.replace("  contents: read\n", "  contents: read\n  pull-requests: write\n", 1), "pull-requests: write"),
    ("contents: write", GOOD.replace("  contents: read\n", "  contents: write\n", 1), "do not map contents: read"),
    (
        "a job's own write scope",
        GOOD.replace("    runs-on: windows-latest\n", "    runs-on: windows-latest\n    permissions:\n      contents: read\n      actions: write\n", 1),
        "the job build's permissions: grant actions: write",
    ),
    ("a self-hosted runner", GOOD.replace("runs-on: windows-latest", "runs-on: [self-hosted, windows]", 1), "self-hosted"),
    ("a larger runner", GOOD.replace("runs-on: windows-latest", "runs-on: windows-latest-8-cores", 1), "runs-on: windows-latest-8-cores"),
    (
        "a third-party action",
        GOOD.replace("      - uses: actions/checkout@v7\n", "      - uses: some-org/setup-thing@v1\n", 1),
        "uses: some-org/setup-thing@v1",
    ),
    ("another secret", GOOD.replace("secrets.GITHUB_TOKEN", "secrets.DEPLOY_KEY", 1), "the secret DEPLOY_KEY"),
    ("an upload with no retention-days", GOOD.replace("          retention-days: 14\n", "", 1), "no retention-days"),
    # item-check round 1 (the reviewer's row 4, Mr. Hamilton's row 8): forms the first reader did not read
    (
        "a block-sequence trigger list",
        GOOD.replace("on:\n  push:\n", "on:\n  - push\n  - pull_request_target\n", 1).replace(
            '  workflow_dispatch:\n    inputs:\n      flag:\n        type: boolean\n  schedule:\n    - cron: "17 6 * * 1"  # a comment that names write-all and pull_request_target is no rule\n',
            "",
            1,
        ),
        "the trigger pull_request_target",
    ),
    (
        "a third-party action after a spaced dash",
        GOOD.replace("      - uses: actions/checkout@v7\n", "      -   uses: some-org/setup-thing@v1\n", 1),
        "uses: some-org/setup-thing@v1",
    ),
    ("a quoted uses key", GOOD.replace("      - uses: actions/checkout@v7\n", '      - "uses": some-org/setup-thing@v1\n', 1), "uses: some-org/setup-thing@v1"),
    ("a secret read by index", GOOD.replace("secrets.GITHUB_TOKEN", "secrets['DEPLOY_KEY']", 1), "the secret read by index or whole, not GITHUB_TOKEN"),
    ("every secret as JSON", GOOD.replace("${{ secrets.GITHUB_TOKEN }}", "${{ toJSON(secrets) }}", 1), "the secret read by index or whole, not GITHUB_TOKEN"),
    (
        "a flow-style upload with no retention-days",
        GOOD.replace(
            "      - name: Upload\n        if: always()\n        uses: actions/upload-artifact@v7\n        with:\n          name: out\n          path: out/\n          retention-days: 14\n",
            "      - {name: Upload, uses: actions/upload-artifact@v7, with: {name: out, path: out/}}\n",
            1,
        ),
        "no retention-days",
    ),
    ("a runner given as a list", GOOD.replace("runs-on: windows-latest", "runs-on: [windows-latest]", 1), "runs-on: [windows-latest]"),
    # item-check round 2 (Mr. Hamilton's row 3)
    (
        "a flow list across lines",
        GOOD.replace("on:\n  push:\n", "on: [push,\n  pull_request_target]\n", 1).replace(
            '  workflow_dispatch:\n    inputs:\n      flag:\n        type: boolean\n  schedule:\n    - cron: "17 6 * * 1"  # a comment that names write-all and pull_request_target is no rule\n',
            "",
            1,
        ),
        "an on: the reader cannot read",
    ),
    (
        "a uses value on the next line",
        GOOD.replace("      - uses: actions/checkout@v7\n", "      - uses:\n          some-org/setup-thing@v1\n", 1),
        "a uses: with its value on another line",
    ),
    (
        "the merge upload with no retention-days",
        GOOD.replace("uses: actions/upload-artifact@v7", "uses: actions/upload-artifact/merge@v7", 1).replace("          retention-days: 14\n", "", 1),
        "no retention-days",
    ),
    ("retention-days of 0", GOOD.replace("retention-days: 14", "retention-days: 0", 1), "not 1 to 90"),
]


def test_yaml_files_are_workflows_too(tmp_path):
    """Round 2 (the reviewer's note 9): GitHub runs .yaml workflows as it runs .yml ones."""
    for name in ("a.yml", "b.yaml", "c.txt"):
        (tmp_path / name).write_text("x\n", encoding="utf-8")
    assert [p.name for p in workflow_rules.workflow_files(tmp_path)] == ["a.yml", "b.yaml"]


def test_a_step_named_for_secrets_is_no_secret():
    """Round 2 (Mr. Hamilton's row 3): the word "secrets" outside an expression reads nothing."""
    text = GOOD.replace("      - name: Read with the token\n", "      - name: Check that no secrets leak\n", 1)
    assert text != GOOD and workflow_rules.problems(text, "made.yml") == []
    bad = GOOD.replace("        run: python tools/x.py\n", "        if: secrets.DEPLOY_KEY != ''\n        run: python tools/x.py\n", 1)
    assert any("the secret DEPLOY_KEY" in p for p in workflow_rules.problems(bad, "made.yml"))


@pytest.mark.parametrize(
    "folded",
    [
        "          GITHUB_TOKEN: ${{\n            secrets.DEPLOY_KEY }}\n",
        "          GITHUB_TOKEN: ${{ secrets.\n            DEPLOY_KEY }}\n",
        "          GITHUB_TOKEN: ${{ github.event_name == 'push' &&\n            secrets.DEPLOY_KEY || '' }}\n",
    ],
)
def test_a_secret_in_an_expression_folded_across_lines_is_read(folded):
    """Item-check round 3, rows 5 and 8: an expression is read from its ${{ to its }} across the lines it spans."""
    text = GOOD.replace("          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}\n", folded, 1)
    assert text != GOOD
    assert any("the secret DEPLOY_KEY" in p for p in workflow_rules.problems(text, "made.yml")), folded


def test_the_secrets_context_is_read_in_any_case():
    """Item-check round 4, row 8: GitHub reads a context's name in any case."""
    for written in ("${{ Secrets.DEPLOY_KEY }}", "${{ SECRETS.DEPLOY_KEY }}"):
        text = GOOD.replace("${{ secrets.GITHUB_TOKEN }}", written, 1)
        assert any("the secret DEPLOY_KEY" in p for p in workflow_rules.problems(text, "made.yml")), written
    assert workflow_rules.problems(GOOD.replace("secrets.GITHUB_TOKEN", "Secrets.github_token", 1), "made.yml") == []


def test_a_secret_in_an_if_folded_across_lines_is_read():
    """Item-check round 3, rows 5 and 8: an if: whose condition is folded (``>-``) or runs on is read with its lines;
    the step's next key is not part of it."""
    for condition in ("        if: >-\n          secrets.DEPLOY_KEY != ''\n", "        if: github.event_name == 'push'\n          && secrets.DEPLOY_KEY != ''\n"):
        text = GOOD.replace("        run: python tools/x.py\n", condition + "        run: python tools/x.py\n", 1)
        assert any("the secret DEPLOY_KEY" in p for p in workflow_rules.problems(text, "made.yml")), condition
    plain = GOOD.replace("        run: python tools/x.py\n", "        if: >-\n          github.event_name == 'push'\n        run: echo secrets\n", 1)
    assert workflow_rules.problems(plain, "made.yml") == []


@pytest.mark.parametrize("what, text, said", BAD, ids=[b[0] for b in BAD])
def test_a_made_workflow_breaking_a_rule_is_caught(what, text, said):
    assert text != GOOD, f"the made workflow for {what} did not change"
    found = workflow_rules.problems(text, "made.yml")
    assert any(said in problem for problem in found), (what, found)


def test_the_digest_alone_may_write_issues():
    text = GOOD.replace("  contents: read\n", "  contents: read\n  issues: write\n", 1)
    assert workflow_rules.problems(text, "upstream-digest.yml") == []
    assert any("issues: write" in p for p in workflow_rules.problems(text, "tests.yml"))
