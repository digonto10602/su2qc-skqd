from strongvec import *; from mtest import *
A2,A3=7,8
Cp,L=strong_vecs()
Cm=np.zeros(80,complex); Cm[idx[code(0,0,0,0)]]=1; Cm[idx[code(1,0,0,0)]]=-1; Cm/=np.sqrt(2)
flags=flagsA2(A2)+[('rccx',A2,QJ,A3)]
for phx in ['s','sdg']:
  for phm in ['s','sdg']:
    ops=tauf+flags+WB+[(phx,X0),('ch',A2,X0),(phm,M),('ch',A3,M)]
    print('==',phx,phm); showvec(ops,10,{'C+':Cp,'L':L,'C-':Cm})
