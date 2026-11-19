#!/usr/bin/env python
"""Step 6.1 (plan 003, M6): the cross-encoding report, rendered from the result JSON files only.

    python scripts/m6_report.py --out DIR            renders DIR/five_encodings_report.md, DIR/tables/*.csv, DIR/figures/*.pdf
    python scripts/m6_report.py --check [--out DIR]  re-renders into a temporary folder and compares byte for byte with DIR
                                                     (default results/report); exit 0 iff identical
    --with-m7                                        (step 7.6, plan 004 section 5) adds the variant `m7` (rows of T3, T4, T6 and the stacked-CX figure)
                                                     and the section on the compression loop (T8); valid with and without --check; the check re-renders
                                                     in the same mode.  Without the flag `counts/m7_*.json`, `verify/m7_*.json` and `compress/` are IGNORED.

Input: `<results>/{models,decoder,counts,verify,skqd}/*.json` (default `results/`; with --with-m7 also `<results>/compress/*.json`), nothing else.  One deliberate exception that
is not a result: the direction (x or y) of a link comes from the geometry class `skqd.lattice.Ladder` of the package.  Two more constants are read from code,
only with --with-m7, in the section T8: the evaluator's angles, eps and (theta, g^2, m) points of the compression loop (`fenc.compress.tasks`) and the package's
parameter line (`skqd.exact.mass_default`), so that the section states them without typing them.  Every
number in the report is either read from a JSON file or computed from numbers read from JSON files; the report states the file.
Every source JSON must have `git_dirty_study == false` and an empty `provenance_errors`, otherwise the run stops (ReportError).

Determinism (so that `--check` is byte-reproducible): files are read in sorted order; sums use math.fsum; floats are written with
repr (CSV) or a fixed format (markdown); no time stamps, no absolute paths; the figures are drawn with matplotlib's `Figure`
object (no pyplot, no display backend), a fixed font, and PDF metadata with the creation date omitted.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import pathlib
import sys
import tempfile

STUDY = pathlib.Path(__file__).resolve().parents[1]
REPORT_NAME = "five_encodings_report.md"
SOURCE_DIRS = ("models", "decoder", "counts", "verify", "skqd")
ENCODINGS = ("twelve", "spinnet", "lsh")                      # names only; every number comes from a JSON file
VARIANTS = ("general", "compressed")
VARIANTS_M7 = VARIANTS + ("m7",)     # with --with-m7
M7_PREFIX = "m7_"                    # counts/m7_*.json and verify/m7_*.json: read only with --with-m7
ERR_FLOOR = 1e-12            # presentation: errors below this are printed as "< 1e-12" (the CSV keeps the raw value)
PLOT_FLOOR = 1e-13           # presentation: figure values below this are drawn at this height
SHOW_SHOTS = (100, 10000, 100000)    # presentation: the shot values printed in the markdown tables T7b and T7c (CSV has all)
CX_PER_CP = 2     # a controlled-phase gate lowers to two CX (plus one-qubit phases); the other circuits of the report are counted lowered
LEVELS = ("0.01", "0.001")   # the error thresholds of the plan, as strings of the summary file; used as float(level)


class ReportError(Exception):
    """A source file is missing or unclean, or a cross-check between two source files fails."""


# --------------------------------------------------------------------------------------------------------------------
# formatting helpers
# --------------------------------------------------------------------------------------------------------------------
def mean(vs):
    vs = list(vs)
    return math.fsum(vs) / len(vs)


def stats(vs):
    vs = list(vs)
    return mean(vs), min(vs), max(vs)


def sci(x, d=2):
    """LaTeX scientific notation; values below ERR_FLOOR in modulus are printed as an upper limit."""
    if x is None:
        return "n/a"
    if abs(x) < ERR_FLOOR:
        return r"$<10^{-12}$"
    mant, exp = f"{x:.{d}e}".split("e")
    return f"${mant}\\cdot10^{{{int(exp)}}}$"


def sci_raw(x, d=2):
    """Scientific notation without the error floor (for quantities that are not errors)."""
    if x is None:
        return "n/a"
    mant, exp = f"{x:.{d}e}".split("e")
    if int(exp) == 0:
        return f"${mant}$"
    return f"${mant}\\cdot10^{{{int(exp)}}}$"


def fix(x, d=3):
    return "n/a" if x is None else f"{x:.{d}f}"


def rng_int(lo, hi):
    return f"{lo}" if lo == hi else f"{lo}–{hi}"


def rng_fix(lo, hi, d=3):
    return fix(lo, d) if lo == hi else f"{fix(lo, d)}–{fix(hi, d)}"


def num(v):
    """Integer-valued floats without decimals, others with two."""
    return str(int(v)) if float(v).is_integer() else f"{v:.2f}"


def yes_no(v):
    return "yes" if v else "no"


def pct(x, d=1):
    return f"{100 * x:.{d}f} %"


def lat(Lx):
    return f"2x{Lx}"


def enc_label(enc, nq=None):
    """LSH numbers always carry the register (audit 002 N3): `lsh` is the unsolved register with the virtual Abelian law kept."""
    if enc == "lsh":
        return f"lsh [{nq}-qubit unsolved register]" if nq is not None else "lsh [unsolved register]"
    return enc


def point_label(g2, m):
    return f"$g^2={g2:g}$, $m={m:g}$"


def sector_label(twoB):
    return f"$B={twoB // 2}$"


def csv_val(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return repr(v)
    return str(v)


class Table:
    """name, title, columns (header, formatter[, markdown header]), rows of raw values; renders to CSV (raw, ASCII header) and markdown (formatted; the
    optional third element replaces the header, e.g. with LaTeX)."""

    def __init__(self, name, title, columns):
        self.name, self.title, self.columns, self.rows = name, title, columns, []

    def add(self, *vals):
        assert len(vals) == len(self.columns), (self.name, len(vals), len(self.columns))
        self.rows.append(vals)

    def csv_text(self):
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow([c[0] for c in self.columns])
        for r in self.rows:
            w.writerow([csv_val(v) for v in r])
        return buf.getvalue()

    def md(self, md_rows=None, cols=None):
        rows = self.rows if md_rows is None else md_rows
        idx = list(range(len(self.columns))) if cols is None else list(cols)
        head = "| " + " | ".join((self.columns[i][2] if len(self.columns[i]) > 2 else self.columns[i][0]) for i in idx) + " |"
        sep = "|" + "|".join("---" for _ in idx) + "|"
        out = [head, sep]
        for r in rows:
            cells = []
            for i in idx:
                f, v = self.columns[i][1], r[i]
                cells.append(f(v) if f is not None else ("n/a" if v is None else str(v)))
            out.append("| " + " | ".join(cells) + " |")
        return "\n".join(out)


# --------------------------------------------------------------------------------------------------------------------
# loading
# --------------------------------------------------------------------------------------------------------------------
class Data:
    pass


def load(results_dir: pathlib.Path, with_m7: bool = False) -> Data:
    results_dir = pathlib.Path(results_dir)
    srcs = []
    for sub in SOURCE_DIRS + (("compress",) + M8_DIRS if with_m7 else ()):
        d = results_dir / sub
        if not d.is_dir():
            raise ReportError(f"missing source folder {d}")
        for f in sorted(d.glob("*.json")):
            if not with_m7 and sub in ("counts", "verify") and f.name.startswith(M7_PREFIX):
                continue                                  # without --with-m7 the M7 files are ignored (they must not change a default render)
            raw = f.read_bytes()
            try:
                data = json.loads(raw)
            except json.JSONDecodeError as e:
                raise ReportError(f"{sub}/{f.name}: not valid JSON ({e})")
            srcs.append({"rel": f"{sub}/{f.name}", "sha256": hashlib.sha256(raw).hexdigest(), "data": data})
    if not srcs:
        raise ReportError("no source JSON found")
    bad = []
    for s in srcs:
        p = s["data"].get("provenance") if isinstance(s["data"], dict) else None
        if not isinstance(p, dict):
            bad.append(f"{s['rel']}: no provenance block")
            continue
        s["prov"] = p
        if p.get("git_dirty_study") is not False:
            bad.append(f"{s['rel']}: git_dirty_study = {p.get('git_dirty_study')!r}")
        if p.get("provenance_errors"):
            bad.append(f"{s['rel']}: provenance_errors = {p.get('provenance_errors')!r}")
    if bad:
        raise ReportError("dirty or incomplete provenance (the report is refused):\n  " + "\n  ".join(bad))

    D = Data()
    D.srcs = srcs
    D.refs = None
    D.with_m7 = bool(with_m7)
    D.variants = VARIANTS_M7 if with_m7 else VARIANTS
    D.compress, D.angles, D.rerank = {}, {}, {}
    D.counts, D.verify, D.r05, D.decoder, D.skqd_files = {}, {}, {}, {}, []
    D.table_variants = D.skqd_summary = None
    for s in srcs:
        sub, d = s["rel"].split("/")[0], s["data"]
        if sub == "models":
            if "cells" in d:
                D.refs = d
        elif sub == "decoder":
            D.decoder[(d["encoding"], int(d["sectors"][next(iter(d["sectors"]))]["Lx"]), d.get("sector_known", True))] = d
        elif sub == "counts":
            if "terms" in d:
                D.counts[(d["variant"], d["encoding"], int(d["Lx"]))] = d
            elif "rows" in d:
                D.table_variants = d
        elif sub == "verify":
            if "entry" in d:
                D.r05[int(d["Lx"])] = d
            else:
                D.verify[(d["variant"], d["encoding"], int(d["Lx"]))] = d
        elif sub == "skqd":
            if "records" in d:
                D.skqd_files.append(d)
            elif "cells" in d:
                D.skqd_summary = d
        elif sub == "compress":
            D.compress[d["task"]] = d
        elif sub == "angles":
            D.angles[(d["variant"], d["encoding"], int(d["Lx"]))] = d
        elif sub == "rerank":
            D.rerank[d["task"]] = d
    if D.refs is None or not D.counts or not D.decoder or not D.skqd_files:
        raise ReportError("incomplete sources: need models/ks_references, counts, decoder and skqd job files")
    D.lattices = sorted({k[2] for k in D.counts})
    D.encs = [e for e in ENCODINGS if any(k[1] == e for k in D.counts)]
    D.records = [r for d in D.skqd_files for r in d["records"]]
    D.seeds = sorted({r["seed"] for r in D.records})
    D.shots = sorted({r["shots"] for r in D.records})
    D.points = sorted({(r["g2"], r["m"]) for r in D.records}, reverse=True)
    D.sectors = sorted({r["twoB"] for r in D.records})
    eps = {d["provenance"]["parameters"]["eps_T"] for d in D.counts.values()}
    if len(eps) != 1 or eps != {1e-6}:
        raise ReportError(f"counts files disagree on eps_T or it is not 1e-6 (the column names say T(1e-6)): {sorted(eps)}")
    D.eps_T = eps.pop()
    check_link_directions(D)
    check_pattern_cover(D)
    if with_m7:
        check_m7_sources(D)
        check_m8_sources(D)
    D.cells = {}
    for r in sorted(D.records, key=lambda r: (r["name"], r["Lx"], -r["g2"], r["twoB"], r["shots"], r["seed"])):
        D.cells.setdefault((r["name"], r["Lx"], r["g2"], r["twoB"], r["shots"]), []).append(r)
    return D


def ref_cell(D, Lx, g2, twoB):
    key = f"{lat(Lx)}|g2={g2:.1f}|2B={twoB}"
    if key not in D.refs["cells"]:
        raise ReportError(f"models/ks_references.json has no cell {key}")
    return D.refs["cells"][key]


def link_dirs(Lx):
    """Direction ('x' or 'y') of every link, by link index: geometry only (skqd.lattice.Ladder)."""
    for p in (str(STUDY.parent / "src"),):
        if p not in sys.path:
            sys.path.insert(0, p)
    from skqd.lattice import Ladder
    return [d for (_, _, d) in Ladder(Lx).links]


def nq(D, enc, Lx):
    n = D.counts[("general", enc, Lx)]["n_qubits"]
    for v in D.variants:
        if D.counts[(v, enc, Lx)]["n_qubits"] != n:
            raise ReportError(f"counts: n_qubits of {enc} 2x{Lx} differs between variants")
    for sk in (True, False):
        dd = D.decoder.get((enc, Lx, sk))
        if dd is not None:
            for s in dd["sectors"].values():
                if s["n_qubits"] != n:
                    raise ReportError(f"decoder n_qubits of {enc} 2x{Lx} differs from counts")
    return n


# --------------------------------------------------------------------------------------------------------------------
# tables
# --------------------------------------------------------------------------------------------------------------------
def t1_qubits(D):
    t = Table("T1_qubits", "T1 qubits", [
        ("encoding", None), ("lattice", None), ("data qubits", str), ("wires of a step, general", str), ("wires of a step, compressed", str),
        ("ancillas, general", str), ("ancillas, compressed", str), ("dim B=0", str), ("dim B=1", str)])
    for Lx in D.lattices:
        for e in D.encs:
            n = nq(D, e, Lx)
            sg, sc = D.counts[("general", e, Lx)]["steps"][0], D.counts[("compressed", e, Lx)]["steps"][0]
            t.add(enc_label(e, n), lat(Lx), n, sg["wires"], sc["wires"], sg["ancillas"], sc["ancillas"],
                  ref_cell(D, Lx, D.points[0][0], 0)["dim"], ref_cell(D, Lx, D.points[0][0], 2)["dim"])
    return t


def _reasons(by):
    return "; ".join(f"{k} {v:.3f}" for k, v in by.items() if v)


def t2_decoder(D):
    t = Table("T2_decoder", "T2 decoder strength", [
        ("encoding", None), ("lattice", None), ("sector", None), ("mode", None), ("strings tested", str), ("strings in the sector", str),
        ("single flips tested", str), ("undetected, sector known", str), ("detected fraction, sector known (operational)", lambda v: fix(v, 6)),
        ("random acceptance a, sector known", sci_raw), ("undetected, sector blind", str), ("detected fraction, sector blind", lambda v: fix(v, 6)),
        ("random acceptance a, sector blind", sci_raw), ("fraction of all single flips caught by each check, sector known (sums to the detected fraction)", None),
        ("fraction of all single flips caught by each check, sector blind", None)])
    for Lx in D.lattices:
        for e in D.encs:
            k, b = D.decoder.get((e, Lx, True)), D.decoder.get((e, Lx, False))
            if k is None or b is None:
                raise ReportError(f"decoder files of {e} 2x{Lx}: need both the sector-known and the sector-blind file")
            for sec in sorted(k["sectors"]):
                sk, sb = k["sectors"][sec], b["sectors"][sec]
                if sb["with_sector"]["detected"] != sk["detected"] or sb["flips"] != sk["flips"]:
                    raise ReportError(f"decoder {e} 2x{Lx} {sec}: the 'with_sector' block of the blind file differs from the sector-known file")
                mode = k["mode"] if k["mode"] == "exhaustive" else f"sampled ({sk['strings_tested']} of {sk['n_strings']} strings)"
                t.add(enc_label(e, sk["n_qubits"]), lat(Lx), sector_label(sk["twoB"]), mode, sk["strings_tested"], sk["n_strings"], sk["flips"],
                      sk["flips"] - sk["detected"], sk["detected_fraction"], sk["random_acceptance"],
                      sb["flips"] - sb["detected"], sb["detected_fraction"], sb["random_acceptance"],
                      _reasons(sk["detected_by_fraction"]), _reasons(sb["detected_by_fraction"]))
    return t


def vnames(D, conj="and"):
    """'`general` and `compressed`' (default render) or '`general`, `compressed` and `m7`' (--with-m7)."""
    return f"`general`, `compressed` {conj} `m7`" if D.with_m7 else f"`general` {conj} `compressed`"


def entry_label(term):
    """The 'archive entry' cell of T3: the su2qc-encoding archive id of a plaquette, or (variant m7) the loop entries a circuit was built from."""
    if term.get("variant") == "m7" and term.get("m7_all"):
        return "loop: " + ", ".join(term["m7_all"])
    return term.get("archive_id")


def _group_label(term, dirs):
    kind = term["kind"]
    if kind == "hop":
        lab = f"hop, {dirs[term['index']]}-links"
        if term.get("hop_construction"):
            lab += f", {term['hop_construction']}" + ("" if term.get("default") else " (not used in the step)")
        return lab
    return kind


def t3_terms(D):
    """T3: gates per term; `terms` CSV has every term, the markdown table every group (term type)."""
    cols = [("encoding", None), ("lattice", None), ("variant", None), ("term", None), ("kind / link type", None), ("construction", None),
            ("CX", str), ("rotations", str), ("T fixed", str), ("T(1e-6)", str), ("CZ all-to-all, mean of seeds", num),
            ("CZ min over seeds", str), ("CZ max over seeds", str), ("logical depth", str), ("data qubits", str), ("ancillas", str),
            ("wires", str), ("archive entry", None), ("derived", None)]
    terms = Table("T3_terms", "T3 gates per term (every term)", cols)
    gcols = [("encoding", None), ("lattice", None), ("variant", None), ("term type", None), ("terms", str), ("CX per term", None),
             ("rotations per term", None), ("T(1e-6) per term", None), ("CZ all-to-all, mean over seeds 7/8/9, per term", None),
             ("largest seed spread of a term (max-min)", str), ("logical depth per term", None), ("ancillas", None), ("wires", None)]
    groups = Table("T3_term_types", "T3 gates per term type", gcols)
    for e in D.encs:
        for Lx in D.lattices:
            dirs = link_dirs(Lx)
            for v in D.variants:
                c = D.counts[(v, e, Lx)]
                seeds = None
                buckets = {}
                for term in c["terms"]:
                    cz = term["cz_all_to_all"]
                    per = [x["cz"] for _, x in sorted(cz["per_seed"].items())]
                    lg = term["logical"]
                    lab = _group_label(term, dirs)
                    row = [enc_label(e, c["n_qubits"]), lat(Lx), v, term["term"], lab, term["construction"], lg["cx"], lg["n_rot"], lg["t_fixed"],
                           term["T_1e-6"], mean(per), min(per), max(per), lg["depth"], term["data_qubits"], term["ancillas"], term["wires"],
                           entry_label(term), term.get("derived")]
                    terms.add(*row)
                    buckets.setdefault(lab, []).append((term, mean(per), max(per) - min(per)))
                for lab in buckets:
                    b = buckets[lab]
                    f = lambda g: rng_int(min(g(x[0]) for x in b), max(g(x[0]) for x in b))
                    czm = [x[1] for x in b]
                    groups.add(enc_label(e, c["n_qubits"]), lat(Lx), v, lab, len(b),
                               f(lambda x: x["logical"]["cx"]), f(lambda x: x["logical"]["n_rot"]), f(lambda x: x["T_1e-6"]),
                               (f"{num(min(czm))}–{num(max(czm))}" if min(czm) != max(czm) else num(czm[0])), max(x[2] for x in b),
                               f(lambda x: x["logical"]["depth"]), f(lambda x: x["ancillas"]), f(lambda x: x["wires"]))
    return terms, groups


def step_shares(step):
    """CX and T(1e-6) per share (diag / hop / plaq / transcoder) from the circuits of a step."""
    out = {k: {"n": 0, "cx": 0, "T": 0} for k in ("diag", "hop", "plaq", "transcoder")}
    for c in step["circuits"]:
        k = "transcoder" if c["kind"].startswith("transcoder") else c["kind"]
        out[k]["n"] += 1
        out[k]["cx"] += c["logical"]["cx"]
        out[k]["T"] += c["T_1e-6"]
    return out


def t4_steps(D):
    cols = [("encoding", None), ("lattice", None), ("variant", None), ("circuits", str), ("CX", str), ("T(1e-6)", str), ("rotations", str),
            ("T fixed", str), ("synthesis error bound (rotations × 1e-6)", sci_raw), ("CZ all-to-all, mean over seeds", num),
            ("CZ min", str), ("CZ max", str), ("CZ mode", None), ("logical depth (whole step)", str), ("wires", str), ("ancillas", str)]
    tot = Table("T4_steps", "T4 per step: totals", cols)
    scols = [("encoding", None), ("lattice", None), ("variant", None), ("CX", str), ("T(1e-6)", str)]
    for k in ("hop", "plaq", "diag", "transcoder"):
        scols += [(f"{k} CX", str), (f"{k} CX share", lambda v: pct(v)), (f"{k} T(1e-6)", str)]
    sh = Table("T4_step_shares", "T4 per step: shares", scols)
    for e in D.encs:
        for Lx in D.lattices:
            for v in D.variants:
                c = D.counts[(v, e, Lx)]
                s = c["steps"][0]
                cz = [x["cz"] for _, x in sorted(s["cz"]["per_seed"].items())]
                lg = s["logical_sum_of_circuits"]
                if not s["logical_additive"]:
                    raise ReportError(f"counts {v} {e} 2x{Lx}: the step logical counts are not additive")
                tot.add(enc_label(e, c["n_qubits"]), lat(Lx), v, s["n_circuits"], lg["cx"], s["T_1e-6"], lg["n_rot"], lg["t_fixed"],
                        lg["n_rot"] * c["provenance"]["parameters"]["eps_T"], mean(cz), min(cz), max(cz), s["cz_mode"],
                        s["logical_whole_step"]["depth"], s["wires"], s["ancillas"])
                shares = step_shares(s)
                if sum(x["cx"] for x in shares.values()) != lg["cx"] or sum(x["T"] for x in shares.values()) != s["T_1e-6"]:
                    raise ReportError(f"counts {v} {e} 2x{Lx}: shares do not add up to the step total")
                row = [enc_label(e, c["n_qubits"]), lat(Lx), v, lg["cx"], s["T_1e-6"]]
                for k in ("hop", "plaq", "diag", "transcoder"):
                    row += [shares[k]["cx"], shares[k]["cx"] / lg["cx"], shares[k]["T"]]
                sh.add(*row)
    # cross-check against table_variants (when present)
    if D.table_variants is not None:
        for r in D.table_variants["rows"]:
            for v in D.variants:
                c = D.counts.get((v, r["encoding"], r["Lx"]))
                if c is None or v not in r:                      # table_variants.json knows general and compressed only
                    continue
                s = c["steps"][0]
                if r[v]["cx"] != s["logical_sum_of_circuits"]["cx"] or r[v]["T_1e-6"] != s["T_1e-6"]:
                    raise ReportError(f"table_variants.json disagrees with counts/{v}_{r['encoding']}_2x{r['Lx']}.json")
                sh_ = step_shares(s)
                for k in ("diag", "hop", "plaq", "transcoder"):
                    if r[v]["shares"][k]["cx"] != sh_[k]["cx"] or r[v]["shares"][k]["T_1e-6"] != sh_[k]["T"]:
                        raise ReportError(f"table_variants.json shares disagree with counts for {v} {r['encoding']} 2x{r['Lx']} {k}")
    return tot, sh


def package_cx_lowered(ps):
    """Package step CX with its `cp` gates lowered to CX (CX_PER_CP each), the counting of every other circuit of the report; `cp` read from the JSON."""
    return ps["cx"] + CX_PER_CP * ps["ir_gates"].get("cp", 0)


def t5_package(D):
    t = Table("T5_package_baseline", "T5 spin-network package synthesis baseline", [
        ("lattice", None), ("package CX (raw IR count, cp not lowered)", str), ("package cp gates", str),
        ("package CX, cp lowered to CX (counting of the other columns)", str), ("package continuous-angle gates (ry + unitary1q + p + cp)", str),
        ("package T(1e-6)", None), ("general CX", str), ("general T(1e-6)", str), ("compressed CX", str), ("compressed T(1e-6)", str),
        ("package CX (cp lowered) minus general CX", str), ("package gate list", None)])
    if D.table_variants is None:
        return t
    for r in sorted(D.table_variants["rows"], key=lambda r: r["Lx"]):
        ps = r.get("package_synthesis")
        if r["encoding"] != "spinnet" or ps is None:
            continue
        g = ps["ir_gates"]
        cont = sum(g.get(k, 0) for k in ("ry", "unitary1q", "p", "cp"))
        gen, comp = r["general"], r["compressed"]
        t.add(lat(r["Lx"]), ps["cx"], g.get("cp", 0), package_cx_lowered(ps), cont, "not computed (continuous-angle gates; they could be synthesised like rz, which was not done)",
              gen["cx"], gen["T_1e-6"], comp["cx"], comp["T_1e-6"], package_cx_lowered(ps) - gen["cx"], ", ".join(f"{k}: {v}" for k, v in sorted(g.items())))
    return t


def t6_archive(D):
    """Archive circuits on the ladder: per plaquette family, general against compressed (and m7), with the verification errors."""
    cols6 = [
        ("encoding", None), ("lattice", None), ("plaquettes", str), ("archive entry", None), ("derived", None),
        ("CX general", None), ("T(1e-6) general", None), ("CX compressed", None), ("T(1e-6) compressed", None),
        ("wires general", None), ("wires compressed", None), ("max verification error of the compressed plaquettes", sci_raw)]
    if D.with_m7:
        cols6 += [("CX m7", None), ("T(1e-6) m7", None), ("wires m7", None), ("max verification error of the m7 plaquettes", sci_raw),
                  ("loop entries in the m7 plaquettes", None)]
    p = Table("T6_plaquettes", "T6 plaquette circuits, general against compressed" + (" and m7" if D.with_m7 else ""), cols6)
    for e in D.encs:
        for Lx in D.lattices:
            g = [x for x in D.counts[("general", e, Lx)]["terms"] if x["kind"] == "plaq"]
            c = [x for x in D.counts[("compressed", e, Lx)]["terms"] if x["kind"] == "plaq"]
            vd = D.verify.get(("compressed", e, Lx))
            err = max(x["error"] for x in vd["terms"] if x["term"].startswith("plaq")) if vd else None
            ids = sorted({str(x["archive_id"]) if x.get("archive_id") else "none (derived)" for x in c})
            der = sorted({bool(x.get("derived")) for x in c})
            r = lambda xs, f: rng_int(min(f(x) for x in xs), max(f(x) for x in xs))
            row6 = [enc_label(e, D.counts[("general", e, Lx)]["n_qubits"]), lat(Lx), len(c), ", ".join(ids), ", ".join(str(x).lower() for x in der),
                    r(g, lambda x: x["logical"]["cx"]), r(g, lambda x: x["T_1e-6"]), r(c, lambda x: x["logical"]["cx"]),
                    r(c, lambda x: x["T_1e-6"]), r(g, lambda x: x["wires"]), r(c, lambda x: x["wires"]), err]
            if D.with_m7:
                m = [x for x in D.counts[("m7", e, Lx)]["terms"] if x["kind"] == "plaq"]
                vm = D.verify.get(("m7", e, Lx))
                errm = max(x["error"] for x in vm["terms"] if x["term"].startswith("plaq")) if vm else None
                row6 += [r(m, lambda x: x["logical"]["cx"]), r(m, lambda x: x["T_1e-6"]), r(m, lambda x: x["wires"]), errm,
                         ", ".join(sorted({y for x in m for y in x.get("m7_all", [])})) or "none"]
            p.add(*row6)
    f2 = Table("T6_r05_F2_005", "T6 archive entry r05-F2-005 (twelve)", [
        ("lattice", None), ("plaquette rows (plaquettes x points)", str), ("as is (outer wires kept)", None),
        ("outer wires kept at zero: smallest error", sci_raw), ("outer wires kept at zero: CX", None), ("rewired to the Gauss-law parity: largest error", sci_raw),
        ("rewired: CX", None), ("rewired: extra read qubits", None), ("rewired: wires", None), ("T(1e-6)", None)])
    for Lx in sorted(D.r05):
        d = D.r05[Lx]
        rows = d["rows"]
        refused = all(x["none"]["refused"] for x in rows)
        msg = rows[0]["none"]["message"] if refused else "NOT refused"
        f2.add(lat(Lx), len(rows), ("refused: " + msg) if refused else msg, min(x["zero"]["error"] for x in rows),
               rng_int(min(x["zero"]["cx"] for x in rows), max(x["zero"]["cx"] for x in rows)), max(x["gauss"]["error"] for x in rows),
               rng_int(min(x["gauss"]["cx"] for x in rows), max(x["gauss"]["cx"] for x in rows)),
               rng_int(min(x["gauss"]["read_qubits_appended"] for x in rows), max(x["gauss"]["read_qubits_appended"] for x in rows)),
               rng_int(min(x["gauss"]["wires"] for x in rows), max(x["gauss"]["wires"] for x in rows)),
               "not computed (the verdict step counts CX only)")
    return p, f2


# ---- SKQD ----------------------------------------------------------------------------------------------------------
def cell_keys(D):
    return [(Lx, g2, twoB) for Lx in D.lattices for (g2, _) in D.points for twoB in D.sectors]


def m_of(D, g2):
    return next(m for (g, m) in D.points if g == g2)


def first_shots(D, enc, Lx, g2, twoB, level):
    for n in D.shots:
        rs = D.cells.get((enc, Lx, g2, twoB, n), [])
        if len(rs) == len(D.seeds) and max(r["error"] for r in rs) <= level:
            return n
    return None


def never_back(D, enc, Lx, g2, twoB, level):
    """True if, from the first grid value on, the maximum over seeds stays <= level at every larger shot value."""
    f = first_shots(D, enc, Lx, g2, twoB, level)
    if f is None:
        return True
    return all(max(r["error"] for r in D.cells[(enc, Lx, g2, twoB, n)]) <= level for n in D.shots if n >= f)


def n_circuits(D, enc, Lx, g2, twoB):
    return D.cells[(enc, Lx, g2, twoB, D.shots[0])][0]["n_circuits"]


def t7_shots_needed(D):
    t = Table("T7_shots_needed", "T7a shots needed", [
        ("lattice", None), ("g2", None), ("m", None), ("sector", None), ("circuits per cell", str), ("error threshold", None),
        ("encoding", None), ("shots per circuit (max over 5 seeds <= threshold)", None), ("total shots (circuits x shots)", None), ("gap E1-E0 of the sector", None)])
    for (Lx, g2, twoB) in cell_keys(D):
        for lv in LEVELS:
            for e in D.encs:
                f = first_shots(D, e, Lx, g2, twoB, float(lv))
                nc = n_circuits(D, e, Lx, g2, twoB)
                t.add(lat(Lx), g2, m_of(D, g2), sector_label(twoB), nc, float(lv), enc_label(e, nq(D, e, Lx)), f, None if f is None else f * nc, gap_of(D, Lx, g2, twoB))
    return t


def t7_detail(D):
    cols = [("lattice", None), ("g2", None), ("m", None), ("sector", None), ("encoding", None), ("shots per circuit", str),
            ("total shots", str), ("seeds", str), ("error mean", sci), ("error min", sci), ("error max", sci), ("subspace size mean", lambda v: fix(v, 1)),
            ("size min", str), ("size max", str), ("sector dimension", str), ("captured weight mean (primary support metric)", lambda v: fix(v, 6)),
            ("captured weight min", lambda v: fix(v, 6)), ("captured weight max", lambda v: fix(v, 6)),
            ("recall mean (tie-dependent)", lambda v: fix(v, 4)), ("recall min", lambda v: fix(v, 4)), ("recall max", lambda v: fix(v, 4)),
            ("exact support size", str), ("false positives max", str)]
    t = Table("T7_skqd_by_shots", "T7b SKQD against shots", cols)
    for (Lx, g2, twoB) in cell_keys(D):
        for e in D.encs:
            for n in D.shots:
                rs = D.cells.get((e, Lx, g2, twoB, n))
                if not rs:
                    continue
                em, e0, e1 = stats(r["error"] for r in rs)
                sm, s0, s1 = stats(r["size"] for r in rs)
                cm, c0, c1 = stats(r["captured_weight"] for r in rs)
                rm, r0, r1 = stats(r["recall"] for r in rs)
                t.add(lat(Lx), g2, m_of(D, g2), sector_label(twoB), enc_label(e, nq(D, e, Lx)), n, n * rs[0]["n_circuits"], len(rs),
                      em, e0, e1, sm, s0, s1, rs[0]["dim"], cm, c0, c1, rm, r0, r1, rs[0]["exact_support_size"],
                      max(r["false_positives"] for r in rs))
    return t


def twelve_vs_unit(D):
    """Pairs (cell, shots): mean error and size of twelve against spinnet (= lsh)."""
    t = Table("T7_twelve_vs_unit", "T7c twelve against the unit codecs", [
        ("lattice", None), ("g2", None), ("sector", None), ("shots per circuit", str), ("error mean twelve", sci), (f"error mean spinnet (= lsh [{lsh_registers(D)}-qubit unsolved register])", sci),
        ("error ratio twelve / spinnet", lambda v: "n/a" if v is None else f"{v:.2f}"), ("size mean twelve", lambda v: fix(v, 1)),
        ("size mean spinnet (= lsh)", lambda v: fix(v, 1)), ("size ratio", lambda v: fix(v, 3)), ("subspaces equal (all seeds)", yes_no)])
    for (Lx, g2, twoB) in cell_keys(D):
        for n in D.shots:
            a, b = D.cells.get(("twelve", Lx, g2, twoB, n)), D.cells.get(("spinnet", Lx, g2, twoB, n))
            if not a or not b:
                continue
            ea, eb = mean(r["error"] for r in a), mean(r["error"] for r in b)
            sa, sb = mean(r["size"] for r in a), mean(r["size"] for r in b)
            same = all(x["indices_sha256"] == y["indices_sha256"] for x, y in zip(a, b))
            t.add(lat(Lx), g2, sector_label(twoB), n, ea, eb, (ea / eb) if (abs(ea) >= ERR_FLOOR and abs(eb) >= ERR_FLOOR) else None, sa, sb, sa / sb, same)
    return t


def t7_cert(D):
    t = Table("T7_certificates", "T7d certificates", [
        ("lattice", None), ("g2", None), ("sector", None), ("encoding", None), ("records", str), ("variational_ok", str),
        ("gap_assumption_holds", str), ("weinstein contains E0 (among gap holds)", str),
        ("kato_temple_exact_E1 available (simulator only)", str), ("kato_temple_exact_E1 contains E0 (simulator only)", str),
        ("largest shots: records with a certified bound", str), ("largest shots: largest certified width r_H over those", lambda v: "none" if v is None else sci_raw(v)),
        ("gap E1-E0 of the sector", sci_raw)])
    for (Lx, g2, twoB) in cell_keys(D):
        for e in D.encs:
            rs = [r for n in D.shots for r in D.cells.get((e, Lx, g2, twoB, n), [])]
            gap = [r for r in rs if r["gap_assumption_holds"]]
            kt = [r for r in rs if r["kato_temple_exact_E1"] is not None]
            top = D.cells.get((e, Lx, g2, twoB, D.shots[-1]), [])
            topgap = [r for r in top if r["gap_assumption_holds"]]
            t.add(lat(Lx), g2, sector_label(twoB), enc_label(e, nq(D, e, Lx)), len(rs), sum(1 for r in rs if r["variational_ok"]), len(gap),
                  sum(1 for r in gap if r["weinstein_contains_E0"]), len(kt),
                  sum(1 for r in kt if r["kato_temple_exact_E1"][0] <= r["E0"] + 1e-10), f"{len(topgap)} of {len(top)}",
                  max((r["rH"] for r in topgap), default=None), gap_of(D, Lx, g2, twoB))
    return t


def skqd_checks(D):
    """Integrity statements computed from the records."""
    ck = {}
    ck["records"] = len(D.records)
    ck["variational_ok"] = sum(1 for r in D.records if r["variational_ok"] is True)
    ck["rejected_shots"] = sum(sum(r["rejected"].values()) for r in D.records)
    pairs = same = 0
    for k, rs in D.cells.items():
        if k[0] != "spinnet":
            continue
        ls = D.cells.get(("lsh",) + k[1:])
        if ls:
            for a, b in zip(rs, ls):
                pairs += 1
                same += a["indices_sha256"] == b["indices_sha256"]
    ck["spinnet_lsh_pairs"], ck["spinnet_lsh_equal"] = pairs, same
    tri = tri_eq = 0
    for k, rs in D.cells.items():
        if k[0] == "twelve" and k[1] == 2:
            a, b = D.cells.get(("spinnet",) + k[1:]), D.cells.get(("lsh",) + k[1:])
            if a and b:
                for x, y, z in zip(rs, a, b):
                    tri += 1
                    tri_eq += x["indices_sha256"] == y["indices_sha256"] == z["indices_sha256"]
    ck["triples_2x2"], ck["triples_2x2_equal"] = tri, tri_eq
    # compare with the summary file of the M5 step, if it is there
    ck["summary_agrees"] = None
    if D.skqd_summary is not None:
        bad = 0
        n = 0
        for key, c in D.skqd_summary["cells"].items():
            for lv in LEVELS:
                n += 1
                mine = first_shots(D, c["encoding"], int(c["lattice"].split("x")[1]), c["g2"], c["twoB"], float(lv))
                bad += (c["first_shots_max_error_le"].get(lv if lv in c["first_shots_max_error_le"] else f"{float(lv):g}") != mine)
        ck["summary_agrees"] = (n, bad)
    ck["never_back"] = all(never_back(D, e, Lx, g2, twoB, float(lv)) for e in D.encs for (Lx, g2, twoB) in cell_keys(D) for lv in LEVELS)
    return ck


# --------------------------------------------------------------------------------------------------------------------
# figures
# --------------------------------------------------------------------------------------------------------------------
PDF_META = {"Creator": "scripts/m6_report.py", "Producer": "matplotlib", "CreationDate": None, "Title": None, "Author": None}
COLORS = {"twelve": "#1f77b4", "spinnet": "#d95f02", "lsh": "#1b9e77"}
LINESTYLE = ("-", "--")


def _fig_bytes(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="pdf", metadata=PDF_META)
    return buf.getvalue()


def _setup():
    import matplotlib
    from matplotlib.figure import Figure
    rc = {"font.family": "DejaVu Sans", "mathtext.fontset": "dejavusans", "pdf.fonttype": 3, "font.size": 8, "axes.titlesize": 8,
          "axes.labelsize": 8, "legend.fontsize": 6.5, "axes.grid": True, "grid.alpha": 0.3, "lines.linewidth": 1.2}
    matplotlib.rcParams.update(rc)
    return Figure


def fig_vs_shots(D, key, ylabel, floor=None, size_lines=False):
    Figure = _setup()
    nrow, ncol = len(D.lattices), len(D.sectors)
    fig = Figure(figsize=(3.4 * ncol, 2.6 * nrow), layout="constrained")
    axes = fig.subplots(nrow, ncol, squeeze=False)
    for i, Lx in enumerate(D.lattices):
        for j, twoB in enumerate(D.sectors):
            ax = axes[i][j]
            for pi, (g2, m) in enumerate(D.points):
                for e in D.encs:
                    xs, mu, lo, hi = [], [], [], []
                    for n in D.shots:
                        rs = D.cells.get((e, Lx, g2, twoB, n))
                        if not rs:
                            continue
                        v = [r[key] for r in rs]
                        xs.append(n)
                        mu.append(mean(v))
                        lo.append(min(v))
                        hi.append(max(v))
                    if floor is not None:
                        mu, lo, hi = ([max(a, floor) for a in s] for s in (mu, lo, hi))
                    wide = e == "spinnet"
                    ax.plot(xs, mu, LINESTYLE[pi % 2], color=COLORS[e], lw=3.2 if wide else 1.1, alpha=0.45 if wide else 1.0)
                    if e != "lsh":                                  # lsh has the same subspaces as spinnet: no second band
                        ax.fill_between(xs, lo, hi, color=COLORS[e], alpha=0.08, lw=0)
            if floor is not None:
                for lv in LEVELS:
                    ax.axhline(float(lv), color="k", lw=0.5, ls=":")
            if size_lines:
                r0 = D.cells[(D.encs[0], Lx, D.points[0][0], twoB, D.shots[0])][0]
                ax.axhline(r0["dim"], color="0.4", lw=0.6, ls="-.")
            ax.set_xscale("log")
            ax.set_yscale("log")
            if size_lines:
                from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter
                dim = D.cells[(D.encs[0], Lx, D.points[0][0], twoB, D.shots[0])][0]["dim"]
                lo_, hi_ = ax.get_ylim()
                cand = [m_ * 10 ** k for k in range(0, 7) for m_ in ((1, 2, 5) if hi_ / lo_ >= 10 else (1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 6, 7, 8, 9))]
                ticks = [t_ for t_ in cand if lo_ <= t_ <= hi_ and abs(math.log10(t_ / dim)) > 0.12] + [dim]
                ax.yaxis.set_major_locator(FixedLocator(sorted(ticks)))
                ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
                ax.yaxis.set_minor_formatter(NullFormatter())
            ax.set_title(f"2x{Lx}, B={twoB // 2}")
            if i == nrow - 1:
                ax.set_xlabel("shots per circuit")
            if j == 0:
                ax.set_ylabel(ylabel)
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], color=COLORS[e], lw=3.2 if e == "spinnet" else 1.1, alpha=0.45 if e == "spinnet" else 1.0, label=e) for e in D.encs]
    handles += [Line2D([], [], color="k", ls=LINESTYLE[i % 2], lw=1.1, label=f"$g^2={g2:g}$") for i, (g2, _) in enumerate(D.points)]
    fig.legend(handles=handles, loc="outside lower center", ncol=len(handles), frameon=False)
    return fig


def fig_stacked_cx(D, steps_tot, shares):
    Figure = _setup()
    fig = Figure(figsize=(3.6 * len(D.lattices), 3.6), layout="constrained")
    axes = fig.subplots(1, len(D.lattices), squeeze=False)[0]
    comps = ("hop", "plaq", "diag", "transcoder")
    cols = {"hop": "#7570b3", "plaq": "#e7298a", "diag": "#66a61e", "transcoder": "#e6ab02"}
    for ax, Lx in zip(axes, D.lattices):
        labels, data, tvals = [], {k: [] for k in comps}, []
        for e in D.encs:
            for v in D.variants:
                s = step_shares(D.counts[(v, e, Lx)]["steps"][0])
                labels.append(f"{e}\n{v}")
                for k in comps:
                    data[k].append(s[k]["cx"])
                tvals.append(D.counts[(v, e, Lx)]["steps"][0]["T_1e-6"])
        bottom = [0] * len(labels)
        for k in comps:
            ax.bar(range(len(labels)), data[k], bottom=bottom, color=cols[k], label=k, width=0.75)
            bottom = [b + x for b, x in zip(bottom, data[k])]
        top = max(bottom)
        for i, (b, tv) in enumerate(zip(bottom, tvals)):
            ax.text(i, b + 0.01 * top, f"{b}\nT={tv}", ha="center", va="bottom", fontsize=5.5)
        ax.set_ylim(0, top * 1.22)
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, fontsize=5.5)
        ax.set_title(f"2x{Lx}")
        ax.set_ylabel("CX per step")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncol=len(labels), frameon=False)
    return fig


# --------------------------------------------------------------------------------------------------------------------
# text
# --------------------------------------------------------------------------------------------------------------------
def prov_table(D):
    t = Table("provenance", "Provenance of every source file", [
        ("file", None), ("sha256", None), ("git commit", None), ("git_dirty_study", None), ("git_dirty_package_src", None),
        ("git_dirty_data", None), ("package commit", None), ("run (UTC)", None)])
    for s in D.srcs:
        p = s["prov"]
        t.add(s["rel"], s["sha256"], p.get("git_commit"), p.get("git_dirty_study"), p.get("git_dirty_package_src"), p.get("git_dirty_data"),
              p.get("package_commit"), p.get("timestamp_utc"))
    return t


def sampled_rows_text(D):
    """'`twelve` at 2x4, B=0: 2000 of 2704486 strings; B=1: ...' for every sampled decoder file (sector-known statistic)."""
    parts = []
    for (e, Lx, sk), d in sorted(D.decoder.items()):
        if d["mode"] == "sampled" and sk:
            secs = "; ".join(f"{sector_label(s['twoB'])}: {s['strings_tested']} of {s['n_strings']} strings"
                             for s in sorted(d["sectors"].values(), key=lambda s: s["twoB"]))
            parts.append(f"`{e}` at {lat(Lx)}, {secs}")
    return "; ".join(parts) if parts else "none in this data set"


def sampled_decoder_text(D):
    """Zero-failure statement for the sampled decoder rows, once per (encoding, lattice), per sector, with a rule-of-three bound.
    Unit: the fraction of sampled strings that have an undetected single flip (a string fails if at least one of its flips is undetected),
    assuming independent strings; confidence 95 %."""
    parts = []
    for (e, Lx, sk), d in sorted(D.decoder.items()):
        if d["mode"] != "sampled" or not sk:
            continue
        secs = sorted(d["sectors"].values(), key=lambda s: s["twoB"])
        labels = ", ".join(sector_label(x["twoB"]) for x in secs)
        fl = sorted({x["flips"] for x in secs})
        se = sorted({x["detected_fraction_stderr"] for x in secs})
        flips = f"{fl[0]} flips per sector" if len(fl) == 1 else " and ".join(f"{x['flips']}" for x in secs) + " flips in the respective sectors"
        ses = f"{se[0]!r} in each sector" if len(se) == 1 else ", ".join(repr(x["detected_fraction_stderr"]) for x in secs) + " in the respective sectors"
        ns = sorted({x["strings_tested"] for x in secs})
        if all(x["detected"] == x["flips"] for x in secs) and len(ns) == 1:
            n = ns[0]
            parts.append(f"`{e}` {lat(Lx)}, per sector ({labels}): 0 of {n} sampled strings had an undetected flip (no undetected flip among {flips}; stored standard error {ses}); "
                         f"rule of three: the fraction of strings with an undetected flip is below $3/{n}={3.0 / n:.2g}$ at 95 % confidence, assuming independent strings, "
                         "under the sampling distribution (a uniform label of the sector, then a string with its Born probability), not uniformly over all accepted strings")
        else:
            parts.append(f"`{e}` {lat(Lx)}: " + "; ".join(f"{sector_label(x['twoB'])}: {x['flips'] - x['detected']} undetected of {x['flips']} flips in {x['strings_tested']} strings" for x in secs))
    return "; ".join(parts)


def cost_point(D):
    """(g2, m, {Lx: theta}) at which the gate counts were made; read from the counts files, all of which must agree."""
    pts, th = set(), {}
    for (v, e, Lx), d in sorted(D.counts.items()):
        pr = d["provenance"]["parameters"]
        pts.add((pr["g2"], pr["m"]))
        if th.setdefault(Lx, pr["theta"]) != pr["theta"]:
            raise ReportError(f"counts files of {lat(Lx)} disagree on theta")
    if len(pts) != 1:
        raise ReportError(f"counts files disagree on (g2, m): {sorted(pts)}")
    g2, m = next(iter(pts))
    return g2, m, th


def cost_point_text(D):
    g2, m, th = cost_point(D)
    others = [point_label(g, mm) for g, mm in D.points if (g, mm) != (g2, m)]
    return (f"**Gate counts, $T(10^{{-6}})$ and CZ exist for one parameter point only: {point_label(g2, m)}, with the angle $\\theta=\\Delta t$ of the $B=0$ sector of that point "
            f"($\\theta={', '.join(f'{th[Lx]:.3g}' for Lx in D.lattices)}$ at {', '.join(lat(Lx) for Lx in D.lattices)}; `parameters.theta` of the counts files).** "
            "CX and CZ do not depend on $\\theta$, $T(10^{-6})$ does (the rotation angles change). "
            + (f"The point{'s' if len(others) > 1 else ''} {'; '.join(others)} {'were' if len(others) > 1 else 'was'} not costed; the verification (T6) and SKQD (T7) cover all points." if others else ""))


def max_cz_spread(D):
    sp = 0
    for d in D.counts.values():
        rows = [t["cz_all_to_all"]["per_seed"] for t in d["terms"]] + [st["cz"]["per_seed"] for st in d["steps"]]
        for ps in rows:
            v = [x["cz"] for x in ps.values()]
            sp = max(sp, max(v) - min(v))
    return sp


def _verify_files(D):
    """(name, data) of every verification file: general / compressed ones and the r05-F2-005 ones."""
    out = [(f"verify/{v}_{e}_2x{Lx}.json", d) for (v, e, Lx), d in sorted(D.verify.items())]
    out += [(f"verify/twelve_r05_F2_005_2x{Lx}.json", d) for Lx, d in sorted(D.r05.items())]
    return out


def verify_term_rows(d):
    return d.get("terms") or d.get("rows") or []


def check_pattern_cover(D):
    """A mixed or old set of verification files must not render: every file declares a pattern-complete cover, every term row has
    `n_label_cover`, and the plaquette rows have no added columns (the cover of a plaquette is its label cover)."""
    bad = []
    for name, d in _verify_files(D):
        cover = d["provenance"].get("parameters", {}).get("cover")
        if not (isinstance(cover, str) and cover.startswith("pattern-complete")):
            bad.append(f"{name}: provenance.parameters.cover = {cover!r} does not start with 'pattern-complete'")
        rows = verify_term_rows(d)
        miss = [t.get("term") for t in rows if "n_label_cover" not in t]
        if miss:
            bad.append(f"{name}: {len(miss)} term row(s) without n_label_cover (first: {miss[0]})")
        for t in rows:
            if str(t.get("term", "")).startswith("plaq") and "n_label_cover" in t and t["n_columns"] != t["n_label_cover"]:
                bad.append(f"{name}: plaquette row {t['term']} has n_columns {t['n_columns']} != n_label_cover {t['n_label_cover']}")
    if bad:
        raise ReportError("verification files are not a pattern-complete set (the report is refused):\n  " + "\n  ".join(bad))


def cover_text(D):
    """Rows with added columns and the total of added columns per encoding, from the verification files."""
    per = {}
    for (v, e, Lx), d in sorted(D.verify.items()):
        if v == "m7":
            continue                                     # the m7 files verify every term; they are described in the loop section (T8)
        for t in verify_term_rows(d):
            add = t["n_columns"] - t["n_label_cover"]
            r = per.setdefault(e, [0, 0, 0])
            r[0] += 1
            if add > 0:
                r[1] += 1
                r[2] += add
    return "; ".join(f"{e}: {per[e][1]} of {per[e][0]} term rows, {per[e][2]} added columns" for e in D.encs if e in per)


def check_link_directions(D):
    """Cross-check of the geometry input against the counts files: one hop term per link, and the `twelve` structured hop circuits
    (whose wire count depends on the link direction) have one wire count per direction, different for x and y."""
    for Lx in D.lattices:
        dirs = link_dirs(Lx)
        for (v, e, L), d in sorted(D.counts.items()):
            if L != Lx:
                continue
            idx = {t["index"] for t in d["terms"] if t["kind"] == "hop"}
            if idx != set(range(len(dirs))):
                raise ReportError(f"counts/{v}_{e}_2x{Lx}.json: hop terms {sorted(idx)} do not match the {len(dirs)} links of Ladder({Lx})")
            if e == "twelve" and v != "m7":              # the wires of an m7 hop follow the loop program (T3), not only the link direction
                w = {"x": set(), "y": set()}
                for t in d["terms"]:
                    if t["kind"] == "hop" and t.get("default", True):
                        w[dirs[t["index"]]].add(t["wires"])
                if len(w["x"]) != 1 or len(w["y"]) != 1 or w["x"] == w["y"]:
                    raise ReportError(f"counts/{v}_twelve_2x{Lx}.json: the link directions of skqd.lattice.Ladder do not match the hop wire counts {w}")


def support_constants():
    """(support tail eps, false-positive weight threshold) of `skqd.skqd.support_metrics`: the default of its `eps` argument and the literal
    in `prob_full[B] < <thr>` of its source.  Read from the package so that nothing is typed here; fails loudly if the source changes shape."""
    import inspect
    import re
    p = str(STUDY.parent / "src")
    if p not in sys.path:
        sys.path.insert(0, p)
    from skqd import skqd as pk
    eps = inspect.signature(pk.support_metrics).parameters["eps"].default
    m = re.search(r"prob_full\[B\]\s*<\s*([0-9.]+(?:[eE]-?[0-9]+)?)", inspect.getsource(pk.support_metrics))
    if not isinstance(eps, float) or m is None:
        raise ReportError("cannot read the constants of skqd.skqd.support_metrics")
    return eps, float(m.group(1))


def gap_of(D, Lx, g2, twoB):
    e = ref_cell(D, Lx, g2, twoB)["energies"]
    return e[1] - e[0]


def t7_gaps(D):
    t = Table("T7_spectral_gaps", "Spectral gaps of the sectors", [
        ("lattice", None), ("g2", None), ("m", None), ("sector", None), ("E0", lambda v: fix(v, 4)), ("E1", lambda v: fix(v, 4)), ("gap E1-E0", sci_raw)])
    for (Lx, g2, twoB) in cell_keys(D):
        e = ref_cell(D, Lx, g2, twoB)["energies"]
        t.add(lat(Lx), g2, m_of(D, g2), sector_label(twoB), e[0], e[1], e[1] - e[0])
    return t


def gap_context_text(D):
    """N2: spectral gaps against the thresholds and against the missing certificates; everything computed from the JSON files."""
    out = []
    gaps = {k: gap_of(D, *k) for k in cell_keys(D)}
    out.append("**Spectral gaps** ($E_1-E_0$ of each sector at each point, from `models/ks_references.json`; lattice units):")
    out.append("")
    t = t7_gaps(D)
    out.append(t.md())
    out.append("")
    small = []
    for lv in LEVELS:
        cs = [k for k in cell_keys(D) if gaps[k] < float(lv)]
        if cs:
            small.append(f"threshold {sci_raw(float(lv), 0)} exceeds the gap in " + ", ".join(f"{lat(a)} $g^2={b:g}$ $B={c // 2}$ ({sci_raw(gaps[(a, b, c)])})" for a, b, c in cs))
    if small:
        out.append("Absolute thresholds against the gap: " + "; ".join(small) + ". In those cells an error below the threshold does not show that the ground state is resolved from the first excited state.")
        out.append("")
    uncert = []
    for k in cell_keys(D):
        rs = [r for r in D.records if (r["Lx"], r["g2"], r["twoB"]) == k]
        if rs and not any(r["gap_assumption_holds"] for r in rs):
            uncert.append(k)
    if uncert:
        order = sorted(cell_keys(D), key=lambda k: gaps[k])
        smallest = set(order[:len(uncert)])
        rH = {k: min(r["rH"] for r in D.records if (r["Lx"], r["g2"], r["twoB"]) == k) for k in uncert}
        out.append("Why no certificate there: the Weinstein bracket certifies $E_0$ only if $r_H<E_1-E_R$, so it needs a residual below the gap. In "
                   + "; in ".join(f"{lat(a)} $g^2={b:g}$ $B={c // 2}$ the gap is {sci_raw(gaps[(a, b, c)])} and the smallest $r_H$ of any record is {sci_raw(rH[(a, b, c)])}" for a, b, c in uncert)
                   + ". " + ("These cells are exactly the cells with the smallest gaps of the grid. " if set(uncert) == smallest else "") + "")
        out.append("")
    kt = {}
    for r in D.records:
        if r["kato_temple_exact_E1"] is None:
            kt[(r["Lx"], r["g2"], r["twoB"])] = kt.get((r["Lx"], r["g2"], r["twoB"]), 0) + 1
    if kt:
        mxgap = max(gaps[k] for k in kt)
        smallest = sorted(gaps.values())[:len(kt)]
        b1 = [g for k, g in gaps.items() if k[2] != 0]
        b0 = [g for k, g in gaps.items() if k[2] == 0]
        allb1 = all(k[2] != 0 for k in kt)
        out.append(f"The {sum(kt.values())} records with an empty `kato_temple_exact_E1` ($E_R\\ge E_1$) lie in {len(kt)} cells only: "
                   + "; ".join(f"{lat(a)} $g^2={b:g}$ $B={c // 2}$ ({n} records, gap {sci_raw(gaps[(a, b, c)])})" for (a, b, c), n in sorted(kt.items()))
                   + f". {'All of them are $B=1$ cells; ' if allb1 else ''}" + (f"every $B=1$ gap (at most {sci_raw(max(b1))}) is smaller than every $B=0$ gap (at least {sci_raw(min(b0))}). " if b1 and b0 and max(b1) < min(b0) else "")
                   + "The Kato–Temple bracket needs $E_R<E_1$, and a subspace that is still short of the ground state can have $E_R-E_0$ larger than the gap; so the condition is the gap relative to the subspace error (tracked by $r_H$), not the gap alone: a cell with a smaller gap can have no empty record if its subspace converges quickly enough.")
        out.append("")
    return out


def paired_twelve_unit(D):
    """Record-by-record comparison of E_R of twelve and spinnet (same cell, shots and seed; paired random streams) at the lattices where they differ."""
    lower = higher = equal = 0
    ratios, grow = [], []
    for k, rs in D.cells.items():
        if k[0] != "twelve" or k[1] == min(D.lattices):
            continue
        sp = D.cells.get(("spinnet",) + k[1:])
        if not sp:
            continue
        for a, b in zip(rs, sp):
            tol = 1e-12 * max(1.0, abs(a["E0"]))
            d = a["ER"] - b["ER"]
            if abs(d) <= tol:
                equal += 1
            elif d < 0:
                lower += 1
            else:
                higher += 1
        ea, eb = mean(r["error"] for r in rs), mean(r["error"] for r in sp)
        if abs(ea) >= ERR_FLOOR and abs(eb) >= ERR_FLOOR:
            ratios.append(ea / eb)
        grow.append(100.0 * (mean(r["size"] for r in rs) / mean(r["size"] for r in sp) - 1.0))
    return lower, higher, equal, ratios, grow


def hop_construction_facts(D):
    """Hop constructions per encoding from the counts files of the largest lattice (general variant)."""
    Lb = max(D.lattices)
    out = {}
    for e in D.encs:
        terms = [t for t in D.counts[("general", e, Lb)]["terms"] if t["kind"] == "hop"]
        cons = {}
        for t in terms:
            cons.setdefault((t.get("hop_construction"), bool(t.get("default", True)), t["construction"]), []).append(t)
        out[e] = cons
    return out


def protocol_text(D):
    """N3: the SKQD protocol of METHODS section 11, with the numbers read from the JSON files."""
    ks = sorted({st["k"] for (v, e, Lx), d in D.verify.items() for st in d.get("steps", []) if "k" in st})
    K = max(ks) if ks else None
    dts = [ref_cell(D, Lx, g2, twoB)["dt"] for (Lx, g2, twoB) in cell_keys(D)]
    route = {}
    for r in D.records:
        route.setdefault(r["route"], []).append(r["size"])
    refs = {}
    if K:
        for (Lx, g2, twoB) in cell_keys(D):
            nc = n_circuits(D, D.encs[0], Lx, g2, twoB)
            refs.setdefault(twoB, set()).add(nc / K)
    out = ["**SKQD protocol** (METHODS §11; Yu et al., arXiv:2501.09702, adapted as in the package):",
           "",
           f"- For each sector, the time step is $\\Delta t=\\pi/W$ with $W=E_{{\\max}}-E_0$ the width of the spectrum of the sector ($\\Delta t$ from {fix(min(dts), 3)} to {fix(max(dts), 3)} over the cells; "
           "`models/ks_references.json`, field `dt`).",
           "- The sampled states are $S(k\\Delta t)|b_r\\rangle$: one coarse step at the angle $k\\Delta t$ applied to the reference basis state $b_r$"
           + (f", with the Krylov index $k=1..{K}$ (the largest $k$ in the verification files)" if K else "")
           + (f"; the number of references is the number of circuits divided by {K}: " + "; ".join(f"{sector_label(t)}: {', '.join(str(int(x)) for x in sorted(v))} (by lattice)" for t, v in sorted(refs.items())) if K else "")
           + ". The states are computed classically and exactly (`fenc.ks.coarse_states`), not by simulating the circuits: this is why the variants " + vnames(D) + " cannot differ in SKQD.",
           "- Circuit $c$ of a cell uses its own random generator seeded with (seed, shots, $c$), so the three encodings make the same first draw for the same circuit: their samples are paired, and so is the `twelve`-against-unit-codec comparison below.",
           "- The subspace is the set of decoded labels of all measured strings **plus the reference states, which are always in it** (so a cell with very few shots still contains its references); shots rejected by the decoder are counted and not used.",
           f"- The Ritz value $E_R$ is the lowest eigenvalue of $H$ projected on the subspace. Routes used: dense diagonalisation in {len(route.get('dense', []))} records (subspace sizes up to {max(route.get('dense', [0]))}), "
           f"sparse (ARPACK) in {len(route.get('sparse', []))} records (sizes from {min(route.get('sparse', [0]))}); if the two lowest Ritz values coincide the lowest eigenvector is not unique and the package's convention "
           f"(first eigenvector of `numpy.linalg.eigh`) is used ({len([r for r in D.records if r['route'] not in ('dense', 'sparse')])} records took such a route)."]
    return out


def sampled_flip_text(D):
    """'2000 strings x 46 bits = 92000 flips per sector' for every sampled decoder file whose numbers are consistent."""
    parts = []
    for (e, Lx, sk), d in sorted(D.decoder.items()):
        if d["mode"] == "sampled" and sk:
            c = {(x["strings_tested"], x["n_qubits"], x["flips"]) for x in d["sectors"].values()}
            if len(c) == 1:
                n, q, f = next(iter(c))
                if n * q == f:
                    parts.append(f"`{e}` {lat(Lx)}: {n} strings $\\times$ {q} bits = {f} flips per sector")
    return "; ".join(parts)


def reason_order_text(D):
    """Order of the decoder checks (the order of the `detected_by` keys of the decoder files, `unknown` omitted), per encoding."""
    parts = []
    for e in D.encs:
        d = D.decoder[(e, D.lattices[0], True)]
        keys = [k for k in next(iter(d["sectors"].values()))["detected_by"] if k != "unknown"]
        parts.append(f"{e}: " + " → ".join(keys))
    return "; ".join(parts)


def construction_text(D):
    """N1: the hop constructions of the encodings, read from the counts files (general variant, largest lattice)."""
    Lb = max(D.lattices)
    f = hop_construction_facts(D)
    out = []
    for e in D.encs:
        for (hc, default, cons), ts in sorted(f[e].items(), key=lambda kv: (not kv[0][1], str(kv[0][0]))):
            cx = rng_int(min(t["logical"]["cx"] for t in ts), max(t["logical"]["cx"] for t in ts))
            rot = rng_int(min(t["logical"]["n_rot"] for t in ts), max(t["logical"]["n_rot"] for t in ts))
            tt = rng_int(min(t["T_1e-6"] for t in ts), max(t["T_1e-6"] for t in ts))
            out.append(f"{e}: `{cons}`{' (not used in the step)' if not default else ''}: {cx} CX, {rot} rotations, $T(10^{{-6}})$ {tt} per hop term ({lat(Lb)})")
    return out


def package_plaquette_facts(D):
    """Implied CX of the package's plaquettes (all plaquettes of a lattice): package step CX minus the hop and diagonal CX it shares with the
    `general` spinnet step.  Valid only if the hop/diag constructions of the general spinnet step are the package's own (checked from the `construction` strings)."""
    if D.table_variants is None:
        return None
    out = []
    for r in sorted(D.table_variants["rows"], key=lambda r: r["Lx"]):
        ps = r.get("package_synthesis")
        if r["encoding"] != "spinnet" or not ps:
            continue
        terms = D.counts[("general", "spinnet", r["Lx"])]["terms"]
        shared = all(t["construction"].startswith("package CircuitFactory") for t in terms if t["kind"] in ("hop", "diag"))
        gen_plaq, comp_plaq = r["general"]["shares"]["plaq"], r["compressed"]["shares"]["plaq"]
        implied = package_cx_lowered(ps) - (r["general"]["cx"] - gen_plaq["cx"])          # both terms counted with cp lowered
        out.append({"Lx": r["Lx"], "shared": shared, "implied": implied, "gen": gen_plaq, "comp": comp_plaq, "cp": ps["ir_gates"].get("cp", 0),
                    "package": ps["cx"], "lowered": package_cx_lowered(ps), "general": r["general"]["cx"]})
    return out


