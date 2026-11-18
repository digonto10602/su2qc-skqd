import sys; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
exec(open('prog/h2.py').read().split("txt=open")[0])
from tsp import tsp, tcost
ops=fwd_ops()
new=ops[:2]+[('cx',0,5),('ccx',1,1,5,1,0)]+ops[6:12]+[('cx',3,4),('ccx',2,1,4,1,3)]+ops[16:]
NPv=[0,2,3,4,5,6,7]
gs=[]
for t in NPv:
    for c1,c2 in itertools.combinations([w for w in NPv if w!=t],2):
        for p1 in (0,1):
            for p2 in (0,1): gs.append(('rccx',c1,p1,c2,p2,t))
def score(extra):
    lam,bad=pivot_table(ctx,new+extra,1,1)
    if bad>1e-9 or max(abs(v.imag) for v in lam.values())>1e-9: return None
    ms=walsh(lam); return gray_cost(ms)+6*len(extra), len(ms)
first=[]
for g in gs:
    r=score([g])
    if r: first.append((r,g))
first.sort(); print('single',first[:5],flush=True)
res=[]
for r1,g1 in first[:30]:
    for g2 in gs:
        r=score([g1,g2])
        if r: res.append((r,g1,g2))
res.sort(); print('pairs',res[:10],flush=True)
best=res[0]
