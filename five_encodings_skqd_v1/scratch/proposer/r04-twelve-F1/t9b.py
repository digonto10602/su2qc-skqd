from walsh import *
import numpy as np, json, itertools, collections, time
f0 = np.load('f_parent.npy'); chain_of = {int(k): v for k, v in json.load(open('chain_of.json')).items()}
base = [0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0]
chains_x = collections.defaultdict(list)
for x, ch in chain_of.items():
    if abs(f0[x]) > 1e-9: chains_x[ch[0]].append(x)
out = {}; hist = collections.Counter(); t0 = time.time()
for s in itertools.product([0, 1], repeat=13):
    if s[0] != base[0]: continue
    f = f0.copy()
    for c in range(13):
        if s[c] != base[c]:
            for x in chains_x[c]: f[x] = -f[x]
    res = min_support_fast(f)
    n = sum(r[0][0] for r in res)
    out[''.join(map(str, s))] = (n, int(np.prod([len(r) for r in res])))
    hist[n] += 1
print(sorted(hist.items()), time.time() - t0)
print('parent', out[''.join(map(str, base))])
json.dump(out, open('support_by_sign.json', 'w'))