def package_text(D):
    facts = package_plaquette_facts(D)
    if not facts:
        return ""
    sh = all(f["shared"] for f in facts)
    parts = []
    for f in facts:
        rel = "cheaper than" if f["implied"] < f["gen"]["cx"] else "costlier than"
        parts.append(f"{lat(f['Lx'])}: {f['implied']} CX ({rel} the general plaquettes, {f['gen']['cx']} CX with $T(10^{{-6}})={f['gen']['T_1e-6']}$; "
                     f"compressed {f['comp']['cx']} CX with $T(10^{{-6}})={f['comp']['T_1e-6']}$)")
    cheaper = [lat(f["Lx"]) for f in facts if f["implied"] < min(f["gen"]["cx"], f["comp"]["cx"])]
    txt = ("The package step and the `general` spinnet step " + ("are built from the same hop and diagonal circuits (the `construction` of every hop and diagonal term of the general spinnet step is the package's `CircuitFactory`), "
           "so the whole difference of their CX is the plaquettes (this sharing rests on the identical `construction` strings in the counts files; it was not compared term by term with the package's own per-term counts, which lie outside `results/` and exist only for the smaller lattices). " if sh else "may differ in more than the plaquettes (not every hop or diagonal term of the general spinnet step is the package's own). ") +
           "Implied package plaquette CX, summed over the plaquettes of the lattice, by subtraction: the package step CX **with its `cp` gates lowered to "
           f"{CX_PER_CP} CX each** (as every other circuit of this report is counted; `cp` gates of the package step: "
           + ", ".join(f"{lat(f['Lx'])}: {f['cp']}" for f in facts) + ") minus the hop and diagonal CX of the `general` spinnet step (also lowered): " + "; ".join(parts) + ". ")
    if cheaper:
        txt += f"At {', '.join(cheaper)} the package plaquettes are cheaper in CX than both archive variants, so there the package step is the cheapest spin-network step in CX; "
    txt += "no $T(10^{-6})$ is computed for the package circuit."
    return txt


