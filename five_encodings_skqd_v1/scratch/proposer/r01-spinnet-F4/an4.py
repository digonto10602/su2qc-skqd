import pickle, numpy as np, sys, itertools
D=pickle.load(open("cases.pkl","rb"))
for key,d in D.items():
    h=d['h']; st=[int(s) for s in d['states']]; n=d['n']; r=d['roles']
    L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']
    tw=[L,vx,vy]; cw=[w for w in range(n) if w not in tw]
    blocks={}
    for i,s in enumerate(st):
        c=tuple((s>>w)&1 for w in cw); blocks.setdefault(c,[]).append(i)
    ref={}; sgn={}
    for c,idx in sorted(blocks.items()):
        loc=[sum(((st[i]>>w)&1)<<k for k,w in enumerate(tw)) for i in idx]
        H=np.zeros((8,8),complex)
        for a,i in enumerate(idx):
            for b,j in enumerate(idx): H[loc[a],loc[b]]=h[i,j]
        sig=tuple(np.round(np.abs(H).ravel(),4))
        if sig not in ref: ref[sig]=H; sgn[c]=0
        else:
            R=ref[sig]
            if np.allclose(H,R): sgn[c]=0
            elif np.allclose(H,-R): sgn[c]=1
            else: sgn[c]=None
    # affine fit of sgn over cw bits (excluding None)
    m=len(cw); best=None
    ok=[c for c in sgn if sgn[c] is not None]
    for mask in range(2**m):
        for k0 in (0,1):
            if all(((sum(c[i] for i in range(m) if mask>>i&1)+k0)%2) in ((sgn[c]+k for k in (0,)) ) for c in ok):
                pass
    # simpler: try per type-relative fitting isn't possible since references differ per type; report raw
    print(key,'cw',cw,'between',r['between'],'nonsign',sum(v is None for v in sgn.values()), ''.join(str(sgn[c]) if sgn[c] is not None else '?' for c in sorted(sgn)))
