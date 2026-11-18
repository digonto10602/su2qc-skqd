import numpy as np, math, itertools
def Ry(a): return np.array([[math.cos(a/2),-math.sin(a/2)],[math.sin(a/2),math.cos(a/2)]])
X=np.array([[0,1],[1,0.]])
def blocks(sk, al):
    out={}
    for f in (0,1):
        for L in (0,1):
            U=Ry(al[0])
            for c,a in zip(sk,al[1:]):
                if (f if c=='f' else L): U=X@U
                U=Ry(a)@U
            out[(f,L)]=U
    return out
def classify(U):
    # return label if U = sign * P where P in {I,X,Z,XZ}
    for nm,P in (('I',np.eye(2)),('X',X),('Z',np.diag([1.,-1])),('XZ',X@np.diag([1.,-1]))):
        for s in (1,-1):
            if np.allclose(U,s*P,atol=1e-9): return nm,s
    return None
res={}
grid=[k*math.pi/6 for k in range(-12,12)]
for sk in ('LfL','fLf'):
    for al in itertools.product(grid,repeat=4):
        B=blocks(sk,al)
        c00=classify(B[(0,0)]); c01=classify(B[(0,1)]); c10=classify(B[(1,0)])
        if not (c00 and c01 and c10): continue
        if c00[0]!='I': continue
        if c01[0] not in ('I','Z'): continue
        if c10[0] not in ('I','Z','X','XZ'): continue
        U=B[(1,1)]
        # U = Pauli * Ry(psi)?
        key=None
        for nm,P in (('I',np.eye(2)),('X',X),('Z',np.diag([1.,-1])),('XZ',X@np.diag([1.,-1]))):
            R=P@U
            if abs(R[0,1]+R[1,0])<1e-9 and abs(R[0,0]-R[1,1])<1e-9:
                psi=2*math.atan2(R[1,0],R[0,0])
                key=(nm,round(psi/math.pi*6)%24)
                break
        if key is None: continue
        if key[1] not in (4,8,16,20): continue  # +-2pi/3, +-pi/3 (mod 2pi in units pi/6... psi range)
        lab=(sk,c00,c01,c10,key)
        res.setdefault(lab,al)
for k,v in sorted(res.items()): print(k,[round(a/math.pi*6) for a in v])
print(len(res))
