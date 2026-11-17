"""bench_sample.py ENC LX G2 TWOB : time fenc.skqd_run.sample (step 5.2, commit 27a1a619) for all circuits c = 4 i + (k-1) of one cell at each shot value of the grid,
in ONE process (the per-class tables of the twelve sampler stay cached between records, as in a production job).  Prints one JSON line."""
import json, os, resource, sys, time
sys.path.insert(0, os.environ["WTB"] + "/src")
enc, Lx, g2, twoB = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
import numpy as np
import fenc
from fenc import ks, skqd_run
from fenc.params import SHOTS, SEED
def rss(): return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
t = time.perf_counter(); refs, states = ks.coarse_states(Lx, g2, twoB); t_states = time.perf_counter() - t
keys = sorted(states); rss0 = rss()
recs = []
for shots in SHOTS:
    t = time.perf_counter(); nstr = 0; tot = 0
    for c, key in enumerate(keys):
        cnt = skqd_run.sample(enc, Lx, states[key], shots, skqd_run.circuit_rng(SEED, shots, c)); nstr += len(cnt); tot += sum(cnt.values())
    recs.append(dict(shots=shots, seconds=time.perf_counter() - t, distinct_strings=nstr, total_counts=tot, rss_MiB=rss()))
print("JSON " + json.dumps(dict(enc=enc, Lx=Lx, g2=g2, twoB=twoB, n_circuits=len(keys), t_coarse_states=t_states, records=recs, rss_after_states_MiB=rss0, rss_peak_MiB=rss())))
