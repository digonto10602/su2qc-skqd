from explore import *
def ch0(c,pol):
    if c is None: return [('h',0)]
    pre=[] if pol else [('x',c)]
    return pre+[('ch',c,0)]+pre
RT={}
for c in [1,2,3,4,5,6]:
    for pol in [0,1]:
        RT[f'c{c}{pol}']=[('ch',6,4)]+ch0(c,pol)
RT['h0']=[('ch',6,4),('h',0)]
kinds=('rccx',)*4+('ccx',)
sw=(0,)*5
ops=D.P_ops(kinds,sw)
for tn in ['ccz','both']:
    tf=TAILS[tn]
    sp=sign_space(ops,tf)
    print(tn,len(sp))
    for rn,rt in RT.items():
      for sv in sp:
        D_land=D.landing_phase; D.landing_phase=tf
        ph=D.solve_phases(ops,S,comps,cent,sv)
        D.landing_phase=D_land
        G,V=evalG(frame_with(ops,ph,rt))
        if pivot_ok(G): print('OK',tn,rn,sv)
