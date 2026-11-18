import sys, time, argparse; sys.path.insert(0,'scratch/proposer/r01-spinnet-F3')
from common import *; from frame import *
ap=argparse.ArgumentParser()
ap.add_argument('case'); ap.add_argument('--mode',default='joint'); ap.add_argument('--k',type=int,default=2)
ap.add_argument('--nh',type=int,default=2); ap.add_argument('--rccx',action='store_true'); ap.add_argument('--ccx',action='store_true'); ap.add_argument('--maxcost',type=int,default=99)
ap.add_argument('--pre',default='Q'); ap.add_argument('--top',type=int,default=15); ap.add_argument('--s',action='store_true')
ap.add_argument('--keep',type=int,default=400)
a=ap.parse_args()
ctx=get(a.case)
n=ctx.n_data; st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h); r=ctx.roles
L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']; px=[w for w in r['x']['links'] if w!=L][0]; py=[w for w in r['y']['links'] if w!=L][0]
hq=h
if a.mode in('Q0','Q1'):
    qv=int(a.mode[1]); q=np.array([(((s>>px)^(s>>py))&1)==qv for s in st],float); hq=h*np.outer(q,q)
pre={'Q':[('cx',(px,py))],'none':[],'LQ':[('cx',(px,L)),('cx',(px,py))]}[a.pre]
precost=len(pre)
tg=[L,vx,vy]; allw=[L,vx,vy,px,py]
pool=[]
for x in allw:
    for b in tg:
        if x!=b: pool.append((('cx',(x,b)),1)); pool.append((('ch',(x,b)),1))
for x,b in itertools.combinations(allw,2):
    if x in tg or b in tg: pool.append((('cz',(x,b)),1))
for t in tg:
    for c1,c2 in itertools.combinations([w for w in allw if w!=t],2):
        if a.rccx: pool.append((('rccx',(c1,c2,t)),3))
        if a.ccx: pool.append((('ccx',(c1,c2,t)),6))
hs=[(('h',(w,)),0) for w in tg]+[(('x',(w,)),0) for w in allw]+([(('s',(w,)),0) for w in tg] if a.s else [])
m=len(st); C=np.zeros((2**n,m),complex)
for i,s in enumerate(st): C[s,i]=1
C0=run(pre,n,C)
F=Fast(n,st,hq,L)
res=[]; seen={}; t0=time.time(); cnt=0
def dfs(W,cost,k,nh,state):
    global cnt
    key=np.round(state,6).tobytes()
    if key in seen and seen[key]<=cost: return
    seen[key]=cost; cnt+=1
    g=F.g(state)
    if g is not None:
        wc=walsh_cost(g,n-1)
        res.append((2*(cost+precost)+wc[0],cost,list(W),g))
    if k<a.k:
        for gg,c in pool:
            if W and W[-1]==gg: continue
            if cost+c>a.maxcost: continue
            dfs(W+[gg],cost+c,k+1,nh,apply(state,n,gg))
    if nh<a.nh:
        for gg,c in hs:
            if W and W[-1]==gg: continue
            dfs(W+[gg],cost,k,nh+1,apply(state,n,gg))
dfs([],0,0,0,C0)
print("evaluated",cnt,"valid",len(res),"time",round(time.time()-t0,1),"L vx vy px py",L,vx,vy,px,py,flush=True)
res.sort(key=lambda x:x[0])
out=[]
for tot,cost,W,g in res[:a.keep]:
    wc=walsh_cost2(g,n-1,maxS=4,maxterms=6)
    if wc[1] is None: continue
    out.append((2*(cost+precost)+wc[0],cost,wc[0],W,[[F.rest[b] for b in T] for T,_ in wc[2]] if wc[2] else []))
out.sort(key=lambda x:x[0])
for o in out[:a.top]: print(o)
