import sys, time, argparse, importlib.util; sys.path.insert(0,'scratch/proposer/r01-spinnet-F3')
from common import *; from frame import walsh_cost, tour_cost
spec=importlib.util.spec_from_file_location("prog","scratch/proposer/r01-spinnet-F3/prog.py"); P=importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
ap=argparse.ArgumentParser()
ap.add_argument('case'); ap.add_argument('--mode',default='Q1'); ap.add_argument('--k',type=int,default=2)
ap.add_argument('--nh',type=int,default=2); ap.add_argument('--rccx',action='store_true'); ap.add_argument('--maxcost',type=int,default=99)
ap.add_argument('--top',type=int,default=10); ap.add_argument('--sign',default='')
ap.add_argument('--keep',type=int,default=60); ap.add_argument('--ctl',default='')
a=ap.parse_args()
ctx=get(a.case)
n=ctx.n_data; st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h,complex); roles=ctx.roles; L=roles['link']
vx,vy=roles['x']['vertex'],roles['y']['vertex']
oth={s:[w for w in roles[s]['links'] if w!=L] for s in 'xy'}
trans=[]; pw={}
for s in 'xy':
    o=oth[s]
    if len(o)==2: trans.append(('cx',o[0],o[1])); pw[s]=o[1]
    else: pw[s]=o[0]
px,pq=pw['x'],pw['y']
imag=np.abs(h.imag).max()>np.abs(h.real).max()
pre=trans+[('cx',px,pq)]+([('s',L)] if imag else [])
sset=[int(x) for x in a.sign.split(',') if x]
sg=np.array([-1 if ((s>>L)&1 and sum((s>>w)&1 for w in sset)%2) else 1 for s in st])
h=sg[:,None]*h*sg[None,:]
qlab=np.array([sum((s>>w)&1 for w in oth['x']+oth['y'])%2 for s in st])
qv=int(a.mode[1]); mask=(qlab==qv).astype(float); hp=h*np.outer(mask,mask)
m=len(st); C=np.zeros((2**n,m),complex)
for i,s in enumerate(st): C[s,i]=1
C0=P._run(pre,n,C)
tg=[L,vx,vy]; extra=[int(x) for x in a.ctl.split(',') if x]
allw=[L,vx,vy,px,pq]+extra
pool=[]
for x in allw:
    for b in tg:
        if x!=b: pool.append((('cx',x,b),1)); pool.append((('ch',x,b),1))
for x,b in itertools.combinations(allw,2):
    if x in tg or b in tg: pool.append((('cz',x,b),1))
if a.rccx:
    for t in tg:
        for c1,c2 in itertools.combinations([w for w in allw if w!=t],2):
            pool.append((('rccx',c1,c2,t),3))
hs=[(('h',w),0) for w in tg]+[(('x',w),0) for w in allw]
res=[]; seen={}; t0=time.time(); cnt=0
def dfs(W,cost,k,nh,state):
    global cnt
    key=hash(np.round(state,6).tobytes())
    if key in seen and seen[key]<=cost: return
    seen[key]=cost; cnt+=1
    out=P._pivot_g(state,hp,L,n)
    if out is not None:
        rest,idx,vals=out; g={int(i):float(v) for i,v in zip(idx,vals)}
        wc=walsh_cost(g,n-1)
        res.append((2*cost+wc[0],cost,list(W),out))
    if k<a.k:
        for gg,c in pool:
            if W and W[-1]==gg: continue
            if cost+c>a.maxcost: continue
            dfs(W+[gg],cost+c,k+1,nh,P._apply(state,n,gg))
    if nh<a.nh:
        for gg,c in hs:
            if W and W[-1]==gg: continue
            dfs(W+[gg],cost,k,nh+1,P._apply(state,n,gg))
dfs([],0,0,0,C0)
print("evaluated",cnt,"valid",len(res),"time",round(time.time()-t0,1),"L vx vy px pq",L,vx,vy,px,pq,"pre",pre,flush=True)
res.sort(key=lambda x:x[0])
out=[]; gs=set()
for tot,cost,W,o in res:
    key=tuple(np.round(o[2],6))+tuple(o[1])
    if key in gs: continue
    gs.add(key)
    if len(gs)>a.keep: break
    fit=P._walsh_fit(*o)
    out.append((2*cost+fit[0],cost,fit[0],W,[w for w,_ in fit[2]]))
out.sort(key=lambda x:x[0])
for o in out[:a.top]: print(o)
