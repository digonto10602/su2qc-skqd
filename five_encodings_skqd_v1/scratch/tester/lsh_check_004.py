"""Tester 004: independent physics check of the LSH codec (own implementation of METHODS section 6; does not call the codec's rules)."""
import itertools, json, subprocess, sys, time
import numpy as np
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
from fenc.codecs import get_codec, Reject
import fenc.ks as ks

SEED = 20261116
out = {"seed": SEED, "commit": subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd="/home/digimonk/Projects/su2qc-skqd").decode().strip()}

def NLR(nl, ni, no):
    return nl + no * (1 - ni), nl + ni * (1 - no)

def site_regs(kind):
    """all site registers as dict: bits tuple -> (flux tuple of the physical ends, n, iota, valid_site, NL, Nv) -- own implementation."""
    res = {}
    if kind == 2:
        for b in itertools.product((0, 1), repeat=3):
            NL, NR = NLR(*b)
            res[b] = dict(flux=(NL, NR), n=b[1] + b[2], iota=0, agl_v=True)
    else:
        for b in itertools.product((0, 1), repeat=6):
            l12, l2v, lv1 = b[:3]
            NL, NR = NLR(*b[3:])
            N1, N2, Nv = lv1 + l12, l12 + l2v, l2v + lv1
            res[b] = dict(flux=(N1, N2, NR), n=b[4] + b[5], iota=int(Nv == 2), agl_v=(Nv == NL))
    return res

