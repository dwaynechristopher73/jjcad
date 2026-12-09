"""The public-repo guard (item M-R31, decisions 566 and 575): what never goes into a ``jjcad`` commit, held by pattern.

    python tools/public_guard.py scan [--known]   every hit in the tracked tree (and untracked files git does not
                                                  ignore) the baseline does not hold; exit 1 on any
    python tools/public_guard.py prune            drop the baseline's entries whose line is gone (it only shrinks)
    python tools/public_guard.py hooks install    set git's own hooks (core.hooksPath to tools/githooks), once
    python tools/public_guard.py hooks check      every setup's check: exit 1 with a STOP line when they are not set
                                                  (a shim's staged or working-tree copy not HEAD's included) or
                                                  when git's commit-msg hook does not refuse a made message (M-R33)
    python tools/public_guard.py hook <name> ...  the entry point the shims in tools/githooks run (pre-commit,
                                                  commit-msg, pre-push); exit 1 on a refusal or on any error

Git's own hooks (the SPEC's amendment (j), decisions 576 and 577) hold the commit and the push wherever a command line
runs them: ``pre-commit`` reads the staged diff, its names and the author's address, ``commit-msg`` the message, and
``pre-push`` each pushed ref and the commits ``git ls-remote`` shows the remote does not hold. The Claude hooks
(``tools/hooks/commit_guard.py`` and ``push_gate.py``) only refuse more: the plain forms early, every other form that
names git with a push or a commit, the words that switch git's hooks off, and ``gh`` but its read-only commands.

The repository is public (decision 563). The rules (the SPEC's "The rules", decision 566 (c)) bind every commit; this
module holds by pattern the ones a pattern can hold: credentials (private-key headers, token shapes, password and
passphrase assignments), private IPv4 addresses, MAC-shaped strings, ``DESKTOP-`` host names, shell prompts, the SSH and
firewall files, email addresses outside the allow-list, phone-number shapes, the team records' and the credential
files' names; the commit guard adds the author's address (rule 8), the push gate the records branches' names (rule
1), ``tests/unit/test_workflows.py`` the workflows (rule 9). The rest (raw transcripts, third parties' terms, house
values, other people's details) are held by the session's own read and the reviewer's brief, which names them.

Known values (decision 575, Mr. Hamilton's H1): the machine's host name (a whole word, in any case), its IPv4
addresses outside 127.0.0.0/8 (read from the machine at run time) and the lines of the optional, git-ignored
``.gate/public-deny.txt`` (each a whole word, as written). The Windows user name and home folder are not known
values: the repository's path is public by decision and every report's WHERE YOU RUN line carries it. A known value
is never written into the repository, a log or a report: a refusal names the rule, never the value.

The baseline (``tools/public_baseline.json``) holds the hits the tree held when the guard came in, by file, rule and
a hash of the line, never the line's text; it may only shrink. A new entry, a new allow-list address or a narrowed
pattern stops for the planner chat (decision 566 (e)). This module and its tests hold no literal a rule matches: test
inputs are built from parts at run time and the word rules are written so their source does not match.
"""

from __future__ import annotations

import argparse
import codecs
import fnmatch
import hashlib
import ipaddress
import json
import re
import socket
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import NamedTuple

REPO = Path(__file__).resolve().parents[1]
BASELINE = Path("tools") / "public_baseline.json"
DENY_FILE = Path(".gate") / "public-deny.txt"
NOREPLY = "100168064+dwaynechristopher73@users.noreply.github.com"  # decision 566 (b): every commit's author
RECORD_REFS = ("docs/team-records", "docs/leather-kb")  # rule (1): never pushed to jjcad

# Rule (3)'s allow-list: the noreply address, the Co-Authored-By trailer's, the reserved example domains, and the
# upstream projects' published addresses already in the tree at the item's base (each judged: a library's author or
# its project list in a vendored licence or a quoted header). A new address here stops for the planner chat.
ALLOWED_EMAILS = frozenset({NOREPLY, "noreply@anthropic.com"})
ALLOWED_DOMAINS = ("example.com", "example.invalid", "example.org", "example.net")
UPSTREAM_EMAILS: frozenset[str] = frozenset()
# MAC-shaped strings judged to be no machine's address (a certificate's fingerprint is read as one longer run and is
# never a MAC match): none yet. A new entry stops for the planner chat.
ALLOWED_MACS: frozenset[str] = frozenset()


class Rule(NamedTuple):
    """One line rule: its name (the baseline's key), the plain words a refusal uses, its pattern, and a test a match
    must pass to be a hit (an allowed address is no hit)."""

    name: str
    words: str
    pattern: re.Pattern
    is_hit: Callable[[re.Match], bool] | None = None


# Rule (4)'s private ranges, written as numbers so this file holds no address a rule matches (H8): 10/8, 172.16/12,
# 192.168/16 and 169.254/16. 127/8 and 0/8 are not refused.
PRIVATE_NETWORKS = tuple(ipaddress.IPv4Network((a << 24 | b << 16, bits)) for a, b, bits in ((10, 0, 8), (172, 16, 12), (192, 168, 16), (169, 254, 16)))


def _private_ipv4(match: re.Match) -> bool:
    try:
        address = ipaddress.IPv4Address(match.group(0))
    except ValueError:  # an octet past 255: a version number, not an address
        return False
    return any(address in net for net in PRIVATE_NETWORKS)


def _not_allowed_email(match: re.Match) -> bool:
    address = match.group(0).lower()
    domain = address.rsplit("@", 1)[1]
    if address in ALLOWED_EMAILS or address in UPSTREAM_EMAILS:
        return False
    return not any(domain == d or domain.endswith("." + d) for d in ALLOWED_DOMAINS)


def _not_allowed_mac(match: re.Match) -> bool:
    return match.group(0).lower() not in ALLOWED_MACS


