"""The weekly upstream digest (decision 235) and its lessons section (decision 245), chunk 6b item M-I.

    python tools/upstream_digest.py           the digest as Markdown on stdout; no issue written
    python tools/upstream_digest.py --post    the same, and its own open issue ("Upstream digest", by github-actions[bot]) kept current

Run once a week by ``.github/workflows/upstream-digest.yml`` on ubuntu-latest (``issues: write``, never a commit).
For every exact pin in ``pyproject.toml`` it reads PyPI's JSON: the latest version, whether that version has a
``cp312 win_amd64`` wheel, the licence field and ``requires-python`` at the pinned and the latest version, and OSV's
published advisories against the pinned version (OSV's API, so no new dependency). For each project in
``tools/upstream_watch.toml`` it reads PyPI and GitHub's latest release (else its latest tag). The lessons section
reads four public repositories through GitHub's API: SolidCraft's kernel issues by label and title, its PRs naming
solidcore, the commits touching each repository's known-failing and patch files, and the releases of all four; one
line per item with the ladder parts that cover its failure class, a class with none proposed as a new part for the
planner chat. A source that cannot be read is said in its row; the digest goes on.

No Dependabot and no bot branches: a pin moves only through a build item under decision 236. Standard library only.
"""

from __future__ import annotations

import argparse
import fnmatch
import http.client
import json
import os
import re
import sys
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
WATCH = REPO / "tools" / "upstream_watch.toml"
PYPROJECT = REPO / "pyproject.toml"
TITLE = "Upstream digest"
PYPI = "https://pypi.org/pypi"
GITHUB = "https://api.github.com"
OSV = "https://api.osv.dev/v1/querybatch"
_PIN = re.compile(r'"([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?==([^";\s]+)"')
_ABI3 = re.compile(r"-cp3(\d+)-abi3-win_amd64\.whl$")


class FetchError(Exception):
    """A source that could not be read; its message is said in the digest."""


# Item M-R31 (decisions 566 and 573 (c); Mr. Hamilton's H11): what upstream wrote is printed as data. A link to GitHub
# goes through redirect.github.com, so the digest's issue leaves no backlink on the upstream project ("By default,
# references generate a backlink"); an upstream string (an issue's or a PR's title, a commit's subject, a release's or a
# tag's name, a version, a licence, a requires-python, a file's path) holding anything Markdown or GitHub reads (an @
# mention, a #reference, a link, emphasis, a tag, a table bar) is printed as a code span, where nothing is read.
_PLAIN = re.compile(r"[A-Za-z0-9 .,;:()'\"+=<>!-]*")


def nobacklink(url: str) -> str:
    """A GitHub link through the redirect host, which leaves no backlink; any other link as it is."""
    return "https://redirect.github.com/" + url.removeprefix("https://github.com/") if url.startswith("https://github.com/") else url


def as_data(text) -> str:
    """An upstream string as data: as it is when it holds no character Markdown or GitHub reads, else a code span."""
    text = " ".join(str(text).split())
    if _PLAIN.fullmatch(text) and not re.search(r"<[A-Za-z/!?]", text) and "www." not in text.lower():
        return text
    fence = "`" * (max((len(run) for run in re.findall(r"`+", text)), default=0) + 1)
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{fence}{pad}{text}{pad}{fence}"


class Fetch:
    """GET or POST a URL and read its JSON; GitHub's API with the token when one is given."""

    def __init__(self, token: str | None = None) -> None:
        self.token = token

    def __call__(self, url: str, body: dict | None = None, method: str | None = None):
        headers = {"Accept": "application/json", "User-Agent": "jjcad-upstream-digest"}
        if self.token and url.startswith(GITHUB):
            headers["Authorization"] = f"Bearer {self.token}"
        data = json.dumps(body).encode() if body is not None else None
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, headers=headers, method=method or ("POST" if data is not None else "GET"))
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8") or "null")
        except urllib.error.HTTPError as exc:
            raise FetchError(f"HTTP {exc.code}") from exc
        except (urllib.error.URLError, OSError, http.client.HTTPException, ValueError) as exc:  # a reset or cut read too (M-I's review)
            raise FetchError(f"{type(exc).__name__}: {exc}") from exc


