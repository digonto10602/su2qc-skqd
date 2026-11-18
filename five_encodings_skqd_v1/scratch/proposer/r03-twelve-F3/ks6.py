exec(open('killeval.py').read().split("cands=")[0])
import pickle
from tsp import opt
res,ref=pickle.load(open('ks5.pkl','rb'))
out=[]
for k,g1,g2 in ref:
    if k>18: continue
    lam=lamd([g1,g2])
    best=None
    for seed in range(5):
        sup=muxfit.irl1(lam,restarts=5,seed=seed)
        c,p=opt(sup,restarts=40,seed=seed)
        if best is None or (c,len(sup))<(best[0],best[1]): best=(c,len(sup),sup,p)
    out.append((best[0],best[1],g1,g2,best[2],best[3])); print(out[-1][:4],flush=True)
out.sort(key=lambda r:(r[0],r[1]))
pickle.dump(out,open('ks6.pkl','wb'))
print('BEST',out[:5])
