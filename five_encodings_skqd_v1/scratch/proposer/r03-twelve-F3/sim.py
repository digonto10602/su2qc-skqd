import pickle, numpy as np, collections, cmath
D=pickle.load(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/data.pkl','rb'))
X0,X1,Y0,Y1,MP,M,J,A=range(8)
NM=['x0','x1','y0','y1','mp','m','j','a']
R2=1/np.sqrt(2)
def ctl_ok(c,ctl):
    for w,p in ctl:
        if ((c>>w)&1)!=p: return False
    return True
def apply(vec,g):
    out=collections.defaultdict(complex)
    nm=g[0]
    for c,a in vec.items():
        if nm=='x':   # ('x', target, ctl)  ctl=list of (w,pol)
            _,t,ctl=g
            out[c^(1<<t) if ctl_ok(c,ctl) else c]+=a
        elif nm=='h':
            _,t,ctl=g
            if ctl_ok(c,ctl):
                b=(c>>t)&1
                out[c&~(1<<t)]+=a*R2; out[c|(1<<t)]+=a*R2*(-1 if b else 1)
            else: out[c]+=a
        elif nm=='ph':  # ('ph', phase, ctl)  multiply by phase if ctl
            _,ph,ctl=g
            out[c]+=a*(ph if ctl_ok(c,ctl) else 1)
        else: raise ValueError(nm)
    return {k:v for k,v in out.items() if abs(v)>1e-12}
def cx(c,t,p=1): return ('x',t,[(c,p)])
def ccx(c1,c2,t,p1=1,p2=1): return ('x',t,[(c1,p1),(c2,p2)])
def X(t): return ('x',t,[])
def Hg(t,ctl=()): return ('h',t,list(ctl))
def Z(w): return ('ph',-1,[(w,1)])
def CZ(a,b,pa=1,pb=1): return ('ph',-1,[(a,pa),(b,pb)])
def S(w): return ('ph',1j,[(w,1)])
def CS(a,b,pa=1,pb=1,s=1j): return ('ph',s,[(a,pa),(b,pb)])
def run(gates,code):
    v={code:1.0}
    for g in gates: v=apply(v,g)
    return v
def fmt(c):
    return ''.join(str((c>>w)&1) for w in range(8))
def problem(key='eta=+1'):
    eta,S_,H=D[key]; S_=[int(s) for s in S_]; return S_,np.asarray(H)
def chains(key='eta=+1'):
    S_,H=problem(key)
    out=[]
    for i,s in enumerate(S_):
        if (s>>J)&1: continue
        nb=[(S_[k],H[i,k]) for k in range(len(S_)) if abs(H[i,k])>1e-12]
        if nb: out.append((s,nb))
    return out
def gmat(gates,key='eta=+1',nq=8):
    S_,H=problem(key)
    V=np.zeros((1<<nq,len(S_)),complex)
    for i,s in enumerate(S_):
        for c,a in run(gates,s).items(): V[c,i]=a
    return V, V@H@V.conj().T
def pivot_check(gates,piv,key='eta=+1',nq=8):
    V,G=gmat(gates,key,nq)
    pb=1<<piv
    occ=np.abs(V).sum(1)>1e-9
    bad=[]
    lam={}
    for a,b in np.argwhere(np.abs(G)>1e-9):
        if a^b!=pb: bad.append((a,b))
    for s in range(1<<nq):
        if s&pb: continue
        if occ[s] or occ[s|pb]: lam[s]=G[s,s|pb]
    return bad,lam,occ

def brights(key='eta=+1'):
    """list of (kind, center vector dict, bright vector dict, coupling) in original codes"""
    S_,H=problem(key)
    idx={s:i for i,s in enumerate(S_)}
    out=[]
    for c,nb in chains(key):
        v={l:a for l,a in nb}
        nrm=np.sqrt(sum(abs(a)**2 for a in v.values()))
        out.append(({c:1.0},{l:a/nrm for l,a in v.items()},nrm))
    return out
def apply_vec(gates,vec):
    v=dict(vec)
    for g in gates: v=apply(v,g)
    return v
def fv(v):
    return ' + '.join(f"{a.real:+.2f}{a.imag:+.2f}j|{fmt(c)}>" if abs(a.imag)>1e-9 else f"{a.real:+.2f}|{fmt(c)}>" for c,a in sorted(v.items()))
