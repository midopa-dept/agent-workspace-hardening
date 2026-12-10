"""Unit tests for seatbelt/make_profile.py, broker/broker.py and audit/ledger.py.

    python3 -W error::ResourceWarning -I -m unittest discover -s tests
Standard library only (Python 3.11+). The tests do not call sandbox-exec (macOS-only, cannot nest);
seatbelt/selftest.py measures a real profile on a Mac. Each "regression" test names the review finding it covers.
"""
import datetime as dt
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def load(rel, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, rel))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def read(path, mode="r"):
    with open(path, mode) as f:
        return f.read()


def put(path, data, mode="w"):
    with open(path, mode) as f:
        f.write(data)


MP = load("seatbelt/make_profile.py", "make_profile")
BR = load("broker/broker.py", "broker")
LG = load("audit/ledger.py", "ledger")
EXAMPLE = os.path.join(ROOT, "managed-settings/managed-settings.example.json")
EXAMPLE_ARGS = ["--settings", EXAMPLE, "--home", "/Users/YOU",
                "--write", "/path/to/workspace/audits", "--write", "/path/to/scratch", "--write", "/Users/YOU/.agent-state",
                "--write", "/Users/YOU/Library/Keychains", "--protect", "/path/to/workspace/.git",
                "--extra-deny", "~/.config/agent-tokens", "--extra-deny", "~/.claude", "--extra-deny", "/path/to/canary"]


class Tmp(unittest.TestCase):
    def setUp(self):
        self.t = os.path.realpath(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.t, ignore_errors=True)


class ProfileTest(Tmp):
    def test_example_is_generated(self):
        out = os.path.join(self.t, "agent.sb")
        MP.main(EXAMPLE_ARGS + ["-o", out])
        self.assertEqual(read(out), read(os.path.join(ROOT, "seatbelt/agent.sb.example")))

    def test_every_deny_read_is_covered(self):
        with open(EXAMPLE) as f:
            deny = json.load(f)["sandbox"]["filesystem"]["denyRead"]
        sb, n = MP.build(deny, "/Users/YOU", ["/w"])
        for p in deny:
            self.assertIn('(subpath "%s")' % MP.expand(p, "/Users/YOU"), sb)
        self.assertEqual(n, len(deny))  # ~/Library counted once (its own deny line)

    def test_order_write_deny_allow_protect(self):
        sb, _ = MP.build(["~/.ssh"], "/H", ["/w"], protect=["/w/.git"])
        self.assertLess(sb.index("(deny file-write*)"), sb.index("(allow file-write*"))
        self.assertLess(sb.index("(allow file-write*"), sb.index('(deny file-write* (subpath "/w/.git"))'))

    def test_globs_and_env(self):
        sb, _ = MP.build(["**/.env", "/data/runs/held-out.*"], "/H", [])
        self.assertIn('(regex #"/\\.env$")', sb)
        self.assertIn('(regex #"^/data/runs/held-out\\.[^/]*(/|$)")', sb)
        with self.assertRaises(ValueError):
            MP.build(["/a/*/b"], "/H", [])

    def test_regression_bad_chars_checked_before_glob(self):  # finding 8
        for p in ['/a"b', '/a"b*', "/a\\b*", "/a\nb", "/a\rb*", "/a\0b"]:
            with self.assertRaises(ValueError, msg=repr(p)):
                MP.build([p], "/H", [])
        for home in ['/H"', "relative", "/H\n"]:
            with self.assertRaises(ValueError):
                MP.build([], home, [])

    def test_regression_regex_escape(self):  # finding 8
        sb, _ = MP.build(["/d/a[b]+(c)|d^$.e-f*"], "/H", [])
        self.assertIn('(regex #"^/d/a\\[b\\]\\+\\(c\\)\\|d\\^\\$\\.e-f[^/]*(/|$)")', sb)

    def test_regression_extra_deny_after_library_exceptions(self):  # finding 8
        sb, n = MP.build(["~/Library"], "/H", [], extra_deny=["~/Library/Keychains/secret"])
        allow = sb.index("(allow file-read-data")
        extra = sb.index('(subpath "/H/Library/Keychains/secret")')
        self.assertLess(allow, extra)
        self.assertEqual(n, 2)

    def test_regression_tilde_user_not_expanded(self):  # finding 8
        self.assertEqual(MP.expand("~", "/H"), "/H")
        self.assertEqual(MP.expand("~/x", "/H"), "/H/x")
        self.assertEqual(MP.expand("~other/x", "/H"), "~other/x")


