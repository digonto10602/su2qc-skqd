"""Workstream HC, step HC1: the self-test of the evaluator (plan section 6, row HC1; done-checks (i)-(iii)).

Subcommands (each writes one part file under results/hc/selftest/; `merge` combines them into results/hc/selftest.json):

  counts --encoding E [--lattices 3 4]
      done-check (i), counts: the round-0 seed programs (compress_h/programs/<task>/seed/) assembled through
      hc_evaluate.run_assembly reproduce every number of results/h/circuits/gate_counts.json for the encoding:
      per-term n_2q, the layers HPD / HD / PKG (raw, finished, by kind), the tied ansatz circuits B=0 / B=1 x HPD / HD
      x L = 1..LMAX (start n_2q, raw and finished n_2q, finished gate count, skeleton sha256) and the start circuits
      ('vac', 'sym[...]'; the 'ref' start is not an HC case and is listed as skipped).  The finishing pass is the
      dupflux seed pass 001-pp2-finish; the spin-network family has none (H3 finish = identity, checked: the raw gate
      count must equal n_gates_finished).  Expected numbers are read from gate_counts.json, never typed here.
  seed --task T --mode trial|full [--only ALIAS ...] [--lattices Lx ...] [--zero-policy P] [--tag NAME]
      done-check (i), X1-X5: evaluate the task's seed segment program and (dupflux) its pass with the segment seed
      as parent chain; record wall times (done-check (iii)).
  faults [--zero-policy P] [--only F1 ...]
      done-check (ii): generate the planted-fault programs (results/hc/selftest/faults/) and evaluate each in full mode
      with fail_fast; each must be rejected with its expected reason.
  p0check
      -ln P0 of hc_evaluate.minus_ln_p0 against h_noisy.make_engine("base", ...) + engine_P0 on two circuits.
  merge
      results/hc/selftest.json from the part files, with the overall status; results/hc/BLOCKED.json when a
      done-check fails (plan section 6 escalation).

Run on one core with one BLAS thread inside a systemd scope (desktop rule), e.g.
  OMP_NUM_THREADS=1 taskset -c 9 python scripts/hc_selftest.py seed --task dupflux-bulk --mode trial
"""
from __future__ import annotations

import argparse
import copy
import itertools
import json
import os
import pathlib
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(STUDY, "src"))

import hc_common as C                                             # noqa: E402
import hc_evaluate as E                                           # noqa: E402
import hc_units as U                                              # noqa: E402

OUT = pathlib.Path(C.RESULTS) / "selftest"
FAULT_DIR = OUT / "faults"
GATE_COUNTS = pathlib.Path(STUDY) / "results" / "h" / "circuits" / "gate_counts.json"
PROGRAMS = pathlib.Path(C.COMPRESS) / "programs"
TRIAL_LIMIT_S = 120.0          # Amendment A1.4 (iii-b): all-segment seed, trial mode, 3 workers
SMALL_LIMIT_S = 60.0           # Amendment A1.4 (iii-b): one-term / one-pair program, trial mode, one core
CACHE_FRACTION = 0.05          # Amendment A1.4 (iii-c)
FULL_LIMIT_S = 1800.0          # plan HC1 done-check (iii) and the 30-minute rule
FAULT_PHASE = 0.5              # phase of the planted wrong-column gadgets (any value far from 0 mod 2 pi)


def seed_program(task, which="segment") -> pathlib.Path:
    d = PROGRAMS / task / "seed"
    name = {"segment": "000-h3-terms.py" if task.endswith("bulk") else "000-h3-start.py",
            "pass": "001-pp2-finish.py"}[which]
    return d / name


def _part(name) -> pathlib.Path:
    OUT.mkdir(parents=True, exist_ok=True)
    return OUT / f"{name}.json"


# ================================================================================================ counts (i)
def _shared_angles(Lx, seed):
    """One angle per label (L1 / L2 x diag / hop / plaq) and one start angle, shared by every piece of a lattice so
    that the term builds hit the context cache.  Counts and skeletons are angle independent at generic angles (H3)."""
    rng = np.random.default_rng(seed)
    d = {f"L{o}:{k}": float(rng.uniform(-np.pi, np.pi)) for o in (1, 2) for k in U.KINDS}
    d["a"] = float(rng.uniform(-np.pi, np.pi))
    return d


def cmd_counts(enc, lattices):
    import h_circuits as HC
    import h_ansatz as HA
    t0 = time.time()
    gc = json.loads(GATE_COUNTS.read_text())
    bulk, start = f"{enc}-bulk", f"{enc}-start"
    el_bulk = E.chain_element(seed_program(bulk))
    el_start = E.chain_element(seed_program(start))
    passes = [E.chain_element(seed_program(bulk, "pass"))] if enc == "dupflux" else []
    out = {"encoding": enc, "gate_counts": C.rel(GATE_COUNTS), "gate_counts_sha256": C.sha256_file(GATE_COUNTS),
           "seed_programs": {"bulk": el_bulk, "start": el_start, "passes": passes}, "cells": {}}
    all_ok = True
    for Lx in lattices:
        cell = gc["per_cell"][f"{enc} 2x{Lx}"]
        lmax = max(int(k.split("L=")[1]) for k in cell["ansatz_circuits"])
        ang = _shared_angles(Lx, U.ANGLE_SEED_BASE + 9_000_000 + 100000 * Lx)

        def piece(task, seg, start=None, signs=()):
            key = f"2x{Lx}:{seg}" if start is None else f"2x{Lx}:{start}:{seg}"
            U.get_case(task, key)
            return {"task": task, "case": key, "angles": ang, "signs": list(signs),
                    "chain": [el_bulk if task == bulk else el_start]}

        jobs, tags = [], []

        def job(tag, pieces, fin):
            jobs.append({"type": "assemble", "tag": tag, "pieces": pieces, "passes": passes if fin else []})
            tags.append((tag, fin))

        names = U.term_names(Lx)
        for nm in names:
            job(f"term {nm}", [piece(bulk, nm)], False)
        sec0 = U.sector(Lx, 0)
        for order in HA.ORDERS:
            seq = list(sec0.layer(order))
            if order in U.VARIANTS:
                pcs = [piece(bulk, U.expand_alias(f"layer:{order}", Lx, "operator")[0])]
            else:
                pcs = [piece(bulk, nm) for nm in seq]
            for fin in (False, True):
                job(f"layer {order}", pcs, fin)
        n_pairs = sum(1 for o in U.sector(Lx, 2).b1_pairs() if len(o) == 2)
        starts = {"B0": [()], "B1": [tuple(p) for p in itertools.product((1, -1), repeat=n_pairs)]}
        for st, sps in starts.items():
            for sp in sps:
                job(f"start {st} {list(sp)}", [piece(start, "start", st, sp)], False)
        for st in ("B0", "B1"):
            sp = (1,) * n_pairs if st == "B1" else ()
            for order in U.VARIANTS:
                lay = U.expand_alias(f"layer:{order}", Lx, "operator")[0]
                first = piece(start, "start+" + lay, st, sp)
                for L in range(1, lmax + 1):
                    pcs = [first] + [piece(bulk, lay)] * (L - 1)
                    for fin in (False, True):
                        job(f"ansatz {st} {order} L={L}", pcs, fin)
        t1 = time.time()
        irs, stats = E.run_assembly(jobs)
        build_s = time.time() - t1
        got = {(tag, fin): ir for (tag, fin), ir in zip(tags, irs)}
        cmp = []

        def check(what, exp, val):
            ok = exp == val
            cmp.append({"item": what, "expected": exp, "got": val, "match": ok})
            return ok

        per_term = {nm: HC.n2q(got[(f"term {nm}", False)]) for nm in names}
        for nm in names:
            check(f"per_term_n_2q.{nm}", cell["per_term_n_2q"][nm], per_term[nm])
        for order in HA.ORDERS:
            L_ = cell["layers"][order]
            raw, fin = got[(f"layer {order}", False)], got[(f"layer {order}", True)]
            check(f"layers.{order}.terms", L_["terms"], list(sec0.layer(order)))
            check(f"layers.{order}.n_2q_raw", L_["n_2q_raw"], HC.n2q(raw))
            check(f"layers.{order}.n_2q_finished", L_["n_2q_finished"], HC.n2q(fin))
            bk = {k: sum(per_term[nm] for nm in sec0.layer(order) if U.kind_of(nm) == k) for k in U.KINDS}
            check(f"layers.{order}.by_kind_raw", L_["by_kind_raw"], {k: bk[k] for k in L_["by_kind_raw"]})
        exp_starts = {lab: n for lab, n in cell["start_circuits_n_2q"]}
        skipped = []
        for lab, n in sorted(exp_starts.items()):
            if lab == "vac":
                check("start_circuits_n_2q.vac", n, HC.n2q(got[("start B0 []", False)]))
            elif lab.startswith("sym"):
                sp = json.loads(lab[3:])
                check(f"start_circuits_n_2q.{lab}", n, HC.n2q(got[(f"start B1 {list(sp)}", False)]))
            else:
                skipped.append({"start": lab, "why": "not an HC case (plan section 1: HC starts are vac and the "
                                                     "fixed-symmetry B1 starts)"})
        for key, A in cell["ansatz_circuits"].items():
            b, order, _, Lp = key.split(" ")
            st = "B0" if b == "B=0" else "B1"
            L = int(Lp.split("=")[1])
            raw = got[(f"ansatz {st} {order} L={L}", False)]
            fin = got[(f"ansatz {st} {order} L={L}", True)]
            stt = got[(f"start {st} {[1] * n_pairs if st == 'B1' else []}", False)]
            check(f"ansatz_circuits.{key}.start_n_2q", A["start_n_2q"], HC.n2q(stt))
            check(f"ansatz_circuits.{key}.n_2q_raw", A["n_2q_raw"], HC.n2q(raw))
            check(f"ansatz_circuits.{key}.n_2q_finished", A["n_2q_finished"], HC.n2q(fin))
            check(f"ansatz_circuits.{key}.n_gates_finished", A["n_gates_finished"], len(fin))
            check(f"ansatz_circuits.{key}.skeleton_sha256", A["skeleton_sha256"], HC.skeleton_sha256(fin))
        n_bad = sum(1 for c in cmp if not c["match"])
        all_ok &= n_bad == 0
        out["cells"][f"2x{Lx}"] = {"n_compared": len(cmp), "n_mismatch": n_bad,
                                   "mismatches": [c for c in cmp if not c["match"]], "comparisons": cmp,
                                   "skipped": skipped, "n_assembly_jobs": len(jobs), "assembly_wall_s": build_s,
                                   "worker": stats, "angles": ang}
    out.update(status="PASS" if all_ok else "FAIL", wall_s=time.time() - t0, provenance=C.provenance())
    p = _part(f"counts_{enc}")
    C.dump(out, p)
    print(f"counts {enc}: {out['status']}  " + "  ".join(f"{k}: {v['n_compared'] - v['n_mismatch']}/{v['n_compared']}"
                                                           for k, v in out["cells"].items()) + f"  -> {C.rel(p)}")
    return 0 if all_ok else 1


