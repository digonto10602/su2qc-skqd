import sys, time, ast
sys.path.insert(0,'scratch/proposer/r03-spinnet-F1')
from dmod import *
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
key=sys.argv[1]; mods=ast.literal_eval(sys.argv[2]) if len(sys.argv)>2 else {}
c=[c for c in t.cases("full") if c.key==key][0]
ctx=c.context(0.37); t0=time.time()
st=[int(s) for s in ctx.states]; hz=hnz(np.asarray(ctx.h))
res=[]
for opt in HINTS[c.key][:1]:
    opt=dict(opt); opt.update(mods)
    print(opt)
    res+=frame_eval(ctx,opt,st,hz)
res.sort(key=lambda r:r[0])
for sc,d in res[:6]:
    ok=exact_ok(ctx, lambda th: assemble(ctx,d,th), d['nanc'], st)
    print(sc, "si",d['si'],"aph",d['aph'],"end",d['end'],"ok",ok, "frameCX",cx_cost(d['ops']))
print("%.1fs"%(time.time()-t0))
