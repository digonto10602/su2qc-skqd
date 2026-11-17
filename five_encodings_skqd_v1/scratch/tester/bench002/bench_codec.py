"""Tester benchmark 002 worker (M2 codecs).  One fresh process per call.
usage: bench_codec.py WT_STUDY {main|big24} ENC LX OUT.json   (WT_STUDY = study folder of the worktree being measured)"""
import sys, time, json, resource, platform
STUDY, mode, enc, Lx, out = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]
sys.path.insert(0, STUDY + "/src")
import numpy as np
t0 = time.perf_counter()
import fenc
from fenc import ks
from fenc.codecs import get_codec, Reject
t_imp = time.perf_counter() - t0
rss = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
SEED = 20261116
rng = np.random.default_rng(SEED)
res = {"mode": mode, "enc": enc, "Lx": Lx, "t_import_s": t_imp, "rss_after_import_MiB": rss(), "seed": SEED}
T = time.perf_counter
t = T(); ks.model(Lx); res["t_model_s"] = T() - t
t = T(); c = get_codec(enc, Lx); res["t_codec_after_model_s"] = T() - t
res["n_qubits"] = int(c.n_qubits); res["dim"] = int(c.basis.dim); res["rss_after_codec_MiB"] = rss()
nq = c.n_qubits
def rkeys(n): return rng.integers(0, 1 << nq, size=n, dtype=np.int64)
if mode == "main":
    # support_count per sector (cold = includes any table build)
    sc = {}
    for twoB in (0, 2):
        t = T(); v = c.support_count(twoB); t1 = T() - t
        t = T(); c.support_count(twoB); t2 = T() - t
        sc[f"2B={twoB}"] = {"value": int(v), "t_cold_s": t1, "t_warm_s": t2}
    res["support_count"] = sc
    # encode
    D = c.basis.dim
    ks_ = np.arange(D) if Lx < 4 else np.sort(rng.choice(D, size=2000, replace=False))
    t = T(); nkeys = 0; allkeys = []
    for k in ks_:
        kk, aa = c.encode(int(k)); nkeys += len(kk); allkeys.append(kk[:1])
    te = T() - t
    res["encode"] = {"n_labels": int(len(ks_)), "t_s": te, "us_per_label": 1e6 * te / len(ks_), "n_keys_total": int(nkeys)}
    res["rss_after_encode_MiB"] = rss()
    # decode scalar: valid codewords and random keys
    vk = [int(x) for x in np.concatenate(allkeys)][:2000]
    t = T(); acc = 0
    for key in vk:
        try: c.decode(key, None); acc += 1
        except Reject: pass
    td = T() - t
    res["decode_valid"] = {"n": len(vk), "accepted": acc, "us_per_string": 1e6 * td / len(vk)}
    rk = [int(x) for x in rkeys(2000)]
    t = T(); acc = 0
    for key in rk:
        try: c.decode(key, None); acc += 1
        except Reject: pass
    td = T() - t
    res["decode_random"] = {"n": len(rk), "accepted": acc, "us_per_string": 1e6 * td / len(rk)}
    # accepts 2^20
    keys = rkeys(1 << 20)
    t = T(); a = c.accepts(keys); t_cold = T() - t
    ts = []
    for _ in range(3):
        t = T(); a = c.accepts(keys); ts.append(T() - t)
    tm = float(np.median(ts))
    res["accepts_2e20"] = {"n": 1 << 20, "n_accepted": int(a.sum()), "t_cold_s": t_cold, "t_warm_median_s": tm, "t_warm_all_s": ts,
                           "keys_per_s_warm": (1 << 20) / tm}
    t = T(); a2 = c.accepts(keys, 0); res["accepts_2e20_B0_t_s"] = T() - t; res["accepts_2e20_B0_n"] = int(a2.sum())
elif mode == "big24":
    n = 1 << 24
    keys = rkeys(n)
    res["rss_before_accepts_MiB"] = rss()
    t = T(); a = c.accepts(keys); tt = T() - t
    res["accepts_2e24"] = {"n": n, "n_accepted": int(a.sum()), "t_s": tt, "keys_per_s": n / tt}
res["rss_peak_MiB"] = rss(); res["cpu_s"] = time.process_time()
import scipy
res["python"] = platform.python_version(); res["numpy"] = np.__version__; res["scipy"] = scipy.__version__
json.dump(res, open(out, "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k not in ("support_count",)}))