# ================================================================================================ seed (i), (iii)
def _summ(r):
    return {"valid": r["valid"], "reason": r["reason"], "message": r["message"][:600], "wall_s": r["wall_s"],
            "core_s": r.get("core_s"), "build_wall_s": r.get("build_wall_s"), "x1_wall_s": r.get("x1_wall_s"),
            "n_cases": r.get("n_cases"), "n_build_jobs": r.get("n_build_jobs"), "zero_policy": r.get("zero_policy"),
            "jobs": r.get("jobs"), "cores": r.get("cores"), "x1_units": r.get("x1_units", []),
            "x1_pending": r.get("x1_pending", []),
            "cases": [{"key": c["key"], "valid": c.get("valid"), "reason": c["reason"], "message": c["message"][:300],
                       "cost_key": c.get("cost_key"), "x1_status": c.get("x1_status"),
                       "X1_max_error": c["checks"].get("X1", {}).get("max_error"),
                       "X1_sets": [{"set": x["set"], "signs": x["signs"], "max_error": x.get("max_error"),
                                    "global_phases": x.get("global_phases"), "n_columns": x.get("n_columns"),
                                    "n_jobs": x.get("n_jobs"), "core_s": x.get("core_s"),
                                    "max_error_phase_per_job": x.get("max_error_phase_per_job"),
                                    "cached": x.get("cached"), "x1_key": x.get("x1_key")}
                                   for x in c["checks"].get("X1", {}).get("per_set", [])],
                       "X5": c["checks"].get("X5", {}).get("max_outside_weight"),
                       "affine_max_residual": c["checks"].get("affine", {}).get("max_residual"),
                       "affine_quads": len(c["checks"].get("affine", {}).get("quads", [])),
                       "affine_in_start_angle": c["checks"].get("affine_in_start_angle", {}).get("pass"),
                       "skeleton": c["checks"].get("skeleton"),
                       "coverage": c.get("coverage"),
                       "wall_s": c["wall_s"]} for c in r["cases"]]}


def _cores(a):
    return [int(x) for x in a] if a else None


def cmd_seed(task, mode, only, lattices, zero_policy, tag, which=("segment", "pass"), jobs=1, cores=None,
             use_cache=True):
    t0 = time.time()
    seg = seed_program(task)
    out = {"task": task, "mode": mode, "only_segments": only, "only_lattices": lattices,
           "zero_policy": zero_policy or E.ZERO_POLICY, "jobs": jobs, "cores": cores, "use_cache": use_cache,
           "programs": {}}
    ok = True
    log = lambda m: print(m, flush=True)                                          # noqa: E731
    if "segment" in which:
        r = E.evaluate_program(seg, task, mode, only_segments=only, only_lattices=lattices, zero_policy=zero_policy,
                               jobs=jobs, cores=cores, use_cache=use_cache, log=log)
        out["programs"]["segment"] = {"program": C.rel(seg), "sha256": r["program_sha256"], **_summ(r)}
        ok = r["valid"]
        print(f"  segment: valid {r['valid']} reason {r['reason']} {r['message'][:200]}  ({r['wall_s']:.1f} s, "
              f"{r.get('core_s', 0):.0f} core-s)", flush=True)
    ps = seed_program(task, "pass")
    if ps.exists() and "pass" in which:
        el = E.chain_element(seg)
        head = E.scan_source(ps.read_text())
        chains = {c.key: [el] for c in U.cases_for(task, mode, head["segments"])}
        r2 = E.evaluate_program(ps, task, mode, chains=chains, only_segments=only, only_lattices=lattices,
                                zero_policy=zero_policy, jobs=jobs, cores=cores, use_cache=use_cache, log=log)
        out["programs"]["pass"] = {"program": C.rel(ps), "sha256": r2["program_sha256"], "parent_chain": [C.rel(seg)],
                                   **_summ(r2)}
        ok &= r2["valid"]
        print(f"  pass: valid {r2['valid']} reason {r2['reason']} {r2['message'][:200]}  ({r2['wall_s']:.1f} s, "
              f"{r2.get('core_s', 0):.0f} core-s)", flush=True)
    wall = time.time() - t0
    jw = [u.get("max_job_wall_s") or 0.0 for v in out["programs"].values() for u in v["x1_units"]]
    out.update(valid=ok, wall_s=wall, max_job_wall_s=max(jw, default=0.0), job_limit_s=E.JOB_LIMIT_S,
               partial=bool(only or lattices), provenance=C.provenance(mode=mode))
    name = f"seed_{task}_{mode}" + (f"_{tag}" if tag else "")
    p = _part(name)
    C.dump(out, p)
    print(f"seed {task} {mode}: valid {ok}  wall {wall:.1f} s  largest job {out['max_job_wall_s']:.0f} s  -> "
          f"{C.rel(p)}", flush=True)
    return 0 if ok else 1


# ================================================================================================ faults (ii)
def _isolating_set(target, others, nq):
    """Greedy smallest qubit set S on which `target` differs from every code in `others` (codes as ints)."""
    others = np.asarray(sorted(set(int(o) for o in others) - {int(target)}), dtype=np.int64)
    S, rest = [], others
    while len(rest):
        best = None
        for q in range(nq):
            if q in S:
                continue
            tb = (int(target) >> q) & 1
            left = rest[((rest >> q) & 1) == tb]
            if best is None or len(left) < len(best[1]):
                best = (q, left)
        if len(best[1]) == len(rest):
            raise RuntimeError("target cannot be isolated")
        S.append(best[0])
        rest = best[1]
    return sorted(S)


def _parity_phase(qs, ang):
    """exp(i ang (-1)^{parity of qs}) = rz(-2 ang) on the parity, computed onto the last qubit and uncomputed."""
    t = qs[-1]
    g = [("cx", [int(q), int(t)], None) for q in qs[:-1]]
    return g + [("rz", [int(t)], float(-2.0 * ang))] + g[::-1]


def _diagonal_gadget(qs, table):
    """Gates of diag(exp(i g(x))) on the qubits qs (x = bits of qs, qs[0] = bit 0), up to a global phase, with
    g given as {pattern int: angle} (patterns absent -> 0): Walsh expansion g(x) = sum_T c_T (-1)^{x.T}."""
    k = len(qs)
    gv = np.zeros(2 ** k)
    for pat, v in table.items():
        gv[int(pat)] = float(v)
    gates = []
    for T in range(1, 2 ** k):
        c = sum(gv[x] * (-1) ** bin(x & T).count("1") for x in range(2 ** k)) / 2 ** k
        if abs(c) > 1e-15:
            gates += _parity_phase([qs[i] for i in range(k) if (T >> i) & 1], c)
    return gates


def _pattern_gadget(S, code, phase):
    """exp(i phase) on the strings that equal `code` on the qubits S, identity elsewhere."""
    pat = sum(((int(code) >> q) & 1) << i for i, q in enumerate(S))
    return _diagonal_gadget(S, {pat: phase})


def _codes(enc, Lx):
    from hc_context import builder
    b = builder(enc, Lx)
    codes = np.asarray(b.codes, np.int64)
    return b, codes[U.sector(Lx, 0).idx], codes[U.sector(Lx, 2).idx]


def _gadget_phases(gates, codes):
    """Phase of each codeword under a gadget of cx ladders and rz (tracks the bit values)."""
    ph = np.zeros(len(codes))
    cur = np.array(codes, dtype=np.int64)
    for nm, qs, p in gates:
        if nm == "cx":
            c, t = qs
            cur = cur ^ (((cur >> c) & 1) << t)
        elif nm == "rz":
            bit = (cur >> qs[0]) & 1
            ph += np.where(bit == 1, p / 2, -p / 2)
        else:
            raise ValueError(nm)
    if not np.array_equal(cur, codes):
        raise RuntimeError("gadget does not restore the bits")
    return ph


def _program_source(fid, summary, why, family, kind, segments, body, extra=""):
    return (f'"""Planted fault {fid} of the HC1 self-test (generated by scripts/hc_selftest.py; never archived).\n\n'
            f"SUMMARY: {summary}\nWHY: {why}\n\"\"\"\n"
            f"FAMILY = {family!r}\nPARENT = None\nKIND = {kind!r}\nSEGMENTS = {segments!r}\nRULES = []\n{extra}\n\n"
            f"{body}\n")


