from sim8 import *
import sys
ctx = ctxs()['eta=+1']
core_fr = [('cx',0,3),('cx',1,2),('cch',3,1,2,0,0),('ccx',1,0,3,0,0),('cx',1,0),('cx',1,3)]
PIV=1
G,V = transformed(ctx, frames()+core_fr)
D=G.shape[0]
bad=0; lam={}
for a in range(D):
    for c in range(a+1,D):
        if abs(G[a,c])>1e-9:
            if a^c != (1<<PIV): bad+=1; print('BAD', fmt8(a), fmt8(c), G[a,c])
            else: lam[a & ~(1<<PIV)] = G[a,c]
deg=(np.abs(G)>1e-9).sum(1); print('maxdeg',deg.max(),'bad',bad)
occ = sorted(set(int(i) & ~(1<<PIV) for i in np.nonzero(np.abs(V).sum(1)>1e-9)[0]))
print('occupied slots', len(occ), 'active', len(lam))
for s in occ:
    b=[(s>>w)&1 for w in range(8)]
    print(f"slot sL{b[0]} f{b[2]} sR{b[3]} qR{b[4]} qL{b[5]} jL{b[6]} jR{b[7]}  lam={lam.get(s,0).real:+.4f}")
