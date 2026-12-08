"""The public-repo guard (item M-R31, decisions 566 and 575): each rule refuses a made line or file name and lets its
near misses through; a commit message is read as its lines are; the machine's known values are refused and never
shown; the baseline holds the tree's hits, only shrinks and holds no line's text; HEAD's author is the noreply address.

Every refused input is built from parts at run time (H8): this file holds no literal a rule matches, and the tree
test below reads this file too.
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))

import public_guard as pg  # noqa: E402

AT = "@"


def rules(text: str, known=()) -> list[str]:
    return pg.line_rules(text, known)


# -- each rule refuses a made line and lets its near misses through ------------------------------------------------------

MADE = [
    ("private-key", "-----BEGIN " + "RSA PRIVATE" + " KEY-----"),
    ("private-key", "-----BEGIN " + "OPENSSH PRIVATE" + " KEY-----"),
    ("token", "export GH_TOKEN=" + "gh" + "p_" + "A1b2" * 9),
    ("token", "token: " + "gh" + "s_" + "Z9" * 18),
    ("token", "github" + "_pat_" + "11ABCDEFG0" * 3),
    ("token", "key = " + "sk-" + "ant-" + "api03-" + "x" * 30),
    ("token", "AK" + "IA" + "ABCDEFGHIJKLMNOP"),
    ("token", "AI" + "za" + "SyA" + "b" * 32),
    ("token", "xo" + "xb-" + "1234567890-abc"),
    ("token", "gl" + "pat-" + "c" * 20),
    ("token", "h" + "f_" + "d" * 34),
    ("password", "pass" + "word=hunter2"),
    ("password", "PASS" + "PHRASE = 'x1y2z3'"),
    ("private-address", "a made address " + "10" + ".20.30.40 answered"),
    ("private-address", "172.20" + ".0.5"),
    ("private-address", "ping " + "192" + ".168.1.1."),
    ("private-address", "169" + ".254.10.20"),
    ("mac-address", "ether " + "02:4a:6b:" + "7c:8d:9e"),
    ("mac-address", "02-4A-6B-" + "7C-8D-9E"),
    ("host-name", "the PC " + "DESKTOP" + "-AB12CD3"),
    ("host-name", "desktop" + "-ab12cd3.local"),
    ("shell-prompt", "user" + AT + "box:~$ ls"),
    ("ssh-file", "cat keys/" + "authorized" + "_keys"),
    ("ssh-file", "/etc/ssh/" + "sshd" + "_config.d/10-keys.conf"),
    ("ssh-file", "sudo " + "uf" + "w allow 22/tcp"),
    ("ssh-file", "C:\\Users\\someone\\" + ".ssh\\id_key.pub"),
    ("ssh-file", "~/" + ".ssh/config"),
    ("email", "write to someone" + AT + "mail.invalid"),
    ("email", "<First.Last" + AT + "post.mail.invalid>"),
    ("phone", "call " + "555" + "-123-4567"),
    ("phone", "(555) 123" + "-4567"),
    ("phone", "+1 555 123" + " 4567"),
    ("phone", "+44 20" + " 7946 0958"),
    # item-check round 1 (Mr. Hamilton's row 13, the reviewer's note 17): the widened shapes
    ("private-key", "-----BEGIN " + "PGP PRIVATE" + " KEY BLOCK-----"),
    ("token", "pypi-" + "AgEIcHlwaS5vcmc" + "x" * 50),
    ("token", "gl" + "pat-" + "c" * 26),
    ("token", "gh" + "o_" + "Z9" * 20),
    ("phone", "call 555 123" + " 4567"),
]


@pytest.mark.parametrize("rule, text", MADE, ids=[f"{r}-{n}" for n, (r, _t) in enumerate(MADE)])
def test_each_rule_refuses_a_made_line(rule, text):
    assert rule in rules(text), f"{rule} did not refuse its made line"


NEAR_MISSES = [
    "conn = socket.create_connection(('93.184.216.34', 443))  # a public address in a code sample",
    "cadquery-ocp 8.0.1.1.0",
    "the loopback 127.0.0.1 and 0.0.0.0",
    "run 1279 (48032818939), attempt 1",
    "an epoch second: 1765190400",
    "sha256 " + "9f" * 32,
    'text = "\\n@pytest.fixture"',
    "ghs_count = 3; github_pat_ and sk-ant- are named, not held",
    "someone" + AT + "example.com and noreply" + AT + "anthropic.com",
    pg.NOREPLY,
    "Co-Authored-By: Claude Opus 5.5 <noreply" + AT + "anthropic.com>",
    "password=None; if password == other: pass; `password=` and `passphrase=` are the rule's words",
    "a fingerprint " + ":".join(["ab"] * 20),
    "DESKTOP- names and DESKTOP-AB12CD34 (eight)",
    "git log 2026-12-08 12:24:31 on 10.0.0 and 1.10.0.1.2",
    "@pytest.fixture",
    "a = b @ c.T",
]


@pytest.mark.parametrize("text", NEAR_MISSES)
def test_a_near_miss_passes(text):
    assert rules(text) == []


MADE_NAMES = [
    ("record-file", "docs/research/team/notes.md"),
    ("record-file", "docs/research/team-out/brief.md"),
    ("record-file", "REVIEW-HANDOFF-2026.md"),
    ("record-file", "docs/research/planner-file-pp60.md"),
    ("record-file", "docs/research/planner-decisions-2026-11-29.md"),
    ("record-file", "hamilton-log-2026-12-08.md"),
    ("record-file", "docs/research/lincoln-handoff.md"),
    ("record-file", "research-handoff.md"),
    ("record-file", "secure-boot-dump.txt"),
    ("credential-file", ".env"),
    ("credential-file", "config/prod.env"),
    ("credential-file", "server.pem"),
    ("credential-file", "signing.key"),
    ("credential-file", "cert.pfx"),
    ("credential-file", "keys/id_" + "ed25519.pub"),
    ("credential-file", "id_" + "rsa"),
    ("credential-file", ".claude/settings" + ".local.json"),
    ("credential-file", ".env" + ".local"),
    ("credential-file", "keys/server" + ".ppk"),
    ("credential-file", ".git-" + "credentials"),
    ("credential-file", ".ne" + "trc"),
    ("credential-file", ".py" + "pirc"),
    ("credential-file", "config/credentials" + ".json"),
]


@pytest.mark.parametrize("rule, name", MADE_NAMES)
def test_each_name_rule_refuses_a_made_name(rule, name):
    assert rule in pg.path_rules(name)


@pytest.mark.parametrize("name", ["docs/progress/handoff.md", "docs/HANDOFF.md", "docs/research/team.md", "tools/env.py", ".claude/settings.json", "keys.md"])
def test_a_near_miss_name_passes(name):
    assert pg.path_rules(name) == []


# -- a commit's message ---------------------------------------------------------------------------------------------------


def test_a_message_holding_a_private_address_is_refused_and_the_trailer_passes():
    trailer = "Co-Authored-By: Claude Opus 5.5 <noreply" + AT + "anthropic.com>"
    bad = "P2.5: the router\n\nIt answers at " + "192" + ".168.0.10.\n\n" + trailer + "\n"
    hits = pg.content_hits(bad, [], [], Counter())
    assert [(h.file, h.line, h.rule) for h in hits] == [("the commit message", 3, "private-address")]
    assert pg.content_hits("P2.5: a change\n\nThe body.\n\n" + trailer + "\n", [], [], Counter()) == []


def test_added_lines_and_new_names_are_read_from_a_diff():
    diff = "\n".join(
        [
            "diff --git a/docs/a.md b/docs/a.md",
            "--- a/docs/a.md",
            "+++ b/docs/a.md",
            "@@ -3,0 +4,2 @@ heading",
            "+kept",
            "+the box at " + "10" + ".1.2.3",
            "diff --git a/old.md b/docs/new.md",
            "similarity index 90%",
            "rename from old.md",
            "rename to docs/new.md",
            "--- a/old.md",
            "+++ b/docs/new.md",
            "@@ -7 +7 @@",
            "-x",
            "+y",
        ]
    )
    assert pg.added_lines(diff) == [("docs/a.md", 4, "kept"), ("docs/a.md", 5, "the box at " + "10" + ".1.2.3"), ("docs/new.md", 7, "y")]
    status = "\0".join(["M", "docs/a.md", "A", "server.pem", "R090", "old.md", "docs/new.md", ""])
    assert pg.new_names(status) == ["server.pem", "docs/new.md"]
    hits = pg.content_hits("P2.5: x", pg.added_lines(diff), pg.new_names(status), Counter())
    assert [(h.file, h.line, h.rule) for h in hits] == [("docs/a.md", 5, "private-address"), ("server.pem", 0, "credential-file")]


def test_an_added_line_that_starts_with_two_pluses_is_an_added_line():
    """Item-check round 1 (Mr. Hamilton's row 1, the reviewer's row 3): an added "++ note" shows in the diff as a row
    starting "+++ ", which the first reader took for a file's header, dropping every later added line of that file."""
    token = "gh" + "p_" + "Q7" * 18
    diff = "\n".join(
        [
            "diff --git a/c.md b/c.md",
            "new file mode 100644",
            "index 0000000..1111111",
            "--- /dev/null",
            "+++ b/c.md",
            "@@ -0,0 +1,3 @@",
            "+x",
            "+++ note",
            "+the key " + token,
            "diff --git a/d.md b/d.md",
            "--- a/d.md",
            "+++ b/d.md",
            "@@ -1 +1 @@",
            "--- an old line that starts with two dashes",
            "+y",
        ]
    )
    assert pg.added_lines(diff) == [("c.md", 1, "x"), ("c.md", 2, "++ note"), ("c.md", 3, "the key " + token), ("d.md", 1, "y")]