def lsh_registers(D):
    return "/".join(str(nq(D, "lsh", Lx)) for Lx in D.lattices) if "lsh" in D.encs else "n/a"


def _yn(v):
    return "n/a" if v is None else ("true" if v else "false")


def span_or_none(vs):
    return "reached nowhere" if not vs else (f"{min(vs)}" if min(vs) == max(vs) else f"{min(vs)}–{max(vs)}")


def meaning(D, tot, shares_t, ck):
    """Statements computed from the tables above (the numbers are those of the tables)."""
    L = []
    verr = [(d["summary"]["max_error"], k) for k, d in sorted(D.verify.items()) if "max_error" in d["summary"]]
    mx = max(verr)
    tol = D.verify[mx[1]]["summary"]["tol"]
    npass = sum(1 for d in D.verify.values() if d["summary"]["status"] == "PASS")
    L.append(f"- **Exactness.** {npass} of the {len(D.verify)} verification files report status PASS; the largest verification error of any term or step is "
             f"{sci_raw(mx[0])} ({mx[1][0]} {mx[1][1]} {lat(mx[1][2])}), against the tolerance {sci_raw(tol, 0)}. "
             "The circuits are therefore exact (terms: on every data-qubit pattern of the term circuit that occurs in the sectors $2B=0,2$; steps: on the reference states; see the covers described in section 4), not approximations; "
             "the compressed ones differ from the general ones in cost only.")
    rows = {(r[0], r[1], r[2]): r for r in tot.rows}
    for Lx in D.lattices:
        lines = []
        for v in D.variants:
            cand = [(rows[(enc_label(e, nq(D, e, Lx)), lat(Lx), v)][4], rows[(enc_label(e, nq(D, e, Lx)), lat(Lx), v)][5], enc_label(e, nq(D, e, Lx))) for e in D.encs]
            cx_best, t_best = min(cand), min(cand, key=lambda x: (x[1], x[0]))
            if D.with_m7:
                # T statements are made with the mean over the angle points and the number of points at which they hold (owner decision Q10, T9)
                tm = {e: _mean_int(_step_T(D, v, e, Lx)) for e in D.encs}
                best_e = min(D.encs, key=lambda e: (tm[e], e))
                npt = len(_step_T(D, v, best_e, Lx))
                wins = sum(1 for i in range(npt) if all(_step_T(D, v, best_e, Lx)[i] < _step_T(D, v, o, Lx)[i] for o in D.encs if o != best_e))
                lab = enc_label(best_e, nq(D, best_e, Lx))
                at_cx = next(c for c in cand if c[2] == lab)
                lines.append(f"{v}: fewest CX {cx_best[2]} ({cx_best[0]} CX), fewest $T(10^{{-6}})$ {lab} (mean over the {npt} angle points {tm[best_e]:.0f}, "
                             f"against " + ", ".join(f"{enc_label(o, nq(D, o, Lx))} {tm[o]:.0f}" for o in D.encs if o != best_e) + f"; fewest of the three encodings at {wins} of {npt} points; "
                             f"at the counting angle {at_cx[1]}, {at_cx[0]} CX)")
            elif cx_best[2] == t_best[2]:
                lines.append(f"{v}: {cx_best[2]} has both the fewest CX and the fewest $T(10^{{-6}})$ ({cx_best[0]} CX, $T(10^{{-6}})={cx_best[1]}$)")
            else:
                lines.append(f"{v}: fewest CX {cx_best[2]} ({cx_best[0]} CX, $T(10^{{-6}})={cx_best[1]}$), fewest $T(10^{{-6}})$ {t_best[2]} "
                             f"({t_best[0]} CX, $T(10^{{-6}})={t_best[1]}$)")
        L.append(f"- **Cheapest step at {lat(Lx)}** (the hop circuits are of different constructions, see T3, so this ranks constructions as much as encodings): " + "; ".join(lines) + ".")
    down = tdown = tup = tup_rot = 0
    dcx = []
    for e in D.encs:
        for Lx in D.lattices:
            lab = enc_label(e, nq(D, e, Lx))
            g, c = rows[(lab, lat(Lx), "general")], rows[(lab, lat(Lx), "compressed")]
            gT, cT = g[5], c[5]
            if D.with_m7:       # T: mean over the angle points (T9), not the one counting angle (owner decision Q10)
                gT, cT = _mean_int(_step_T(D, "general", e, Lx)), _mean_int(_step_T(D, "compressed", e, Lx))
            down += c[4] < g[4]
            tup += cT > gT
            tdown += cT < gT
            tup_rot += (cT > gT) and (c[6] > g[6])
            dcx.append((100.0 * (c[4] - g[4]) / g[4], lab, Lx, g[4], c[4], gT, cT))
    n = len(D.encs) * len(D.lattices)
    tlab = "$T(10^{-6})$" if not D.with_m7 else "mean $T(10^{-6})$ over the angle points"
    fmt = (lambda x: f"{x}") if not D.with_m7 else (lambda x: f"{x:.0f}")
    pts_txt = ""
    if D.with_m7:
        pr = [r for r in pair_rows(D) if (r[2], r[3]) == ("general", "compressed")]
        ev = sum(1 for r in pr if r[8] == r[4])
        wo = sum(1 for r in pr if r[9] == r[4])
        pts_txt = (f" (the compressed variant needs fewer $T$ at every one of the angle points in {ev} rows, more $T$ at every point in {wo} rows and the order depends on the angle in "
                   f"{len(pr) - ev - wo} rows: T9)")
    L.append(f"- **What the compressed plaquette buys.** The compressed variant has fewer CX per step than the general one in {down} of {n} (encoding, lattice) rows "
             f"(largest change: {min(dcx)[1]} {lat(min(dcx)[2])}, {min(dcx)[3]} to {min(dcx)[4]} CX, {min(dcx)[0]:.1f} %, with {tlab} {fmt(min(dcx)[5])} to {fmt(min(dcx)[6])}; "
             f"smallest change: {max(dcx)[1]} {lat(max(dcx)[2])}, {max(dcx)[3]} to {max(dcx)[4]} CX, {max(dcx)[0]:.1f} %, with {tlab} {fmt(max(dcx)[5])} to {fmt(max(dcx)[6])}); "
             f"its {tlab} is lower in {tdown} rows and higher in {tup} rows{pts_txt} (in {tup_rot} of those {tup} rows the number of rotations to synthesise is also higher). "
             "CX and $T$ therefore do not rank the circuits the same way, which is why every CX number of T3, T4 and T6 is shown with the $T(10^{-6})$ of the same row"
             + ("" if not D.with_m7 else " (T3, T4 and T6 count $T$ at the counting angle only; T9 counts it at every angle point)") + ".")
    if D.with_m7:
        L += m7_text(D, tot)
    hs = [(r[6], r[0], r[1], r[2], r[5], r[3], r[7], r[4]) for r in shares_t.rows]       # hop CX share, label, lattice, variant, hop CX, step CX, hop T, step T
    lo, hi = min(hs), max(hs)
    tc_lab = "$T(10^{-6})$" if not D.with_m7 else "$T(10^{-6})$ at the counting angle"
    L.append(f"- **Where the CX are.** The hopping terms carry {pct(lo[0])} ({lo[1]}, {lo[2]}, {lo[3]}: {lo[4]} of {lo[5]} CX, hop {tc_lab} {lo[6]} of {lo[7]}) to "
             f"{pct(hi[0])} ({hi[1]}, {hi[2]}, {hi[3]}: {hi[4]} of {hi[5]} CX, hop {tc_lab} {hi[6]} of {hi[7]}) of a step's CX (T4), "
             "so the plaquette circuit, which is what the archive circuits replace, is the smaller part of the step.")
    if D.table_variants is not None:
        ps = [(r["Lx"], package_cx_lowered(r["package_synthesis"]), r["general"]["cx"], r["general"]["T_1e-6"], r["compressed"]["cx"], r["compressed"]["T_1e-6"])
              for r in D.table_variants["rows"] if r["encoding"] == "spinnet" and r.get("package_synthesis")]
        if ps:
            L.append("- **Against the package's own spin-network synthesis** (T5" + ("; every $T(10^{-6})$ in this bullet is at the counting angle" if D.with_m7 else "") + "): " + "; ".join(
                f"{lat(a)}: package {b} CX (cp lowered), general {c} CX ($T(10^{{-6}})={t1}$), compressed {d} CX ($T(10^{{-6}})={t2}$)" for a, b, c, t1, d, t2 in sorted(ps)) +
                ". Package minus general CX: " + "; ".join(f"{lat(a)}: {b - c:+d}" for a, b, c, t1, d, t2 in sorted(ps)) +
                ". " + package_text(D))
    kn = {e: [] for e in D.encs}
    bl = {e: [] for e in D.encs}
    for (e, Lx, sk), d in sorted(D.decoder.items()):
        for s in d["sectors"].values():
            (kn if sk else bl)[e].append(s["detected_fraction"])
    regs = {e: "/".join(str(nq(D, e, Lx)) for Lx in D.lattices) for e in D.encs}
    parts = [f"{e} ({regs[e]} data qubits at {', '.join(lat(Lx) for Lx in D.lattices)}{', unsolved register' if e == 'lsh' else ''}): "
             f"sector known {fix(min(kn[e]), 3)}–{fix(max(kn[e]), 3)}, sector blind {fix(min(bl[e]), 3)}–{fix(max(bl[e]), 3)}" for e in D.encs]
    Lbig = max(D.lattices)
    short = min(D.encs, key=lambda e: nq(D, e, Lbig))
    weak = min(D.encs, key=lambda e: min(kn[e]))
    order = (f"In these data the encoding with the fewest qubits ({short}) also has the weakest sector-known detection "
             f"({fix(min(kn[weak]), 3)}–{fix(max(kn[weak]), 3)}, against {fix(min(min(kn[e]) for e in D.encs if e != weak), 3)} for the others). "
             "This is an association over three encodings, not a cause: what a decoder can detect depends on the redundant checks the encoding carries "
             "(the spin-network flags; the LSH Abelian Gauss-law bits; the 12-qubit code and Gauss checks), and the random acceptance $a$ in T2 shows how small the valid set is "
             "compared with all $2^{N_q}$ strings; the qubit count alone is not shown to cause it."
             if short == weak else "Register length and detection strength do not order the encodings in the same way.")
    samp_enc = sorted({e for (e, Lx, sk), d in D.decoder.items() if d["mode"] == "sampled"})
    samp = "; ".join(f"`{e}` {', '.join(lat(Lx) for (ee, Lx, sk), d in sorted(D.decoder.items()) if ee == e and d['mode'] == 'sampled' and sk)} is a sample of strings "
                     "(the bound is given once, under T2)" for e in samp_enc)
    L.append("- **Decoder strength** (fraction of single bit flips whose flipped string is rejected; range over lattices and sectors): " + "; ".join(parts) +
             ". A flip is undetected exactly when the flipped string is itself an accepted string of the decoder. " + order + (" Note: " + samp + "." if samp else ""))
    f = {lv: [] for lv in LEVELS}
    miss = []
    for (Lx, g2, twoB) in cell_keys(D):
        for e in D.encs:
            for lv in LEVELS:
                s = first_shots(D, e, Lx, g2, twoB, float(lv))
                if s is None:
                    miss.append((enc_label(e, nq(D, e, Lx)), lat(Lx), g2, twoB, lv))
                else:
                    f[lv].append(s)
    top = D.shots[-1]
    L.append(f"- **Shots needed** (per circuit; smallest grid value at which the largest error over {len(D.seeds)} seeds is at or below the threshold; range over the "
             f"{len(D.encs)} encodings and {len(cell_keys(D))} (lattice, point, sector) cells): threshold {sci_raw(float(LEVELS[0]), 0)}: "
             f"{span_or_none(f[LEVELS[0]])} shots per circuit; threshold {sci_raw(float(LEVELS[1]), 0)}: "
             f"{span_or_none(f[LEVELS[1]])} shots per circuit; "
             f"{len(miss)} (encoding, cell, threshold) combinations do not reach their threshold at {top} shots per circuit"
             + ("" if not miss else " (" + ", ".join(f"{a} {b} $g^2={c:g}$ $B={d // 2}$ threshold {sci_raw(float(lv), 0)}" for a, b, c, d, lv in miss) + ")") + ".")
    lower, higher, equal, ratios, grow = paired_twelve_unit(D)
    nrec = lower + higher + equal
    if nrec and ratios:
        L.append(f"- **twelve against the unit codecs.** At the lattices where they differ ({', '.join(lat(Lx) for Lx in D.lattices if Lx != min(D.lattices))}), record by record (same cell, shots and seed; "
                 f"paired streams): the twelve Ritz value is lower in {lower}, higher in {higher} and equal to rounding (tolerance $10^{{-12}}\\max(1,|E_0|)$) in {equal} of {nrec} records. "
                 f"The ratio of mean errors twelve/spinnet over the {len(ratios)} (cell, shots) pairs with both errors above {sci_raw(ERR_FLOOR, 0)} is {min(ratios):.2f}–{max(ratios):.2f}, "
                 f"and its mean subspace is larger by {min(grow):.1f}–{max(grow):.1f} % (range over cells and shots). "
                 "The 12-qubit decoder (overlap rule) returns, for every measured string, every label of the target sector whose encoded vector overlaps that string, which adds intertwiner "
                 f"partners within a sampled class; so the larger subspace, and with it the lower error, is consistent with this classical post-processing choice (the subspaces are not shown to be nested, {higher} records go the other way, and no control was run). A unit codec could in principle add the "
                 "class-mates of each sampled label in the same way (not tested here), so the lower error is **not shown to be an advantage of the 12-qubit encoding itself**; a control "
                 "'unit codec with class completion' would settle it.")
    else:
        L.append("- **twelve against the unit codecs.** No lattice of this data set has `twelve` and the unit codecs differing, so there is no comparison.")
    nshots = sum(r["shots_total"] for r in D.records)
    L.append(f"- **Decoder strength plays no part in these SKQD results.** The sampling is noiseless, so the decoder rejected {ck['rejected_shots']} of the {nshots} shots of the {ck['records']} records; "
             "the decoder statistics of T2 matter once noise or hardware errors flip bits, which this study does not include.")
    L.append("- **The compressed circuits: a cost answer and, by design, no SKQD answer.** The sampled states are exact coarse-step states (see the protocol under T7), and " + ("all three variants" if D.with_m7 else "both variants") + " reproduce "
             "them to the verification error (first bullet), so noiseless SKQD cannot tell " + ("`general`, `compressed` and `m7` apart" if D.with_m7 else "`general` from `compressed`") + "; the comparison of the variants is the cost comparison of T3–T6. "
             "A comparison of the variants in SKQD would need a noise model or hardware, which this study excludes.")
    # SKQD convergence
    lines = []
    for Lx in D.lattices:
        for lv in LEVELS:
            vals = [first_shots(D, e, Lx, g2, twoB, float(lv)) for e in D.encs for (g2, _) in D.points for twoB in D.sectors]
            ok = [v for v in vals if v is not None]
            lines.append(f"{lat(Lx)}, threshold {sci_raw(float(lv), 0)}: " + (span_or_none(ok) + " shots per circuit" if ok else "not reached") +
                         (f" ({len(vals) - len(ok)} of {len(vals)} not reached)" if len(ok) != len(vals) else ""))
    Lb = max(D.lattices)
    harder = []
    for (g2, _) in D.points:
        v = [first_shots(D, e, Lb, g2, twoB, float(LEVELS[1])) for e in D.encs for twoB in D.sectors]
        harder.append((sum(10 * D.shots[-1] if x is None else x for x in v), g2))
    hard = max(harder)[1]
    factors = []
    lo_n = next((n for n in D.shots if n * 10 == D.shots[-1]), None)
    if lo_n is not None:
        for (g2, _) in D.points:
            for twoB in D.sectors:
                for e in D.encs:
                    a_ = [r["error"] for r in D.cells[(e, Lb, g2, twoB, lo_n)]]
                    b_ = [r["error"] for r in D.cells[(e, Lb, g2, twoB, D.shots[-1])]]
                    if mean(b_) >= ERR_FLOOR:
                        factors.append(mean(a_) / mean(b_))
    L.append("- **How fast SKQD converges** (shots per circuit needed, range over encodings, points and sectors): " + "; ".join(lines) + f". At {lat(Lb)} the point {point_label(hard, m_of(D, hard))} "
             "needs more shots than the other point. " +
             (f"At {lat(Lb)} the mean error falls by a factor {min(factors):.1f}–{max(factors):.1f} between {lo_n} and {D.shots[-1]} shots per circuit (one decade). " if factors else "") +
             "The totals (circuits times shots) are in T7a.")
    # certificate quality
    ratios_by_lat = {}
    widths = []
    excluded, held = {}, {}
    for r in D.records:
        if r["shots"] == D.shots[-1] and r["gap_assumption_holds"]:
            widths.append(r["rH"])
            held[r["Lx"]] = held.get(r["Lx"], 0) + 1
            if r["error"] >= ERR_FLOOR:
                ratios_by_lat.setdefault(r["Lx"], []).append(r["rH"] / r["error"])
            else:
                excluded[r["Lx"]] = excluded.get(r["Lx"], 0) + 1
    if widths:
        txt = "; ".join(f"{lat(Lx)}: {min(v):.1f}–{max(v):.1f}" for Lx, v in sorted(ratios_by_lat.items()))
        L.append(f"- **How good the certificates are** (records with `gap_assumption_holds` at {D.shots[-1]} shots per circuit): the Weinstein width $r_H$ is {sci_raw(min(widths))} to {sci_raw(max(widths))}; "
                 f"the ratio $r_H/(E_R-E_0)$ of that width to the actual error is, by lattice, {txt} (a ratio above 1 means the certified bracket $[E_R-r_H,E_R]$ is wider than the real error: the bracket contains $E_0$, T7d, "
                 "but certifies the energy only to $r_H$). "
                 + ("Records at the rounding floor (error below " + sci_raw(ERR_FLOOR, 0) + ") are left out of the ratio because it is then undefined: " +
                    "; ".join(f"{lat(Lx)}: {excluded.get(Lx, 0)} of {held[Lx]}" for Lx in sorted(held)) + " records with the gap condition. " if excluded else "") +
                 "Where the gap condition fails (T7d) no bracket is certified at all.")
    return L


