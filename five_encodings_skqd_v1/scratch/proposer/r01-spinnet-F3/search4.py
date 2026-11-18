import sys, time, argparse, importlib.util; sys.path.insert(0,'scratch/proposer/r01-spinnet-F3')
from common import *
spec=importlib.util.spec_from_file_location("prog","scratch/proposer/r01-spinnet-F3/prog3.py"); P=importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
ap=argparse.ArgumentParser()
ap.add_argument('case'); ap.add_argument('--mode',default='Q0'); ap.add_argument('--k',type=int,default=2)
ap.add_argument('--nh',type=int,default=1); ap.add_argument('--rccx',action='store_true'); ap.add_argument('--maxcost',type=int,default=99)
ap.add_argument('--top',type=int,default=10); ap.add_argument('--ex',default='')
a=ap.parse_args()
ctx=get(a.case)
n=ctx.n_data; st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h,complex); roles=ctx.roles; L=roles['link']
vx,vy=roles['x']['vertex'],roles['y']['vertex']
oth={s:[w for w in roles[s]['links'] if w!=L] for s in 'xy'}
px,pq=oth['x'][-1],oth['y'][-1]
imag=np.abs(h.imag).max()>np.abs(h.real).max()
fb=P._sign_fit(st,h,L,vx,vy,oth) or []
pre=[('cz',w,L) for w in fb]+[('cx',px,pq)]+([('s',L)] if imag else [])
ex=[int(x) for x in a.ex.split(',') if x]
sg=np.array([-1 if ((s>>L)&1 and sum((s>>w)&1 for w in ex)%2) else 1 for s in st]); h=sg[:,None]*h*sg[None,:]
qlab=np.array([sum((s>>w)&1 for w in oth['x']+oth['y'])%2 for s in st])
qv=int(a.mode[1]); mask=(qlab==qv).astype(float); hs=P._Hs(h*np.outer(mask,mask))
m=len(st); C=np.zeros((2**n,m),complex)
for i,s in enumerate(st): C[s,i]=1
C0=P._run(pre,n,C)
tg=[L,vx,vy]; allw=[L,vx,vy,px,pq]
pool=[]
for x in allw:
    for b in tg:
        if x!=b: pool.append((('cx',x,b),1)); pool.append((('ch',x,b),1))
for x,b in itertools.combinations(allw,2):
    if x in tg or b in tg: pool.append((('cz',x,b),1))
if a.rccx:
    for t in tg:
        for c1,c2 in itertools.combinations([w for w in allw if w!=t],2):
            pool.append((('ccx',c1,c2,t),6))
hsg=[(('h',w),0) for w in tg]+[(('x',w),0) for w in allw]
res=[]; seen={}; t0=time.time(); cnt=0; cache={}
def dfs(W,cost,k,nh,state):
    global cnt
    key=hash(np.round(state,6).tobytes())
    if key in seen and seen[key]<=cost: return
    seen[key]=cost; cnt+=1
    out=P._pivot_g(state,hs,L,n)
    if out is not None:
        kk=(tuple(out[1].tolist()),tuple(np.round(out[2],9).tolist()))
        if kk not in cache: cache[kk]=P._rot_synth(out[0],out[1],out[2],-1)
        syn=cache[kk]
        res.append((2*cost+syn[0],cost,syn[0],syn[1],list(W)))
    if k<a.k:
        for gg,c in pool:
            if W and W[-1]==gg: continue
            if cost+c>a.maxcost: continue
            dfs(W+[gg],cost+c,k+1,nh,P._apply(state,n,gg))
    if nh<a.nh:
        for gg,c in hsg:
            if W and W[-1]==gg: continue
            dfs(W+[gg],cost,k,nh+1,P._apply(state,n,gg))
dfs([],0,0,0,C0)
res.sort(key=lambda x:x[0])
print("evaluated",cnt,"valid",len(res),"distinct g",len(cache),"time",round(time.time()-t0,1),"L vx vy px pq",L,vx,vy,px,pq,flush=True)
for r_ in res[:a.top]: print(r_)
