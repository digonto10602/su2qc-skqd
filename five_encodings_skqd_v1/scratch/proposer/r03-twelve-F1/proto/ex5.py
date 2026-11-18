from explore import *
import sys
rt=[('x',1),('x',3),('rccx',1,3,D.AN),('x',1),('x',3),('ch',6,4),('ch',D.AN,0)]
ops=D.P_ops(('rccx',)*4+('ccx',),(0,)*5)
sp=sign_space(ops,D.landing_phase)
res=[]
svi=int(sys.argv[1])
for sv in sp[svi:svi+1]:
    ph=D.solve_phases(ops,S,comps,cent,sv)
    base=frame_with(ops,ph,rt)
    lits=[0,1,2,3,4,5,7]
    for a,b in itertools.combinations(lits,2):
        for pa in (0,1):
            for pb in (0,1):
                fl=[]
                if not pa: fl.append(('x',a))
                if not pb: fl.append(('x',b))
                g=base+fl+[('ccx',a,b,8)]+fl
                qc=QuantumCircuit(9)
                for gg in g: getattr(qc,gg[0])(*[7 if q==D.AN else q for q in gg[1:]])
                V=Operator(qc).data[:,S]; G=V@H@V.conj().T
                best=None
                for nb in range(1,5):
                    for Wr in itertools.combinations(lits,nb):
                        W=(8,)+Wr
                        tgt=target(G,V,W)
                        if tgt is None: continue
                        sup,c=sparse_fit(tgt,nb+1)
                        tc=tour([m for m in sup if m])
                        if best is None or tc<best[0]: best=(tc,W,sup)
                if best and best[0]<=16: print(best[0],sv,(a,pa,b,pb),best[1],best[2],flush=True)
