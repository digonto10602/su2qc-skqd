import sys,itertools; sys.path.insert(0,".")
import numpy as np
exec(open("gen_wp.py").read().split("# mux controls")[0])
from wtest2 import W_
Hw=np.zeros_like(H1)
for c,a,bq in W:
    for u in (c,a,bq):
        for v in (c,a,bq): Hw[u,v]=H1[u,v]
for drop in ([],[("cz",1,6)]):
    wf2=[g for g in wf if g not in drop]
    V=images(tau7+flags+wf2+[("ch",QJ,d)],9)
    G=V@Hw@V.conj().T
    info=[]
    for c,a,bq in W:
        lc=int(np.argmax(abs(V[:,c]))); lb=lc^(1<<QJ)
        info.append((lc,G[lb,lc]))
    print("drop",drop,[ (bin(l)[2:].zfill(9), np.round(g,3)) for l,g in info])
    centers={l for l,_ in info}
    occ=set(np.nonzero(abs(V).sum(1)>1e-9)[0].tolist())
    others=[x for x in occ if x not in centers and (x^(1<<QJ)) not in centers]
    nonq=[w for w in wires if w!=QJ]
    for nc in range(1,4):
        for ctrl in itertools.combinations(nonq,nc):
            cell=lambda x: tuple((x>>w)&1 for w in ctrl)
            sg={}
            ok=True
            for l,g in info:
                if abs(g.imag)>1e-9: ok=False; break
                s=np.sign(g.real); c_=cell(l)
                if sg.setdefault(c_,s)!=s: ok=False; break
            if ok and all(cell(x) not in sg for x in others): print("  ctrl",ctrl,sg)
