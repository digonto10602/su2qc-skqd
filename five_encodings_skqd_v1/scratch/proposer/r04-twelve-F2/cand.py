import itertools, math
from chk import check, cxcount
X0,X1,Y0,Y1,MP,M,QJ=range(7); A1,A2=7,8
INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}
def inv(ops):
    out=[]
    for o in reversed(ops):
        k=o[0]
        if k in INV: out.append((INV[k],)+o[1:])
        elif k in ('rz','p'): out.append((k,-o[1])+o[2:])
        else: out.append(o)
    return out
def mux(target, controls, fn, open_end=False, order=None):
    k=len(controls); n=2**k
    phi=[fn(tuple((i>>j)&1 for j in range(k))) for i in range(n)]
    a=[sum(phi[i]*(-1)**bin(i&s).count('1') for i in range(n))/n for s in range(n)]
    ops=[('rz',a[0],target)] if abs(a[0])>1e-15 else []
    cur=0
    seq=[i^(i>>1) for i in range(1,n)]+[0]
    for s in seq:
        j=(s^cur).bit_length()-1
        ops.append(('cx',controls[j],target)); cur=s
        if s and abs(a[s])>1e-15: ops.append(('rz',a[s],target))
    if open_end: ops=ops[:-1]
    return ops
TAU = [("cx", QJ, X0), ("cx", X0, X1), ("cx", M, X0), ("cx", QJ, Y0), ("cx", Y0, Y1), ("cx", X0, Y0), ("cx", MP, Y0)]
FLAGS = [("x", X1), ("x", Y0), ("rccx", X1, Y0, A1), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
WFRAME = [('s', 0), ('s', 5), ('cz', 0, 2), ('cz', 1, 6), ('cx', 4, 0), ('rccx', 0, 6, 5), ('s', 5),
          ('rccx', 1, 5, 0), ('cx', 2, 0), ('x', 0), ('x', 6), ('rccx', 6, 0, 4), ('x', 0), ('x', 6),
          ('rccx', 6, A1, 0), ('x', 3), ('rccx', 3, 5, 4), ('x', 3), ('cx', 0, 4)]
