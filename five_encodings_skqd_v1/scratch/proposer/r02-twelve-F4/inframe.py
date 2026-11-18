import sys, itertools; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from dsolve import *
from z8 import solve_mod8
def trace_labels(prefix, ops, n):
    """for each of the 80 states: labels after prefix and after each op of ops (list), plus final phase"""
    ops=flat(ops)
    V=images(prefix,n)
    labs=[]; phs=[]
    for k in range(80):
        nz=np.nonzero(abs(V[:,k])>1e-9)[0]
        assert len(nz)==1
        st=np.zeros((2,)*n,complex); st.reshape(-1)[nz[0]]=V[nz[0],k]
        seq=[int(nz[0])]
        for g in ops:
            st=apply(st,g,n)
            f=st.reshape(-1); nz2=np.nonzero(abs(f)>1e-9)[0]
            assert len(nz2)==1, g
            seq.append(int(nz2[0]))
        labs.append(seq); phs.append(st.reshape(-1)[seq[-1]])
    return labs,phs
def solve_inframe(prefix, ops, n, d, q, wires, extra_cz=(), want_even=False):
    labs,phs=trace_labels(prefix,ops,n)
    T=len(labs[0])
    bit=lambda x,j:(x>>j)&1
    var=[(t,j) for t in range(T) for j in wires]
    rows=[];rhs=[]
    def fixed(x):
        v=0
        for (j,l) in extra_cz: v+=4*(bit(x,j)&bit(x,l))
        return v
    for c,a,b in W:
        lc,la,lb=labs[c][-1],labs[a][-1],labs[b][-1]
        ca=H1[a,c]*phs[a]/phs[c]; cb=H1[b,c]*phs[b]/phs[c]
        if la^lb!=(1<<d): return None,"diff"
        if (la>>d)&1: a,b,la,lb,ca,cb=b,a,lb,la,cb,ca
        if (lc^(1<<q))!=la: return None,"align"
        r=np.angle(cb/ca)/(np.pi/4); r2=np.angle(ca)/(np.pi/4)
        if abs(r-round(r))>1e-6 or abs(r2-round(r2))>1e-6: return None,"irr"
        rows.append([bit(labs[b][t],j)-bit(labs[a][t],j) for (t,j) in var]); rhs.append((4*((lc>>d)&1)-int(round(r))-(fixed(lb)-fixed(la)))%8)
        rows.append([bit(labs[a][t],j)-bit(labs[c][t],j) for (t,j) in var]); rhs.append((-int(round(r2))-(fixed(la)-fixed(lc)))%8)
    rows=np.array(rows); rhs=np.array(rhs)
    for c0 in (0,4):
        b2=rhs.copy(); b2[1::2]=(b2[1::2]+c0)%8
        if want_even:
            if (b2%2).any(): continue
            s=solve_mod8((rows*2)%8,b2)
        else:
            s=solve_mod8(rows,b2)
        if s is not None:
            return {var[i]:int(s[i]) for i in range(len(var)) if s[i]%8},c0
    return None,"nosol"
