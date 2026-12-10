#!/usr/bin/env python3
"""Outside-the-sandbox broker for a confined agent.

A confined agent (see ../seatbelt/) cannot read the credentials that `git push` or a notifier need, and must not.
Instead it writes small request files into a spool folder; this broker, started next to the agent by the launcher
and stopped with it, performs exactly three verbs:

    {"verb": "notify"}                                   -> run the notify command
    {"verb": "notify-force"}                             -> run the notify command with --force (rate-limited)
    {"verb": "audit-push", "files": ["audits/x.toml"]}   -> copy those files into a private clone, commit, push

Rules that keep the broker from becoming a way out of the sandbox
- No symlink anywhere in a path it reads or writes. Paths are opened one component at a time from "/" with
  O_NOFOLLOW (directories with O_DIRECTORY), so a link swapped in between a check and the open is refused
  too. Otherwise the agent could replace the spool or the audits folder with a link and make the broker
  read (and push) a file the agent itself cannot read, or write its results somewhere else.
- Only regular files (opened O_NONBLOCK, so a FIFO cannot hang the broker), size limit, no NUL bytes,
  file names matched in full (a trailing newline is refused).
- Commits happen in a private clone the agent cannot write, with hooks disabled (`core.hooksPath=/dev/null`)
  and a fixed environment. The agent's working tree and its `.git` are never touched.
- notify-force is limited to N per hour. Unknown verbs and extra fields are refused.
- The broker exits when its parent (the launcher) is gone.

    python3 broker.py --parent PID --spool DIR --repo DIR --clone DIR --remote-prefix URL \
        --notify /path/to/notify [--trailer "Auditor: <auditor-id>"] [--git /usr/bin/git]
Standard library only.
"""
import argparse
import json
import os
import re
import stat
import subprocess
import sys
import time

AUDIT_RE = re.compile(r"^audits/[A-Za-z0-9][A-Za-z0-9._-]{0,80}\.toml\Z")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,60}\.json\Z")
MAX = 256 * 1024
REQ_MAX = 16 * 1024
FORCE_PER_HOUR = 6


class Bad(Exception):
    pass


def no_links(path):
    if os.path.realpath(path) != path:
        raise Bad("link in path: %s" % path)


def open_nofollow(path, flags, mode=0o644):
    """Open an absolute path one component at a time without following any symlink."""
    if not os.path.isabs(path):
        raise Bad("not absolute: %s" % path)
    parts = [p for p in path.split("/") if p]
    if not parts or any(p in (".", "..") for p in parts):
        raise Bad("bad path: %s" % path)
    dfd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    try:
        for p in parts[:-1]:
            try:
                nfd = os.open(p, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=dfd)
            except OSError as e:
                raise Bad("link or missing directory in path: %s (%s)" % (path, e.strerror))
            os.close(dfd)
            dfd = nfd
        try:
            return os.open(parts[-1], flags | os.O_NOFOLLOW, mode, dir_fd=dfd)
        except OSError as e:
            raise Bad("cannot open %s (%s)" % (path, e.strerror))
    finally:
        os.close(dfd)


def write_nofollow(path, data):
    fd = open_nofollow(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC)
    with os.fdopen(fd, "wb") as o:
        o.write(data)


def read_plain(path, limit):
    fd = open_nofollow(path, os.O_RDONLY | os.O_NONBLOCK)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise Bad("not a regular file: %s" % path)
        if st.st_size > limit:
            raise Bad("too large: %s" % path)
        data = os.read(fd, limit + 1)
    finally:
        os.close(fd)
    if len(data) > limit:
        raise Bad("too large: %s" % path)
    if b"\0" in data:
        raise Bad("NUL byte: %s" % path)
    return data


def parse(raw):
    try:
        req = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise Bad("not JSON")
    if not isinstance(req, dict) or req.get("verb") not in ("notify", "notify-force", "audit-push"):
        raise Bad("verb must be notify, notify-force or audit-push")
    if req["verb"] == "audit-push":
        fs = req.get("files")
        if not isinstance(fs, list) or not 1 <= len(fs) <= 20 or not all(isinstance(f, str) and AUDIT_RE.fullmatch(f) for f in fs):
            raise Bad("files: 1-20 paths of the form audits/<name>.toml")
        if len(set(fs)) != len(fs):
            raise Bad("duplicate file")
        if set(req) - {"verb", "files"}:
            raise Bad("unknown field")
    elif set(req) - {"verb"}:
        raise Bad("notify takes no fields")
    return req