def build(D):
    """All outputs: (markdown text, {csv name: text}, {pdf name: bytes})."""
    t1, t2 = t1_qubits(D), t2_decoder(D)
    t3t, t3g = t3_terms(D)
    t4a, t4b = t4_steps(D)
    t5 = t5_package(D)
    t6p, t6f = t6_archive(D)
    t7a, t7b, t7c, t7d = t7_shots_needed(D), t7_detail(D), twelve_vs_unit(D), t7_cert(D)
    ck = skqd_checks(D)
    prov = prov_table(D)
    tgap = t7_gaps(D)
    all_tables = [t1, t2, t3t, t3g, t4a, t4b, t5, t6p, t6f, t7a, t7b, t7c, t7d, tgap, prov]
    t8 = loop_lines(D) if D.with_m7 else None
    if t8:
        all_tables += list(t8[0][0:3])
        t9s, t9p, t9q, t9t = t9_tables(D)
        t10t, t10s = t10_tables(D)
        t11r, t11b = t11_tables(D)
        all_tables += [t9s, t9p, t9q, t9t, t10t, t10s, t11r, t11b]
    csvs = {tb.name: tb.csv_text() for tb in all_tables}

    figs = {
        "error_vs_shots": _fig_bytes(fig_vs_shots(D, "error", r"$E_R-E_0$ (lattice units)", floor=PLOT_FLOOR)),
        "stacked_cx_per_step": _fig_bytes(fig_stacked_cx(D, t4a, t4b)),
        "subspace_size_vs_shots": _fig_bytes(fig_vs_shots(D, "size", "subspace size (number of labels)", size_lines=True)),
    }

    commits = sorted({s["prov"]["git_commit"] for s in D.srcs})
    pk = sorted({s["prov"].get("package_commit") for s in D.srcs})
    pts = "; ".join(point_label(g, m) for g, m in D.points)
    lsh_regs = lsh_registers(D)
    grid = ", ".join(str(n) for n in D.shots)
    seeds = f"{D.seeds[0]}–{D.seeds[-1]}" if D.seeds else "n/a"
    eps = D.eps_T
    cz_seeds = sorted(next(iter(D.counts.values()))["steps"][0]["cz"]["per_seed"])
    n_lat = len(D.lattices)

    md = []
    A = md.append
    A("# Three Kogut–Susskind encodings on the 2×L ladder: gate cost, decoder strength and noiseless SKQD")
    A("")
    script_sha = hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()
    cmd = "python scripts/m6_report.py" + (" --with-m7" if D.with_m7 else "")
    folders = "models,decoder,counts,verify,skqd" + (",compress,angles,rerank" if D.with_m7 else "")
    A(f"Rendered by `scripts/m6_report.py` (sha256 `{script_sha}`) with the command `{cmd} --out results/report`. "
      "Inputs, exactly: (1) the "
      f"{len(D.srcs)} JSON files in `results/{{{folders}}}`, listed with their sha256 and git commits in the last section; (2) the link directions of the package class "
      "`skqd.lattice.Ladder` (`Ladder(Lx).links`), a geometry fact that is cross-checked against the hop wire counts of the counts files; (3) the two constants of the package function "
      "`skqd.skqd.support_metrics` (the support tail and the false-positive weight threshold), read from the package source"
      + ("; (4) with `--with-m7` only, in T8: the angles of the compression-loop evaluator and its $(\\theta,g^2,m)$ points (`fenc.compress.tasks`) and the package line "
         "$m=\\tfrac{3}{16}g^2$ (`skqd.exact.mass_default`), read from the code" if D.with_m7 else "")
      + ". Nothing else. "
      "Every number below is read from those inputs or computed from numbers read from them. `" + cmd + " --check` re-renders this folder and compares it byte for byte.")
    A("")
    A("## 1. What was asked")
    A("")
    A("Compare three ways of writing the same SU(2) lattice gauge theory with staggered quarks on a $2\\times L_x$ ladder as qubits, "
      "for the same Hamiltonian $H$ (the package's Hamiltonian; all three encodings describe the same basis states, so their exact energies are identical):")
    A("")
    A("- `twelve`: the 12-qubit encoding of Paulo's notes (three qubits per link, two quark-mode qubits per site; a plaquette acts on twelve link qubits; "
      "one basis state can be represented by several bit strings, so the decoder keeps every label that overlaps a measured string),")
    A("- `spinnet`: the spin-network encoding (one qubit per link and one vertex qubit per site, holding the matter occupation $n/2$, a flag or the intertwiner label; the package's compact code; one bit string per basis state),")
    A("- `lsh`: the loop-string-hadron encoding (a 3- or 6-qubit register per site; one bit string per basis state), implemented here as a transcoder wrapped around the spin-network circuits. "
      f"**LSH register:** every LSH number in this report belongs to the unsolved register of {lsh_regs} qubits at "
      f"{', '.join(lat(Lx) for Lx in D.lattices)}, in which the virtual Abelian Gauss law is kept as a check bit (note N3 of audit 002); the "
      "decoder statistics, qubit counts (T1) and transcoder costs (T4) of a solved register with one bit fewer per interior vertex would differ; the physics (energies) would not.")
    A("")
    A("Three questions: (a) what does one *coarse step* (a product-formula or Trotter step: the exponential $e^{-i\\theta H_\\gamma}$ of every term group $\\gamma$ applied once, with one angle $\\theta$) cost in gates (variants `general` = the vendored general plaquette circuit, "
      "`compressed` = the vendored archive plaquette circuit" + (", `m7` = `compressed` with the hopping, LSH transcoder and LSH diagonal circuits of the compression loop where those are cheaper (T8)" if D.with_m7 else "") + "); (b) how well does each code detect a single flipped bit (decoder strength, with and without "
      "knowledge of the sector); (c) with ideal, noise-free sampling, how does the sample-based Krylov quantum diagonalisation (SKQD) energy approach the exact "
      f"ground-state energy as the number of shots grows. Lattices: {', '.join(lat(Lx) for Lx in D.lattices)}; parameter points: {pts}; "
      f"sectors: {', '.join(sector_label(t) for t in D.sectors)} (the matter-number sector $2B=\\sum_x(n_x-n_x^{{\\rm vac}})$ is stored as $2B$; "
      "$B=0,1$ here); no device noise and no hardware.")
    A("")
    A(cost_point_text(D))
    A("")
    A("Terms used once: a **shot** is one measured bit string; a **circuit** here is one of the circuits whose output state is sampled: "
      "a *reference state* (a basis state used as the starting vector of the Krylov sequence) evolved for a *Krylov index* $k$ (the $k$-th multiple of the time step $\\Delta t$), "
      "so the circuits of a cell are references times Krylov steps (their number is in T7a), and *shots per circuit* times *circuits* is the *total shots*; "
      "a **label** is the package's name of one physical basis state (link spins, matter occupations, intertwiners), a **class** is the set of labels with the same link spins and "
      "occupations (they differ only in the intertwiner, the choice of singlet at a vertex); the **sector** is fixed by $2B$ as above; **CX** = controlled-NOT, the entangling gate whose number "
      "is the main cost; **CZ all-to-all** = the number of controlled-Z gates after Qiskit's `transpile` to {rz, sx, x, cz} with no connectivity restriction, at the highest optimisation level (METHODS §9) "
      f"(seeds {', '.join(cz_seeds)} of the transpiler; mean and spread over those seeds are quoted); **T(1e-6)** = the number of T gates after approximating every "
      f"non-Clifford rotation by Clifford+T gates to accuracy $\\varepsilon={sci_raw(eps, 0).strip('$')}$ *per rotation* (pygridsynth, Ross–Selinger arXiv:1403.2975) plus the T gates that "
      "are already there; **rotations** = rotations that are not multiples of $\\pi/4$; the **sector dimension** is the number of basis states of the sector.")
    A("")
    A("Notes cited as 'audit NNN, note Nk' are the auditor's notes in `reports/audits/002-m2-gate.md` (decoder statistics, LSH register), `reports/audits/003-m3-m4-gate.md` "
      "(circuits and counts: local cover N1, T count per rotation N5) and `reports/audits/004-m5-gate.md` (SKQD: recall ties N1, certificates N2, `twelve` reproducibility N3, shots per circuit N4, "
      "decoder without sector N5). The 12-qubit encoding follows Paulo's notes as implemented in the vendored su2qc-encoding archive (METHODS §4).")
    A("")
    A("## 2. What was done")
    A("")
    A("Tables and figures are in `tables/*.csv` (raw values, every term and every record) and `figures/*.pdf`; the markdown tables are summaries of the CSVs.")
    A("")
    A("### T1. Qubits")
    A("")
    A("Data qubits are the register that holds the state; a step needs extra clean ancilla qubits, which is why the wires of a step are more. LSH rows name the register.")
    A("")
    A(t1.md())
    A("")
    A("### T2. Decoder strength, with and without knowledge of the sector")
    A("")
    A("A *single flip* is the change of one bit of an accepted string; it is *detected* if the decoder rejects the flipped string. "
      "$a$ is the *random acceptance*: the fraction of all $2^{N_q}$ bit strings the decoder would accept. "
      "**The sector-known columns are the operational ones**, because the SKQD subspace uses the decoder with the target sector given. "
      "The sector-blind columns decode with no sector and show how much of the detection comes from the sector alone. "
      "The denominator depends on which sectors the $j_{\\max}=\\frac12$ basis contains (sector-blind: every sector of the basis), identically for all three encodings, "
      "so comparisons between encodings are fair but absolute values are not those of a decoder for \"any gauge-invariant string\". "
      f"`lsh` rows are for the unsolved register ({lsh_regs} qubits; one Abelian Gauss-law check bit is kept).")
    A("")
    A(t2.md(cols=range(13)))
    A("")
    A("Which check rejects the flips first: the decoder applies its checks in a fixed order and assigns each rejected flip to the **first** check that rejects it (order: "
      f"{reason_order_text(D)}). Each entry is the fraction of **all** single flips tested that is rejected first by that check; the entries of a row sum to the detected fraction of the "
      "first table (1 only where every flip is detected). A check late in the order (for example `gauss` of `twelve`, or `sector`) may also reject flips that an earlier check "
      "already caught, which the sector-blind rows show. `agl_*` = Abelian Gauss-law checks of the LSH register, `flag` = the spin-network validity flags, "
      "`code`, `gauss`, `sector`, `site` as named in the decoder files:")
    A("")
    A(t2.md(cols=[0, 1, 2, 13, 14]))
    A("")
    A("**Reason splits are not comparable between exhaustive and sampled rows.** In the exhaustive rows every accepted string of the sector counts once; in the sampled rows "
      f"({sampled_rows_text(D)}) the strings are drawn **with replacement** (a uniform basis state of the sector, then a string with its Born probability) and **every** single flip of each "
      f"drawn string is tested ({sampled_flip_text(D)}), so the reason fractions of those rows estimate a differently weighted average. The sampled rows' detected fraction is an estimate: "
      f"{sampled_decoder_text(D)}. The stored standard error is 0 when no failure was seen and gives no bound, hence the rule-of-three line. "
      "The claim 'every flip is detected' for the sampled lattice therefore rests on that bound, the exhaustive rows at the smaller lattices and the structural argument "
      "(a flipped mode or matter bit also breaks a vertex singlet or an Abelian Gauss law).")
    A("")
    A("### T3. Gates per term type")
    A("")
    A(cost_point_text(D))
    A("")
    A("One row per term type (the CSV `T3_terms.csv` has every term). Hopping terms are split by the direction of their link (x along the ladder, y across a rung; "
      "direction from the package's `Ladder.links`, the only input that is not a result file). A range means the minimum–maximum over the terms of the type. "
      "`twelve` has two constructions of its hopping term; the one marked 'not used in the step' is the alternative block synthesis, kept for comparison. "
      "In `lsh` rows every term circuit carries its own transcoder (T-dagger, spin-network circuit, T); inside a step the transcoder appears only once at each end "
      "(table T4). CZ all-to-all: mean over the transpiler seeds, then the range over the terms of the type. $T(10^{-6})$ accompanies every CX number.")
    A("")
    spread = max_cz_spread(D)
    if spread == 0:
        A(f"The three transpiler seeds ({', '.join(cz_seeds)}) gave identical CZ counts for every term and every step of this report (largest max-minus-min over seeds: 0); the per-seed values are in the CSV files.")
        A("")
        A(t3g.md(cols=[i for i in range(len(t3g.columns)) if not t3g.columns[i][0].startswith("largest seed spread")]))
    else:
        A(f"The largest difference between the best and the worst transpiler seed for one term or step is {spread} CZ.")
        A("")
        A(t3g.md())
    A("")
    A("")
    A("**Different constructions are being compared.** The hopping circuits of the encodings are not built the same way (from the `construction` and `hop_construction` fields of the counts files):")
    A("")
    for line in construction_text(D):
        A("- " + line)
    A("")
    A("`spinnet` and `lsh` (which reuses the spin-network circuits) use the package's generic block synthesis of each hop; the `twelve` step uses its structured construction. Hopping carries most of "
      "every step's CX and $T(10^{-6})$ (T4), so cross-encoding differences in the CX and $T$ of the step largely reflect which hop construction was used, not necessarily a property of the encoding; "
      "the hop-compression loop of the plan targets exactly this.")
    A("")
    A("### T4. Per step: totals and shares")
    A("")
    A("Costed at the single point and angles stated at the top of T3. A step is the product of all term exponentials once (plan 003 §3). The synthesis error bound is the number of rotations times $\\varepsilon$ "
      f"($\\varepsilon={sci_raw(eps, 0).strip('$')}$ per rotation), the worst-case total error of the Clifford+T approximation in operator norm; it differs between encodings because they have different "
      "numbers of rotations (audit 003 N5), and $T(10^{-6})$ is therefore *not* at equal total accuracy. Re-synthesising at equal total accuracy was not done.")
    A("")
    A(t4a.md(cols=[i for i in range(len(t4a.columns)) if not (spread == 0 and t4a.columns[i][0] in ("CZ min", "CZ max"))]))
    A("")
    A("Shares of the step by term type; CX with the $T(10^{-6})$ of the same row.")
    A("")
    A(t4b.md())
    A("")
    A("[Figure 1](figures/stacked_cx_per_step.pdf): stacked CX per step by term type (`figures/stacked_cx_per_step.pdf`); the number above a bar is the total CX and the "
      f"$T(10^{{-6}})$ of the same step; `lsh` = the unsolved {lsh_registers(D)}-qubit register at {', '.join(lat(Lx) for Lx in D.lattices)}.")
    A("")
    A("### T5. Spin-network package synthesis baseline")
    A("")
    A("The package's own circuit for the spin network (`CircuitFactory.coarse_step`, one step at the point of T3) is a generic synthesis: continuous-angle rotations and dense one-qubit unitaries. "
      "**T5 compares plaquettes only**: the hop and diagonal circuits are shared with the `general` spinnet step. " + package_text(D))
    A("")
    A(t5.md())
    A("")
    A("### T6. Which archive circuits carried over, and why")
    A("")
    A("Plaquette circuits, general against compressed (every plaquette of the lattice; ranges over the plaquettes; CX and $T(10^{-6})$ at the single costed point of T3). "
      "The verification error is the largest over both parameter points of the pattern-complete cover of every plaquette (for a plaquette it equals the label cover; the renderer checks this), sectors $2B=0$ and $2$.")
    A("")
    A(t6p.md())
    A("")
    for line in archive_text(D, t6p, t6f):
        A(line)
    A("")
    A("### T7. SKQD error, subspace size and recall against shots")
    A("")
    A(f"For each cell (lattice, parameter point, sector) and encoding the grid is shots per circuit $\\in\\{{{grid}\\}}$, {len(D.seeds)} seeds ({seeds}). "
      "$E_R$ is the lowest eigenvalue of $H$ in the sampled subspace (the *Ritz value*); the error is $E_R-E_0\\ge0$ against the exact ground energy $E_0$. "
      f"Errors below {sci_raw(ERR_FLOOR, 0)} are printed as an upper limit (the CSV has the raw value; negative raw values of order $10^{{-15}}$ are rounding). "
      "**Shots are per circuit; the total is circuits times shots** and is given next to every shots number. "
      "The *support* of the ground state is defined below with the package's `support_metrics` (METHODS §11). "
      "**The primary support metric is the captured weight $\\sum_{b\\in B}|\\Omega_b|^2$ of the subspace $B$**; *recall* (the fraction of the support found) depends on how states of equal "
      "weight at the cut are ordered (audit 004 N1), so it is shown as a secondary, tie-dependent number with its minimum and maximum over seeds. "
      "Energies are those of the package Hamiltonian $H$ of METHODS §1, in lattice units ($a=1$: energies in units of $1/a$, $H$ as in METHODS §1); the errors carry that unit. "
      "*False positives* are sampled labels whose weight in the exact ground state is below "
      f"{sci_raw(support_constants()[1], 0)} each; the *exact support* is the smallest set of labels whose weight in $|\\Omega|^2$ is at least $1-{sci_raw(support_constants()[0], 0).strip('$')}$ "
      "(both constants are those of `skqd.skqd.support_metrics`, read from the package source), and *exact support size* is the number of labels in it. "
      "**The SKQD energies here do not depend on whether the " + ("`general`, the `compressed` or the `m7`" if D.with_m7 else "`general` or the `compressed`") + " circuits are used**: the sampled states are the exact coarse-step states in the sector basis, "
      "and " + ("all three variants" if D.with_m7 else "both variants") + " reproduce them to the verification error (section 3, first bullet), so SKQD does not distinguish the variants; it compares the encodings through their codes and decoders.")
    A("")
    for line in protocol_text(D):
        A(line)
    A("")
    A("#### T7a. Shots needed")
    A("")
    A(f"The smallest grid value for which the **maximum over the {len(D.seeds)} seeds** of the error is at or below the threshold. This is a {len(D.seeds)}-seed maximum, **not a confidence level**. "
      "The total number of shots is circuits × shots per circuit.")
    A("")
    A(t7a_md(D, t7a))
    A("")
    A("The gap column is $E_1-E_0$ of the sector (see 'Spectral gaps' under T7d for what it means for the thresholds); the thresholds are absolute energies.")
    A("")
    A(f"Computed: on this grid no (encoding, cell, threshold) crosses back above its threshold at a larger shot value: {_yn(ck['never_back'])}.")
    A("")
    A(f"#### T7b. SKQD against shots (shots per circuit {', '.join(str(n) for n in SHOW_SHOTS if n in D.shots)}; every grid value is in `tables/T7_skqd_by_shots.csv`)")
    A("")
    A(t7b_md(D))
    A("")
    A("[Figure 2](figures/error_vs_shots.pdf): error $E_R-E_0$ against shots per circuit, one panel per lattice and sector, both parameter points "
      f"(solid: $g^2={D.points[0][0]:g}$, dashed: $g^2={D.points[-1][0]:g}$), mean over seeds with the min–max band; `spinnet` (thick, pale) and `lsh` (thin) lie on top of each other "
      f"because their subspaces are identical record by record (`lsh` = the unsolved {lsh_registers(D)}-qubit register at {', '.join(lat(Lx) for Lx in D.lattices)}). Values below {sci_raw(PLOT_FLOOR, 0)} are drawn at that height; the dotted lines are the two thresholds.")
    A("")
    A("[Figure 3](figures/subspace_size_vs_shots.pdf): number of basis states in the sampled subspace against shots per circuit, same layout "
      f"(`lsh` as in Figure 2); the grey dash-dotted line is the sector dimension.")
    A("")
    A("#### T7c. `twelve` against the unit codecs (spinnet, lsh)")
    A("")
    A("`spinnet` and `lsh` give the same subspace by construction in SKQD (the LSH circuits differ from the spin-network ones by a transcoder only, and the sampler uses the same "
      "code words); all three encodings give the same subspaces at 2x2, where every class has a single label; `twelve` differs at 2x3 and 2x4 because of its two-stage "
      "sampling (first the class, then a string inside the class), with a decoder that uses an overlap rule. Computed from the records: "
      f"`spinnet` and `lsh` [{lsh_regs}-qubit unsolved register by lattice] have equal `indices_sha256` in {ck['spinnet_lsh_equal']} of {ck['spinnet_lsh_pairs']} records; at 2x2 all three are equal in "
      f"{ck['triples_2x2_equal']} of {ck['triples_2x2']} (cell, shots, seed) triples; zero rejected noiseless shots in {ck['records']} records "
      f"(rejected total {ck['rejected_shots']}); `variational_ok` in {ck['variational_ok']} of {ck['records']} records.")
    A("")
    A(t7c.md([r for r in t7c.rows if r[3] in SHOW_SHOTS and r[0] != lat(2)]))
    A("")
    A("#### T7d. Certificates (what the numbers allow us to claim about $E_0$)")
    A("")
    A("The Ritz value is always an upper bound of $E_0$ (`variational_ok`, Rayleigh–Ritz). The residual $r_H=\\|(H-E_R)\\psi_R\\|$ is computed with the exact $H$; some exact eigenvalue lies within "
      "$r_H$ of $E_R$ (Weinstein). Only when $r_H<E_1-E_R$ (`gap_assumption_holds`, which uses the exact first excited energy $E_1$) is that eigenvalue $E_0$, "
      "so the interval $[E_R-r_H,E_R]$ (`weinstein`) is a certified bracket of $E_0$; **`weinstein` is quoted only where `gap_assumption_holds` is true.** "
      "`kato_temple_exact_E1` is the Kato–Temple bound with the exact $E_1$: **simulator only, it uses the exact $E_1$** (on a quantum device $E_1$ is not known). "
      "The second-Ritz-value variant is not a rigorous bound and is not reported (audit 004 N2).")
    A("")
    A(t7d_md(D, t7d))
    A("")
    for line in cert_text(D):
        A(line)
    A("")
    for line in gap_context_text(D):
        A(line)
    A("")
    if t8:
        A("### T8. The compression loop and variant `m7`")
        A("")
        for line in t8[1]:
            A(line)
        A("### T9. $T(10^{-6})$ at several rotation angles")
        A("")
        for line in t9_lines(D, t9s, t9p):
            A(line)
        A("### T10. Where every circuit of a step comes from")
        A("")
        for line in t10_lines(D, t10t, t10s):
            A(line)
        A("### T11. The loop archive under the multi-angle key, and the baseline record")
        A("")
        for line in t11_lines(D, t11r, t11b):
            A(line)
    A("## 3. What it means")
    A("")
    for line in meaning(D, t4a, t4b, ck):
        A(line)
    A("")
    A("## 4. Problems, assumptions and what this report does not show")
    A("")
    for line in problems(D, ck, eps):
        A(line)
    A("")
    if D.with_m7:
        A("## 5. Owner decisions and open notes")
        A("")
        for line in decisions_lines(D):
            A(line)
    A(("## 6. Provenance" if D.with_m7 else "## 5. Provenance"))
    A("")
    A(f"{len(D.srcs)} source files; git commits of the study at which they were produced: {', '.join('`' + c + '`' for c in commits)}; package commit(s): "
      f"{', '.join('`' + str(c) + '`' for c in pk)}. All {len(D.srcs)} files have `git_dirty_study: false` and an empty `provenance_errors` "
      "(the renderer stops otherwise). Files regenerated before the `threads` field existed carry no thread record: their CX, CZ and $T$ counts do not depend on the BLAS "
      "thread count (the rotation counts at 2x4 can move by ±1 with the last bits of $\\Delta t$, audit 004 N7).")
    A("")
    A(prov.md())
    A("")
    return "\n".join(md), csvs, figs


