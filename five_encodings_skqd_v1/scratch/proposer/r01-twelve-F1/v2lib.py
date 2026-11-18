import numpy as np, itertools
from qiskit.quantum_info import Operator
P = [('cx', (6, 0)), ('cx', (0, 1)), ('ccx', (0, 1, 6, 1, 4)), ('cx', (4, 3)), ('ccx', (4, 0, 6, 1, 2)),
     ('ccx', (0, 1, 6, 0, 5)), ('cx', (2, 3)), ('cx', (5, 2)), ('ccx', (0, 1, 1, 0, 5)), ('ccx', (2, 0, 6, 1, 0)),
     ('ccx', (3, 1, 4, 1, 0))]
def emitP(b, mask, inv=False):
    idx=[i for i,(k,_) in enumerate(P) if k=='ccx']
    seq=list(enumerate(P))
    for i,(k, args) in (reversed(seq) if inv else seq):
        if k == 'cx': b.cx(*args)
        else:
            a, pa, c, pc, t = args
            if not pa: b.x(a)
            if not pc: b.x(c)
            (b.rccx if (mask>>idx.index(i))&1 else b.ccx)(a, c, t)
            if not pa: b.x(a)
            if not pc: b.x(c)
def R(b, opts, inv=False):
    ops=[]
    if 'cz14' in opts: ops.append(('cz',(1,4)))
    if 'cz64' in opts: ops.append(('cz',(6,4)))
    ops.append(('ch',(6,4)))
    if 'cz60' in opts: ops.append(('cz',(6,0)))
    ops.append(('flag',None))
    for k,a in (reversed(ops) if inv else ops):
        if k=='cz': b.cz(*a)
        elif k=='ch': b.ch(*a)
        else:
            an=b.alloc(1)[0]; b.x(1); b.x(3); b.rccx(1,3,an); b.ch(an,0); b.rccx(1,3,an); b.x(1); b.x(3); b.free([an])
def G_of(ctx, fill, h1):
    fb=ctx.new_builder(); fill(fb)
    U=Operator(fb.circuit()).data; nq=fb.circuit().num_qubits
    S=np.asarray(ctx.states)
    V=U[:, S]           # columns images
    return V @ h1 @ V.conj().T, nq
def check(G, nq):
    D=2**nq; bad=0; t={}
    nz=np.argwhere(abs(G)>1e-9)
    for a,c in nz:
        if a<c:
            if a^c!=64: bad+=1
            else: t[a&63]=G[a,c]
    return bad, t

def R2(b, inv=False, czfix='ccz'):
    an = b.alloc(1)[0]
    b.x(1); b.x(3); b.rccx(1, 3, an); b.x(1); b.x(3)
    ops = [('cz', (1, 4)), ('cz', (6, 4)), (czfix, (an, 6, 4)), ('ch', (6, 4)), ('cz', (6, 0)), ('ch', (an, 0))]
    for k, a in (reversed(ops) if inv else ops):
        getattr(b, k)(*a)
    b.x(1); b.x(3); b.rccx(1, 3, an); b.x(1); b.x(3)
    b.free([an])
