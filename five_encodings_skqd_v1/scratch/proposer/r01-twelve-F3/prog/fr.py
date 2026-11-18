"""Generic frame emitter + pivot-form analysis (draft of the program body)."""
import cmath, itertools
import numpy as np
from qiskit.quantum_info import Operator

def remap(seq, m):
    out=[]
    for it in seq:
        nm=it[0]
        if nm in ('cx','ch','cz'): out.append((nm,m[it[1]],m[it[2]]))
        elif nm in ('ccx','cch','rccx'): out.append((nm,m[it[1]],it[2],m[it[3]],it[4],m[it[5]]))
        elif nm in ('h','x','z'): out.append((nm,m[it[1]]))
    return out
seqL0 = [('cx',0,1), ('cx',2,0),('ccx',1,1,0,1,2),('cx',2,0), ('cx',0,2), ('cch',1,1,3,1,0), ('cx',0,2),('cx',1,3),('cx',3,0)]
seqR0 = [('z',2)] + remap(seqL0,{0:1,1:0,2:2,3:3})
LM = {0:0,1:1,2:5,3:6}; RM = {0:2,1:3,2:4,3:7}
CORE = [('cx',0,3),('cx',1,2),('cch',3,1,2,0,0),('ccx',1,0,3,0,0),('cx',1,0),('cx',1,3)]
def fwd_ops():
    return [('cx',6,7)] + remap(seqL0,LM) + remap(seqR0,RM) + CORE

def _pol(b, a, pa, c, pc):
    if not pa: b.x(a)
    if not pc: b.x(c)

def emit_op(b, it, inv):
    nm=it[0]
    if nm=='cx': b.cx(it[1],it[2])
    elif nm=='cz': b.cz(it[1],it[2])
    elif nm=='ch': b.ch(it[1],it[2])
    elif nm=='ncx': b.x(it[1]); b.cx(it[1],it[2]); b.x(it[1])
    elif nm=='nch': b.x(it[1]); b.ch(it[1],it[2]); b.x(it[1])
    elif nm=='z': b.z(it[1])
    elif nm=='x': b.x(it[1])
    elif nm=='h': b.h(it[1])
    elif nm in ('accx','bccx','acch','bcch'):
        _,a,pa,c,pc,t=it
        _pol(b,a,pa,c,pc)
        sg = 1 if nm[0]=='a' else -1
        def r4():
            b.h(t)
            for k,(gate,cw) in enumerate([(None,a),(None,c),(None,a),(None,c)]):
                (b.t if (k%2==0)==(sg==1) else b.tdg)(t)
                b.cx(cw,t)
            b.h(t)
        if nm.endswith('cch'):
            b.sdg(t); b.h(t); b.t(t); b.h(t); b.s(t)
            r4()
            b.sdg(t); b.h(t); b.tdg(t); b.h(t); b.s(t)
        else:
            r4()
        _pol(b,a,pa,c,pc)
    elif nm in ('ccx','rccx','cch','rcch'):
        _,a,pa,c,pc,t=it
        _pol(b,a,pa,c,pc)
        tof = b.rccx if nm in ('rccx','rcch') else b.ccx
        if nm in ('cch','rcch'):
            # H = A X A^dag with A = S H T H Sdg  (Ry(pi/4) up to phase)
            seqA=[('s',),('h',),('t',),('h',),('sdg',)]   # A as a circuit: apply sdg,h,t,h,s  (reverse list)
            b.sdg(t); b.h(t); b.t(t); b.h(t); b.s(t)   # A^dag
            tof(a,c,t)
            b.sdg(t); b.h(t); b.tdg(t); b.h(t); b.s(t)     # A
        else:
            tof(a,c,t)
        _pol(b,a,pa,c,pc)
    else: raise ValueError(nm)

def emit_flag(b, it, inv):
    nm,a,pa,c,pc,t,an=it
    def tof():
        _pol(b,a,pa,c,pc); b.rccx(a,c,an); _pol(b,a,pa,c,pc)
    def act():
        if nm=='fccx': b.cx(an,t)
        else: b.ch(an,t)
    if inv: act(); tof()
    else: tof(); act()

def emit(b, ops, inv=False):
    for it in (reversed(ops) if inv else ops):
        if it[0] in ('fccx','fcch'): emit_flag(b,it,inv)
        else: emit_op(b,it,inv)
    return

    # all ops self-inverse except rccx/rcch pieces, whose inverse equals itself up to the conjugation (rccx^2=I)
    for it in (reversed(ops) if inv else ops):
        if inv and it[0] in ('cch','rcch'):
            emit_cch_inv(b,it)
        else:
            emit_op(b,it,inv)

def emit_cch_inv(b,it):
    nm,a,pa,c,pc,t=it
    tof = b.rccx if nm=='rcch' else b.ccx
    _pol(b,a,pa,c,pc)
    b.sdg(t); b.h(t); b.t(t); b.h(t); b.s(t)
    tof(a,c,t)
    b.sdg(t); b.h(t); b.tdg(t); b.h(t); b.s(t)
    _pol(b,a,pa,c,pc)

def h1_of(ctx):
    phi = cmath.phase(ctx.eta)
    S = np.asarray(ctx.states, dtype=np.int64); H = np.asarray(ctx.h)
    d = np.exp(1j*phi*(((S>>0)&1)+((S>>1)&1)))
    return phi, S, d.conj()[:,None]*H*d[None,:]

def pivot_table(ctx, ops, nanc, piv):
    phi,S,h1 = h1_of(ctx)
    fb = ctx.new_builder(); fb.alloc(nanc)
    emit(fb, ops)
    U = Operator(fb.circuit()).data
    V = U[:,S]; G = V@h1@V.conj().T
    pb = 1<<piv
    occ = np.abs(V).sum(1)>1e-9
    lam={}; bad=0.0
    N=G.shape[0]
    for s in range(N):
        if s & pb: continue
        t=s|pb
        if not(occ[s] or occ[t]): continue
        lam[s]=G[s,t]
    G2=G.copy()
    for s in lam: G2[s,s|pb]=0; G2[s|pb,s]=0
    bad=np.abs(G2).max()
    return lam, bad
