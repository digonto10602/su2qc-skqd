"""Tester 028: independent single-flip loop with NO target sector, codec API only (encode / decode / accepts)."""
import sys, json, time, pathlib
import numpy as np
STUDY = pathlib.Path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1")
sys.path[:0] = [str(STUDY/"vendor/su2qc-encoding-0eb4b72/src"), "/home/digimonk/Projects/su2qc-skqd/src", str(STUDY/"src")]
from fenc.codecs import get_codec
from fenc.codecs.base import Reject
from skqd.exact import Model

res = {}
def run(name, L, full_scalar):
    c = get_codec(name, L); M = Model(L)
    twoBs = sorted(set(int(t) for t in M.basis.twoB))
    n = c.n_qubits
    # support strings per sector from encode() (nonzero amplitude), per basis state
    per = {}
    for k in range(M.basis.dim):
        keys, amps = c.encode(int(k))
        for key, a in zip(np.asarray(keys).tolist(), np.asarray(amps)):
            if abs(a) > 1e-14:
                per.setdefault(int(M.basis.twoB[k]), set()).add(int(key))
    allsup = set().union(*per.values())
    row = {"n_qubits": n, "basis_sectors": twoBs, "dim": int(M.basis.dim),
           "support_per_sector": {t: len(s) for t, s in per.items()}, "support_union": len(allsup),
           "sectors_overlap": sum(len(s) for s in per.values()) != len(allsup)}
    # accepted strings of the NO-sector decoder
    if n <= 24:
        acc = 0
        for lo in range(0, 2**n, 2**20):
            ks = np.arange(lo, min(lo+2**20, 2**n), dtype=np.int64)
            acc += int(np.count_nonzero(c.accepts(ks, None)))
        row["accepted_bruteforce_all_strings"] = acc
        row["random_acceptance_brute"] = acc / 2**n
    else:
        row["accepted_bruteforce_all_strings"] = None
    row["random_acceptance_support_union"] = len(allsup) / 2**n
    row["random_acceptance_sum_support_count"] = sum(c.support_count(t) for t in twoBs) / 2**n
    row["support_count_per_sector"] = {t: int(c.support_count(t)) for t in twoBs}
    # flips
    row["flips"] = {}
    for t in (0, 2):
        strings = sorted(per[t])
        nflip = len(strings) * n
        und = 0; und_ex = []
        t0 = time.time()
        if full_scalar:
            for s in strings:
                for q in range(n):
                    try:
                        c.decode(s ^ (1 << q), None); und += 1
                        if len(und_ex) < 3: und_ex.append((s, q))
                    except Reject:
                        pass
            method = "scalar decode(key, None)"
        else:
            arr = np.array(strings, dtype=np.int64)
            fl = (arr[:, None] ^ (np.int64(1) << np.arange(n, dtype=np.int64))[None, :]).reshape(-1)
            acc = c.accepts(fl, None)
            und = int(np.count_nonzero(acc)); method = "vectorised accepts(keys, None)"
            idx = np.flatnonzero(acc)[:3]; und_ex = [(int(fl[i]),) for i in idx]
            # cross-check the vectorised path with the scalar decoder on a seeded subset of 20000 flips
            rng = np.random.default_rng(28)
            sub = rng.choice(len(fl), size=min(20000, len(fl)), replace=False)
            mism = 0
            for i in sub:
                try: c.decode(int(fl[i]), None); a = True
                except Reject: a = False
                mism += int(a != bool(acc[i]))
            row.setdefault("cross_check_mismatches", {})[t] = (int(mism), int(len(sub)))
        row["flips"][t] = {"strings": len(strings), "flips": nflip, "undetected": und, "detected": nflip-und,
                           "detected_fraction": (nflip-und)/nflip, "method": method, "undetected_examples": und_ex,
                           "wall_s": round(time.time()-t0, 2)}
    res[f"{name}_2x{L}"] = row
    print(name, L, json.dumps(row, default=str), flush=True)

for name, L, scalar in [("twelve",2,True),("lsh",2,True),("spinnet",2,True),("lsh",3,True),("spinnet",3,True),("twelve",3,False)]:
    run(name, L, scalar)
json.dump(res, open(STUDY/"scratch/tester/028/indep.json","w"), indent=1, default=str)