_HEX2 = "[0-9A-Fa-f]{2}"
LINE_RULES: tuple[Rule, ...] = (
    # item-check round 1, Mr. Hamilton's row 13: an OpenPGP key's "BLOCK"; the token shapes at their length or longer
    # (a longer token is still a token), and PyPI's upload token
    Rule("private-key", "a private key's header", re.compile(r"-{5}BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-{5}")),
    Rule(
        "token",
        "an access token's shape",
        re.compile(
            r"(?<![A-Za-z0-9_])(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,}|sk-ant-[A-Za-z0-9_-]{20,}"
            r"|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35}|xox[abprs]-[A-Za-z0-9-]{10,}|glpat-[A-Za-z0-9_-]{20,}|hf_[A-Za-z0-9]{34,}"
            r"|pypi-[A-Za-z0-9_-]{50,})(?![A-Za-z0-9_])"
        ),
    ),
    Rule(
        "password",
        "a password or passphrase assignment",
        re.compile(r"(?i)\b(?:pass[w]ord|pass[p]hrase)\s*=\s*(?!=|None\b|null\b|\{|\$)(?:\"[^\"\s]+\"|'[^'\s]+'|[^\s\"'`,;)\]}]+)"),
    ),
    Rule(
        "private-address",
        "a private network address",
        re.compile(r"(?<![\d.])(?:10|172|192|169)\.\d{1,3}\.\d{1,3}\.\d{1,3}(?!\d|\.\d)"),
        _private_ipv4,
    ),
    Rule(
        "mac-address",
        "a MAC-shaped string",
        re.compile(rf"(?<![0-9A-Fa-f:-]){_HEX2}([:-])(?:{_HEX2}\1){{4}}{_HEX2}(?![0-9A-Fa-f:-])"),
        _not_allowed_mac,
    ),
    Rule("host-name", "a machine's host name", re.compile(r"(?i)(?<![A-Za-z0-9_-])DESKTOP-[A-Z0-9]{7}(?![A-Za-z0-9_-])")),
    Rule("shell-prompt", "a shell prompt naming a user and a host", re.compile(r"(?<![\w.@-])[A-Za-z_][\w.-]*@[A-Za-z0-9][\w.-]*:[~/][\w./~-]*[$#]")),
    Rule(
        "ssh-file",
        "an SSH or firewall setting",
        re.compile(
            r"(?i)\bauthorized[_]keys\b|\bsshd[_]config\b|\bufw\s+(?:allow|deny|reject|limit|default|enable|insert|delete)\b"
            r"|(?:[A-Z]:[\\/]+Users[\\/]+[^\\/\s]+|/home/[^/\s]+|/Users/[^/\s]+|~)[\\/]+\.ssh\b"
        ),
    ),
    Rule(
        "email",
        "an email address",
        re.compile(r"(?<![\w.%+\\-])[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(?![\w-])"),
        _not_allowed_email,
    ),
    Rule(
        "phone",
        "a phone number",
        re.compile(
            r"(?<![\w.+/-])(?:\+1[-. ]?)?\(\d{3}\)[ ]?\d{3}[-. ]\d{4}(?![\w-]|\.\d)"
            r"|(?<![\w.+/-])(?:\+1[-. ])?\d{3}([-. ])\d{3}\1\d{4}(?![\w-]|\.\d)"
            r"|(?<![\w+])\+\d{1,3}(?:[-. ]?\d{2,4}){3,5}(?![\w-]|\.\d)"
        ),
    ),
)

# Rule (1)'s records and rule (2)'s credential files, by name: a prefix of the path, or a pattern of its last part
# (neither of the last two forms matches docs/progress/handoff.md or docs/HANDOFF.md).
RECORD_PREFIXES = ("docs/research/team/", "docs/research/team-out/")
RECORD_NAMES = ("review-handoff*", "planner-file-*", "planner-decisions*", "hamilton-log-*", "*-handoff.md", "research-handoff*", "secure-boot-*")
CREDENTIAL_NAMES = (
    "*.env",
    ".env.*",
    "*.pem",
    "*.key",
    "*.pfx",
    "*.ppk",
    "id_rsa*",
    "id_dsa*",
    "id_ecdsa*",
    "id_ed25519*",
    "settings.local.json",
    ".git-credentials",
    ".netrc",
    ".pypirc",
    "credentials.json",
)  # the SPEC's list, and from item-check round 1 (Mr. Hamilton's row 13) .env.*, PuTTY's .ppk and the usual credential stores
PATH_WORDS = {"record-file": "a team record's file name", "credential-file": "a credential file's name"}


class Known(NamedTuple):
    """A known value's rule: its name, its words and its pattern; the value itself is never kept as text."""

    name: str
    words: str
    pattern: re.Pattern


class Hit(NamedTuple):
    """One hit: the file (or "the commit message"), the line (0 for a file's name), the rule and the line's hash."""

    file: str
    line: int
    rule: str
    digest: str


def digest(text: str) -> str:
    """A line's hash as the baseline keeps it: never the text."""
    return hashlib.sha256(text.rstrip("\r").encode("utf-8")).hexdigest()[:16]


def line_rules(text: str, known: Iterable[Known] = ()) -> list[str]:
    """The rules one line breaks, each once, in rule order."""
    found = [r.name for r in LINE_RULES if any(r.is_hit is None or r.is_hit(m) for m in r.pattern.finditer(text))]
    return found + [k.name for k in known if k.pattern.search(text)]


def path_rules(path: str) -> list[str]:
    """The rules a file's name breaks (rule 1's records, rule 2's credential files), each once."""
    norm = path.replace("\\", "/").lower()
    name = norm.rsplit("/", 1)[-1]
    found = []
    if norm.startswith(RECORD_PREFIXES) or any(fnmatch.fnmatchcase(name, p) for p in RECORD_NAMES):
        found.append("record-file")
    if any(fnmatch.fnmatchcase(name, p) for p in CREDENTIAL_NAMES):
        found.append("credential-file")
    return found


