import sys; sys.path.insert(0,'.')
from comps import *
X0,X1,Y0,Y1,MP,M,QJ=range(7)
TAU = [("cx", QJ, X0), ("cx", X0, X1), ("cx", M, X0), ("cx", QJ, Y0), ("cx", Y0, Y1), ("cx", X0, Y0), ("cx", MP, Y0)]
ctx=[c for c in ctxs() if abs(c.eta-1)<1e-9][0]; S=list(ctx.states)
def b7(s): return ''.join(str((s>>w)&1) for w in range(7))
def perm(ops,n=7):
    out={}
    for s in S:
        sim=Sim(n,[s]).run(ops); v=sim.mat()[:,0]; i=int(np.argmax(abs(v))); out[s]=(i,v[i])
    return out
P=perm(TAU)
from collections import defaultdict
blk=defaultdict(list)
for s in S:
    t,_=P[s]; blk[((t>>1)&1,(t>>2)&1,(t>>3)&1)].append(t)
for comp in components(ctx):
    if len(comp)==1: continue
    pr=[]
    for i in comp:
        for j in comp:
            if i<j and abs(ctx.h[i,j])>1e-12:
                a,pa=P[S[i]]; b,pb=P[S[j]]
                pr.append((b7(a),b7(b),int(np.round((np.conj(pa)*ctx.h[i,j]*pb).real*2*np.sqrt(2)))))
    print('tau',b7(P[S[comp[0]]][0])[1:4], pr)
for k,v in sorted(blk.items()):
    print(k, sorted(''.join(b7(t)[i] for i in (0,4,5,6)) for t in v))
