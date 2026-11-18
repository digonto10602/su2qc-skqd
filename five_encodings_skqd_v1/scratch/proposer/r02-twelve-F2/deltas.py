import numpy as np
S=list(np.load("states.npy")); H=np.load("h_(1+0j).npy")
n=len(S)
def b(s): return ''.join(str((s>>w)&1) for w in range(7))
for i in range(n):
    nb=[j for j in range(n) if abs(H[i,j])>1e-12]
    if len(nb)>=2 and (S[i]>>6)&1==0:
        print("C",b(S[i]),"deltas",[b(S[i]^S[j]) for j in nb],"d",b(S[nb[0]]^S[nb[1]]), [np.round(H[i,j].real/0.35355,2) for j in nb])
