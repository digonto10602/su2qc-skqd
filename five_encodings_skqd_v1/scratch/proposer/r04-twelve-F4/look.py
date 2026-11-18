import sys; sys.path.insert(0,'.')
from comps import *
cs=ctxs()
for c in cs: print(c.case, c.eta)
ctx=[c for c in cs if abs(c.eta-1)<1e-9][0]; S=list(ctx.states); h=ctx.h
def b7(s): return ''.join(str((s>>w)&1) for w in range(7))
print("wires x0 x1 y0 y1 mp m qj")
for comp in components(ctx):
    if len(comp)==1: continue
    print('comp', [b7(S[i]) for i in comp])
    for i in comp:
        for j in comp:
            if i<j and abs(h[i,j])>1e-12: print('   ',b7(S[i]),b7(S[j]),np.round(h[i,j]*2*np.sqrt(2),4))
