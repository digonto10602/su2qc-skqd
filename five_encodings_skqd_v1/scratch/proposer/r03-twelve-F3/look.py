import pickle, numpy as np
D=pickle.load(open('scratch/proposer/r02-twelve-F3/data.pkl','rb'))
names=['x0','x1','y0','y1','mp','m','j']
for k in D:
    eta,S,H=D[k]; print(k, eta, len(S))
eta,S,H=D['eta=+1']; S=[int(s) for s in S]
H=np.asarray(H)
def f(s): return ''.join(str((s>>w)&1) for w in range(7))
# connected components
import collections
adj=collections.defaultdict(list)
for i in range(len(S)):
    for j in range(len(S)):
        if i!=j and abs(H[i,j])>1e-12: adj[i].append(j)
seen=set()
for i in range(len(S)):
    if i in seen: continue
    comp=[];st=[i]
    while st:
        u=st.pop()
        if u in seen: continue
        seen.add(u); comp.append(u); st+= adj[u]
    sub=H[np.ix_(comp,comp)]
    ev=np.linalg.eigvalsh(sub)
    print(len(comp), [f(S[c]) for c in comp], np.round(ev,4), 'diag',np.round(np.diag(sub).real,3))
