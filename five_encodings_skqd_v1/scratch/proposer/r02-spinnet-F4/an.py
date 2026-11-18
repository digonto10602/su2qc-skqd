import pickle, numpy as np, sys
D=pickle.load(open("cases.pkl","rb"))
key=sys.argv[1]
d=D[key]; h=d['h']; st=[int(s) for s in d['states']]; n=d['n']; r=d['roles']
L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']
xo=[w for w in r['x']['links'] if w!=L]; yo=[w for w in r['y']['links'] if w!=L]
ctl=[w for w in range(n) if w not in (L,vx,vy)]
print(r, 'ctl',ctl)
bit=lambda s,w:(s>>w)&1
def lab(s):
    sx=bit(s,L)^sum(bit(s,w) for w in xo)%2; sy=bit(s,L)^sum(bit(s,w) for w in yo)%2
    return f"L{bit(s,L)} s{sx}{sy} v{bit(s,vx)}{bit(s,vy)}"
blocks={}
for i,s in enumerate(st):
    c=tuple(bit(s,w) for w in ctl); blocks.setdefault(c,[]).append(i)
for c,idx in sorted(blocks.items()):
    print('ctl',dict(zip(ctl,c)), 'n',len(idx))
    seen=set()
    for i in idx:
        nz=[(lab(st[j]),np.round(h[i,j],4)) for j in range(len(st)) if abs(h[i,j])>1e-12]
        print('   ',lab(st[i]), nz)
