import json, os, sys
sys.path.insert(0, os.environ["WT"] + "/src")
import numpy as np, fenc
from fenc import ks
from fenc.params import SEEDS
from skqd.krylov import sample_counts
out = {}
for g2, twoB in ((2.0, 0), (2.0, 2), (4.0, 0)):
    refs, states = ks.coarse_states(4, g2, twoB); keys = sorted(states)
    for shots in (1000, 3000, 10000, 30000, 100000):
        sz = []
        for seed in SEEDS:
            B = set(refs)
            for c, k in enumerate(keys): B.update(sample_counts(states[k], shots, np.random.default_rng([seed, shots, c])))
            sz.append(len(B))
        out[f"g2={g2},B={twoB//2},shots={shots}"] = sz
        sz = np.array(sz); dense = sz <= 4000
        print(g2, twoB, shots, sz.tolist(), "rel spread %.3f" % ((sz.max() - sz.min()) / sz.mean()), "cost factor max/mean (|B|^3.4 for dense) %.2f" % ((sz.max() / sz.mean()) ** 3.4))
json.dump(out, open(os.environ["B3"] + "/seedspread_sizes.json", "w"), indent=1)
