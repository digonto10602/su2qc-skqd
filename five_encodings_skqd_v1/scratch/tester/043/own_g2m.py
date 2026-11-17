import numpy as np, scipy.sparse as sp
from fenc import ks, terms
mx = 0
for Lx in (2, 3):
    names = ks.group_names(Lx)
    A = ks.groups(Lx, 4.0, 0.75); B = ks.groups(Lx, 2.0, 0.375); C = ks.groups(Lx, 7.0, 0.1)
    for i, n in enumerate(names):
        if n.startswith("hop"):
            d = max(abs(A[i] - B[i]).max(), abs(A[i] - C[i]).max()); mx = max(mx, d)
        else:
            d = abs(A[i] - B[i]).max()
            print(Lx, n, "differs between points by", d) if Lx == 2 else None
print("max |H_hop(g2,m) - H_hop(g2',m')| over hop groups, 2x2/2x3:", mx)
# circuits
for enc in ("spinnet", "twelve"):
    for Lx, l in ((2, 0), (3, 2), (3, 4), (3, 5)):
        a = terms.build_term(enc, Lx, "hop", l, 0.37, 4.0, 0.75).circuit
        b = terms.build_term(enc, Lx, "hop", l, 0.37, 2.0, 0.375).circuit
        c = terms.build_term(enc, Lx, "hop", l, 0.37, 9.0, 0.1).circuit
        same = (a == b) and (a == c)
        print(enc, Lx, l, "circuit identical for (4,.75),(2,.375),(9,None):", same, "ncx", a.count_ops().get("cx"))
