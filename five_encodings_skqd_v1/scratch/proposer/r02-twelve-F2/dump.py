import numpy as np
from fenc.compress import tasks
t=tasks.get("twelve-hop")
import inspect
print(inspect.signature(t.cases))
for mode in ("trial","full"):
    try:
        cs=t.cases(mode)
        print(mode,[c.key if hasattr(c,'key') else c for c in cs])
    except Exception as e: print(e)
cs=t.cases("full")
for c in cs:
    ctx=c.context(0.37)
    print(ctx.case, ctx.eta)
ctx=cs[0].context(0.37)
S=list(ctx.states); H=ctx.h
np.save("scratch/proposer/r02-twelve-F2/states.npy",np.array(S)); np.save("scratch/proposer/r02-twelve-F2/h_i.npy",H)
for c in cs:
    cx=c.context(0.37); np.save(f"scratch/proposer/r02-twelve-F2/h_{c.context(0.37).eta}.npy".replace(" ",""),cx.h)
def b(s): return ''.join(str((s>>w)&1) for w in range(7))
# components
n=len(S); seen=set()
print("diag max", np.abs(np.diag(H)).max())
for i in range(n):
    if i in seen: continue
    comp=[i]; st=[i]; seen.add(i)
    while st:
        a=st.pop()
        for j in range(n):
            if abs(H[a,j])>1e-12 and j not in seen: seen.add(j); comp.append(j); st.append(j)
    if len(comp)>1:
        print("comp", [b(S[k]) for k in comp])
        for a in comp:
            for j in comp:
                if a<j and abs(H[a,j])>1e-12: print("   ",b(S[a]),b(S[j]),np.round(H[a,j],4))
    else: print("iso", b(S[i]))