def test_a_utf16_file_is_read_as_text_by_the_scan_and_by_both_readers(tmp_path):
    """Item-check round 1 (Mr. Hamilton's row 9): PowerShell 5.1's > writes UTF-16 with a byte-order mark, which git
    reads as binary, so its lines were never read."""
    repo = _repo(tmp_path)
    (repo / "a.md").write_text("one\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "P2.5: a"], cwd=repo, check=True)
    (repo / "out.txt").write_bytes(("ipconfig\r\nIPv4 Address: " + "192" + ".168.7.9\r\n").encode("utf-16"))
    want = ("out.txt", 2, "private-address")
    assert want in [(h.file, h.line, h.rule) for h in pg.scan_tree(repo)]
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    added, _names, _before, _after = pg.staged_content(repo)
    assert [(f, n) for f, n, text in added if pg.line_rules(text)] == [("out.txt", 2)], added
    subprocess.run(["git", "commit", "-q", "-m", "P2.5: out"], cwd=repo, check=True)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()
    assert [(f, n) for f, n, text in pg.commit_content(repo, sha)["added"] if pg.line_rules(text)] == [("out.txt", 2)]


def test_a_file_name_is_read_by_the_line_rules_and_known_values_and_withheld_from_the_refusal():
    """Item-check round 1 (the reviewer's row 5, Mr. Hamilton's row 10): a name is published as its file is."""
    host = "BOX" + "-7Q2"
    known = pg.known_values({"host": host, "addresses": []}, None)
    named = "logs/" + "DESKTOP" + "-AB12CD3" + ".txt"
    hits = pg.content_hits("P2.5: x", [], [named, f"notes/{host.lower()}.md", "docs/plain.md"], Counter(), known)
    assert [(h.line, h.rule) for h in hits] == [(0, "host-name"), (0, "known-host")]
    shown = pg.describe(hits + [pg.Hit(named, 3, "email", "0" * 16)], known)
    assert shown.count("a file in logs whose name is withheld") == 2 and "a file in notes whose name is withheld" in shown, shown
    assert "AB12CD3" not in shown.upper() and host.lower() not in shown.lower(), shown


def test_the_deny_file_is_read_with_a_byte_order_mark_or_as_utf16_and_other_bytes_refuse_plainly(tmp_path):
    """Item-check round 1 (Mr. Hamilton's row 11): PowerShell writes a byte-order mark, which hid the first word."""
    word = "Rose" + "bud"
    deny = tmp_path / "public-deny.txt"
    for data in (("﻿" + word + "\n").encode("utf-8"), (word + "\r\n").encode("utf-16")):
        deny.write_bytes(data)
        known = pg.known_values({"host": "", "addresses": []}, deny)
        assert [k.name for k in known] == ["known-word"] and known[0].pattern.search(f"the {word} sled"), data
    for data in (b"\x80\x81 not text", (word + "\r\n").encode("utf-16-le")):  # round 2, note 14: UTF-16 with no mark
        deny.write_bytes(data)
        with pytest.raises(pg.GuardError, match="public-deny.txt is neither UTF-8 nor UTF-16 text"):
            pg.known_values({"host": "", "addresses": []}, deny)


def test_a_quoted_diff_header_refuses_rather_than_drops_its_lines():
    """Round 2 (Mr. Hamilton's note 11): a name git quotes gives a header not of the form +++ b/."""
    diff = "\n".join(['diff --git "a/we\\"ird.md" "b/we\\"ird.md"', "--- /dev/null", '+++ "b/we\\"ird.md"', "@@ -0,0 +1 @@", "+x"])
    with pytest.raises(pg.GuardError, match="a diff header the guard cannot read"):
        pg.added_lines(diff)
    assert pg.added_lines("\n".join(["diff --git a/x.md b/x.md", "deleted file mode 100644", "--- a/x.md", "+++ /dev/null", "@@ -1 +0,0 @@", "-x"])) == []


# -- known values (decision 575) ------------------------------------------------------------------------------------------


def test_a_made_report_passes_with_the_machines_own_known_values():
    """The WHERE YOU RUN lines, the usage line's transcript path and the noreply address: the repository's path and
    the home folder are public by decision (575), so the guard loaded with this machine's own values lets them
    through; with the user name put back on the list it would refuse every report."""
    known = pg.known_values(deny=None)
    transcript = Path.home() / ".claude" / "projects" / "C--Users-x-Documents-jjcad" / "0f1e2d3c-4b5a-6978-8796-a5b4c3d2e1f0.jsonl"
    report = [
        "# Session PP60's report: claude-opus-5-5 at effort xhigh, as get_session read it",
        f"pwd: {REPO}",
        "platform: Windows-11-10.0.26300-SP0",
        "git remote -v: origin https://github.com/dwaynechristopher73/jjcad.git (fetch)",
        f"git worktree list: {REPO.as_posix()}  4c202db8 [phase-2-5]",
        f"usage: 123,623 tokens, 12 percent of the window (python tools/usage_report.py, transcript {transcript})",
        f"Author: Dwayne Christopher <{pg.NOREPLY}>",
    ]
    hits = [(n, rule) for n, line in enumerate(report, 1) for rule in pg.line_rules(line, known)]
    assert hits == [], f"a report line is refused: {hits}"


def test_a_known_value_from_a_made_record_is_refused_and_never_shown(tmp_path):
    host, address, word = "BOX" + "-7Q2", "203.0.113." + "77", "Rose" + "bud"
    deny = tmp_path / "public-deny.txt"
    deny.write_text(f"# a comment\n\n{word}\n", encoding="utf-8")
    known = pg.known_values({"host": host, "addresses": ["127.0.0.1", address]}, deny)
    assert sorted(k.name for k in known) == ["known-address", "known-host", "known-word"]
    lines = [
        ("a.md", 1, f"ssh into {host.lower()} now"),
        ("a.md", 2, f"it answered at {address}."),
        ("a.md", 3, f"the {word} sled"),
        ("a.md", 4, f"the {word.lower()} sled, {address}1"),
    ]
    hits = pg.content_hits("P2.5: x", lines, [], Counter(), known)
    assert [(h.line, h.rule) for h in hits] == [(1, "known-host"), (2, "known-address"), (3, "known-word")]
    shown = pg.describe(hits, known) + repr(hits)
    for value in (host, host.lower(), address, word):
        assert value not in shown, "a refusal shows a known value"


def test_the_deny_files_line_count_is_reported_never_its_lines(tmp_path):
    (tmp_path / ".gate").mkdir()
    (tmp_path / pg.DENY_FILE).write_text("# note\nalpha\n\nbeta\n", encoding="utf-8")
    assert pg.deny_count(tmp_path) == 2


# -- the baseline (decision 566 (e)) --------------------------------------------------------------------------------------


def _repo(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    for key, value in (("user.name", "Test"), ("user.email", pg.NOREPLY)):
        subprocess.run(["git", "-C", str(tmp_path), "config", key, value], check=True)
    return tmp_path


def test_the_baseline_holds_hits_refuses_a_new_one_and_drops_a_gone_line(tmp_path):
    repo = _repo(tmp_path)
    held = "a made old address " + "10" + ".99.88.77"
    (repo / "notes.md").write_text(f"one\n{held}\nthree\n", encoding="utf-8")
    hits = pg.scan_tree(repo)
    (repo / pg.BASELINE).parent.mkdir(parents=True)
    (repo / pg.BASELINE).write_text(pg.baseline_text(Counter((h.file, h.rule, h.digest) for h in hits)), encoding="utf-8")
    assert held not in (repo / pg.BASELINE).read_text(encoding="utf-8"), "the baseline holds a line's text"
    assert pg.compare(pg.scan_tree(repo), pg.load_baseline(repo)) == ([], Counter())
    (repo / "notes.md").write_text(f"one\n{held}\nthree\nmail someone" + AT + "mail.invalid\n", encoding="utf-8")
    new, stale = pg.compare(pg.scan_tree(repo), pg.load_baseline(repo))
    assert [(h.file, h.line, h.rule) for h in new] == [("notes.md", 4, "email")] and not stale
    (repo / "notes.md").write_text("one\nthree\n", encoding="utf-8")
    assert pg.prune(repo) == (1, 0)
    assert pg.load_baseline(repo) == Counter()
    assert pg.prune(repo) == (0, 0)


def test_a_grown_baseline_is_found():
    before = Counter({("a.md", "email", "0" * 16): 1})
    assert pg.grown(before, Counter()) == Counter()
    assert pg.grown(before, before) == Counter()
    assert pg.grown(before, before + Counter({("a.md", "email", "0" * 16): 1})) == Counter({("a.md", "email", "0" * 16): 1})
    assert pg.grown(Counter(), Counter({("b.md", "phone", "1" * 16): 1})) == Counter({("b.md", "phone", "1" * 16): 1})


def test_the_trees_hits_are_the_baselines_and_it_holds_no_line_text():
    """(d): the tracked tree read with the generic rules alone (no known values in CI) holds no hit the baseline does
    not, and no entry whose line is gone; the baseline file holds hashes, never a hit line's text."""
    hits = pg.scan_tree(REPO)
    new, stale = pg.compare(hits, pg.load_baseline(REPO))
    assert not new, "hits the baseline does not hold (decision 566): " + pg.describe(new, limit=20)
    assert not stale, f"{sum(stale.values())} baseline entr(ies) whose line is gone: run python tools/public_guard.py prune"
    text = (REPO / pg.BASELINE).read_text(encoding="utf-8")
    data = json.loads(text)
    assert all(set(e) == {"file", "rule", "hash"} and len(e["hash"]) == 16 for e in data["hits"])
    for hit in hits:
        if hit.line:
            line = (pg.decode((REPO / hit.file).read_bytes()) or [""] * hit.line)[hit.line - 1].strip()  # UTF-16 too (round 2, note 16)
            assert line not in text, f"the baseline holds the text of {hit.file} line {hit.line}"


def test_heads_author_is_the_noreply_address():
    email = subprocess.run(["git", "log", "-1", "--format=%ae", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
    assert email == pg.NOREPLY, "HEAD's author is not the noreply address (decision 566 (b), rule 8)"
