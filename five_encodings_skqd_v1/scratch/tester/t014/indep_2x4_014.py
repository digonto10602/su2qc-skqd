"""Tester 014: independent 2x4 exhaustive single-flip detection.
spinnet: skqd.codec_dedup.DedupCodec directly (encode label -> bits, flip each of the 18 bits, scalar decode(bits, twoB)).
LSH: (a) membership of the flipped string in the codeword set of the sector (unit codec: accepted == codeword), codewords from
my own encoder written here from the RS20 rules in lsh.py docstring (flux -> bits), (b) my own vectorised rule decoder
(site, agl_virtual, agl_link, sector, label lookup) using only the lattice/basis of skqd."""
import json, subprocess, sys, itertools, time
import numpy as np
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/src")
from skqd.exact import Model
from skqd.codec import Reject
from skqd.codec_dedup import DedupCodec
M = Model(4); B = M.basis; lat = B.lat; ends = lat.ends()
out = {"commit": subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd="/home/digimonk/Projects/su2qc-skqd").decode().strip()}

# ---------------- spinnet via DedupCodec
dc = DedupCodec(B)
for twoB in (0, 2):
    idx = B.sector(twoB); nq = dc.n_qubits; det = 0; fl = 0; by = {}
    for k in idx:
        w = dc.encode(B.labels[int(k)])
        # sanity: codeword decodes to its own state
        assert dc.decode(w, twoB)[0] == int(k)
        for q in range(nq):
            v = list(w); v[q] ^= 1; fl += 1
            try:
                dc.decode(tuple(v), twoB)
            except Reject as e:
                det += 1; by[str(e)] = by.get(str(e), 0) + 1
    out[f"spinnet_B{twoB//2}"] = dict(strings=len(idx), flips=fl, detected=det, fraction=det / fl, by=by, nq=nq)
    print("spinnet", twoB, out[f"spinnet_B{twoB//2}"], flush=True)

# ---------------- LSH: own implementation
def NLR(nl, ni, no): return nl + no * (1 - ni), nl + ni * (1 - no)
nsites = lat.n_sites
kinds = [len(ends[s]) for s in range(nsites)]
assert set(kinds) <= {2, 3}
off = []; o = 0
for s in range(nsites): off.append(o); o += 3 if kinds[s] == 2 else 6
NQ = o; out["lsh_nq"] = NQ
nvac = [lat.n_vac(s) for s in range(nsites)]
def matter(NL, NR, n):
    if n in (0, 2): assert NL == NR; return (NL, n // 2, n // 2)
    return {(0, 1): (0, 1, 0), (1, 0): (0, 0, 1), (2, 1): (1, 0, 1)}[(NL, NR)]
def enc(label):
    j2, n, iota = label; bits = []
    for s in range(nsites):
        f = [int(j2[l]) for l, _ in ends[s]]
        if kinds[s] == 2: bits += list(matter(f[0], f[1], n[s]))
        else:
            if f[0] != f[1]: Nv = 1
            elif f[0] == 0: Nv = 0
            else: Nv = 2 * int(iota[s]) if (f[2] == 1 and n[s] == 1) else 0
            bits += [(f[0] + f[1] - Nv) // 2, (f[1] + Nv - f[0]) // 2, (Nv + f[0] - f[1]) // 2]
            bits += list(matter(Nv, f[2], n[s]))
    return sum(b << q for q, b in enumerate(bits))
cw_all = np.array([enc(l) for l in B.labels], dtype=np.int64)
assert len(np.unique(cw_all)) == len(cw_all)
def own_decode(key, twoB):
    """returns reason or None (accepted)"""
    b = lambda q: (key >> q) & 1
    n = []; iota = []; seen = {}
    for s in range(nsites):
        o = off[s]
        if kinds[s] == 2:
            NL, NR = NLR(b(o), b(o+1), b(o+2))
            if NL > 1 or NR > 1: return "site"
            fl, io = (NL, NR), 0
            nn = b(o+1) + b(o+2)
        else:
            l12, l2v, lv1 = b(o), b(o+1), b(o+2)
            NL, NR = NLR(b(o+3), b(o+4), b(o+5))
            N1, N2, Nv = lv1 + l12, l12 + l2v, l2v + lv1
            if N1 > 1 or N2 > 1 or NR > 1: return "site"
            if Nv != NL: return "agl_virtual"
            fl, io = (N1, N2, NR), int(Nv == 2); nn = b(o+4) + b(o+5)
        n.append(nn); iota.append(io)
        for (l, _), f in zip(ends[s], fl): seen.setdefault(l, []).append(f)
    for l in range(lat.n_links):
        if seen[l][0] != seen[l][1]: return "agl_link"
    if sum(n[s] - nvac[s] for s in range(nsites)) != twoB: return "sector"
    if (tuple(seen[l][0] for l in range(lat.n_links)), tuple(n), tuple(iota)) not in B.index: return "unknown"
    return None
bits_arr = (np.int64(1) << np.arange(NQ, dtype=np.int64))
for twoB in (0, 2):
    idx = B.sector(twoB); cws = cw_all[idx]; cwset = np.sort(cws)
    flips = (cws[:, None] ^ bits_arr[None, :]).reshape(-1)
    pos = np.searchsorted(cwset, flips); pos[pos == len(cwset)] = 0
    member = cwset[pos] == flips          # accepted iff codeword of the sector
    # own rule decoder on all flips (python loop) + on codewords (all accepted)
    acc_rule = 0; by = {}
    for key in flips.tolist():
        r = own_decode(key, twoB)
        if r is None: acc_rule += 1
        else: by[r] = by.get(r, 0) + 1
    for key in cws[:500].tolist(): assert own_decode(key, twoB) is None
    res = dict(strings=len(idx), flips=int(len(flips)), detected_membership=int(len(flips) - member.sum()),
               detected_rules=int(len(flips) - acc_rule), fraction_membership=float(1 - member.mean()),
               fraction_rules=float(1 - acc_rule / len(flips)), by=by)
    out[f"lsh_B{twoB//2}"] = res; print("lsh", twoB, res, flush=True)
json.dump(out, open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/t014/indep_2x4_014.json", "w"), indent=1)
