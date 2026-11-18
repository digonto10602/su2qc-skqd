import sys, time, itertools
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import prog_draft as G, numpy as np
import fenc.compress.tasks as T
t=T.get('spinnet-hop')
memo={}; tot=0
for c in t.cases('full'):
    ctx=c.context(0.37); t0=time.time()
    st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
    ends=G.ends_info(ctx); lab=G.label_map(ctx,ends)
    tags3=[e[0] for e in ends]; norot=[e[0] for e in ends if e[3]==0.0]
    pref=G.VARIANTS_3 if ends else G.VARIANTS_2
    L,vx,vy,ox,oy=G.roles(ctx); used={L,vx,vy,*ox,*oy}
    btw=[w for w in range(ctx.n_data) if w not in used]
    best=None
    for pols in itertools.product(((0,0),(0,1),(1,0),(1,1)),repeat=len(norot)):
        for tg in itertools.product([None]+btw,repeat=len(norot)):
            nn=[x for x in tg if x is not None]
            if len(set(nn))<len(nn): continue
            cfg=(('x','y'),{x:0 for x in tags3},dict(zip(norot,pols)),dict(zip(norot,tg)))
            for vi in pref:
                r=G._evaluate(ctx,cfg,vi,st,h,None)
                if r is not None and (best is None or r[0]<best[0][0]): best=(r,cfg,vi)
    (score,W,typ,sup,order,others,extras,nanc),cfg,vi=best
    fw,_=G.flag_wires(ctx,ends,cfg[3]); lab2=G.label_map(ctx,ends,fw)
    sig=G.signature(ctx,ends,lab)
    tgl={k:lab[w] for k,w in cfg[3].items() if w is not None}
    entry=(list(cfg[0]),cfg[1],{k:list(v) for k,v in cfg[2].items()},vi,typ,
           [G._labels_of(S,others,lab2) for S in sorted(sup)],
           [G._labels_of(S,others,lab2) for S in order],
           [(lab2[others[a]],lab2[others[b]]) for a,b in extras], tgl)
    lst=memo.setdefault(sig,[])
    if entry not in lst: lst.append(entry)
    tot+=score[0]
    print(c.key,score,tgl,sig,'%.1fs'%(time.time()-t0),flush=True)
print('total',tot)
print('MEMO = {')
for k in sorted(memo): print('    %r: %r,'%(k,[tuple(e) for e in memo[k]]))
print('}')
