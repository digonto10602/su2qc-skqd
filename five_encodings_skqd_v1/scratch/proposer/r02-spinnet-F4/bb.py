import itertools, time
def tour_exact(ts, ub=None, maxnodes=200000):
    nodes=[frozenset()]+[t for t in ts if t]
    has_empty = any(not t for t in ts)
    n=len(nodes)
    D=[[len(nodes[i]^nodes[j]) for j in range(n)] for i in range(n)]
    nn=[sorted(range(n),key=lambda k:(D[i][k],k)) for i in range(n)]
    mind=[min(D[i][j] for j in range(n) if j!=i) if n>1 else 0 for i in range(n)]
    best=[ub if ub is not None else 10**9, None]
    cnt=[0]
    vis=[False]*n; vis[0]=True
    order=[0]
    def rec(cur,cost,rem_lb,left):
        cnt[0]+=1
        if cnt[0]>maxnodes: return
        if left==0:
            c=cost+D[cur][0]
            if c<best[0]: best[0]=c; best[1]=list(order)
            return
        if cost+rem_lb+mind[0]*0+1>best[0]: return
        for k in nn[cur]:
            if vis[k]: continue
            c=cost+D[cur][k]
            if c+ (rem_lb-mind[k]) + 1 > best[0]: continue
            vis[k]=True; order.append(k)
            rec(k,c,rem_lb-mind[k],left-1)
            order.pop(); vis[k]=False
    rec(0,0,sum(mind[1:]),n-1)
    if best[1] is None: return None
    return best[0],[nodes[i] for i in best[1][1:]]
terms=[('xo1',), ('vx', 'vy', 'xo1'), (), ('yo1',), ('vy',), ('vx',), ('xo1', 'yo1'), ('vx', 'yo1'), ('vy', 'yo1'), ('vx', 'vy'), ('vx', 'vy', 'yo1'), ('vx', 'vy', 'xo1', 'yo1'), ('vx', 'xo1'), ('vy', 'xo1'), ('vx', 'xo1', 'yo1'), ('vy', 'xo1', 'yo1')]
t0=time.time(); r=tour_exact([frozenset(t) for t in terms],ub=19); print(r[0],time.time()-t0)