class FakeRun:
    def __init__(self):
        self.calls = []

    def __call__(self, argv, **k):
        self.calls.append(argv)
        args = argv[3:] if argv[1:3] == ["-c", "core.hooksPath=/dev/null"] else argv
        out = ""
        if args[:2] == ["remote", "get-url"]:
            out = "https://git.example.org/team/ws.git\n"
        elif args[:1] == ["clone"]:
            os.makedirs(os.path.join(args[-1], ".git"))
        elif args[:2] == ["diff", "--cached"]:
            out = "audits/a.toml\n"
        elif args[:1] == ["rev-parse"]:
            out = "abc1234\n"
        return subprocess.CompletedProcess(argv, 0, out, "")


class BrokerTest(Tmp):
    def mk(self):
        repo = os.path.join(self.t, "repo"); os.makedirs(repo + "/audits")
        spool = os.path.join(self.t, "spool"); os.makedirs(spool + "/done")
        self.run_ = FakeRun()
        b = BR.Broker(spool, repo, os.path.join(self.t, "clone"), "https://git.example.org/team/", "/bin/notify",
                      trailer="Auditor: test-auditor", git="git", run=self.run_)
        return b, repo, spool

    def test_parse(self):
        self.assertEqual(BR.parse(b'{"verb":"notify"}'), {"verb": "notify"})
        for raw in (b'{"verb":"rm"}', b'{"verb":"notify","x":1}', b'{"verb":"audit-push","files":["../x.toml"]}',
                    b'{"verb":"audit-push","files":["audits/a.sh"]}', b'{"verb":"audit-push","files":["audits/a.toml","audits/a.toml"]}',
                    b'not json'):
            with self.assertRaises(BR.Bad):
                BR.parse(raw)

    def test_regression_trailing_newline_refused(self):  # finding 7
        with self.assertRaises(BR.Bad):
            BR.parse(json.dumps({"verb": "audit-push", "files": ["audits/a.toml\n"]}).encode())
        self.assertIsNone(BR.ID_RE.fullmatch("r1.json\n"))

    def test_audit_push(self):
        b, repo, _ = self.mk()
        put(repo + "/audits/a.toml", "verdict = 'PASS'\n")
        self.assertEqual(b.audit_push(["audits/a.toml"]), "abc1234")
        flat = [c[3:] for c in self.run_.calls]
        self.assertIn(["add", "-f", "--", "audits/a.toml"], flat)
        self.assertTrue(any(c[:1] == ["commit"] and c[-1].endswith("Auditor: test-auditor") for c in flat))
        self.assertIn(["push", "--quiet", "origin", "HEAD:main"], flat)
        self.assertTrue(all(c[1:3] == ["-c", "core.hooksPath=/dev/null"] for c in self.run_.calls))
        self.assertEqual(read(os.path.join(self.t, "clone/audits/a.toml")), "verdict = 'PASS'\n")

    def test_refuses_links_and_nul(self):
        b, repo, _ = self.mk()
        put(repo + "/audits/nul.toml", b"a\0b", "wb")
        os.symlink("/etc/hosts", repo + "/audits/link.toml")
        for f in ("audits/nul.toml", "audits/link.toml"):
            with self.assertRaises(BR.Bad):
                b.audit_push([f])
        outside = os.path.join(self.t, "outside"); os.makedirs(outside); put(outside + "/s.toml", "secret\n")
        shutil.rmtree(repo + "/audits"); os.symlink(outside, repo + "/audits")
        with self.assertRaises(BR.Bad):
            b.audit_push(["audits/s.toml"])

    def test_regression_clone_audits_link_refused(self):  # finding 5
        b, repo, _ = self.mk()
        put(repo + "/audits/a.toml", "x = 1\n")
        clone = os.path.join(self.t, "clone"); os.makedirs(clone + "/.git")
        elsewhere = os.path.join(self.t, "elsewhere"); os.makedirs(elsewhere)
        os.symlink(elsewhere, clone + "/audits")
        with self.assertRaises(BR.Bad):
            b.audit_push(["audits/a.toml"])
        self.assertEqual(os.listdir(elsewhere), [])

    def test_regression_open_nofollow_refuses_any_link_component(self):  # finding 5
        real = os.path.join(self.t, "real"); os.makedirs(real); put(real + "/f", "x")
        os.symlink(real, os.path.join(self.t, "via"))
        with self.assertRaises(BR.Bad):
            BR.open_nofollow(os.path.join(self.t, "via", "f"), os.O_RDONLY)
        with self.assertRaises(BR.Bad):
            BR.write_nofollow(os.path.join(self.t, "via", "g"), b"y")
        self.assertFalse(os.path.exists(real + "/g"))

    def test_regression_fifo_does_not_hang(self):  # finding 6
        b, repo, spool = self.mk()
        os.mkfifo(repo + "/audits/pipe.toml")
        os.mkfifo(spool + "/r9.json")
        done = []

        def go():
            for fn in (lambda: b.audit_push(["audits/pipe.toml"]), lambda: b.handle("r9.json")):
                try:
                    fn()
                except BR.Bad:
                    done.append(1)
        th = threading.Thread(target=go, daemon=True); th.start(); th.join(5)
        self.assertEqual(done, [1, 1])

    def test_regression_main_checks_spool_link_first(self):  # finding 5
        real = os.path.join(self.t, "real"); os.makedirs(real)
        link = os.path.join(self.t, "spool-link"); os.symlink(real, link)
        with self.assertRaises(BR.Bad):
            BR.main(["--parent", "1", "--spool", link, "--repo", self.t, "--clone", self.t + "/c",
                     "--remote-prefix", "https://x/", "--notify", "/bin/true"])
        self.assertFalse(os.path.exists(real + "/done"))

    def test_notify_force_rate_limit(self):
        b, _, spool = self.mk()
        put(spool + "/r1.json", '{"verb":"notify-force"}')
        for i in range(BR.FORCE_PER_HOUR):
            b.handle("r1.json", now=1000 + i)
        self.assertEqual(self.run_.calls[0], ["/bin/notify", "--force"])
        with self.assertRaises(BR.Bad):
            b.handle("r1.json", now=1010)
        b.handle("r1.json", now=1000 + 3700)

    def test_once_writes_result_and_moves(self):
        b, _, spool = self.mk()
        put(spool + "/r2.json", '{"verb":"notify"}')
        put(spool + "/ignored.txt", "x")
        b.once()
        with open(spool + "/r2.result") as f:
            self.assertTrue(json.load(f)["ok"])
        self.assertTrue(os.path.exists(spool + "/done/r2.json"))
        self.assertTrue(os.path.exists(spool + "/ignored.txt"))


