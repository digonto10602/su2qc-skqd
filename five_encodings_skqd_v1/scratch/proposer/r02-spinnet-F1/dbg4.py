import sys
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from search1 import *
import eng
t = tasks.get("spinnet-hop")
key=sys.argv[1]; want=eval(sys.argv[2])
c=[c for c in t.cases("full") if c.key==key][0]
ctx=c.context(0.37)
st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h); L=ctx.roles['link']
for opt, ops, nanc in variants(ctx):
    if not all(opt[k]==v for k,v in want.items()): continue
    n=ctx.n_data+nanc
    state=run(start(st),ops)
    idx, col, amp = state[:3]; m=len(st)
    rows = np.unique(np.concatenate([idx, idx ^ (1 << L)]))
    A = np.zeros((len(rows), m), complex)
    A[np.searchsorted(rows, idx), col] = amp
    HA = A @ h
    lo_v = rows[((rows >> L) & 1) == 0]
    lo = np.searchsorted(rows, lo_v); hi = np.searchsorted(rows, lo_v | (1 << L))
    x = np.sum(HA[hi] * A[lo].conj(), axis=1) + np.sum(A[hi] * HA[lo].conj(), axis=1)
    nrm = np.sum(np.abs(A[lo]) ** 2, axis=1) + np.sum(np.abs(A[hi]) ** 2, axis=1)
    e = np.where(nrm > 1e-12, x / np.maximum(nrm, 1e-300), 0.0)
    for u,ee,nn in zip(lo_v,e,nrm): print(format(int(u),'0%db'%n)[::-1], np.round(ee,3), round(nn,3))
    break
