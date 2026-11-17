"""Search for reversible circuits (x, cx, ccx) that map the valid local LSH codes of a site to flux-form codes."""
import heapq, itertools, sys

def corner_table():
    # wires: 0=n_l 1=n_i 2=n_o ; value bit i = wire i
    rows = []
    for a in (0,1):
        for b in (0,1):
            for c in (0,1):
                NL = a + c*(1-b); NR = a + b*(1-c)
                if NL>1 or NR>1: continue
                n = b+c
                v = n//2 if NL==NR else 0
                rows.append(((a,b,c),(NL,NR,v)))
    return rows

def interior_table():
    rows = []
    for l12 in (0,1):
      for l2v in (0,1):
        for lv1 in (0,1):
          N1=lv1+l12; N2=l12+l2v; Nv=l2v+lv1
          if N1>1 or N2>1: continue
          for a in (0,1):
            for b in (0,1):
              for c in (0,1):
                NL = a + c*(1-b); NR = a + b*(1-c)
                if NR>1 or NL!=Nv: continue
                n=b+c
                f=(N1,N2,NR)
                if sum(f)%2==0: v=n//2
                elif sum(f)==1: v=0
                else: v=int(Nv==2)
                rows.append(((l12,l2v,lv1,a,b,c),(N1,N2,NR,v)))
    return rows

def gates(nw):
    g=[]
    for t in range(nw): g.append(('x',(t,),0))
    for c in range(nw):
        for t in range(nw):
            if c!=t: g.append(('cx',(c,t),1))
    for t in range(nw):
        for c1 in range(nw):
            for c2 in range(c1+1,nw):
                if t not in (c1,c2): g.append(('ccx',(c1,c2,t),6))
    return g

def apply(g, st):
    name,q,_=g
    if name=='x':
        m=1<<q[0]; return tuple(s^m for s in st)
    if name=='cx':
        c,t=q; return tuple(s^(((s>>c)&1)<<t) for s in st)
    c1,c2,t=q
    return tuple(s^((((s>>c1)&(s>>c2))&1)<<t) for s in st)

def search(start, target, nw, weight=1.0, maxexp=2_000_000, gset=None):
    gs = gset or gates(nw)
    def h(st):
        return sum(bin(a^b).count('1') for a,b in zip(st,target))
    pq=[(weight*h(start),0,start)]
    best={start:0}; par={start:None}
    n=0
    while pq:
        f,cost,st=heapq.heappop(pq)
        if best.get(st,1e9)<cost: continue
        if st==target:
            path=[]
            while par[st] is not None:
                st,g=par[st]; path.append(g)
            return cost,path[::-1]
        n+=1
        if n>maxexp: return None
        for g in gs:
            ns=apply(g,st); nc=cost+g[2]
            if best.get(ns,1e9)>nc:
                best[ns]=nc; par[ns]=(st,g)
                heapq.heappush(pq,(nc+weight*h(ns),nc,ns))
    return None

def to_int(bits): return sum(b<<i for i,b in enumerate(bits))

if __name__=='__main__':
    which=sys.argv[1]
    if which=='corner':
        rows=corner_table(); nw=3
        res=[]
        for perm in itertools.permutations(range(3)):   # target wire of (f1,f2,v)
            start=tuple(to_int(r[0]) for r in rows)
            tgt=tuple(sum(r[1][k]<<perm[k] for k in range(3)) for r in rows)
            out=search(start,tgt,nw,weight=1.0)
            print(perm,out,flush=True)
