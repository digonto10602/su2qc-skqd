from gen import *
from g2 import mux_best, tail
from explore import sign_space
for kinds in [('ccx',)*5, ('rccx',)*4+('ccx',)]:
    ops=D.P_ops(kinds,(0,)*5)
    sp=sign_space(ops,D.landing_phase)
    for sv in sp:
        ph=D.solve_phases(ops,S,comps,cent,sv)
        print(kinds[0],sv,mux_best(ops,ph,avail=(0,1,2,4,5,7),minw=6,maxw=6))
    print('generic')
    for ph,f in solve_frame_all(ops,tail):
        print(f, mux_best(ops,ph,avail=(0,1,2,4,5,7),minw=6,maxw=6))
