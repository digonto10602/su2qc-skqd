"""Quotient Z_{2^k}^m / G with solution tracking."""
class QuotK:
    def __init__(self, gens, m, k=3):
        self.m=m; self.mod=1<<k; self.k=k
        N=len(gens)
        mod=self.mod
        pool=[([x%mod for x in g],{i:1}) for i,g in enumerate(gens) if any(x%mod for x in g)]
        self.piv=[]
        def val(x):
            if x%mod==0: return None
            v=0
            while x%2==0: x//=2; v+=1
            return v
        for j in range(m):
            best=None
            for i,(r,c) in enumerate(pool):
                v=val(r[j])
                if v is not None and (best is None or v<best[0]): best=(v,i)
            if best is None: continue
            v,i=best
            r,c=pool.pop(i)
            u=(r[j]>>v)%mod
            inv=pow(u,-1,mod)
            r=[(x*inv)%mod for x in r]; c={a:(b*inv)%mod for a,b in c.items()}
            new=[]
            for (s,cs) in pool:
                if s[j]%mod:
                    f=s[j]>>v
                    s=[(a-f*b)%mod for a,b in zip(s,r)]
                    cs=dict(cs)
                    for a,b in c.items(): cs[a]=(cs.get(a,0)-f*b)%mod
                if any(s): new.append((s,cs))
            mult=1<<(k-v)
            d=[(mult*x)%mod for x in r]
            if any(d): new.append((d,{a:(mult*b)%mod for a,b in c.items()}))
            pool=new
            self.piv.append((j,v,r,c))
    def reduce(self, y):
        mod=self.mod
        y=[x%mod for x in y]; comb={}
        for (j,v,r,c) in self.piv:
            q=y[j]>>v
            if q:
                y=[(a-q*b)%mod for a,b in zip(y,r)]
                for a,b in c.items(): comb[a]=(comb.get(a,0)+q*b)%mod
        return tuple(y),comb
    def rep(self,y): return self.reduce(y)[0]
