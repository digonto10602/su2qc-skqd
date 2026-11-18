import sys, time, json, itertools
sys.path.insert(0,'scratch/proposer/r03-spinnet-F1')
from dmod import *
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
key=sys.argv[1]; NS=int(sys.argv[2]); OFF=int(sys.argv[3]) if len(sys.argv)>3 else 0; MAXFCX=99
c=[c for c in t.cases("full") if c.key==key][0]
ctx=c.context(0.37)
st=[int(s) for s in ctx.states]; hz=hnz(np.asarray(ctx.h)); L=ctx.roles['link']
dims=space(ctx)
Lw, vx, vy, xo, yo, btw = analyse(ctx)
vecs=intertwiner_vecs(ctx)
ends=[(v,oth) for v,oth in ((vx,xo),(vy,yo)) if len(oth)>=2]
norot=[ (abs(vecs[v][1])<1e-12 if vecs[v] is not None else True) for v,oth in ends]
dims['p4']=[0,1] if any(norot) and ends else [0]
dims['ryp']=[tuple([0]*len(dims['ryp'][0]))]
bases=[]
for h in HINTS[key]:
    h=dict(h); h['p4']=0; bases.append(h)
    if any(norot):
        for i,(v,oth) in enumerate(ends):
            if norot[i]:
                side='x' if v==vx else 'y'
                so=xo if side=='x' else yo
                for mt in so:
                    h2=dict(h); fl=list(h2['fl']); fl[i]=('none',); h2['fl']=tuple(fl); h2['p4']=1; h2['mt']=(side,mt); bases.append(h2)
cands={}
keys=list(dims)
def add(o):
    cands[repr(sorted(o.items()))]=o
for b in bases:
    add(b)
    for k1,k2 in itertools.combinations(keys,2):
        for v1 in dims[k1]:
            for v2 in dims[k2]:
                o=dict(b); o[k1]=v1; o[k2]=v2; add(o)
print("cands",len(cands),flush=True)
t0=time.time(); valid=[]
for o in cands.values():
    if o['p4']:
        side,mt=o['mt']; so=xo if side=='x' else yo; v=vx if side=='x' else vy
        if len(so)!=2 or v not in [e[0] for e in ends]: continue
        idx=[e[0] for e in ends].index(v)
        if not norot[idx] or o['fl'][idx]!=('none',) or o['pf']==0: continue
    try: ops,nanc=gen_ops(ctx,o)
    except Exception: continue
    if cx_cost(ops)>MAXFCX: continue
    pf=pivot_fixed(run(start(st),ops),L,ctx.n_data+nanc,hz,len(st))
    if pf is None: continue
    valid.append((cx_cost(ops),nanc,o))
valid.sort(key=lambda r:(r[0],r[1]))
print(key,"valid",len(valid),"%.0fs"%(time.time()-t0),{k:sum(1 for r in valid if r[0]==k) for k in sorted(set(r[0] for r in valid))},flush=True)
t1=time.time()
import os
fn='scratch/proposer/r03-spinnet-F1/s2_%s.json'%key
res=json.load(open(fn)) if (OFF>0 and os.path.exists(fn)) else []
res=[tuple(r) for r in res]
for fcx,nanc,opt in valid[OFF:OFF+NS]:
    t2=time.time()
    out=frame_eval(ctx,opt,st,hz)
    if out:
        out.sort(key=lambda r:r[0])
        sc,d=out[0]
        res.append((sc,repr(opt),d['si'],repr(d['aph']),d['end']))
        json.dump(sorted(res),open(fn,'w'))
        print(sc, fcx, "si",d['si'],"nsg",len(out), "%.0fs"%(time.time()-t2), opt, flush=True)
res.sort()
json.dump(res,open(fn,'w'))
print("BEST",res[0][0],res[0][1])
