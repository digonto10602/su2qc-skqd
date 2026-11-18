import sys, time, json
sys.path.insert(0,'scratch/proposer/r03-spinnet-F1')
from dmod import *
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
cases={c.key:c for c in t.cases("full")}
FAST = sys.argv[1] == "fast"
for key in sys.argv[2 if FAST else 1:]:
    ctx=cases[key].context(0.37); t0=time.time()
    st=[int(s) for s in ctx.states]; hz=hnz(np.asarray(ctx.h))
    Lw, vx, vy, xo, yo, btw = analyse(ctx)
    vecs=intertwiner_vecs(ctx)
    ends=[(v,oth) for v,oth in ((vx,xo),(vy,yo)) if len(oth)>=2]
    norot=[(abs(vecs[v][1])<1e-12 if vecs[v] is not None else True) for v,oth in ends]
    frames=[]
    for h in (HINTS[key][:1] if FAST else HINTS[key]):
        h=dict(h); frames.append(h)
        for i,(v,oth) in enumerate(ends):
            if norot[i]:
                side='x' if v==vx else 'y'
                for mt in ([h["mt"][1]] if FAST else oth):
                    h2=dict(h); fl=list(h2['fl']); fl[i]=('none',); h2['fl']=tuple(fl); h2['p4']=1; h2['mt']=(side,mt); frames.append(h2)
    res=[]
    for opt in frames:
        res+=frame_eval(ctx,opt,st,hz)
    res.sort(key=lambda r:(r[0], sum(k%2 for _,_,k in r[1]['aph'])))
    out=None
    for sc,d in res:
        if exact_ok(ctx, lambda th: assemble(ctx,d,th), d['nanc'], st):
            out=dict(cost=sc, opt=d['opt'], aph=d['aph'], sup=[m for m,_ in d['terms']], end=d['end']); break
    json.dump(repr(out), open('scratch/proposer/r03-spinnet-F1/h_%s.json'%key,'w'))
    print(key, out['cost'], "%.0fs"%(time.time()-t0), flush=True)
