import sys, ast; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
exec(open('prog/h13.py').read().split("L=open")[0])
W=[0,2,3,4,5,6,7,8]
def score(flags):
    lam,bad=pivot_table(ctx,pre+post+flags,2,1)
    im=max(abs(v.imag) for v in lam.values())
    if bad>1e-9 or im>1e-9: return None
    ms=rw(lam,4); p=tsp(ms,20)
    cx=sum(3 if f[0]=='rccx' else 1 for f in flags)
    return tcost(p)+2*cx, len(ms), tcost(p)
tests=[
 [('cx',0,8),('rccx',6,0,5,1,8),('rccx',7,0,4,1,8)],
 [('rccx',6,0,5,1,8),('rccx',7,0,4,1,8)],
 [('cx',0,8)],
 [('rccx',6,0,5,1,8)],
]
for f in tests: print(f, score(f), flush=True)
