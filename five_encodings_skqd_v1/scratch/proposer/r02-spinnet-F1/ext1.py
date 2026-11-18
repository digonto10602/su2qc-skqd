import sys, time
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from search1 import *
t = tasks.get("spinnet-hop")
key=sys.argv[1]; nextra=int(sys.argv[2]) if len(sys.argv)>2 else 1
c=[c for c in t.cases("full") if c.key==key][0]
ctx=c.context(0.37)
st=[int(s) for s in ctx.states]; hz=hnz(np.asarray(ctx.h)); L=ctx.roles['link']; n=ctx.n_data
base=[]
for opt, ops, nanc in variants(ctx):
    if nanc: continue
    pf=pivot_fixed(run(start(st),ops),L,n,hz,len(st))
    if pf is None: continue
    base.append((opt,ops))
print("bases",len(base))
lib=[]
for i in range(n):
    for j in range(n):
        if i==j: continue
        lib.append(('cx',i,j)); lib.append(('ch',i,j))
        if i<j: lib.append(('cz',i,j))
# group ops into gate blocks (keep margolus atomic): split at cx boundaries crude: insert only between "blocks"
def blocks(ops):
    # positions where inserting is allowed: before any op that is a cx/ch/cz not inside margolus -> approximate with all indices where previous op is 2q gate or start
    pos=[0]
    for k,o in enumerate(ops):
        pos.append(k+1)
    return pos
best=[]
t0=time.time()
seen=set()
for opt,ops in base:
    # insertion points: only at boundaries of the structural pieces: use indices where ops[k] is 'cx'/'ch' at top level (approx: all)
    pts=sorted(set([0,len(ops)]+[k for k,o in enumerate(ops) if o[0] in ('cx','ch','cz','x','z')]))
    for p in pts:
        for g in lib:
            new=ops[:p]+[g]+ops[p:]
            psi=run(start(st),new)
            pf=pivot_fixed(psi,L,n,hz,len(st))
            if pf is None: continue
            fixed,rest,imag=pf
            wc,terms=walsh_solve(fixed,rest,0)
            tot=2*cx_cost(new)+wc
            best.append((tot,wc,len(terms),opt,p,g))
best.sort(key=lambda r:r[:2])
print("%.1fs"%(time.time()-t0), len(best))
for b in best[:10]: print(b)