def pins(pyproject_text: str) -> dict[str, str]:
    """Every exact pin in ``pyproject.toml``, each name once (as first written)."""
    found: dict[str, str] = {}
    for name, version in _PIN.findall(pyproject_text):
        found.setdefault(name, version)
    return found


def windows_wheel(files: list[dict]) -> str:
    """Whether a release installs on Windows' Python 3.12 from a wheel: a cp312 win_amd64 one, an abi3 one built for
    3.12 or older, a pure Python one, or none."""
    names = [f.get("filename", "") for f in files]
    if any(n.endswith("-cp312-cp312-win_amd64.whl") for n in names):
        return "yes"
    if any((m := _ABI3.search(n)) and int(m.group(1)) <= 12 for n in names):
        return "yes (abi3)"
    if any(n.endswith("-none-win_amd64.whl") and "py3" in n for n in names):
        return "yes (any Python 3)"
    if any(n.endswith("-none-any.whl") and "py3" in n for n in names):
        return "yes (pure Python)"
    return "no"


def licence(info: dict) -> str:
    """The licence PyPI states for a version: its SPDX expression, else its licence field's first line, else its
    licence classifiers."""
    if info.get("license_expression"):
        return str(info["license_expression"]).strip()
    text = (info.get("license") or "").strip().splitlines()
    if text and text[0].strip():
        return text[0].strip()[:60]
    classifiers = [c.split(" :: ")[-1] for c in info.get("classifiers") or [] if c.startswith("License ::")]
    return ", ".join(classifiers) or "not stated"


def pin_row(name: str, version: str, fetch: Callable) -> dict:
    row = {"name": name, "pinned": version}
    try:
        latest = fetch(f"{PYPI}/{name}/json")
        at = fetch(f"{PYPI}/{name}/{version}/json")
    except FetchError as exc:
        return row | {"error": f"PyPI could not be read ({exc})"}
    newest = latest["info"]["version"]
    files = (latest.get("releases") or {}).get(newest) or latest.get("urls") or []
    return row | {
        "latest": newest,
        "wheel": windows_wheel(files),
        "licence": (licence(at["info"]), licence(latest["info"])),
        "python": (at["info"].get("requires_python") or "any", latest["info"].get("requires_python") or "any"),
    }


def advisories(pinned: dict[str, str], fetch: Callable) -> dict[str, list[str]] | str:
    """OSV's published advisories against each pinned version, or why they could not be read."""
    names = list(pinned)
    queries = [{"package": {"name": n, "ecosystem": "PyPI"}, "version": pinned[n]} for n in names]
    try:
        results = fetch(OSV, {"queries": queries}).get("results", [])
    except FetchError as exc:
        return f"OSV could not be read ({exc})"
    return {n: [v["id"] for v in (r or {}).get("vulns", [])] for n, r in zip(names, results, strict=False) if (r or {}).get("vulns")}


_PLAIN_VERSION = re.compile(r"\d+(?:[._]\d+)*")


def tag_kind(name: str) -> tuple[str, bool]:
    """A tag's kind and whether it is a plain release: the kind is its text before the first digit (``v``,
    ``solidcore-v``, ``cpp-ref-v``), and it is plain when what follows is digits joined by dots or underscores and
    nothing more (``v1.4.5`` is, ``v1.4.5b2`` and ``cpp-ref-v1-c9c5979f04ce`` are not)."""
    kind = re.match(r"\D*", name).group(0)
    return kind, bool(_PLAIN_VERSION.fullmatch(name[len(kind) :]))


