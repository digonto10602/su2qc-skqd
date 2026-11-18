import sys, time; sys.path.insert(0,'scratch/proposer/r01-spinnet-F3')
from common import *; from frame import *
case=sys.argv[1]; KMAX=int(sys.argv[2]); HMAX=int(sys.argv[3]); prefix=sys.argv[4] if len(sys.argv)>4 else 'LpQ'
ctx=get(case)
n=ctx.n_data; st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h); r=ctx.roles
L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']; px=[w for w in r['x']['links'] if w!=L][0]; py=[w for w in r['y']['links'] if w!=L][0]
pre={'none':[],'LpQ':[('cx',(px,L)),('cx',(px,py))]}[prefix]
tg=[L,vx,vy]; allw=[L,vx,vy,px,py]
pool=[]
for a in allw:
    for b in tg:
        if a!=b: pool.append((('cx',(a,b)),1)); pool.append((('ch',(a,b)),1))
for a,b in itertools.combinations(allw,2):
    if a in tg or b in tg: pool.append((('cz',(a,b)),1))
for c in (px,py):
    for a in tg:
        for b in tg:
            if a!=b: pool.append((('ccx',(c,a,b)),6))
hs=[(('h',(w,)),0) for w in tg]+[(('s',(w,)),0) for w in tg]
m=len(st); C=np.zeros((2**n,m),complex)
for i,s in enumerate(st): C[s,i]=1
C0=run(pre,n,C)
best=[]; seen=set(); t0=time.time(); cnt=0
def evalW(W):
    out=analyse(n,st,h,pre+W,L)
    if out is None: return None
    g,rest=out; wc=walsh_cost(g,n-1)
    return wc[0],[rest[b] for b in wc[1]]
def dfs(W,cost,k,nh,state):
    global cnt
    key=(np.round(state,6).tobytes())
    if key in seen: return
    seen.add(key)
    cnt+=1
    res=evalW(W)
    if res is not None:
        tot=2*(cost+2)+res[0]
        best.append((tot,cost,res,list(W)))
    if k<KMAX:
        for g,c in pool:
            if W and W[-1]==g: continue
            dfs(W+[g],cost+c,k+1,nh,apply(state,n,g))
    if nh<HMAX:
        for g,c in hs:
            if W and W[-1]==g: continue
            dfs(W+[g],cost,k,nh+1,apply(state,n,g))
dfs([],0,0,0,C0)
best.sort(key=lambda x:x[0])
print("evaluated",cnt,"time",time.time()-t0)
for b in best[:15]: print(b)
