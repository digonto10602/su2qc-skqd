from explore import *
NEG=[('x',1),('x',3),('rccx',1,3,D.AN),('x',1),('x',3)]
def ch0(c,pol):
    if c is None: return [('h',0)]
    pre=[] if pol else [('x',c)]
    return pre+[('ch',c,0)]+pre
RT={}
RT['an']=(NEG+[('ch',6,4),('ch',D.AN,0)],3+2)
for c in [1,2,3,4,5]:
    for pol in [0,1]:
        RT[f'c{c}{pol}']=([('ch',6,4)]+ch0(c,pol),2)
RT['h0']=([('ch',6,4),('h',0)],1)
RT['noh0']=([('ch',6,4)],1)
kinds=('rccx',)*4+('ccx',)
res=[]
for sw in itertools.product([0,1],repeat=4):
  sw=sw+(0,)
  ops=D.P_ops(kinds,sw)
  for tn,tf in TAILS.items():
    sp=sign_space(ops,tf)
    if sp is None: continue
    for rn,(rt,rc) in RT.items():
      for sv in sp[:1]:
        # solve with this sign
        D_land=D.landing_phase
        D.landing_phase=tf
        ph=D.solve_phases(ops,S,comps,cent,sv)
        D.landing_phase=D_land
        g=frame_with(ops,ph,rt)
        G,V=evalG(g)
        ok=pivot_ok(G)
        res.append((ok,sw,tn,rn,len(sp)))
        if ok: print(sw,tn,rn,len(sp),flush=True)
print(sum(r[0] for r in res),len(res))