def words_for(rule: str, known: Iterable[Known] = ()) -> str:
    for r in LINE_RULES:
        if r.name == rule:
            return r.words
    for k in known:
        if k.name == rule:
            return k.words
    return PATH_WORDS.get(rule, rule)


# -- known values (decision 575) ---------------------------------------------------------------------------------------


def machine_record() -> dict:
    """This machine's host name and IPv4 addresses, read at run time (never written anywhere)."""
    host = socket.gethostname()
    addresses: set[str] = set()
    try:
        addresses |= {info[4][0] for info in socket.getaddrinfo(host, None, socket.AF_INET)}
    except OSError:
        pass
    try:  # the address of the default route's interface; a UDP connect sends nothing
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(("192.0.2.1", 9))
            addresses.add(probe.getsockname()[0])
    except OSError:
        pass
    return {"host": host, "addresses": sorted(addresses)}


def known_values(record: dict | None = None, deny: Path | None = None) -> list[Known]:
    """The known values' rules: the host name (a whole word, any case), each IPv4 address outside 127.0.0.0/8, each
    line of the deny file (a whole word, as written; blank lines and lines starting with # left out)."""
    record = machine_record() if record is None else record
    out: list[Known] = []
    host = (record.get("host") or "").strip()
    if host:
        out.append(Known("known-host", "this machine's host name", re.compile(rf"(?<![A-Za-z0-9_-]){re.escape(host)}(?![A-Za-z0-9_-])", re.IGNORECASE)))
    for text in record.get("addresses") or []:
        try:
            address = ipaddress.IPv4Address(text)
        except ValueError:
            continue
        if address in ipaddress.IPv4Network("127.0.0.0/8") or address.is_unspecified:
            continue
        out.append(Known("known-address", "one of this machine's addresses", re.compile(rf"(?<![\d.]){re.escape(str(address))}(?!\d|\.\d)")))
    if deny is not None and deny.is_file():
        for word in deny_words(deny):
            out.append(Known("known-word", "a word of .gate/public-deny.txt", re.compile(rf"(?<!\w){re.escape(word)}(?!\w)")))
    return out


class GuardError(Exception):
    """An error whose words hold no value, so the hooks print them as they are (decision 566 (b))."""


def deny_words(path: Path) -> list[str]:
    """The deny file's words: UTF-8 with or without a byte-order mark (``Out-File -Encoding utf8``), or UTF-16 with one
    (PowerShell 5.1's ``>`` and ``Out-File``; item-check round 1, Mr. Hamilton's row 11); blank lines and lines starting
    with # left out. Other bytes refuse with a sentence naming the file, never its lines: ANSI text with a letter past
    ASCII (5.1's ``Set-Content`` by default), and UTF-16 with no byte-order mark, whose NUL bytes would hide every word
    (round 2, note 14)."""
    data = path.read_bytes()
    try:
        if not data.startswith(UTF16_BOMS) and b"\0" in data:
            raise UnicodeDecodeError("utf-8", data, 0, 1, "a NUL byte")
        text = data.decode("utf-16") if data.startswith(UTF16_BOMS) else data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise GuardError(f"{DENY_FILE.as_posix()} is neither UTF-8 nor UTF-16 text with a byte-order mark: write it again as UTF-8") from None
    return [w for w in (line.strip() for line in text.splitlines()) if w and not w.startswith("#")]


def deny_count(repo: Path = REPO) -> int:
    """The deny file's line count (the report gives this, never the lines)."""
    path = repo / DENY_FILE
    return len(deny_words(path)) if path.is_file() else 0


# -- reading text --------------------------------------------------------------------------------------------------------


def _git(repo: Path, *args: str, binary: bool = False):
    proc = subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=repo, capture_output=True, check=True)
    return proc.stdout if binary else proc.stdout.decode("utf-8", errors="replace")


UTF16_BOMS = (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)


def is_text(data: bytes) -> bool:
    """Text as ``git grep -I`` reads it: no NUL byte in the first 8,000 bytes."""
    return b"\0" not in data[:8000]


def text_lines(data: bytes) -> list[str]:
    return [line.rstrip("\r") for line in data.decode("utf-8", errors="replace").split("\n")]


def decode(data: bytes) -> list[str] | None:
    """A file's lines: UTF-16 when it starts with a UTF-16 byte-order mark, else UTF-8 text as ``git grep -I`` reads
    it; None for a binary file."""
    if data.startswith(UTF16_BOMS):
        return [line.rstrip("\r") for line in data.decode("utf-16", errors="replace").split("\n")]
    return text_lines(data) if is_text(data) else None


def name_rules(name: str, known: Iterable[Known] = ()) -> list[str]:
    """The rules a file's name breaks: the record and credential names, and every line rule and known value (a name
    is part of what a commit publishes; item-check round 1, the reviewer's row 5 and Mr. Hamilton's row 10)."""
    return path_rules(name) + line_rules(name, known)


def shown_name(file: str, known: Iterable[Known] = ()) -> str:
    """A file as a refusal or the scan names it: withheld, with its folder where the folder holds no match, when its
    name holds a line rule's match or a known value."""
    if file == "the commit message" or not line_rules(file, known):
        return file
    folder = file.rsplit("/", 1)[0] if "/" in file else ""
    return f"a file in {folder} whose name is withheld" if folder and not line_rules(folder, known) else "a file whose name is withheld"


def scan_text(path: str, data: bytes, known: Iterable[Known] = ()) -> list[Hit]:
    """Every hit of one file: its name's, then its lines' (a binary file's name alone)."""
    known = list(known)
    hits = [Hit(path, 0, rule, digest(path)) for rule in name_rules(path, known)]
    for n, line in enumerate(decode(data) or [], 1):
        hits += [Hit(path, n, rule, digest(line)) for rule in line_rules(line, known)]
    return hits