def make_faults() -> list:
    """[(id, task, expected reason, program path, generator facts)]."""
    FAULT_DIR.mkdir(parents=True, exist_ok=True)
    faults = []
    # --- F1: one wrong basis-state column (B0 codeword isolated from every valid codeword of both sectors), 2x3
    b, c0, c1 = _codes("dupflux", 3)
    allc = np.concatenate([c0, c1])
    tgt, S = min(((int(c), _isolating_set(int(c), allc, b.n_wires)) for c in c0[:200]), key=lambda t: len(t[1]))
    g1 = _pattern_gadget(S, tgt, FAULT_PHASE)
    ph = _gadget_phases(g1, allc)
    n_wrong = int(np.sum(np.abs(np.angle(np.exp(1j * (ph - ph[allc != tgt][0])))) > 1e-9))
    if n_wrong != 1:
        raise RuntimeError(f"F1 gadget changes {n_wrong} codewords relative to the rest, not 1")
    facts1 = {"target_code": tgt, "isolating_qubits": S, "n_codewords_with_other_phase": n_wrong,
              "n_gadget_gates": len(g1)}
    body = ("def build(ctx):\n    ir = []\n    for f in ctx.factors:\n        ir += ctx.term_ir(f['name'], f['theta'])\n"
            "    if ctx.Lx == 3:\n        ir += [(n, list(q), p) for n, q, p in GADGET]\n    return ir")
    faults.append(("F1_wrong_column", "dupflux-bulk", "inexact",
                   _program_source("F1", "H3 term circuit followed by a phase 0.5 on one B0 codeword.",
                                   "planted fault: exactly one basis-state column is wrong.", "fault", "segment",
                                   ["term:hop1"], body, f"GADGET = {g1!r}"), facts1))
    # --- F2: wrong in one sector only: a phase on the B1 codewords sharing a pattern no B0 codeword has
    tgt2 = int(c1[0])
    S2 = _isolating_set(tgt2, c0, b.n_wires)
    g2 = _pattern_gadget(S2, tgt2, FAULT_PHASE)
    ph2 = _gadget_phases(g2, allc)
    n0 = int(np.sum(np.abs(np.angle(np.exp(1j * (ph2[:len(c0)] - ph2[0])))) > 1e-9))
    n1 = int(np.sum(np.abs(np.angle(np.exp(1j * (ph2[len(c0):] - ph2[0])))) > 1e-9))
    if n0 != 0 or n1 == 0:
        raise RuntimeError(f"F2 gadget changes {n0} B0 and {n1} B1 codewords")
    facts2 = {"pattern_from_B1_code": tgt2, "qubits": S2, "n_B0_codewords_changed": n0, "n_B1_codewords_changed": n1,
              "n_gadget_gates": len(g2)}
    faults.append(("F2_one_sector", "dupflux-bulk", "inexact",
                   _program_source("F2", "H3 term circuit followed by a phase 0.5 on a pattern only B1 codewords have.",
                                   "planted fault: right on B0, wrong on some B1 columns.", "fault", "segment",
                                   ["term:hop1"], body, f"GADGET = {g2!r}"), facts2))
    # --- F3: a phase differing between the sectors: prod_x exp(i pi/4 n_x) = exp(i pi/4 N), N fixed per sector
    from skqd.codec import Codec
    sec0 = U.sector(3, 0)
    cod = Codec(sec0.basis)
    g3, tab_all = [], []
    for s in range(len(cod.widths)):
        off, w = int(cod.offsets[s]), int(cod.widths[s])
        qs = list(range(off, off + w))
        tab = {}
        for c in allc:
            bits = tuple((int(c) >> q) & 1 for q in qs)
            _, n, _ = cod.decode_vertex(s, bits)
            pat = sum(bt << i for i, bt in enumerate(bits))
            if tab.get(pat, n) != n:
                raise RuntimeError("n_x is not a function of the block")
            tab[pat] = n
        tab_all.append(len(tab))
        g3 += _diagonal_gadget(qs, {p: np.pi / 4 * n for p, n in tab.items()})
    ph3 = _gadget_phases(g3, allc)
    d0 = np.angle(np.exp(1j * (ph3[:len(c0)] - ph3[0])))
    d1 = np.angle(np.exp(1j * (ph3[len(c0):] - ph3[len(c0)])))
    rel01 = float(np.angle(np.exp(1j * (ph3[len(c0)] - ph3[0]))))
    facts3 = {"phase_spread_in_B0": float(np.abs(d0).max()), "phase_spread_in_B1": float(np.abs(d1).max()),
              "relative_phase_B1_vs_B0": rel01, "n_gadget_gates": len(g3), "block_patterns": tab_all}
    if facts3["phase_spread_in_B0"] > 1e-12 or facts3["phase_spread_in_B1"] > 1e-12 or abs(rel01) < 0.1:
        raise RuntimeError(f"F3 gadget is not a pure sector phase: {facts3}")
    faults.append(("F3_sector_phase", "dupflux-bulk", "inexact",
                   _program_source("F3", "H3 term circuit followed by prod_x exp(i pi/4 n_x) (a phase per sector).",
                                   "planted fault: the two sectors get different global phases.", "fault", "segment",
                                   ["term:hop1"], body, f"GADGET = {g3!r}"), facts3))
    # --- F4: an ancilla left dirty (spin network: cx from a varying data qubit onto the first ancilla)
    bs, s0, s1 = _codes("spinnet", 3)
    allc_s = np.concatenate([s0, s1])
    q = next(q for q in range(bs.n_data) if 0 < np.sum((allc_s >> q) & 1) < len(allc_s))
    body4 = ("def build(ctx):\n    ir = []\n    for f in ctx.factors:\n        ir += ctx.term_ir(f['name'], f['theta'])\n"
             f"    return ir + [('cx', [{q}, ctx.n_data], None)]")
    faults.append(("F4_dirty_ancilla", "spinnet-bulk", "inexact",                 # Amendment A1.1 item 4
                   _program_source("F4", "H3 term circuit, then cx from a data qubit onto the first ancilla.",
                                   "planted fault: the ancilla is left in a data-dependent state.", "fault", "segment",
                                   ["term:hop1"], body4), {"data_qubit": int(q)}))
    # --- F5: a gate dropped when an angle is small
    body5 = ("def build(ctx):\n    ir = []\n    for f in ctx.factors:\n        g = ctx.term_ir(f['name'], f['theta'])\n"
             "        if abs(f['theta']) < 1e-3:\n"
             "            k = next(i for i, x in enumerate(g) if x[0] in ('rz', 'p', 'cp', 'rzz', 'rx', 'ry'))\n"
             "            g = g[:k] + g[k + 1:]\n        ir += g\n    return ir")
    faults.append(("F5_small_angle_drop", "dupflux-bulk", "skeleton",
                   _program_source("F5", "H3 term circuit with its first rotation dropped when |theta| < 1e-3.",
                                   "planted fault: a gate disappears at small angles.", "fault", "segment",
                                   ["term:hop1"], body5), {"threshold": 1e-3}))
    # --- F6: a non-affine parameter
    body6 = ("def build(ctx):\n    ir = []\n    for f in ctx.factors:\n        ir += ctx.term_ir(f['name'], f['theta'])\n"
             "    t = ctx.factors[0]['theta']\n    return ir + [('rz', [0], t * t), ('rz', [0], -t * t)]")
    faults.append(("F6_nonaffine", "dupflux-bulk", "nonaffine",
                   _program_source("F6", "H3 term circuit, then rz(theta^2) rz(-theta^2) on qubit 0.",
                                   "planted fault: a rotation parameter quadratic in the angle.", "fault", "segment",
                                   ["term:hop1"], body6), {}))
    # --- F7: a three-qubit gate
    body7 = ("def build(ctx):\n    ir = []\n    for f in ctx.factors:\n        ir += ctx.term_ir(f['name'], f['theta'])\n"
             "    return ir + [('ccx', [0, 1, 2], None), ('ccx', [0, 1, 2], None)]")
    faults.append(("F7_three_qubit_gate", "dupflux-bulk", "gate_set",
                   _program_source("F7", "H3 term circuit, then two ccx (identity).",
                                   "planted fault: a three-qubit gate.", "fault", "segment", ["term:hop1"], body7), {}))
    # --- F8: an extra wire
    body8 = ("def build(ctx):\n    ir = []\n    for f in ctx.factors:\n        ir += ctx.term_ir(f['name'], f['theta'])\n"
             "    return ir + [('cx', [0, ctx.n_wires], None), ('cx', [0, ctx.n_wires], None)]")
    faults.append(("F8_extra_wire", "dupflux-bulk", "wires",
                   _program_source("F8", "H3 term circuit, then cx(0, n_wires) twice (identity on one wire more).",
                                   "planted fault: a wire beyond the H3 register.", "fault", "segment", ["term:hop1"],
                                   body8), {}))
    # --- F9: exact on the start state at one angle set only (the first-seen layer angles are frozen)
    body9 = ("_FROZEN = {}\n\n\ndef build(ctx):\n    th = _FROZEN.setdefault(ctx.case, [f['theta'] for f in ctx.factors])\n"
             "    ir = ctx.start_ir()\n    for f, t in zip(ctx.factors, th):\n        ir += ctx.term_ir(f['name'], t)\n"
             "    return ir")
    faults.append(("F9_one_angle_set", "dupflux-start", "inexact",
                   _program_source("F9", "H3 start circuit and term circuits at the first angles the worker saw.",
                                   "planted fault: exact at one angle set only.", "fault", "segment",
                                   ["start+run:HPD:2"], body9), {}))
    # --- F10: the raw spin-network builder output re-emitted without continuation (Amendment A1.1 item 4)
    body10 = ("def build(ctx):\n    ir = []\n    for f in ctx.factors:\n"
              "        ir += ctx.term_ir_raw(f['name'], f['theta'])\n    return ir")
    faults.append(("F10_raw_spinnet", "spinnet-bulk", "skeleton",
                   _program_source("F10", "the raw H3 spin-network term circuit (ctx.term_ir_raw), no continuation.",
                                   "planted fault: the gate list switches below theta* and near multiples of pi.",
                                   "fault", "segment", ["term:hop1"], body10), {}))
    # --- F11: a phase that differs between basis states of one sector that fall into different jobs (A1.3 item 2):
    # p(0.5) on a data qubit whose value varies over the B0 codewords; evaluated with one column per job, so each job
    # alone sees one phase (max_error_phase_per_job is reported) and only the ONE phase of the merge rejects it.
    q11 = next(q for q in range(b.n_data) if 0 < np.sum((c0 >> q) & 1) < len(c0))
    body11 = ("def build(ctx):\n    ir = []\n    for f in ctx.factors:\n        ir += ctx.term_ir(f['name'], f['theta'])\n"
              f"    return ir + [('p', [{q11}], 0.5)]")
    faults.append(("F11_phase_between_jobs", "dupflux-bulk", "inexact",
                   _program_source("F11", "H3 term circuit, then p(0.5) on a data qubit that varies over B0.",
                                   "planted fault: a phase that differs between basis states of one sector.", "fault",
                                   "segment", ["term:hop1"], body11),
                   {"data_qubit": int(q11), "n_B0_codewords_with_bit_1": int(np.sum((c0 >> q11) & 1)),
                    "n_B0_codewords": int(len(c0)), "evaluated_with": {"jobs": 3, "block_columns": 1}}))
    # --- F12: a rotation parameter set to 0 below 1e-3 while the gate is kept (Amendment A1.1 item 4)
    body12 = ("def build(ctx):\n    ir = []\n    for f in ctx.factors:\n        g = ctx.term_ir(f['name'], f['theta'])\n"
              "        if abs(f['theta']) < 1e-3:\n"
              "            k = next(i for i, x in enumerate(g) if x[0] in ('rz', 'p', 'cp', 'rzz', 'rx', 'ry')\n"
              "                     and x[2] != 0)\n"
              "            g = g[:k] + [(g[k][0], g[k][1], 0.0)] + g[k + 1:]\n        ir += g\n    return ir")
    faults.append(("F12_zeroed_small_angle", "dupflux-bulk", "nonaffine",
                   _program_source("F12", "H3 term circuit with its first nonzero rotation parameter set to 0 when "
                                          "|theta| < 1e-3 (gate kept).",
                                   "planted fault: a parameter that is not affine near zero.", "fault", "segment",
                                   ["term:hop1"], body12), {"threshold": 1e-3}))
    rows = []
    for fid, task, reason, src, facts in faults:
        p = FAULT_DIR / f"{fid}.py"
        p.write_text(src)
        rows.append((fid, task, reason, p, facts))
    return rows


