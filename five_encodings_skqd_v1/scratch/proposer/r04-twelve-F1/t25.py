import json, glob, collections
best_by_key = {}
for fn in glob.glob('tours_*.json'):
    for m, (c, keys) in json.load(open(fn)).items():
        for k in keys:
            best_by_key[k] = min(best_by_key.get(k, 99), c)
good = json.load(open('good_reorder.json'))
cnt = collections.Counter()
for g in good:
    c = min(best_by_key[k] for k in g[4]); cnt[c] += 1
print(cnt)
signs = collections.Counter(tuple(g[4]) for g in good); print(signs)
for k in set(x for g in good for x in g[4]): print(k, best_by_key[k])
