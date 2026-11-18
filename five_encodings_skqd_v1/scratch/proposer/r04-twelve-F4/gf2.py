def par(x): return bin(x).count('1')&1
def rank(vs):
    basis=[]
    for v in vs:
        for bv in basis:
            v=min(v,v^bv)
        if v: basis.append(v)
    return len(basis)
def solve_affine(pairs):
    """pairs (x,y) ints; find linear map on span of (x_i^x_0) consistent; return rank of N where N v = (M+I)v, or None if inconsistent"""
    x0,y0=pairs[0]
    # reduce: build basis of dx with images dn = (y^y0)^(x^x0)
    basis=[]  # (dx, dn) with dx reduced echelon by leading bit
    for x,y in pairs[1:]:
        dx=x^x0; dn=(y^y0)^dx
        for bx,bn in basis:
            if dx ^ bx < dx: dx^=bx; dn^=bn
        if dx==0:
            if dn!=0: return None
            continue
        basis.append((dx,dn))
        basis.sort(key=lambda t:-t[0])
    return rank([bn for _,bn in basis]), basis