def github_latest(repo: str, fetch: Callable, recorded: str | None = None) -> tuple[str, str, str]:
    """The latest release's tag, date and link, else the latest tag's name (no date) and the repository's tags page.
    Among tags the newest is the highest version of the recorded tag's kind, a pre-release left out unless the
    recorded tag is one (decision 308's method fix: issue #3 named ``v1.4.5b2`` and ``cpp-ref-v1-...`` as newer than
    ``v1.4.5`` and ``solidcore-v1.0.1``); with no tag of that kind, the highest of them all, as before."""
    try:
        release = fetch(f"{GITHUB}/repos/{repo}/releases/latest")
        return release.get("tag_name", "?"), (release.get("published_at") or "")[:10], release.get("html_url", "")
    except FetchError as exc:
        if "HTTP 404" not in str(exc):
            raise
    tags = fetch(f"{GITHUB}/repos/{repo}/tags?per_page=100")  # listed by name, not date: the highest version is taken
    names = [t["name"] for t in tags]
    if recorded:
        kind, plain = tag_kind(recorded)
        same = [name for name in names if tag_kind(name)[0] == kind and (tag_kind(name)[1] or not plain)]
        names = same or names
    newest = max(names, key=lambda name: [int(n) for n in re.findall(r"\d+", name)], default="no release or tag")
    return newest, "", f"https://github.com/{repo}/tags"


def _against(label: str, now: str, recorded: str | None) -> str:
    """``label now``, in bold with the recorded value beside it when the two differ (decision 235: a new version, a
    changed licence or a changed requires-python is named)."""
    shown = as_data(now)  # what upstream says now is data (M-R31); the recorded value is the watch list's own
    return f"{label} {shown}" if now == recorded else f"**{label} {shown}** (recorded: {recorded or 'nothing'})"


def project_row(project: dict, fetch: Callable) -> dict:
    """A watched project as it stands against the values ``tools/upstream_watch.toml`` records for it: PyPI's latest
    version, its licence and requires-python, and whether it has a Windows wheel for 3.12; GitHub's latest release or
    tag. A difference is bold until a build session records the new value (decision 236's step 1, the digest names it)."""
    row = {"name": project["name"], "group": project["group"], "found": []}
    if project.get("pypi"):
        try:
            data = fetch(f"{PYPI}/{project['pypi']}/json")
            info = data["info"]
            newest = info["version"]
            files = (data.get("releases") or {}).get(newest) or data.get("urls") or []
            row["found"].append(
                f"{_against('PyPI', newest, project.get('version'))} (Windows 3.12 wheel: {windows_wheel(files)}); "
                f"{_against('licence', licence(info), project.get('licence'))}; {_against('requires-python', info.get('requires_python') or 'any', project.get('python'))}"
            )
        except FetchError as exc:
            row["found"].append(f"PyPI could not be read ({exc})")
    if project.get("github"):
        try:
            tag, date, link = github_latest(project["github"], fetch, project.get("tag"))
            row["found"].append(f"{_against('GitHub', tag, project.get('tag'))} [link]({nobacklink(link)})" + (f" {as_data(date)}" if date else ""))
        except FetchError as exc:
            row["found"].append(f"GitHub could not be read ({exc})")
    return row


def failure_class(title: str, ladder: dict[str, list[str]]) -> str:
    """An item's failure class: an upper-case operation before a colon (SolidCraft's reports read "SHELL: operation
    failed"), the ladder class of one of its words if there is one, else the operation itself; else the first ladder
    class the title names as a word (STEP only in capitals: "a Newton step" is not a STEP file); else ""."""
    head = re.match(r"^([A-Z][A-Z0-9 ]*[A-Z0-9]):", title)
    if head and head.group(1) in ladder:
        return head.group(1)
    for word in re.findall(r"[A-Za-z]+", title):  # the whole title, the head's words first ("OCCT: fillet fails" is FILLET)
        key = word.upper()
        if key in ladder and (key != "STEP" or word == "STEP"):
            return key
    return head.group(1) if head else ""  # an operation no ladder class covers: proposed as a new part


SEARCH_PAGE = 100  # GitHub's largest search page; what a search holds beyond it is said, with the search's link


def _search(repo: str, query: str, since: str, fetch: Callable, unread: list[str]) -> list[dict]:
    words = f"repo:{repo} {query} updated:>={since}"
    found = fetch(f"{GITHUB}/search/issues?q={urllib.parse.quote(words)}&per_page={SEARCH_PAGE}")
    items = found.get("items", [])
    if found.get("total_count", 0) > len(items) or found.get("incomplete_results"):
        link = nobacklink(f"https://github.com/{repo}/issues?q={urllib.parse.quote(words)}")
        unread.append(f"{repo}: the search {query} holds {found.get('total_count')} items and {len(items)} are listed: [the rest]({link})")
    return items


