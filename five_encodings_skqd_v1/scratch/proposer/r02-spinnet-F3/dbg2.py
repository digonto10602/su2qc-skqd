import sys; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
from tool import *
import proto
key=sys.argv[1]
ctx=load(key)
fr=proto.frames(ctx)
nt=fr[0][1]
P=Prob(ctx,nanc=nt-ctx.n_data)
L=ctx.roles['link']
best=None
for ops,_ in fr:
    WC=P.frame(ops)
    Hf=WC@P.h@WC.conj().T
    I,J=np.nonzero(np.abs(Hf)>1e-9)
    nb=sum(1 for i,j in zip(I,J) if i^j!=1<<L)
    im=np.abs(Hf.imag).max()
    if best is None or (nb,im)<best[0]:
        best=((nb,im),ops,Hf)
print(best[0]); print(best[1])
Hf=best[2]
for i,j in zip(*np.nonzero(np.abs(Hf)>1e-9)):
    if i<j and i^j!=1<<L:
        print(format(i,'0%db'%P.n)[::-1],format(j,'0%db'%P.n)[::-1],np.round(Hf[i,j],3))