for Lx in (2, 3, 4):
    c = get_codec("lsh", Lx); M = ks.model(Lx); B = M.basis; lat = B.lat; ends = lat.ends()
    R = {}
    # --- (a) quantum numbers per site: all labels (Lx=2,3), sample >=2000 (Lx=4)
    regs = {2: site_regs(2), 3: site_regs(3)}
    assert all([l for l, _ in ends[s]] == sorted(l for l, _ in ends[s]) for s in range(lat.n_sites))
    idx = np.arange(B.dim) if Lx < 4 else np.random.default_rng(SEED).choice(B.dim, size=3000, replace=False)
    n_bad = 0; n_nonunique = 0; n_agl_bad = 0; n_virt_bad = 0
    for k in idx:
        j2, n, iota = B.labels[int(k)]
        key = int(c.encode(int(k))[0][0])
        assert 0 <= key < 1 << c.n_qubits
        flux_by_link = {}
        for s in range(lat.n_sites):
            kind = len(ends[s]); o = c.layout()["sites"][s]["qubits"]
            qs = list(o.values())
            bits = tuple((key >> q) & 1 for q in qs)
            assert qs == list(range(qs[0], qs[0] + len(qs)))           # layout contiguous, in the METHODS order
            f = tuple(int(j2[l]) for l, _ in ends[s])
            # solutions: registers whose derived quantum numbers equal the basis label's
            sols = [bb for bb, v in regs[kind].items() if v["flux"] == f and v["n"] == n[s] and v["agl_v"] and v["iota"] == (iota[s] if kind == 3 else 0)]
            if bits not in sols: n_bad += 1
            if len(sols) != 1: n_nonunique += 1
            v = regs[kind][bits]
            if not v["agl_v"]: n_virt_bad += 1
            for (l, _), ff in zip(ends[s], v["flux"]): flux_by_link.setdefault(l, []).append(ff)
        for l, (a, b2) in flux_by_link.items():
            if a != b2 or a != j2[l]: n_agl_bad += 1
        # vacuum offset: 2B
    R.update(n_labels_checked=int(len(idx)), n_site_mismatch=n_bad, n_nonunique_solutions=n_nonunique, n_agl_link_violations=n_agl_bad, n_virtual_violations=n_virt_bad)
    # --- (b) combinatorial count of rules-accepted strings (own transfer sum over link fluxes), by 2B
    nlinks = lat.n_links
    cnt = {2: {}, 3: {}}
    for kind in (2, 3):
        for b, v in regs[kind].items():
            if v["agl_v"] and all(x <= 1 for x in v["flux"]):
                cnt[kind].setdefault((v["flux"], v["n"]), 0); cnt[kind][(v["flux"], v["n"])] += 1
    tot = {}
    for lf in itertools.product((0, 1), repeat=nlinks):
        poly = {0: 1}
        for s in range(lat.n_sites):
            f = tuple(lf[l] for l, _ in ends[s]); kind = len(ends[s])
            new = {}
            for (ff, n), m in cnt[kind].items():
                if ff == f:
                    for t, w in poly.items():
                        key2 = t + n - c.n_vac[s]; new[key2] = new.get(key2, 0) + w * m
            poly = new
            if not poly: break
        for t, w in poly.items(): tot[t] = tot.get(t, 0) + w
    tot_all = sum(tot.values())
    basis_by_B = {int(t): int((B.twoB == t).sum()) for t in np.unique(B.twoB)}
    R.update(rules_accepted_total=int(tot_all), rules_accepted_by_twoB={str(k): int(v) for k, v in sorted(tot.items())}, basis_dim=int(B.dim), basis_by_twoB={str(k): v for k, v in sorted(basis_by_B.items())},
             counts_equal_by_sector=(tot == basis_by_B), n_codewords_distinct=int(len(np.unique(c._codes))))
    # --- (c) single flips of encoded labels
    if Lx <= 3:
        codes = c._codes
        nflip_acc = 0; byr = {}
        for q in range(c.n_qubits):
            fl = codes ^ (1 << q)
            cl = c.classify(fl)
            nflip_acc += int((cl == 0).sum())
            for r in cl[cl > 0]: byr[int(r)] = byr.get(int(r), 0) + 1
        R.update(single_flips=int(len(codes) * c.n_qubits), single_flips_accepted=nflip_acc, detected_fraction=1 - nflip_acc / (len(codes) * c.n_qubits), reasons=byr)
        # with sector target, flips of the sector's codewords
        nacc_t = 0
        for t in (0, 2):
            sel = codes[B.sector(t)] if hasattr(B, "sector") else codes[B.twoB == t]
            for q in range(c.n_qubits):
                nacc_t += int(c.accepts(sel ^ (1 << q), t).sum())
        R["single_flips_accepted_with_sector_target"] = nacc_t
    # --- (d) random strings, accepts == rules_accept & is-codeword; plus structured rules-accepted non-codewords
    rng = np.random.default_rng(SEED + Lx)
    N = 10**6 if Lx == 4 else 2 * 10**5
    keys = rng.integers(0, 1 << c.n_qubits, N, dtype=np.int64)
    cw = set(c._codes.tolist())
    def check(keys, tag):
        ra = c.rules_accept(keys); ac = c.accepts(keys); iscw = np.array([int(k) in cw for k in keys.tolist()])
        # own rules on the keys
        own = np.zeros(len(keys), bool)
        for i, key in enumerate(keys.tolist()):
            ok = True; fb = {}
            for s in range(lat.n_sites):
                q = list(c.layout()["sites"][s]["qubits"].values())
                v = regs[len(ends[s])][tuple((key >> x) & 1 for x in q)]
                if not v["agl_v"] or any(x > 1 for x in v["flux"]): ok = False; break
                for (l, _), ff in zip(ends[s], v["flux"]): fb.setdefault(l, []).append(ff)
            own[i] = ok and all(a == b2 for a, b2 in fb.values())
        return dict(n=len(keys), n_rules=int(ra.sum()), n_accepts=int(ac.sum()), n_codeword=int(iscw.sum()),
                    accepts_eq_rules_and_cw=bool(np.array_equal(ac, ra & iscw)), rules_not_codeword=int((ra & ~iscw).sum()), codeword_not_rules=int((iscw & ~ra).sum()),
                    codec_rules_eq_own_rules=bool(np.array_equal(ra, own)))
    R["random"] = check(keys[: 10**6 if Lx == 4 else N], "uniform")
    # structured: random link-flux config, random valid register per site (rules-accepted by construction)
    per = {kind: {} for kind in (2, 3)}
    for kind in (2, 3):
        for b, v in regs[kind].items():
            if v["agl_v"] and all(x <= 1 for x in v["flux"]): per[kind].setdefault(v["flux"], []).append(b)
    skeys = []
    for _ in range(200000 if Lx == 4 else 20000):
        lf = rng.integers(0, 2, nlinks); key = 0; ok = True
        for s in range(lat.n_sites):
            f = tuple(int(lf[l]) for l, _ in ends[s]); L = per[len(ends[s])].get(f)
            if not L: ok = False; break
            b = L[rng.integers(len(L))]; o = c.offset[s]
            for i, x in enumerate(b): key |= x << (o + i)
        if ok: skeys.append(key)
    R["structured_rules_accepted"] = check(np.array(skeys, dtype=np.int64), "structured")
    out[f"2x{Lx}"] = R
    print(Lx, json.dumps(R, indent=1))
json.dump(out, open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/lsh_check_004.json", "w"), indent=1)
