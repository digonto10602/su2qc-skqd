import sys, time, json, itertools
sys.path.insert(0,'scratch/proposer/r03-spinnet-F1')
from dmod2 import *
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
key=sys.argv[1]; NS=int(sys.argv[2]); OFF=int(sys.argv[3])
c=[c for c in t.cases("full") if c.key==key][0]
ctx=c.context(0.37)
st=[int(s) for s in ctx.states]; hz=hnz(np.asarray(ctx.h)); L=ctx.roles['link']
dims=space(ctx)
Lw, vx, vy, xo, yo, btw = analyse(ctx)
vecs=intertwiner_vecs(ctx)
ends=[(v,oth) for v,oth in ((vx,xo),(vy,yo)) if len(oth)>=2]
norot=[ (abs(vecs[v][1])<1e-12 if vecs[v] is not None else True) for v,oth in ends]
hint=HINTS3[key][0]['opt']
fl=[]
for i,(v,oth) in enumerate(ends):
    if norot[i]:
        o=[('none',),('anc',),hint['fl'][i]]
        fl.append(list(dict.fromkeys(o)))
    else:
        fl.append([('anc',)])
dims['fl']=list(itertools.product(*fl))
#dims['zs']=[()]
dims['ryp']=[tuple([0]*len(dims['ryp'][0]))]
dims['p4']=[0,1] if any(norot) and ends else [0]
keys=list(dims)
t0=time.time(); valid=[]; n=0
for combo in itertools.product(*[dims[k] for k in keys]):
    opt=dict(zip(keys,combo))
    if opt['p4']:
        side,mt=opt['mt']
        so=xo if side=='x' else yo
        v=vx if side=='x' else vy
        if len(so)!=2: continue
        idx=[e[0] for e in ends].index(v)
        if not norot[idx] or opt['fl'][idx]!=('none',): continue
        if opt['pf']==0: continue
    n+=1
    try:
        ops,nanc=gen_ops(ctx,opt)
    except Exception as ex:
        continue
    pf=pivot_fixed(run(start(st),ops),L,ctx.n_data+nanc,hz,len(st))
    if pf is None: continue
    valid.append((cx_cost(ops),nanc,opt))
print(key,"enumerated",n,"valid",len(valid),"%.0fs"%(time.time()-t0),flush=True)
valid.sort(key=lambda r:(r[0],r[1]))
print("frame cx hist", {k:sum(1 for r in valid if r[0]==k) for k in sorted(set(r[0] for r in valid))})
res=[]
t1=time.time()
for fcx,nanc,opt in valid[OFF:OFF+NS]:
    out=frame_eval(ctx,opt,st,hz)
    if out:
        out.sort(key=lambda r:r[0])
        sc,d=out[0]
        res.append((sc,repr(opt),repr(d['aph']),d['end']))
        pass
res.sort()
json.dump(res,open('scratch/proposer/r03-spinnet-F1/s_%s_%d.json'%(key,OFF),'w'))
print('hist', sorted(__import__('collections').Counter(r[0][0] for r in res).items()), '%.0fs'%(time.time()-t1))
print("BEST",res[0][0],res[0][1])
