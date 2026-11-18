import numpy as np, itertools
from z8 import solve_mod8
S=np.load('S.npy'); H=np.load('H.npy')
N=len(S)
def comps_of(H):
    n=len(H); seen=[-1]*n; comps=[]
    for i in range(n):
        if seen[i]>=0: continue
        st=[i]; seen[i]=len(comps); comp=[]
        while st:
            a=st.pop(); comp.append(a)
            for j in range(n):
                if abs(H[a,j])>1e-12 and seen[j]<0: seen[j]=len(comps); st.append(j)
        comps.append(sorted(comp))
    return [c for c in comps if len(c)>1]
COMPS=comps_of(H)
def bit(c,w): return (c>>w)&1
# ops: ('cx',c,t) ('tof',c1,p1,c2,p2,t,kind)  kind: 'ccx','rccx' (c1 is 'first' control), 'r4' (CCX*CSdg(c1,c2))
def trace(ops, codes=None):
    """returns list of code arrays at each position, and rhs phase (Z8) per state"""
    codes=np.array(S if codes is None else codes,dtype=np.int64)
    pos=[codes.copy()]; ph=np.zeros(len(codes),dtype=np.int64)
    for op in ops:
        if op[0]=='cx':
            c,t=op[1],op[2]; codes=codes ^ (bit(codes,c)<<t)
        elif op[0]=='x':
            codes=codes ^ (1<<op[1])
        elif op[0]=='tof':
            _,c1,p1,c2,p2,t,kind=op
            a=bit(codes,c1)^(1-p1); b=bit(codes,c2)^(1-p2); tb=bit(codes,t)
            if kind=='rccx': ph=(ph+2*a*b+4*a*tb)%8
            elif kind=='rccxc': ph=(ph+6*a*b+4*a*tb)%8
            elif kind=='r4': ph=(ph+6*a*b)%8
            elif kind=='r4p': ph=(ph+2*a*b)%8
            codes=codes ^ ((a&b)<<t)
        elif op[0]=='cz':
            ph=(ph+4*bit(codes,op[1])*bit(codes,op[2]))%8
        elif op[0]=='cs':
            ph=(ph+2*bit(codes,op[1])*bit(codes,op[2]))%8
        elif op[0]=='vph':  # ('vph', func(codes)->Z8 array)
            ph=(ph+op[1](codes))%8
        elif op[0]=='p':  # ('p', w, k)
            ph=(ph+op[2]*bit(codes,op[1]))%8
        else: raise ValueError(op)
        pos.append(codes.copy())
    return pos, ph
def system(ops, wires=range(7), extra_cols=(), signflip=False):
    pos, ph = trace(ops)
    cols=[]; names=[]
    for p,codes in enumerate(pos):
        for w in wires:
            cols.append(bit(codes,w)); names.append(('p',p,w))
    for nm,col in extra_cols: cols.append(col); names.append(nm)
    rows=[];rhs=[]
    Acols=np.array(cols).T  # N x ncols
    for ci,comp in enumerate(COMPS):
        s0=comp[0]
        for s in comp[1:]:
            rows.append(Acols[s]-Acols[s0]); rhs.append(-(ph[s]-ph[s0]))
    return np.array(rows), np.array(rhs), names
# centers: for weak comps the state coupled to two others; for strong, the 4 middles
def centers():
    cs=set()
    for comp in COMPS:
        if len(comp)==3:
            for s in comp:
                if sum(abs(H[s,t])>1e-12 for t in comp)==2: cs.add(s)
        else:
            for s in comp:
                if sum(abs(H[s,t])>1e-12 for t in comp)==2: cs.add(s)  # middles have 2 neighbours (A and B)
    return cs
CENT=centers()
def system2(ops, extra_cols=(), signflip=True, wires=range(7)):
    pos, ph = trace(ops)
    cols=[]; names=[]
    for p,codes in enumerate(pos):
        for w in wires:
            cols.append(bit(codes,w)); names.append(('p',p,w))
    for nm,col in extra_cols: cols.append(col); names.append(nm)
    Acols=np.array(cols).T
    rows=[];rhs=[]
    for ci,comp in enumerate(COMPS):
        s0=comp[0]
        for s in comp[1:]:
            row=list(Acols[s]-Acols[s0])
            if signflip:
                sv=[0]*len(COMPS); sv[ci]=4*((s in CENT)-(s0 in CENT)); row+=sv
            rows.append(row); rhs.append(-(ph[s]-ph[s0]))
    if signflip: names+= [('sign',ci) for ci in range(len(COMPS))]
    return np.array(rows)%8, np.array(rhs)%8, names