def lessons(cfg: dict, fetch: Callable, now: datetime) -> tuple[list[str], list[str], list[str]]:
    """The lessons lines, the proposed new ladder parts and the sources that could not be read."""
    ladder = cfg.get("ladder", {})
    since = now - timedelta(days=int(cfg.get("days", 8)))
    day, stamp = since.strftime("%Y-%m-%d"), since.strftime("%Y-%m-%dT%H:%M:%SZ")
    items: dict[str, tuple[str, str, str]] = {}  # link -> (repository, what, title)
    unread: list[str] = []
    for source in cfg.get("repo", []):
        repo = source["github"]

        def read(what: str, call: Callable, repo=repo) -> list:
            try:
                return call()
            except FetchError as exc:
                unread.append(f"{repo}: {what} could not be read ({exc})")
                return []

        # a source may hold every search to one label (OCCT's "2. Bug": decision 308's method fix)
        held = f' label:"{source["with_label"]}"' if source.get("with_label") else ""
        for label in source.get("labels", []):
            for hit in read(f"issues labelled {label}", lambda label=label: _search(repo, f'is:issue label:"{label}"{held}', day, fetch, unread)):
                items.setdefault(hit["html_url"], (repo, "issue", hit["title"]))
        for word in source.get("title_words", []):
            # the word anywhere in the title, as a whole word in any case; a word given in capitals (STEP) only so
            flags = 0 if word.isupper() else re.IGNORECASE
            for hit in read(f"issues with {word} in the title", lambda word=word: _search(repo, f"is:issue in:title {word}{held}", day, fetch, unread)):
                if re.search(rf"\b{re.escape(word)}\b", hit["title"], flags):
                    items.setdefault(hit["html_url"], (repo, "issue", hit["title"]))
        for word in source.get("title_starts", []):
            for hit in read(f"issues titled {word}", lambda word=word: _search(repo, f"is:issue in:title {word}{held}", day, fetch, unread)):
                if hit["title"].startswith(word):  # the capitals at the start: "Threading ..." is no THREAD report
                    items.setdefault(hit["html_url"], (repo, "issue", hit["title"]))
        for word in source.get("pr_titles_with", []):
            for hit in read(f"PRs naming {word}", lambda word=word: _search(repo, f"is:pr in:title {word}", day, fetch, unread)):
                if word.lower() in hit["title"].lower():
                    items.setdefault(hit["html_url"], (repo, "PR", hit["title"]))
        for path in source.get("paths", []):
            # each watched path is looked up first, so a file that moved or a glob matching nothing is said, never a
            # quiet week (M-I's review)
            folder, pattern = path.rsplit("/", 1) if "/" in path else ("", path)
            listing = read(f"the folder of {path}", lambda folder=folder: fetch(f"{GITHUB}/repos/{repo}/contents/{folder}"))
            if not isinstance(listing, list):
                listing = []
            targets = [entry["path"] for entry in listing if fnmatch.fnmatch(entry.get("name", ""), pattern)]
            if listing and not targets:
                unread.append(f"{repo}: no file at {path}: the watch list's path needs reading again")
            for target in targets:
                commits = read(
                    f"commits to {as_data(target)}",
                    lambda target=target: fetch(f"{GITHUB}/repos/{repo}/commits?path={urllib.parse.quote(target)}&since={stamp}&per_page=30"),
                )
                for commit in commits:
                    message = commit["commit"]["message"].splitlines()[0]
                    items.setdefault(commit["html_url"], (repo, f"commit to {as_data(target)}", message))
        for release in read("releases", lambda: fetch(f"{GITHUB}/repos/{repo}/releases?per_page=10")):
            if (release.get("published_at") or "") >= stamp:
                items.setdefault(release["html_url"], (repo, "release", release.get("name") or release.get("tag_name", "")))
    grouped: dict[tuple[str, str, str], list[str]] = {}  # the same title from the same source: one line (SolidCraft's reports repeat)
    for link, (repo, what, title) in items.items():
        grouped.setdefault((repo, what, title), []).append(link)
    lines, uncovered = [], {}
    for (repo, what, title), links in grouped.items():
        kind = failure_class(title, ladder)
        parts = ladder.get(kind, []) if kind else []
        shown = ", ".join(nobacklink(link) for link in links[:3]) + (f" and {len(links) - 3} more" if len(links) > 3 else "")
        lines.append(f"- {as_data(title)} ({repo}, {what}){f' x{len(links)}' if len(links) > 1 else ''}: {shown}; ladder: {', '.join(parts) if parts else 'none'}")
        if kind and not parts:
            uncovered.setdefault(kind, []).extend(links)
    proposals = [
        f"- {as_data(kind)}: {len(links)} item(s), e.g. {', '.join(nobacklink(link) for link in links[:3])}: a proposed new ladder part, for the planner chat (decision 245)"
        for kind, links in uncovered.items()
    ]
    return lines, proposals, unread


