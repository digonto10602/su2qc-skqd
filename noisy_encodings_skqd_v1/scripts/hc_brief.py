"""Workstream HC, step HC3: the brief of one proposer call (plan section 3, "Rounds").

  python scripts/hc_brief.py --round N --task T --family F [--others 3] [--attempts 5] [--root DIR]

Writes compress_h/briefs/r<NN>-<task>-<family>.md, in this order:
  1. the task specification compress_h/specs/<task>.md, verbatim (it begins with the program contract of this study,
     including the Amendment A1 additions: continued ctx.term_ir, ctx.affine_continuation, angle-dependent gate lists
     rejected as `skeleton`, proposer calls in --trial and --counts only, 2x4 segments of a layer or more verified at
     the end of the round);
  2. the parent: the best archived entry of every case (hc_archive.best_per_case) with its cost key;
  3. up to --others valid entries of other families of the task (newest first), with SUMMARY and keys;
  4. the last --attempts entries of this family (valid or not) with reason and the start of the message;
  5. every DISCOVERY: line of every archived program of every task so far, quoted, with its entry id.
Every number is read from the archive JSON; nothing is typed.  The brief carries the sha256 of its inputs and no
time stamp, so the same archive gives the same brief byte for byte.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import pathlib
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import hc_archive as A                                            # noqa: E402
import hc_common as C                                             # noqa: E402
import hc_evaluate as E                                           # noqa: E402
import hc_units as U                                              # noqa: E402


def _discoveries(root) -> list:
    out = []
    for task in sorted(U.TASKS):
        for e in A.entries(task, root):
            p = pathlib.Path(A._root(root)) / e["program"]
            if not p.exists():
                continue
            try:
                head = E.scan_source(p.read_text())
            except E.ContractError:
                continue                                         # a contract failure has no readable header
            for d in head["discoveries"]:
                out.append((e["id"], task, d))
    return out


def render(round_: int, task: str, family: str, others: int = 3, attempts: int = 5, root=None) -> str:
    root_p = A._root(root)
    spec = root_p / "compress_h" / "specs" / f"{task}.md"
    if not spec.exists():
        raise FileNotFoundError(f"{spec}: render the specification first (scripts/hc_spec.py --task {task})")
    ents = A.entries(task, root)
    L = [f"# Brief: round {round_}, task `{task}`, family `{family}`", ""]
    L += ["## 1. Specification (verbatim)", "", spec.read_text().rstrip(), ""]
    L += ["## 2. Parent: the best archived entry of every case", ""]
    best = A.best_per_case(task, root)
    if not best:
        L.append("No valid entry archived yet: PARENT = None (the H3 baseline).")
    else:
        L += ["| case | entry | cost key (n_2q, two-qubit depth, n_1q) | program |", "|---|---|---|---|"]
        for k in sorted(best, key=lambda s: (int(s.split(":")[0][2:]), s)):
            e, ck = best[k]
            L.append(f"| `{k}` | `{e['id']}` | {tuple(ck)} | `{e['program']}` |")
    L += ["", f"## 3. Other families (up to {others} valid entries, newest first)", ""]
    oth = [e for e in sorted(ents, key=lambda e: e["id"], reverse=True) if e["family"] != family and e["valid"]]
    if not oth:
        L.append("None.")
    for e in oth[:others]:
        L.append(f"- `{e['id']}` ({e['family']}): {e.get('summary')}; keys "
                 + ", ".join(f"`{c['key']}` {tuple(c['cost_key'])}" for c in e["cases"] if c.get("cost_key")))
    L += ["", f"## 4. Last attempts of family `{family}` (up to {attempts})", ""]
    mine = [e for e in sorted(ents, key=lambda e: e["id"], reverse=True) if e["family"] == family]
    if not mine:
        L.append("None.")
    for e in mine[:attempts]:
        msg = (e.get("message") or "").replace("\n", " ")[:300]
        L.append(f"- `{e['id']}`: valid {e['valid']}, reason `{e['reason']}`" + (f" -- {msg}" if msg else ""))
    L += ["", "## 5. Every DISCOVERY: line so far (the proposers' words)", ""]
    disc = _discoveries(root)
    if not disc:
        L.append("None.")
    for eid, t, d in disc:
        L.append(f"- `{eid}` ({t}): \"{d}\"")
    h = hashlib.sha256(spec.read_bytes())
    for t in sorted(U.TASKS):
        idx = A.archive_dir(t, root) / "index.json"
        if idx.exists():
            h.update(idx.read_bytes())
    L += ["", f"Inputs: spec and archive indexes, sha256 {h.hexdigest()}.", ""]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--task", required=True, choices=sorted(U.TASKS))
    ap.add_argument("--family", required=True)
    ap.add_argument("--others", type=int, default=3)
    ap.add_argument("--attempts", type=int, default=5)
    ap.add_argument("--root", default=None)
    a = ap.parse_args(argv)
    text = render(a.round, a.task, a.family, a.others, a.attempts, a.root)
    p = A._root(a.root) / "compress_h" / "briefs" / f"r{a.round:02d}-{a.task}-{a.family}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    print(f"wrote {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
