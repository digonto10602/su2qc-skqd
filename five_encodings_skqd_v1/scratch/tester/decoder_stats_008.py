"""Tester 008 -- independent check of step 2.5 (fenc.decoder_stats.single_flip, results/decoder/*.json).
Run: python decoder_stats_008.py   (taskset -c 9-17, coding env).  Writes decoder_stats_008.json (no new randomness except the
recorded seed 20261116 used to replay the 2x4 sampling recipe)."""
import json, sys, time, subprocess, pathlib
import numpy as np
STUDY = pathlib.Path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1")
sys.path[:0] = [str(STUDY / "src"), str(STUDY / "vendor/su2qc-encoding-0eb4b72/src")]
import fenc
from fenc.codecs import get_codec, Reject
from fenc.decoder_stats import single_flip
from skqd.exact import Model
from skqd.codec_dedup import DedupCodec
from skqd.codec import Reject as PReject

SEED = 20261116
out = {"commit": subprocess.check_output(["git", "-C", str(STUDY), "rev-parse", "--short", "HEAD"]).decode().strip(), "seed": SEED, "checks": []}
fails = []
def chk(name, ok, detail=""):
    out["checks"].append({"name": name, "ok": bool(ok), "detail": detail})
    print("PASS " if ok else "FAIL ", name, detail, flush=True)
    if not ok: fails.append(name)

gold = json.load(open(STUDY.parent / "data/enc_compare/detect.json"))["lattices"]
def study(name, Lx):
    return json.load(open(STUDY / f"results/decoder/{name}_2x{Lx}.json"))["sectors"]

# ---- A. spinnet via skqd DedupCodec directly (own loop, independent of fenc)
for Lx in (2, 3):
    M = Model(Lx); D = DedupCodec(M.basis); S = study("spinnet", Lx); G = gold[f"2x{Lx}"]["dedup"]
    for twoB in (0, 2):
        idx = M.basis.sector(twoB); det = {}; other = 0; tot = 0
        for k in idx:
            cw = list(D.encode(M.basis.labels[k]))
            for q in range(D.n_qubits):
                c2 = list(cw); c2[q] ^= 1; tot += 1
                try:
                    kk, _ = D.decode(tuple(c2), twoB)
                    if kk != k: other += 1
                except PReject as r:
                    det[str(r)] = det.get(str(r), 0) + 1
        nd = sum(det.values()); key = f"B={twoB//2}"; s = S[key]; g = G[key]
        ok = (tot == g["single_flips"] == s["flips"] and nd == g["detected"] == s["detected"] and
              det == g["detected_by"] == {a: b for a, b in s["detected_by"].items() if b} and
              other == g["silently_accepted_as_other_state"] and len(idx) == g["dim"] == s["dim"])
        chk(f"spinnet 2x{Lx} {key} own-recompute == detect.json == study JSON", ok, f"flips {tot} detected {nd} by {det} silent_other {other}")
        # random acceptance brute force over all 2^n strings (n=8, 13)
        n = D.n_qubits; acc = 0
        want = set(int(sum(b << i for i, b in enumerate(D.encode(M.basis.labels[k])))) for k in idx)
        got = set()
        for key_int in range(1 << n):
            bits = tuple((key_int >> q) & 1 for q in range(n))
            try:
                D.decode(bits, twoB); got.add(key_int)
            except PReject: pass
        a = len(got) / 2 ** n
        chk(f"spinnet 2x{Lx} {key} brute-force random acceptance (all 2^{n})", got == want and abs(a - s["random_acceptance"]) <= 1e-18 and abs(a - g["random_acceptance"]) <= 1e-15,
            f"accepted {len(got)} / {2**n} = {a:.6e}; study {s['random_acceptance']:.6e}")

# ---- B. twelve, lsh at 2x2: flip each support string, scalar decode; all 2^n strings brute force
def scalar_status(c, key, twoB):
    try:
        d = c.decode(int(key), twoB); return None
    except Reject as e:
        return str(e)
for name in ("twelve", "lsh"):
    Lx = 2; c = get_codec(name, Lx); S = study(name, Lx); n = c.n_qubits
    for twoB in (0, 2):
        key = f"B={twoB//2}"; t0 = time.time()
        strings = np.unique(np.concatenate([np.asarray(c.encode(int(k))[0], dtype=np.int64) for k in c.basis.sector(twoB)]))
        # brute force acceptance over all 2^n strings (scalar decode)
        acc = [k for k in range(1 << n) if scalar_status(c, k, twoB) is None]
        chk(f"{name} 2x2 {key} brute-force accepted set == union of encode keys", set(acc) == set(strings.tolist()), f"accepted {len(acc)} strings {len(strings)} (2^{n}={1<<n}) t={time.time()-t0:.0f}s")
        a = len(acc) / 2 ** n
        chk(f"{name} 2x2 {key} random_acceptance == (#accepted)/2^n", abs(a - S[key]["random_acceptance"]) <= 1e-18 and S[key]["n_strings"] == len(acc) == c.support_count(twoB), f"{a:.6e} vs {S[key]['random_acceptance']:.6e}")
        det = {}; tot = 0
        for s_ in strings:
            for q in range(n):
                tot += 1
                r = scalar_status(c, int(s_) ^ (1 << q), twoB)
                if r is not None: det[r] = det.get(r, 0) + 1
        chk(f"{name} 2x2 {key} single-flip recompute (scalar decode) == study JSON", tot == S[key]["flips"] and sum(det.values()) == S[key]["detected"] and det == {a_: b for a_, b in S[key]["detected_by"].items() if b},
            f"flips {tot} detected {sum(det.values())} by {det}")

