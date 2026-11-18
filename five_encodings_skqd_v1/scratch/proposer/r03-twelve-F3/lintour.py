import itertools, random
from tsp import opt, cost
# masks over 7 index bits k (wire W[k]); a CX(a->b) on wires (index ka->kb) applied BEFORE mux (V'=CX V):
# lambda'(s)=lambda(CX s) -> masks m' = CX^T m : m'_ka ^= m_kb
def tr(m,ka,kb):
    if (m>>kb)&1: m^=1<<ka
    return m
def best_lin(masks, depth=2, restarts=30):
    base=opt(masks,restarts=restarts)[0]
    res=[(base,())]
    pairs=[(a,b) for a in range(7) for b in range(7) if a!=b]
    for d in range(1,depth+1):
        for seq in itertools.product(pairs,repeat=d):
            ms=list(masks)
            for a,b in seq: ms=[tr(m,a,b) for m in ms]
            c=opt(ms,restarts=6)[0]
            res.append((c+2*d,seq))
    res.sort(); return res[:10]
if __name__=='__main__':
    import sys
    masks=eval(sys.argv[1])
    print(best_lin(masks,depth=int(sys.argv[2]) if len(sys.argv)>2 else 1))
