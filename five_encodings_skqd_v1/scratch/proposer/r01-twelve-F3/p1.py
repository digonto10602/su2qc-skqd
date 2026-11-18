from common import *
cs = ctxs(); ctx = cs['eta=+1']
def fmt(a):  # A pL B pR | M Mp | j  (+ancillas)
    b=[(a>>w)&1 for w in range(7)]
    return f"A{b[0]}p{b[1]} B{b[2]}p{b[3]} M{b[5]}{b[4]} j{b[6]}"
def fill(b):
    b.cx(0,1); b.cx(2,3)
G,V,n = transformed(ctx, fill)
show(G,n,fmt=fmt)
occ = sorted(set(int(i) for i in np.nonzero(np.abs(V).sum(1)>1e-9)[0]))
print(len(occ))
