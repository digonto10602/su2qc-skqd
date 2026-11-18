import numpy as np
S=np.load('scratch/proposer/r02-twelve-F1/S.npy'); H=np.load('scratch/proposer/r02-twelve-F1/H.npy')
def lab(s): return ''.join(str((s>>w)&1) for w in range(7))
n=len(S); 
import collections
adj=collections.defaultdict(list)
for i in range(n):
    for k in range(n):
        if abs(H[i,k])>1e-12: adj[i].append(k)
seen=set()
for i in range(n):
    if i in seen or not adj[i]: continue
    comp=[];st=[i]
    while st:
        u=st.pop()
        if u in seen: continue
        seen.add(u);comp.append(u);st+=adj[u]
    cen=[u for u in comp if (S[u]>>6)&1==0]
    print('comp', [ (lab(S[u]), [ (lab(S[k]), int(np.sign(H[u,k].real))) for k in adj[u]]) for u in cen])
print('isolated', [lab(S[i]) for i in range(n) if not adj[i]])
