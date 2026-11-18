from sim8 import *
from scipy.optimize import linprog
import itertools
ctx = ctxs()['eta=+1']
core_fr = [('cx',0,3),('cx',1,2),('cch',3,1,2,0,0),('ccx',1,0,3,0,0),('cx',1,0),('cx',1,3)]
PIV=1
NP=[0,2,3,4,5,6,7]
def lam_table(seq):
    G,V = transformed(ctx, seq)
    occ=np.abs(V).sum(1)>1e-9
    lam={}
    for s in range(256):
        if (s>>PIV)&1: continue
        t=s|(1<<PIV)
        if not(occ[s] or occ[t]): continue
        # check structure
        if abs(G[s,s])>1e-9 or abs(G[t,t])>1e-9: return None
        lam[s]=G[s,t].real
        if abs(G[s,t].imag)>1e-9: return None
    # check no other couplings
    G2=G.copy()
    for s in lam: G2[s,s|2]=0; G2[s|2,s]=0
    if np.abs(G2).max()>1e-9: return None
    return lam
def walsh(lam, bits=NP):
    nb=len(bits); masks=range(2**nb)
    rows=[];rhs=[]
    for s,v in lam.items():
        bv=[(s>>w)&1 for w in bits]
        rows.append([(-1)**sum(bv[k] for k in range(nb) if (m>>k)&1) for m in masks]); rhs.append(v)
    A=np.array(rows,float); b=np.array(rhs); n=2**nb
    res=linprog(np.ones(2*n),A_eq=np.hstack([A,-A]),b_eq=b,bounds=[(0,None)]*(2*n),method='highs')
    x=res.x[:n]-res.x[n:]
    return {tuple(bits[k] for k in range(nb) if (m>>k)&1):x[m] for m in masks if abs(x[m])>1e-7}
base=frames()+core_fr
lam=lam_table(base); print('base slots',len(lam), 'terms',len(walsh(lam)))
res=[]
for t in NP:
    for c1,c2 in itertools.combinations([w for w in NP if w!=t],2):
        for p1 in (0,1):
            for p2 in (0,1):
                g=('ccx',c1,p1,c2,p2,t)
                l=lam_table(base+[g])
                if l is None: continue
                n=len(walsh(l)); res.append((n,g))
res.sort(); print(res[:15])
