exec(open('killsearch.py').read().split("KILL=[")[0])
import sys
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3')
import muxfit
muxfit.W=W
def lamd(kills):
    lk=apply_kills(kills)
    return {s:v for s,(v,o) in lk.items() if o}
cands=[[('k',0,0,7,0,6),('k',2,0,3,0,0)],[('k',0,0,7,0,6),('k',2,0,3,1,0)],[('k',0,0,7,0,6),('k',2,1,3,0,0)],[('k',0,0,7,0,6),('k',2,1,3,1,0)],
       [('k',0,0,7,0,6),('k',3,0,6,0,0)],[('k',0,0,7,0,6),('k',3,1,6,0,0)],[('k',0,0,7,0,6),('k',3,0,6,1,0)]]
for kl in cands:
    lam=lamd(kl)
    best=None
    for seed in range(4):
        sup=muxfit.irl1(lam,restarts=6,seed=seed)
        p,c=muxfit.tour(sup,restarts=60,seed=seed)
        if best is None or (c,len(sup))<(best[0],best[1]): best=(c,len(sup),sup,p)
    print(kl,best[0],best[1],best[2],best[3],flush=True)
