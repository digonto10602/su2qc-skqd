#!/usr/bin/env python3
"""skqd-auto: add, replace or remove ONE delimited block in the owner's scrontab, and nothing else.

  g_scron.py install   --home ~/skqd-auto --block BLOCKFILE [--dry-run]
  g_scron.py uninstall --home ~/skqd-auto [--dry-run]

Owner requirement (2026-12-01): existing scrontab and crontab entries stay intact.  So:
  * crontab is never read or written; only scrontab.
  * `scrontab -l` must succeed and be parseable (every line a comment, blank, VAR=value or a cron entry; valid UTF-8;
    at most one skqd-auto block with both markers; ends with a newline; no #SCRON directive dangling at the end,
    which Slurm would apply to the next entry, i.e. to ours).  Otherwise: abort, nothing written.
  * the listing is backed up to <home>/backup/scrontab.<UTC stamp> before anything is written.
  * install: the block between '# >>> skqd-auto >>>' and '# <<< skqd-auto <<<' is replaced in place, or appended at
    the end if absent.  uninstall: that block is removed.  Every other byte stays as it was.
  * after writing, `scrontab -l` minus the block must be byte-identical to the backup minus the block; if not, the
    backup is installed again (and checked), and the command fails.
  * --dry-run prints the resulting scrontab and a unified diff and writes nothing (no backup either).
Python 3 standard library only.
"""
import argparse
import difflib
import os
import re
import subprocess
import sys
import tempfile
import time

BEGIN = "# >>> skqd-auto >>>"
END = "# <<< skqd-auto <<<"
CRON_RE = re.compile(r"^\s*(@(reboot|yearly|annually|monthly|weekly|daily|midnight|hourly)\s+\S|"
                     r"(\S+\s+){5}\S)")
VAR_RE = re.compile(r"^\s*[A-Za-z_][A-Za-z0-9_]*\s*=")


class Abort(Exception):
    pass