def tree_files(repo: Path = REPO) -> list[str]:
    """The tracked files and the untracked ones git does not ignore: what a commit could hold."""
    out = _git(repo, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    return sorted({p for p in out.split("\0") if p})


def scan_tree(repo: Path = REPO, known: Iterable[Known] = ()) -> list[Hit]:
    known = list(known)
    hits: list[Hit] = []
    for path in tree_files(repo):
        file = repo / path
        if file.is_file():
            hits += scan_text(path, file.read_bytes(), known)
    return hits


# -- the baseline (decision 566 (e)) -------------------------------------------------------------------------------------


def baseline_entries(text: str | None) -> Counter:
    """The baseline's entries as (file, rule, hash), each as often as it is held; none for no file."""
    if not text:
        return Counter()
    data = json.loads(text)
    return Counter((e["file"], e["rule"], e["hash"]) for e in data.get("hits", []))


def load_baseline(repo: Path = REPO) -> Counter:
    path = repo / BASELINE
    return baseline_entries(path.read_text(encoding="utf-8") if path.is_file() else None)


def baseline_text(entries: Counter) -> str:
    rows = [{"file": f, "rule": r, "hash": h} for (f, r, h), n in sorted(entries.items()) for _ in range(n)]
    head = "The public-repo guard's baseline (item M-R31, decision 566 (e)): the tree's hits when the guard came in, by file, rule and line hash, never the text. It only shrinks: python tools/public_guard.py prune drops entries whose line is gone; a new entry stops for the planner chat."
    return json.dumps({"about": head, "version": 1, "hits": rows}, indent=1, ensure_ascii=False) + "\n"


def compare(hits: Iterable[Hit], entries: Counter) -> tuple[list[Hit], Counter]:
    """The hits the baseline does not hold, and the entries no hit holds (stale: their line is gone)."""
    left = Counter(entries)
    new = []
    for hit in hits:
        key = (hit.file, hit.rule, hit.digest)
        if left[key] > 0:
            left[key] -= 1
        else:
            new.append(hit)
    return new, +left


def prune(repo: Path = REPO) -> tuple[int, int]:
    """The one writer of the baseline: drops the entries whose line is gone, adds none. Returns (dropped, kept)."""
    entries = load_baseline(repo)
    _new, stale = compare(scan_tree(repo), entries)
    kept = entries - stale
    if stale:
        (repo / BASELINE).write_text(baseline_text(kept), encoding="utf-8", newline="\n")
    return sum(stale.values()), sum(kept.values())


def grown(before: Counter, after: Counter) -> Counter:
    """The entries ``after`` holds beyond ``before``: a baseline that grew (refused, decision 566 (e))."""
    return +(Counter(after) - Counter(before))


# -- a commit's added lines ------------------------------------------------------------------------------------------------

_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def added_lines(diff: str) -> list[tuple[str, int, str]]:
    """``(file, line, text)`` for every line a ``-U0`` unified diff adds (renames read for what changed in them). A
    ``---`` or ``+++`` row is a file's header only between its ``diff --git`` row and its first ``@@``: inside a hunk
    every row is read by its first character, so an added line that starts "++ " is an added line (item-check round
    1, Mr. Hamilton's row 1)."""
    out: list[tuple[str, int, str]] = []
    path, n, header = "", 0, False
    for row in diff.split("\n"):
        if row.startswith("diff --git "):
            path, header = "", True
        elif (m := _HUNK.match(row)) is not None:
            n, header = int(m.group(1)), False
        elif header:
            if row.startswith("+++ "):
                if not row.startswith("+++ b/") and row.rstrip("\r") != "+++ /dev/null":
                    # a quoted name (a double quote, tab, newline or backslash in it): refused, never dropped (round 2, note 11)
                    raise GuardError("a diff header the guard cannot read (a file name git quotes): rename the file, then commit")
                path = row[6:].rstrip("\t").rstrip("\r") if row.startswith("+++ b/") else ""
        elif row.startswith("+") and path:
            out.append((path, n, row[1:].rstrip("\r")))
            n += 1
    return out


def changed_names(name_status: str) -> list[str]:
    """Every name a commit adds, changes, copies or renames to (all but deletions), from ``--name-status -z``."""
    parts = name_status.split("\0")
    names, i = [], 0
    while i < len(parts):
        status = parts[i]
        if not status:
            i += 1
            continue
        if status[0] in "RC":
            names.append(parts[i + 2])
            i += 3
        else:
            if status[0] != "D":
                names.append(parts[i + 1])
            i += 2
    return names


def wide_lines(names: Iterable[str], read: Callable[[str], bytes | None]) -> list[tuple[str, int, str]]:
    """The lines of each changed file written as UTF-16 (a byte-order mark first: what PowerShell 5.1's ``>`` and
    ``Out-File`` write), which git's diff shows as binary and so adds none of: every line counts as added (item-check
    round 1, Mr. Hamilton's row 9)."""
    out: list[tuple[str, int, str]] = []
    for name in names:
        data = read(name)
        if data and data.startswith(UTF16_BOMS):
            out += [(name, n, line) for n, line in enumerate(decode(data) or [], 1)]
    return out


def new_names(name_status: str) -> list[str]:
    """The names a commit adds, copies or renames to, from ``--name-status -z`` output."""
    parts = name_status.split("\0")
    names, i = [], 0
    while i < len(parts):
        status = parts[i]
        if not status:
            i += 1
            continue
        if status[0] in "RC":
            names.append(parts[i + 2])
            i += 3
        else:
            if status[0] == "A":
                names.append(parts[i + 1])
            i += 2
    return names


def content_hits(message: str, added: Iterable[tuple[str, int, str]], names: Iterable[str], entries: Counter, known: Iterable[Known] = ()) -> list[Hit]:
    """A commit's hits the baseline does not hold: its message's lines, its added lines, its new file names. A line
    the baseline holds as it is (moved within its file, put back) is no new hit."""
    known = list(known)
    hits = [Hit("the commit message", n, rule, digest(line)) for n, line in enumerate(message.split("\n"), 1) for rule in line_rules(line, known)]
    hits += [Hit(path, n, rule, digest(text)) for path, n, text in added for rule in line_rules(text, known)]
    hits += [Hit(name, 0, rule, digest(name)) for name in names for rule in name_rules(name, known)]
    new, _stale = compare(hits, entries)
    return [h for h in new if h.file == "the commit message"] + [h for h in new if h.file != "the commit message"]


def describe(hits: list[Hit], known: Iterable[Known] = (), limit: int = 5) -> str:
    """Plain words naming each hit's file, line and rule, never its text."""
    known = list(known)
    shown = [f"{shown_name(h.file, known)}{', its name' if h.line == 0 else f', line {h.line}'}: {words_for(h.rule, known)} ({h.rule})" for h in hits[:limit]]
    more = f"; and {len(hits) - limit} more" if len(hits) > limit else ""
    return "; ".join(shown) + more


def author_refusal(email: str, who: str = "author") -> str | None:
    if email.strip().lower() != NOREPLY:
        return f"the {who}'s address is not the noreply address decision 566 (b) names (set user.email to it, or --author), so rule (8) refuses it ({who})"
    return None


def refusal(message: str, added, names, emails: Iterable[tuple[str, str]], before: str | None, after: str | None, known: Iterable[Known] = ()) -> str | None:
    """Why one commit is refused, or None: an author or committer other than the noreply address (rule 8), a baseline
    that grew (566 (e)), a hit the baseline does not hold in the message, an added line or a new name."""
    known = list(known)
    for who, email in emails:
        why = author_refusal(email, who)
        if why:
            return why
    held = baseline_entries(after)
    more = grown(baseline_entries(before), held)
    if more:
        return f"it adds {sum(more.values())} entr(ies) to {BASELINE.as_posix()}, which only shrinks (decision 566 (e)): a new entry, a new allowed address or a narrowed pattern goes to the planner chat (baseline)"
    hits = content_hits(message, added, names, held, known)
    if hits:
        return f"it adds what never goes into a public jjcad commit (decision 566): {describe(hits, known)}; take it out (a held line put back as it was is no new hit)"
    return None


# -- what git holds: a commit about to be made, a commit about to be pushed ------------------------------------------------

EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
_DIFF = ("-M", "-U0", "--no-color", "--no-ext-diff", "--no-textconv", "--src-prefix=a/", "--dst-prefix=b/")
_NAMES = ("-M", "--no-textconv", "--name-status", "-z")


def _blob(repo: Path, spec: str) -> str | None:
    """A file's text at ``<rev>:<path>`` or ``:<path>`` (the index), None when it is not there."""
    if subprocess.run(["git", "cat-file", "-e", spec], cwd=repo, capture_output=True).returncode:
        return None
    return _git(repo, "show", spec)


def _blob_bytes(repo: Path, spec: str) -> bytes | None:
    """A blob's bytes at ``<rev>:<path>`` or ``:<path>``, None when it is not there."""
    if subprocess.run(["git", "cat-file", "-e", spec], cwd=repo, capture_output=True).returncode:
        return None
    return _git(repo, "cat-file", "blob", spec, binary=True)


def author_email(repo: Path) -> str:
    """The address the next commit is authored by (git's own reading of its configuration)."""
    ident = _git(repo, "var", "GIT_AUTHOR_IDENT")
    found = re.search(r"<([^>]*)>", ident)
    if not found:
        raise ValueError("git var GIT_AUTHOR_IDENT gave no address")
    return found.group(1)


def staged_content(repo: Path, superset: bool = False) -> tuple[list[tuple[str, int, str]], list[str], str | None, str | None]:
    """A commit about to be made: its added lines and new names against HEAD, and the baseline before and after.
    ``superset``: the command stages files itself (``git add`` before the commit, ``-a``, a pathspec), so the hook,
    which runs before the command, reads every tracked change and every untracked file git does not ignore."""
    has_head = subprocess.run(["git", "rev-parse", "--verify", "--quiet", "HEAD^{commit}"], cwd=repo, capture_output=True).returncode == 0
    base = "HEAD" if has_head else EMPTY_TREE
    where = [] if superset else ["--cached"]
    added = added_lines(_git(repo, "diff", *where, base, *_DIFF))
    status = _git(repo, "diff", *where, base, *_NAMES)
    names = new_names(status)

    def read(name: str) -> bytes | None:
        if superset:
            return (repo / name).read_bytes() if (repo / name).is_file() else None
        return _blob_bytes(repo, ":" + name)

    added += wide_lines(changed_names(status), read)
    if superset:
        for path in [p for p in _git(repo, "ls-files", "-z", "--others", "--exclude-standard").split("\0") if p]:
            data = (repo / path).read_bytes() if (repo / path).is_file() else b""
            names.append(path)
            added += [(path, n, line) for n, line in enumerate(decode(data) or [], 1)]
        file = repo / BASELINE
        after = file.read_text(encoding="utf-8") if file.is_file() else None
    else:
        after = _blob(repo, ":" + BASELINE.as_posix())
    before = _blob(repo, "HEAD:" + BASELINE.as_posix()) if has_head else None
    return added, names, before, after


def commit_content(repo: Path, sha: str) -> dict:
    """A commit about to be pushed: its message, author and committer addresses, added lines and new names against its
    first parent (the empty tree for a root), and the baseline before and after."""
    parents = _git(repo, "rev-list", "--parents", "-n", "1", sha).split()[1:]
    base = parents[0] if parents else EMPTY_TREE
    author, committer = _git(repo, "log", "-1", "--format=%ae%n%ce", sha).split("\n")[:2]
    status = _git(repo, "diff", base, sha, *_NAMES)
    added = added_lines(_git(repo, "diff", base, sha, *_DIFF)) + wide_lines(changed_names(status), lambda name: _blob_bytes(repo, f"{sha}:{name}"))
    return {
        "message": _git(repo, "log", "-1", "--format=%B", sha),
        "author": author,
        "committer": committer,
        "added": added,
        "names": new_names(status),
        "before": _blob(repo, f"{base}:{BASELINE.as_posix()}") if parents else None,
        "after": _blob(repo, f"{sha}:{BASELINE.as_posix()}"),
    }


# -- git's own hooks (the SPEC's amendment (j), decisions 576 and 577) ---------------------------------------------------

HOOKS_DIR = "tools/githooks"  # core.hooksPath as this item sets it, relative to the work tree's root, where git runs hooks
SHIMS = ("pre-commit", "commit-msg", "pre-push")
INSTALL = "python tools/public_guard.py hooks install"
ZERO = "0" * 40


def _top(cwd: Path) -> Path:
    """The work tree's root that holds ``cwd`` (where git runs its hooks)."""
    return Path(_git(cwd, "rev-parse", "--show-toplevel").strip())


def _has_head(repo: Path) -> bool:
    return subprocess.run(["git", "rev-parse", "--verify", "--quiet", "HEAD^{commit}"], cwd=repo, capture_output=True).returncode == 0


def hooks_path(repo: Path) -> str | None:
    """``core.hooksPath`` as git reads it in ``repo`` (every configuration level), None when it is unset."""
    proc = subprocess.run(["git", "config", "--get", "core.hooksPath"], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode == 1:
        return None
    if proc.returncode:
        raise GuardError("git could not read core.hooksPath")
    return proc.stdout.strip()


EXECUTABLE = "100755"  # a shim's mode: git on POSIX skips a hook that is not executable (item-check round 4, row 6)


def _in_hooks(path: str) -> str:
    """A repository path under ``tools/githooks`` as its path there (``sub/pre-commit`` stays apart from ``pre-commit``:
    item M-R33's check round 1, Mr. Hamilton's row 1)."""
    return path.removeprefix(HOOKS_DIR + "/")


def head_blobs(repo: Path) -> dict[str, tuple[str, str]] | None:
    """Every file HEAD holds under ``tools/githooks``, a sub-folder's too, by its path there: its mode and blob id; None
    when HEAD holds no such folder (or there is no HEAD)."""
    if not _has_head(repo):
        return None
    rows = [row for row in _git(repo, "ls-tree", "-r", "-z", "HEAD", HOOKS_DIR + "/").split("\0") if row]
    if not rows:
        return None
    return {_in_hooks(path): (meta.split()[0], meta.split()[2]) for meta, _, path in (row.partition("\t") for row in rows)}


def index_entries(repo: Path) -> dict[str, tuple[str, str]]:
    """Every file the index holds under ``tools/githooks``, a sub-folder's too, by its path there: its mode and blob id,
    the next commit's (what a checkout writes)."""
    rows = [row for row in _git(repo, "ls-files", "-s", "-z", "--", HOOKS_DIR + "/").split("\0") if row]
    return {_in_hooks(row.partition("\t")[2]): (row.split()[0], row.split()[1]) for row in rows}


def hooks_problem(repo: Path, need_head: bool = True) -> str | None:
    """Why git's own hooks are not as decision 576 sets them in ``repo``, or None: ``core.hooksPath`` not reading
    ``tools/githooks``, or a shim not HEAD's, in the index (its staged copy, item M-R33 (c), Mr. Hamilton's G1: a shim
    changed only there is refused before the commit that would carry it) or in the working tree. With ``need_head`` off
    (the Claude hooks' reading, (k)) a HEAD that holds no ``tools/githooks`` is no problem: the hooks came in with this
    item. The value read is never shown."""
    blobs = head_blobs(repo)
    if blobs is None:
        return f"HEAD holds no {HOOKS_DIR}/" if need_head else None
    value = hooks_path(repo)
    if value != HOOKS_DIR:
        return f"core.hooksPath {'is unset' if value is None else 'reads another folder'}, not {HOOKS_DIR}"
    staged = index_entries(repo)
    modes = {name: mode for name, (mode, _blob) in staged.items()}
    for name in SHIMS:
        if name not in blobs:
            return f"HEAD's {HOOKS_DIR} holds no {name}"
        if modes.get(name) != EXECUTABLE:
            return f"{HOOKS_DIR}/{name} is not executable in the index (mode {modes.get(name, 'none')})"
    # the index and HEAD hold the same paths and blobs (a shim's mode is the check above's: executable in the index,
    # which a commit making HEAD's shims executable needs, M-R31's round 4, row 6)
    for name in sorted(set(blobs) | set(staged)):
        if name not in blobs:
            return f"{HOOKS_DIR}/{name} is staged in the index, and HEAD holds no such file"
        if name not in staged or staged[name][1] != blobs[name][1]:
            return f"{HOOKS_DIR}/{name}'s staged copy in the index differs from HEAD's"
    for name, (_mode, blob) in sorted(blobs.items()):
        file = repo / HOOKS_DIR / name
        if not file.is_file() or file.read_bytes() != _git(repo, "cat-file", "blob", blob, binary=True):
            return f"{HOOKS_DIR}/{name} differs from HEAD's"
    return None


def stop_line(why: str) -> str:
    """The STOP line ``hooks check`` and ``tools/session_start.py`` print: the cause and what Dwayne runs."""
    return (
        f"STOP: git's own hooks are not set as decisions 576 and 577 set them ({why}): Dwayne runs `{INSTALL}` in the jjcad folder "
        f"(and puts a changed shim back from HEAD with `git checkout HEAD -- {HOOKS_DIR}`), then the session starts again."
    )


PROOF_RULE = "private-address"  # the rule git's commit-msg hook must refuse the made message by (item M-R33 (e))
HOOK_RUN = (2, 36)  # the first git with `git hook run`


def made_message() -> str:
    """The hooks check's made commit message: a private network address, built from parts at run time, so this file holds
    no literal a rule matches (H8) and the value is one ``git log -S`` finds nowhere (decision 576 (f))."""
    return "P2: the hooks check's made message, never committed, names " + ".".join(("10", "20", "30", "40")) + "\n"


def git_version(repo: Path) -> tuple[int, int]:
    """git's major and minor version (``git version 2.56.1.windows.1`` reads (2, 56)); (0, 0) when it cannot be read."""
    match = re.search(r"(\d+)\.(\d+)", _git(repo, "--version"))
    return (int(match.group(1)), int(match.group(2))) if match else (0, 0)


def hooks_proof(repo: Path, hook_run: bool | None = None) -> tuple[str | None, str]:
    """Item M-R33 (e), Mr. Hamilton's G4: git's own ``commit-msg`` hook, run on a made message holding a private address,
    must refuse it by its rule's name, so the hooks are shown to run, not only to be set. Through ``git hook run
    commit-msg`` where git is 2.36 or later (``hook_run`` None), else through a made commit in a temporary repository
    whose hooks path is this repository's ``tools/githooks``. Returns (why the proof failed, or None; how it ran). The
    hook's output is never shown: it is read for the rule's name alone."""
    hook_run = git_version(repo) >= HOOK_RUN if hook_run is None else hook_run
    with tempfile.TemporaryDirectory(prefix="jjcad-hooks-proof-") as tmp:
        message = Path(tmp) / "COMMIT_EDITMSG"
        message.write_text(made_message(), encoding="utf-8")
        if hook_run:
            how = "`git hook run commit-msg`"
            done = subprocess.run(["git", "hook", "run", "commit-msg", "--", str(message)], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
        else:
            how = "a made commit in a temporary repository with this folder's hooks"
            work = Path(tmp) / "proof"
            subprocess.run(["git", "init", "-q", str(work)], capture_output=True, check=True)
            for key, value in (("user.name", "JJ CAD hooks check"), ("user.email", NOREPLY), ("core.hooksPath", (repo / HOOKS_DIR).as_posix())):
                subprocess.run(["git", "config", key, value], cwd=work, capture_output=True, check=True)
            done = subprocess.run(["git", "commit", "-q", "--allow-empty", "-F", str(message)], cwd=work, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode == 0:
        return f"git's commit-msg hook, run by {how}, let a made message holding a private address through", how
    if f"({PROOF_RULE})" not in done.stderr:
        # the rule it did refuse by (a rule's name holds no value; item M-R33's check round 1, the reviewer's note 9)
        rules = re.findall(r"\(([a-z][a-z-]*)\)", done.stderr)
        seen = f"by the rule {rules[-1]}" if rules else "with no rule named"
        return f"git's commit-msg hook, run by {how}, refused it (exit {done.returncode}) {seen}, not by the rule {PROOF_RULE}", how
    return None, how


def install(repo: Path) -> str:
    """Sets ``core.hooksPath`` to ``tools/githooks`` in the repository's own configuration (``--local``); a second run
    changes nothing. Returns what it did, in plain words."""
    proc = subprocess.run(["git", "config", "--local", "--get", "core.hooksPath"], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode not in (0, 1):
        raise GuardError("git could not read the repository's own core.hooksPath")
    before = proc.stdout.strip() if proc.returncode == 0 else None
    if before == HOOKS_DIR:
        return f"core.hooksPath already reads {HOOKS_DIR} in this repository's own configuration: nothing changed"
    subprocess.run(["git", "config", "--local", "core.hooksPath", HOOKS_DIR], cwd=repo, capture_output=True, check=True)
    return f"set core.hooksPath to {HOOKS_DIR} in this repository's own configuration (it {'was unset' if before is None else 'read another folder'} there)"


def remote_tips(repo: Path, where: str) -> list[str]:
    """The heads and tags ``git ls-remote`` reads at ``where`` (the push's URL, or a remote's name), each sha the local
    object store holds; a sha it does not hold is left out, so the commits below it are read (decision 577, F5)."""
    rows = _git(repo, "ls-remote", "--heads", "--tags", where).splitlines()
    shas = sorted({row.split("\t", 1)[0].strip() for row in rows if row.strip()})
    if not shas:
        return []
    proc = subprocess.run(["git", "cat-file", "--batch-check=%(objectname)"], cwd=repo, input="\n".join(shas) + "\n", capture_output=True, text=True, check=True)
    return [line.strip() for line in proc.stdout.splitlines() if line.strip() and not line.rstrip().endswith(" missing")]


def pushed_commits(repo: Path, sha: str, tips: Iterable[str]) -> list[str]:
    """The commits a push of ``sha`` sends that no tip holds, oldest first (``git rev-list <sha> --not <tips>``)."""
    stdin = sha + "\n" + "".join(f"^{tip}\n" for tip in tips)
    proc = subprocess.run(["git", "rev-list", "--reverse", "--stdin"], cwd=repo, input=stdin, capture_output=True, text=True, check=True)
    return proc.stdout.split()


def _record_name(ref: str) -> bool:
    name = ref.removeprefix("refs/heads/").lower()
    return name in {r.lower() for r in RECORD_REFS}


def hook_pre_commit(repo: Path, known: Iterable[Known]) -> str | None:
    """``pre-commit``: the staged diff's added lines and names (git sets ``GIT_INDEX_FILE`` for ``-a`` and a pathspec),
    the author's address (git exports ``--author`` to the hook) and the baseline."""
    added, names, before, after = staged_content(repo)
    return refusal("", added, names, [("author", author_email(repo))], before, after, known)


def hook_commit_msg(path: Path, known: Iterable[Known]) -> str | None:
    """``commit-msg``: the message file git gives the hook, read whole (a message that is not text is refused)."""
    lines = decode(path.read_bytes())
    if lines is None:
        raise GuardError("the message file is not text the guard can read")
    return refusal("\n".join(lines), [], [], [], None, None, known)


def hook_pre_push(repo: Path, url: str, lines: Iterable[str], known: Iterable[Known]) -> str | None:
    """``pre-push``: each line git gives (local ref, local sha, remote ref, remote sha). Refused: a records name on either
    side (``refs/heads/`` dropped, case ignored), a deletion (an all-zero local sha: Dwayne deletes on github.com), a
    remote ref outside ``refs/heads/`` (a tag, a note), and each commit ``git ls-remote`` shows the remote not to hold
    that the guard refuses (decision 577, F5 and F6)."""
    known = list(known)
    tips: list[str] | None = None
    for line in lines:
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 4:
            raise GuardError("a line git gave the pre-push hook that the guard cannot read")
        local_ref, local_sha, remote_ref, _remote_sha = parts
        if _record_name(local_ref) or _record_name(remote_ref):
            return "it pushes a records branch, which stays in the private records repository and never goes to jjcad (decision 566, rule 1) (record-ref)"
        if set(local_sha) == {"0"}:
            return "it deletes a ref on the remote, which Dwayne does on github.com if it is meant (decision 567 (c)) (deletion)"
        if not remote_ref.startswith("refs/heads/"):
            return "it pushes to a ref outside refs/heads/ (a tag, a note or another kind), whose objects the guard does not read: Dwayne pushes it by hand if it is meant (remote-ref)"
        if tips is None:
            tips = remote_tips(repo, url)
        for commit in pushed_commits(repo, local_sha, tips):
            info = commit_content(repo, commit)
            emails = [("author", info["author"]), ("committer", info["committer"])]
            why = refusal(info["message"], info["added"], info["names"], emails, info["before"], info["after"], known)
            if why:
                return f"{commit[:7]} is refused: {why}"
    return None


def run_hook(name: str, args: list[str], stdin: Iterable[str] = ()) -> int:
    """The entry point a shim runs: 0 to let git go on, 1 on a refusal or on any error (fail closed). A refusal names
    its rule; an error names its kind, never a value."""
    kind = "push" if name == "pre-push" else "commit"
    try:
        repo = _top(Path.cwd())
        known = known_values(deny=repo / DENY_FILE)
        if name == "pre-commit":
            why = hook_pre_commit(repo, known)
        elif name == "commit-msg":
            why = hook_commit_msg(Path(args[0]), known)
        elif name == "pre-push":
            why = hook_pre_push(repo, args[1], stdin, known)
        else:
            raise GuardError(f"no hook named {name}")
    except Exception as exc:  # noqa: BLE001 - a commit or a push the guard cannot check is refused (decision 566 (b))
        what = str(exc) if isinstance(exc, GuardError) else type(exc).__name__  # the guard's own errors hold no value
        print(f"public_guard ({name}): the guard could not check this {kind} ({what}), so git's hook refuses it (decision 566 (b)) (guard-error)", file=sys.stderr)
        return 1
    if why:
        print(f"public_guard ({name}): git's hook refuses this {kind}: {why}.", file=sys.stderr)
        return 1
    return 0


# -- the command line ----------------------------------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="public_guard.py", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan", help="the tree's hits the baseline does not hold, and its stale entries")
    scan.add_argument("--known", action="store_true", help="also the machine's known values (named by rule, never shown)")
    sub.add_parser("prune", help="drop the baseline's entries whose line is gone")
    hooks = sub.add_parser("hooks", help="git's own hooks: install sets core.hooksPath once; check is every setup's")
    hooks.add_argument("action", choices=("install", "check"))
    hook = sub.add_parser("hook", help="the entry point tools/githooks' shims run")
    hook.add_argument("name", choices=SHIMS)
    hook.add_argument("args", nargs="*")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if args.command == "hook":
        return run_hook(args.name, args.args, sys.stdin.read().splitlines() if args.name == "pre-push" else ())
    if args.command == "hooks":
        how = ""
        try:
            if args.action == "install":
                print(f"public_guard: {install(REPO)}")
            why = hooks_problem(REPO)
            if not why:  # item M-R33 (e): set, and shown to run
                why, how = hooks_proof(REPO)
        except Exception as exc:  # noqa: BLE001 - a check that cannot run is a stop
            why = str(exc) if isinstance(exc, GuardError) else f"the check failed ({type(exc).__name__})"
        if why:
            print(stop_line(why))
            return 1
        print(
            f"public_guard: git's own hooks are set: core.hooksPath reads {HOOKS_DIR} and its shims ({', '.join(SHIMS)}) are HEAD's; "
            f"git's commit-msg hook, run by {how} on a made message holding a private address, refused it by its rule ({PROOF_RULE})"
        )
        return 0
    if args.command == "prune":
        dropped, kept = prune(REPO)
        print(f"public_guard: {dropped} entr(ies) whose line is gone dropped; {kept} kept")
        return 0
    known = known_values(deny=REPO / DENY_FILE) if args.known else []
    hits = scan_tree(REPO, known)
    new, stale = compare(hits, load_baseline(REPO))
    for hit in new:
        print(f"{shown_name(hit.file, known)}:{hit.line}: {words_for(hit.rule, known)} ({hit.rule})")
    print(
        f"public_guard: {len(hits)} hit(s) in {len(tree_files(REPO))} file(s), {len(new)} not in the baseline, {sum(stale.values())} stale entr(ies)"
        + (f"; known values: {len(known)} rule(s), the deny file {deny_count(REPO)} line(s)" if known else "")
    )
    return 1 if new or stale else 0


if __name__ == "__main__":
    sys.exit(main())
