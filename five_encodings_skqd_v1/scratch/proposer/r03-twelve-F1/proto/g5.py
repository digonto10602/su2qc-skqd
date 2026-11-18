from gen import *
from explore import sparse_fit, tour, target, sign_space
import random
random.seed(1)
ops=D.P_ops(('rccxc',)*4+('rccx',),(0,)*5,((13,('cs',3,4,1)),))
sp=sign_space(ops,D.landing_phase)
W=(0,1,2,4,5,7)
WAL=np.array([[(-1)**bin(p&m).count('1') for m in range(64)] for p in range(64)],float)
for sv in sp:
    ph=D.solve_phases(ops,S,comps,cent,sv)
    g=D.frame_gates(ops,ph); U=unitary(g); V=U[:,S]; G=V@H@V.conj().T
    tgt=target(G,V,W); pats=sorted(tgt); t=np.array([tgt[p] for p in pats]); Wm=WAL[pats]
    def ok(sup):
        cc=np.linalg.lstsq(Wm[:,sup],t,rcond=None)[0]; return np.abs(Wm[:,sup]@cc-t).max()<1e-9
    sup,c=sparse_fit(tgt,6); sup=list(sup)
    cur=tour([m for m in sup if m]); best=(cur,sup)
    for it in range(3000):
        s2=list(sup)
        # random move: swap one in/out, or remove
        mv=random.random()
        if mv<0.7:
            i=random.randrange(len(s2)); s2[i]=random.choice([m for m in range(64) if m not in s2])
        else:
            s2.pop(random.randrange(len(s2)))
        if not ok(s2): continue
        tc=tour([m for m in s2 if m])
        if tc<=cur:
            sup=s2; cur=tc
            if tc<best[0]: best=(tc,list(s2)); print(sv,'improved',tc,len(s2),flush=True)
    print(sv,'best',best)
