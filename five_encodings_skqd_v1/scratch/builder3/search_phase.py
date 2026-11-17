import sys, heapq, itertools
sys.path.insert(0,'scratch/builder3')
from search_site import corner_table, to_int
from rccx_opt import RPH, fixable
def gates(nw):
    g=[]
    for t in range(nw): g.append(('x',(t,),0))
    for c in range(nw):
        for t in range(nw):
            if c!=t: g.append(('cx',(c,t),1))
    for t in range(nw):
        for c1 in range(nw):
            for c2 in range(nw):
                if len({t,c1,c2})==3:
                    if c1<c2: g.append(('ccx',(c1,c2,t),6))
                    g.append(('rccx',(c1,c2,t),3))
    return g
def step(g,st):
    imgs,ph=st
    name,q,_=g
    ni=[];np_=[]
    for s,p in zip(imgs,ph):
        if name=='x': s^=1<<q[0]
        elif name=='cx': s^=((s>>q[0])&1)<<q[1]
        else:
            c1,c2,t=q
            if name=='rccx': p=(p+RPH.get(((s>>c1)&1,(s>>c2)&1,(s>>t)&1),0))%4
            s^=(((s>>c1)&(s>>c2))&1)<<t
        ni.append(s);np_.append(p)
    return tuple(ni),tuple(np_)
def dijkstra(start, target, nw, maxcost, maxcz=0):
    gs=gates(nw)
    st0=(start,tuple(0 for _ in start))
    pq=[(0,0,st0)]; best={st0:0}; par={st0:None}; ctr=1
    sols=[]
    while pq:
        c,_,st=heapq.heappop(pq)
        if best[st]<c: continue
        if st[0]==target:
            f=fixable(list(zip(st[0],st[1])),nw,maxcz)
            if f is not None:
                path=[];s=st
                while par[s] is not None:
                    s,g=par[s]; path.append(g)
                return c+len(f[0]),path[::-1],f
        for g in gs:
            nc=c+g[2]
            if nc>maxcost: continue
            ns=step(g,st)
            if best.get(ns,1e9)>nc:
                best[ns]=nc; par[ns]=(st,g); ctr+=1
                heapq.heappush(pq,(nc,ctr,ns))
    return None
if __name__=='__main__':
    rows=corner_table()
    start=tuple(to_int(r[0]) for r in rows)
    for perm in itertools.permutations(range(3)):
        tgt=tuple(sum(r[1][k]<<perm[k] for k in range(3)) for r in rows)
        print(perm,dijkstra(start,tgt,3,9,maxcz=int(sys.argv[1])),flush=True)
