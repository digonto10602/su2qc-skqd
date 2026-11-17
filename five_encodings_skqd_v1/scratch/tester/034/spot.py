"""Tester 034: independent recomputation of grid records (own sampler / subspace / solve; only ks.coarse_states, circuit_rng, codecs used)."""
import json, sys, pathlib, time, hashlib
import numpy as np, scipy.linalg as sla, scipy.sparse.linalg as spl
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
from fenc import ks
from fenc.codecs import Reject, get_codec
from fenc.skqd_run import circuit_rng
from fenc.params import KMAX

def own_record(name, Lx, g2, twoB, shots, seed, force_sparse=None):
    m = ks._mass(g2, None)
    refs, st = ks.coarse_states(Lx, g2, twoB, m, KMAX)
    codec = get_codec(name, Lx)
    labels = codec.basis.labels
    # class table for twelve (own implementation: dict of label groups keyed by (fluxes, occupations))
    if name == "twelve":
        cls = {}
        for k, lab in enumerate(labels):
            cls.setdefault((lab[0], lab[1]), []).append(k)
        classes = list(cls.values())            # insertion order = ascending smallest label
        cls_of = np.empty(len(labels), dtype=int)
        for ci, mem in enumerate(classes):
            cls_of[mem] = ci
    counts = {}
    c = 0
    for r in refs:
        for k in range(1, KMAX + 1):
            psi = st[(r, k)]
            rng = circuit_rng(seed, shots, c); c += 1
            p = np.abs(psi) ** 2; p = p / p.sum()
            draws = rng.multinomial(shots, p)
            if name != "twelve":
                for b in np.nonzero(draws)[0]:
                    key = int(codec.encode(int(b))[0][0]); counts[key] = counts.get(key, 0) + int(draws[b])
            else:
                nC = {}
                for b in np.nonzero(draws)[0]:
                    nC[cls_of[b]] = nC.get(cls_of[b], 0) + int(draws[b])
                for ci in sorted(nC):           # ascending class number = ascending smallest label
                    amp = {}
                    for b in classes[ci]:
                        keys, a = codec.encode(int(b))
                        for kk, aa in zip(keys, a):
                            amp[int(kk)] = amp.get(int(kk), 0) + psi[b] * aa
                    ks_sorted = sorted(amp)
                    q = np.array([abs(amp[s]) ** 2 for s in ks_sorted]); q = q / q.sum()
                    d = rng.multinomial(nC[ci], q)
                    for i in np.nonzero(d)[0]:
                        counts[ks_sorted[i]] = counts.get(ks_sorted[i], 0) + int(d[i])
    idx = set(refs); rej = 0
    for key in counts:
        try:
            d = codec.decode(int(key), twoB)
        except Reject:
            rej += counts[key]; continue
        idx.update(int(i) for i in d.indices)
    idx = np.array(sorted(idx))
    H = ks.model(Lx).H(g2, m)
    hb = H[idx][:, idx]; hb = ((hb + hb.conj().T) / 2).tocsr()
    t0 = time.time()
    sparse = (len(idx) > 4000) if force_sparse is None else force_sparse
    if sparse:
        w, v = spl.eigsh(hb, k=2, which="SA", tol=1e-13, ncv=60, v0=np.random.default_rng(1).standard_normal(len(idx)))
    else:
        w, v = np.linalg.eigh(hb.toarray())
    o = np.argsort(w); w = w[o[:2]]; vec = v[:, o[0]]
    psiR = np.zeros(H.shape[0], complex); psiR[idx] = vec
    rH = np.linalg.norm(H @ psiR - w[0] * psiR)
    ref = ks.reference(Lx, g2, twoB, m)
    return {"size": len(idx), "ER": float(w[0]), "rH": float(rH), "rejected": rej, "route_own": "sparse" if sparse else "dense", "sha": hashlib.sha256(idx.astype("<i8").tobytes()).hexdigest(), "solve_s": time.time() - t0, "E0": ref["E0"] if "E0" in ref else None}

if __name__ == "__main__":
    recs_file, sel = sys.argv[1], sys.argv[2:]
    d = json.load(open(recs_file))
    for r in d["records"]:
        if all(str(r[k]) == v for k, v in (s.split("=") for s in sel)):
            o = own_record(r["name"], r["Lx"], r["g2"], r["twoB"], r["shots"], r["seed"])
            print(json.dumps({"rec": [r["name"], r["Lx"], r["g2"], r["twoB"], r["shots"], r["seed"]], "grid": {"size": r["size"], "ER": r["ER"], "rH": r["rH"], "route": r["route"]}, "own": o,
                              "dER": o["ER"] - r["ER"], "drH_rel": abs(o["rH"] - r["rH"]) / r["rH"], "size_eq": o["size"] == r["size"], "sha_eq": o["sha"] == r["indices_sha256"]}))
