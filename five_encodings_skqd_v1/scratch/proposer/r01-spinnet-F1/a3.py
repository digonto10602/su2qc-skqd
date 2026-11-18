from common import *
from collections import Counter
for ctx in ctxs():
    r=ctx.roles; L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']; n=ctx.n_data
    st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h); N=len(st)
    adj=np.abs(h)>1e-12; seen=[0]*N; comps=[]
    for i in range(N):
        if seen[i]: continue
        stack=[i]; seen[i]=1; c=[]
        while stack:
            j=stack.pop(); c.append(j)
            for k in np.nonzero(adj[j])[0]:
                if not seen[k]: seen[k]=1; stack.append(k)
        comps.append(sorted(c))
    shapes=Counter()
    for c in comps:
        s0=[i for i in c if not (st[i]>>L)&1]; s1=[i for i in c if (st[i]>>L)&1]
        A=h[np.ix_(s1,s0)]
        sv=np.linalg.svd(A,compute_uv=False) if A.size else []
        mods=tuple(sorted(set(np.round(np.abs(A[np.abs(A)>1e-12])**2,4))))
        shapes[(len(s0),len(s1),tuple(np.round(sv,3)),mods)]+=1
    print(ctx.case, dict(shapes))
