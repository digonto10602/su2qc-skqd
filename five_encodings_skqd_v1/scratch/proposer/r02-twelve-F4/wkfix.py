import sys, itertools; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from wkchk import *
Hw=np.zeros_like(H1)
for c,a,b in W:
    for u in (c,a,b):
        for v in (c,a,b): Hw[u,v]=H1[u,v]
def wcheck(V,K):
    G=V@Hw@V.conj().T
    Q=1<<q; bad=0
    for a,b in np.argwhere(np.abs(G)>1e-9):
        if a<b and (a^b!=Q or abs(G[a,b].imag)>1e-9): bad+=1
    occ=np.nonzero(np.abs(V).sum(1)>1e-9)[0]
    cell={}
    for i in occ:
        s=i&~Q; v=round(2*G[s,s|Q].real,6)
        key=tuple((s>>b)&1 for b in K)
        if cell.setdefault(key,v)!=v: bad+=1
    return bad,cell
if __name__=="__main__":
    sol=eval(sys.argv[1]); d=int(sys.argv[2]); K=eval(sys.argv[3]); n=int(sys.argv[4]); rc=eval(sys.argv[5])
    base=TAU+expand(sol,rc)
    Vb=images(base,n)
    # candidate fixes: diag gates before CH
    import functools
    def diagphase(gl):
        ph=np.ones(2**n,complex)
        idxs=np.arange(2**n)
        for g in gl:
            if g[0]=="z": ph*=np.where((idxs>>g[1])&1,-1,1)
            elif g[0]=="s": ph*=np.where((idxs>>g[1])&1,1j,1)
            elif g[0]=="cz": ph*=np.where(((idxs>>g[1])&(idxs>>g[2]))&1,-1,1)
        return ph
    CH=None
    # apply CH via images on matrix
    def withfix(gl):
        V=Vb*diagphase(gl)[:,None]
        # CH(q->d)
        V2=V.copy(); Qm=1<<q; dm=1<<d
        for i in range(2**n):
            if i&Qm and not i&dm:
                a=V[i]; b=V[i|dm]
                V2[i]=(a+b)/np.sqrt(2); V2[i|dm]=(a-b)/np.sqrt(2)
        return V2
    singles=[("z",w) for w in range(n)]+[("s",w) for w in range(n)]
    czs=[("cz",a,b) for a,b in itertools.combinations(range(n),2)]
    best=None
    for ncz in range(0,int(sys.argv[6])+1):
        for cz in itertools.combinations(czs,ncz):
            for zs in itertools.product([0,1,2,3],repeat=0):
                pass
            # single-qubit: choose subset of z on wires and s on wires (z,s per wire: 4 options) -> 4^n too many; restrict to wires d and q and anc
            for opts in itertools.product(range(4),repeat=3):
                gl=list(cz)
                for w,o in zip((d,q,7 if n>7 else m),opts):
                    if o&1: gl.append(("z",w))
                    if o&2: gl.append(("s",w))
                b,cell=wcheck(withfix(gl),K)
                if best is None or b<best[0]: best=(b,gl,cell)
                if b==0: print("FOUND",gl,cell); sys.exit()
    print("best",best)
