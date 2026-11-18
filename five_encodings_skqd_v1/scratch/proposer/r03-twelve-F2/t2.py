from show import *; from mtest import *
import sys
A2,A3=7,8
flags=flagsA2(A2)+[('rccx',A2,QJ,A3)]
for phx in ['s','sdg']:
  for phm in ['s','sdg']:
    ops=tauf+flags+WB+[(phx,X0),('ch',A2,X0),(phm,M),('ch',A3,M),('ch',QJ,MP)]
    print('==',phx,phm)
    V=show(ops,10,taus=(2,))