def scrontab_list():
    p = subprocess.run(["scrontab", "-l"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise Abort("`scrontab -l` failed (rc %d): %s -- nothing was written" % (
            p.returncode, p.stderr.decode("utf-8", "replace").strip()))
    return p.stdout


def scrontab_install(data):
    with tempfile.NamedTemporaryFile("wb", prefix="skqd-auto-scrontab.", delete=False) as fh:
        fh.write(data)
        path = fh.name
    try:
        p = subprocess.run(["scrontab", path], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    finally:
        os.unlink(path)
    if p.returncode != 0:
        raise Abort("`scrontab FILE` failed (rc %d): %s" % (p.returncode, p.stderr.decode("utf-8", "replace").strip()))


def split_block(data):
    """bytes -> (before, block, after) with block = the marker lines and everything between (b'' if absent)."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise Abort("the scrontab is not valid UTF-8: not touched")
    lines = text.splitlines(True)
    b = [i for i, l in enumerate(lines) if l.rstrip("\r\n") == BEGIN]
    e = [i for i, l in enumerate(lines) if l.rstrip("\r\n") == END]
    if not b and not e:
        return data, b"", b""
    if len(b) != 1 or len(e) != 1 or e[0] < b[0]:
        raise Abort("the scrontab has %d begin and %d end skqd-auto markers (or in the wrong order): fix by hand"
                    % (len(b), len(e)))
    enc = lambda ls: "".join(ls).encode("utf-8")  # noqa: E731
    return enc(lines[:b[0]]), enc(lines[b[0]:e[0] + 1]), enc(lines[e[0] + 1:])


def check_parseable(data, what):
    text = data.decode("utf-8")
    if text and not text.endswith("\n"):
        raise Abort("%s does not end with a newline: appending would change its last line; not touched" % what)
    dangling = False
    for n, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s:
            continue
        if s.startswith("#SCRON"):
            dangling = True
        elif s.startswith("#"):
            continue
        elif VAR_RE.match(line):
            continue
        elif CRON_RE.match(line):
            dangling = False
        else:
            raise Abort("%s line %d is not a comment, blank, VAR=value or cron entry: %r; not touched" % (what, n, line))
    return dangling


def stamp():
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())


def show(old, new, dry):
    sys.stdout.write("---- resulting scrontab ----\n")
    sys.stdout.write(new.decode("utf-8"))
    sys.stdout.write("---- diff (current -> resulting) ----\n")
    sys.stdout.writelines(difflib.unified_diff(old.decode("utf-8").splitlines(True), new.decode("utf-8").splitlines(True),
                                               "scrontab (current)", "scrontab (%s)" % ("dry run" if dry else "new")))
    sys.stdout.write("---- end ----\n")


def apply(home, old, new, dry):
    """Back up, install, verify byte for byte, restore on mismatch."""
    show(old, new, dry)
    if dry:
        print("dry run: nothing written")
        return 0
    bdir = os.path.join(home, "backup")
    os.makedirs(bdir, exist_ok=True)
    base = os.path.join(bdir, "scrontab." + stamp())
    bpath, n = base, 0
    while True:                                      # never overwrite an earlier backup (same-second runs)
        try:
            fh = open(bpath, "xb")
            break
        except FileExistsError:
            n += 1
            bpath = "%s.%03d" % (base, n)
    with fh:
        fh.write(old)
    print("backup: %s (%d bytes)" % (bpath, len(old)))
    want = b"".join(split_block(old)[::2])           # the owner's content: backup minus the skqd-auto block
    try:
        if new.strip():
            scrontab_install(new)
        else:
            subprocess.run(["scrontab", "-r"], check=True)
        got_full = scrontab_list() if new.strip() else (scrontab_list_or_empty())
        got = b"".join(split_block(got_full)[::2])
        if got != want:
            raise Abort("verification failed: `scrontab -l` minus the skqd-auto block differs from the backup")
        if new.strip() and got_full != new:
            raise Abort("verification failed: `scrontab -l` is not the file just installed")
    except Exception as exc:
        print("ERROR: %s; restoring the backup %s" % (exc, bpath), file=sys.stderr)
        if old.strip():
            scrontab_install(old)
            if scrontab_list() != old:
                print("ERROR: the restored scrontab still differs from the backup %s: restore it by hand with "
                      "`scrontab %s`" % (bpath, bpath), file=sys.stderr)
                return 3
        print("restored: `scrontab -l` is byte-identical to the backup again", file=sys.stderr)
        return 2
    print("verified: every line outside the skqd-auto block is byte-identical to the backup")
    return 0


def scrontab_list_or_empty():
    p = subprocess.run(["scrontab", "-l"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return p.stdout if p.returncode == 0 else b""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["install", "uninstall"])
    ap.add_argument("--home", default=os.path.expanduser("~/skqd-auto"))
    ap.add_argument("--block", help="file with the block to install (marker lines included)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    try:
        old = scrontab_list()
        before, block, after = split_block(old)
        owner = before + after
        if a.action == "install":
            if not a.block:
                raise Abort("install needs --block")
            with open(a.block, "rb") as fh:
                nb = fh.read()
            bb, blk, ba = split_block(nb)
            if bb.strip() or ba.strip() or not blk:
                raise Abort("--block must hold exactly the marked block")
            if block:
                check_parseable(old, "the current scrontab")
                new = before + blk + after
            else:
                dangling = check_parseable(old, "the current scrontab")
                if dangling:
                    raise Abort("the current scrontab ends with #SCRON lines without an entry; Slurm would apply them "
                                "to the skqd-auto entry. Not touched")
                new = old + blk
        else:
            if not block:
                print("no skqd-auto block in the scrontab: nothing to do")
                return 0
            new = owner
        check_parseable(new, "the resulting scrontab")
        return apply(a.home, old, new, a.dry_run)
    except Abort as exc:
        print("ABORT: %s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
