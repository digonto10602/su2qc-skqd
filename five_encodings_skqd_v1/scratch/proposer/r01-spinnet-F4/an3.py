import pickle, numpy as np, sys
np.set_printoptions(precision=4, suppress=True, linewidth=200)
D=pickle.load(open("cases.pkl","rb"))
key=sys.argv[1]
d=D[key]; h=d['h']; st=[int(s) for s in d['states']]; n=d['n']; r=d['roles']
L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']
tw=[L,vx,vy]; cw=[w for w in range(n) if w not in tw]
print(key, r, 'cw', cw)
blocks={}
for i,s in enumerate(st):
    c=tuple((s>>w)&1 for w in cw)
    blocks.setdefault(c,[]).append(i)
for c,idx in sorted(blocks.items()):
    loc=[sum(((st[i]>>w)&1)<<k for k,w in enumerate(tw)) for i in idx]
    A=np.zeros((4,4),complex)  # rows: L=1 pattern (vx+2vy), cols L=0 pattern
    for a,i in enumerate(idx):
        for b,j in enumerate(idx):
            if loc[a]&1 and not loc[b]&1: A[loc[a]>>1, loc[b]>>1]=h[i,j]
    U,S,Vh=np.linalg.svd(A)
    desc=[]
    for k in range(4):
        if S[k]>1e-9:
            desc.append(f"s={S[k]:.3f} r={np.round(U[:,k],3)} s0={np.round(Vh[k].conj(),3)}")
    print(c, 'codes', sorted(loc), ' | '.join(desc))
