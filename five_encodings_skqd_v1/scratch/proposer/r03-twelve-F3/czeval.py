from evalc import *
import pickle, itertools
info,cz=pickle.load(open('reach2.pkl','rb'))
ns=load((0,3,0,3,3,2),[('s',19,0)])
g0=ns['frame']()
def with_ins(ins):
    g=list(g0)
    for pos,it in sorted(ins,key=lambda x:-x[0]):
        g=g[:pos]+[it]+g[pos:]
    return g
res=[]
cands=[(v,(p,w1,w2)) for v,(p,w1,w2) in cz.items()]
zs=[(v,(p,w)) for v,(p,w) in info.items()]
for v,(p,w1,w2) in cands:
    for zsub in [[]]+[[z] for z in zs]+[zs]:
        ins=[(p,('cz',w1,w2))]+[(pp,('z',ww)) for _, (pp,ww) in zsub]
        g=with_ins(ins)
        ns['frame']=lambda g=g: g
        lam=lam_of(ns)
        if lam is None: print('bad'); continue
        mc=mux_cost(lam,seeds=2,restarts=3,trestarts=30)
        res.append((mc[0]+2,mc[0],mc[1],ins))
        print(res[-1][:3],ins,flush=True)
res.sort(key=lambda r:r[0]); print('BEST',res[:5])
