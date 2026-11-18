import sys
sys.path.insert(0,'scratch/proposer/r03-spinnet-F1')
from dmod2 import *
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
def pivot_complex(state, L, ntot, hz, m):
    idx, col, amp = state[:3]
    rows = np.unique(np.concatenate([idx, idx ^ (1 << L)]))
    A = np.zeros((len(rows), m), complex)
    A[np.searchsorted(rows, idx), col] = amp
    I, V, uj, starts = hz
    HA = np.zeros_like(A)
    HA[:, uj] = np.add.reduceat(A[:, I] * V, starts, axis=1)
    lo_v = rows[((rows >> L) & 1) == 0]
    lo = np.searchsorted(rows, lo_v); hi = np.searchsorted(rows, lo_v | (1 << L))
    # fit HA[hi] = d * A[lo], HA[lo] = conj(d) * A[hi]
    num = np.sum(HA[hi] * A[lo].conj(), axis=1)
    nrm = np.sum(np.abs(A[lo])**2, axis=1)
    d = np.where(nrm>1e-12, num/np.maximum(nrm,1e-300), 0)
    GA = np.zeros_like(A)
    GA[hi] += d[:,None]*A[lo]; GA[lo] += np.conj(d)[:,None]*A[hi]
    return np.max(np.abs(GA-HA)), d
for key in sys.argv[1:]:
    c=[c for c in t.cases("full") if c.key==key][0]
    ctx=c.context(0.37); st=[int(s) for s in ctx.states]; hz=hnz(np.asarray(ctx.h)); L=ctx.roles['link']
    base=HINTS3[key][0]['opt']
    for mod in [{}, {'cz':None}, {'kc':0}, {'cz':None,'kc':0}, {'zs':()}]:
        o=dict(base); o.update(mod)
        ops,nanc=gen_ops(ctx,o)
        err,d=pivot_complex(run(start(st),ops),L,ctx.n_data+nanc,hz,len(st))
        ph=sorted(set(np.round(np.angle(d[np.abs(d)>1e-9])/np.pi*4,3)))
        print(key, mod, "err %.2e"%err, "phases(pi/4)", ph[:10])
