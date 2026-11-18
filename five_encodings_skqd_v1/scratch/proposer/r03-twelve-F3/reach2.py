exec(open('reach.py').read().split("print(len(info))")[0])
import itertools
cz={}
for pos in range(len(g)+1):
    for w1,w2 in itertools.combinations(range(8),2):
        d=(-1.0)**(bits[:,w1]*bits[:,w2])
        V=suf[pos]@(d[:,None]*pre[pos])
        l=lamv(V)
        if l is None: continue
        r=l/l0
        if np.max(np.abs(r.imag))>1e-9 or np.max(np.abs(np.abs(r)-1))>1e-9: continue
        v=tuple(int(x<0) for x in r.real)
        if any(v) and v not in cz and v not in info: cz[v]=(pos,w1,w2)
print('cz vectors',len(cz))
pickle.dump((info,cz),open('reach2.pkl','wb'))
# evaluate: patterns with 0,1,2 CZ
def norm(v):
    v=list(v)
    if v[-1]: v=[1-x for x in v]
    return sum(v[i]<<i for i in range(12))
Zs=[list(v) for v in info]
zspan=[[0]*13]
for z in Zs:
    zspan=zspan+[[a^b for a,b in zip(x,z)] for x in zspan]
rd=dict((p,k) for k,p in res)
out=[]
czl=list(cz.items())
for v,g1 in czl:
    for zz in zspan:
        p=norm([a^b for a,b in zip(v,zz)]); out.append((rd[p]+2,1,p,g1))
for (v1,g1),(v2,g2) in itertools.combinations(czl,2):
    for zz in zspan:
        p=norm([a^b^c for a,b,c in zip(v1,v2,zz)]); out.append((rd[p]+4,2,p,g1,g2))
out.sort(); print(out[:20])
