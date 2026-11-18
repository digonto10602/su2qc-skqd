import numpy as np, itertools
def walsh(f, n):
    # f: array length 2^n ; returns coefficients c_m with f(s)=sum c_m (-1)^{m.s}
    N=1<<n; c=np.zeros(N)
    for m in range(N):
        c[m]=sum(f[s]*(-1)**bin(m&s).count('1') for s in range(N))/N
    return c
# bits: 0 x0,1 px,2 v0,3 py,4 mp,5 m
f=np.zeros(64)
for s in range(64):
    x0,px,v0,py,mp,m=[(s>>k)&1 for k in range(6)]
    if m or mp: continue
    g=0.5*(px or py) + (1 if (not px and not py and v0 and not x0) else 0)
    f[s]=g
c=walsh(f,6); print('terms',sum(abs(c)>1e-12))
