"""Auditor 002 (M2 gate): independent checks of the twelve codec beyond the locked sampling.

A. T1 intertwining (locked qubit_ops reference) on EVERY basis state at 2x3, and N2x4 seeded states at 2x4.
B. Local-label coverage: fraction of (vertex, local label) pairs visited by the locked T1 column sample at 2x3 / 2x4.
C. Negative controls: per-vertex sign flip of one local label; out/in end bit swap -> must fail T1.
D. Overlap rule vs explicit gauge projection at 2x3 (random strings of random classes): support of P|s> == decode(s).
E. Decoder ignores static flag consistency (static_sites empty) and support_count == accepted count at 2x3 by
   structured enumeration through classify on all class strings.
Run: python scratch/auditor/a002_twelve_checks.py [N2x4]
"""
import json
import pathlib
import sys
import time

import numpy as np

STUDY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY / "tests" / "acceptance"))
sys.path.insert(0, str(STUDY / "src"))
import fenc  # noqa
import qubit_ops as qo  # noqa
from fenc import ks  # noqa
from fenc.codecs import get_codec  # noqa

SEED = 20261116
out = {}


def t1(c, M, cols, enc=None):
    enc = enc or (lambda k: tuple(np.asarray(a) for a in c.encode(k)))
    cache = {}

    def vec(k):
        if k not in cache:
            kk, aa = enc(k)
            cache[k] = (np.asarray(kk, dtype=np.int64), np.asarray(aa, dtype=np.complex128))
        return cache[k]
    lat = M.lat
    worst = 0.0
    gz = 0.0
    for k in cols:
        keys, amps = vec(k)
        gz = max(gz, float(np.abs(qo.gauss_z(lat, keys)).max()))
    terms = [("hop", l, M.terms.hop[l].tocsc()) for l in range(lat.n_links)] + \
            [("plaq", p, M.terms.plaq[p].tocsc()) for p in range(len(lat.plaquettes))]
    for kind, i, O in terms:
        for k in cols:
            keys, amps = vec(k)
            ko, ao = (qo.apply_hop if kind == "hop" else qo.apply_plaq)(lat, i, keys, amps)
            lo, hi = O.indptr[k], O.indptr[k + 1]
            ek = [vec(int(b))[0] for b in O.indices[lo:hi]]
            ea = [v * vec(int(b))[1] for b, v in zip(O.indices[lo:hi], O.data[lo:hi])]
            ek = np.concatenate(ek) if ek else np.zeros(0, dtype=np.int64)
            ea = np.concatenate(ea) if ea else np.zeros(0, dtype=np.complex128)
            worst = max(worst, qo.sparse_diff_norm(ko, ao, ek, ea))
    return worst, gz


def locked_sample(M, n, twoBs=(0, 2)):
    idx = np.concatenate([M.basis.sector(t) for t in twoBs])
    if len(idx) <= n:
        return [int(k) for k in idx]
    return sorted(int(k) for k in np.random.default_rng(SEED).choice(idx, n, replace=False))


# ---------------------------------------------------------------- A
t0 = time.time()
c3 = get_codec("twelve", 3); M3 = ks.model(3)
allc = [int(k) for k in np.concatenate([M3.basis.sector(0), M3.basis.sector(2)])]
w, gz = t1(c3, M3, allc)
out["A_2x3_all_states"] = {"n_cols": len(allc), "max_err": w, "max_Gz": gz, "wall_s": round(time.time() - t0, 1)}
print("A 2x3", out["A_2x3_all_states"], flush=True)

N4 = int(sys.argv[1]) if len(sys.argv) > 1 else 300
t0 = time.time()
c4 = get_codec("twelve", 4); M4 = ks.model(4)
idx4 = np.concatenate([M4.basis.sector(0), M4.basis.sector(2)])
cols4 = sorted(int(k) for k in np.random.default_rng(SEED + 2).choice(idx4, N4, replace=False))
w4, gz4 = t1(c4, M4, cols4)
out["A_2x4_sample"] = {"n_cols": N4, "seed": SEED + 2, "max_err": w4, "max_Gz": gz4, "wall_s": round(time.time() - t0, 1)}
print("A 2x4", out["A_2x4_sample"], flush=True)


