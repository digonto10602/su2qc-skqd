import sys; sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
from pipe import *
tauf=[('cx',M,X0),('cx',M,X1),('cx',MP,Y0),('cx',MP,Y1),('cx',QJ,X0),('cx',QJ,Y0),('cx',X0,X1),('cx',X0,Y0),('cx',X0,Y1)]
for i in range(n):
    f=apply(tauf,int(S[i]))
    if ''.join(str(bit(f,w)) for w in (X1,Y0,Y1))=='011':
        print(''.join(str(bit(f,w)) for w in (X0,M,MP,QJ)), desc(S[i]), [(''.join(str(bit(apply(tauf,int(S[j])),w)) for w in (X0,M,MP,QJ)), round(H[i,j].real*2*np.sqrt(2))) for j in adj[i]])
print(np.abs(H.imag).max())
