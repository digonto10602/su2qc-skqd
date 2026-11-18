import numpy as np
S=np.load('S.npy'); H=np.load('H.npy')
def lab(s): return ''.join(str((s>>w)&1) for w in range(7))
n=len(S); seen=[-1]*n; comps=[]
for i in range(n):
    if seen[i]>=0: continue
    st=[i]; seen[i]=len(comps); comp=[]
    while st:
        a=st.pop(); comp.append(a)
        for j in range(n):
            if abs(H[a,j])>1e-12 and seen[j]<0: seen[j]=len(comps); st.append(j)
    comps.append(sorted(comp))
print('wires x0 x1 y0 y1 qmp qm qj')
for comp in comps:
    if len(comp)>1:
        print([lab(S[a]) for a in comp])
        M=H[np.ix_(comp,comp)]*2*np.sqrt(2)
        for a in range(len(comp)):
            for b in range(a+1,len(comp)):
                if abs(M[a,b])>1e-9: print('   ',lab(S[comp[a]]),lab(S[comp[b]]),np.round(M[a,b],4))
print('diag',np.abs(np.diag(H)).max())
