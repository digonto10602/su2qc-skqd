"""Workstream HC, steps HC0 / HC6: build the Lean project lean/ and regenerate the rule registry from the build log.

Plan in force: notes/PLAN-HC-vqe-compression.md, section 4 ("Project", "Lean done-check") and the HC0 row of section 7.

What it does, in order (`python scripts/hc_lean_registry.py --round NN`):
  1. vendored copy: sha256 of every lean/Compress2x4/*.lean (and of the root file Compress2x4.lean) against the original
     in 2x4_compression_using_ai_v1/lean/ (read only); the plan wants the 11 lemma files byte identical;
  2. source scan: no `sorry` and no `admit` anywhere in lean/Compress2x4/ and lean/CompressVqe/ (raw text, comments
     included, as the manual's grep);
  3. theorem list: every `theorem` / `lemma` of both libraries, read from the sources (namespace tracked), with its
     file, line, docstring and signature; writes lean/CompressVqe/AxiomAudit.lean = one `#print axioms` per theorem
     (only rewritten when its content changes);
  4. Mathlib probe: `lake build mathlib/Mathlib --no-build` (exit 0 = every Mathlib module is already built; nothing is
     compiled or downloaded by this probe);
  5. `lake build` (wall time measured) with the log written to results/hc/lean/build-r<NN>.log; the log must show no
     module of a dependency package being built;
  6. registry compress_h/lean_rules.json generated FROM THAT LOG: a theorem is listed (and citable as a rule) only if
     the clean log carries its `#print axioms` line from AxiomAudit.lean; axioms must be within
     {propext, Classical.choice, Quot.sound};
  7. results/hc/lean/build-r<NN>.json: every check with its numbers and a status PASS / FAIL.

Rule ids: the short theorem name (namespace dropped), unique over both libraries (a clash is a FAIL).  "One-line
statement" = the theorem's docstring collapsed to one line (the signature when there is none); "hypotheses" = the
binders named h* of the signature: the side conditions an instance must satisfy, which for a particular circuit stay
numerical (manual section 6.3: Lean proves rules; instances, tables and final equalities are checked numerically).

Run on the desktop (cores 9-12; Lean may use the 4 of them):
  taskset -c 9-12 python scripts/hc_lean_registry.py --round 0
Exit code 0 iff the status is PASS.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import hc_common as C                                             # noqa: E402

LEAN = C.LEAN
ORIG = os.path.join(C.C2X4_STUDY, "lean")
LIBS = ("Compress2x4", "CompressVqe")
AUDIT_MODULE = "CompressVqe.AxiomAudit"
AUDIT_FILE = os.path.join(LEAN, "CompressVqe", "AxiomAudit.lean")
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
WALL_LIMIT_S = 15 * 60                    # plan HC0 row: lake build under 15 min wall
ELAN_BIN = os.path.expanduser("~/.elan/bin")
DECL_RE = re.compile(r"^[ \t]*(?:@\[[^\]\n]*\][ \t\n]*)?((?:private|protected|noncomputable)\s+)*(theorem|lemma)\s+"
                     r"([^\s(:{\[⦃]+)", re.M)
NS_RE = re.compile(r"^[ \t]*(namespace|section|end)\b[ \t]*([^\s]*)", re.M)
AX_RE = re.compile(r"'([^']+)' depends on axioms: \[([^\]]*)\]")
NOAX_RE = re.compile(r"'([^']+)' does not depend on any axioms")
BUILT_RE = re.compile(r"\bBuilt\s+([A-Za-z0-9_.:/«»]+)")


# ------------------------------------------------------------------------------------------------ source handling
def strip_comments(src: str):
    """(text with every comment replaced by spaces, newlines kept; list of (start, end, text) of the doc comments
    `/-- ... -/`).  Block comments nest as in Lean; `--` starts a line comment."""
    out = list(src)
    docs = []
    i, n = 0, len(src)
    while i < n:
        if src.startswith("/-", i):
            start, depth, j = i, 1, i + 2
            while j < n and depth:
                if src.startswith("/-", j):
                    depth += 1
                    j += 2
                elif src.startswith("-/", j):
                    depth -= 1
                    j += 2
                else:
                    j += 1
            if depth:
                raise ValueError("unterminated block comment")
            if src.startswith("/--", start):
                docs.append((start, j, src[start + 3:j - 2]))
            for k in range(start, j):
                if out[k] != "\n":
                    out[k] = " "
            i = j
        elif src.startswith("--", i):
            j = src.find("\n", i)
            j = n if j < 0 else j
            for k in range(i, j):
                out[k] = " "
            i = j
        else:
            i += 1
    return "".join(out), docs


def _collapse(s: str) -> str:
    return " ".join(s.split())


def _signature(clean: str, start: int) -> str:
    """Text of the declaration from `start` up to its top-level `:=` (or ` where` / a `|` match arm)."""
    depth = 0
    i = start
    while i < len(clean):
        ch = clean[i]
        if ch in "([{⦃":
            depth += 1
        elif ch in ")]}⦄":
            depth -= 1
        elif depth == 0 and clean.startswith(":=", i):
            return clean[start:i]
        elif depth == 0 and (clean.startswith("\n  |", i) or clean.startswith(" where", i)):
            return clean[start:i]
        i += 1
    raise ValueError(f"no ':=' after offset {start}")


def _binders(sig: str):
    """Top-level bracket groups of a signature before its main colon: [(opening char, text)]."""
    groups, depth, cur, opener = [], 0, [], None
    for ch in sig:
        if depth == 0 and ch == ":":
            break
        if ch in "([{⦃":
            if depth == 0:
                cur, opener = [], ch
            else:
                cur.append(ch)
            depth += 1
            continue
        if ch in ")]}⦄":
            depth -= 1
            if depth == 0:
                groups.append((opener, "".join(cur)))
            else:
                cur.append(ch)
            continue
        if depth > 0:
            cur.append(ch)
    return groups


def theorems_of_file(path: str, lib: str) -> list:
    src = open(path, encoding="utf-8").read()
    clean, docs = strip_comments(src)
    ns_events = [(m.start(), m.group(1), m.group(2)) for m in NS_RE.finditer(clean)]
    out = []
    for m in DECL_RE.finditer(clean):
        stack = []
        for pos, kw, arg in ns_events:
            if pos >= m.start():
                break
            if kw == "namespace":
                stack.append(("ns", arg))
            elif kw == "section":
                stack.append(("sec", arg))
            else:
                if not stack:
                    raise ValueError(f"{path}: 'end' without an open namespace/section")
                stack.pop()
        prefix = ".".join(a for k, a in stack if k == "ns")
        short = m.group(3)
        full = f"{prefix}.{short}" if prefix else short
        mods = (m.group(1) or "")
        sig = _collapse(_signature(clean, m.end()))
        doc = ""
        prev = [d for d in docs if d[1] <= m.start() and not clean[d[1]:m.start()].strip(" \n\t")]
        if prev:
            doc = _collapse(prev[-1][2])
        hyps = []
        for opener, g in _binders(sig):
            if opener != "(" or ":" not in g:
                continue
            names = g.split(":", 1)[0].split()
            if any(re.match(r"^h", nm) for nm in names):
                hyps.append(_collapse("(" + g + ")"))
        out.append({"name": full, "short": short, "library": lib, "kind": m.group(2),
                    "private": "private" in mods, "file": C.rel(path),
                    "line": src.count("\n", 0, m.start()) + 1 + len(src[m.start():m.end()]) - len(src[m.start():m.end()].lstrip("\n")),
                    "doc": doc, "statement": f"{m.group(2)} {short} {sig}".strip(), "hypotheses": hyps})
    return out


def lean_files(lib: str) -> list:
    d = os.path.join(LEAN, lib)
    return sorted(os.path.join(d, f) for f in os.listdir(d) if f.endswith(".lean")) if os.path.isdir(d) else []


def module_of(path: str) -> str:
    return os.path.relpath(path, LEAN)[:-len(".lean")].replace(os.sep, ".")


def write_audit(theorems: list) -> dict:
    mods = sorted({module_of(os.path.join(C.STUDY, t["file"])) for t in theorems} | {"Compress2x4"})
    mods = [m for m in mods if m != AUDIT_MODULE]
    lines = ["/-",
             "GENERATED by noisy_encodings_skqd_v1/scripts/hc_lean_registry.py -- do not edit by hand.",
             "One `#print axioms` per theorem of the libraries Compress2x4 (vendored) and CompressVqe; the registry",
             "compress_h/lean_rules.json is read from the build log lines these commands produce.",
             "-/"]
    lines += [f"import {m}" for m in mods]
    lines.append("")
    for t in theorems:
        if t["private"]:
            continue
        lines.append(f"#print axioms {t['name']}")
    text = "\n".join(lines) + "\n"
    old = open(AUDIT_FILE).read() if os.path.exists(AUDIT_FILE) else None
    if old != text:
        with open(AUDIT_FILE, "w") as fh:
            fh.write(text)
    return {"file": C.rel(AUDIT_FILE), "rewritten": old != text, "n_print_axioms": sum(1 for t in theorems
                                                                                    if not t["private"]),
            "sha256": C.sha256_file(AUDIT_FILE)}


# ------------------------------------------------------------------------------------------------ checks
def plan_numbers() -> dict:
    """Read from the plan (not typed here): the number of vendored files and the vendored rule names of section 4."""
    txt = open(C.PLAN, encoding="utf-8").read()
    m = re.search(r"The (\d+) files of\s+`2x4_compression_using_ai_v1/lean/Compress2x4/`", txt)
    n_files = int(m.group(1)) if m else None
    m2 = re.search(r"\*\*Rules available from the vendored files\*\*.*?:(.*?)\n\n", txt, re.S)
    rules = re.findall(r"`([A-Za-z_][A-Za-z0-9_]*)`", m2.group(1)) if m2 else []
    return {"n_vendored_files": n_files, "section4_vendored_rule_names": rules}


def vendored_check() -> dict:
    rows = []
    for f in sorted(os.listdir(os.path.join(ORIG, "Compress2x4"))):
        if not f.endswith(".lean"):
            continue
        o = os.path.join(ORIG, "Compress2x4", f)
        c = os.path.join(LEAN, "Compress2x4", f)
        rows.append({"file": f"Compress2x4/{f}", "sha256_original": C.sha256_file(o),
                     "sha256_copy": C.sha256_file(c) if os.path.exists(c) else None})
    extra = sorted(set(f for f in os.listdir(os.path.join(LEAN, "Compress2x4")) if f.endswith(".lean")) -
                   set(r["file"].split("/")[1] for r in rows))
    root = {"file": "Compress2x4.lean", "sha256_original": C.sha256_file(os.path.join(ORIG, "Compress2x4.lean")),
            "sha256_copy": C.sha256_file(os.path.join(LEAN, "Compress2x4.lean"))}
    for r in rows + [root]:
        r["match"] = r["sha256_copy"] == r["sha256_original"]
    return {"files": rows, "root_file": root, "n_files": len(rows), "n_match": sum(r["match"] for r in rows),
            "extra_files_in_copy": extra, "original_dir": os.path.relpath(ORIG, C.ROOT)}


def sorry_scan() -> dict:
    hits = []
    for lib in LIBS:
        for p in lean_files(lib):
            for k, line in enumerate(open(p, encoding="utf-8"), 1):
                if re.search(r"\b(sorry|admit)\b", line):
                    hits.append(f"{C.rel(p)}:{k}: {line.strip()}")
    return {"pattern": r"\b(sorry|admit)\b", "folders": [f"lean/{l}" for l in LIBS], "hits": hits}


def run(cmd, log_fh=None, timeout=None):
    env = dict(os.environ)
    env["PATH"] = ELAN_BIN + os.pathsep + env.get("PATH", "")
    t0 = time.time()
    p = subprocess.run(cmd, cwd=LEAN, env=env, capture_output=True, text=True, timeout=timeout)
    wall = time.time() - t0
    out = p.stdout + p.stderr
    if log_fh is not None:
        log_fh.write(out)
    return p.returncode, out, wall


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--round", type=int, default=0, help="round number NN of the log name build-rNN.log")
    a = ap.parse_args(argv)
    t_start = time.time()
    outd = os.path.join(C.RESULTS, "lean")
    os.makedirs(outd, exist_ok=True)
    log_path = os.path.join(outd, f"build-r{a.round:02d}.log")
    rec_path = os.path.join(outd, f"build-r{a.round:02d}.json")
    plan = plan_numbers()
    vend = vendored_check()
    sor = sorry_scan()
    theorems = []
    for lib in LIBS:
        for p in lean_files(lib):
            if os.path.abspath(p) == AUDIT_FILE:
                continue
            theorems += theorems_of_file(p, lib)
    shorts = {}
    for t in theorems:
        shorts.setdefault(t["short"], []).append(t["name"])
    clashes = {k: v for k, v in shorts.items() if len(v) > 1}
    audit = write_audit(theorems)

    with open(log_path, "w") as log:
        log.write(f"# hc_lean_registry.py round {a.round}  utc {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n")
        log.write("# probe: lake build mathlib/Mathlib --no-build\n")
        rc_probe, out_probe, wall_probe = run(["lake", "build", "mathlib/Mathlib", "--no-build"], log, timeout=600)
        log.write(f"# probe exit {rc_probe}  wall {wall_probe:.1f} s\n# build: lake build\n")
        log.flush()
        if rc_probe == 0:
            rc, out, wall = run(["lake", "build"], log, timeout=WALL_LIMIT_S * 2)
        else:
            rc, out, wall = None, "", 0.0
            log.write("# build NOT run: the Mathlib probe says Mathlib would have to be compiled or fetched\n")
        log.write(f"# build exit {rc}  wall {wall:.1f} s\n")
    log_sha = C.sha256_file(log_path)

    built = BUILT_RE.findall(out)
    dep_built = [b for b in built if not b.split(":")[0].startswith(LIBS)]
    ax = {}
    for line in out.splitlines():
        if "AxiomAudit.lean" not in line:
            continue
        m = AX_RE.search(line)
        if m:
            ax.setdefault(m.group(1), []).append([s.strip() for s in m.group(2).split(",") if s.strip()])
            continue
        m = NOAX_RE.search(line)
        if m:
            ax.setdefault(m.group(1), []).append([])
    sorry_warn = [l for l in out.splitlines() if "declaration uses 'sorry'" in l]
    clean_log = rc == 0 and not sorry_warn
    listed = [t for t in theorems if not t["private"]]
    rules, missing_ax, bad_ax = {}, [], []
    for t in listed:
        a_list = ax.get(t["name"])
        if not a_list or len(a_list) != 1:
            missing_ax.append(t["name"])
            continue
        axioms = a_list[0]
        if set(axioms) - ALLOWED_AXIOMS:
            bad_ax.append({"theorem": t["name"], "axioms": axioms})
        if not clean_log:
            continue
        rules[t["short"]] = {"theorems": [t["name"]], "library": t["library"], "file": t["file"], "line": t["line"],
                             "statement_one_line": t["doc"] or t["statement"], "signature": t["statement"],
                             "hypotheses_numerical_for_an_instance": t["hypotheses"], "axioms": axioms,
                             "vendored": t["library"] == "Compress2x4"}
    vendored_names = [t["short"] for t in listed if t["library"] == "Compress2x4"]
    plan_missing = [r for r in plan["section4_vendored_rule_names"] if r not in rules]
    checks = {
        "lake_build_exit_0": {"value": rc, "pass": rc == 0},
        "mathlib_not_compiled": {"probe_exit": rc_probe, "probe_wall_s": wall_probe,
                                 "dependency_modules_built_in_log": dep_built,
                                 "n_modules_built_in_log": len(built), "modules_built_in_log": built,
                                 "pass": rc_probe == 0 and not dep_built},
        "wall_under_15_min": {"build_wall_s": wall, "limit_s": WALL_LIMIT_S, "pass": rc is not None and
                              wall < WALL_LIMIT_S},
        "vendored_sha256_match": {"n_files": vend["n_files"], "n_match": vend["n_match"],
                                  "n_files_in_plan": plan["n_vendored_files"],
                                  "root_file_match": vend["root_file"]["match"],
                                  "extra_files_in_copy": vend["extra_files_in_copy"],
                                  "pass": vend["n_files"] == plan["n_vendored_files"] and
                                  vend["n_match"] == vend["n_files"] and vend["root_file"]["match"] and
                                  not vend["extra_files_in_copy"]},
        "no_sorry_no_admit": {"source_hits": sor["hits"], "log_sorry_warnings": sorry_warn,
                              "pass": not sor["hits"] and not sorry_warn},
        "axioms_within_allowed_set": {"allowed": sorted(ALLOWED_AXIOMS), "violations": bad_ax,
                                      "theorems_without_exactly_one_audit_line": missing_ax,
                                      "n_audit_lines": sum(len(v) for v in ax.values()),
                                      "pass": not bad_ax and not missing_ax and len(ax) == len(listed)},
        "registry_lists_vendored_theorems": {"n_vendored_theorems_in_sources": len(vendored_names),
                                             "n_vendored_rules_in_registry": sum(1 for r in rules.values()
                                                                                 if r["vendored"]),
                                             "plan_section4_names_checked": len(plan["section4_vendored_rule_names"]),
                                             "plan_section4_names_missing": plan_missing,
                                             "pass": len(vendored_names) > 0 and
                                             sum(1 for r in rules.values() if r["vendored"]) == len(vendored_names)
                                             and not plan_missing and bool(plan["section4_vendored_rule_names"])},
        "rule_ids_unique": {"clashes": clashes, "pass": not clashes},
    }
    status = "PASS" if all(c["pass"] for c in checks.values()) else "FAIL"
    prov = C.provenance(round=a.round, wall_s_this_command=time.time() - t_start)
    registry = {"what": "Lean rule registry of workstream HC (PLAN-HC section 4), generated from a clean build log",
                "round": a.round, "build_log": C.rel(log_path), "build_log_sha256": log_sha,
                "build_status": status, "lean_toolchain": open(os.path.join(LEAN, "lean-toolchain")).read().strip(),
                "audit_file": audit, "n_rules": len(rules),
                "note": ("Lean proves the rules (identities for every register size and every angle).  That a "
                         "particular circuit is an instance of a rule, and every hypothesis listed under "
                         "hypotheses_numerical_for_an_instance for that instance, stay numerical (X1-X5, manual 6.3)."),
                "rules": dict(sorted(rules.items())), "provenance": prov}
    if status == "PASS":
        C.dump(registry, os.path.join(C.COMPRESS, "lean_rules.json"))
    rec = {"what": "HC0/HC6 Lean done-check (PLAN-HC section 4 'Lean done-check', section 7 row HC0)",
           "status": status, "checks": checks, "vendored": vend, "plan_numbers": plan, "audit_file": audit,
           "build_log": C.rel(log_path), "build_log_sha256": log_sha,
           "registry": C.rel(os.path.join(C.COMPRESS, "lean_rules.json")) if status == "PASS" else None,
           "n_theorems": {"Compress2x4": len(vendored_names),
                          "CompressVqe": sum(1 for t in listed if t["library"] == "CompressVqe")},
           "theorems": [{k: t[k] for k in ("name", "library", "file", "line")} for t in listed],
           "provenance": prov}
    C.dump(rec, rec_path)
    print(f"status {status}  build exit {rc}  wall {wall:.1f} s  probe exit {rc_probe}  dependency modules built "
          f"{len(dep_built)}  vendored sha {vend['n_match']}/{vend['n_files']}  theorems {len(listed)}  "
          f"axiom lines {sum(len(v) for v in ax.values())}  rules {len(rules)}  -> {C.rel(rec_path)}")
    for k, c in checks.items():
        if not c["pass"]:
            print(f"  FAIL {k}: " + str({kk: vv for kk, vv in c.items() if kk != 'modules_built_in_log'})[:800])
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
