exec(open('killsearch.py').read().split("KILL=[")[0])
import pickle
gates=[('k',a,pa,c,pc,t) for t in W for a,c in itertools.combinations([w for w in W if w!=t],2) for pa in (0,1) for pc in (0,1)]
t0=time.time()
one=[(support(apply_kills([g]),iters=3),g) for g in gates]
one.sort(); print('one',one[:10],time.time()-t0,flush=True)
two=[]
for k1,g1 in one[:20]:
    for g2 in gates:
        if g2==g1: continue
        two.append((support(apply_kills([g1,g2]),iters=3),g1,g2))
two.sort(); print('two',two[:30],time.time()-t0,flush=True)
pickle.dump((one,two),open('ks2.pkl','wb'))
three=[]
seen=set()
for k,g1,g2 in two[:12]:
    for g3 in gates:
        three.append((support(apply_kills([g1,g2,g3]),iters=3),g1,g2,g3))
three.sort(); print('three',three[:30],time.time()-t0,flush=True)
pickle.dump((one,two,three),open('ks2.pkl','wb'))
