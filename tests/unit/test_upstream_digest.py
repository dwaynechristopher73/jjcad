"""``tools/upstream_digest.py`` and ``.github/workflows/upstream-digest.yml`` (chunk 6b item M-I; decisions 235, 236,
241 and 245), headless: the weekly digest built against a fake network (PyPI, OSV and GitHub answered from a table),
the one issue kept current, the workflow's triggers and permissions, and the watch list's groups and lessons sources."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
import tomllib
from datetime import datetime, timezone
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("upstream_digest", REPO / "tools" / "upstream_digest.py")
digest = importlib.util.module_from_spec(spec)
sys.modules["upstream_digest"] = digest
spec.loader.exec_module(digest)

NOW = datetime(2026, 11, 9, 6, 17, tzinfo=timezone.utc)
PYPROJECT = 'dependencies = [\n  "planegcs==0.9.6",\n  "Pillow==12.3.0",\n]\ndev = ["pyright[nodejs]==1.1.414", "Pillow==12.3.0"]\n'
WATCH = """
[[project]]
name = "solidcore"
group = "kernel"
github = "tangency-labs/solidcore"
tag = "solidcore-v1.0.1"

[[project]]
name = "smlibpy"
group = "kernel"
pypi = "smlibpy"
version = "0.6.2"
licence = "MIT AND Apache-2.0 AND OFL-1.1"
python = ">=3.10"

[lessons]
days = 8

[[lessons.repo]]
name = "SolidCraft"
github = "tangency-labs/solidcraft"
labels = ["area:kernel"]
title_starts = ["DRAFT"]
pr_titles_with = ["solidcore"]
paths = ["tests/KNOWN_FAILING*"]

[[lessons.repo]]
name = "usd-brep"
github = "NVIDIA-Omniverse/usd-brep"
paths = ["KNOWN_ISSUES.md"]

