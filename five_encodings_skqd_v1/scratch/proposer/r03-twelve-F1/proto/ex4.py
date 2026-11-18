from explore import *
rt=[('x',1),('x',3),('rccx',1,3,D.AN),('x',1),('x',3),('ch',6,4),('ch',D.AN,0)]
ops=D.P_ops(('rccx',)*4+('ccx',),(0,)*5)
sv=(0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0)
ph=D.solve_phases(ops,S,comps,cent,sv)
G,V=evalG(frame_with(ops,ph,rt))
W=(0,1,2,3,4,5,7)
tgt=target(G,V,W)
print('x0 x1 y0 y1 qmp qm an : coef*2sqrt2')
for p in sorted(tgt): print(format(p,'07b')[::-1], round(tgt[p]*2*np.sqrt(2),3))
