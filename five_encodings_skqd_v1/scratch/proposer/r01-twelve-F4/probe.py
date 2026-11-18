import numpy as np, inspect
from fenc.compress import tasks
t = tasks.get('twelve-hop')
np.set_printoptions(linewidth=200, precision=4, suppress=True)
for c in t.cases("full")[1:2]:
    print(c.key, inspect.signature(c.context))
    try:
        ctx = c.context(0.37)
    except TypeError:
        ctx = c.context()
    print(ctx.wires, ctx.eta, ctx.n_data)
    S = np.asarray(ctx.states); H = np.asarray(ctx.h)
    print(len(S), H.shape)
    # print states as bit strings wire order x0 x1 y0 y1 qmp qm qj
    def bs(s): return ''.join(str((s>>w)&1) for w in range(7))
    ev = np.linalg.eigvalsh(H); print(np.round(ev,6))
    # components
    n=len(S); seen=[-1]*n; comps=[]
    for i in range(n):
        if seen[i]>=0: continue
        st=[i]; seen[i]=len(comps); comp=[]
        while st:
            a=st.pop(); comp.append(a)
            for j in range(n):
                if abs(H[a,j])>1e-12 and seen[j]<0: seen[j]=len(comps); st.append(j)
        comps.append(sorted(comp))
    for comp in comps:
        if len(comp)>1:
            print([bs(S[a]) for a in comp], np.round(H[np.ix_(comp,comp)],4).tolist())
    print('isolated', [bs(S[a]) for comp in comps if len(comp)==1 for a in comp])
    print('diag', set(np.round(np.diag(H).real,6)))
