import fenc.compress.tasks as T, numpy as np, pickle
t=T.get("twelve-hop")
out={}
for c in t.cases("full"):
    ctx=c.context(0.37)
    out[c.key]=(complex(ctx.eta), np.asarray(ctx.states).copy(), np.asarray(ctx.h).copy())
pickle.dump(out, open("scratch/proposer/r02-twelve-F3/data.pkl","wb"))
names=['x0','x1','y0','y1','mp','m','j']
eta,S,H=out['eta=+1']
print(eta)
def f(s): return ' '.join(f"{names[w]}" for w in range(7) if (s>>w)&1) or '-'
for i,s in enumerate(S):
    if not (s>>6)&1:
        nz=[(int(S[j]),H[i,j]) for j in range(len(S)) if abs(H[i,j])>1e-12]
        print(f"{int(s):3d} [{f(s):14s}]", [ (f"{l}:[{f(l)}]", np.round(v.real*2*np.sqrt(2),3), np.round(v.imag*2*np.sqrt(2),3)) for l,v in nz])
for k in out:
    eta,S,H=out[k]; print(k, eta, np.abs(H.imag).max(), np.abs(H.real).max())
