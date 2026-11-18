from evalc import *
import itertools, time
from scipy.optimize import linprog
W=[0,2,3,4,5,6,7]
ns=load((0,3,0,3,3,2),[('s',19,0)])
# frame without KILL: OPS last two are KILL; template frame uses OPS; strip by editing ns
ns['OPS']=ns['OPS'][:-2]
g=ns['frame']()
ctx=CTX['eta=+1']
_,S,h1=ns['h1_of'](ctx)
fb=ctx.new_builder(); fb.alloc(1); ns['emit'](fb,g)
V=Operator(fb.circuit()).data[:,S]; G=V@h1@V.conj().T
occ=np.abs(V).sum(1)>1e-9
lam0={}
for s in range(256):
    if s&2: continue
    lam0[s]=(G[s,s|2], occ[s] or occ[s|2])
big=max((v for v,o in lam0.values()),key=abs); a=cmath.phase(big)
lam0={s:(v*cmath.exp(-1j*a),o) for s,(v,o) in lam0.items()}
print('real',max(abs(v.imag) for v,o in lam0.values()))
def idx(s): return sum(((s>>w)&1)<<k for k,w in enumerate(W))
Afull=np.array([[(-1)**bin(m&idx(s)).count('1') for m in range(128)] for s in range(256)],float)
def support(lam,iters=4):
    spec=[s for s,(v,o) in lam.items() if o]
    A=Afull[spec]; r=np.array([lam[s][0].real for s in spec])
    n=128; w=np.ones(n); best=999
    for it in range(iters):
        res=linprog(np.concatenate([w,w]),A_eq=np.hstack([A,-A]),b_eq=r,bounds=(0,None),method='highs')
        if res.status!=0: return 999
        c=res.x[:n]-res.x[n:]
        best=min(best,int(np.sum(np.abs(c)>1e-7)))
        w=1/(np.abs(c)+1e-3)
    return best
def perm_gate(gt):
    _,a,pa,c,pc,t=gt
    def f(s):
        if ((s>>a)&1)==pa and ((s>>c)&1)==pc: return s^(1<<t)
        return s
    return f
def apply_kills(kills):
    fs=[perm_gate(k) for k in kills]
    out={}
    for s,(v,o) in lam0.items():
        x=s
        for f in fs: x=f(x)
        out[x]=(v,o)
    return out
KILL=[('rccx', 3, 0, 5, 0, 6), ('rccx', 0, 0, 7, 0, 6)]
print('nokill',support(lam0),'parentkill',support(apply_kills(KILL)))
gates=[('k',a,pa,c,pc,t) for t in W for a,c in itertools.combinations([w for w in W if w!=t],2) for pa in (0,1) for pc in (0,1)]
print(len(gates))
t0=time.time()
res=[]
for gt in gates:
    for base in ([], [KILL[0]], [KILL[1]], KILL):
        k=support(apply_kills(base+[gt]),iters=3)
        res.append((k,len(base)+1,base,gt))
res.sort(key=lambda r:(r[0],r[1]))
print(time.time()-t0)
for r in res[:25]: print(r)
