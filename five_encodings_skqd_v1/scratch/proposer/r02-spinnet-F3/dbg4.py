import sys; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
from tool import *
import proto
def pivres(WC, hs, L):
    rows = np.nonzero(np.abs(WC).max(1) > 1e-12)[0]
    WCr = WC[rows]; WChr = par._apply_h(WCr, hs)
    base = np.unique(rows & ~(1 << L)); m = WC.shape[1]
    def take(M, ids):
        pos = np.minimum(np.searchsorted(rows, ids), len(rows)-1); hit = rows[pos] == ids
        out = np.zeros((len(ids), m), dtype=complex); out[hit] = M[pos[hit]]; return out
    i0, i1 = base, base | (1 << L)
    A0, A1, B0, B1 = take(WCr, i0), take(WCr, i1), take(WChr, i0), take(WChr, i1)
    den = (np.abs(A0) ** 2).sum(1) + (np.abs(A1) ** 2).sum(1)
    num = (np.conj(A1) * B0).sum(1) + (np.conj(A0) * B1).sum(1)
    gv = num / den
    res = np.abs(gv[:, None] * A1 - B0).sum(1) + np.abs(gv[:, None] * A0 - B1).sum(1)
    return base, gv, res
key=sys.argv[1]
ctx=load(key); fr=proto.frames(ctx); nt=fr[0][1]
P=Prob(ctx,nanc=nt-ctx.n_data); L=ctx.roles['link']
best=None
for ops,_ in fr:
    WC=P.frame(ops)
    base,gv,res=pivres(WC,P.hs,L)
    sc=(int((res>1e-8).sum()), float(np.abs(gv.imag).max()))
    if best is None or sc<best[0]: best=(sc,ops,base,gv,res)
print(best[0]); print(best[1])
for b_,g_,r_ in zip(best[2],best[3],best[4]):
    if r_>1e-8: print(format(int(b_),'0%db'%P.n)[::-1], np.round(g_,3), round(float(r_),3))
