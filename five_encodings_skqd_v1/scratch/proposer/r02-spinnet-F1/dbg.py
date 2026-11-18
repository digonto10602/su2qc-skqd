import sys
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from search1 import *
t = tasks.get("spinnet-hop")
c=[c for c in t.cases("full") if c.key=='2x2-hop1'][0]
ctx=c.context(0.37)
L, vx, vy, xo, yo, btw = analyse(ctx)
print(L,vx,vy,xo,yo,btw)
st=[int(s) for s in ctx.states]; n=ctx.n_data
h=np.asarray(ctx.h)
def dense(ops,n):
    N=2**n; U=np.eye(N,dtype=complex)
    st=(np.arange(N,dtype=np.int64),np.arange(N,dtype=np.int64),np.ones(N,complex),N)
    idx,col,amp,_=run(st,ops)
    U=np.zeros((N,N),complex); U[idx,col]=amp; return U
a,b=xo[0],yo[0]
for name,ops in [('M',[('cx',a,b)]),('V',[('cx',a,b),('cx',vx,vy),('ch',vy,vx)])]:
    W=dense(ops,n)
    P=np.zeros((2**n,len(st))); P[st,range(len(st))]=1
    G=W@P@h@P.T@W.conj().T
    print(name)
    for i in range(2**n):
        for j in range(i+1,2**n):
            if abs(G[i,j])>1e-9: print("  ",format(i,'05b')[::-1],format(j,'05b')[::-1],np.round(G[i,j],3))
