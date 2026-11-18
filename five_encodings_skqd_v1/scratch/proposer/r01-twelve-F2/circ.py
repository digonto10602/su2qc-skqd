import numpy as np, math
X0,X1,Y0,Y1,MP,M,QJ = range(7)
A1,A2=7,8
tauf=[('cx',M,X0),('cx',M,X1),('cx',MP,Y0),('cx',MP,Y1),('cx',QJ,X0),('cx',QJ,Y0),('cx',X0,X1),('cx',X0,Y0),('cx',X0,Y1)]
flag=[('x',X1),('rccx',X1,Y1,A1),('x',X1)]
W=[('cx',A1,X0),
   ('cx',M,MP),('x',X1),('ccx',X1,MP,M),('x',X1),
   ('cx',M,X0),('ccx',QJ,X0,M),('cx',M,X0),
   ('cx',X1,Y1),('cx',Y0,Y1),('x',Y1),('cswap',Y1,M,MP),('x',Y1),('cx',Y0,Y1),('cx',X1,Y1),
   ('x',Y0),('ccx',QJ,Y0,M),('x',Y0)]
D=[('x',X1),('cz',X1,MP),('x',X1),('cz',QJ,X0),('cz',QJ,X1),('cz',QJ,Y0)]
CH=[('ch',QJ,MP)]
def inv(ops):
    out=[]
    for o in reversed(ops):
        k=o[0]
        if k in ('s','sdg'): out.append(('sdg' if k=='s' else 's',)+o[1:])
        elif k in ('t','tdg'): out.append(('tdg' if k=='t' else 't',)+o[1:])
        elif k in ('rz','p','crx','crz','cp'): out.append((k,-o[1])+o[2:])
        elif k=='rccxdg': out.append(('rccx',)+o[1:])
        elif k=='rccx': out.append(('rccxdg',)+o[1:])
        elif k=='rcswap': out.append(('rcswapdg',)+o[1:])
        elif k=='rcswapdg': out.append(('rcswap',)+o[1:])
        elif k=='rccxdg': out.append(('rccx',)+o[1:])
        else: out.append(o)
    return out
def walsh_mux(target, controls, fvals):
    """exp(-i Z_t * F(c)/1) with F given as dict over control bit tuples -> angle phi: implements exp(-i phi(c) Z_t /2)=rz(phi(c))
    via gray code. fvals: function of tuple of bits (len k) -> rz angle."""
    k=len(controls); N=2**k
    phi=np.array([fvals(tuple((i>>j)&1 for j in range(k))) for i in range(N)])
    # rz(phi(c)) = exp(-i phi(c)/2 Z). Expand phi(c) = sum_S a_S prod_{j in S} (-1)^{c_j}
    a=np.zeros(N)
    for S in range(N):
        a[S]=sum(phi[i]*(-1)**bin(i&S).count('1') for i in range(N))/N
    ops=[]
    if k==0: return [('rz',a[0],target)] if abs(a[0])>0 else []
    # gray code order of subsets S: traverse gray codes g_0..g_{N-1}; parity state
    cur=0
    gray=[i^(i>>1) for i in range(N)]
    # the constant term a_0: rz on target alone with current parity 0 -> do first
    seq=gray[1:]+[0]
    ops.append(('rz',a[0],target)) if abs(a[0])>1e-15 else None
    for S in seq:
        d=S^cur
        j=d.bit_length()-1
        ops.append(('cx',controls[j],target)); cur=S
        if S!=0: ops.append(('rz',a[S],target))
    return ops
