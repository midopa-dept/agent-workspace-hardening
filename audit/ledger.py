#!/usr/bin/env python3
"""Cross-model audit ledger: the agent that built something is not the one that says it is done.

One TOML file per verdict, kept in git under audits/:

    audits/<unit>-<ID>-<YYYYMMDD-HHMM>.toml
        unit = "<unit>"  id = "<ID>"  verdict = "REQUIRED" | "HOLD" | "PASS"
        reason = "..."   evidence = "path or commit"   at = "YYYY-MM-DD HH:MM"

Trusted verdict file — all of these must hold:
  1. Every commit that touched the file, on HEAD and on origin/main (`git log --full-history`), carries a real
     git trailer `Auditor: <auditor-id>` (git parses trailers itself; a line in the middle of a message does
     not count).
  2. The working-tree bytes equal the file in the newest commit on HEAD that touched it (no local edits).
A trailer is plain text, not a signature: anyone who can commit could type it. The ledger only makes forging
a deliberate act that stays in git history; the real protection is who may push (server permissions, a
separate remote, the broker) and periodic human review.

Current verdict of a work item: files are read in `at` order (ties by file name).
  - any HOLD (trusted or not) sets HOLD;
  - a file that git already tracks but that is not trusted (edited in the working tree, or re-committed
    without the trailer) sets HOLD as well: the ledger was tampered with, so it fails closed;
  - a trusted PASS sets PASS;
  - a trusted REQUIRED sets REQUIRED, except that it never replaces HOLD;
  - untracked, untrusted PASS and REQUIRED files are ignored (they cannot cover a HOLD).
A file whose name looks like a verdict file but whose TOML, fields or `at` are broken is an error:
`list` and `check` stop with exit 2 (fail closed).

`check UNIT ID` exit codes: 0 = trusted PASS, exemption, or (without --required) no verdict file;
1 = HOLD, REQUIRED, or (with --required) no verdict file; 2 = broken ledger.
Exemptions are lines `UNIT ID reason…` in a person-owned file (default audits/EXEMPTIONS); keep it outside
every agent's writable paths.

    ledger.py require|hold|pass UNIT ID --reason TEXT [--evidence PATH]
    ledger.py list
    ledger.py check [--required] UNIT ID
Options: --root DIR (default .), --auditor-id ID (default "auditor"), --exemptions FILE
Standard library only (Python 3.11+ for tomllib).
"""
import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import tomllib

KINDS = {"require": "REQUIRED", "hold": "HOLD", "pass": "PASS"}
TRAILER_KEY = "Auditor"
AT_FORMAT = "%Y-%m-%d %H:%M"


class LedgerError(Exception):
    pass


def toml_str(value):
    """A TOML basic string. JSON string escapes are a subset TOML accepts; newlines are folded first."""
    return json.dumps(" ".join(str(value).split("\n")), ensure_ascii=False)


def valid_unit(u):
    return bool(u) and u[0].isalnum() and u.islower() and all(c.isalnum() or c == "-" for c in u) and u.isascii()


def valid_id(i):
    head, sep, num = i.partition("-")
    return bool(sep) and 1 <= len(head) <= 4 and head.isascii() and head.isalpha() and head.isupper() and num.isascii() and num.isdigit()


def split_name(name):
    """'unit-ID-YYYYMMDD-HHMM.toml' -> (unit, ID) or None. The unit may itself contain dashes."""
    if not name.endswith(".toml"):
        return None
    parts = name[:-5].split("-")
    if len(parts) < 5:
        return None
    day, hm = parts[-2], parts[-1]
    if not (len(day) == 8 and day.isdigit() and len(hm) == 4 and hm.isdigit()):
        return None
    wid = parts[-4] + "-" + parts[-3]
    unit = "-".join(parts[:-4])
    return (unit, wid) if valid_unit(unit) and valid_id(wid) else None


def git(root, args, run=subprocess.run, text=True):
    return run(["git"] + args, cwd=root, capture_output=True, text=text)


def refs(root, run=subprocess.run):
    out = ["HEAD"]
    if git(root, ["rev-parse", "--verify", "--quiet", "origin/main"], run).returncode == 0:
        out.append("origin/main")
    return out


def tracked(root, rel, run=subprocess.run):
    return git(root, ["ls-files", "--error-unmatch", "--", rel], run).returncode == 0


