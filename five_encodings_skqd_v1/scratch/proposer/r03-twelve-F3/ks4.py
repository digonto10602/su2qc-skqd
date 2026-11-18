exec(open('killsearch.py').read().split("KILL=[")[0])
gates=[('k',a,pa,c,pc,t) for t in W for a,c in itertools.combinations([w for w in W if w!=t],2) for pa in (0,1) for pc in (0,1)]
base=[('k',0,0,7,0,6),('k',2,0,3,0,0)]
res=[]
for g in gates:
    res.append((support(apply_kills(base+[g]),iters=3),g))
    res.append((support(apply_kills([g]+base),iters=3),'pre',g))
res.sort(key=lambda r:r[0]); print(res[:15])
