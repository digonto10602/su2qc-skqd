import sys; sys.argv=['x','ccx']; sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
import t7, itertools
from t7 import *
Wx=[('cx',A1,X0),('cx',M,MP),('x',X1),('T',X1,MP,M),('x',X1),('cx',M,X0),('T',QJ,X0,M),('cx',M,X0),
   ('cx',X1,Y1),('x',Y1),('cx',MP,M),('T',Y1,M,MP),('cx',MP,M),('x',Y1),('cx',X1,Y1),
   ('x',Y0),('T',QJ,Y0,M),('x',Y0)]
for choice in itertools.product((0,1,2),repeat=4):
    W2=[];k=0
    for o in Wx:
        if o[0]=='T':
            c=choice[k];k+=1;_,a,b,t=o
            W2.append(('ccx',a,b,t) if c==0 else (('rccx',a,b,t) if c==1 else ('rccx',b,a,t)))
        else: W2.append(o)
    try:
        D,dc=solveD(pre+W2)
    except TypeError:
        continue
    print(choice, 'W',cx_count(W2),'D',dc,'side',cx_count(W2)+dc)