# ---- text pieces that need data -----------------------------------------------------------------------------------------
def t7a_md(D, t):
    """Wide form of T7a: one row per (cell, threshold), one column per encoding: 'shots per circuit (total)'."""
    head = ["lattice", "point", "sector", "gap $E_1-E_0$", "circuits", "threshold"] + [
        (f"lsh [{lsh_registers(D)}-qubit unsolved register by lattice]" if e == "lsh" else e) + ": shots per circuit (total shots)" for e in D.encs]
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    byk = {}
    for r in t.rows:
        byk.setdefault((r[0], r[1], r[2], r[3], r[4], r[5], r[9]), {})[r[6].split(" ")[0]] = (r[7], r[8])
    for (lat_, g2, m, sec, nc, lv, gp), d in byk.items():
        cells = []
        for e in D.encs:
            v = d.get(e)
            cells.append("not reached on the grid" if v is None or v[0] is None else f"{v[0]} ({v[1]})")
        out.append("| " + " | ".join([lat_, point_label(g2, m), sec, sci_raw(gp), str(nc), sci_raw(lv, 0)] + cells) + " |")
    return "\n".join(out)


def t7b_md(D):
    """Compact markdown view of T7b: one row per (cell, shots, encoding); spinnet and lsh share a row where their subspaces are identical."""
    head = ["lattice", "point", "sector", "encoding", "shots per circuit (total shots)", "error: mean [min, max]", "subspace size: mean [min, max] of dimension",
            "captured weight: mean (min) **primary**", "recall: mean [min, max] (tie-dependent)", "exact support size; false positives (max)"]
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    for (Lx, g2, twoB) in cell_keys(D):
        for n in SHOW_SHOTS:
            if n not in D.shots:
                continue
            groups = []
            for e in D.encs:
                rs = D.cells.get((e, Lx, g2, twoB, n))
                if not rs:
                    continue
                for names, first in groups:          # same subspace for every seed as an earlier encoding: one shared row
                    if all(x["indices_sha256"] == y["indices_sha256"] for x, y in zip(first, rs)):
                        names.append(e)
                        break
                else:
                    groups.append(([e], rs))
            for names, rs in groups:
                lab = " = ".join(enc_label(e, nq(D, e, Lx)) if e == "lsh" else e for e in names)
                em, e0, e1 = stats(r["error"] for r in rs)
                sm, s0, s1 = stats(r["size"] for r in rs)
                cm, c0, _ = stats(r["captured_weight"] for r in rs)
                rm, r0, r1 = stats(r["recall"] for r in rs)
                out.append("| " + " | ".join([lat(Lx), point_label(g2, m_of(D, g2)), sector_label(twoB), lab, f"{n} ({n * rs[0]['n_circuits']})",
                                              f"{sci(em)} [{sci(e0)}, {sci(e1)}]", f"{fix(sm, 1)} [{s0}, {s1}] of {rs[0]['dim']}", f"{fix(cm, 6)} ({fix(c0, 6)})",
                                              f"{fix(rm, 3)} [{fix(r0, 3)}, {fix(r1, 3)}]", f"{rs[0]['exact_support_size']}; {max(r['false_positives'] for r in rs)}"]) + " |")
    return "\n".join(out)


def t7d_md(D, t):
    return t.md()


def cert_text(D):
    out = []
    cells = []
    for (Lx, g2, twoB) in cell_keys(D):
        rs = [r for e in D.encs for n in D.shots for r in D.cells.get((e, Lx, g2, twoB, n), [])]
        if rs and not any(r["gap_assumption_holds"] for r in rs):
            cells.append((Lx, g2, twoB, len(rs)))
    if cells:
        out.append("**Cells with no certified lower bound on $E_0$ at any shot value in this grid** (`gap_assumption_holds` false in every record of the cell, all encodings, shots and seeds; "
                   "`weinstein` may not be quoted there): " + "; ".join(f"{lat(Lx)}, $B={twoB // 2}$, $g^2={g2:g}$ (all {k} records)" for Lx, g2, twoB, k in cells) + ".")
        out.append("")
    Lmax = max(D.lattices)
    b1 = [r for r in D.records if r["Lx"] == Lmax and r["twoB"] == 2]
    if b1:
        k = sum(1 for r in b1 if r["gap_assumption_holds"])
        if k == 0:
            out.append(f"**{lat(Lmax)}, $B=1$ has no certified lower bound on $E_0$ anywhere in this grid** (both parameter points, every encoding, shots and seed: "
                       f"`gap_assumption_holds` is true in 0 of {len(b1)} records). The sampled-subspace energy there is still a valid upper bound (`variational_ok`).")
        else:
            out.append(f"At {lat(Lmax)}, $B=1$ (both parameter points) `gap_assumption_holds` is true in {k} of {len(b1)} records.")
        out.append("")
    above = sum(1 for r in D.records if r["kato_temple_exact_E1"] is None)
    out.append(f"In {above} of {len(D.records)} records `kato_temple_exact_E1` is empty: the Ritz value $E_R$ is not below the exact first excited energy $E_1$, so the "
               "subspace is not yet good enough for any certificate there.")
    return out


def archive_text(D, t6p, t6f):
    out = []
    out.append("**What was carried over (computed from the counts and verify files; each CX statement has the $T(10^{-6})$ of the same row):**")
    out.append("")

    def span(xs, f):
        return rng_int(min(f(x) for x in xs), max(f(x) for x in xs))

    def verr(e, Lx):
        vd = D.verify.get(("compressed", e, Lx))
        return None if vd is None else max(x["error"] for x in vd["terms"] if x["term"].startswith("plaq"))
    for e, entry in (("twelve", "r05-F4-005"), ("spinnet", "r02-F1-002")):
        if e not in D.encs:
            continue
        parts = []
        for Lx in D.lattices:
            g = [x for x in D.counts[("general", e, Lx)]["terms"] if x["kind"] == "plaq"]
            c = [x for x in D.counts[("compressed", e, Lx)]["terms"] if x["kind"] == "plaq"]
            parts.append(f"{lat(Lx)}: general {span(g, lambda x: x['logical']['cx'])} CX with $T(10^{{-6}})={span(g, lambda x: x['T_1e-6'])}$, compressed "
                         f"{span(c, lambda x: x['logical']['cx'])} CX with $T(10^{{-6}})={span(c, lambda x: x['T_1e-6'])}$ (verification error {sci_raw(verr(e, Lx))})")
        out.append(f"- `{entry}` ({e}): used on every plaquette. Per plaquette, " + "; ".join(parts) + ".")
    if "lsh" in D.encs:
        parts = []
        for Lx in D.lattices:
            c = [x for x in D.counts[("compressed", "lsh", Lx)]["terms"] if x["kind"] == "plaq"]
            g = [x for x in D.counts[("general", "lsh", Lx)]["terms"] if x["kind"] == "plaq"]
            parts.append(f"{lat(Lx)} [{D.counts[('compressed', 'lsh', Lx)]['n_qubits']}-qubit register]: general {span(g, lambda x: x['logical']['cx'])} CX "
                         f"($T(10^{{-6}})={span(g, lambda x: x['T_1e-6'])}$), compressed {span(c, lambda x: x['logical']['cx'])} CX "
                         f"($T(10^{{-6}})={span(c, lambda x: x['T_1e-6'])}$)")
        derived = all(x.get("derived") and not x.get("archive_id") for Lx in D.lattices
                      for x in D.counts[("compressed", "lsh", Lx)]["terms"] if x["kind"] == "plaq")
        out.append("- `lsh`: has " + ("no archive entry of its own; its compressed plaquette is **derived**" if derived else "an archive entry") +
                   " (the transcoder around the compressed spin-network plaquette; `derived = true`, empty `archive_id` in the counts files). Per plaquette, " + "; ".join(parts) + ".")
    out.append("")
    if t6f.rows:
        out.append("**The archive's best twelve-qubit entry `r05-F2-005`** (table below, from `verify/twelve_r05_F2_005_2x*.json`; the same table is `tables/T6_r05_F2_005.csv`).")
        out.append("")
        out.append(t6f.md())
        out.append("")
        out.append("Used as it is, the program has a gate on its "
                   "outer wires and the builder refuses it. With the outer wires kept at $|0\\rangle$ the circuit is wrong (the table gives the smallest error over plaquettes and points). "
                   "It is exact only after the outer reads are rewired to the Gauss-law parity of the lattice (largest error in the table), at the cost of the extra CX and read qubits listed. "
                   "It was not adopted because `r05-F4-005` needs no rewiring. No $T(10^{-6})$ was computed for `r05-F2-005` (the verdict step counts CX only), so none of its CX numbers can be "
                   "ranked against the others by $T$.")
    return out


def problems(D, ck, eps):
    L = []
    L.append("- **Recall is tie-dependent.** When basis states of equal weight (related by the reflection symmetry of the ladder) straddle the cut that defines the support, "
             "the eigensolver's rounding noise decides which of them is counted, so a recall value can move by up to the number of tie states divided by the support size "
             "with no change in physics (audit 004 N1). The tables therefore lead with the captured weight and quote recall only as a secondary, tie-dependent number "
             "with its minimum and maximum over seeds; a tie-closed recall range would need the exact ground-state vector, which is not stored in any result file.")
    L.append("- **Certificates.** Only `variational_ok` (always an upper bound), `weinstein` where `gap_assumption_holds` is true, and `kato_temple_exact_E1` labelled simulator-only are "
             "quoted; the Kato–Temple interval that uses the second Ritz value is omitted because it is not a rigorous bound (audit 004 N2). " +
             (f"{lat(max(D.lattices))} $B=1$ has no certified lower bound anywhere in the grid (T7d)." if not any(
                 r["gap_assumption_holds"] for r in D.records if r["Lx"] == max(D.lattices) and r["twoB"] == 2) else ""))
    ratios = sorted({round(b / a, 2) for a, b in zip(D.shots, D.shots[1:])})
    L.append("- **Shots.** Shots are per circuit; the circuit count differs by cell (T7a) so totals are given. "
             f"'Shots needed' is a {len(D.seeds)}-seed maximum on a coarse grid "
             f"(consecutive grid values differ by factors of {' or '.join(str(x) for x in ratios)}), not a confidence level and not an interpolated value.")
    samp = sorted({s["strings_tested"] for (e, Lx, sk), d in D.decoder.items() if d["mode"] == "sampled" for s in d["sectors"].values()})
    L.append("- **Decoder without sector knowledge.** The operational number is the sector-known one (SKQD uses it); the sector-blind denominator depends on the sectors of the "
             "basis (same for all encodings); the `twelve` value of the sampled rows (" + (", ".join(str(x) for x in samp) if samp else "none") +
             " strings per sector) is an estimate, supported by the structural argument and the exhaustive rows at the smaller lattices.")
    L.append(f"- **T count at equal accuracy.** $T(10^{{-6}})$ is the T count at accuracy {sci_raw(eps, 0)} *per rotation*, so the total synthesis error bound is the number of rotations "
             f"times {sci_raw(eps, 0)} (T4, column 'synthesis error bound'). Encodings with fewer rotations (`twelve`) are therefore held to a tighter total accuracy than the others; "
             "at equal total accuracy the T count of the encodings with many rotations would be higher than quoted (audit 003 N5). No re-synthesis at equal total accuracy was done.")
    L.append("- **What the verification proves.** The verification columns of every term are a *pattern-complete cover* (`fenc.verify.pattern_cover`; METHODS §8; checked by the locked tests "
             "`tests/acceptance/m7/test_verify_patterns.py`): the label cover (one basis state for each distinct local label of the term, in the sectors $2B=0$ and $2$) plus one basis state for every "
             "bit pattern of the term circuit's data qubits that occurs in those sectors and that the label cover does not show (for `twelve` hopping terms, every occupation of the sites between the ends). "
             "The operator depends on the local label only, but the circuit reads all its data qubits, so a label cover alone proves exactness only on the patterns it shows (audit 003 N1). "
             "What is proved: a **term** circuit is exact on every data-qubit pattern of the term circuit that occurs in the sectors $2B=0,2$ (up to the error quoted); a **step** circuit is exact on the "
             "reference states (the starting vectors used here). "
             f"Added to the label covers, from the verification files (term rows with `n_columns` > `n_label_cover` and the added columns): {cover_text(D)}. "
             "Plaquette rows have no added columns (the renderer checks this and stops otherwise); it also stops if a verification file is not declared pattern-complete or a term row lacks `n_label_cover`. "
             "The errors quoted in this report are the errors on these covers.")
    L.append("- **`spinnet` and `lsh` coincide in SKQD, by construction.** The LSH step is the spin-network step conjugated by a transcoder and the sampler uses the same code words, so the "
             "sampled subspaces are identical record by record (T7c); the LSH SKQD results carry no independent information, and LSH differs from the spin network in gate cost and decoder only. "
             "All three encodings coincide at 2x2 (every class has one label there); `twelve` differs at the larger lattices because of its two-stage sampling.")
    L.append("- **`twelve` reproducibility.** The `twelve` SKQD records are bit-for-bit reproducible only on the recorded machine and BLAS build with one BLAS thread: string weights that "
             "are exactly zero can come out as tiny rounding noise elsewhere and shift the random stream; the sampled distribution is unchanged (audit 004 N3). Rendering this report "
             "from the committed JSON is unaffected.")
    if D.with_m7:
        L += problems_m8(D)
    L.append("- **Not run.** A control 'unit codec with class completion' that would show whether the `twelve` advantage in SKQD is the encoding or its overlap-rule decoder (see section 3).")
    L.append("- **Not in this report.** " + ("" if D.with_m7 else "Hopping-compression loop (M7) results; ") + "device noise, hardware runs, static charges; link spin beyond $j_{\\max}=\\frac12$. The smallest raw error of any record is "
             f"{sci_raw(min(r['error'] for r in D.records))} (negative values are rounding), so errors below {sci_raw(ERR_FLOOR, 0)} are printed as upper limits.")
    if ck["summary_agrees"] is not None:
        n, bad = ck["summary_agrees"]
        L.append(f"- **Cross-checks computed by the renderer.** The 'shots needed' values agree with `skqd/summary.json` in {n - bad} of {n} (cell, threshold) entries; "
                 "the per-step shares in T4 add up to the step totals and agree with `counts/table_variants.json`; the `with_sector` block of every sector-blind decoder file equals "
                 "the sector-known file (the renderer stops otherwise).")
    return L


# --------------------------------------------------------------------------------------------------------------------
# variant m7 and the compression loop (--with-m7)
# --------------------------------------------------------------------------------------------------------------------
M7_TASKS = ("twelve-hop", "spinnet-hop", "lsh-transcoder", "lsh-diag")      # names only; every number comes from results/compress/<task>.json
KEY_NAMES = ("CX", "T(1e-6)", "depth", "wires")


def check_m7_sources(D):
    """With --with-m7 the m7 files must be a complete set and traceable: a counts and a verification file for every (encoding, lattice), the four loop
    digests, and every circuit that names a loop entry names a VALID entry of that task's digest whose program sha256 is the recorded one."""
    bad = []
    for e in D.encs:
        for Lx in D.lattices:
            if ("m7", e, Lx) not in D.counts:
                bad.append(f"counts/m7_{e}_2x{Lx}.json is missing")
            if ("m7", e, Lx) not in D.verify:
                bad.append(f"verify/m7_{e}_2x{Lx}.json is missing")
    for t in M7_TASKS:
        if t not in D.compress:
            bad.append(f"compress/{t}.json is missing")
    for (v, e, Lx), d in sorted(D.counts.items()):
        if v != "m7":
            continue
        for rows, what in ((d["terms"], "term"), (d["steps"][0]["circuits"], "step circuit")):
            for t in rows:
                if t.get("m7_entry"):
                    ent = next((x for x in D.compress.get(t["m7_task"], {}).get("entries", []) if x["id"] == t["m7_entry"]), None)
                    if ent is None or ent["valid"] is not True or ent["program_sha256"] != t["m7_program_sha256"]:
                        bad.append(f"counts/m7_{e}_2x{Lx}.json: {what} {t.get('term', t.get('kind'))} names {t['m7_task']}/{t['m7_entry']}, which is not a valid entry "
                                   "with that program sha256 in the compress digest")
    if bad:
        raise ReportError("the m7 source files are incomplete or inconsistent (the report is refused):\n  " + "\n  ".join(bad))


def key_str(k):
    return "n/a" if k is None else " / ".join(str(x) for x in k)


def trunc(txt, n=240):
    txt = " ".join(str(txt).split())
    return txt if len(txt) <= n else txt[: n - 1] + "…"


