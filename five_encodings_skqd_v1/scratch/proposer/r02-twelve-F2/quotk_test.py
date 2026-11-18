import random, itertools
from quotk import QuotK
random.seed(2)
for k in (2,3):
    mod=1<<k
    for trial in range(200):
        m=random.randint(2,6); N=random.randint(1,6)
        gens=[[random.choice([-1,0,0,1,2,4]) for _ in range(m)] for _ in range(N)]
        Q=QuotK(gens,m,k)
        # brute force image
        img=set()
        for coefs in itertools.product(range(mod),repeat=N):
            img.add(tuple(sum(c*g[i] for c,g in zip(coefs,gens))%mod for i in range(m)))
        for _ in range(30):
            y=[random.randrange(mod) for _ in range(m)]
            r,comb=Q.reduce(y)
            inimg=tuple(y) in img
            assert inimg==(all(v==0 for v in r)),(gens,y)
            if inimg:
                z=[sum(comb.get(i,0)*gens[i][e] for i in range(N))%mod for e in range(m)]
                assert z==[x%mod for x in y]
            x2=[random.randrange(mod) for _ in range(m)]
            same=tuple((a-b)%mod for a,b in zip(y,x2)) in img
            assert same==(Q.rep(y)==Q.rep(x2))
print("ok")
