import numpy as np, fenc.compress.tasks as T
t=T.get('twelve-hop')
for c in t.cases('full'):
    ctx=c.context(0.37)
    S=list(ctx.states); h=ctx.h
    print('eta',ctx.eta, 'herm', np.abs(h-h.conj().T).max(), 'diag', np.abs(np.diag(h)).max())
    seen=set()
    for i in range(len(S)):
        nz=[(S[j],np.round(h[i,j],4)) for j in range(len(S)) if abs(h[i,j])>1e-12]
        if nz: print(format(S[i],'07b')[::-1], [(format(s,'07b')[::-1],v) for s,v in nz])
    break