def loop_improvements(entries):
    """Valid entries in order of id that lower the running best key (lexicographic): [(entry, previous best key or None)]."""
    out, best = [], None
    for e in sorted(entries, key=lambda x: x["id"]):
        if e["valid"] and e["key"] is not None and (best is None or e["key"] < best):
            out.append((e, best))
            best = e["key"]
    return out


def t8_loop(D):
    """T8: (per-task table, per-round table, per-entry table) from the compress digests."""
    tt = Table("T8_loop_tasks", "T8 compression loop, per task", [
        ("task", None), ("encoding", None), ("entries", str), ("valid", str), ("invalid", str), ("rounds", str), ("families", None), ("stop reason", None),
        ("proposer runs", None), ("seed CX", None), ("best CX", None), ("best key (CX / T(1e-6) / depth / wires)", None), ("best entry", None),
        ("adopted by m7 (entry)", None), ("adopted key", None), ("adopted program sha256", None)])
    tr = Table("T8_loop_rounds", "T8 compression loop, per round", [
        ("task", None), ("round", str), ("entries", str), ("valid", str), ("invalid", str), ("families with an entry", None),
        ("families of the task with no entry", None), ("best valid key of the round", None),
        ("best valid key so far", None), ("best CX so far", None)])
    te = Table("T8_loop_entries", "T8 compression loop, every archive entry", [
        ("task", None), ("entry", None), ("round", str), ("family", None), ("parent", None), ("valid", None), ("reason", None), ("error", sci_raw),
        ("CX", None), ("T(1e-6)", None), ("depth", None), ("wires", None), ("lattice rows", str), ("lattice cover", None), ("lattice max error", sci_raw),
        ("program", None), ("program sha256", None), ("summary", None), ("discoveries", None), ("message", None)])
    for t in M7_TASKS:
        c = D.compress[t]
        ents = c["entries"]
        valid = [e for e in ents if e["valid"] and e["key"] is not None]
        seed = next((e for e in ents if e["family"] == "seed" and e["key"] is not None), None)
        best = min(valid, key=lambda e: (e["key"], e["id"])) if valid else None
        lp = c["loop"]
        fams = sorted({e["family"] for e in ents if e["family"] != "seed"})
        ad = c["adopted"]
        tt.add(t, c["encoding"], len(ents), len(valid), len(ents) - len(valid), max([e["round"] for e in ents] + [0]), ", ".join(fams) or "none",
               (f"{lp['stop_reason']}: {lp['stop_reason_text']}" if lp else "not closed (no loop.json)"), (lp["proposer_runs"] if lp else None),
               seed["key"][0] if seed else None, best["key"][0] if best else None, key_str(best["key"]) if best else None, best["id"] if best else None,
               ad["id"] if ad else "none (seed or no entry)", key_str(ad["key"]) if ad else None, ad["program_sha256"] if ad else None)
        run = None
        for r in sorted({e["round"] for e in ents}):
            er = [e for e in ents if e["round"] == r]
            vr = [e for e in er if e["valid"] and e["key"] is not None]
            bk = min((e["key"] for e in vr), default=None)
            if bk is not None and (run is None or bk < run):
                run = bk
            fr = sorted({e["family"] for e in er if e["family"] != "seed"})
            tr.add(t, r, len(er), len(vr), len(er) - len(vr), ", ".join(fr) or ("seed" if r == 0 else "none"),
                   (", ".join(f for f in fams if f not in fr) or "none") if r > 0 else "n/a", key_str(bk), key_str(run), run[0] if run else None)
        for e in sorted(ents, key=lambda x: x["id"]):
            k = e["key"] or [None] * 4
            te.add(t, e["id"], e["round"], e["family"], e["parent"], e["valid"], e["reason"], e["error"], *k, e["n_lattice_rows"], ", ".join(e["lattice_cover"]) or "none",
                   e["lattice_max_error"], e["program"], e["program_sha256"], e["summary"], " || ".join(e["discoveries"]), e["message"])
    return tt, tr, te


def m7_numbers(D):
    """Per (encoding, lattice): step CX of compressed and m7, T, terms adopted, entries used, fallbacks; verification of the m7 files."""
    rows = []
    for e in D.encs:
        for Lx in D.lattices:
            cm, c7 = D.counts[("compressed", e, Lx)], D.counts[("m7", e, Lx)]
            s7, sc = c7["steps"][0], cm["steps"][0]
            used = sorted({x for t in c7["terms"] for x in t.get("m7_all", [])})
            rows.append(dict(e=e, Lx=Lx, cx_c=sc["logical_sum_of_circuits"]["cx"], cx_m=s7["logical_sum_of_circuits"]["cx"], T_c=sc["T_1e-6"], T_m=s7["T_1e-6"],
                             adopted=c7["summary"]["n_terms_adopted"], n_terms=c7["summary"]["n_terms"], used=used, fallbacks=c7["summary"]["n_fallbacks"],
                             wires_c=sc["wires"], wires_m=s7["wires"], anc_c=sc["ancillas"], anc_m=s7["ancillas"]))
    return rows


def m7_text(D, tot):
    """What variant m7 buys and how it was verified: computed from the counts and verification files."""
    L = []
    rows = m7_numbers(D)
    parts = []
    for r in rows:
        lab = enc_label(r["e"], nq(D, r["e"], r["Lx"]))
        if D.with_m7:
            tc, tm_ = _step_T(D, "compressed", r["e"], r["Lx"]), _step_T(D, "m7", r["e"], r["Lx"])
            tpart = (f"mean $T(10^{{-6}})$ over the {len(tc)} angle points {_mean_int(tc):.0f} to {_mean_int(tm_):.0f} (fewer $T$ at {sum(y < x for x, y in zip(tc, tm_))} of {len(tc)} points; "
                     f"at the counting angle {r['T_c']} to {r['T_m']})")
        else:
            tpart = f"$T(10^{{-6}})$ {r['T_c']} to {r['T_m']}"
        parts.append(f"{lab} {lat(r['Lx'])}: {r['cx_c']} to {r['cx_m']} CX ({100.0 * (r['cx_m'] - r['cx_c']) / r['cx_c']:+.1f} %), {tpart}, "
                     f"{r['adopted']} of {r['n_terms']} terms from the loop")
    L.append("- **What variant `m7` buys** (step CX, compressed to `m7`; T4" + ("; $T$ from T9" if D.with_m7 else "") + "): " + "; ".join(parts) + ". "
             f"The step is cheaper in {sum(1 for r in rows if r['cx_m'] < r['cx_c'])} of {len(rows)} rows; the wires of a step change from {min(r['wires_c'] for r in rows)}–{max(r['wires_c'] for r in rows)} "
             f"(`compressed`) to {min(r['wires_m'] for r in rows)}–{max(r['wires_m'] for r in rows)} (`m7`), the ancillas from {min(r['anc_c'] for r in rows)}–{max(r['anc_c'] for r in rows)} to "
             f"{min(r['anc_m'] for r in rows)}–{max(r['anc_m'] for r in rows)}.")
    vs = [(d["summary"]["max_error"], k, d) for k, d in sorted(D.verify.items()) if k[0] == "m7"]
    npass = sum(1 for _, _, d in vs if d["summary"]["status"] == "PASS")
    nrows = sum(len(d["terms"]) for _, _, d in vs)
    nadd = sum(t["n_columns"] - t["n_label_cover"] for _, _, d in vs for t in d["terms"])
    nfb = sum(r["fallbacks"] for r in rows)
    L.append(f"- **How `m7` was verified.** {npass} of {len(vs)} `m7` verification files report PASS; the largest error of any term or step is {sci_raw(max(v[0] for v in vs))} "
             f"({max(vs, key=lambda x: x[0])[1][1]} {lat(max(vs, key=lambda x: x[0])[1][2])}), against {sci_raw(vs[0][2]['summary']['tol'], 0)}. Every term (diagonal, hopping, plaquette) is verified, "
             f"not only the plaquettes: {nrows} term rows (both parameter points), on the pattern-complete cover (the diagonal on every code word of both sectors), with {nadd} columns added to the label covers. "
             "The locked tests `tests/acceptance/m7/test_m7_variant.py` and `test_m7_variant_patterns.py` check the same circuits with the helpers of `tests/acceptance/conftest.py`, not with the code that produced these files.")
    L.append(f"- **Fallbacks.** A loop program that falls back to the production circuit (`ctx.baseline()`) cannot be cheaper and is never adopted; the build detects the fallback and records it. "
             f"Fallbacks recorded in the `m7` counts files: {nfb}. Which circuits of a step are uncompressed in the first place, and whether any of the {n_archived(D)} archived programs calls `ctx.baseline()`, is in T10 and T11.")
    return L


def evaluator_constants():
    """(THETAS, EPS_T, DIAG_POINTS) of the compression-loop evaluator (`fenc.compress.tasks`) and the package's `skqd.exact.mass_default`: read from the
    code at render time, so that T8 states the angle of the key's T without typing it."""
    for p in (str(STUDY / "src"), str(STUDY.parent / "src")):
        if p not in sys.path:
            sys.path.insert(0, p)
    from fenc.compress import tasks as T
    from skqd.exact import mass_default
    if not (len(T.THETAS) >= 1 and float(T.DIAG_POINTS[T.THETAS[0]][0]) > 0.0):
        raise ReportError("cannot read the angles and points of fenc.compress.tasks")
    return tuple(T.THETAS), float(T.EPS_T), {float(k): (float(v[0]), float(v[1])) for k, v in T.DIAG_POINTS.items()}, mass_default


def m7_angles(D):
    """{Lx: (theta, g2, m, theta_rule)}: the production angle and point of the counts files (`cost_point`, which requires all variants to agree) and the
    `theta_rule` string of the `m7` files (all of which must carry the same one)."""
    g2, m, th = cost_point(D)
    rules = {c["provenance"]["parameters"]["theta_rule"] for (v, e, L), c in D.counts.items() if v == "m7"}
    if len(rules) != 1:
        raise ReportError(f"counts/m7_*.json: the files disagree on theta_rule: {sorted(rules)}")
    return {Lx: (th[Lx], g2, m, next(iter(rules))) for Lx in D.lattices}


def angle_lines(D):
    """T8: the angle of the T in the loop keys and of the m7 rows; the line m = 3 g^2 / 16 of the lsh-diag T; the statements about angle and build-order
    dependence that cite tester reports (no number is typed: angles, couplings and the line come from the code and the JSON files)."""
    L = []
    A = L.append
    thetas, eps, dpts, mass_default = evaluator_constants()
    if eps != D.eps_T:
        raise ReportError(f"the evaluator's EPS_T ({eps}) differs from eps_T of the counts files ({D.eps_T})")
    ang = m7_angles(D)
    A("**At which angle $T$ is counted.** The $T(10^{-6})$ in the key (CX, $T$, depth, wires) of a loop entry is counted by the evaluator at its **first angle only**, "
      f"$\\theta={thetas[0]:g}$ (`fenc.compress.tasks.THETAS[0]`, read from the code when the report is rendered; $\\epsilon=10^{{{round(math.log10(eps))}}}$, equal to `eps_T` of the counts files). "
      f"The other evaluator angles, {', '.join(f'${t:g}$' for t in thetas[1:])}, test exactness (and the CX skeleton) only. "
      "The rows of variant `m7` in T3 and T4 are counted at the production angle $\\theta=\\Delta t$ of each lattice (the $B=0$ sector at the first coupling), read from `provenance.parameters.theta` of `counts/m7_*.json`: "
      + ", ".join(f"{lat(Lx)}: $\\theta={ang[Lx][0]:.4f}$" for Lx in D.lattices)
      + f". The counts files say: \"{next(iter(ang.values()))[3]}\". So the $T$ of a loop key and the $T$ of an `m7` row are counted at different angles and are not to be compared digit for digit; the CX counts do not depend on the angle.")
    A("")
    pts = {}
    for g2, m in D.points:
        pts.setdefault((g2, m), set()).add("the SKQD study points (`skqd/*.json`)")
    for Lx in D.lattices:
        pts.setdefault((ang[Lx][1], ang[Lx][2]), set()).add("the `m7` counts files")
    for th, (g2, m) in sorted(dpts.items()):
        pts.setdefault((g2, m), set()).add("the evaluator's `lsh-diag` points")
    rel = {k: abs(k[1] - mass_default(k[0])) <= 1e-12 * abs(k[1]) for k in pts}
    desc = "; ".join(f"{point_label(g2, m)} ($m/g^2={m / g2:.4f}$; {', '.join(sorted(src))})" for (g2, m), src in sorted(pts.items(), reverse=True))
    ratio = mass_default(1.0)
    if all(rel.values()):
        A("**`lsh-diag` $T$ and the coupling ratio.** The diagonal circuit of the loop is exact at every coupling, but its $T$ count is the cost of the *minimal* set of rotations at the couplings it was scored at. "
          f"The couplings of this study all lie on the package line $m=\\tfrac{{3}}{{16}}g^2$ (`skqd.exact.mass_default`; computed here from the points of the data, $m/g^2={ratio:.4f}$): {desc}. "
          "On that line the electric coefficient of one end flux, $\\tfrac{g^2}{2}\\cdot\\tfrac38=\\tfrac{3}{16}g^2$, equals the mass coefficient $m$, so two rotations of the diagonal cancel and the minimal rotation support shrinks. "
          "Hence the $T$ of the `lsh-diag` key (and of the `lsh-diag` circuit in the `m7` rows) is the true $T$ count for every coupling used in this study, but it **understates** the cost at a generic coupling (off the line), where the diagonal needs more rotations; "
          "the size of that excess was measured in `reports/tests/057` and `reports/tests/060` (the report does not recompute it: no committed result holds it). CX does not depend on the coupling.")
    else:
        off = ", ".join(point_label(g2, m) for (g2, m), ok in sorted(rel.items(), reverse=True) if not ok)
        A(f"**`lsh-diag` $T$ and the coupling ratio.** Points off the package line $m=\\tfrac{{3}}{{16}}g^2$ appear in the data: {off}. Where the electric coefficient of one end flux, $\\tfrac{{g^2}}{{2}}\\cdot\\tfrac38$, "
          f"differs from $m$ the two rotation angles of the diagonal do not coincide; the points of this report are: {desc}. See `reports/tests/057` and `reports/tests/060` for the size of the effect.")
    A("")
    ad = D.compress["spinnet-hop"]["adopted"]
    A("**Angle and build-order dependence of the loop's $T$.** *Computed in this report (owner decision of 2026-11-19 on Q10):* "
      f"T9 counts every step and term at {len(D.angles[a_keys(D)[0]]['points'])} angle points (minimum, mean, maximum of $T$), "
      "T11 re-scores all archive entries under the multi-angle key (the sum of $T$ over the points) and says, for each task, which entry is best under each key and whether any entry dominates the adopted one; "
      "the counts at each point of an `m7` step are made by a fresh interpreter (a new Python process that has built nothing before), and an `lsh-diag` archive entry is rebuilt with one fresh worker per build, so that the build-order dependence below does not enter them. "
      "*Quoted from the tester reports, not recomputed here:* "
      "(i) `spinnet-hop`: the $T$ gains of the round-4 entries were tuned to the scoring angle, and their ranking by $T$ was reversed at most of the other angles tested (`reports/tests/055`), so the order of the round-4 entries by $T$ is an artefact of that angle. "
      f"The adopted round-5 entry `{ad['id']}` has lower $T$ than the round-4 entries at every angle tested (`reports/tests/055` and `reports/tests/056`); {round5_sentence(D)} "
      f"(ii) `lsh-diag`: at points other than the scoring point ($\\theta={thetas[0]:g}$, {point_label(*dpts[thetas[0]])}; the dependence also occurs at the scoring angle with the other coupling point of the study) its $T$ depends on the order in which circuits were built in the same process (`reports/tests/060`, `reports/tests/061`); `scripts/m7_counts.py` builds in a fixed order and the committed counts were identical over several histories, "
      "so the committed numbers are reproducible with that script, but they are not a property of the circuit alone. Exactness and CX are not affected in either case. The owner decided on 2026-11-19 that $T$ is counted at several angles (Q10): the answer for this study is T9 and T11.")
    A("")
    return L


def family_lines(D):
    """T8: which families ran in each round of each task (archive entries), derived from results/compress/*.json."""
    L = []
    A = L.append
    parts = []
    for t in M7_TASKS:
        ents = D.compress[t]["entries"]
        fams = sorted({e["family"] for e in ents if e["family"] != "seed"})
        short = []
        for r in sorted({e["round"] for e in ents if e["round"] > 0}):
            fr = sorted({e["family"] for e in ents if e["round"] == r and e["family"] != "seed"})
            if fr != fams:
                short.append(f"round {r}: {', '.join(fr) or 'none'} (no entry from {', '.join(f for f in fams if f not in fr)})")
        parts.append(f"`{t}` (families with entries: {', '.join(fams)}): " + ("every family that has entries has an entry in every round" if not short else "; ".join(short)))
    A("**Which families ran in each round** (an entry in the archive is the evidence that a family ran; the columns \"families with an entry\" and \"families of the task with no entry\" of `tables/T8_loop_rounds.csv` give the same for every round). "
      "Rounds in which a family of the task has no archive entry: " + ". ".join(parts) + ". "
      "A family without an entry in a round was skipped (a budget decision recorded in `notes/STATUS.md`) or produced nothing archived; the archive cannot tell the two apart.")
    A("")
    return L


def loop_lines(D):
    """The markdown lines of the section on the compression loop."""
    L = []
    A = L.append
    A("A **compression loop** (METHODS §14, after Gu, Kemeny, Yelin, Lukin, arXiv:2610.22367) searched for cheaper circuits for the terms that carry most of the CX: a *proposer* (an agent) writes circuit programs; a deterministic "
      "*evaluator* decides whether a program is exact (error $\\le10^{-10}$ on the local basis states at three angles, and, in the full mode that fills the archive, on the pattern-complete cover of every lattice term it is embedded in) "
      "and scores it by the key (CX, $T(10^{-6})$, depth, wires), lexicographically; every program is archived with its evaluation (`compress/archive/<task>/entries/*.json`, summarised in `results/compress/<task>.json`). "
      "The first entry of every task, `r00-seed-000`, is its *seed program*: it re-emits the production circuit (`ctx.baseline()`) unchanged and is the starting point and the positive control of the loop. "
      "Four tasks: `twelve-hop` (the 7-qubit hopping core of the 12-qubit encoding, three values of $\\eta$), `spinnet-hop` (the 21 spin-network hopping circuits of the three lattices), `lsh-transcoder` "
      "(the corner and interior site maps of the LSH transcoder) and `lsh-diag` (the LSH diagonal term without the transcoder). The variant `m7` takes the best valid entry of each task for the circuits it is cheaper for; "
      "the plaquette is that of `compressed`.")
    A("")
    tt, tr, te = t8_loop(D)
    A("Per task (rounds, families, stop reasons from `loop.json`; keys are those of the evaluator, summed over the cases of the task for `spinnet-hop`, `lsh-transcoder`, `lsh-diag` and maximised over $\\eta$ for `twelve-hop`):")
    A("")
    A(tt.md())
    A("")
    A("Best valid key by round (every round of the archive; `tables/T8_loop_rounds.csv`):")
    A("")
    A(tr.md())
    A("")
    A("**What the improvements consist of.** For each task, the valid entries that lowered the running best key, in order, with the `SUMMARY` line of the program (the full `SUMMARY` and `DISCOVERY` lines of every entry are in `tables/T8_loop_entries.csv`):")
    A("")
    for t in M7_TASKS:
        c = D.compress[t]
        imp = loop_improvements(c["entries"])
        A(f"- `{t}`: " + "; ".join(f"`{e['id']}` ({e['family']}, parent {e['parent']}): {key_str(e['key'])}" + ("" if prev is None else f" (from {prev[0]} CX)") for e, prev in imp) + ".")
        for e, prev in imp:
            if prev is not None:
                A(f"  - `{e['id']}`: {trunc(e['summary'], 420)}")
        ad = next((x for x in c["entries"] if c["adopted"] and x["id"] == c["adopted"]["id"]), None)
        if ad and ad["discoveries"]:
            A(f"  - DISCOVERY lines of the adopted entry `{ad['id']}`: " + " ".join(f"({i + 1}) {trunc(x.replace('DISCOVERY:', '').strip(), 520)}" for i, x in enumerate(ad["discoveries"])))
    A("")
    A("**What failed.** Archive entries that are not valid, by reason (an invalid entry is archived like a valid one; it is never adopted):")
    A("")
    for t in M7_TASKS:
        c = D.compress[t]
        inv = [e for e in c["entries"] if not e["valid"]]
        if not inv:
            A(f"- `{t}`: no invalid entry among {len(c['entries'])}.")
            continue
        by = {}
        for e in inv:
            by.setdefault(e["reason"], []).append(e)
        A(f"- `{t}`: {len(inv)} of {len(c['entries'])} entries invalid: " + "; ".join(
            f"{r}: " + ", ".join(f"`{e['id']}` ({trunc(e['message'], 120)})" for e in es) for r, es in sorted(by.items())) + ".")
    A("")
    A("**Stop reasons.** " + "; ".join(
        f"`{t}`: " + (f"{D.compress[t]['loop']['stop_reason']} ({D.compress[t]['loop']['stop_reason_text']}), {D.compress[t]['loop']['proposer_runs']} proposer runs, "
                      f"{D.compress[t]['loop']['rounds']} rounds" if D.compress[t]["loop"] else "loop not closed (no `loop.json`)") for t in M7_TASKS) + ".")
    A("")
    for line in family_lines(D):
        A(line)
    for line in angle_lines(D):
        A(line)
    A("**Archive integrity and traceability.** "
      + "; ".join(f"`{t}`: {len(D.compress[t]['archive_problems'])} integrity problems (program hashes, index), "
                  f"{sum(1 for e in D.compress[t]['entries'] if e['valid'] and e['n_lattice_rows'] and e['lattice_cover'] == ['pattern'])} of "
                  f"{sum(1 for e in D.compress[t]['entries'] if e['valid'])} valid entries have lattice records, all on the pattern cover" for t in M7_TASKS)
      + ". Every circuit of the `m7` counts files that comes from the loop names its task, entry and the program's sha256, and the renderer checks that entry against the digest (it stops otherwise).")
    A("")
    return (tt, tr, te), L


# --------------------------------------------------------------------------------------------------------------------
# M8 (--with-m7): T at several rotation angles (T9), where every circuit comes from (T10), the archive under the multi-angle key (T11),
# the owner decisions and audit notes (plan prompts/005 section 3.5)
# --------------------------------------------------------------------------------------------------------------------
M8_DIRS = ("angles", "rerank")
KEY_POINT_ID = "gen:0.37"
PAIRS = (("general", "compressed"), ("compressed", "m7"))
KIND_ORDER = ("diag", "hop", "plaq", "transcoder")


def protocols(D):
    """{variant: protocol text} read from the angles files of that variant (every file of a variant must carry the same text)."""
    out = {}
    for v in D.variants:
        texts = sorted({D.angles[k]["protocol"] for k in a_keys(D) if k[0] == v})
        if len(texts) != 1:
            raise ReportError(f"angles/{v}_*.json: the files carry {len(texts)} different protocol texts: {texts}")
        out[v] = texts[0]
    return out


def protocol_sentence(D):
    return "; ".join(f"`{v}`: {t}" for v, t in protocols(D).items())


QUOTED_HISTORY = ("3 of 63 builds, all at 2x4, by up to 26 $T$ (planner prototype, `prompts/005` §2, P4), and by up to 72 $T$ in tester 060 (`reports/tests/060`)")   # QUOTED, not computed
LSH_DIAG_GENERIC_EXCESS = "+14 % to +16 %"      # QUOTED, not computed: tester 060 (generic coupling T of about 2608 to 2666 against 2294) and tester 057 (about +15 %)


def n_archived(D):
    """The number of archive entries of the four loop tasks (the 48 programs), from the rerank files."""
    return sum(len(D.rerank[t]["entries"]) for t in M7_TASKS)


def t_share(d):
    """(T of the uncompressed circuits of the step at the counting angle, share at the counting angle, mean over the points of the share): from one angles file."""
    sh, cnt = [], None
    for r in d["rows"]:
        tu = sum(x["T"] for x in r["circuits"] if x["source"] == "uncompressed")
        sh.append(tu / r["step"]["T"])
        if r["point"] == "prod:g2=4:2B=0:k=1":
            cnt = (tu, tu / r["step"]["T"])
    return cnt[0], cnt[1], math.fsum(sh) / len(sh)


