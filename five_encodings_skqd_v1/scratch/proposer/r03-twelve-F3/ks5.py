exec(open('killsearch.py').read().split("KILL=[")[0])
import pickle
one,two=pickle.load(open('ks2.pkl','rb'))[:2]
gates=[('k',a,pa,c,pc,t) for t in W for a,c in itertools.combinations([w for w in W if w!=t],2) for pa in (0,1) for pc in (0,1)]
firsts=[g for k,g in one if k<=42]
t0=time.time()
res=[]
for i,g1 in enumerate(firsts):
    for g2 in gates:
        if g2==g1: continue
        res.append((support(apply_kills([g1,g2]),iters=1),g1,g2))
    if i%10==0: print(i,time.time()-t0,min(res)[0],flush=True)
res.sort()
top=res[:200]
ref=[(support(apply_kills([g1,g2]),iters=3),g1,g2) for k,g1,g2 in top]
ref.sort(); print('REF',ref[:40],flush=True)
pickle.dump((res[:2000],ref),open('ks5.pkl','wb'))
