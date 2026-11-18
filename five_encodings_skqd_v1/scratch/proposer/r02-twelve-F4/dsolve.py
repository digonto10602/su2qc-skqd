"""Given ops (F2-style tuples) before the CH, find cheapest diagonal D (Z/S per wire free, CZ=1, CS=2 CX)
such that every weak chain: leaves relative phase -> bright on d=center's d value, coupling real with constant sign."""
import sys, itertools, math; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
import numpy as np
from tool import apply
D_="/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4/"
S=np.load(D_+"S.npy"); H1=np.load(D_+"H1.npy"); W=np.load(D_+"weak.npy")
def conv(o):
    k=o[0]
    if k=="cp": return ("cp",o[1],o[2],o[3])
    if k in ("rz","p"): return (k,o[1],o[2])
    if k=="cswap":
        _,c,a,b=o; return [("cx",b,a),("ccx",c,a,b),("cx",b,a)]
    return o
def flat(ops):
    out=[]
    for o in ops:
        r=conv(o)
        if isinstance(r,list): out+=r
        else: out.append(r)
    return out
def images(ops,n):
    ops=flat(ops); cols=[]
    for s in S:
        st=np.zeros((2,)*n,complex); st[tuple((int(s)>>(n-1-a))&1 for a in range(n))]=1
        for g in ops: st=apply(st,g,n)
        cols.append(st.reshape(-1))
    return np.array(cols).T
def chain_data(ops,n,d,q):
    V=images(ops,n); rows=[]
    for c,a,b in W:
        lab=[]; ph=[]
        for k in (c,a,b):
            nz=np.nonzero(abs(V[:,k])>1e-9)[0]
            if len(nz)!=1: return None
            lab.append(int(nz[0])); ph.append(V[nz[0],k])
        lc,la,lb=lab
        ca=H1[a,c]*ph[1]/ph[0]; cb=H1[b,c]*ph[2]/ph[0]
        if la^lb!=(1<<d) or not (la>>q)&1 or (lc>>q)&1: return None
        if (la>>d)&1: la,lb,ca,cb=lb,la,cb,ca
        if (lc^(1<<q))&~(1<<d) != la&~(1<<d): return None
        rows.append((lc,la,lb,ca,cb))
    return rows
MAXCS=2
def solve(rows,n,d,q,maxcz=3,wires=None):
    """phase k(x) in Z8 units of pi/4: free single-qubit: s_j in Z8 (T gates allowed); cz: 4 x_j x_l; cs: 2 x_j x_l"""
    wires=wires or list(range(n))
    pairs=[pr for pr in itertools.combinations(wires,2) if d in pr or q in pr]
    bit=lambda x,j:(x>>j)&1
    # target phases in Z8: rel = cb/ca must become +1 if center d=0 else -1... center lc has d-bit:
    best=None
    sols=[]
    for ncz in range(maxcz+1):
      for cz in itertools.combinations(pairs,ncz):
        for csn in range(0,MAXCS+1):
          for cs in itertools.combinations(pairs,csn):
            if best is not None and ncz+2*csn>=best[0]: continue
            # equations over Z8 for s_j: for each chain:
            # (i) arg(cb/ca) + k(lb)-k(la) == 0 (bright at d=0) [center d bit assumed 0]
            # (ii) arg(ca) + k(la)-k(lc) == c0 (mod 8) , c0 in {0,4}
            A=[];bv=[]
            def fixed(x):
                v=0
                for (j,l) in cz: v+=4*(bit(x,j)&bit(x,l))
                for (j,l) in cs: v+=2*(bit(x,j)&bit(x,l))
                return v
            ok=True
            for lc,la,lb,ca,cb in rows:
                r=np.angle(cb/ca)/(np.pi/4); 
                if abs(r-round(r))>1e-6: ok=False;break
                r=int(round(r))%8
                want=4*((lc>>d)&1)
                A.append([bit(lb,j)-bit(la,j) for j in range(n)]); bv.append((want-r-(fixed(lb)-fixed(la)))%8)
                r2=np.angle(ca)/(np.pi/4)
                if abs(r2-round(r2))>1e-6: ok=False;break
                A.append([bit(la,j)-bit(lc,j) for j in range(n)]); bv.append((-int(round(r2))-(fixed(la)-fixed(lc)))%8)
            if not ok: continue
            A=np.array(A); bv=np.array(bv)
            # second-type equations need == c0 const in {0,4}: handle by trying c0
            idx2=np.arange(1,len(bv),2)
            for c0 in (0,4):
                b2=bv.copy(); b2[idx2]=(b2[idx2]+c0)%8
                # brute force s over Z8 on wires that appear with nonzero coefficient
                cols=[j for j in range(n) if np.any(A[:,j]!=0)]
                if len(cols)>7: cols=cols  # may be slow
                grid=np.array(list(itertools.product(range(8),repeat=len(cols))))
                res=(grid@A[:,cols].T - b2[None,:])%8
                good=np.nonzero((res==0).all(1))[0]
                if len(good):
                    s=dict(zip(cols,grid[good[0]]))
                    best=(ncz+2*csn,cz,cs,s,c0)
                    break
    return best
