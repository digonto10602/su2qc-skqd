from evalk import *
import pickle
info,basis=pickle.load(open('reach.pkl','rb'))
info2,cz=pickle.load(open('reach2.pkl','rb'))
K=[('rccx',0,0,7,0,6),('rccx',2,0,3,0,0)]
ns=loadk((0,3,0,3,3,2),[('s',19,0)],K)
g0=ns['frame']()
print(list(info.values()))
import itertools
items=list(info.values())
for sub in itertools.chain.from_iterable(itertools.combinations(items,r) for r in range(1,len(items)+1)):
    g=list(g0)
    for pos,w in sorted(sub,key=lambda x:-x[0]): g=g[:pos]+[('z',w)]+g[pos:]
    ns['frame']=lambda g=g: g
    lam=lam_of(ns)
    print(sub, None if lam is None else mux_cost(lam,seeds=3)[:2], flush=True)
