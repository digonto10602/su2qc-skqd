import random, itertools
def pc(x): return bin(x).count('1')
def cost(p): return sum(pc(a^b) for a,b in zip(p,p[1:]))
def opt(pts, restarts=300, seed=0):
    rng=random.Random(seed); best=None
    pts=[m for m in pts if m!=0]
    for r in range(restarts):
        p=[0]+rng.sample(pts,len(pts))+[0]
        improved=True
        while improved:
            improved=False
            n=len(p)
            for i in range(1,n-2):
                for j in range(i+1,n-1):
                    d=pc(p[i-1]^p[j])+pc(p[i]^p[j+1])-pc(p[i-1]^p[i])-pc(p[j]^p[j+1])
                    if d<0: p[i:j+1]=p[i:j+1][::-1]; improved=True
            for L in (1,2,3):
                for i in range(1,len(p)-L):
                    seg=p[i:i+L]; rest=p[:i]+p[i+L:]
                    base=cost(p)
                    for j in range(1,len(rest)):
                        for s in (seg,seg[::-1]):
                            q=rest[:j]+s+rest[j:]
                            if cost(q)<base: p=q; base=cost(q); improved=True
        c=cost(p)
        if best is None or c<best[0]: best=(c,p)
    return best
if __name__=='__main__':
    MASKS = [0, 1, 8, 20, 21, 24, 32, 33, 38, 39, 42, 43, 48, 53, 56, 57, 82, 86, 96, 97, 102, 103, 106, 107, 110, 120, 121, 126]
    PATH = [0, 8, 24, 56, 57, 121, 120, 126, 110, 106, 42, 43, 107, 103, 102, 38, 39, 53, 21, 20, 86, 82, 48, 32, 96, 97, 33, 1, 0]
    print('parent', cost(PATH))
    print(opt(MASKS,restarts=200))