class Broker:
    def __init__(self, spool, repo, clone, remote_prefix, notify, trailer="Auditor: <auditor-id>", git="/usr/bin/git", run=subprocess.run):
        self.spool, self.repo, self.clone = spool, repo, clone
        self.remote_prefix, self.notify, self.trailer, self.gitbin, self.run = remote_prefix, notify, trailer, git, run
        self.force_log = []
        self.env = {"HOME": os.environ.get("HOME", "/"), "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "GIT_TERMINAL_PROMPT": "0"}

    def git(self, args, cwd=None):
        r = self.run([self.gitbin, "-c", "core.hooksPath=/dev/null"] + args, cwd=cwd, env=self.env,
                     capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            raise Bad("git %s failed (rc %d): %s" % (args[0], r.returncode, (r.stderr or r.stdout).strip()[-300:]))
        return r.stdout

    def audit_push(self, files):
        datas = [(f, read_plain(os.path.join(self.repo, f), MAX)) for f in files]
        if not os.path.isdir(os.path.join(self.clone, ".git")):
            url = self.git(["remote", "get-url", "origin"], cwd=self.repo).strip()
            if not url.startswith(self.remote_prefix):
                raise Bad("unexpected origin")
            self.git(["clone", "--quiet", url, self.clone])
        self.git(["fetch", "--quiet", "origin", "main"], cwd=self.clone)
        self.git(["checkout", "--quiet", "-B", "main", "origin/main"], cwd=self.clone)
        no_links(self.clone)
        os.makedirs(os.path.join(self.clone, "audits"), exist_ok=True)
        no_links(os.path.join(self.clone, "audits"))
        for f, d in datas:
            write_nofollow(os.path.join(self.clone, f), d)
        self.git(["add", "-f", "--"] + files, cwd=self.clone)
        if not self.git(["diff", "--cached", "--name-only"], cwd=self.clone).strip():
            return "no change"
        self.git(["commit", "--quiet", "-m", "audit: %s\n\n%s" % (", ".join(os.path.basename(f) for f in files), self.trailer)], cwd=self.clone)
        self.git(["push", "--quiet", "origin", "HEAD:main"], cwd=self.clone)
        return self.git(["rev-parse", "--short", "HEAD"], cwd=self.clone).strip()

    def handle(self, name, now=None):
        now = now if now is not None else time.time()
        req = parse(read_plain(os.path.join(self.spool, name), REQ_MAX))
        if req["verb"] == "audit-push":
            return self.audit_push(req["files"])
        if req["verb"] == "notify-force":
            self.force_log[:] = [t for t in self.force_log if now - t < 3600]
            if len(self.force_log) >= FORCE_PER_HOUR:
                raise Bad("notify-force: at most %d per hour" % FORCE_PER_HOUR)
            self.force_log.append(now)
        r = self.run([self.notify] + (["--force"] if req["verb"] == "notify-force" else []),
                     capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            raise Bad("notify rc %d" % r.returncode)
        return (r.stdout or "").strip()[-300:]

    def once(self):
        no_links(self.spool)
        done = os.path.join(self.spool, "done")
        for name in sorted(os.listdir(self.spool)):
            if not ID_RE.fullmatch(name):
                continue
            try:
                res = {"ok": True, "out": self.handle(name)}
            except Exception as e:  # one bad request must not stop the broker
                res = {"ok": False, "error": str(e)[:500]}
            res["at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            try:
                write_nofollow(os.path.join(self.spool, name[:-5] + ".result"), json.dumps(res).encode())
                no_links(done)
                os.replace(os.path.join(self.spool, name), os.path.join(done, name))
            except (OSError, Bad):
                pass


def main(argv=None):
    ap = argparse.ArgumentParser(description="outside-the-sandbox broker for a confined agent")
    for k in ("--spool", "--repo", "--clone", "--remote-prefix", "--notify"):
        ap.add_argument(k, required=True)
    ap.add_argument("--parent", type=int, required=True)
    ap.add_argument("--trailer", default="Auditor: <auditor-id>")
    ap.add_argument("--git", default="/usr/bin/git")
    a = ap.parse_args(argv)
    b = Broker(a.spool, a.repo, a.clone, a.remote_prefix, a.notify, a.trailer, a.git)
    no_links(a.spool)
    os.makedirs(os.path.join(a.spool, "done"), exist_ok=True)
    while os.getppid() == a.parent:
        try:
            b.once()
        except Bad:
            pass
        time.sleep(2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
