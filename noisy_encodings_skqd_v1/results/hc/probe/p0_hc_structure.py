"""Planner probe for PLAN-HC-vqe-compression.md (read-only on everything outside results/hc/probe/).

  python results/hc/probe/p0_hc_structure.py <section> [Lx ...]

sections:
  reach    -- reachable-set sizes (sector basis) before every term of an HPD ansatz, layers 1..3, from the VQE starts;
              commutators of all hop/plaquette term pairs (max |[A,B]| on both sectors)
  qubits   -- per-term touched wires, overlaps of consecutive terms, B=1 start: qubits on which the reference codewords differ
  blocks   -- two-qubit gates in runs on one qubit pair in the finished HPD layer
  finish   -- c2x4 finishing pass pp2 on consecutive-term pairs and on the layer (two-qubit counts), spinnet exactness spot check
Feasibility probe only: the numbers shape the plan, they are not HC results."""
import json, os, sys, time
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(STUDY, "src"))
import h_ansatz as HA          # noqa: E402

T0 = time.time()
SEED = 20261203


def dump(name, obj):
    obj["provenance"] = {"command": " ".join(sys.argv), "seed": SEED, "wall_s": time.time() - T0,
                         "git": HA.git_commit(), "cores": sorted(os.sched_getaffinity(0)),
                         "OMP_NUM_THREADS": os.environ.get("OMP_NUM_THREADS")}
    p = os.path.join(HERE, name)
    with open(p + ".tmp", "w") as fh:
        json.dump(obj, fh, indent=1, default=float)
    os.replace(p + ".tmp", p)
    print("wrote", p, "%.1f s" % (time.time() - T0), flush=True)