AUD = "test-auditor"


class LedgerTest(Tmp):
    def git(self, *a):
        env = {"HOME": self.t, "PATH": "/usr/bin:/bin:/opt/homebrew/bin", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
               "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@users.noreply.github.com",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@users.noreply.github.com"}
        return subprocess.run(["git"] + list(a), cwd=self.t, env=env, capture_output=True, text=True, check=True)

    def setUp(self):
        super().setUp()
        self.git("init", "-q")
        self.git("commit", "-q", "--allow-empty", "-m", "root")

    def commit(self, path, msg):
        self.git("add", "-f", path)
        self.git("commit", "-q", "-m", msg)

    def auditor_commit(self, path, what="v"):
        self.commit(path, "audit: %s\n\nAuditor: %s" % (what, AUD))

    def check(self, unit, wid, *extra):
        return LG.main(["--root", self.t, "--auditor-id", AUD, "check"] + list(extra) + [unit, wid])

    def w(self, kind, wid, h, reason="r"):
        return LG.write(self.t, kind, "team", wid, reason, now=dt.datetime(2026, 1, 1, h, 0))

    def test_trusted_pass_closes(self):
        self.auditor_commit(self.w("REQUIRED", "W-1", 10))
        self.assertEqual(self.check("team", "W-1"), 1)
        self.auditor_commit(self.w("PASS", "W-1", 11))
        self.assertEqual(self.check("team", "W-1"), 0)

    def test_builder_pass_does_not_count(self):
        self.commit(self.w("PASS", "W-2", 11), "builder writes its own pass")
        self.assertEqual(self.check("team", "W-2", "--required"), 1)

    def test_regression_hold_edited_to_pass_in_worktree(self):  # finding 1 (gap 2 of the first audit)
        p = self.w("HOLD", "W-3", 10)
        self.auditor_commit(p)
        put(os.path.join(self.t, p), read(os.path.join(self.t, p)).replace('"HOLD"', '"PASS"'))
        self.assertEqual(self.check("team", "W-3"), 1)

    def test_regression_hold_recommitted_as_pass_without_trailer(self):  # finding 1
        p = self.w("HOLD", "W-4", 10)
        self.auditor_commit(p)
        put(os.path.join(self.t, p), read(os.path.join(self.t, p)).replace('"HOLD"', '"PASS"'))
        self.commit(p, "fix typo")
        self.assertEqual(self.check("team", "W-4"), 1)

    def test_regression_trailer_must_be_a_real_trailer(self):  # finding 1
        p = self.w("PASS", "W-5", 11)
        self.commit(p, "audit\n\nAuditor: %s\n\nsigned off at the end" % AUD)
        self.assertEqual(self.check("team", "W-5", "--required"), 1)

    def test_regression_untrusted_pass_and_required_do_not_cover_hold(self):  # finding 2
        self.auditor_commit(self.w("HOLD", "W-6", 10))
        self.commit(self.w("PASS", "W-6", 11), "builder pass")
        self.w("REQUIRED", "W-6", 12)
        self.assertEqual(self.check("team", "W-6"), 1)
        self.assertEqual(LG.current(self.t, AUD)[("team", "W-6")][0], "HOLD")

    def test_regression_trusted_required_does_not_replace_hold(self):  # finding 2
        self.auditor_commit(self.w("HOLD", "W-7", 10))
        self.auditor_commit(self.w("REQUIRED", "W-7", 11))
        self.assertEqual(LG.current(self.t, AUD)[("team", "W-7")][0], "HOLD")
        self.auditor_commit(self.w("PASS", "W-7", 12))
        self.assertEqual(self.check("team", "W-7"), 0)

    def test_regression_broken_files_fail_closed(self):  # finding 2
        os.makedirs(os.path.join(self.t, "audits"), exist_ok=True)
        put(os.path.join(self.t, "audits/team-W-8-20260101-1000.toml"),
            'unit = "team"\nid = "W-8"\nverdict = "PASS"\nreason = ""\nevidence = ""\nat = "yesterday"\n')
        self.assertEqual(self.check("team", "W-8"), 2)
        put(os.path.join(self.t, "audits/team-W-8-20260101-1000.toml"), "not = [toml")
        self.assertEqual(self.check("team", "W-8"), 2)

    def test_regression_required_flag(self):  # finding 3
        self.assertEqual(self.check("team", "W-9"), 0)
        self.assertEqual(self.check("team", "W-9", "--required"), 1)

    def test_exemption(self):
        self.auditor_commit(self.w("HOLD", "W-10", 10))
        self.assertEqual(self.check("team", "W-10"), 1)
        put(os.path.join(self.t, "audits/EXEMPTIONS"), "# person-owned\nteam W-1 other item\nteam W-10 accepted risk\n")
        self.assertEqual(self.check("team", "W-10"), 0)

    def test_write_validates_and_quotes(self):
        for v, u, i in (("OK", "team", "W-1"), ("PASS", "Team", "W-1"), ("PASS", "team", "w1")):
            with self.assertRaises(ValueError):
                LG.write(self.t, v, u, i, "r")
        p = LG.write(self.t, "HOLD", "team", "W-11", 'quote " and \\ and\nnewline', now=dt.datetime(2026, 1, 1, 9, 0))
        import tomllib
        with open(os.path.join(self.t, p), "rb") as f:
            self.assertEqual(tomllib.load(f)["reason"], 'quote " and \\ and newline')


if __name__ == "__main__":
    unittest.main()
