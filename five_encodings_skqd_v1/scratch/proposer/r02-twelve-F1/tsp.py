import functools
def tsp(masks):
    pts=[0]+sorted(set(m for m in masks if m))
    n=len(pts); d=[[bin(a^b).count('1') for b in pts] for a in pts]
    INF=10**9
    dp=[[INF]*n for _ in range(1<<n)]
    dp[1][0]=0
    for S in range(1<<n):
        if not S&1: continue
        for j in range(n):
            v=dp[S][j]
            if v>=INF: continue
            for k in range(n):
                if S>>k&1: continue
                nv=v+d[j][k]
                if nv<dp[S|1<<k][k]: dp[S|1<<k][k]=nv
    full=(1<<n)-1
    return min(dp[full][j]+d[j][0] for j in range(n))
if __name__=='__main__':
    orig=[0,8,16,24,1,9,17,25,4,20,2,6,18,22]
    print(tsp(orig), tsp([m^4 for m in orig]))
