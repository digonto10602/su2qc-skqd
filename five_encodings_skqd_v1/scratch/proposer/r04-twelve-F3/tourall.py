import sys; sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3')
exec(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3/ks.py').read().split("res, ref = pickle.load")[0].replace("part = int(sys.argv[1]); nparts = int(sys.argv[2])", ""))
import glob
allk = []
for f in glob.glob('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3/ks_*.pkl'):
    allk += pickle.load(open(f, 'rb'))
pairs = [(g1, g2) for k, pi, g1, g2 in allk if k <= 18]
print('pairs', len(pairs), flush=True)
t0 = time.time(); out = []
for g1, g2 in pairs:
    for pi, l2 in enumerate(lamp):
        l3 = apply(l2, [g1, g2])
        if support(l3) > 18: continue
        sup = muxfit.irl1({s: complex(v) for s, v in l3.items()}, restarts=2, seed=1)
        c, p = opt(sup, restarts=8, seed=1)
        out.append((c, len(sup), pi, g1, g2, sup, p))
    if time.time() - t0 > 100: break
out.sort(key=lambda r: (r[0], r[1]))
pickle.dump(out, open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3/tours.pkl', 'wb'))
print(len(out), [r[:5] for r in out[:10]], time.time() - t0)
