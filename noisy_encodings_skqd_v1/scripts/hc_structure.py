"""Workstream HC, step HC2: structure report of the VQE circuits (plan section 7 row HC2, manual step b; Amendment A1.5).

  python scripts/hc_structure.py <section> [--lattices 3 4]       sections: reach qubits finish blocks zeros splits
                                                                   union all;  then  python scripts/hc_structure.py check

Each section writes results/hc/structure/<section>_2x<Lx>.json (JSON with provenance; nothing typed by hand):
  reach    reachable-set sizes (sector basis) before every term of three HPD layers from the VQE starts (B=0 vacuum,
           B=1 references), connected blocks per term, and the largest commutator of every hop / plaquette pair on
           both sectors (commuting at <= 1e-12);
  qubits   wires touched per term, wires shared by consecutive terms (HPD, cyclic), the qubits on which the B=1
           reference codewords differ and the connectivity bound d - 1;
  finish   the finishing pass pp2 on single terms, consecutive pairs (gain at each boundary), one and two HPD layers;
  blocks   runs of two-qubit gates on one qubit pair in the finished HPD layer (run statistics);
  zeros    the zero scan and the thresholds theta* of every builder (hc_zeroscan; Amendment A1.5 addition);
  splits   B=1 start state: product structure across every bipartition of the qubits on which its strings differ,
           for every sign pattern and three seeded start angles -> the connectivity lower bound of plan section 1 (i)
           ("bound of section 1 for the 2x4 start decided");
  union    union contract of c2x4.reach: the reachable sets of hc_units (union of the components met by the start
           support) equal the union over the references of c2x4's components walk, before every factor of layer 1.
`check` compares every section that the planner probe also computed with results/hc/probe/p0_*.json (values read
from the files, never typed) and the zero windows with p1_zero_*.json, and writes results/hc/structure/check.json.
Algorithms follow results/hc/probe/p0_hc_structure.py (same angles and seeds) so that its numbers are reproduced.
Run on one core: OMP_NUM_THREADS=1 taskset -c <core> python scripts/hc_structure.py all
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import pathlib
import sys
import time

import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(STUDY, "src"))
sys.path.insert(0, HERE)

import hc_common as C                                             # noqa: E402
import hc_units as U                                              # noqa: E402

OUT = pathlib.Path(C.RESULTS) / "structure"
PROBE = pathlib.Path(C.RESULTS) / "probe"
SEED = 20261203                                                   # = the probe's seed (finish angles)
COMM_TOL = 1e-12
SPLIT_TOL = 1e-12


def _dump(name, obj, t0):
    obj["wall_s"] = time.time() - t0
    obj["provenance"] = C.provenance(seed=SEED)
    p = OUT / name
    C.dump(obj, p)
    print(f"wrote {C.rel(p)} ({obj['wall_s']:.1f} s)", flush=True)


def _kind(n):
    return U.kind_of(n)


# ------------------------------------------------------------------------------------------------ reach
def reach(Lx):
    import h_ansatz as HA
    from skqd.krylov import dirac_sea, references
    t0 = time.time()
    Mo = HA.model(Lx)
    groups = Mo.terms.groups(HA.G2, HA.M)
    names = list(groups)
    hops = [n for n in names if n.startswith("hop")]
    plq = [n for n in names if n.startswith("plaq")]
    out = {"lattice": f"2x{Lx}", "dim_full": int(Mo.basis.dim), "sectors": {}, "commutators": {}}
    comps = {}
    for n in hops + plq:
        a = sp.csr_matrix(groups[n])
        a = (abs(a) + abs(a).T).tocsr()
        a.setdiag(0)
        a.eliminate_zeros()
        nc, lab = connected_components(a, directed=False)
        comps[n] = (lab, np.bincount(lab, minlength=nc))
    for twoB in (0, 2):
        idx = np.asarray(Mo.basis.sector(twoB), dtype=int)
        starts = [int(dirac_sea(Mo.basis))] if twoB == 0 else [int(r) for r in references(Mo.basis, 2)]
        S = np.zeros(Mo.basis.dim, bool)
        S[starts] = True
        rows = []
        for layer in (1, 2, 3):
            for n in hops + plq + ["diag"]:
                if n == "diag":
                    rows.append({"layer": layer, "term": n, "reach_before": int(S.sum())})
                    continue
                lab, size = comps[n]
                insec = np.zeros(len(size), bool)
                insec[np.unique(lab[idx])] = True
                nontriv = (size > 1) & insec
                touched = np.zeros(len(size), bool)
                touched[np.unique(lab[S])] = True
                rows.append({"layer": layer, "term": n, "reach_before": int(S.sum()),
                             "blocks_nontrivial_in_sector": int(nontriv.sum()),
                             "blocks_nontrivial_touched": int((nontriv & touched).sum())})
                S = touched[lab]
        out["sectors"][f"2B={twoB}"] = {"dim": int(len(idx)), "starts": starts, "rows": rows,
                                         "reach_before_diag_of_layer": {
                                             str(l): int([r["reach_before"] for r in rows
                                                          if r["layer"] == l and r["term"] == "diag"][0])
                                             for l in (1, 2, 3)}}
    both = np.concatenate([np.asarray(Mo.basis.sector(0), int), np.asarray(Mo.basis.sector(2), int)])
    blk = {n: sp.csr_matrix(groups[n])[both][:, both].tocsr() for n in hops + plq}
    nn = hops + plq
    comm = {}
    for i, a in enumerate(nn):
        for b in nn[i + 1:]:
            c = blk[a] @ blk[b] - blk[b] @ blk[a]
            comm[f"{a},{b}"] = float(abs(c).max()) if c.nnz else 0.0
    out["commutators"] = {"max_abs_commutator": comm, "tolerance": COMM_TOL,
                          "commuting_pairs_le_1e-12": sorted(k for k, v in comm.items() if v <= COMM_TOL),
                          "n_pairs": len(comm)}
    _dump(f"reach_2x{Lx}.json", out, t0)


# ------------------------------------------------------------------------------------------------ qubits
def qubits(Lx):
    import h_ansatz as HA
    import h_circuits as HC
    t0 = time.time()
    out = {"lattice": f"2x{Lx}", "encodings": {}}
    for enc in U.ENCODINGS:
        b = HC.get_builder(enc, Lx)
        sec = HA.Sector(Lx, 2, eig=False)
        seq = sec.layer("HPD")
        sup = {n: HC.touched(b.term_ir(n, 0.37)) for n in seq}
        n2 = {n: HC.n2q(b.term_ir(n, 0.37)) for n in seq}
        pairs = [{"a": n, "b": seq[(i + 1) % len(seq)], "shared_wires": len(set(sup[n]) & set(sup[seq[(i + 1) % len(seq)]])),
                  "wires_a": len(sup[n]), "wires_b": len(sup[seq[(i + 1) % len(seq)]])} for i, n in enumerate(seq)]
        refs = [int(r) for r in sec.refs]
        codes = [int(b.codes[r]) for r in refs]
        diffq = [q for q in range(b.n_data) if len({(c >> q) & 1 for c in codes}) > 1]
        out["encodings"][enc] = {"n_data": b.n_data, "n_wires": b.n_wires, "term_wires": {n: len(sup[n]) for n in seq},
                                 "term_n_2q": n2, "consecutive_pairs_HPD_cyclic": pairs,
                                 "b1_start": {"references": refs, "n_components": len(refs),
                                              "qubits_on_which_codewords_differ": len(diffq),
                                              "differing_qubits": diffq,
                                              "connectivity_lower_bound_2q": len(diffq) - 1}}
    _dump(f"qubits_2x{Lx}.json", out, t0)


# ------------------------------------------------------------------------------------------------ finish
def finish(Lx):
    import h_ansatz as HA
    import h_circuits as HC
    t0 = time.time()
    c = HC._c2x4()

    def fin(ir):
        return [tuple(g) for g in c["family"].finish({"peephole": "pp2"}, [tuple(g) for g in ir])]

    rng = np.random.default_rng(SEED + Lx)
    out = {"lattice": f"2x{Lx}", "encodings": {}}
    for enc in ("spinnet", "dupflux"):                         # the probe's order (it fixes the rng draws)
        b = HC.get_builder(enc, Lx)
        seq = HA.Sector(Lx, 0, eig=False).layer("HPD")
        ang = {"hop": float(rng.uniform(-1, 1)), "plaq": float(rng.uniform(-1, 1)), "diag": float(rng.uniform(-1, 1))}
        tir = {n: b.term_ir(n, ang[_kind(n)]) for n in seq}
        single = {n: HC.n2q(fin(tir[n])) for n in seq}
        pairs = []
        for i, n in enumerate(seq):
            m = seq[(i + 1) % len(seq)]
            both = HC.n2q(fin(tir[n] + tir[m]))
            pairs.append({"a": n, "b": m, "raw": HC.n2q(tir[n]) + HC.n2q(tir[m]),
                          "pp2_separately": single[n] + single[m], "pp2_jointly": both,
                          "boundary_gain": single[n] + single[m] - both})
        lay = [g for n in seq for g in tir[n]]
        f1 = fin(lay)
        rec = {"angles": ang, "term_raw": {n: HC.n2q(tir[n]) for n in seq}, "term_pp2": single,
               "pairs": pairs, "layer_raw": HC.n2q(lay), "layer_pp2": HC.n2q(f1),
               "two_layers_pp2": HC.n2q(fin(lay + lay)), "gate_hist_layer_raw": HC.gate_hist(lay)}
        if enc == "spinnet" and Lx == 3:
            # the probe's exactness spot check of pp2 on the raw spin-network layer (6 seeded states per sector; its
            # rng draws also fix the duplicated-flux angles that follow)
            devs = []
            for twoB in (0, 2):
                sec = HA.Sector(Lx, twoB, eig=False)
                for k in rng.choice(sec.dim, size=6, replace=False):
                    code = int(b.codes[sec.idx[k]])
                    ia, aa, ba, _, _ = HC.simulate_pruned(lay, b.n_wires, 1e-14, init_int=code)
                    ib, ab, bb, _, _ = HC.simulate_pruned(f1, b.n_wires, 1e-14, init_int=code)
                    devs.append({"twoB": twoB, "state": int(k), "max_abs_diff": HC.sparse_diff(ia, aa, ib, ab),
                                 "prune_bounds": [ba, bb]})
            rec["exactness_spot_check_pp2_vs_raw"] = {
                "n_states": len(devs), "max_abs_diff": max(d["max_abs_diff"] for d in devs),
                "max_prune_bound": max(max(d["prune_bounds"]) for d in devs), "states": devs}
        out["encodings"][enc] = rec
    _dump(f"finish_2x{Lx}.json", out, t0)


# ------------------------------------------------------------------------------------------------ blocks
def blocks(Lx):
    import h_ansatz as HA
    import h_circuits as HC
    t0 = time.time()
    out = {"lattice": f"2x{Lx}", "encodings": {}}
    for enc in ("spinnet", "dupflux"):
        b = HC.get_builder(enc, Lx)
        seq = HA.Sector(Lx, 0, eig=False).layer("HPD")
        ang = {"hop": 0.37, "plaq": -0.91, "diag": 0.53}
        ir = b.finish([g for n in seq for g in b.term_ir(n, ang[_kind(n)])])
        open_pair, ks = {}, []
        for nm, qs, _ in ir:
            qs = [int(q) for q in qs]
            if len(qs) == 2:
                pr = tuple(sorted(qs))
                a, c2 = open_pair.get(pr[0]), open_pair.get(pr[1])
                if a is not None and a == c2 and a[0] == pr:
                    ks[a[1]] += 1
                else:
                    ks.append(1)
                    open_pair[pr[0]] = open_pair[pr[1]] = (pr, len(ks) - 1)
            elif len(qs) > 2:
                for q in qs:
                    open_pair.pop(q, None)
        hist = {}
        for k in ks:
            hist[k] = hist.get(k, 0) + 1
        out["encodings"][enc] = {"n_2q": HC.n2q(ir), "n_blocks": len(ks),
                                 "blocks_by_n_2q": {str(k): v for k, v in sorted(hist.items())},
                                 "n_2q_in_blocks_k_ge_2": int(sum(k for k in ks if k >= 2)),
                                 "saving_if_every_block_k_ge_2_became_1": int(sum(k - 1 for k in ks)),
                                 "saving_guaranteed_by_3_gate_bound": int(sum(max(0, k - 3) for k in ks))}
    _dump(f"blocks_2x{Lx}.json", out, t0)


# ------------------------------------------------------------------------------------------------ zeros
def zeros(Lx):
    import hc_zeroscan as ZS
    t0 = time.time()
    out = {"lattice": f"2x{Lx}", "scan_angles": [float(a) for a in ZS.SCAN_ANGLES], "builders": {}}
    for enc in U.ENCODINGS:
        rows = ZS.scan(enc, Lx)
        win = ZS.windows(enc, Lx)
        out["builders"][enc] = {"scan": rows, "windows": win,
                                "terms_with_another_gate_list": [r["term"] for r in rows if r["skeleton_differs_at"]],
                                "terms_changing_at_zero": [r["term"] for r in win if r["changes_at_zero"]]}
    _dump(f"zeros_2x{Lx}.json", out, t0)


# ------------------------------------------------------------------------------------------------ splits
def splits(Lx):
    """Product structure of the B=1 start state on the qubits where its strings differ (every encoding, sign pattern,
    three seeded start angles).  Finest product partition = intersection of all bipartitions across which the state
    is a product (second singular value of the reshaped amplitudes <= SPLIT_TOL); a circuit from |0...0> needs at
    least sum over blocks (|block| - 1) two-qubit gates (each entangled block must be connected by its gates)."""
    import h_circuits as HC
    t0 = time.time()
    out = {"lattice": f"2x{Lx}", "encodings": {}, "split_tol": SPLIT_TOL}
    case = U.get_case("dupflux-start", f"2x{Lx}:B1:start")
    sec = U.sector(Lx, 2)
    for enc in U.ENCODINGS:
        b = HC.get_builder(enc, Lx)
        codes = np.asarray(b.codes, np.int64)[sec.idx]
        recs = []
        for sp_ in case.sign_patterns():
            for k in range(3):
                a = float(np.random.default_rng(SEED + 7000 + 100 * Lx + k).uniform(-np.pi, np.pi))
                v = U.start_vector(Lx, "B1", sp_, a)
                nz = np.flatnonzero(np.abs(v) > 0)
                cw = codes[nz]
                dq = [q for q in range(b.n_wires) if len({(int(c) >> q) & 1 for c in cw}) > 1]
                d = len(dq)
                psi = np.zeros(2 ** d, complex)
                for c, amp in zip(cw, v[nz]):
                    psi[sum((((int(c) >> q) & 1) << i) for i, q in enumerate(dq))] += amp
                prod_cuts = []
                for r in range(1, d // 2 + 1):
                    for S in itertools.combinations(range(d), r):
                        if 2 * r == d and 0 not in S:
                            continue
                        T = [i for i in range(d) if i not in S]
                        m = psi.reshape([2] * d)                   # axis j of the reshape is bit d - 1 - j
                        ax = [d - 1 - i for i in S] + [d - 1 - i for i in T]
                        M = np.transpose(m, ax).reshape(2 ** len(S), 2 ** len(T))
                        sv = np.linalg.svd(M, compute_uv=False)
                        if len(sv) < 2 or sv[1] <= SPLIT_TOL:
                            prod_cuts.append(list(S))
                part = [set(range(d))]
                for S in prod_cuts:
                    nxt = []
                    for blk in part:
                        x, y = blk & set(S), blk - set(S)
                        nxt += [z for z in (x, y) if z]
                    part = nxt
                bound = sum(len(p) - 1 for p in part)
                recs.append({"signs": list(sp_), "a": a, "n_strings": int(len(nz)), "differing_qubits": dq, "d": d,
                             "product_bipartitions": prod_cuts,
                             "finest_product_partition": [sorted(dq[i] for i in p) for p in part],
                             "connectivity_lower_bound_2q": bound})
        out["encodings"][enc] = {"records": recs,
                                 "lower_bound_2q_min_over_records": min(r["connectivity_lower_bound_2q"] for r in recs),
                                 "d_values": sorted({r["d"] for r in recs})}
    _dump(f"splits_2x{Lx}.json", out, t0)


# ------------------------------------------------------------------------------------------------ union contract
def union(Lx):
    """c2x4.reach walk (components of each term's matrix from one reference, read only) against hc_units.reachable_sets
    (components met by the support of the start vector) for the B=1 start and both variants of layer 1: the union over
    the references must equal the HC set before every factor (manual section 3i with the union as contract)."""
    from c2x4 import reach as R                                    # noqa: F401  (path set by h_circuits._c2x4)
    t0 = time.time()
    out = {"lattice": f"2x{Lx}", "rows": []}
    sec = U.sector(Lx, 2)
    for V in U.VARIANTS:
        seg = U.expand_alias(f"start+layer:{V}", Lx, "start")[0]
        case = U.get_case("dupflux-start", f"2x{Lx}:B1:{seg}")
        sp_ = case.sign_patterns()[0]
        hc_sets = U.reachable_sets(Lx, "B1", sp_, case.factors)
        st = U.start_object(Lx, "B1", sp_)
        refs = np.flatnonzero(np.abs(st.u1) + np.abs(st.u2))
        mats = {nm: sec.full_groups[nm][sec.idx][:, sec.idx] for _, nm in case.factors if nm != "diag"}
        labs = {nm: R.components(m) for nm, m in mats.items()}
        per_ref = []
        for r in refs:
            cur = np.array([r])
            sets = [cur]
            for _, nm in case.factors:
                if nm != "diag":
                    cur = np.flatnonzero(np.isin(labs[nm], np.unique(labs[nm][cur])))
                sets.append(cur)
            per_ref.append(sets)
        uni = [np.unique(np.concatenate([s[k] for s in per_ref])) for k in range(len(hc_sets))]
        eq = [bool(np.array_equal(np.sort(a), np.sort(b))) for a, b in zip(uni, hc_sets)]
        out["rows"].append({"case": case.key, "n_references": int(len(refs)),
                            "sizes_hc": [int(len(s)) for s in hc_sets], "sizes_union_c2x4": [int(len(s)) for s in uni],
                            "equal_before_every_factor": all(eq)})
    out["pass"] = all(r["equal_before_every_factor"] for r in out["rows"])
    _dump(f"union_2x{Lx}.json", out, t0)


# ------------------------------------------------------------------------------------------------ check
def _cmp(a, b, path, bad):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in b:
            if k in ("provenance", "wall_s", "exactness_spot_check_pp2_vs_raw"):
                continue
            if k not in a:
                bad.append({"path": f"{path}.{k}", "missing_in_hc": True})
            else:
                _cmp(a[k], b[k], f"{path}.{k}", bad)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            bad.append({"path": path, "hc_len": len(a), "probe_len": len(b)})
        for i, (x, y) in enumerate(zip(a, b)):
            _cmp(x, y, f"{path}[{i}]", bad)
    elif isinstance(a, float) or isinstance(b, float):
        if not (isinstance(a, (int, float)) and isinstance(b, (int, float)) and
                abs(a - b) <= 1e-12 * max(abs(a), abs(b), 1.0)):
            bad.append({"path": path, "hc": a, "probe": b})
    elif a != b:
        bad.append({"path": path, "hc": a, "probe": b})


def check():
    import hc_zeroscan as ZS
    t0 = time.time()
    out = {"compared": {}, "not_in_probe": []}
    ok = True
    for f in sorted(OUT.glob("*_2x*.json")):
        sec, lat = f.stem.rsplit("_", 1)
        mine = json.loads(f.read_text())
        if sec in ("reach", "qubits", "finish", "blocks"):
            pp = PROBE / f"p0_{sec}_{lat}.json"
            if not pp.exists():
                out["not_in_probe"].append(f.stem)
                continue
            bad = []
            _cmp(mine, json.loads(pp.read_text()), "$", bad)
            out["compared"][f.stem] = {"probe": C.rel(pp), "n_mismatch": len(bad), "first": bad[:10]}
            ok &= not bad
        elif sec == "zeros":
            pp = PROBE / f"p1_zero_{lat}.json"
            bad = ZS.compare(mine["builders"]["spinnet"]["windows"], json.loads(pp.read_text())["rows"])
            out["compared"][f.stem] = {"probe": C.rel(pp), "n_mismatch": len(bad), "first": bad[:10]}
            ok &= not bad
        elif sec == "union":
            out["compared"][f.stem] = {"pass": mine["pass"]}
            ok &= mine["pass"]
        else:
            out["not_in_probe"].append(f.stem)
    out["status"] = "PASS" if ok else "FAIL"
    _dump("check.json", out, t0)
    print(f"structure check: {out['status']}", flush=True)
    return 0 if ok else 1


SECTIONS = {"reach": reach, "qubits": qubits, "finish": finish, "blocks": blocks, "zeros": zeros, "splits": splits,
            "union": union}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("section", choices=list(SECTIONS) + ["all", "check"])
    ap.add_argument("--lattices", nargs="*", type=int, default=[3, 4])
    a = ap.parse_args(argv)
    if a.section == "check":
        return check()
    import h_circuits as HC
    HC._c2x4()
    for s in (SECTIONS if a.section == "all" else [a.section]):
        for Lx in a.lattices:
            SECTIONS[s](Lx)
    return 0


if __name__ == "__main__":
    sys.exit(main())
