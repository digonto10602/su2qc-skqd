import pickle, numpy as np, itertools
D=pickle.load(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/data.pkl','rb'))
eta,S,H=D['eta=+1']; S=np.array([int(s) for s in S]); H=H.real
NQ=8
# gates on basis-state level with amplitudes: represent state as dict code->amp ; build unitary matrix restricted to images of S
def apply_gate(vec, g):
    """vec: dict code->amp. g: tuple"""
    out={}
    nm=g[0]
    def add(c,a):
        out[c]=out.get(c,0)+a
    for c,a in vec.items():
        if nm=='cx':
            _,ct,t=g; add(c^(1<<t) if (c>>ct)&1 else c, a)
        elif nm=='x':
            add(c^(1<<g[1]),a)
        elif nm=='z':
            add(c, -a if (c>>g[1])&1 else a)
        elif nm=='s':
            add(c, 1j*a if (c>>g[1])&1 else a)
        elif nm=='sdg':
            add(c, -1j*a if (c>>g[1])&1 else a)
        elif nm=='cz':
            add(c, -a if ((c>>g[1])&1 and (c>>g[2])&1) else a)
        elif nm in ('ccx','rccx'):
            _,c1,p1,c2,p2,t=g
            on=((c>>c1)&1)==p1 and ((c>>c2)&1)==p2
            if nm=='ccx':
                add(c^(1<<t) if on else c, a)
            else:
                raise NotImplementedError
        elif nm=='h':
            t=g[1]; b=(c>>t)&1
            add(c&~(1<<t), a/np.sqrt(2)); add(c|(1<<t), a/np.sqrt(2)*(-1 if b else 1))
        elif nm=='ch':
            _,ct,pc,t=g
            if ((c>>ct)&1)==pc:
                b=(c>>t)&1
                add(c&~(1<<t), a/np.sqrt(2)); add(c|(1<<t), a/np.sqrt(2)*(-1 if b else 1))
            else: add(c,a)
        else: raise ValueError(nm)
    return {k:v for k,v in out.items() if abs(v)>1e-14}
def frame_matrix(gates):
    """returns V restricted: 2^NQ x 80 matrix"""
    V=np.zeros((1<<NQ,len(S)),complex)
    for i,s in enumerate(S):
        vec={int(s):1.0}
        for g in gates: vec=apply_gate(vec,g)
        for c,a in vec.items(): V[c,i]=a
    return V
def analyze(gates,piv,verbose=True):
    V=frame_matrix(gates)
    G=V@H@V.conj().T
    occ=np.abs(V).sum(1)>1e-9
    pb=1<<piv
    bad=0; lam={}
    nz=np.argwhere(np.abs(G)>1e-9)
    for a,b in nz:
        if a^b!=pb: bad+=1
    for s in range(1<<NQ):
        if s&pb: continue
        if occ[s] or occ[s|pb]:
            lam[s]=G[s,s|pb]
    return bad,lam,occ,G
