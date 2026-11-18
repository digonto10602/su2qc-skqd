import numpy as np, itertools
terms=[('xo1',), ('vx', 'vy', 'xo1'), (), ('yo1',), ('vy',), ('vx',), ('xo1', 'yo1'), ('vx', 'yo1'), ('vy', 'yo1'), ('vx', 'vy'), ('vx', 'vy', 'yo1'), ('vx', 'vy', 'xo1', 'yo1'), ('vx', 'xo1'), ('vy', 'xo1'), ('vx', 'xo1', 'yo1'), ('vy', 'xo1', 'yo1')]
nodes=[frozenset()]+[frozenset(t) for t in terms if t]
n=len(nodes); print(n)
Dm=np.array([[len(a^b) for b in nodes] for a in nodes])
# Held-Karp from node 0
INF=10**9
N=1<<(n-1)
dp=np.full((N,n),INF,dtype=np.int64)
for j in range(1,n): dp[1<<(j-1),j]=Dm[0,j]
for S in range(1,N):
    row=dp[S]
    if row.min()>=INF: continue
    for j in range(1,n):
        if not (S>>(j-1))&1: continue
        v=row[j]
        if v>=INF: continue
        rem=[k for k in range(1,n) if not (S>>(k-1))&1]
        for k in rem:
            T=S|(1<<(k-1)); nv=v+Dm[j,k]
            if nv<dp[T,k]: dp[T,k]=nv
full=N-1
print('opt', min(dp[full,j]+Dm[j,0] for j in range(1,n)))
