from explore import *
NEG=[('x',1),('x',3),('rccx',1,3,D.AN),('x',1),('x',3)]
rt=NEG+[('ch',6,4),('ch',D.AN,0)]
kinds=('rccx',)*4+('ccx',)
allres=[]
for sw in itertools.product([0,1],repeat=3):
  sw=(sw[0],sw[1],sw[2],0,0)
  ops=D.P_ops(kinds,sw)
  sp=sign_space(ops,D.landing_phase)
  for sv in sp:
    ph=D.solve_phases(ops,S,comps,cent,sv)
    G,V=evalG(frame_with(ops,ph,rt))
    assert pivot_ok(G)
    b=best_mux(G,V,[0,1,2,3,4,5,7],minw=3)
    allres.append((b[0],sw,sv,b[1],b[2],sum(1 for v in ph.values() if v%2)))
    print(allres[-1],flush=True)
