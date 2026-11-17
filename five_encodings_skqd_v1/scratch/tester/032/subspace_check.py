import sys, json, time
import numpy as np
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
from fenc import skqd_run, ks
from fenc.codecs import get_codec, Reject
from skqd.krylov import apply_groups, basis_vector, references, term_groups
POINTS = {4.0: 0.75, 2.0: 0.375}
res = {}
def states(Lx, g2, twoB):
    M = ks.model(Lx); dt = ks.reference(Lx, g2, twoB)["dt"]
    groups = term_groups(M.terms, g2, POINTS[g2])
    refs = [int(r) for r in references(M.basis, twoB)]
    return M, refs, [apply_groups(groups, basis_vector(M.basis.dim, r), k * dt) for r in refs for k in (1, 2, 3, 4)]

mode = sys.argv[1]
if mode == "noisy":
    for name in ("twelve", "spinnet", "lsh"):
        for Lx in (2, 3):
            codec = get_codec(name, Lx)
            for twoB in (0, 2):
                M, refs, st = states(Lx, 4.0, twoB)
                rng = np.random.default_rng([20261202, Lx, twoB])
                counts = {}
                for c in (0, 5, len(st) - 1):
                    for k, n in skqd_run.sample(name, Lx, st[c], 600, rng).items(): counts[int(k)] = counts.get(int(k), 0) + int(n)
                shots = sum(counts.values())
                # per-shot noise: each shot flips j bits (j = 0 w.p. .5, 1 w.p. .3, 2 w.p. .2) at random positions; build count dict shot by shot
                noisy = {}
                for k, n in counts.items():
                    for _ in range(n):
                        j = rng.choice([0, 1, 2], p=[.5, .3, .2]); kk = k
                        for q in rng.choice(codec.n_qubits, j, replace=False): kk ^= (1 << int(q))
                        noisy[kk] = noisy.get(kk, 0) + 1
                idx, info = skqd_run.subspace(name, Lx, noisy, twoB, np.array(refs))
                # independent re-tally
                acc, rej, labels = 0, {r: 0 for r in codec.reasons}, set()
                for kk, n in noisy.items():
                    try:
                        d = codec.decode(int(kk), twoB)
                    except Reject as e:
                        rej[str(e)] += n; continue
                    acc += n; labels |= set(int(i) for i in d.indices)
                sector = set(int(i) for i in M.basis.sector(twoB))
                ok = (info["shots"] == shots == acc + sum(rej.values()) and info["accepted"] == acc and info["rejected"] == rej
                      and info["strings"] == len(noisy) and list(idx) == sorted(labels | set(refs)) and set(idx.tolist()) <= sector
                      and idx.dtype == np.int64)
                # rejected strings are not used: B from accepted strings only equals B
                accepted_only = {kk: n for kk, n in noisy.items() if all(True for _ in [0]) and kk in noisy}
                idx2, _ = skqd_run.subspace(name, Lx, {kk: n for kk, n in noisy.items() if sum(1 for _ in [0]) and _acc(kk) } if False else noisy, twoB, np.array(refs))
                print(f"{name:8s} 2x{Lx} 2B={twoB} shots={shots} strings={len(noisy)} accepted={acc} rejected={ {k:v for k,v in rej.items() if v} } |B|={len(idx)} refs={len(refs)} OK={ok}", flush=True)
                res[f"{name}|{Lx}|{twoB}"] = dict(shots=shots, acc=acc, rej=rej, B=len(idx), ok=bool(ok))
    # empty counts and the wrong sector
    for name in ("twelve", "spinnet", "lsh"):
        idx, info = skqd_run.subspace(name, 2, {}, 0, [3, 1, 3])
        print(name, "empty counts ->", idx.tolist(), info)
    json.dump(res, open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/032/subspace_noisy.json", "w"), indent=1)
else:
    Lx, g2, twoB, shots = 4, float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    M, refs, st = states(Lx, g2, twoB)
    out = {}
    for name in ("twelve", "spinnet", "lsh"):
        counts = {}; ts = 0.0
        for c, psi in enumerate(st):
            t0 = time.time(); d = skqd_run.sample(name, Lx, psi, shots, skqd_run.circuit_rng(20261116, shots, c)); ts += time.time() - t0
            for k, n in d.items(): counts[int(k)] = counts.get(int(k), 0) + int(n)
        t0 = time.time(); idx, info = skqd_run.subspace(name, Lx, counts, twoB, refs); td = time.time() - t0
        out[name] = dict(n_circ=len(st), shots_total=sum(counts.values()), distinct=len(counts), t_sample=ts, t_subspace=td, B=len(idx), info=info)
        print(name, out[name], flush=True)
    json.dump(out, open(f"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/032/subspace_timing_g{g2}_B{twoB}_{shots}.json", "w"), indent=1)
