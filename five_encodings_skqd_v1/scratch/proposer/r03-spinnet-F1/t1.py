import sys, time
sys.path.insert(0,'scratch/proposer/r03-spinnet-F1')
from dmod import *
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
keys=sys.argv[1:]
tot=0
for c in t.cases("full"):
    if keys and c.key not in keys: continue
    ctx=c.context(0.37); t0=time.time()
    st=[int(s) for s in ctx.states]; hz=hnz(np.asarray(ctx.h))
    res=[]
    for opt in HINTS[c.key]:
        res+=frame_eval(ctx,opt,st,hz)
    res.sort(key=lambda r:r[0])
    ok=None
    for sc,d in res:
        if exact_ok(ctx, lambda th: assemble(ctx,d,th), d['nanc'], st):
            ok=(sc,d); break
        else: print("  inexact", sc, d['si'], d['end'])
    tot+=ok[0][0]
    print(c.key, ok[0], "si",ok[1]['si'],"end",ok[1]['end'],"nsg",len(set(r[1]['si'] for r in res)), "%.1fs"%(time.time()-t0), flush=True)
print("total",tot)
