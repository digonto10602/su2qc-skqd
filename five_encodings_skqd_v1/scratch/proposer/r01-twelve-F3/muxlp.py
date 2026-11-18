import numpy as np, itertools, sys
from scipy.optimize import linprog
def sparse_walsh(slots_vals, bits, extra_free=()):
    """slots_vals: dict slot(int over full wires)->lambda (physical slots). bits: list of wires usable as controls.
    returns dict mask(tuple of wires)->coef with minimal L1."""
    nb=len(bits)
    masks=list(range(2**nb))
    rows=[]; rhs=[]
    for s,v in slots_vals.items():
        bv=[(s>>w)&1 for w in bits]
        rows.append([(-1)**sum(bv[k] for k in range(nb) if (m>>k)&1) for m in masks]); rhs.append(v)
    A=np.array(rows,float); b=np.array(rhs,float)
    n=len(masks)
    # min sum(u+v) s.t. A(u-v)=b
    c=np.ones(2*n)
    res=linprog(c, A_eq=np.hstack([A,-A]), b_eq=b, bounds=[(0,None)]*(2*n), method='highs')
    x=res.x[:n]-res.x[n:]
    out={tuple(bits[k] for k in range(nb) if (m>>k)&1):x[m] for m in masks if abs(x[m])>1e-9}
    # verify
    err=np.max(np.abs(A@x-b))
    return out, err