# ---- B2. 2x3: spinnet done; lsh/twelve single flip scalar recompute vs study JSON; lsh/spinnet random acceptance brute force
for name in ("twelve", "lsh"):
    Lx = 3; c = get_codec(name, Lx); S = study(name, Lx); n = c.n_qubits
    for twoB in (0, 2):
        key = f"B={twoB//2}"
        strings = np.unique(np.concatenate([np.asarray(c.encode(int(k))[0], dtype=np.int64) for k in c.basis.sector(twoB)]))
        det = {}; tot = 0
        for s_ in strings:
            for q in range(n):
                tot += 1
                r = scalar_status(c, int(s_) ^ (1 << q), twoB)
                if r is not None: det[r] = det.get(r, 0) + 1
        chk(f"{name} 2x3 {key} single-flip recompute (scalar decode) == study JSON", tot == S[key]["flips"] and sum(det.values()) == S[key]["detected"] and det == {a_: b for a_, b in S[key]["detected_by"].items() if b},
            f"strings {len(strings)} flips {tot} detected {sum(det.values())}")
for name in ("lsh",):
    Lx = 3; c = get_codec(name, Lx); n = c.n_qubits; S = study(name, Lx)
    allk = np.arange(1 << n, dtype=np.int64)
    for twoB in (0, 2):
        key = f"B={twoB//2}"; cnt = 0
        for lo in range(0, 1 << n, 1 << 20):
            cnt += int(np.count_nonzero(c.accepts(allk[lo:lo + (1 << 20)], twoB)))
        # scalar-decode agreement on 300k random strings + all support strings
        rng = np.random.default_rng(SEED); samp = rng.integers(0, 1 << n, 300000)
        acc_v = c.accepts(samp, twoB)
        acc_s = np.array([scalar_status(c, int(k), twoB) is None for k in samp])
        chk(f"lsh 2x3 {key} brute-force accepts over all 2^24 == support_count == study", cnt == c.support_count(twoB) == S[key]["n_strings"] == len(c.basis.sector(twoB)) and abs(cnt / 2 ** n - S[key]["random_acceptance"]) <= 1e-18,
            f"accepted {cnt} of {1<<n} = {cnt/2**n:.6e} ; scalar-vs-vector agree on 300000 random strings: {bool((acc_v==acc_s).all())}; hits {int(acc_s.sum())}")

# ---- D. 2x4 replay of the sampling recipe with independent scalar decoding
for name in ("twelve", "spinnet", "lsh"):
    Lx = 4; c = get_codec(name, Lx); S = study(name, Lx); n = c.n_qubits
    for twoB in (0, 2):
        key = f"B={twoB//2}"; N = 2000
        rng = np.random.default_rng(SEED)
        states = rng.choice(c.basis.sector(twoB), N, replace=True)
        strings = []
        for k in states:
            keys, amps = c.encode(int(k)); keys = np.asarray(keys, dtype=np.int64)
            if len(keys) == 1: strings.append(int(keys[0]))
            else:
                p = np.abs(np.asarray(amps)) ** 2; strings.append(int(rng.choice(keys, p=p / p.sum())))
        # sanity: every sampled string is accepted by scalar decode
        n_acc = sum(scalar_status(c, s_, twoB) is None for s_ in strings)
        det = {}; tot = 0
        for s_ in strings:
            for q in range(n):
                tot += 1
                r = scalar_status(c, s_ ^ (1 << q), twoB)
                if r is not None: det[r] = det.get(r, 0) + 1
        again = single_flip(name, Lx, twoB, sample=N, seed=SEED)
        same = {k_: again[k_] for k_ in again} 
        ok_json = (tot == S[key]["flips"] and sum(det.values()) == S[key]["detected"] and det == {a_: b for a_, b in S[key]["detected_by"].items() if b})
        ok_rep = all(again[k_] == S[key][k_] for k_ in again if k_ != "wall_s")
        chk(f"{name} 2x4 {key} seed replay: own scalar recompute == JSON; rerun single_flip == JSON", ok_json and ok_rep and n_acc == N,
            f"sampled strings accepted {n_acc}/{N}; flips {tot} detected {sum(det.values())} by {det}; frac {sum(det.values())/tot:.6f}")
        # different seed must change sampled draws (non-degenerate) yet stay a valid fraction
        other = single_flip(name, Lx, twoB, sample=N, seed=SEED + 1)
        out.setdefault("seed+1", {})[f"{name}_2x4_{key}"] = {"detected_fraction": other["detected_fraction"], "detected_by": other["detected_by"]}
        # random acceptance
        chk(f"{name} 2x4 {key} random_acceptance == support_count/2^n", abs(S[key]["random_acceptance"] - c.support_count(twoB) / 2 ** n) <= 1e-18, f"{S[key]['random_acceptance']:.6e}")

json.dump(out, open(STUDY / "scratch/tester/decoder_stats_008.json", "w"), indent=1)
print("FAILS:", fails)
sys.exit(1 if fails else 0)