[lessons.ladder]
SHELL = ["B2", "P4"]
DRAFT = []
STEP = ["S1"]
"""


def pypi(version: str, files: list[str], licence: str, python: str) -> dict:
    return {"info": {"version": version, "license_expression": licence, "requires_python": python}, "releases": {version: [{"filename": f} for f in files]}}


def issue(title: str, number: int, pr: bool = False) -> dict:
    return {"title": title, "html_url": f"https://github.com/tangency-labs/solidcraft/{'pull' if pr else 'issues'}/{number}", "number": number}


class Net:
    """The network as a table of (a piece of the URL, the answer); an answer that is an exception is raised."""

    def __init__(self, extra: list | None = None) -> None:
        self.calls: list[tuple] = []
        self.table = [
            ("pypi/planegcs/0.9.6/json", pypi("0.9.6", [], "LGPL-2.1-or-later", ">=3.10")),
            ("pypi/planegcs/json", pypi("0.9.7", ["planegcs-0.9.7-cp312-cp312-win_amd64.whl"], "SSPL-1.0", ">=3.11")),
            ("pypi/Pillow/12.3.0/json", pypi("12.3.0", [], "MIT-CMU", ">=3.10")),
            ("pypi/Pillow/json", pypi("12.3.0", ["pillow-12.3.0-cp312-cp312-win_amd64.whl"], "MIT-CMU", ">=3.10")),
            ("pypi/pyright/1.1.414/json", pypi("1.1.414", [], "MIT", ">=3.7")),
            ("pypi/pyright/json", digest.FetchError("HTTP 503")),
            ("osv.dev", {"results": [{}, {"vulns": [{"id": f"GHSA-{n}"} for n in range(5)]}, {}]}),
            ("repos/tangency-labs/solidcore/releases/latest", digest.FetchError("HTTP 404")),
            ("repos/tangency-labs/solidcore/tags", [{"name": "solidcore-v1.0.1"}]),
            ("pypi/smlibpy/json", pypi("0.7.0", ["smlibpy-0.7.0-cp312-cp312-win_amd64.whl"], "GPL-3.0-only", ">=3.13")),
            ("label%3A%22area%3Akernel%22", {"items": [issue("SHELL: operation failed", 1), issue("Kernel: a Newton step moves away", 2)]}),
            ("in%3Atitle%20DRAFT", {"items": [issue("DRAFT: operation failed", 3), issue("Mid-title DRAFT is not a start", 4)]}),
            ("is%3Apr", {"items": [issue("Bump solidcore to 1.0.2", 5, pr=True), issue("solidcore", 5, pr=True)]}),
            ("contents/tests", [{"name": "KNOWN_FAILING.md", "path": "tests/KNOWN_FAILING.md"}, {"name": "conftest.py", "path": "tests/conftest.py"}]),
            ("commits?path=tests/KNOWN_FAILING.md", [{"html_url": "https://github.com/tangency-labs/solidcraft/commit/abc", "commit": {"message": "EXTRUDE: a coincident wall\n\nbody"}}]),
            ("solidcraft/releases?", [{"html_url": "https://github.com/tangency-labs/solidcraft/releases/tag/v0.31.0", "name": "v0.31.0", "published_at": "2026-11-08T10:00:00Z"},
                                      {"html_url": "https://github.com/tangency-labs/solidcraft/releases/tag/v0.29.0", "name": "v0.29.0", "published_at": "2026-10-01T10:00:00Z"}]),
            ("usd-brep/contents/", [{"name": "KNOWN_ISSUES.md", "path": "KNOWN_ISSUES.md"}]),
            ("usd-brep/commits?path=KNOWN_ISSUES.md", digest.FetchError("HTTP 403")),
            ("usd-brep/releases?", []),
        ] + (extra or [])  # fmt: skip

    def __call__(self, url: str, body: dict | None = None, method: str | None = None):
        self.calls.append((url, body, method))
        for piece, answer in self.table:
            if piece in url:
                if isinstance(answer, Exception):
                    raise answer
                return answer
        raise AssertionError(f"no answer for {url}")


@pytest.fixture
def files(tmp_path):
    (tmp_path / "pyproject.toml").write_text(PYPROJECT, encoding="utf-8")
    (tmp_path / "watch.toml").write_text(WATCH, encoding="utf-8")
    return tmp_path


def body_of(files, net=None) -> str:
    return digest.digest(net or Net(), NOW, watch=files / "watch.toml", pyproject=files / "pyproject.toml")


def row(body: str, name: str) -> str:
    return next(line for line in body.splitlines() if line.startswith(f"| {name} |"))


def test_every_exact_pin_is_read_once_with_its_extras_dropped():
    assert digest.pins(PYPROJECT) == {"planegcs": "0.9.6", "Pillow": "12.3.0", "pyright": "1.1.414"}
    real = digest.pins((REPO / "pyproject.toml").read_text(encoding="utf-8"))
    assert {"cadquery-ocp", "PySide6", "pyright", "pyautogui"} <= set(real), real


@pytest.mark.parametrize(
    "files, said",
    [
        (["x-1-cp312-cp312-win_amd64.whl"], "yes"),
        (["x-1-cp39-abi3-win_amd64.whl"], "yes (abi3)"),
        (["x-1-cp313-abi3-win_amd64.whl"], "no"),
        (["x-1-py3-none-win_amd64.whl"], "yes (any Python 3)"),
        (["x-1-py3-none-any.whl"], "yes (pure Python)"),
        (["x-1-cp312-cp312-manylinux_2_28_x86_64.whl", "x-1.tar.gz"], "no"),
    ],
)
def test_a_release_has_a_windows_wheel_for_python_3_12_or_not(files, said):
    assert digest.windows_wheel([{"filename": f} for f in files]) == said


def test_a_pin_row_says_the_new_version_its_wheel_and_a_changed_licence_or_python_in_bold(files):
    body = body_of(files)
    planegcs = row(body, "planegcs")
    assert "**0.9.7**" in planegcs and "| yes |" in planegcs, planegcs
    assert "**LGPL-2.1-or-later; SSPL-1.0**" in planegcs and "**>=3.10; >=3.11**" in planegcs, planegcs
    assert row(body, "Pillow").startswith("| Pillow | 12.3.0 | 12.3.0 | yes | MIT-CMU; MIT-CMU | >=3.10; >=3.10 | **5: GHSA-0, GHSA-1, GHSA-2 and 2 more**"), (
        row(body, "Pillow")
    )
    assert "PyPI could not be read (HTTP 503)" in row(body, "pyright"), "a source that cannot be read is said in its row, and the digest goes on"


def test_a_watched_project_without_releases_is_read_from_its_tags(files):
    assert "| kernel | solidcore | GitHub solidcore-v1.0.1 [link](https://redirect.github.com/tangency-labs/solidcore/tags) |" in body_of(files)


def test_a_watched_projects_new_version_licence_or_python_is_bold_against_what_is_recorded(files):
    """M-I's review, round 1's blocker: decision 235 checks every watched project, not only the pins, for a new version,
    a changed licence and a changed requires-python (smlibpy, spyrrow, manifold3d, lib3mf and velopack are watched,
    not pinned, and on decision 236's never-without-Dwayne list)."""
    smlibpy = next(line for line in body_of(files).splitlines() if "| smlibpy |" in line)
    assert "**PyPI 0.7.0** (recorded: 0.6.2)" in smlibpy, smlibpy
    assert "**licence GPL-3.0-only** (recorded: MIT AND Apache-2.0 AND OFL-1.1)" in smlibpy, smlibpy
    assert "**requires-python >=3.13** (recorded: >=3.10)" in smlibpy and "Windows 3.12 wheel: yes" in smlibpy, smlibpy


@pytest.mark.parametrize(
    "title, kind",
    [
        ("SHELL: operation failed", "SHELL"),
        ("OFFSET FACE: operation failed", "OFFSET"),
        ("EXTRUDE: operation failed", "EXTRUDE"),
        ("Kernel: a Newton step moves away from its root", ""),
        ("STEP import drops two faces", "STEP"),
        ("Fillet fails on a seam", "FILLET"),
        ("OCCT: fillet fails on a sphere seam", "FILLET"),  # M-I's review: an unmapped head never hides the title's class
        ("PERF: shell after fillet slow", "SHELL"),
    ],
)
def test_an_items_failure_class_is_read_from_its_title(title, kind):
    ladder = {"SHELL": ["B2"], "OFFSET": ["B2"], "STEP": ["S1"], "FILLET": ["G2"]}
    assert digest.failure_class(title, ladder) == kind


def test_the_lessons_list_each_item_once_with_its_ladder_parts_and_propose_a_part_for_an_uncovered_class(files):
    lines = body_of(files).split("## Lessons (decision 245)", 1)[1]
    assert "- SHELL: operation failed (tangency-labs/solidcraft, issue): https://redirect.github.com/tangency-labs/solidcraft/issues/1; ladder: B2, P4" in lines
    assert "Newton step" in lines and "issues/2; ladder: none" in lines, "a Newton step is no STEP file"
    assert "issues/3; ladder: none" in lines and "issues/4" not in lines, "titles must start with DRAFT"
    assert lines.count("pull/5") == 1, "one line per item"
    assert "(tangency-labs/solidcraft, commit to `tests/KNOWN_FAILING.md`): https://redirect.github.com/tangency-labs/solidcraft/commit/abc" in lines
    assert "releases/tag/v0.31.0" in lines and "v0.29.0" not in lines, "releases in the window only"
    proposals = lines.split("### Proposed new ladder parts", 1)[1].split("###", 1)[0]
    assert re.search(r"- DRAFT: 1 item\(s\), e\.g\. \S+issues/3: a proposed new ladder part", proposals), proposals
    assert re.search(r"- EXTRUDE: 1 item\(s\), e\.g\. \S+commit/abc", proposals), proposals
    assert "- NVIDIA-Omniverse/usd-brep: commits to `KNOWN_ISSUES.md` could not be read (HTTP 403)" in lines


def test_a_reset_connection_is_a_source_not_read_and_the_token_goes_to_github_alone(monkeypatch):
    """M-I's review, round 1's major: urlopen lets a reset or a cut read through unwrapped, which stopped the whole run."""
    sent = []

    def urlopen(request, timeout):
        sent.append((request.full_url, request.get_header("Authorization")))
        raise ConnectionResetError(10054, "reset by peer")

    monkeypatch.setattr(digest.urllib.request, "urlopen", urlopen)
    fetch = digest.Fetch("the-token")
    for url in (f"{digest.PYPI}/numpy/json", f"{digest.GITHUB}/repos/x/y/releases/latest", digest.OSV):
        with pytest.raises(digest.FetchError, match="ConnectionResetError"):
            fetch(url)
    assert [auth for _url, auth in sent] == [None, "Bearer the-token", None], sent


def test_a_busy_week_is_cut_to_githubs_issue_limit_and_the_cut_is_said():
    """M-I's review, round 1's major: the real dry run came to 70,514 characters, and GitHub refuses over 65,536."""
    lessons = [
        f"- FILLET: operation failed #{n} (tangency-labs/solidcraft, issue): https://github.com/tangency-labs/solidcraft/issues/{n}; ladder: G2"
        for n in range(1000)
    ]
    body = (
        "# Upstream digest\n\n## Pins\n\n"
        + "| x |\n" * 50
        + "\n## Lessons (decision 245)\n\n"
        + "\n".join(lessons)
        + "\n\n### Not read this week\n\n- one source\n"
    )
    cut = digest.fit(body)
    assert len(body) > digest.ISSUE_LIMIT >= len(cut), (len(body), len(cut))
    assert re.search(r"- \d+ more lessons line\(s\) left out to keep the issue under GitHub's 65,536 characters", cut) and cut.endswith("- one source\n"), cut[
        -400:
    ]
    net = Net([("repos/o/r/issues?state=open", []), ("repos/o/r/issues", {"html_url": "u"})])
    digest.post(body, "o/r", net)
    assert len(net.calls[-1][1]["body"]) <= digest.ISSUE_LIMIT, "the issue is written with the cut body"


def test_items_beyond_a_search_page_and_a_watched_path_with_no_file_are_said(files):
    """M-I's review, round 1's major: a search's items past its page, and a path that names no file, went unsaid."""
    net = Net(
        [
            ("is%3Apr", {"total_count": 140, "items": [issue("Bump solidcore to 1.0.2", 5, pr=True)]}),
            ("usd-brep/contents/", [{"name": "CHANGELOG.md", "path": "CHANGELOG.md"}]),
        ]
    )
    net.table = net.table[-2:] + net.table  # these two answers first
    unread = body_of(files, net).split("### Not read this week", 1)[1]
    assert "the search is:pr in:title solidcore holds 140 items and 1 are listed: [the rest](https://redirect.github.com/tangency-labs/solidcraft/issues?q=" in unread, (
        unread
    )
    assert "NVIDIA-Omniverse/usd-brep: no file at KNOWN_ISSUES.md: the watch list's path needs reading again" in unread, unread


def test_a_tag_only_projects_newest_tag_is_its_highest_version_not_its_first_name():
    net = Net([("repos/o/r/releases/latest", digest.FetchError("HTTP 404")), ("repos/o/r/tags", [{"name": "v1.0.9"}, {"name": "v1.0.10"}, {"name": "v1.0.2"}])])
    assert digest.github_latest("o/r", net)[0] == "v1.0.10"


def test_the_one_open_issue_is_edited_and_a_missing_one_opened():
    repo = "dwaynechristopher73/jjcad"
    found = Net([(f"repos/{repo}/issues?state=open", [{"title": "Upstream digest", "number": 9, "pull_request": {}}, {"title": "Upstream digest", "number": 7, "user": {"login": digest.BOT}}]),
                 (f"repos/{repo}/issues/7", {"html_url": "https://github.com/x/issues/7"})])  # fmt: skip
    assert digest.post("body", repo, found) == "https://github.com/x/issues/7"
    assert found.calls[-1] == (f"{digest.GITHUB}/repos/{repo}/issues/7", {"body": "body"}, "PATCH"), found.calls
    none = Net([(f"repos/{repo}/issues?state=open", []), (f"repos/{repo}/issues", {"html_url": "https://github.com/x/issues/8"})])
    assert digest.post("body", repo, none) == "https://github.com/x/issues/8"
    assert none.calls[-1] == (f"{digest.GITHUB}/repos/{repo}/issues", {"title": "Upstream digest", "body": "body"}, None), none.calls


def test_a_strangers_issue_of_the_same_title_is_left_untouched():
    """Item M-R31 (decision 566 (g)): the digest keeps its own issue current, matched by its number when known and by
    its author, never by its title alone; anyone may open an issue titled "Upstream digest" on a public repository."""
    bot, theirs = {"login": digest.BOT}, {"login": "someone"}
    ours = {"title": "Upstream digest", "number": 7, "user": bot, "state": "open", "html_url": "u7"}
    stranger = {"title": "Upstream digest", "number": 12, "user": theirs, "state": "open", "html_url": "u12"}
    net = Net([("repos/o/r/issues?state=open", [stranger, ours]), ("repos/o/r/issues/7", ours), ("repos/o/r/issues/12", stranger)])
    assert digest.post("body", "o/r", net) == "u7"
    assert not any("issues/12" in url for url, _body, _method in net.calls), net.calls
    alone = Net([("repos/o/r/issues?state=open", [stranger]), ("repos/o/r/issues/12", stranger), ("repos/o/r/issues", {"html_url": "u13"})])
    assert digest.post("body", "o/r", alone) == "u13" and alone.calls[-1][2] is None, alone.calls
    known = Net([("repos/o/r/issues/7", ours)])
    assert digest.post("body", "o/r", known, number=7) == "u7" and [m for _u, _b, m in known.calls] == [None, "PATCH"], known.calls
    named = Net([("repos/o/r/issues/12", stranger), ("repos/o/r/issues?state=open", []), ("repos/o/r/issues", {"html_url": "u13"})])
    assert digest.post("body", "o/r", named, number=12) == "u13", "a known number that is a stranger's issue was taken"
    # round 2 (Mr. Hamilton's note 17): a hundred newer issues on the first page never hide the digest's own
    crowd = [dict(stranger, number=100 + n, title=f"issue {n}") for n in range(100)]
    paged = Net([("&page=1", crowd), ("&page=2", [ours]), ("repos/o/r/issues/7", ours)])
    assert digest.post("body", "o/r", paged) == "u7" and paged.calls[-1][2] == "PATCH", paged.calls[-3:]


def test_upstream_links_leave_no_backlink_and_upstream_text_is_inert(files):
    """Item M-R31 (decision 573 (c), H11): every GitHub link goes through redirect.github.com, and an upstream title or
    commit subject holding an @ mention, a #reference, a link or emphasis is printed as a code span, inert."""
    net = Net(
        [
            ("label%3A%22area%3Akernel%22", {"items": [issue("SHELL: fails, as @octocat says in #12 **now**", 1)]}),
            ("commits?path=tests/KNOWN_FAILING.md", [{"html_url": "https://github.com/tangency-labs/solidcraft/commit/abc", "commit": {"message": "STEP: thanks @someone for [this](https://evil.example)\n\nbody"}}]),
        ]
    )
    net.table = net.table[-2:] + net.table
    body = body_of(files, net)
    assert "https://github.com/" not in body, "a GitHub link that leaves a backlink"
    assert "- `SHELL: fails, as @octocat says in #12 **now**` (tangency-labs/solidcraft, issue)" in body
    assert "- `STEP: thanks @someone for [this](https://evil.example)` (tangency-labs/solidcraft, commit to" in body
    assert "@" not in re.sub(r"(`+).*?\1", "", body), "an @ outside a code span"
    assert (digest.as_data("v1.4.5"), digest.as_data("a`b"), digest.as_data("`x`"), digest.as_data("V8_0_2")) == ("v1.4.5", "``a`b``", "`` `x` ``", "`V8_0_2`")


def test_the_workflow_runs_weekly_on_ubuntu_reads_and_writes_issues_only_and_never_commits():
    text = (REPO / ".github" / "workflows" / "upstream-digest.yml").read_text(encoding="utf-8")
    code = "\n".join(line.split("#", 1)[0].rstrip() for line in text.splitlines() if line.split("#", 1)[0].strip())
    on = code.split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
    assert re.findall(r"^  (\w+):", on, re.MULTILINE) == ["schedule", "workflow_dispatch"], on  # no push, so a sha's runs are the tests workflow's
    after = code.split("\npermissions:\n", 1)[1].splitlines()
    permissions = [line.strip() for line in after[: next(i for i, line in enumerate(after) if not line.startswith("  "))]]
    assert sorted(permissions) == ["contents: read", "issues: write"], permissions
    assert "\nconcurrency:\n  group: upstream-digest" in code, "two dispatches at once would open two issues"
    assert "runs-on: ubuntu-latest" in code and "python tools/upstream_digest.py --post" in code
    assert "git push" not in code and "git commit" not in code and "persist-credentials: false" in code


def test_the_watch_list_holds_decision_235s_groups_and_decision_245s_sources():
    cfg = tomllib.loads((REPO / "tools" / "upstream_watch.toml").read_text(encoding="utf-8"))
    groups = {p["group"] for p in cfg["project"]}
    assert groups == {"kernel", "UI", "sketch and 2D", "nesting", "CAM and mesh", "AI and install", "references"}, groups
    kernel = [p["name"] for p in cfg["project"] if p["group"] == "kernel"]
    assert kernel.index("smlibpy") == kernel.index("usd-brep") + 1, kernel  # decision 241: beside usd-brep
    repos = [r["github"] for r in cfg["lessons"]["repo"]]
    assert repos[-4:] == ["tangency-labs/solidcraft", "tangency-labs/solidcore", "NVIDIA-Omniverse/usd-brep", "awv-informatik/smlibpy"], repos
    solidcraft = next(r for r in cfg["lessons"]["repo"] if r["github"] == "tangency-labs/solidcraft")
    assert solidcraft["title_starts"] == ["FILLET", "CHAMFER", "SHELL", "DRAFT", "THREAD", "STEP"]
    assert all(p.get("pypi") or p.get("github") for p in cfg["project"]), "every project names where its releases are read"
    assert json.dumps(cfg).count("discord") == 0, "SolidCraft's Discord is not read (decision 245)"


# ---------------------------------------------------------------------------- decision 308's method fix (session PP5)
def test_a_tag_only_projects_newest_tag_is_of_its_recorded_tags_kind_and_no_pre_release():
    """Issue #3 showed ezdxf's ``v1.4.5b2`` and solidcore's ``cpp-ref-v1-...`` as newer than the recorded tags: a beta
    of the recorded release, and a tag of another kind whose digits happen to be larger."""
    ezdxf = Net([("repos/o/e/releases/latest", digest.FetchError("HTTP 404")), ("repos/o/e/tags", [{"name": n} for n in ("v1.4.5", "v1.4.5b2", "v1.4.5b1", "v1.4.4")])])
    assert digest.github_latest("o/e", ezdxf, "v1.4.5")[0] == "v1.4.5", "a beta of the recorded release is not newer than it"
    names = ("solidcore-v1.0.1", "solidcore-v0.0.1", "last-with-upstream-fixes", "cpp-ref-v1-c9c5979f04ce-726643fb17a52b7d")
    core = Net([("repos/o/c/releases/latest", digest.FetchError("HTTP 404")), ("repos/o/c/tags", [{"name": n} for n in names])])
    assert digest.github_latest("o/c", core, "solidcore-v1.0.1")[0] == "solidcore-v1.0.1", "a tag of another kind is not a newer release"
    newer = Net([("repos/o/n/releases/latest", digest.FetchError("HTTP 404")), ("repos/o/n/tags", [{"name": n} for n in ("v1.4.5", "v1.4.6", "v1.5.0rc1", "docs-v9")])])
    assert digest.github_latest("o/n", newer, "v1.4.5")[0] == "v1.4.6", "a newer release of the recorded kind is still named"
    beta = Net([("repos/o/b/releases/latest", digest.FetchError("HTTP 404")), ("repos/o/b/tags", [{"name": n} for n in ("v2.0.0b1", "v2.0.0b3")])])
    assert digest.github_latest("o/b", beta, "v2.0.0b1")[0] == "v2.0.0b3", "a project recorded at a pre-release is read among its pre-releases"
    other = Net([("repos/o/x/releases/latest", digest.FetchError("HTTP 404")), ("repos/o/x/tags", [{"name": "release-7"}, {"name": "release-12"}])])
    assert digest.github_latest("o/x", other, "v1.0.0")[0] == "release-12", "with no tag of the recorded kind the highest tag is named, never nothing"


OCCT_LESSONS = """
[lessons]
days = 8

[[lessons.repo]]
name = "OCCT"
github = "Open-Cascade-SAS/OCCT"
with_label = "2. Bug"
labels = ["1. Modeling"]
title_words = ["fillet", "STEP"]

[lessons.ladder]
FILLET = ["G2"]
STEP = ["S1"]
"""


def test_a_source_is_read_by_words_anywhere_in_a_title_and_only_among_the_issues_of_one_label():
    """Decision 308: OCCT's own issues are the first lessons source. Its titles do not start with an operation in
    capitals as SolidCraft's do, and its labels tell a bug from a question, so the source names words to find anywhere
    in a title and the one label every search is held to."""

    def occt(title: str, number: int) -> dict:
        return {"title": title, "html_url": f"https://github.com/Open-Cascade-SAS/OCCT/issues/{number}", "number": number}

    net = Net()
    net.table = [
        ("label%3A%221.%20Modeling%22%20label%3A%222.%20Bug%22", {"items": [occt("BRepFill: wrong result of a pipe", 11)]}),
        ("in%3Atitle%20fillet%20label%3A%222.%20Bug%22", {"items": [occt("Fillet fails on a tangent chain", 12), occt("Filleting guide has a typo", 13)]}),
        ("in%3Atitle%20STEP%20label%3A%222.%20Bug%22", {"items": [occt("STEP import loses colours", 14), occt("A step in the wrong direction", 15)]}),
        ("OCCT/releases?", []),
    ]
    lines, _proposals, unread = digest.lessons(tomllib.loads(OCCT_LESSONS)["lessons"], net, NOW)
    text = "\n".join(lines)
    assert not unread, unread
    assert "- BRepFill: wrong result of a pipe (Open-Cascade-SAS/OCCT, issue): https://redirect.github.com/Open-Cascade-SAS/OCCT/issues/11" in text
    assert "issues/12; ladder: G2" in text, "a title that holds the word fillet, in any case, is a lesson"
    assert "issues/13" not in text, "Filleting is another word"
    assert "issues/14; ladder: S1" in text and "issues/15" not in text, "STEP only in capitals: a step is no STEP file"
    assert all("label%3A%222.%20Bug%22" in url for url, _, _ in net.calls if "search/issues" in url), "every search is held to the one label"


def test_the_watch_list_reads_occt_and_ocp_first_and_solidcores_known_failing_files_where_they_are():
    """Decision 308's method fix: the kernel JJ CAD runs on and its binding are the first lessons sources; solidcore's
    known-failing lists are under ``crates/`` (issue #3: "no file at known_failing.json")."""
    cfg = tomllib.loads((REPO / "tools" / "upstream_watch.toml").read_text(encoding="utf-8"))
    sources = {r["github"]: r for r in cfg["lessons"]["repo"]}
    assert list(sources)[:2] == ["Open-Cascade-SAS/OCCT", "CadQuery/OCP"], list(sources)
    occt = sources["Open-Cascade-SAS/OCCT"]
    assert occt["with_label"] == "2. Bug" and occt["labels"] == ["1. Modeling", "1. Shape Healing", "1. Data Exchange"], occt
    assert [w.lower() for w in occt["title_words"]] == ["boolean", "fillet", "chamfer", "offset", "shell", "healing", "step"], occt
    assert "STEP" in occt["title_words"], "STEP in capitals, so a Newton step is not read as a STEP file"
    assert sources["CadQuery/OCP"]["labels"] == ["bug", "OCCT8"], sources["CadQuery/OCP"]
    paths = sources["tangency-labs/solidcore"]["paths"]
    assert "known_failing.json" not in paths and "crates/goldens/expected/known_failing.json" in paths and "crates/solidcore/tests/kernel_cases/known_failing.json" in paths, paths
    page = (REPO / "docs" / "testing" / "upstream-digest.md").read_text(encoding="utf-8")
    assert "decision 308" in page, "the digest's page names decision 308"
