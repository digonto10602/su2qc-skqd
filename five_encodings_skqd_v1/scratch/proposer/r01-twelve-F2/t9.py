import sys; sys.argv=['x','rccx']; sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
from t7 import *
import itertools
flags2=[('x',X1),('x',Y1),('rccx',X1,Y1,A2),('x',X1),('x',Y1)]
srcs=[X1,Y0,Y1,A2]
for k in range(0,3):
    for sub in itertools.combinations(srcs,k):
        for neg in (0,1):
            first=[('cx',s,X0) for s in sub]+([('x',X0)] if neg else [])
            W2=first+W[1:]
            try:
                D2,dc=solveD(tauf+flags2+W2)
                print(sub,neg,'OK D',dc,D2)
            except AssertionError:
                pass
            except TypeError:
                print(sub,neg,'struct ok, no D')
