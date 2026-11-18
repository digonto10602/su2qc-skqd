import random
from howell import Quot
from z4 import solve_z4
random.seed(1)
for trial in range(300):
    m=random.randint(3,8); N=random.randint(1,8)
    A=[[random.choice([-1,0,0,1,2]) for _ in range(N)] for _ in range(m)]
    gens=[[A[i][j] for i in range(m)] for j in range(N)]
    Q=Quot(gens,m)
    for _ in range(20):
        y=[random.randrange(4) for _ in range(m)]
        s=solve_z4(A,y) is not None
        r=all(v==0 for v in Q.rep(y))
        assert s==r,(A,y,s,r)
print("ok")
for trial in range(300):
    m=random.randint(3,8); N=random.randint(1,8)
    A=[[random.choice([-1,0,0,1,2]) for _ in range(N)] for _ in range(m)]
    Q=Quot([[A[i][j] for i in range(m)] for j in range(N)],m)
    for _ in range(20):
        x=[random.randrange(4) for _ in range(m)]; y=[random.randrange(4) for _ in range(m)]
        s=solve_z4(A,[a-b for a,b in zip(x,y)]) is not None
        assert s==(Q.rep(x)==Q.rep(y))
print("canon ok")
