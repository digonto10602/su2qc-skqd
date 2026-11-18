import sys, time, json
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import prog_draft as G, numpy as np
import fenc.compress.tasks as T
t=T.get('spinnet-hop')
memo={}; rep={}
for c in t.cases('full'):
    ctx=c.context(0.37); t0=time.time()
    st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
    ends=G.ends_info(ctx); lab=G.label_map(ctx,ends)
    tags3=[e[0] for e in ends]; norot=[e[0] for e in ends if e[3]==0.0]
    pref=G.VARIANTS_3 if ends else G.VARIANTS_2
    import itertools
    best=None
    for pols in itertools.product(((0,0),(0,1),(1,0),(1,1)),repeat=len(norot)):
        cfg=(('x','y'),{tg:0 for tg in tags3},dict(zip(norot,pols)))
        for vi in pref:
            r=G._evaluate(ctx,cfg,vi,st,h,None)
            if r is not None and (best is None or r[0]<best[0][0]): best=(r,cfg,vi)
    (score,W,typ,sup,order,others,extras,nanc),cfg,vi=best
    sig=G.signature(ctx,ends,lab)
    entry=(list(cfg[0]),cfg[1],{k:list(v) for k,v in cfg[2].items()},vi,typ,
           [G._labels_of(S,others,lab) for S in sorted(sup)],
           [G._labels_of(S,others,lab) for S in order],
           [(lab[others[a]],lab[others[b]]) for a,b in extras])
    lst=memo.setdefault(sig,[])
    if entry not in lst: lst.append(entry)
    rep[c.key]=(sig,score)
    print(c.key,score,sig,'%.1fs'%(time.time()-t0),flush=True)
print('MEMO = {')
for k in sorted(memo): print('    %r: %r,'%(k,[tuple(e) for e in memo[k]]))
print('}')
