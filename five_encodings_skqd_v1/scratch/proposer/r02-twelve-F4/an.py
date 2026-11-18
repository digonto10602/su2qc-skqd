import numpy as np
S=np.load("S.npy"); H=np.load("H1.npy"); Hi=np.load("H0.npy")
n=len(S)
def b(s): return format(int(s),'07b')[::-1]  # wire0 first: x0 x1 y0 y1 mp m qj
print("herm",np.abs(H-H.conj().T).max(), "real", np.abs(H.imag).max())
d=np.exp(1j*np.pi/2*(((S>>0)&1)+((S>>1)&1)))
print("eta frame check", np.abs(d.conj()[:,None]*H*d[None,:]-Hi).max(), np.abs(d[:,None]*H*d.conj()[None,:]-Hi).max())
# components
seen=set()
for i in range(n):
    if i in seen: continue
    comp=[i]; st=[i]; seen.add(i)
    while st:
        a=st.pop()
        for j in np.nonzero(np.abs(H[a])>1e-12)[0]:
            if j not in seen: seen.add(j); comp.append(j); st.append(j)
    comp.sort()
    sub=H[np.ix_(comp,comp)]
    ev=np.linalg.eigvalsh(sub)
    print(len(comp),[b(S[k]) for k in comp], np.round(ev,4))
    if len(comp)>1:
        for a in range(len(comp)):
            for c in range(a+1,len(comp)):
                if abs(sub[a,c])>1e-12: print("   ",b(S[comp[a]]),b(S[comp[c]]),np.round(sub[a,c].real,4))
print("diag", np.abs(np.diag(H)).max())
