import numpy as np, sys
sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
from data import *
ctx,S,H = load()
n=len(S)
seen=[-1]*n; comps=[]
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
        print('---')
        for a in comp:
            print(bs(S[a]), desc(S[a]), [ (desc(S[b]), round(H[a,b].real*2*np.sqrt(2),3)) for b in comp if abs(H[a,b])>1e-12])
