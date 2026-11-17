"""Planner prototype helpers (five_encodings_skqd_v1, plan 002 research).  Not production code."""
import os, sys, time, pickle
HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.abspath(os.path.join(HERE, "..", ".."))
REPO = os.path.abspath(os.path.join(STUDY, ".."))
VENDOR = os.path.join(STUDY, "vendor", "su2qc-encoding-0eb4b72")
sys.path.insert(0, os.path.join(REPO, "src"))
sys.path.insert(0, os.path.join(VENDOR, "src"))
import numpy as np

CACHE = os.path.join(HERE, "_cache")
os.makedirs(CACHE, exist_ok=True)

def model(Lx):
    """skqd.exact.Model with an on-disk cache of the term matrices (planner scratch only)."""
    from skqd.exact import Model
    f = os.path.join(CACHE, f"model_{Lx}.pkl")
    if os.path.exists(f):
        with open(f, "rb") as fh:
            return pickle.load(fh)
    t0 = time.time()
    M = Model(Lx)
    M.builder._cache_hop = {}; M.builder._cache_plaq = {}
    with open(f, "wb") as fh:
        pickle.dump(M, fh)
    print(f"[model {Lx}] built in {time.time()-t0:.1f}s dim {M.basis.dim}", flush=True)
    return M
