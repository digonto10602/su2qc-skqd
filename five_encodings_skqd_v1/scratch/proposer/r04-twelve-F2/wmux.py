import itertools
def walsh(controls, fn):
    k=len(controls); n=2**k
    phi=[fn(tuple((i>>j)&1 for j in range(k))) for i in range(n)]
    return {s: sum(phi[i]*(-1)**bin(i&s).count('1') for i in range(n))/n for s in range(n)}
def emit_path(target, controls, coef, path, open_start=False, open_end=False):
    """path: list of masks (ints over controls) visiting the support; starts from 0 and returns to 0"""
    ops=[]; cur=0; first=True
    for m in path:
        d=m^cur
        if not (first and open_start):
            for j in range(len(controls)):
                if d>>j&1: ops.append(('cx',controls[j],target))
        first=False
        cur=m
        if abs(coef.get(m,0))>1e-15: ops.append(('rz',coef[m],target))
    if not open_end:
        for j in range(len(controls)):
            if cur>>j&1: ops.append(('cx',controls[j],target))
    return ops
def gray_coset(base, bits, start_rank=0):
    """Gray path over base xor span(bits); bits: list of control indices"""
    k=len(bits); seq=[]
    for i in range(2**k):
        g=i^(i>>1)
        m=base
        for j in range(k):
            if g>>j&1: m^=1<<bits[j]
        seq.append(m)
    return seq
