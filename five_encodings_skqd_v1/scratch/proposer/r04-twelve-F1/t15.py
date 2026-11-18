from walsh import *
from gtsp import gtsp
import numpy as np, json, itertools, collections, time, sys
f0 = np.load('f_parent.npy'); chain_of = {int(k): v for k, v in json.load(open('chain_of.json')).items()}
base = [0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0]
chains_x = collections.defaultdict(list)
for x, ch in chain_of.items():
    if abs(f0[x]) > 1e-9: chains_x[ch[0]].append(x)
sup = json.load(open('support_by_sign.json'))
I = [1 << i for i in range(7)]
def remap(m):  # 7-bit mask (bits0-5 wires, bit6 an) -> gtsp variable space (bits 0..5 wires w0..w5, bit 6 an) same
    return m
t0 = time.time(); allsets = {}
for key, (n, nc) in sup.items():
    if n != 16: continue
    s = list(map(int, key))
    f = f0.copy()
    for c in range(13):
        if s[c] != base[c]:
            for x in chains_x[c]: f[x] = -f[x]
    res = min_support_fast(f)
    for combo in itertools.product(*res):
        masks = tuple(sorted([m for c, A, B in combo for m in A] + [m | 64 for c, A, B in combo for m in B]))
        allsets.setdefault(masks, []).append(key)
print('distinct sets', len(allsets), time.time() - t0, flush=True)
keys = sorted(allsets)
part, nparts = int(sys.argv[1]), int(sys.argv[2])
out = {}
for i, m in enumerate(keys):
    if i % nparts != part: continue
    out[str(m)] = (gtsp(list(m), [I], [[0]]), allsets[m])
json.dump(out, open(f'tours_{part}.json', 'w'))
h = collections.Counter(v[0] for v in out.values()); print(sorted(h.items()), time.time() - t0)
