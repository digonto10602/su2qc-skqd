import numpy as np, itertools
from sim import *
from pairs import pairs
def table(W,n=7):
    P=pairs(W,n)
    rows=[]
    for name,cs,us in P:
        c=cs[0][0]; b=us[0][0]
        rows.append((name,c,b,us[0][1]/cs[0][1] if len(cs)==1 else us[0][1]/cs[0][1]*np.sqrt(2)*0+us[0][1]/cs[0][1]))
    return rows
if __name__=='__main__':
    from design1 import W
    for name,c,b,cp in table(W):
        d=''.join(str(int(x)^int(y)) for x,y in zip(c,b))
        print(name,'c',c,'b',b,'delta',d,'coup',np.round(cp,3))
