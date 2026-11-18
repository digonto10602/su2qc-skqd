exec(open('killsearch.py').read().split("KILL=[")[0])
import pickle
gates=[('k',a,pa,c,pc,t) for t in W for a,c in itertools.combinations([w for w in W if w!=t],2) for pa in (0,1) for pc in (0,1)]
t0=time.time()
# exhaustive over pairs with first gate target in {0,6} region? do full pairs with symmetry-free ordering on a sample: all g1 with target 6 or 0
firsts=[g for g in gates if g[5] in (0,6)]
print(len(firsts),flush=True)
two=[]
for g1 in firsts:
    for g2 in gates:
        if g2==g1: continue
        two.append((support(apply_kills([g1,g2]),iters=2),g1,g2))
two.sort(); print('two',two[:40],time.time()-t0,flush=True)
pickle.dump(two,open('ks3.pkl','wb'))
