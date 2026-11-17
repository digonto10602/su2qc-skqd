import sys, json, numpy as np
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import fenc
from fenc.decoder_stats import single_flip
from fenc.codecs import get_codec
out = {}
for twoB in (0, 2):
    s = single_flip("twelve", 4, twoB, sample=2000, seed=20261116)
    c = get_codec("twelve", 4); nq = c.n_qubits
    # my own recomputation: same RNG protocol (uniform state, then Born string), then scalar decode of each flip
    rng = np.random.default_rng(20261116)
    states = rng.choice(c.basis.sector(twoB), 2000, replace=True)
    strings = []
    for k in states:
        keys, amps = c.encode(int(k)); keys = np.asarray(keys, dtype=np.int64)
        if len(keys) == 1: strings.append(int(keys[0]))
        else:
            p = np.abs(np.asarray(amps)) ** 2; strings.append(int(rng.choice(keys, p=p / p.sum())))
    per = []
    sub = strings[:200]
    from fenc.codecs import Reject
    nrej_scalar = 0; ntot_scalar = 0
    for st in sub:   # scalar decode on 200 strings as an independent cross-check of classify
        for q in range(nq):
            ntot_scalar += 1
            try: c.decode(st ^ (1 << q), twoB)
            except Reject: nrej_scalar += 1
    p_hat = s["detected"] / s["flips"]
    # hand formula for the string-level stderr, with per-string detected fractions d_i from classify
    bits = np.int64(1) << np.arange(nq, dtype=np.int64)
    arr = np.array(strings, dtype=np.int64)
    flips = (arr[:, None] ^ bits[None, :])
    d = np.array([np.count_nonzero(c.classify(flips[i], twoB)) / nq for i in range(2000)])
    se_hand = d.std(ddof=1) / np.sqrt(2000)
    # by-reason hand stderr for each reason
    byse = {}
    codes = np.array([c.classify(flips[i], twoB) for i in range(2000)])
    for i, r in enumerate(c.reasons, start=1):
        di = (codes == i).mean(axis=1); byse[r] = (float(di.mean()), float(di.std(ddof=1) / np.sqrt(2000)), s["detected_by_stderr"][r], s["detected_by_fraction"][r])
    out[f"B{twoB//2}"] = dict(mode=s["mode"], n_qubits=nq, strings=s["strings_tested"], flips=s["flips"], detected=s["detected"],
        fraction=s["detected_fraction"], stderr=s["detected_fraction_stderr"], stderr_binomial=s["detected_fraction_stderr_binomial"],
        mean_d=float(d.mean()), se_hand=float(se_hand), scalar200=(nrej_scalar, ntot_scalar), by=byse, seed=s["seed"], sample=s["sample"],
        distinct_strings=int(len(np.unique(arr))))
    print(twoB, json.dumps(out[f"B{twoB//2}"], indent=1), flush=True)
json.dump(out, open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/t014/twelve_stderr_014.json", "w"), indent=1)
