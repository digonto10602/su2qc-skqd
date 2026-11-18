"""fast frame simulator on code columns + pivot-form check + Walsh rotation cost"""
import numpy as np
from rot import tsp_cost
SQ2=1/np.sqrt(2)
M1={'x':np.array([[0,1],[1,0]],complex),'z':np.diag([1,-1]).astype(complex),'s':np.diag([1,1j]),'sdg':np.diag([1,-1j]),
    'h':np.array([[1,1],[1,-1]],complex)*SQ2,'t':np.diag([1,np.exp(1j*np.pi/4)]),'tdg':np.diag([1,np.exp(-1j*np.pi/4)])}
def ry(a):
    c,s=np.cos(a/2),np.sin(a/2); return np.array([[c,-s],[s,c]],complex)
def rz(a): return np.diag([np.exp(-0.5j*a),np.exp(0.5j*a)])
def apply1(psi,n,w,U,ctrl=()):
    # psi shape (2^n, C); ctrl: list of (wire,val)
    N=psi.shape[0]
    idx=np.arange(N)
    mask=np.ones(N,bool)
    for (c,v) in ctrl: mask&=((idx>>c)&1)==v
    i0=idx[mask & (((idx>>w)&1)==0)]; i1=i0|(1<<w)
    a=psi[i0].copy(); b=psi[i1].copy()
    psi[i0]=U[0,0]*a+U[0,1]*b; psi[i1]=U[1,0]*a+U[1,1]*b
def gate_list_expand(g):
    """expand macro gates into (U, target, ctrls) primitives"""
    nm=g[0]
    if nm in M1: return [(M1[nm],g[1],())]
    if nm=='ry': return [(ry(g[2]),g[1],())]
    if nm=='rz': return [(rz(g[2]),g[1],())]
    if nm=='cx': return [(M1['x'],g[2],((g[1],1),))]
    if nm=='cz': return [(M1['z'],g[2],((g[1],1),))]
    if nm=='ch': return [(M1['h'],g[2],((g[1],1),))]
    if nm=='ccx': return [(M1['x'],g[3],((g[1],1),(g[2],1)))]
    if nm=='cry': return [(ry(g[3]),g[2],((g[1],1),))]
    if nm=='mcry': # ('mcry', [(c,v),...], t, angle)
        return [(ry(g[3]),g[2],tuple(g[1]))]
    if nm=='mcx': return [(M1['x'],g[2],tuple(g[1]))]
    if nm=='marg':  # real margolus a,b -> t : ry(pi/4) cx(b,t) ry(pi/4) cx(a,t) ry(-pi/4) cx(b,t) ry(-pi/4)
        a,b,t=g[1],g[2],g[3]; q=np.pi/4
        return [(ry(q),t,()),(M1['x'],t,((b,1),)),(ry(q),t,()),(M1['x'],t,((a,1),)),(ry(-q),t,()),(M1['x'],t,((b,1),)),(ry(-q),t,())]
    raise ValueError(nm)
def run(psi,n,gates):
    for g in gates:
        for (U,t,c) in gate_list_expand(g): apply1(psi,n,t,U,c)
    return psi
def images(states,n,gates):
    C=len(states); psi=np.zeros((2**n,C),complex); psi[np.asarray(states),np.arange(C)]=1
    return run(psi,n,gates)
def pivot_D(V,h,p,tol=1e-9):
    """returns (typ, D dict k->val (k = pattern with pivot bit 0), ) or None"""
    T=V@h.T  # column j = sum_i h_ij V[:,i]  -> V h ; careful: (V h)[:,j]=sum_i V[:,i] h[i,j]
    T=V@h
    N=V.shape[0]; pb=1<<p
    out=None
    for typ in ('X','Y'):
        D={}; ok=True
        for z in range(N):
            zp=z^pb; k=z&~pb
            src=V[zp]; tg=T[z]
            nrm=np.vdot(src,src).real
            if nrm<tol:
                if np.vdot(tg,tg).real>tol: ok=False; break
                continue
            fac=1 if typ=='X' else (1j if (z&pb) else -1j)
            d=np.vdot(fac*src,tg)/nrm
            if np.linalg.norm(tg-d*fac*src)>1e-7 or abs(d.imag)>1e-7: ok=False; break
            d=d.real
            if k in D and abs(D[k]-d)>1e-7: ok=False; break
            D[k]=d
        if ok: return typ,D
    return None
_W={}
def walsh(k):
    if k not in _W:
        x=np.arange(2**k)
        _W[k]=np.array([[(-1)**bin(S&xx).count('1') for xx in x] for S in x],float)
    return _W[k]
from scipy.optimize import linprog
def compress_bits(D,n,p):
    """map pattern k (n bits, pivot cleared) to (n-1)-bit index"""
    others=[w for w in range(n) if w!=p]
    def red(k): return sum(((k>>w)&1)<<i for i,w in enumerate(others))
    return others,{red(k):v for k,v in D.items()}
def sparse_D(Dr,k,iters=5,usebits=None):
    """LP-sparsify Walsh expansion of D (dict x->val over k bits). returns dict S->coef"""
    N=2**k; W=walsh(k)
    xs=sorted(Dr); A=W[:,xs].T; b=np.array([Dr[x] for x in xs])
    # restrict variables to subsets of usebits if given
    w=np.ones(N); best=None
    for it in range(iters):
        r=linprog(np.concatenate([w,w]),A_eq=np.hstack([A,-A]),b_eq=b,bounds=[(0,None)]*(2*N),method='highs')
        if r.status!=0: return None
        a=r.x[:N]-r.x[N:]; a[np.abs(a)<1e-9]=0
        sup={S:a[S] for S in range(N) if abs(a[S])>1e-9}
        if best is None or len(sup)<len(best): best=sup
        w=1/(np.abs(a)+1e-4)
    return best
def walk_cost(sets):
    pts=[s for s in sets if s!=0]
    if len(pts)<=11: return tsp_cost(pts)
    # greedy nearest neighbour + 2opt
    d=lambda a,b: bin(a^b).count('1')
    cur=0; rem=set(pts); order=[]
    while rem:
        nx=min(rem,key=lambda s:d(cur,s)); order.append(nx); rem.remove(nx); cur=nx
    def tot(o): return d(0,o[0])+sum(d(o[i],o[i+1]) for i in range(len(o)-1))+d(o[-1],0)
    best=tot(order); improved=True
    while improved:
        improved=False
        for i in range(len(order)):
            for j in range(i+2,len(order)+1):
                o=order[:i]+order[i:j][::-1]+order[j:]
                c=tot(o)
                if c<best: best=c; order=o; improved=True
    return best,order