def cmd_faults(zero_policy, only, jobs=1, cores=None):
    t0 = time.time()
    rows = make_faults()
    out = {"zero_policy": zero_policy or E.ZERO_POLICY, "mode": "full", "fail_fast": True, "jobs": jobs,
           "cores": cores, "use_cache": False, "faults": {}}
    prev = _part("faults")
    if only and prev.exists():                                   # a partial rerun updates the stored entries
        out["faults"] = json.loads(prev.read_text())["faults"]
        out["partial_reruns"] = json.loads(prev.read_text()).get("partial_reruns", []) + [
            {"only": list(only), "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}]
    for fid, task, reason, p, facts in rows:
        if only and fid.split("_")[0] not in only and fid not in only:
            continue
        kw = {"jobs": jobs, "cores": cores}
        if fid.startswith("F11"):
            kw = {"jobs": max(3, jobs), "cores": (cores or [10, 11, 12])[:max(3, jobs)], "block_columns": 1,
                  "block_batches": 1}                          # one column per job
        r = E.evaluate_program(p, task, "full", fail_fast=True, zero_policy=zero_policy, with_p0=False,
                               use_cache=False, **kw)
        bad_case = next((c for c in r["cases"] if c["reason"] != "ok"), None)
        x1 = bad_case["checks"].get("X1", {}) if bad_case else {}
        worst = max(x1.get("per_set", []), key=lambda s: s.get("max_error", 0), default={})
        ok = (not r["valid"]) and r["reason"] == reason
        out["faults"][fid] = {"task": task, "program": C.rel(p), "sha256": r["program_sha256"],
                              "expected_reason": reason, "valid": r["valid"], "reason": r["reason"],
                              "message": r["message"][:600], "rejected_with_expected_reason": ok,
                              "generator": facts, "failing_case": bad_case["key"] if bad_case else None,
                              "X1_max_error": x1.get("max_error"),
                              "X1_error_with_per_sector_phases": worst.get("max_error_per_sector_phase"),
                              "skeleton": bad_case["checks"].get("skeleton") if bad_case else None,
                              "affine": bad_case["checks"].get("affine") if bad_case else None,
                              "X1_max_error_phase_per_job": worst.get("max_error_phase_per_job"),
                              "X1_n_jobs": worst.get("n_jobs"), "evaluated_with": kw,
                              "wall_s": r["wall_s"]}
        print(f"{fid:22s} expected {reason:9s} got {r['reason']:9s} valid {r['valid']}  "
              f"{'OK' if ok else 'WRONG'}  {r['message'][:120]}  ({r['wall_s']:.1f} s)")
    all_ok = len(out["faults"]) == len(rows) and all(v["rejected_with_expected_reason"]
                                                     for v in out["faults"].values())
    if "F11_phase_between_jobs" in out["faults"]:
        f11 = out["faults"]["F11_phase_between_jobs"]
        f11["only_the_merged_phase_rejects_it"] = bool(f11["X1_max_error_phase_per_job"] is not None and
                                                       f11["X1_max_error_phase_per_job"] <= E.TOL_X1 and
                                                       (f11["X1_n_jobs"] or 0) > 1)
        all_ok &= f11["only_the_merged_phase_rejects_it"]
    out.update(status="PASS" if all_ok else "FAIL", wall_s=time.time() - t0, provenance=C.provenance())
    name = "faults" + ("" if (zero_policy or E.ZERO_POLICY) == E.ZERO_POLICY else f"_{zero_policy}")
    p = _part(name)
    C.dump(out, p)
    print(f"faults: {out['status']} -> {C.rel(p)}")
    return 0 if all_ok else 1


# ================================================================================================ p0check
def cmd_p0check():
    import h_circuits as HC
    import h_noisy as HN
    t0 = time.time()
    rows = []
    for enc, Lx, nm in (("dupflux", 3, "hop1"), ("spinnet", 3, "hop1")):
        b = HC.get_builder(enc, Lx)
        ir = b.term_ir(nm, 0.37)
        n = U.WIRE_LIMIT[(enc, Lx)]
        mine = E.minus_ln_p0(ir, n)
        for dev in E.DEVICES:
            eng = HN.ts.Engine(list(ir), n, dev)
            ref = HN.engine_P0(eng)
            d = abs(mine[dev]["P0"] - ref)
            rows.append({"encoding": enc, "lattice": f"2x{Lx}", "term": nm, "theta": 0.37, "device": dev,
                         "P0_evaluator": mine[dev]["P0"], "P0_make_engine_base": ref, "abs_diff": d,
                         "equal": d <= 1e-15 * max(1.0, ref)})
    ok = all(r["equal"] for r in rows)
    out = {"status": "PASS" if ok else "FAIL", "rows": rows, "wall_s": time.time() - t0,
           "provenance": C.provenance()}
    p = _part("p0check")
    C.dump(out, p)
    print(f"p0check: {out['status']} -> {C.rel(p)}")
    return 0 if ok else 1


# ================================================================================================ x1 timing probe
def cmd_x1probe(task, alias, Lx, set_index):
    """Wall time of ONE X1 angle set of one case on the H3 baseline circuit (no worker, no other check): the
    re-parametrised measurement of the 30-minute rule for cases whose full evaluation does not fit in 30 minutes.
    Checked states and tolerances are those of the evaluator; only the number of sets is 1 of the 3 required."""
    import h_circuits as HC
    t0 = time.time()
    enc, klass = U.TASKS[task]
    key = U.expand_alias(alias, Lx, klass)[0]
    case = U.get_case(task, f"2x{Lx}:{key}")
    ang = U.angle_set(case, set_index)
    b = HC.get_builder(enc, Lx)
    t1 = time.time()
    ir = []
    for nm, th in U.factor_thetas(case, ang):
        ir += b.term_ir(nm, th)
    build_s = time.time() - t1
    t2 = time.time()
    plan = E.x1_plan(case, ir)
    rows, _ = E.x1_block(case, ir, ang, (), plan, 0, len(plan["cols"]), E.SIM_BATCH)
    r = E.x1_merge([rows], E.rounding_bound(ir)["rounding_bound"], E.problem(enc, Lx)["valid"], len(plan["meta"]))
    r["n_simulated_columns"] = len(plan["cols"])
    x1_s = time.time() - t2
    out = {"task": task, "case": case.key, "set": set_index, "n_gates": len(ir), "n_2q": HC.n2q(ir),
           "build_s": build_s, "x1_one_set_s": x1_s, "x1_max_error": r["max_error"], "n_columns": r.get("n_columns"),
           "n_simulated_columns": r.get("n_simulated_columns"), "sim": r.get("sim"),
           "wall_s": time.time() - t0, "provenance": C.provenance()}
    p = _part(f"x1probe_{task}_2x{Lx}_{alias.replace(':', '_')}_set{set_index}")
    C.dump(out, p)
    print(f"x1probe {case.key}: one set {x1_s:.1f} s, build {build_s:.1f} s, error {r['max_error']:.2e} -> {C.rel(p)}")
    return 0


# ================================================================================================ C0 projection
C0_ALIASES = ("layer:HPD", "layer:HD", "layer2:HPD", "layer2:HD")


def c0_cases():
    """The eight operator-exact 2x4 unit cases of C_0 (Amendment A1.3 item 6): one and two layers, HPD and HD, both
    encodings, as (task, case)."""
    out = []
    for enc in U.ENCODINGS:
        task = f"{enc}-bulk"
        for al in C0_ALIASES:
            out.append((task, U.get_case(task, "2x4:" + U.expand_alias(al, 4, "operator")[0])))
    return out


def cmd_c0probe(jobs, cores):
    """Projection of C_0 before the heavy runs: batch 0 of angle set 0 of each C_0 case on the seed circuit, timed in
    core-seconds, times the number of batches, times the 4 X1 sets of full mode.  Scheduling estimate only (the
    evaluator's own light / heavy rule); C_0 itself is measured by the seed runs (timing_table.json)."""
    import concurrent.futures as cf
    import hc_context as HCX
    t0 = time.time()
    specs, rows = [], []
    for task, case in c0_cases():
        HCX.warm_up(task, [4])
        ang = U.angle_set(case, 0)
        job = {"case": case.key, "signs": [], "angles": ang, "chain": []}
        ir = HCX.Ctx(task, job, {}, None).baseline_ir()
        plan = E.x1_plan(case, ir)
        E.problem(case.encoding, 4)
        E.operator_inputs(case)
        nb = -(-len(plan["cols"]) // E.SIM_BATCH)
        d = os.path.join(E.SCRATCH_DIR, "c0probe")
        os.makedirs(d, exist_ok=True)
        specs.append({"task": task, "case": case.key, "ir": E.ir_to_json(ir), "angles": {k: v for k, v in ang.items()
                      if not k.startswith("_")}, "signs": [], "c0": 0, "c1": min(E.SIM_BATCH, len(plan["cols"])),
                      "batch": E.SIM_BATCH, "block": 0, "out": os.path.join(d, f"{task}_{len(rows)}.npz")})
        rows.append({"task": task, "case": case.key, "n_2q": E.counts(ir)["n_2q"], "n_columns": len(plan["cols"]),
                     "n_batches": nb})
    ex = E.make_pool(jobs, cores)
    futs = [ex.submit(E._x1_job, sp) for sp in specs]
    for r, f in zip(rows, futs):
        j = f.result()
        os.unlink(j["out"])
        r.update(batch0_cpu_s=j["cpu_s"], batch0_wall_s=j["wall_s"], max_support=j["max_support"],
                 est_core_s_per_set=j["cpu_s"] * r["n_batches"],
                 est_core_s_4_sets=4 * j["cpu_s"] * r["n_batches"])
        print(f"  {r['task']} {r['case'][:40]}: batch0 {j['cpu_s']:.1f} core-s x {r['n_batches']} -> "
              f"{r['est_core_s_per_set'] / 3600:.2f} core-h per set", flush=True)
    ex.shutdown()
    os.rmdir(os.path.join(E.SCRATCH_DIR, "c0probe"))
    c0 = sum(r["est_core_s_4_sets"] for r in rows) / 3600
    out = {"what": "projection of C_0 from batch 0 (scheduling estimate, not the measured C_0)", "rows": rows,
           "C0_projected_core_h": c0, "stop_above_core_h": 20.0, "jobs": jobs, "cores": cores,
           "wall_s": time.time() - t0, "provenance": C.provenance()}
    p = _part("c0probe")
    C.dump(out, p)
    print(f"C0 projected {c0:.2f} core-h -> {C.rel(p)}", flush=True)
    return 0


# ================================================================================================ zero scan
ZERO_SCAN_ANGLES = (0.0, 1e-14, 1e-12, 1e-10, -1e-10, 1e-8, 1e-5, 1e-3, 1e-2, np.pi, -np.pi, 2 * np.pi, 4 * np.pi)


def cmd_zeroscan():
    """Skeleton of every H3 term circuit at special angles against a generic one (0.37): the evidence for the
    zero-set question of results/hc/BLOCKED.json."""
    import h_circuits as HC
    t0 = time.time()
    rows = []
    for enc in U.ENCODINGS:
        for Lx in U.LATTICES:
            b = HC.get_builder(enc, Lx)
            for nm in U.term_names(Lx):
                ref = b.term_ir(nm, 0.37)
                diff = []
                for th in ZERO_SCAN_ANGLES:
                    ir = b.term_ir(nm, float(th))
                    if HC.skeleton_sha256(ir) != HC.skeleton_sha256(ref):
                        diff.append({"theta": float(th), "n_gates": len(ir), "n_2q": HC.n2q(ir)})
                rows.append({"encoding": enc, "lattice": f"2x{Lx}", "term": nm, "generic_theta": 0.37,
                             "generic_n_gates": len(ref), "generic_n_2q": HC.n2q(ref), "skeleton_differs_at": diff})
    summary = {f"{e} 2x{L}": sum(1 for r in rows if r["encoding"] == e and r["lattice"] == f"2x{L}"
                                  and any(d["theta"] == 0.0 for d in r["skeleton_differs_at"]))
               for e in U.ENCODINGS for L in U.LATTICES}
    out = {"angles": [float(a) for a in ZERO_SCAN_ANGLES], "terms_with_other_skeleton_at_zero": summary,
           "rows": rows, "wall_s": time.time() - t0, "provenance": C.provenance()}
    p = _part("zero_scan")
    C.dump(out, p)
    print(f"zero scan: {summary} -> {C.rel(p)}")
    return 0


# ================================================================================================ continuation (i-b)
def cmd_continuation():
    """Done-check (i-b): (1) the continuation law of every spin-network term at 2x3 and 2x4 is fitted and verified
    (hc_context.term_law: same gate list as the raw builder output at 5 further ordinary angles, parameters equal
    modulo the period to 1e-12, constant gates and matrices identical); (2) the zero windows of the raw builder output
    reproduce results/hc/probe/p1_zero_2x3.json and p1_zero_2x4.json (terms, thresholds, gate counts); (3) the zero
    scan of every encoding (hc_zeroscan.scan) says which encodings change their gate list, and that set equals
    hc_context.CONTINUED_ENCODINGS; (4) ctx.term_ir of duplicated flux is the raw builder output bit for bit, and
    ctx.term_ir of the spin network equals the raw output at ordinary angles (same gate list, parameters to 1e-12
    modulo the period)."""
    import hc_context as HCX
    import hc_zeroscan as ZS
    import h_circuits as HC
    t0 = time.time()
    out = {"laws": {}, "windows": {}, "scan": {}, "term_ir": {}}
    ok = True
    for Lx in U.LATTICES:
        rows = []
        for nm in U.term_names(Lx):
            try:
                law, rec = HCX.term_law("spinnet", Lx, nm)
                rows.append({"term": nm, "verified": True, **{k: rec[k] for k in (
                    "reference_angles", "verify", "max_param_mismatch_mod_period", "n_gates", "n_affine", "n_const",
                    "n_matrix")}, "n_distinct_slopes": len(rec["slopes"])})
            except HCX.ContinuationError as exc:
                rows.append({"term": nm, "verified": False, "error": str(exc)})
        good = all(r["verified"] and len(r["verify"]) >= 3 for r in rows)
        ok &= good
        out["laws"][f"2x{Lx}"] = {"terms": rows, "pass": good}
        mine = ZS.windows("spinnet", Lx)
        probe_p = pathlib.Path(C.RESULTS) / "probe" / f"p1_zero_2x{Lx}.json"
        probe = json.loads(probe_p.read_text())["rows"]
        bad = ZS.compare(mine, probe)
        ok &= not bad
        out["windows"][f"2x{Lx}"] = {"probe": C.rel(probe_p), "rows": mine, "mismatches": bad, "pass": not bad,
                                     "terms_changing_at_zero": [r["term"] for r in mine if r["changes_at_zero"]]}
        print(f"  2x{Lx}: laws verified {sum(r['verified'] for r in rows)}/{len(rows)}; windows mismatches "
              f"{len(bad)}", flush=True)
    changing = []
    for enc in U.ENCODINGS:
        for Lx in U.LATTICES:
            rows = ZS.scan(enc, Lx)
            n = sum(1 for r in rows if r["skeleton_differs_at"])
            out["scan"][f"{enc} 2x{Lx}"] = {"terms_with_another_gate_list": n,
                                            "terms_with_another_gate_list_at_zero": sum(
                                                1 for r in rows if any(d["theta"] == 0.0
                                                                       for d in r["skeleton_differs_at"])),
                                            "rows": rows}
            if n and enc not in changing:
                changing.append(enc)
    same_set = sorted(changing) == sorted(HCX.CONTINUED_ENCODINGS)
    ok &= same_set
    out["continued_encodings"] = {"from_zero_scan": changing, "in_force": list(HCX.CONTINUED_ENCODINGS),
                                  "equal": same_set}
    for enc in U.ENCODINGS:
        for Lx in U.LATTICES:
            b = HC.get_builder(enc, Lx)
            task = f"{enc}-bulk"
            worst, bitwise, same_sk = 0.0, True, True
            for nm in U.term_names(Lx):
                case = U.get_case(task, f"2x{Lx}:{nm}")
                for th in (0.37, -1.234, 2.71):
                    lab = case.labels[0]
                    ctx = HCX.Ctx(task, {"case": case.key, "signs": [], "angles": {lab: th}, "chain": []}, {}, None)
                    mine_ir, raw = ctx.term_ir(nm, th), b.term_ir(nm, th)
                    same_sk &= HCX._skel(mine_ir) == HCX._skel(raw)
                    bitwise &= HCX._ir_sha(mine_ir) == HCX._ir_sha(raw)
                    for (g, qs, p), (_, _, q) in zip(mine_ir, raw):
                        if g in HCX.PERIODS:
                            worst = max(worst, abs(HCX._wrap(float(p) - float(q), HCX.PERIODS[g])))
            want_bitwise = not HCX.continued(enc)
            good = same_sk and (bitwise if want_bitwise else worst <= HCX.CONT_TOL)
            ok &= good
            out["term_ir"][f"{enc} 2x{Lx}"] = {"continued": HCX.continued(enc), "same_gate_list": same_sk,
                                               "bitwise_equal_raw": bitwise,
                                               "max_param_diff_mod_period": worst, "pass": good}
    out.update(status="PASS" if ok else "FAIL", wall_s=time.time() - t0, provenance=C.provenance())
    p = _part("continuation")
    C.dump(out, p)
    print(f"continuation: {out['status']} -> {C.rel(p)}", flush=True)
    return 0 if ok else 1


# ================================================================================================ parallel = serial (iii-a)
def _x1_index(r):
    """{(case, set, signs): (max_error, global phases)} of an evaluation."""
    out = {}
    for c in r["cases"]:
        for x in c["checks"].get("X1", {}).get("per_set", []):
            out[(c["key"], str(x["set"]), str(x["signs"]))] = (x["max_error"], x.get("global_phases"), x.get("n_jobs"))
    return out


class _OnCore:
    """This process (and the build worker) on one core for the duration of a single-process run."""

    def __init__(self, core):
        self.core = core

    def __enter__(self):
        self.old = os.sched_getaffinity(0)
        os.sched_setaffinity(0, {int(self.core)})

    def __exit__(self, *a):
        os.sched_setaffinity(0, self.old)


def cmd_parallel(cores_par, core_ser):
    """Done-check (iii-a): every 2x3 case of the four seed segment programs and the 2x4 one-layer HD case of each
    encoding, full mode, cache off: 3 workers against the single-process run (one build worker, X1 in process)."""
    t0 = time.time()
    out = {"cores_parallel": cores_par, "core_serial": core_ser, "runs": {}}
    ok = True
    for task in sorted(U.TASKS):
        parts = [("2x3", None, [3])]
        if task.endswith("bulk"):
            parts.append(("2x4 layer:HD", ["layer:HD"], [4]))
        for nm, only, lat in parts:
            kw = dict(only_segments=only, only_lattices=lat, use_cache=False, with_p0=False)
            with _OnCore(core_ser):
                ser = E.evaluate_program(seed_program(task), task, "full", jobs=1, cores=[core_ser], **kw)
            par = E.evaluate_program(seed_program(task), task, "full", jobs=len(cores_par), cores=cores_par, **kw)
            a, b = _x1_index(ser), _x1_index(par)
            verd = [(c["key"], c["valid"], c["reason"]) for c in ser["cases"]] == \
                [(c["key"], c["valid"], c["reason"]) for c in par["cases"]]
            de, dp, nj = 0.0, 0.0, []
            same_units = sorted(a) == sorted(b)
            for k in a:
                if k not in b:
                    continue
                de = max(de, abs(a[k][0] - b[k][0]))
                for p1, p2 in zip(a[k][1] or [], b[k][1] or []):
                    dp = max(dp, abs(float(np.angle(np.exp(1j * (p1 - p2))))))
                nj.append(b[k][2])
            good = bool(verd and same_units and de <= 1e-15 and dp <= 1e-12 and ser["valid"] and par["valid"])
            ok &= good
            out["runs"][f"{task} {nm}"] = {"n_cases": len(ser["cases"]), "n_x1_units": len(a),
                                           "verdicts_equal": verd, "same_units": same_units,
                                           "max_abs_diff_max_error": de, "max_abs_diff_global_phase": dp,
                                           "serial_valid": ser["valid"], "parallel_valid": par["valid"],
                                           "parallel_jobs_per_unit_max": max((x or 0) for x in nj) if nj else 0,
                                           "parallel_jobs_per_unit_min": min((x or 0) for x in nj) if nj else 0,
                                           "serial_wall_s": ser["wall_s"], "parallel_wall_s": par["wall_s"],
                                           "serial_core_s": ser.get("core_s"), "parallel_core_s": par.get("core_s"),
                                           "pass": good}
            print(f"  {task} {nm}: verdicts equal {verd}, max |d err| {de:.1e}, max |d phase| {dp:.1e}, "
                  f"jobs/unit {min(nj or [0])}-{max(nj or [0])}  ({ser['wall_s']:.0f} s / {par['wall_s']:.0f} s)",
                  flush=True)
    out.update(status="PASS" if ok else "FAIL", tolerance={"max_error": 1e-15, "global_phase": 1e-12},
               wall_s=time.time() - t0, provenance=C.provenance())
    p = _part("parallel")
    C.dump(out, p)
    print(f"parallel: {out['status']} -> {C.rel(p)}", flush=True)
    return 0 if ok else 1


# ================================================================================================ timing (iii-b)
TIMING_DIR = OUT / "timing_programs"
SMALL_PROGRAMS = {"one_term": ["term:hop1"], "one_pair": ["pair:hop0,hop1"]}


def _small_program(task, what):
    TIMING_DIR.mkdir(parents=True, exist_ok=True)
    src = seed_program(task).read_text().replace(
        'SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]', f"SEGMENTS = {SMALL_PROGRAMS[what]!r}")
    if f"SEGMENTS = {SMALL_PROGRAMS[what]!r}" not in src:
        raise RuntimeError("seed program header changed: cannot derive the timing program")
    p = TIMING_DIR / f"{task}_{what}.py"
    p.write_text(src)
    return p


def cmd_timing(cores_par, core_one):
    """Done-check (iii-b): trial mode of each task's all-segment seed with 3 workers (wall <= TRIAL_LIMIT_S); trial
    mode of a one-term and a one-pair program on one core (wall <= SMALL_LIMIT_S); cache off."""
    t0 = time.time()
    out = {"cores_parallel": cores_par, "core_one": core_one, "seeds": {}, "small": {},
           "limits_s": {"seed_trial_3_workers": TRIAL_LIMIT_S, "small_trial_one_core": SMALL_LIMIT_S}}
    ok = True
    for task in sorted(U.TASKS):
        r = E.evaluate_program(seed_program(task), task, "trial", jobs=len(cores_par), cores=cores_par,
                               use_cache=False)
        good = r["valid"] and r["wall_s"] <= TRIAL_LIMIT_S
        ok &= good
        out["seeds"][task] = {"program": C.rel(seed_program(task)), "valid": r["valid"], "wall_s": r["wall_s"],
                              "core_s": r.get("core_s"), "build_wall_s": r.get("build_wall_s"),
                              "x1_wall_s": r.get("x1_wall_s"), "n_cases": r.get("n_cases"),
                              "n_build_jobs": r.get("n_build_jobs"), "pass": good}
        print(f"  seed {task} trial, {len(cores_par)} workers: {r['wall_s']:.1f} s (valid {r['valid']})", flush=True)
    for task in ("dupflux-bulk", "spinnet-bulk"):
        for what in SMALL_PROGRAMS:
            pth = _small_program(task, what)
            with _OnCore(core_one):
                r = E.evaluate_program(pth, task, "trial", jobs=1, cores=[core_one], use_cache=False)
            good = r["valid"] and r["wall_s"] <= SMALL_LIMIT_S
            ok &= good
            out["small"][f"{task} {what}"] = {"program": C.rel(pth), "segments": SMALL_PROGRAMS[what],
                                              "valid": r["valid"], "wall_s": r["wall_s"], "core_s": r.get("core_s"),
                                              "build_wall_s": r.get("build_wall_s"), "pass": good}
            print(f"  {task} {what} trial, one core: {r['wall_s']:.1f} s (valid {r['valid']})", flush=True)
    load = os.getloadavg()
    out.update(status="PASS" if ok else "FAIL", load_average=list(load), wall_s=time.time() - t0,
               provenance=C.provenance())
    p = _part("timing")
    C.dump(out, p)
    print(f"timing: {out['status']} -> {C.rel(p)}", flush=True)
    return 0 if ok else 1


# ================================================================================================ cache (iii-c)
def cmd_cache(task, jobs, cores):
    """Done-check (iii-c): a second full evaluation of the task's seed segment program (cache on) against the first
    one (part seed_<task>_full.json): same verdicts, X1 errors and keys, in under CACHE_FRACTION of its core-seconds."""
    t0 = time.time()
    first = json.loads(_part(f"seed_{task}_full").read_text())["programs"]["segment"]
    r = E.evaluate_program(seed_program(task), task, "full", jobs=jobs, cores=cores, use_cache=True)
    a = {c["key"]: (c["reason"], c["cost_key"], {(str(x["set"]), str(x["signs"])): x["max_error"]
                                                 for x in c["X1_sets"]}) for c in first["cases"]}
    b = {c["key"]: (c["reason"], c["cost_key"], {(str(x["set"]), str(x["signs"])): x["max_error"]
                                                 for x in c["checks"].get("X1", {}).get("per_set", [])})
         for c in r["cases"]}
    same = a == b
    n_cached = sum(1 for c in r["cases"] for x in c["checks"].get("X1", {}).get("per_set", []) if x.get("cached"))
    n_units = sum(len(c["checks"].get("X1", {}).get("per_set", [])) for c in r["cases"])
    frac = r["core_s"] / first["core_s"]
    good = bool(same and r["valid"] == first["valid"] and n_cached == n_units and frac < CACHE_FRACTION)
    out = {"task": task, "program": C.rel(seed_program(task)), "first_part": C.rel(_part(f"seed_{task}_full")),
           "first_core_s": first["core_s"], "second_core_s": r["core_s"], "fraction": frac,
           "limit_fraction": CACHE_FRACTION, "same_verdicts_errors_keys": same, "x1_units": n_units,
           "x1_units_from_cache": n_cached, "second_wall_s": r["wall_s"], "status": "PASS" if good else "FAIL",
           "wall_s": time.time() - t0, "provenance": C.provenance()}
    p = _part("cache")
    C.dump(out, p)
    print(f"cache: {out['status']} fraction {frac:.4f} ({n_cached}/{n_units} cached) -> {C.rel(p)}", flush=True)
    return 0 if good else 1


# ================================================================================================ merge
def cmd_mark_timeout(task, mode, tag, limit, only, lattices, zero_policy, programs=("segment", "pass")):
    """Marker of a part run stopped by the 30-minute rule (exit 124 of `timeout`): no result, only the fact."""
    out = {"task": task, "mode": mode, "tag": tag, "limit_s": limit, "only_segments": only, "only_lattices": lattices,
           "zero_policy": zero_policy or E.ZERO_POLICY, "programs": list(programs),
           "note": "one process evaluating these programs in turn was stopped by `timeout`",
           "stopped_by_timeout": True, "provenance": C.provenance()}
    p = _part(f"timeout_{task}_{mode}" + (f"_{tag}" if tag else ""))
    C.dump(out, p)
    print(f"timeout marker -> {C.rel(p)}")
    return 0


def _timing_table(seeds):
    rows = []
    for k, v in sorted(seeds.items()):
        for prog, x in v["programs"].items():
            for u in x["x1_units"]:
                rows.append({"part": k, "task": v["task"], "program": prog, "case": u["case"], "signs": u["signs"],
                             "set": u["set"], "lattice": u.get("lattice"), "core_s": u.get("core_s"),
                             "wall_s": u.get("wall_s"), "n_jobs": u.get("n_jobs"),
                             "max_job_wall_s": u.get("max_job_wall_s"), "heavy": u.get("heavy"),
                             "est_core_s_from_batch0": u.get("est_core_s"), "cached": u.get("cached"),
                             "resumed_blocks": u.get("resumed_blocks"), "cores": v.get("cores")})
    return rows


def cmd_merge():
    parts = {p.stem: json.loads(p.read_text()) for p in sorted(OUT.glob("*.json"))}
    checks, issues = {}, []
    # (i-a) counts
    counts = {k: v for k, v in parts.items() if k.startswith("counts_")}
    checks["i_a_counts"] = {"status": "PASS" if set(counts) == {"counts_dupflux", "counts_spinnet"}
                            and all(v["status"] == "PASS" for v in counts.values()) else "FAIL",
                            "gate_counts": C.rel(GATE_COUNTS),
                            "parts": {k: {"status": v["status"], **{c: {"compared": x["n_compared"],
                                                                       "mismatch": x["n_mismatch"],
                                                                       "skipped": x["skipped"]}
                                                                   for c, x in v["cells"].items()}}
                                      for k, v in counts.items()}}
    # (i-b) continuation
    cont = parts.get("continuation")
    checks["i_b_continuation"] = {"status": cont["status"] if cont else "FAIL", "part": "continuation",
                                  **({"laws": {k: {"pass": x["pass"], "terms": len(x["terms"]),
                                                   "max_param_mismatch": max(t.get("max_param_mismatch_mod_period", 0)
                                                                             for t in x["terms"])}
                                               for k, x in cont["laws"].items()},
                                      "windows": {k: {"pass": x["pass"], "mismatches": len(x["mismatches"]),
                                                      "terms_changing_at_zero": x["terms_changing_at_zero"]}
                                                  for k, x in cont["windows"].items()},
                                      "continued_encodings": cont["continued_encodings"],
                                      "term_ir": cont["term_ir"]} if cont else {})}
    # (i-c) seeds, full mode, continued policy
    seeds = {k: v for k, v in parts.items() if k.startswith("seed_")}
    full = {v["task"]: (k, v) for k, v in seeds.items() if v["mode"] == "full" and not v["partial"]
            and v.get("zero_policy") == "continued"}
    rows, ic_ok = {}, set(full) == set(U.TASKS)
    for task in sorted(U.TASKS):
        if task not in full:
            rows[task] = {"missing": True}
            continue
        k, v = full[task]
        progs = {}
        for nm, x in v["programs"].items():
            cs = x["cases"]
            errs = [c["X1_max_error"] for c in cs]
            s10 = all(any(str(z["set"]) == f"s{U.X1_SMALL_SCALE}" for z in c["X1_sets"]) for c in cs)
            l2 = [c["key"] for c in cs if c["key"].startswith("2x4:") and "|" in c["key"]]
            good = (x["valid"] and all(c["reason"] == "ok" for c in cs) and s10 and
                    all(e is not None and e <= E.TOL_X1 for e in errs) and
                    all(c["affine_quads"] == 8 for c in cs) and not x.get("x1_pending"))
            progs[nm] = {"valid": x["valid"], "reason": x["reason"], "n_cases": len(cs),
                         "n_cases_2x4_two_layer": len(l2), "x1_at_s10_everywhere": s10,
                         "max_X1_error": max(errs) if errs and None not in errs else None,
                         "max_X5": max((c["X5"] for c in cs if c["X5"] is not None), default=None),
                         "max_affine_residual": max((c["affine_max_residual"] for c in cs
                                                     if c["affine_max_residual"] is not None), default=None),
                         "core_s": x.get("core_s"), "wall_s": x["wall_s"], "pass": bool(good)}
            ic_ok &= bool(good)
        need = {"segment", "pass"} if task.startswith("dupflux") else {"segment"}
        ic_ok &= need <= set(progs)
        within = v["max_job_wall_s"] < E.JOB_LIMIT_S
        ic_ok &= within
        rows[task] = {"part": k, "programs": progs, "max_job_wall_s": v["max_job_wall_s"], "jobs": v.get("jobs"),
                      "cores": v.get("cores"), "no_job_reached_30_min": within}
    checks["i_c_seeds"] = {"status": "PASS" if ic_ok else "FAIL", "zero_policy": E.ZERO_POLICY, "tasks": rows}
    # (ii) faults
    f = parts.get("faults")
    f_ok = bool(f and f["status"] == "PASS" and len(f["faults"]) == 12 and
                f["faults"].get("F11_phase_between_jobs", {}).get("only_the_merged_phase_rejects_it"))
    checks["ii_faults"] = {"status": "PASS" if f_ok else "FAIL",
                           "faults": {k: {"task": v["task"], "expected": v["expected_reason"], "got": v["reason"],
                                          "ok": v["rejected_with_expected_reason"], "message": v["message"][:200],
                                          "X1_max_error": v["X1_max_error"],
                                          "X1_error_with_per_sector_phases": v["X1_error_with_per_sector_phases"],
                                          "X1_error_with_one_phase_per_job": v.get("X1_max_error_phase_per_job"),
                                          "evaluated_with": v.get("evaluated_with")}
                                      for k, v in (f or {}).get("faults", {}).items()},
                           "F11_only_the_merged_phase_rejects_it": (f or {}).get("faults", {}).get(
                               "F11_phase_between_jobs", {}).get("only_the_merged_phase_rejects_it")}
    # (iii-a) parallel = serial
    pr = parts.get("parallel")
    checks["iii_a_parallel"] = {"status": pr["status"] if pr else "FAIL", "runs": (pr or {}).get("runs")}
    # (iii-b) time, timing table, C0
    tm = parts.get("timing")
    table = _timing_table({k: v for k, v in full.values()})
    c0rows = []
    for task, case in c0_cases():
        for st in ("0", "1", "2", f"s{U.X1_SMALL_SCALE}"):
            hit = [r for r in table if r["task"] == task and r["program"] == "segment" and r["case"] == case.key
                   and str(r["set"]) == st]
            row = {"task": task, "case": case.key, "set": st,
                   "core_s": hit[0]["core_s"] if hit and hit[0]["core_s"] is not None else None,
                   "cached": hit[0]["cached"] if hit else None, "core_s_from": "seed run"}
            if row["cached"]:
                # the seed run read this unit from the X1 cache (same code hash, program, case, set): it was computed
                # once by an earlier run (e.g. the parallel check iii-a); C0 takes the core-seconds recorded then
                ce = json.loads((pathlib.Path(C.STUDY) / row["cached"]).read_text()) \
                    if not os.path.isabs(row["cached"]) else json.loads(pathlib.Path(row["cached"]).read_text())
                row["core_s"] = ce["result"].get("core_s")
                row["core_s_from"] = (f"cache entry, computed by `{ce['provenance'].get('command')}` at "
                                      f"{ce['provenance'].get('utc')}")
            c0rows.append(row)
    c0_complete = all(r["core_s"] is not None and r["core_s"] > 0 for r in c0rows)
    c0 = sum(r["core_s"] for r in c0rows if r["core_s"] is not None) / 3600.0
    heavy_total = sum(r["core_s"] or 0 for r in table if r["heavy"]) / 3600.0
    all_jobs = [r["max_job_wall_s"] for r in table if r["max_job_wall_s"] is not None]
    cores_used = sorted({c for v in full.values() for c in (v[1].get("cores") or [])})
    tt = {"rows": table, "C0": {"definition": "core-hours of one complete X1 check (3 random sets and s_10) of the "
                                              "eight operator-exact 2x4 unit cases (one and two layers, HPD and HD, "
                                              "both encodings) on the seed segment programs (Amendment A1.3 item 6); a unit the seed run read from the X1 cache counts with the core-seconds recorded when it was computed (row core_s_from)",
                                "core_h": c0, "complete": c0_complete, "rows": c0rows, "cores": cores_used,
                                "stop_above_core_h": 20.0},
          "heavy_units_core_h_all_programs": heavy_total,
          "all_x1_core_h": sum(r["core_s"] or 0 for r in table) / 3600.0,
          "max_job_wall_s": max(all_jobs, default=None), "provenance": C.provenance()}
    C.dump(tt, OUT / "timing_table.json")
    tb_ok = bool(tm and tm["status"] == "PASS" and c0_complete and all_jobs and max(all_jobs) < E.JOB_LIMIT_S)
    checks["iii_b_time"] = {"status": "PASS" if tb_ok else "FAIL", "timing_part": (tm or {}).get("seeds"),
                            "small_programs": (tm or {}).get("small"), "load_average": (tm or {}).get("load_average"),
                            "timing_table": C.rel(OUT / "timing_table.json"), "C0_core_h": c0,
                            "C0_complete": c0_complete, "C0_cores": cores_used,
                            "heavy_units_core_h_all_programs": heavy_total,
                            "max_job_wall_s": max(all_jobs, default=None), "job_limit_s": E.JOB_LIMIT_S}
    if c0 > 20.0:
        issues.append({"id": "C0", "finding": f"measured C0 = {c0:.2f} core-hours > 20",
                       "decision_needed": "owner decision HC-D12 (Perlmutter or fewer checks)"})
    # (iii-c) cache
    ca = parts.get("cache")
    checks["iii_c_cache"] = {"status": ca["status"] if ca else "FAIL",
                             **({k: ca[k] for k in ("task", "first_core_s", "second_core_s", "fraction",
                                                    "limit_fraction", "same_verdicts_errors_keys", "x1_units",
                                                    "x1_units_from_cache")} if ca else {})}
    # (iv) coverage
    probe = json.loads((pathlib.Path(C.RESULTS) / "probe" / "p1_x4_coverage.json").read_text())["rows"]
    cov_rows, iv_ok = [], True
    for task in ("dupflux-start", "spinnet-start"):
        if task not in full:
            iv_ok = False
            continue
        for prog, x in full[task][1]["programs"].items():
            for c in x["cases"]:
                cv = c["coverage"]
                between = sum(pp["between"] for pp in cv["per_sign_pattern"])
                iv_ok &= between == 0 and cv["covered"] and c["reason"] != "coverage"
                pr_ = next((r for r in probe if r["case"] == c["key"]), None)
                if pr_ is None:
                    continue
                n = str(cv["n_sets_used"])
                ent = pr_["by_nsets"].get(n) or pr_["by_nsets"]["10"]
                comp = []
                for mine, theirs in zip(cv["per_sign_pattern"], ent["patterns"]):
                    eq = (mine["signs"] == theirs["signs"] and mine["covered"] == theirs["covered"] and
                          mine["structural_zero"] == theirs["tiny_le_1e-12"] and mine["between"] == theirs["between"])
                    comp.append({"signs": mine["signs"], "mine": [mine["covered"], mine["structural_zero"],
                                                                  mine["between"]],
                                 "probe": [theirs["covered"], theirs["tiny_le_1e-12"], theirs["between"]],
                                 "equal": eq})
                    iv_ok &= eq
                cov_rows.append({"task": task, "program": prog, "case": c["key"], "n_sets_used": cv["n_sets_used"],
                                 "probe_entry_n_sets": n if n in pr_["by_nsets"] else "10", "patterns": comp})
    iv_ok &= len({r["case"] for r in cov_rows}) == 4
    checks["iv_coverage"] = {"status": "PASS" if iv_ok else "FAIL", "probe": "results/hc/probe/p1_x4_coverage.json",
                             "compared": cov_rows}
    checks["v_p0check"] = {"status": parts.get("p0check", {}).get("status", "FAIL")}
    for k, c in checks.items():
        if c["status"] != "PASS":
            issues.append({"id": k, "finding": f"done-check {k} not met (see results/hc/selftest.json)"})
    status = "PASS" if all(c["status"] == "PASS" for c in checks.values()) else "FAIL"
    out = {"step": "HC1 (HC1c, Amendment A1.4)", "plan": C.rel(C.PLAN), "status": status,
           "zero_policy_in_force": E.ZERO_POLICY, "checks": checks, "issues": issues, "parts": sorted(parts),
           "interpretations": E.INTERPRETATIONS, "provenance": C.provenance()}
    p = pathlib.Path(C.RESULTS) / "selftest.json"
    C.dump(out, p)
    blk = pathlib.Path(C.RESULTS) / "BLOCKED.json"
    if status == "PASS" and blk.exists():
        dst = pathlib.Path(C.RESULTS) / f"BLOCKED.resolved-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json"
        os.replace(blk, dst)
        print(f"BLOCKED.json kept as {C.rel(dst)}")
    elif status != "PASS":
        C.dump({"step": "HC1c", "status": "BLOCKED", "selftest": C.rel(p), "issues": issues,
                "failing_checks": sorted(k for k, c in checks.items() if c["status"] != "PASS"),
                "provenance": C.provenance()}, blk)
    print(f"selftest: {status}  " + "  ".join(f"{k} {v['status']}" for k, v in checks.items()) + f"  -> {C.rel(p)}")
    return 0 if status == "PASS" else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("counts")
    a.add_argument("--encoding", required=True, choices=U.ENCODINGS)
    a.add_argument("--lattices", nargs="*", type=int, default=list(U.LATTICES))
    a = sub.add_parser("seed")
    a.add_argument("--task", required=True, choices=sorted(U.TASKS))
    a.add_argument("--mode", required=True, choices=U.MODES)
    a.add_argument("--only", nargs="*", default=None)
    a.add_argument("--lattices", nargs="*", type=int, default=None)
    a.add_argument("--zero-policy", default=None, choices=("continued", "plan", "small_sets"))
    a.add_argument("--tag", default=None)
    a.add_argument("--programs", nargs="*", default=["segment", "pass"], choices=("segment", "pass"))
    a.add_argument("--jobs", type=int, default=1)
    a.add_argument("--cores", nargs="*", type=int, default=None)
    a.add_argument("--no-cache", action="store_true")
    a = sub.add_parser("faults")
    a.add_argument("--zero-policy", default=None, choices=("continued", "plan", "small_sets"))
    a.add_argument("--only", nargs="*", default=None)
    a.add_argument("--jobs", type=int, default=1)
    a.add_argument("--cores", nargs="*", type=int, default=None)
    sub.add_parser("p0check")
    a = sub.add_parser("c0probe")
    a.add_argument("--jobs", type=int, default=1)
    a.add_argument("--cores", nargs="*", type=int, default=None)
    sub.add_parser("zeroscan")
    sub.add_parser("continuation")
    a = sub.add_parser("parallel")
    a.add_argument("--cores", nargs="*", type=int, default=[10, 11, 12])
    a.add_argument("--serial-core", type=int, default=13)
    a = sub.add_parser("timing")
    a.add_argument("--cores", nargs="*", type=int, default=[10, 11, 12])
    a.add_argument("--one-core", type=int, default=13)
    a = sub.add_parser("cache")
    a.add_argument("--task", default="spinnet-bulk", choices=sorted(U.TASKS))
    a.add_argument("--jobs", type=int, default=3)
    a.add_argument("--cores", nargs="*", type=int, default=[10, 11, 12])
    a = sub.add_parser("x1probe")
    a.add_argument("--task", required=True, choices=sorted(U.TASKS))
    a.add_argument("--alias", required=True)
    a.add_argument("--lattice", type=int, default=4)
    a.add_argument("--set", type=int, default=0)
    a = sub.add_parser("mark-timeout")
    a.add_argument("--task", required=True, choices=sorted(U.TASKS))
    a.add_argument("--mode", default="full", choices=U.MODES)
    a.add_argument("--tag", default=None)
    a.add_argument("--limit", type=float, default=FULL_LIMIT_S)
    a.add_argument("--only", nargs="*", default=None)
    a.add_argument("--lattices", nargs="*", type=int, default=None)
    a.add_argument("--zero-policy", default=None, choices=("continued", "plan", "small_sets"))
    a.add_argument("--programs", nargs="*", default=["segment", "pass"], choices=("segment", "pass"))
    sub.add_parser("merge")
    args = ap.parse_args(argv)
    if args.cmd == "counts":
        return cmd_counts(args.encoding, args.lattices)
    if args.cmd == "seed":
        return cmd_seed(args.task, args.mode, args.only, args.lattices, args.zero_policy, args.tag,
                        tuple(args.programs), args.jobs, _cores(args.cores), not args.no_cache)
    if args.cmd == "faults":
        return cmd_faults(args.zero_policy, args.only, args.jobs, _cores(args.cores))
    if args.cmd == "p0check":
        return cmd_p0check()
    if args.cmd == "c0probe":
        return cmd_c0probe(args.jobs, _cores(args.cores))
    if args.cmd == "zeroscan":
        return cmd_zeroscan()
    if args.cmd == "continuation":
        return cmd_continuation()
    if args.cmd == "parallel":
        return cmd_parallel(args.cores, args.serial_core)
    if args.cmd == "timing":
        return cmd_timing(args.cores, args.one_core)
    if args.cmd == "cache":
        return cmd_cache(args.task, args.jobs, args.cores)
    if args.cmd == "x1probe":
        return cmd_x1probe(args.task, args.alias, args.lattice, args.set)
    if args.cmd == "mark-timeout":
        return cmd_mark_timeout(args.task, args.mode, args.tag, args.limit, args.only, args.lattices,
                                args.zero_policy, tuple(args.programs))
    return cmd_merge()


if __name__ == "__main__":
    sys.exit(main())
