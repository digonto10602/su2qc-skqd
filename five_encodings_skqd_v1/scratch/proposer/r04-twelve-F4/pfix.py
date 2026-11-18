"""Z/8 phase-slot solver: U_new = D_out U0 D_in = e^{ig} T on physical states."""
import sys; sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F4')
from sim import *
from z8 import solve_mod8
import math, cmath, numpy as np
INV={"s":"sdg","sdg":"s","t":"tdg","tdg":"t"}
def inv(ops):
    out=[]
    for o in reversed(ops):
        k=o[0]
        if k in INV: out.append((INV[k],)+o[1:])
        elif k in ("rz","p","cp","rx","crx"): out.append((k,-o[1])+o[2:])
        elif k in ('cs','csdg'): out.append(({'cs':'csdg','csdg':'cs'}[k],)+o[1:])
        else: out.append(o)
    return out
def run(ops,nq,states):
    return Sim(nq,list(states)).run(ops).mat()
def wirefun(ops,nq,states,w):
    M=run(ops,nq,states); out=[]
    for k in range(M.shape[1]):
        nz=np.nonzero(np.abs(M[:,k])>1e-9)[0]
        if len(nz)!=1: return None
        out.append((int(nz[0])>>w)&1)
    return np.array(out)
def solve(build, nq, ctxs_, left_pos, right_pos, wires, verbose=True):
    """build(theta)->ops (same skeleton). left_pos: positions p (slot before ops[p]) in classical prefix;
    right_pos: positions p (slot before ops[p]) in classical suffix. returns list of (side,pos,wire,k) or None"""
    ctx=ctxs_[0]; S=list(ctx.states)
    ops=build(ctx)
    slots=[]; cols=[]
    for p in left_pos:
        for w in wires:
            f=wirefun(ops[:p],nq,S,w)
            if f is None: continue
            slots.append(('L',p,w)); cols.append(('L',f))
    for p in right_pos:
        for w in wires:
            f=wirefun(inv(ops[p:]),nq,S,w)
            if f is None: continue
            slots.append(('R',p,w)); cols.append(('R',f))
    rows=[]; rhs=[]
    n=len(S)
    for ctx in ctxs_:
        ops=build(ctx)
        U=run(ops,nq,S)[S,:]
        T=expm(-1j*ctx.theta*ctx.h)
        mask=np.abs(T)>1e-9
        if np.any(np.abs(np.abs(U)-np.abs(T))>1e-7):
            if verbose: print('magnitude mismatch', np.abs(np.abs(U)-np.abs(T)).max()); 
            return None
        idx=np.argwhere(mask)
        s0,t0=idx[0]
        r0=cmath.phase(T[s0,t0]/U[s0,t0])
        for s,t in idx:
            r=cmath.phase(T[s,t]/U[s,t])-r0
            d=r/(math.pi/4)
            di=round(d)
            if abs(d-di)>1e-6:
                if verbose: print('non-pi/4 phase',d); 
                return None
            row=[]
            for (side,f) in cols:
                if side=='L': row.append(int(f[t])-int(f[t0]))
                else: row.append(int(f[s])-int(f[s0]))
            rows.append(row); rhs.append(di%8)
    if not slots:
        ok=all(r%8==0 for r in rhs); return [] if ok else None
    A=np.array(rows)%8; b=np.array(rhs)%8
    # dedupe
    key={}
    for r,v in zip(map(tuple,A),b):
        if r in key and key[r]!=v: return None
        key[r]=v
    A=np.array(list(key.keys())); b=np.array(list(key.values()))
    x=solve_mod8(A,b)
    if x is None: return None
    return [(sl[0],sl[1],sl[2],int(k)) for sl,k in zip(slots,x) if k%8]
def apply_slots(ops, sol):
    ins={}
    for side,p,w,k in sol: ins.setdefault(p,[]).append(('p',k*math.pi/4,w))
    out=[]
    for i,o in enumerate(ops):
        out+=ins.get(i,[]); out.append(o)
    out+=ins.get(len(ops),[])
    return out
