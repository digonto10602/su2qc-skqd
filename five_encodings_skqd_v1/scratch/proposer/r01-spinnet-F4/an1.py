import pickle, numpy as np, sys
D=pickle.load(open("cases.pkl","rb"))
np.set_printoptions(precision=3, suppress=True, linewidth=200)
for key in sys.argv[1:]:
    d=D[key]; h=d['h']; st=[int(s) for s in d['states']]; n=d['n']; r=d['roles']
    L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']
    tw=[L,vx,vy]; cw=[w for w in range(n) if w not in tw]
    print(key, 'n',n,'L,vx,vy',tw,'controls',cw, r)
    blocks={}
    for i,s in enumerate(st):
        c=tuple((s>>w)&1 for w in cw)
        blocks.setdefault(c,[]).append(i)
    for c,idx in sorted(blocks.items()):
        loc=[sum(((st[i]>>w)&1)<<k for k,w in enumerate(tw)) for i in idx]
        H=np.zeros((8,8),complex)
        for a,i in enumerate(idx):
            for b,j in enumerate(idx):
                H[loc[a],loc[b]]=h[i,j]
        # check no coupling across blocks
        print(' c',c,'codes(t=L+2vx+4vy)',sorted(loc))
        nz=[(loc[a],loc[b],h[i,j]) for a,i in enumerate(idx) for b,j in enumerate(idx) if abs(h[i,j])>1e-12 and loc[a]<loc[b]]
        print('   ', [(p,q,np.round(v,4)) for p,q,v in nz])
    # cross-block check
    bad=0
    for i,s in enumerate(st):
        for j,t in enumerate(st):
            if abs(h[i,j])>1e-12 and any(((s^t)>>w)&1 for w in cw): bad+=1
    print(' cross-block couplings', bad)
