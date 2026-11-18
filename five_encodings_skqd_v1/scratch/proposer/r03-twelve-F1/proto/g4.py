from gen import *
from g2 import tail
from explore import sparse_fit, tour, sign_space
import sys, pickle
ops=D.P_ops(('rccx',)*4+('ccx',),(0,)*5)
sp=sign_space(ops,D.landing_phase)
ph=D.solve_phases(ops,S,comps,cent,sp[0])
g=D.frame_gates(ops,ph)
U=unitary(g); V=U[:,S]; G=V@H@V.conj().T
# slot -> comp
compof={}
for ci,c in enumerate(comps):
    for s in c: compof[s]=ci
W=tuple(int(x) for x in sys.argv[1].split(','))
slots={}  # pattern -> (value, comp or None)
occ=np.nonzero(np.abs(V).sum(axis=1)>1e-9)[0]
for a in occ:
    s=int(a)&~64
    pat=sum(((s>>w)&1)<<i for i,w in enumerate(W)); val=G[s,s|64].real
    # comp of slot: which comp's states have weight on s or s|64
    cs=set()
    for x in (s,s|64):
        idx=np.nonzero(np.abs(V[x])>1e-9)[0]
        for i in idx: cs.add(compof.get(i,-1))
    cs.discard(-1)
    slots.setdefault(pat,[]).append((val,tuple(sorted(cs)) if abs(val)>1e-9 else ()))
res=[]
for sv in itertools.product([0,1],repeat=len(comps)):
    tgt={}; ok=True
    for pat,lst in slots.items():
        vals=set()
        for val,cs in lst:
            v=val
            for ci in cs: 
                if sv[ci]: v=-v
            vals.add(round(v,9))
        if len(vals)>1: ok=False; break
        tgt[pat]=vals.pop()
    if not ok: continue
    sup,c=sparse_fit(tgt,len(W)); tc=tour([m for m in sup if m])
    res.append((tc,len(sup),sv))
res.sort()
print(W,len(res))
for r in res[:12]: print(r)
pickle.dump(res,open(f'g4_{"_".join(map(str,W))}.pkl','wb'))