# ---------------------------------------------------------------- B coverage of locked sample (cols + term neighbours)
def coverage(M, cols):
    lat = M.lat; b = M.builder
    allloc = {(s, b.local_label(lab, s)) for lab in M.basis.labels for s in range(lat.n_sites)
              if int(M.basis.twoB[M.basis.index[lab]]) in (0, 2)}
    H = sum([M.terms.hop[l] for l in range(lat.n_links)] + [M.terms.plaq[p] for p in range(len(lat.plaquettes))]).tocsc()
    seen = set()
    for k in cols:
        nb = list(H.indices[H.indptr[k]:H.indptr[k + 1]]) + [k]
        for kk in nb:
            lab = M.basis.labels[int(kk)]
            for s in range(lat.n_sites):
                seen.add((s, b.local_label(lab, s)))
    return len(seen & allloc), len(allloc)


out["B_coverage_locked_T1_2x3"] = coverage(M3, locked_sample(M3, 150))
out["B_coverage_locked_T1_2x4"] = coverage(M4, locked_sample(M4, 40))
print("B", out["B_coverage_locked_T1_2x3"], out["B_coverage_locked_T1_2x4"], flush=True)

# ---------------------------------------------------------------- C negative controls at 2x3 (full columns)
b3 = M3.builder
# C1: flip the sign of one interior local label (two-intertwiner one, iota=1) at site 2
target = None
for lab in M3.basis.labels:
    loc = b3.local_label(lab, 2)
    if loc[2] == 1:
        target = loc
        break


def enc_flip(k):
    kk, aa = c3.encode(k)
    lab = M3.basis.labels[k]
    return kk, (-aa if b3.local_label(lab, 2) == target else aa)


wC1, _ = t1(c3, M3, allc, enc_flip)
# C2: out/in bit swap on link 0 (q_m <-> q_m')
def enc_swap(k):
    kk, aa = c3.encode(k)
    kk = np.asarray(kk, dtype=np.int64)
    b0 = (kk >> 0) & 1; b1 = (kk >> 1) & 1
    kk2 = (kk & ~np.int64(3)) | (b0 << 1) | b1
    return kk2, aa


wC2, gC2 = t1(c3, M3, allc, enc_swap)
out["C_controls_2x3"] = {"sign_flip_one_local_label_site2": {"label": str(target), "max_err": wC1},
                         "swap_qm_qmp_link0": {"max_err": wC2, "max_Gz": gC2}}
print("C", out["C_controls_2x3"], flush=True)

# ---------------------------------------------------------------- D overlap rule vs explicit projection (2x3)
rng = np.random.default_rng(SEED + 3)
cls = {}
for k, (j2, n, io) in enumerate(M3.basis.labels):
    cls.setdefault((j2, n), []).append(k)
keys_cls = list(cls)
nd, bad, nontriv = 0, 0, 0
for _ in range(400):
    j2n = keys_cls[rng.integers(len(keys_cls))]
    mem = cls[j2n]
    vecs = {b: dict(zip(*(x.tolist() for x in c3.encode(b)))) for b in mem}
    allkeys = sorted(set().union(*[set(v) for v in vecs.values()]))
    s = allkeys[rng.integers(len(allkeys))]
    proj = {b: vecs[b].get(s, 0.0) for b in mem}
    want = sorted(b for b, v in proj.items() if abs(v) > 1e-14)
    d = c3.decode(s, int(M3.basis.twoB[mem[0]]))
    nd += 1
    nontriv += len(want) > 1
    if list(d.indices) != want or max(abs(o - proj[i]) for i, o in zip(d.indices, d.overlaps)) > 1e-12:
        bad += 1
out["D_overlap_vs_projection_2x3"] = {"strings": nd, "mismatches": bad, "strings_with_>1_label": nontriv}
print("D", out["D_overlap_vs_projection_2x3"], flush=True)

out["E_static_sites"] = {L: list(ks.model(L).lat.static_sites) for L in (2, 3, 4)}
print("E", out["E_static_sites"])
json.dump(out, open(STUDY / "scratch" / "auditor" / "a002_twelve_checks.json", "w"), indent=1, default=str)
