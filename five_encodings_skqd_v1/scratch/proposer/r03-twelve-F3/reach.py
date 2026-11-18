from cubes import *
import pickle
g=P.frame()
_,S,h1=P.h1_of(ctx)
N=256
def gU(it):
    fb=ctx.new_builder(); fb.alloc(1); P.emit(fb,[it]); return Operator(fb.circuit()).data
Us=[gU(it) for it in g]
pre=[np.eye(N)]
for U in Us: pre.append(U@pre[-1])
suf=[np.eye(N)]*(len(Us)+1)
for i in range(len(Us)-1,-1,-1): suf[i]=suf[i+1]@Us[i]
bits=np.array([[(s>>w)&1 for w in range(8)] for s in range(N)])
keys,res=pickle.load(open('signscan.pkl','rb'))
def lamv(V):
    Vs=V[:,S]; G=Vs@h1@Vs.conj().T
    occ=np.abs(Vs).sum(1)>1e-9
    G2=G.copy()
    for s in range(N):
        if s&2: continue
        G2[s,s|2]=0; G2[s|2,s]=0
    if np.abs(G2).max()>1e-9: return None
    return np.array([G[s,s|2] for s in keys])
l0=lamv(pre[-1])
flips=set()
info={}
for pos in range(len(g)+1):
    for w in range(8):
        d=(-1.0)**bits[:,w]
        V=suf[pos]@(d[:,None]*pre[pos])
        l=lamv(V)
        if l is None: continue
        r=l/l0
        if np.max(np.abs(r.imag))>1e-9 or np.max(np.abs(np.abs(r)-1))>1e-9: continue
        v=tuple(int(x<0) for x in r.real)
        if any(v) and v not in info: info[v]=(pos,w)
print(len(info))
# span over GF(2)
basis=[]
def reduce(v,basis):
    v=list(v)
    for b,p in basis:
        if v[p]: v=[x^y for x,y in zip(v,b)]
    return v
for v in info:
    r=reduce(v,basis)
    if any(r):
        p=r.index(1)
        basis=[( [x^y for x,y in zip(b,r)] if b[p] else b, q) for b,q in basis]
        basis.append((r,p))
print('rank',len(basis))
pickle.dump((info,basis),open('reach.pkl','wb'))
# reachable patterns: weak only (first 12), modulo global flip of all incl strong
reach=set()
import itertools
vecs=[b for b,p in basis]
for k in range(1<<len(vecs)):
    v=[0]*len(keys)
    for i in range(len(vecs)):
        if (k>>i)&1: v=[x^y for x,y in zip(v,vecs[i])]
    # normalize strong sign to +: if strong flipped, flip all (global sign = rotation sign)
    if v[-1]: v=[1-x for x in v]
    reach.add(sum(v[i]<<i for i in range(12)))
print('reachable patterns',len(reach))
best=[(k,p) for k,p in res if p in reach]
print(best[:15])
