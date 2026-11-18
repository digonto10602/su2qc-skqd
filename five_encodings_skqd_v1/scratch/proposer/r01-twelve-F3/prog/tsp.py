import random, itertools
def tcost(p): return sum(bin(p[i]^p[i+1]).count('1') for i in range(len(p)-1))
def tsp(ms, iters=200, seed=1):
    rnd=random.Random(seed); nodes=[m for m in set(ms) if m]
    best=None
    for it in range(iters):
        rnd.shuffle(nodes); path=[0]+nodes+[0]
        imp=True
        while imp:
            imp=False
            n=len(path)
            for i in range(1,n-2):
                for j in range(i+1,n-1):
                    q=path[:i]+path[i:j+1][::-1]+path[j+1:]
                    if tcost(q)<tcost(path): path=q; imp=True
            for L in (1,2,3):
                for i in range(1,n-1-L+1):
                    seg=path[i:i+L]; rest=path[:i]+path[i+L:]
                    for j in range(1,len(rest)):
                        for sg in (seg,seg[::-1]):
                            q=rest[:j]+sg+rest[j:]
                            if tcost(q)<tcost(path): path=q; imp=True; break
                        if imp: break
                    if imp: break
                if imp: break
        if best is None or tcost(path)<tcost(best): best=path
    return best
if __name__=='__main__':
    MS=[6, 9, 14, 15, 32, 33, 34, 35, 38, 39, 46, 47, 57, 64, 65, 66, 67, 68, 70, 71, 75, 78, 79, 101, 110, 111, 123]
    p=tsp(MS,100); print(tcost(p),p)
