import pickle, numpy as np, sys
D=pickle.load(open("cases.pkl","rb"))
types={}
for key,d in D.items():
    h=d['h']; st=[int(s) for s in d['states']]; n=d['n']; r=d['roles']
    L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']
    tw=[L,vx,vy]; cw=[w for w in range(n) if w not in tw]
    blocks={}
    for i,s in enumerate(st):
        c=tuple((s>>w)&1 for w in cw)
        blocks.setdefault(c,[]).append(i)
    line=[]
    for c,idx in sorted(blocks.items()):
        loc=[sum(((st[i]>>w)&1)<<k for k,w in enumerate(tw)) for i in idx]
        nz=tuple(sorted((loc[a],loc[b],round(abs(h[i,j]),4)) for a,i in enumerate(idx) for b,j in enumerate(idx) if abs(h[i,j])>1e-12 and loc[a]<loc[b]))
        sig=(tuple(sorted(loc)),nz)
        types.setdefault(sig,set()).add(key)
        line.append(list(types).index(sig))
    print(key, 'cw',cw, 'nblocks',len(blocks), line)
for i,(sig,ks) in enumerate(types.items()):
    print(i, sig, len(ks))