def round5_sentence(D):
    """T8: what distinguishes the adopted spinnet-hop entry among the entries of the last round, and where it ranks under the multi-angle key (from rerank/spinnet-hop.json)."""
    d = D.rerank["spinnet-hop"]
    ents = {e["id"]: e for e in d["entries"]}
    ad = ents.get(d["adopted"])
    if ad is None:
        return "the study adopts no `spinnet-hop` entry."
    last = max(e["round"] for e in d["entries"])
    others = sorted((e for e in d["entries"] if e["round"] == last and e["id"] != ad["id"]), key=lambda e: e["id"])
    best = ents[d["best_multi"]]
    txt = ""
    if d["best_single"] == ad["id"]:       # the adoption rule of plan 003: the smallest key at theta = 0.37
        txt = (f"it was adopted as the best entry under the key at $\\theta=0.37$ ($T$ {ad['key_single'][1]}, "
               + ("against " + ", ".join(str(e["key_single"][1]) for e in others) + f" for the other round-{last} entries" if others else "no other round entry")
               + (", at equal CX" if all(e["cx"] == ad["cx"] for e in others) else "") + "); ")
    if others:
        txt += f"among the round-{last} entries it also has "
        if all(ad["depth"] < e["depth"] for e in others):
            txt += f"the lowest depth ({ad['depth']} against " + " and ".join(str(e["depth"]) for e in others) + ")"
        else:
            txt += f"depth {ad['depth']} (others: " + ", ".join(str(e["depth"]) for e in others) + ")"
    else:
        txt += f"its depth is {ad['depth']}"
    if best["id"] == ad["id"]:
        return txt + f"; under the multi-angle key of T11 it ranks first."
    return (txt + f"; under the multi-angle key of T11 it ranks {d['adopted_rank_multi']}, behind `{best['id']}` by {ad['T_sum'] - best['T_sum']} $T$ of {ad['T_sum']}, "
            + ("without dominance." if not d["adopted_dominated_by"] else "dominated by " + ", ".join(d["adopted_dominated_by"]) + "."))


def a_keys(D):
    """The (variant, encoding, Lx) of the angles files in report order: lattice, encoding, variant."""
    return [(v, e, Lx) for Lx in D.lattices for e in D.encs for v in D.variants]


def check_m8_sources(D):
    """With --with-m7 the angles and rerank files must be a complete, passing set that agrees with the counts files and the compress digests."""
    bad = []
    for v, e, Lx in a_keys(D):
        d = D.angles.get((v, e, Lx))
        if d is None:
            bad.append(f"angles/{v}_{e}_2x{Lx}.json is missing")
            continue
        s = d["summary"]
        if s["status"] != "PASS" or not all(s["checks"].values()):
            bad.append(f"angles/{v}_{e}_2x{Lx}.json: summary.status {s['status']}, failed checks {sorted(k for k, ok in s['checks'].items() if not ok)}")
        ids = [p["id"] for p in d["points"]]
        if ids != [r["point"] for r in d["rows"]] or len(set(ids)) != len(ids) or KEY_POINT_ID not in ids or ids[0] != KEY_POINT_ID:
            bad.append(f"angles/{v}_{e}_2x{Lx}.json: the rows do not follow the list of points")
        ref = D.angles.get(("general", e, Lx))
        if ref is not None and ids != [p["id"] for p in ref["points"]]:
            bad.append(f"angles/{v}_{e}_2x{Lx}.json: the points differ from those of the variant general (the three variants of an encoding and lattice must share one list)")
        c = D.counts.get((v, e, Lx))
        cp = next((r for r in d["rows"] if r["point"] == "prod:g2=4:2B=0:k=1"), None)
        if c is not None and cp is not None:
            step = c["steps"][0]
            if (cp["step"]["cx"], cp["step"]["T"]) != (step["logical_sum_of_circuits"]["cx"], step["T_1e-6"]):
                bad.append(f"angles/{v}_{e}_2x{Lx}.json: the counting point (CX {cp['step']['cx']}, T {cp['step']['T']}) differs from counts/{v}_{e}_2x{Lx}.json "
                           f"(CX {step['logical_sum_of_circuits']['cx']}, T {step['T_1e-6']})")
        if d["eps_T"] != D.eps_T:
            bad.append(f"angles/{v}_{e}_2x{Lx}.json: eps_T {d['eps_T']} differs from the counts files")
    for t in M7_TASKS:
        d = D.rerank.get(t)
        if d is None:
            bad.append(f"rerank/{t}.json is missing")
            continue
        s = d["summary"]
        if s["status"] != "PASS" or not all(s["checks"].values()):
            bad.append(f"rerank/{t}.json: summary.status {s['status']}, failed checks {sorted(k for k, ok in s['checks'].items() if not ok)}")
        comp = D.compress.get(t)
        want = comp["adopted"]["id"] if comp and comp["adopted"] else None
        if d["adopted"] != want:
            bad.append(f"rerank/{t}.json adopts {d['adopted']}, compress/{t}.json adopts {want}")
        if comp is not None and [x["id"] for x in d["entries"]] != sorted(x["id"] for x in comp["entries"]):
            bad.append(f"rerank/{t}.json does not hold exactly the entries of compress/{t}.json")
    if bad:
        raise ReportError("the angles / rerank source files are incomplete or inconsistent (the report is refused):\n  " + "\n  ".join(bad))


def _mean_int(vs):
    return sum(vs) / len(vs)


def fix1(v):
    return "n/a" if v is None else f"{v:.1f}"


def fix2(v):
    return "n/a" if v is None else f"{v:.2f}"


def _step_T(D, v, e, Lx):
    return [r["step"]["T"] for r in D.angles[(v, e, Lx)]["rows"]]


def pair_rows(D):
    """The rows of `T9_angles_pairs` (encoding, lattice, from, to, points, T mean from, T mean to, change, fewer, more, equal)."""
    return t9_tables(D)[1].rows


def t9_tables(D):
    ts = Table("T9_angles_steps", "T9 step T(1e-6) at the angle points", [
        ("encoding", None), ("lattice", None), ("variant", None), ("points", str), ("CX", str), ("T min", str, "$T_{\\min}$"), ("T mean", fix1, "$\\bar T$"),
        ("T max", str, "$T_{\\max}$"), ("T mean (production angles)", fix1, "$\\bar T$ (production angles)"), ("T at the counting angle", str, "$T$ at the counting angle"),
        ("(max - min) / mean", pct, "$(T_{\\max}-T_{\\min})/\\bar T$")])
    for v, e, Lx in a_keys(D):
        s = D.angles[(v, e, Lx)]["stats"]["step"]
        ts.add(e, lat(Lx), v, s["n_points"], s["cx"], s["T_min"], s["T_mean"], s["T_max"], s["T_mean_production"], s["T_counting_point"],
               (s["T_max"] - s["T_min"]) / s["T_mean"])
    tp = Table("T9_angles_pairs", "T9 variant comparison at every angle point", [
        ("encoding", None), ("lattice", None), ("from", None), ("to", None), ("points", str), ("T mean (from)", fix1, "$\\bar T$ (from)"),
        ("T mean (to)", fix1, "$\\bar T$ (to)"), ("T mean change", pct, "change of $\\bar T$"), ("points with fewer T", str, "points with fewer $T$"),
        ("points with more T", str, "points with more $T$"), ("points with equal T", str, "points with equal $T$")])
    for Lx in D.lattices:
        for e in D.encs:
            for a, b in PAIRS:
                ta, tb = _step_T(D, a, e, Lx), _step_T(D, b, e, Lx)
                tp.add(e, lat(Lx), a, b, len(ta), _mean_int(ta), _mean_int(tb), (_mean_int(tb) - _mean_int(ta)) / _mean_int(ta),
                       sum(y < x for x, y in zip(ta, tb)), sum(y > x for x, y in zip(ta, tb)), sum(y == x for x, y in zip(ta, tb)))
    tq = Table("T9_angles_points", "T9 every step at every angle point", [
        ("encoding", None), ("lattice", None), ("variant", None), ("point", None), ("origin", None), ("theta", None), ("g2", None), ("m", None), ("CX", str), ("T", str)])
    for v, e, Lx in a_keys(D):
        d = D.angles[(v, e, Lx)]
        for p, r in zip(d["points"], d["rows"]):
            tq.add(e, lat(Lx), v, p["id"], p["origin"], p["theta"], p["g2"], p["m"], r["step"]["cx"], r["step"]["T"])
    tt = Table("T9_angles_terms", "T9 every term: T over the angle points", [
        ("encoding", None), ("lattice", None), ("variant", None), ("term", None), ("CX", str), ("T min", str), ("T mean", fix1), ("T max", str)])
    for v, e, Lx in a_keys(D):
        for x in D.angles[(v, e, Lx)]["stats"]["terms"]:
            tt.add(e, lat(Lx), v, x["term"], x["cx"], x["T_min"], x["T_mean"], x["T_max"])
    return ts, tp, tq, tt


def _kind(term):
    return "transcoder" if term.startswith("transcoder") else term.rstrip("0123456789")


def t10_tables(D):
    t = Table("T10_sources", "T10 source of every circuit", [
        ("encoding", None), ("lattice", None), ("variant", None), ("scope", None), ("term", None), ("source", None), ("parts", None), ("why", None),
        ("fallback", None), ("CX", str)])
    ts = Table("T10_step_sources", "T10 uncompressed circuits per step", [
        ("encoding", None), ("lattice", None), ("variant", None), ("circuits", str), ("uncompressed circuits", str), ("CX", str),
        ("CX in uncompressed circuits", str), ("share of CX in uncompressed circuits", pct), ("fallbacks to ctx.baseline", str),
        ("T in uncompressed circuits (counting angle)", str, "$T$ in uncompressed circuits (counting angle)"),
        ("share of T in uncompressed circuits (counting angle)", pct, "share of $T$ (counting angle)"),
        ("share of T in uncompressed circuits (mean over the points)", pct, "share of $T$ (mean over the points)")])
    for v, e, Lx in a_keys(D):
        if v == "general":
            continue
        src = D.angles[(v, e, Lx)]["sources"]
        for scope, key in (("term", "terms"), ("step", "circuits")):
            for x in src[key]:
                t.add(e, lat(Lx), v, scope, x["term"], x["source"], "; ".join(x["parts"]), x["why"], x["fallback"], x["cx"])
        tu, sc, sm = t_share(D.angles[(v, e, Lx)])
        ts.add(e, lat(Lx), v, src["n_circuits"], src["n_uncompressed_circuits"], src["cx_step"], src["cx_uncompressed"],
               src["cx_uncompressed"] / src["cx_step"] if src["cx_step"] else None, src["n_fallbacks"], tu, sc, sm)
    return t, ts


def _dominates(b, a):
    """Plan 005 section 3.2: b is nowhere worse than a (CX, depth, wires, T at every point) and somewhere better."""
    pts = list(a["T_by_point"])
    le = b["cx"] <= a["cx"] and b["depth"] <= a["depth"] and b["qubits"] <= a["qubits"] and all(b["T_by_point"][p] <= a["T_by_point"][p] for p in pts)
    lt = b["cx"] < a["cx"] or b["depth"] < a["depth"] or b["qubits"] < a["qubits"] or any(b["T_by_point"][p] < a["T_by_point"][p] for p in pts)
    return le and lt


def t11_tables(D):
    t = Table("T11_rerank", "T11 every archive entry under the multi-angle key", [
        ("task", None), ("entry", None), ("round", str), ("family", None), ("CX", str), ("T(1e-6) at 0.37", str, "$T(10^{-6})$ at 0.37"), ("T sum", str, "$\\Sigma_T$"), ("points", str),
        ("T mean", fix1, "$\\bar T$"), ("T min", str, "$T_{\\min}$"), ("T max", str, "$T_{\\max}$"), ("depth", str), ("wires", str), ("rank (key at 0.37)", str), ("rank (multi-angle key)", str), ("adopted by m7", yes_no),
        ("builds", str), ("builds that called ctx.baseline", str), ("builds that returned the baseline circuit", str)])
    tb = Table("T11_baseline", "T11 baseline record per entry and case", [
        ("task", None), ("entry", None), ("case", None), ("builds", str), ("builds that called ctx.baseline", str), ("builds that returned the baseline circuit", str)])
    for task in M7_TASKS:
        d = D.rerank[task]
        for e in d["entries"]:
            t.add(task, e["id"], e["round"], e["family"], e["cx"], e["key_single"][1], e["T_sum"], e["n_points"], e["T_mean"], e["T_min"], e["T_max"], e["depth"],
                  e["qubits"], d["ranking_single"].index(e["id"]) + 1, d["ranking_multi"].index(e["id"]) + 1, e["id"] == d["adopted"], e["n_builds"],
                  e["baseline_builds"], e["baseline_same_builds"])
            for c in e["cases"]:
                tb.add(task, e["id"], c["case"], c["n_points"], c["baseline_builds"], c["baseline_same_builds"])
    return t, tb


def _enc_names(D):
    return ", ".join(f"`{e}`" for e in D.encs)


def t9_lines(D, ts, tp):
    """T9 prose and markdown tables, every number computed from results/angles/*.json."""
    L = []
    A = L.append
    any_d = D.angles[a_keys(D)[0]]
    n_pts = sorted({len(d["points"]) for d in D.angles.values()})
    gen = [p for p in any_d["points"] if p["origin"] == "generic"]
    gen_pts = list(dict.fromkeys((p["g2"], p["m"]) for p in gen))
    ev_angles = ", ".join(f"{t:g}" for t in evaluator_constants()[0])          # the evaluator's angles, read from the code (not "the first three" of the regrouped list)          # in order of first appearance
    prod_by_lat = {}
    for Lx in D.lattices:
        ps = [p for p in D.angles[("general", D.encs[0], Lx)]["points"] if p["origin"] == "production"]
        prod_by_lat[Lx] = ps
    n_prod = {len(v) for v in prod_by_lat.values()}
    g2s = sorted({p["g2"] for v in prod_by_lat.values() for p in v}, reverse=True)
    twoBs = sorted({p["twoB"] for v in prod_by_lat.values() for p in v})
    ks_ = sorted({p["k"] for v in prod_by_lat.values() for p in v})
    cx_ok = sum(1 for d in D.angles.values() if d["summary"]["checks"]["cx_constant_over_points"])
    sp = [(r[10], r[2], r[0], r[1]) for r in ts.rows]
    lo, hi = min(sp), max(sp)
    pcounting = "prod:g2=4:2B=0:k=1"
    A("The gridsynth $T$ count of a rotation depends on its angle (Ross–Selinger, arXiv:1403.2975), and the hopping circuits repeat the same angles on every link, so the $T(10^{-6})$ of a step "
      "is not one number: it moves with the angle at which the step is built. The $T$ of T3, T4 and T6 is counted at one angle per lattice (the *counting angle*, "
      f"point `{pcounting}`: $\\theta=\\Delta t$ of the $B=0$ sector at the first coupling), and the $T$ in the keys of the compression loop at $\\theta={any_d['points'][0]['theta']:g}$ (T8). "
      "On the decision of the owner of 2026-11-19 (question Q10) every step and every term is counted here at several angles: "
      "**all T statements about variants and encodings in this report are made with the mean over the angle points and the number of points at which they hold.** "
      f"Source: the {len(D.angles)} files `results/angles/<variant>_<encoding>_2x<L>.json`, written by `scripts/m8_angles.py` (counted with `fenc.angles`, `eps` = {sci_raw(D.eps_T, 0)} per rotation).")
    A("")
    A(f"**The angle points** ({', '.join(str(n) for n in n_pts)} per lattice; `fenc.angles.points`, stored in every file `results/angles/*.json`). "
      f"*Generic* ({len(gen)}), each with the coupling that `fenc.compress.tasks.diag_point` assigns to it: "
      + "; ".join("$\\theta\\in\\{" + ", ".join(f"{p['theta']:g}" for p in gen if (p["g2"], p["m"]) == gm) + "\\}$ at (" + point_label(*gm) + ")" for gm in gen_pts) +
      f" (the evaluator proved every archived program exact at {ev_angles}, `fenc.compress.tasks.THETAS`; all five are the angles of the tester reports `reports/tests/055` and `056`). "
      f"*Production* ({', '.join(str(n) for n in sorted(n_prod))}): $\\theta=k\\,\\Delta t$ with $g^2\\in\\{{{', '.join(f'{g:g}' for g in g2s)}\\}}$, $2B\\in\\{{{', '.join(str(b) for b in twoBs)}\\}}$, "
      f"$k=1,\\dots,{max(ks_)}$ ($\\Delta t=\\pi/W$ of the sector; $m=\\tfrac3{{16}}g^2$): the angles of the circuits $S(k\\Delta t)$ that the study samples. Range of the production angles: "
      + "; ".join(f"{lat(Lx)}: {min(p['theta'] for p in ps):.4f}–{max(p['theta'] for p in ps):.4f}" for Lx, ps in prod_by_lat.items())
      + ". All points lie on the package line $m=\\tfrac{3}{16}g^2$ (checked in the closing section, note N1). "
      f"Protocol (read from the files, per variant): {protocol_sentence(D)}. A *fresh interpreter* is a new Python process that has built nothing before; `PYTHONHASHSEED=0` fixes the seed of Python's string hashing, "
      f"so that the iteration order of sets, and with it any choice a program makes among equivalent options, is the same in every run. Random angles and a denser grid were not used: the question is whether one angle is representative, and {n_pts[0]} points answer it.")
    A("")
    A(f"**What the counts show.** CX and the number of rotations of every step, every circuit of a step and every term are the same at every angle point (check `cx_constant_over_points` in {cx_ok} of {len(D.angles)} files); "
      f"only the $T$ changes. Over the {n_pts[0]} points the $T(10^{{-6}})$ of a step moves, as $(T_{{\\max}}-T_{{\\min}})/\\bar T$, by {pct(lo[0])} (`{lo[2]}` {lo[3]}, variant `{lo[1]}`) at least and {pct(hi[0])} "
      f"(`{hi[2]}` {hi[3]}, variant `{hi[1]}`) at most (T9 `T9_angles_steps`; the column 'T at the counting angle' is the value of T4). A $T$ difference between two encodings or variants smaller than this spread therefore says nothing "
      "unless it holds at every point; the comparison table says at how many points it does.")
    A("")
    A("Steps (CX, and $T(10^{-6})$ over the angle points; `tables/T9_angles_steps.csv`):")
    A("")
    A(ts.md(cols=[0, 1, 2, 4, 5, 6, 7, 8, 9, 10]))
    A("")
    A("Variant comparison, point by point (`tables/T9_angles_pairs.csv`; 'fewer' = the variant on the right needs fewer $T$ than the one on the left at that angle point):")
    A("")
    A(tp.md(cols=[0, 1, 2, 3, 5, 6, 7, 8, 9, 10]))
    A("")
    for a, b in PAIRS:
        rows = [r for r in tp.rows if (r[2], r[3]) == (a, b)]
        lower = [r for r in rows if r[6] < r[5]]
        every = [r for r in rows if r[8] == r[4]]
        worse_all = [r for r in rows if r[9] == r[4]]
        mixed = [r for r in rows if r not in every and r not in worse_all]
        A(f"- `{a}` → `{b}`: the mean $T$ over the points is lower in {len(lower)} of {len(rows)} (encoding, lattice) rows; the variant on the right needs fewer $T$ at every one of the points in {len(every)} rows, "
          f"more $T$ at every point in {len(worse_all)} rows, and the order depends on the angle in {len(mixed)} rows"
          + (": " + ", ".join(f"{r[0]} {r[1]} (fewer at {r[8]}, equal at {r[10]}, more at {r[9]} of {r[4]} points)" for r in mixed) if mixed else "") + ".")
    A("")
    A("Every term at every point is in `tables/T9_angles_terms.csv` (CX, minimum, mean, maximum of $T$) and every step at every point in `tables/T9_angles_points.csv`.")
    A("")
    return L


def _kind_summary(D, v, e):
    """For T10: which circuits of the step of (variant v, encoding e) are uncompressed, by kind, over the lattices."""
    by = {}
    why = {}
    for Lx in D.lattices:
        src = D.angles[(v, e, Lx)]["sources"]
        for x in src["circuits"]:
            k = _kind(x["term"])
            n_all, n_un = by.get(k, (0, 0))
            by[k] = (n_all + 1, n_un + (x["source"] == "uncompressed"))
            if x["source"] == "uncompressed":
                why.setdefault(x["why"], set()).add(k)
    return by, why


def t10_lines(D, tt, ts):
    L = []
    A = L.append
    A("Variant `compressed` replaces the plaquette only (plan 003, step 4.5); variant `m7` replaces, in addition, the circuits for which a loop program of T8 has fewer CX. "
      "A circuit is labelled **uncompressed** when it equals the circuit of variant `general` gate for gate (same data qubits and wires, same gate names and wires in order, parameters equal to $10^{-12}$); "
      "the label is decided by comparing the two circuits, never from a record the circuit carries. Otherwise the circuit is `archive` (the plaquette circuit of the su2qc-encoding archive), `loop` "
      "(a program of the compression loop) or `loop+archive`, with the entry named in `parts`. The reason of an uncompressed circuit is one of: "
      "`no compressed circuit for this term` (no archive circuit and no loop task covers it), `loop program not cheaper`, `loop program called ctx.baseline()` (a *fallback*: the program returned the production circuit). "
      "The labels are the same at every angle point of T9 (checked). Every circuit and every term is listed in `tables/T10_sources.csv`.")
    A("")
    A(ts.md(cols=[0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11]))
    A("")
    A("**Direct answer: which circuits of a step are uncompressed.** Fallbacks to `ctx.baseline()` in the steps: "
      f"{sum(r[8] for r in ts.rows)} (in all {len(ts.rows)} rows). Uncompressed by design (summed over {', '.join(lat(Lx) for Lx in D.lattices)}): "
      + "; ".join(f"`{v}`: " + ", ".join(f"`{e}` {_uncompressed_phrase(D, v, e)}" for e in D.encs) for v in ("compressed", "m7")) + ".")
    A("")
    for v in ("compressed", "m7"):
        parts = []
        for e in D.encs:
            by, why = _kind_summary(D, v, e)
            kinds = [k for k in KIND_ORDER if k in by] + sorted(k for k in by if k not in KIND_ORDER)
            unc = [(k, by[k][1], by[k][0]) for k in kinds if by[k][1]]
            comp = [(k, by[k][0] - by[k][1], by[k][0]) for k in kinds if by[k][0] > by[k][1]]
            reasons = "; ".join(f"{w}" for w in sorted(why)) if why else "no uncompressed circuit"
            parts.append(f"`{e}`: uncompressed: " + (", ".join(f"{k} ({u} of {n} circuits)" for k, u, n in unc) + f" (reason: {reasons})" if unc else "none")
                         + "; replaced by an archive or loop circuit: " + (", ".join(f"{k} ({u} of {n})" for k, u, n in comp) if comp else "none"))
        A(f"- **`{v}`** (circuits of the step): " + ". ".join(parts) + ".")
    A("")
    rows = {v: [r for r in ts.rows if r[2] == v] for v in ("compressed", "m7")}
    A("**What this means.** In `compressed` the uncompressed circuits carry "
      f"{pct(min(r[7] for r in rows['compressed']))}–{pct(max(r[7] for r in rows['compressed']))} of the CX of a step (the diagonal and every hopping circuit are the general ones); in `m7` "
      f"{pct(min(r[7] for r in rows['m7']))}–{pct(max(r[7] for r in rows['m7']))}. Fallbacks to `ctx.baseline()` in the circuits of these steps: "
      f"{sum(r[8] for r in rows['compressed']) + sum(r[8] for r in rows['m7'])} (all {len(rows['compressed']) + len(rows['m7'])} rows). "
      f"The same question for the {n_archived(D)} archived loop programs, which were scored by an evaluator that records no trace of a call of `ctx.baseline()`, is answered under T11.")
    A("")
    rem = [r for r in rows["m7"] if r[4]]
    if rem:
        encs = sorted({r[0] for r in rem}, key=D.encs.index)
        kinds = sorted({{"diag": "diagonal"}.get(_kind(x["term"]), _kind(x["term"])) for e in encs for Lx in D.lattices
                        for x in D.angles[("m7", e, Lx)]["sources"]["circuits"] if x["source"] == "uncompressed"})
        per = "; ".join(f"`{e}` " + f"{pct(min(r[11] for r in rem if r[0] == e), 1)}–{pct(max(r[11] for r in rem if r[0] == e), 1)}" for e in encs)
        A("**The uncompressed part of `m7` is small in CX and not small in $T$.** The circuits of `m7` that remain uncompressed are the " + " and ".join(kinds) + " of "
          + " and ".join(f"`{e}`" for e in encs) + f" (no loop task covered it). They carry {pct(min(r[7] for r in rem), 1)}–{pct(max(r[7] for r in rem), 1)} of the CX of a step but "
          f"{pct(min(r[11] for r in rem), 1)}–{pct(max(r[11] for r in rem), 1)} of its $T(10^{{-6}})$ (mean over the angle points; by encoding: {per}; at the counting angle "
          f"{pct(min(r[10] for r in rem), 1)}–{pct(max(r[10] for r in rem), 1)}). The CX share alone does not show this cost.")
        A("")
    return L