def reach(Lx):
    from skqd.krylov import dirac_sea, references
    Mo = HA.model(Lx)
    groups = Mo.terms.groups(HA.G2, HA.M)
    names = list(groups)
    hops = [n for n in names if n.startswith("hop")]
    plq = [n for n in names if n.startswith("plaq")]
    out = {"lattice": f"2x{Lx}", "dim_full": int(Mo.basis.dim), "sectors": {}, "commutators": {}}
    comps = {}
    for n in hops + plq:
        g = sp.csr_matrix(groups[n])
        a = (abs(g) + abs(g).T).tocsr()
        a.setdiag(0); a.eliminate_zeros()
        nc, lab = connected_components(a, directed=False)
        size = np.bincount(lab, minlength=nc)
        comps[n] = (lab, size)
    for twoB in (0, 2):
        idx = np.asarray(Mo.basis.sector(twoB), dtype=int)
        starts = [int(dirac_sea(Mo.basis))] if twoB == 0 else [int(r) for r in references(Mo.basis, 2)]
        S = np.zeros(Mo.basis.dim, bool); S[starts] = True
        rows = []
        for layer in (1, 2, 3):
            for n in hops + plq + ["diag"]:
                if n == "diag":
                    rows.append({"layer": layer, "term": n, "reach_before": int(S.sum())}); continue
                lab, size = comps[n]
                insec = np.zeros(len(size), bool); insec[np.unique(lab[idx])] = True
                nontriv = (size > 1) & insec
                touched = np.zeros(len(size), bool); touched[np.unique(lab[S])] = True
                rows.append({"layer": layer, "term": n, "reach_before": int(S.sum()),
                             "blocks_nontrivial_in_sector": int(nontriv.sum()),
                             "blocks_nontrivial_touched": int((nontriv & touched).sum())})
                S = touched[lab]
        out["sectors"][f"2B={twoB}"] = {"dim": int(len(idx)), "starts": starts, "rows": rows,
                                         "reach_before_diag_of_layer": {str(l): int([r["reach_before"] for r in rows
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
    out["commutators"] = {"max_abs_commutator": comm,
                          "commuting_pairs_le_1e-12": sorted(k for k, v in comm.items() if v <= 1e-12),
                          "n_pairs": len(comm)}
    dump(f"p0_reach_2x{Lx}.json", out)


def qubits(Lx):
    import h_circuits as HC
    out = {"lattice": f"2x{Lx}", "encodings": {}}
    for enc in ("dupflux", "spinnet"):
        b = HC.get_builder(enc, Lx)
        sec = HA.Sector(Lx, 2, eig=False)
        seq = sec.layer("HPD")
        sup = {n: HC.touched(b.term_ir(n, 0.37)) for n in seq}
        n2 = {n: HC.n2q(b.term_ir(n, 0.37)) for n in seq}
        pairs = []
        for i, n in enumerate(seq):
            m = seq[(i + 1) % len(seq)]
            pairs.append({"a": n, "b": m, "shared_wires": len(set(sup[n]) & set(sup[m])), "wires_a": len(sup[n]), "wires_b": len(sup[m])})
        refs = [int(r) for r in sec.refs]
        codes = [int(b.codes[r]) for r in refs]
        diff = 0
        for q in range(b.n_data):
            bits = {(c >> q) & 1 for c in codes}
            diff += len(bits) > 1
        out["encodings"][enc] = {"n_data": b.n_data, "n_wires": b.n_wires, "term_wires": {n: len(sup[n]) for n in seq},
                                 "term_n_2q": n2, "consecutive_pairs_HPD_cyclic": pairs,
                                 "b1_start": {"references": refs, "n_components": len(refs), "qubits_on_which_codewords_differ": diff,
                                              "connectivity_lower_bound_2q": diff - 1}}
    dump(f"p0_qubits_2x{Lx}.json", out)


def finish(Lx):
    import h_circuits as HC
    c = HC._c2x4()
    fin = lambda ir: [tuple(g) for g in c["family"].finish({"peephole": "pp2"}, [tuple(g) for g in ir])]
    rng = np.random.default_rng(SEED + Lx)
    out = {"lattice": f"2x{Lx}", "encodings": {}}
    for enc in ("spinnet", "dupflux"):
        b = HC.get_builder(enc, Lx)
        sec0 = HA.Sector(Lx, 0, eig=False)
        seq = sec0.layer("HPD")
        ang = {"hop": float(rng.uniform(-1, 1)), "plaq": float(rng.uniform(-1, 1)), "diag": float(rng.uniform(-1, 1))}
        kind = lambda n: "diag" if n == "diag" else ("hop" if n.startswith("hop") else "plaq")
        tir = {n: b.term_ir(n, ang[kind(n)]) for n in seq}
        single = {n: HC.n2q(fin(tir[n])) for n in seq}
        pairs = []
        for i, n in enumerate(seq):
            m = seq[(i + 1) % len(seq)]
            both = HC.n2q(fin(tir[n] + tir[m]))
            pairs.append({"a": n, "b": m, "raw": HC.n2q(tir[n]) + HC.n2q(tir[m]), "pp2_separately": single[n] + single[m],
                          "pp2_jointly": both, "boundary_gain": single[n] + single[m] - both})
        lay = [g for n in seq for g in tir[n]]
        f1 = fin(lay)
        f2 = fin(lay + lay)
        rec = {"angles": ang, "term_raw": {n: HC.n2q(tir[n]) for n in seq}, "term_pp2": single, "pairs": pairs,
               "layer_raw": HC.n2q(lay), "layer_pp2": HC.n2q(f1), "two_layers_pp2": HC.n2q(f2),
               "gate_hist_layer_raw": HC.gate_hist(lay)}
        if enc == "spinnet" and Lx == 3:
            devs = []
            for twoB in (0, 2):
                sec = HA.Sector(Lx, twoB, eig=False)
                for k in rng.choice(sec.dim, size=6, replace=False):
                    code = int(b.codes[sec.idx[k]])
                    ia, aa, ba, _, _ = HC.simulate_pruned(lay, b.n_wires, 1e-14, init_int=code)
                    ib, ab, bb, _, _ = HC.simulate_pruned(f1, b.n_wires, 1e-14, init_int=code)
                    devs.append({"twoB": twoB, "state": int(k), "max_abs_diff": HC.sparse_diff(ia, aa, ib, ab), "prune_bounds": [ba, bb]})
            rec["exactness_spot_check_pp2_vs_raw"] = {"n_states": len(devs), "max_abs_diff": max(d["max_abs_diff"] for d in devs),
                                                      "max_prune_bound": max(max(d["prune_bounds"]) for d in devs), "states": devs}
        out["encodings"][enc] = rec
        dump(f"p0_finish_2x{Lx}.json", out)


def blocks(Lx):
    """Maximal runs of gates confined to one qubit pair in the finished HPD layer: how many two-qubit gates sit in runs of
    k >= 2 on the same pair (candidates for two-qubit-block fusion: any two-qubit unitary needs at most 3 two-qubit gates)."""
    import h_circuits as HC
    out = {"lattice": f"2x{Lx}", "encodings": {}}
    for enc in ("spinnet", "dupflux"):
        b = HC.get_builder(enc, Lx)
        seq = HA.Sector(Lx, 0, eig=False).layer("HPD")
        ang = {"hop": 0.37, "plaq": -0.91, "diag": 0.53}
        kind = lambda n: "diag" if n == "diag" else ("hop" if n.startswith("hop") else "plaq")
        ir = b.finish([g for n in seq for g in b.term_ir(n, ang[kind(n)])])
        open_pair = {}                      # qubit -> (pair, block id) of the block currently open on that qubit
        ks = []
        for nm, qs, _ in ir:
            qs = [int(q) for q in qs]
            if len(qs) == 2:
                pr = tuple(sorted(qs))
                a, c = open_pair.get(pr[0]), open_pair.get(pr[1])
                if a is not None and a == c and a[0] == pr:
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
        out["encodings"][enc] = {"n_2q": HC.n2q(ir), "n_blocks": len(ks), "blocks_by_n_2q": {str(k): v for k, v in sorted(hist.items())},
                                 "n_2q_in_blocks_k_ge_2": int(sum(k for k in ks if k >= 2)),
                                 "saving_if_every_block_k_ge_2_became_1": int(sum(k - 1 for k in ks)),
                                 "saving_guaranteed_by_3_gate_bound": int(sum(max(0, k - 3) for k in ks))}
    dump(f"p0_blocks_2x{Lx}.json", out)


if __name__ == "__main__":
    sec = sys.argv[1]
    for L in [int(x) for x in sys.argv[2:]] or [3]:
        {"reach": reach, "qubits": qubits, "finish": finish, "blocks": blocks}[sec](L)