def trusted(root, rel, auditor_id, run=subprocess.run):
    """True when every commit touching `rel` (HEAD and origin/main, full history) has the auditor trailer
    and the working tree equals the newest committed version on HEAD."""
    fmt = "--format=%H%x1f%(trailers:key=" + TRAILER_KEY + ",valueonly,separator=%x1d)%x1e"
    log = git(root, ["log", "--full-history", fmt] + refs(root, run) + ["--", rel], run)
    if log.returncode != 0:
        return False
    commits = [c.strip("\n") for c in log.stdout.split("\x1e") if c.strip("\n")]
    if not commits:
        return False
    for c in commits:
        _sha, _, values = c.partition("\x1f")
        if auditor_id not in [v.strip() for v in values.split("\x1d")]:
            return False
    last = git(root, ["log", "--full-history", "-1", "--format=%H", "HEAD", "--", rel], run)
    sha = last.stdout.strip() if last.returncode == 0 else ""
    if not sha:
        return False
    blob = git(root, ["show", "%s:%s" % (sha, rel)], run, text=False)
    if blob.returncode != 0:
        return False
    with open(os.path.join(root, rel), "rb") as f:
        return f.read() == blob.stdout


def write(root, kind, unit, wid, reason, evidence="", now=None):
    if kind not in KINDS.values() or not valid_unit(unit) or not valid_id(wid):
        raise ValueError("bad verdict, unit or id")
    now = now or dt.datetime.now()
    rel = "audits/%s-%s-%s.toml" % (unit, wid, now.strftime("%Y%m%d-%H%M"))
    os.makedirs(os.path.join(root, "audits"), exist_ok=True)
    lines = ["%s = %s" % (k, toml_str(v)) for k, v in
             (("unit", unit), ("id", wid), ("verdict", kind), ("reason", reason), ("evidence", evidence), ("at", now.strftime(AT_FORMAT)))]
    with open(os.path.join(root, rel), "x", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return rel


def records(root):
    """(key, rel, rec, at) for every verdict file; broken ones raise LedgerError."""
    d = os.path.join(root, "audits")
    out = []
    for name in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        key = split_name(name)
        if not key:
            continue
        rel = "audits/" + name
        try:
            with open(os.path.join(d, name), "rb") as f:
                rec = tomllib.load(f)
        except (tomllib.TOMLDecodeError, OSError, UnicodeDecodeError) as e:
            raise LedgerError("%s: unreadable (%s)" % (rel, type(e).__name__))
        if (rec.get("unit"), rec.get("id")) != key or rec.get("verdict") not in KINDS.values():
            raise LedgerError("%s: unit, id or verdict do not match the file name" % rel)
        try:
            at = dt.datetime.strptime(str(rec.get("at", "")), AT_FORMAT)
        except ValueError:
            raise LedgerError("%s: at must be YYYY-MM-DD HH:MM" % rel)
        out.append((key, rel, rec, at))
    return out


def current(root, auditor_id, run=subprocess.run):
    """{(unit, id): (verdict, rel)} following the rules in the module docstring."""
    state = {}
    for key, rel, rec, _at in sorted(records(root), key=lambda r: (r[3], r[1])):
        v = rec["verdict"]
        prev = state.get(key, (None, None))[0]
        if v == "HOLD":
            state[key] = ("HOLD", rel)
        elif trusted(root, rel, auditor_id, run):
            if v == "PASS" or prev != "HOLD":
                state[key] = (v, rel)
        elif tracked(root, rel, run):
            state[key] = ("HOLD", rel + " (tampered: not trusted)")
    return state


def exempted(root, unit, wid, path):
    p = path if os.path.isabs(path) else os.path.join(root, path)
    if not os.path.isfile(p):
        return False
    with open(p, encoding="utf-8") as f:
        return any(line.split()[:2] == [unit, wid] for line in f if line.strip() and not line.lstrip().startswith("#"))


def main(argv=None, run=subprocess.run):
    ap = argparse.ArgumentParser(description="cross-model audit ledger")
    ap.add_argument("--root", default=".")
    ap.add_argument("--auditor-id", default="auditor")
    ap.add_argument("--exemptions", default="audits/EXEMPTIONS")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for k in KINDS:
        s = sub.add_parser(k)
        s.add_argument("unit"); s.add_argument("id")
        s.add_argument("--reason", required=True); s.add_argument("--evidence", default="")
    sub.add_parser("list")
    c = sub.add_parser("check")
    c.add_argument("--required", action="store_true", help="the item must be audited: no verdict file blocks")
    c.add_argument("unit"); c.add_argument("id")
    a = ap.parse_args(argv)
    if a.cmd in KINDS:
        print(write(a.root, KINDS[a.cmd], a.unit, a.id, a.reason, a.evidence))
        return 0
    try:
        cur = current(a.root, a.auditor_id, run)
    except LedgerError as e:
        print("ERROR %s" % e)
        return 2
    if a.cmd == "list":
        for (unit, wid), (verdict, rel) in sorted(cur.items()):
            print("%-8s %s %s  %s" % (verdict, unit, wid, rel))
        return 0
    if exempted(a.root, a.unit, a.id, a.exemptions):
        print("EXEMPT %s %s" % (a.unit, a.id))
        return 0
    if (a.unit, a.id) not in cur:
        print("NONE %s %s" % (a.unit, a.id))
        return 1 if a.required else 0
    verdict, rel = cur[(a.unit, a.id)]
    print("%s %s %s %s" % (verdict, a.unit, a.id, rel))
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
