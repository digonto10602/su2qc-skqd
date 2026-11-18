import sys; sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
from pipe import *
tauf=[('cx',M,X0),('cx',M,X1),('cx',MP,Y0),('cx',MP,Y1),('cx',QJ,X0),('cx',QJ,Y0),('cx',X0,X1),('cx',X0,Y0),('cx',X0,Y1)]
g=lambda s:''.join(str(bit(apply(tauf,int(s)),w)) for w in (X0,M,MP))
for c,ls in sorted(weak,key=lambda x:g(S[x[0]])):
    f=apply(tauf,int(S[c])); tau=''.join(str(bit(f,w)) for w in (X1,Y0,Y1))
    print(tau,'C',g(S[c]),'leaves(w m mp)',[(g(S[l]),round(H[c,l].real*2*np.sqrt(2))) for l in ls])