def _cell(text: str) -> str:
    return str(text).replace("|", "\\|")


def render(rows: list[dict], advised: dict | str, projects: list[dict], lesson: tuple[list[str], list[str], list[str]], now: datetime, run: str = "") -> str:
    out = [
        f"# {TITLE}",
        "",
        f"Read {now:%Y-%m-%d %H:%M} UTC by `tools/upstream_digest.py`{run} (decisions 235 and 245). No Dependabot and no bot branches: a pin moves only through a build item under decision 236's eight steps; **bold** marks what changed.",
        "",
    ]
    out += [
        "## Pins (`pyproject.toml`)",
        "",
        "| Package | Pinned | Latest | cp312 win_amd64 wheel (latest) | Licence (pinned; latest) | requires-python (pinned; latest) | Advisories (pinned) |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        found = advised.get(row["name"], []) if isinstance(advised, dict) else []
        if "error" in row:
            out.append(f"| {row['name']} | {row['pinned']} | {row['error']} | | | | {', '.join(found)} |")
            continue
        latest = as_data(row["latest"]) if row["latest"] == row["pinned"] else f"**{as_data(row['latest'])}**"
        lic_texts, py_texts = [as_data(t) for t in row["licence"]], [as_data(t) for t in row["python"]]
        lic = "; ".join(lic_texts) if row["licence"][0] == row["licence"][1] else f"**{lic_texts[0]}; {lic_texts[1]}**"
        py = "; ".join(py_texts) if row["python"][0] == row["python"][1] else f"**{py_texts[0]}; {py_texts[1]}**"
        named = ", ".join(as_data(f) for f in found[:3]) + (f" and {len(found) - 3} more" if len(found) > 3 else "")  # OSV's ids are upstream text too
        advised_cell = f"**{len(found)}: {named}** ([OSV](https://osv.dev/list?ecosystem=PyPI&q={row['name']}))" if found else "none"
        out.append(f"| {row['name']} | {row['pinned']} | {_cell(latest)} | {row['wheel']} | {_cell(lic)} | {_cell(py)} | {advised_cell} |")
    if isinstance(advised, str):
        out += ["", f"Advisories: {advised}."]
    out += ["", "## Watched projects (`tools/upstream_watch.toml`)", "", "| Group | Project | Latest |", "|---|---|---|"]
    out += [f"| {p['group']} | {p['name']} | {_cell('; '.join(p['found']))} |" for p in projects]
    lines, proposals, unread = lesson
    out += ["", "## Lessons (decision 245)", ""]
    out += lines or ["- Nothing new in the window."]
    if proposals:
        out += ["", "### Proposed new ladder parts (for the planner chat; never added on their own)", "", *proposals]
    if unread:
        out += ["", "### Not read this week", "", *[f"- {u}" for u in unread]]
    return "\n".join(out) + "\n"


def digest(fetch: Callable, now: datetime, watch: Path = WATCH, pyproject: Path = PYPROJECT, run: str = "") -> str:
    cfg = tomllib.loads(watch.read_text(encoding="utf-8"))
    pinned = pins(pyproject.read_text(encoding="utf-8"))
    rows = [pin_row(name, version, fetch) for name, version in pinned.items()]
    projects = [project_row(p, fetch) for p in cfg.get("project", [])]
    return render(rows, advisories(pinned, fetch), projects, lessons(cfg.get("lessons", {}), fetch, now), now, run)


ISSUE_LIMIT = 65536  # GitHub refuses a longer issue body (HTTP 422)


def fit(body: str, limit: int = ISSUE_LIMIT - 1024) -> str:
    """The body cut to ``limit`` characters, lessons lines first from the end, the cut said in their place (M-I's
    review: a busy week of SolidCraft reports came to 70,514 characters); the run's log keeps the whole digest."""
    if len(body) <= limit:
        return body
    head, mark, rest = body.partition("## Lessons (decision 245)\n\n")
    lines = rest.split("\n")
    end = next((i for i, line in enumerate(lines) if not line.startswith("- ")), len(lines))
    items, tail = lines[:end], lines[end:]
    cut = 0
    while True:
        note = (
            [f"- {cut} more lessons line(s) left out to keep the issue under GitHub's {ISSUE_LIMIT:,} characters: the run's log holds the whole digest."]
            if cut
            else []
        )
        text = head + mark + "\n".join(items + note + tail)
        if len(text) <= limit or not items:
            return text if len(text) <= limit else text[: limit - 120] + "\n\n(cut here to fit GitHub's issue limit: the run's log holds the whole digest)\n"
        items.pop()
        cut += 1


BOT = "github-actions[bot]"  # the workflow's token writes as this author


def _ours(issue: dict) -> bool:
    """The digest's own issue: open, not a pull request, and written by the workflow, never anyone else's (M-R31)."""
    return (issue.get("user") or {}).get("login") == BOT and "pull_request" not in issue and issue.get("state", "open") == "open"


def post(body: str, repository: str, fetch: Callable, number: int | None = None) -> str:
    """Keep the digest's own open issue current, its body cut to GitHub's limit (``fit``): matched by its number when
    known (``DIGEST_ISSUE``) and by its author, ``github-actions[bot]``, never by its title alone, so a stranger's
    issue of the same title is never touched (item M-R31); the body replaced, or the issue opened. Returns its link."""
    body = fit(body)
    if number:
        try:
            known = fetch(f"{GITHUB}/repos/{repository}/issues/{number}")
        except FetchError:
            known = None
        if known and _ours(known):
            return fetch(f"{GITHUB}/repos/{repository}/issues/{number}", {"body": body}, "PATCH")["html_url"]
    # every open issue, the author read here: GitHub's creator filter is not shown to take a bot's login (round 1, note
    # 20); page after page, so a hundred newer issues never hide the digest's own (round 2, note 17)
    for page in range(1, 11):
        listed = fetch(f"{GITHUB}/repos/{repository}/issues?state=open&per_page=100&page={page}")
        for issue in listed:
            if _ours(issue) and issue.get("title") == TITLE:
                return fetch(f"{GITHUB}/repos/{repository}/issues/{issue['number']}", {"body": body}, "PATCH")["html_url"]
        if len(listed) < 100:
            break
    return fetch(f"{GITHUB}/repos/{repository}/issues", {"title": TITLE, "body": body})["html_url"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="upstream_digest.py", description=__doc__.splitlines()[0])
    parser.add_argument("--post", action="store_true", help="keep the repository's one open 'Upstream digest' issue current")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    fetch = Fetch(os.environ.get("GITHUB_TOKEN"))
    run = os.environ.get("GITHUB_RUN_ID")
    body = digest(fetch, datetime.now(timezone.utc), run=f" in run {run}" if run else "")
    print(body)
    if args.post:
        repository = os.environ.get("GITHUB_REPOSITORY")
        if not repository or not fetch.token:
            print("--post needs GITHUB_REPOSITORY and GITHUB_TOKEN (the workflow sets both): no issue written.", file=sys.stderr)
            return 1
        number = os.environ.get("DIGEST_ISSUE", "").strip()
        try:
            print(f"issue: {post(body, repository, fetch, int(number) if number.isdigit() else None)}")
        except FetchError as exc:
            print(f"The issue could not be written ({exc}).", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