def _uncompressed_phrase(D, v, e):
    """Positive phrase for the uncompressed circuits of a step of (variant, encoding): 'the diagonal and every hop', 'none' ..."""
    by, _ = _kind_summary(D, v, e)
    kinds = [k for k in KIND_ORDER if k in by] + sorted(k for k in by if k not in KIND_ORDER)
    out = []
    for k in kinds:
        n_all, n_un = by[k]
        if n_un == 0:
            continue
        name = {"diag": "the diagonal", "hop": "hop", "plaq": "plaquette", "transcoder": "transcoder"}.get(k, k)
        if k == "diag":
            out.append("the diagonal" if n_un == n_all else f"the diagonal ({n_un} of {n_all})")
        else:
            out.append(f"every {name} circuit" if n_un == n_all else f"{n_un} of {n_all} {name} circuits")
    return "none" if not out else (out[0] if len(out) == 1 else ", ".join(out[:-1]) + " and " + out[-1])


def t11_lines(D, t11, base):
    L = []
    A = L.append
    A(f"Source: the {len(D.rerank)} files `results/rerank/<task>.json`, written by `scripts/m8_angles.py` (`fenc.compress.rerank`). "
      "The compression loop ranked circuit programs by the key (CX, $T(10^{-6})$ at $\\theta=0.37$, depth, wires). Here every one of the "
      f"{sum(len(D.rerank[t]['entries']) for t in M7_TASKS)} archive entries is rebuilt at the angle points of T9 (points per case: "
      + ", ".join(f"`{t}` {D.rerank[t]['n_points']}" for t in M7_TASKS) + "; `spinnet-hop` and `lsh-diag` use the points of the lattice of the case, `lsh-transcoder` has no rotation and uses the generic points, "
      "`twelve-hop` has one circuit per $\\eta$ for all lattices and uses the generic points and the production points of every lattice) in a fresh worker process under the evaluator's audit guard, with every call of `ctx.baseline` counted (METHODS §14). "
      "A *worker process* is a new Python interpreter started only to build one program (or, for `lsh-diag`, one build), so that nothing built earlier in the same interpreter can change the circuit; "
      "the *audit guard* is the evaluator's check, installed in that process, that forbids a program to write files, start other processes or open network connections. "
      "The **multi-angle key** $\\text{key}'$ replaces the one-angle $T$ by its sum over the points: $\\text{key}'=(\\text{CX},\\Sigma_T,\\text{depth},\\text{wires})$, with $\\Sigma_T$ aggregated over the cases as the task's key is "
      "(sum over the cases; maximum over $\\eta$ for `twelve-hop`). CX is the first element and does not depend on the point (checked for every entry). "
      "Entry B *dominates* entry A iff CX, depth and wires of B are not larger, $T$ of B is not larger at any point, and at least one is smaller: only a dominance says that B is cheaper at every angle; "
      "a smaller $\\Sigma_T$ without dominance means that the order depends on the angle. The adopted entries are not changed by the re-ranking (the selection rule was fixed before the loop ran; "
      "`M7_PIN` stays empty); a dominating entry would be a case for the owner (stop condition of `prompts/005`).")
    A("")
    for task in M7_TASKS:
        d = D.rerank[task]
        ent = {e["id"]: e for e in d["entries"]}
        ad = ent.get(d["adopted"])
        described = {d["adopted"], d["best_multi"]} if d["adopted"] and d["best_multi"] != d["adopted"] else {d["adopted"]}     # already named above
        moved = [e for e in d["entries"] if e["id"] not in described and d["ranking_single"].index(e["id"]) != d["ranking_multi"].index(e["id"])]
        txt = (f"- **`{task}`** ({len(d['entries'])} entries, {d['n_points']} points per case): best entry under the key at 0.37: `{d['best_single']}`; best under $\\text{{key}}'$: `{d['best_multi']}`; "
               + (f"adopted by `m7`: `{d['adopted']}`, rank {d['adopted_rank_multi']} under $\\text{{key}}'$ (rank {d['ranking_single'].index(d['adopted']) + 1} under the key at 0.37); entries that dominate it: "
                  + (", ".join(f"`{i}`" for i in d["adopted_dominated_by"]) if d["adopted_dominated_by"] else "none") + ". "
                  if ad else "no entry adopted (the seed is the production circuit). "))
        if ad and d["best_multi"] != d["adopted"]:
            b = ent[d["best_multi"]]
            lo_ = sum(b["T_by_point"][p] < ad["T_by_point"][p] for p in ad["T_by_point"])
            hi_ = sum(b["T_by_point"][p] > ad["T_by_point"][p] for p in ad["T_by_point"])
            eq_ = len(ad["T_by_point"]) - lo_ - hi_
            txt += (f"`{b['id']}` has $\\Sigma_T$ {b['T_sum']} against {ad['T_sum']} for `{ad['id']}` (difference {ad['T_sum'] - b['T_sum']}, {pct((ad['T_sum'] - b['T_sum']) / ad['T_sum'], 4)} of the sum; "
                    f"the scatter of one entry's own $T$ over the points is {pct((ad['T_max'] - ad['T_min']) / ad['T_mean'])}), with CX {b['cx']} against {ad['cx']}, depth {b['depth']} against {ad['depth']}, "
                    f"fewer $T$ at {lo_}, equal at {eq_} and more at {hi_} of {len(ad['T_by_point'])} points: no dominance. ")
        if moved:
            ref = ad if ad else ent[d["best_single"]]
            pic = []
            for e in moved:
                lo_ = sum(e["T_by_point"][p] < ref["T_by_point"][p] for p in ref["T_by_point"])
                hi_ = sum(e["T_by_point"][p] > ref["T_by_point"][p] for p in ref["T_by_point"])
                pic.append(f"`{e['id']}` (rank {d['ranking_single'].index(e['id']) + 1} → {d['ranking_multi'].index(e['id']) + 1}; against `{ref['id']}` lower $T$ at {lo_}, equal at "
                           f"{len(ref['T_by_point']) - lo_ - hi_}, higher at {hi_} of {len(ref['T_by_point'])} points)")
            txt += f"{len(moved)} further entries change rank: " + "; ".join(pic) + "."
        else:
            txt += "No further entry changes rank."
        A(txt)
    A("")
    A(t11.md(cols=[0, 1, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 15]))
    A("")
    A("**The baseline record** (does an archived program call `ctx.baseline()`, i.e. does it fall back to the production circuit, and does it deliver that circuit?). "
      "A build *called* `ctx.baseline()` if the wrapped function was called in the worker; it *returned the baseline circuit* if the delivered circuit equals the production circuit of the case gate for gate "
      "(decided by the parent process by comparing the circuits). `ctx.baseline()` is the production circuit of the case, so a program that returns it is valid and not cheaper. "
      "The seed programs re-emit it by design and are the positive control of the record.")
    A("")
    for task in M7_TASKS:
        d = D.rerank[task]
        seed = [e for e in d["entries"] if e["family"] == "seed"]
        called = [e for e in d["entries"] if e["family"] != "seed" and e["baseline_builds"]]
        same = [e for e in d["entries"] if e["family"] != "seed" and e["baseline_same_builds"]]
        ad = next((e for e in d["entries"] if e["id"] == d["adopted"]), None)
        A(f"- `{task}`: seed {', '.join(f'`{e['id']}`: {e['baseline_builds']} of {e['n_builds']} builds called, {e['baseline_same_builds']} returned the baseline circuit' for e in seed)}; "
          f"the other {len(d['entries']) - len(seed)} entries: {len(called)} with a build that called `ctx.baseline()`"
          + (" (" + ", ".join(f"`{e['id']}` {e['baseline_builds']} of {e['n_builds']}" for e in called) + ")" if called else "")
          + f", {len(same)} with a build that returned the baseline circuit"
          + (" (" + ", ".join(f"`{e['id']}` {e['baseline_same_builds']} of {e['n_builds']}" for e in same) + ")" if same else "")
          + (f"; the adopted entry `{ad['id']}`: {ad['baseline_builds']} of {ad['n_builds']} builds called `ctx.baseline()`." if ad else "."))
    A("")
    A("**Limit of the record.** `baseline_calls` is counted inside the worker process, wrapped around `ctx.baseline`: it is an audit aid, not a security boundary (a program written to hide a call could reach the unwrapped "
      f"function). `same_as_baseline` is computed by the parent and cannot be forged. The {n_archived(D)} programs were written before this record existed and the frozen evaluator that scored them records nothing of the kind "
      "(rule for a future evaluator: METHODS §14). Every entry reproduces, at $\\theta=0.37$, the CX, $T$, depth and wires that the frozen evaluator stored in its archive entry "
      f"({sum(1 for t in M7_TASKS for e in D.rerank[t]['entries'] if e['reproduces_archive'])} of {sum(len(D.rerank[t]['entries']) for t in M7_TASKS)} entries; computed from the rerank files).")
    A("")
    return L


# ---- owner decisions and audit notes ------------------------------------------------------------------------------------
def m8_summary(D):
    """The computed numbers behind the rows of the closing section."""
    S = {}
    S["n_pts"] = sorted({len(d["points"]) for d in D.angles.values()})
    S["n_prod"] = sorted({sum(1 for p in d["points"] if p["origin"] == "production") for d in D.angles.values()})
    _, _, _, mass_default = evaluator_constants()
    pts = [p for d in D.angles.values() for p in d["points"]]
    S["on_line"] = sum(1 for p in pts if abs(p["m"] - mass_default(p["g2"])) <= 1e-12 * abs(p["m"]))
    S["n_point_rows"] = len(pts)
    half = math.pi / 2
    S["min_dist"] = min(abs(p["theta"] / half - round(p["theta"] / half)) for p in pts)
    S["cx_const"] = sum(1 for d in D.angles.values() if d["summary"]["checks"]["cx_constant_over_points"])
    S["cx_const_rerank"] = sum(1 for d in D.rerank.values() if d["summary"]["checks"]["cx_is_the_same_at_every_point"])
    S["n_files"] = len(D.angles)
    ents = [(t, e) for t in M7_TASKS for e in D.rerank[t]["entries"]]
    S["n_entries"] = len(ents)
    S["reproduce"] = sum(1 for _, e in ents if e["reproduces_archive"])
    S["called"] = sum(1 for _, e in ents if e["baseline_builds"])
    S["same"] = sum(1 for _, e in ents if e["baseline_same_builds"])
    S["called_nonseed"] = sum(1 for _, e in ents if e["baseline_builds"] and e["family"] != "seed")
    S["same_nonseed"] = sum(1 for _, e in ents if e["baseline_same_builds"] and e["family"] != "seed")
    S["n_nonseed"] = sum(1 for _, e in ents if e["family"] != "seed")
    S["seeds_all_baseline"] = sum(1 for _, e in ents if e["family"] == "seed" and e["baseline_builds"] == e["baseline_same_builds"] == e["n_builds"])
    S["n_seed"] = sum(1 for _, e in ents if e["family"] == "seed")
    S["fallbacks"] = sum(d["sources"]["n_fallbacks"] for d in D.angles.values())
    S["adopted_best_multi"] = sum(1 for t in M7_TASKS if D.rerank[t]["adopted"] and D.rerank[t]["adopted_is_best_multi"])
    S["n_adopted"] = sum(1 for t in M7_TASKS if D.rerank[t]["adopted"])
    S["dominated"] = {t: D.rerank[t]["adopted_dominated_by"] for t in M7_TASKS if D.rerank[t]["adopted_dominated_by"]}
    pins = {}
    for (v, e, Lx), c in D.counts.items():
        if v == "m7":
            pins.update(c["provenance"]["parameters"].get("m7_pins") or {})
    S["pins"] = pins
    sp = D.rerank["spinnet-hop"]
    S["sp"] = sp
    S["sp_adopted"] = next((e for e in sp["entries"] if e["id"] == sp["adopted"]), None)
    S["sp_best"] = next(e for e in sp["entries"] if e["id"] == sp["best_multi"])
    S["runs"] = {t: (D.compress[t]["loop"]["proposer_runs"] if D.compress[t]["loop"] else None) for t in M7_TASKS}
    S["n_verify"] = len(D.verify)
    S["protocol"] = protocol_sentence(D)
    return S


def decisions_lines(D):
    S = m8_summary(D)
    sp, ad, bm = S["sp"], S["sp_adopted"], S["sp_best"]
    runs = S["runs"]
    q = []
    q.append(("Q4", "M7 cost key: CX first, $T(10^{-6})$ alongside",
              "Default kept: key (CX, $T(10^{-6})$, depth, wires), CX first (`prompts/003`). From 2026-11-19 $T$ is also reported at several angles (Q10) and the archive is re-ranked under $\\text{key}'$",
              "T8, T9, T11"))
    q.append(("Q5", "Shot grid extended by $3\\cdot10^4$ and $10^5$ shots per circuit",
              f"Default kept: the grid is {', '.join(str(n) for n in D.shots)} shots per circuit", "T7, T7a"))
    n_arch = {t: sum(1 for e in D.compress[t]["entries"] if e["family"] != "seed") for t in M7_TASKS}
    tot_runs, tot_arch = sum(r or 0 for r in runs.values()), sum(n_arch.values())
    q.append(("Q6", "Compression loop: at most 52 proposer runs, LSH tasks kept",
              f"Default kept: {tot_runs} runs recorded in `loop.json` (" + "/".join(str(runs[t]) for t in M7_TASKS) + " for " + ", ".join(f"`{t}`" for t in M7_TASKS) + "). "
              f"{tot_arch + len(M7_TASKS)} of them left an archived program ({tot_arch}, counted from the archive digests) or an ideation file (one per task, {len(M7_TASKS)}); "
              + "runs recorded minus archived non-seed programs minus one ideation run, per task: " + ", ".join(f"`{t}` {'n/a' if runs[t] is None else runs[t] - n_arch[t] - 1}" for t in M7_TASKS) + ". "
              + ("The one residual run is the `spinnet-hop` round-5 slot of family F2, counted but not run (cited from `notes/STATUS.md`, not computed)"
                 if tot_runs - tot_arch - len(M7_TASKS) == 1 else f"{tot_runs - tot_arch - len(M7_TASKS)} residual runs (see `notes/STATUS.md`)"), "T8"))
    q.append(("Q7", "Where the report is written", "Default kept: `results/report/five_encodings_report.md`", "this file"))
    n_m7v = sum(1 for k in D.verify if k[0] == "m7")
    n_gcv = len(D.verify) - n_m7v
    q.append(("Q8", "Regenerate the 21 verification files on pattern-complete covers and re-render the report",
              f"Default kept (plan 004, step 7.0c): the 21 files of that plan ({n_gcv} general and compressed files and {len(D.r05)} `twelve_r05_F2_005` files) were regenerated; "
              f"this report reads {len(D.verify)} verification files ({n_gcv} and {n_m7v} of variant `m7`), all on the pattern-complete cover (checked by the renderer, which stops otherwise)",
              "sections 3 and 4"))
    q.append(("Q9", "Confinement of the proposer", "Default kept: the coordinator's confinement check after every proposer run, logged in `notes/STATUS.md`", "`notes/STATUS.md` (ledger and log), T8"))
    q.append(("Q10", "Count $T$ at several rotation angles",
              "Decided by the owner on 2026-11-19: count at several rotation angles. "
              f"{S['n_pts'][0]} angle points per lattice ({S['n_prod'][0]} production angles); every step and term is reported with the minimum, mean and maximum of $T$ over the points; the archive is re-scored under $\\text{{key}}'$ (sum of $T$ over the points). "
              + ("Adopted entries unchanged, `M7_PIN` empty" if not S["pins"] else f"Pins set: {S['pins']}")
              + f"; the adopted entry is the best under $\\text{{key}}'$ in {S['adopted_best_multi']} of {S['n_adopted']} tasks and is dominated in "
              + (f"{len(S['dominated'])} (" + ", ".join(sorted(S['dominated'])) + ")" if S["dominated"] else "none") + " (`prompts/005` §3.2)", "T9, T11"))
    if ad is None:
        q11 = "No adopted `spinnet-hop` entry. "
    elif bm["id"] == ad["id"]:
        q11 = f"The best entry under $\\text{{key}}'$ is the adopted one, `{ad['id']}` ($\\Sigma_T$ {ad['T_sum']}). "
    else:
        q11 = (f"Best under $\\text{{key}}'$: `{bm['id']}` ($\\Sigma_T$ {bm['T_sum']}); adopted: `{ad['id']}` ($\\Sigma_T$ {ad['T_sum']}); adopted entry dominated by: "
               + (", ".join(sp["adopted_dominated_by"]) or "none") + ". ")
    q.append(("Q11", "Planner item (`prompts/005` §10): the best `spinnet-hop` entry under $\\text{key}'$ against the adopted entry",
              q11 + "Default: keep the adopted entry and report the other in T11; the alternative is a pin with `M7_PIN` (re-runs step 7.6 and the `m7` tests)", "T11"))
    q.append(("Q12", "Planner item (`prompts/005` §10): angle points off the line $m=\\tfrac3{16}g^2$",
              "Default: none added (the study has no off-line point); the excess of the `lsh-diag` $T$ at generic couplings, " + LSH_DIAG_GENERIC_EXCESS + " (testers 057 and 060), stays a quoted number, not recomputed", "T8, note N1"))
    n = []
    n.append(("N1", "The `lsh-diag` $T$ holds on the line $m=\\tfrac3{16}g^2$",
              f"Every angle point is on the line ({S['on_line']} of {S['n_point_rows']} points of the angles files checked against `skqd.exact.mass_default`); " + LSH_DIAG_GENERIC_EXCESS + " more $T$ at generic couplings is quoted from testers 057 and 060, not recomputed",
              "T8, T9"))
    n.append(("N2", "Angle-tuned $T$ and build-history dependence",
              f"Angle part: answered by Q10 ($T$ at {S['n_pts'][0]} angle points, T9 and T11). Build-history part: not removed. The committed numbers are those of one fresh interpreter per point, a convention "
              f"(METHODS §9; protocol per variant: {S['protocol']}; `lsh-diag` archive entries: one fresh worker per build). Quoted, not recomputed: other build orders change the `lsh-diag` $T$ "
              f"at {QUOTED_HISTORY}", "T8, T9, T11"))
    n.append(("N3", "The adopted `spinnet-hop` program contains `return ctx.baseline()` in an exception handler",
              (f"T11: the adopted entry `{ad['id']}` called `ctx.baseline()` in {ad['baseline_builds']} of {ad['n_builds']} builds and returned the baseline circuit in {ad['baseline_same_builds']}" if ad else "no adopted entry"), "T11"))
    n.append(("N4", "Skeleton reorder at special angles",
              f"METHODS §14 wording (identical at generic $\\theta$; at multiples of $\\pi/2$ commuting two-qubit gates may be reordered). The smallest distance of any angle point from a multiple of $\\pi/2$ is {S['min_dist']:.3f}$\\cdot\\pi/2$ (rule: more than 0.01$\\cdot\\pi/2$); "
              f"CX identical at every point in {S['cx_const']} of {S['n_files']} angles files and {S['cx_const_rerank']} of {len(D.rerank)} rerank files", "T9, T11"))
    n.append(("N5", "Silent fallback to the production circuit at evaluator level",
              f"Owner decision of 2026-11-19: say which circuits are uncompressed. T10 (steps: {S['fallbacks']} fallbacks to `ctx.baseline()` in the circuits of the steps) and T11 (archive entries: {S['called_nonseed']} of {S['n_nonseed']} non-seed entries have a build that called it, "
              f"{S['same_nonseed']} delivered it; the {S['seeds_all_baseline']} of {S['n_seed']} seeds are the positive control); rule for a future evaluator in METHODS §14", "T10, T11"))
    n.append(("N6", "Provenance flag on archive entries",
              f"Every archive entry reproduces its archived cases at $\\theta=0.37$ in a clean tree ({S['reproduce']} of {S['n_entries']}); rule for a future loop (a dirty flag scoped to `src` and `vendor`) in METHODS §14", "T11"))
    n.append(("N7", "LSH-transcoder corner don't-care map", "No change: the two corner inputs occur in no code word of any sector (audit 006, A3)", "T8"))
    n.append(("N8", "`m7` caches and missing-entry behaviour",
              f"No code change: no pin is set ({'none' if not S['pins'] else S['pins']}, from the `m7` counts files) and every task has an adopted entry ({S['n_adopted']} of {len(M7_TASKS)}); the limitation is stated", "T8"))
    n.append(("N9", "Unit test asserting a file mode that git cannot store",
              f"Fixed by the planner (`prompts/005` §3.4): the test now asserts the sha256 of all {S['n_entries']} archived programs; `python -m fenc.compress.archive --task T --lock` restores the read-only modes after a clone", "T11 (archive integrity)"))
    n.append(("N10", "Process deviations", "Recorded in `notes/STATUS.md` (ledger and log); none changes a number or a validity verdict; the families run per round are listed in T8", "T8"))
    L = []
    A = L.append
    A("Owner questions Q4–Q10 (`prompts/003`, `prompts/004`, `prompts/005`) and the notes N1–N10 of the audit of milestone 7 (`reports/audits/006-m7-milestone-audit.md`), with what was decided or done "
      "and where it shows. Q11 and Q12 are the two items that the planner added in `prompts/005` §10. Numbers in the decision column are computed from the result files.")
    A("")
    A("| # | Question or note | Decision or resolution | Where |")
    A("|---|---|---|---|")
    for r in q + n:
        A("| " + " | ".join(c.replace("|", "/") for c in r) + " |")
    A("")
    return L


def problems_m8(D):
    S = m8_summary(D)
    return [f"- **$T$ at several angles: limits.** All {S['n_point_rows'] // S['n_files']} angle points of a lattice lie on the package line $m=\\tfrac3{{16}}g^2$ (the study has no off-line point; the generic-coupling excess of the `lsh-diag` $T$ is quoted, not recomputed). "
            "The 2x4 production angles come from a seeded ARPACK run and are reproducible bit for bit only at one BLAS thread (METHODS §11). The record of calls of `ctx.baseline()` is an audit aid, not a security boundary, "
            f"and the {n_archived(D)} programs were written before it existed (T11)."]


# --------------------------------------------------------------------------------------------------------------------
# driver
# --------------------------------------------------------------------------------------------------------------------
def render(results_dir, out_dir, with_m7: bool = False) -> list[str]:
    D = load(pathlib.Path(results_dir), with_m7)
    md, csvs, figs = build(D)
    out = pathlib.Path(out_dir)
    (out / "tables").mkdir(parents=True, exist_ok=True)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    written = []
    (out / REPORT_NAME).write_text(md, encoding="utf-8", newline="\n")
    written.append(REPORT_NAME)
    for name, txt in sorted(csvs.items()):
        (out / "tables" / f"{name}.csv").write_text(txt, encoding="utf-8", newline="\n")
        written.append(f"tables/{name}.csv")
    for name, b in sorted(figs.items()):
        (out / "figures" / f"{name}.pdf").write_bytes(b)
        written.append(f"figures/{name}.pdf")
    return written


def tree(path: pathlib.Path):
    return {str(p.relative_to(path)): p.read_bytes() for p in sorted(path.rglob("*")) if p.is_file()}


def check(results_dir, out_dir, with_m7: bool = False) -> int:
    out_dir = pathlib.Path(out_dir)
    if not out_dir.is_dir():
        print(f"CHECK FAIL: {out_dir} does not exist")
        return 1
    with tempfile.TemporaryDirectory(prefix="m6_check_") as tmp:
        render(results_dir, tmp, with_m7)
        a, b = tree(pathlib.Path(tmp)), tree(out_dir)
    diff = [f"only in the fresh render: {k}" for k in sorted(set(a) - set(b))] + [f"only in {out_dir}: {k}" for k in sorted(set(b) - set(a))]
    diff += [f"differs: {k}" for k in sorted(set(a) & set(b)) if a[k] != b[k]]
    if diff:
        print("CHECK FAIL\n  " + "\n  ".join(diff))
        return 1
    print(f"CHECK PASS: {len(a)} files identical to a fresh render of {results_dir}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=None, help="output folder (default results/report with --check)")
    ap.add_argument("--results", default=str(STUDY / "results"), help="folder with models/ decoder/ counts/ verify/ skqd/")
    ap.add_argument("--check", action="store_true", help="re-render into a temporary folder and compare byte for byte with --out")
    ap.add_argument("--with-m7", action="store_true", help="add variant m7 (T3, T4, T6, stacked-CX figure) and the compression-loop section T8; "
                    "without the flag the m7 and compress result files are ignored")
    o = ap.parse_args(argv)
    try:
        if o.check:
            return check(o.results, o.out or STUDY / "results" / "report", o.with_m7)
        if not o.out:
            ap.error("--out DIR is required")
        files = render(o.results, o.out, o.with_m7)
    except ReportError as e:
        print(f"REPORT ERROR: {e}", file=sys.stderr)
        return 2
    print(f"rendered {len(files)} files into {o.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
