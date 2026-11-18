import itertools
def pnet(support, k, B=3000, maxd=40):
    """wires 0..k-1 = W vars, wire k = target qj. terms: parity (1<<k)|m for m in support.
    returns (cost, list of (ctrl,tgt) and rotation markers)"""
    tq=k; n=k+1
    targets=frozenset(((1<<k)|m) for m in support)
    init=tuple(1<<i for i in range(n))
    def hits(st,rem):
        return rem-frozenset(st)
    rem0=hits(init,targets)
    def hcost(st,rem):
        wrong=sum(1 for i,m in enumerate(st) if m!=(1<<i))
        return max(len(rem), 0)+ (0 if not rem else 0) + (wrong+1)//2 if rem else wrong
    beam={ (init,rem0): (0,[]) }
    best=None
    for d in range(maxd):
        nb={}
        for (st,rem),(g,path) in beam.items():
            for a in range(n):
                for b in range(n):
                    if a==b: continue
                    s2=list(st); s2[b]^=st[a]; s2=tuple(s2)
                    r2=rem-{s2[b]}
                    key=(s2,r2)
                    if key in nb and nb[key][0]<=g+1: continue
                    nb[key]=(g+1,path+[(a,b)])
        beam={}
        for key,(g,path) in nb.items():
            st,rem=key
            if not rem and all(m==(1<<i) for i,m in enumerate(st)):
                if best is None or g<best[0]: best=(g,path)
        if best is not None and best[0]<=d+1: break
        items=sorted(nb.items(),key=lambda kv: kv[1][0]+hcost(*kv[0]))[:B]
        beam=dict(items)
    return best
if __name__=='__main__':
    import sys
    sup=[2, 3, 6, 10, 11, 14, 18, 19, 20, 26, 27, 28, 39, 47, 53, 61]
    for B in [500,3000,10000]:
        r=pnet(sup,6,B=B); print(B,r[0] if r else None)
