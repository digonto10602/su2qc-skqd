from wb import *
import sys
x0,x1,y0,y1,qmp,qm,qj = range(7)
def W():
    C = Circ(7)
    C.cx(x0,x1).cx(y0,y1).cx(x0,y0)
    C.mch([x1,y1], x0, '00')
    C.cx(x0,y0)
    C.cx(qm,x0).cx(qmp,y0)
    C.mch([qj,x1], qm, '11')
    C.z(qmp)
    C.mch([qj,y1], qmp, '11')
    C.mcx_([x1,x0], qm, '11')
    C.mcx_([y1,y0], qmp, '01')
    # T3
    C.cx(x0,y0).cx(qm,y0).cx(qmp,y0).cx(y1,y0)
    C.mcx_([x1,y0], x0, '11')
    C.cx(y1,y0).cx(qmp,y0).cx(qm,y0).cx(x0,y0)
    C.cx(qj,x1).cx(qj,y1)
    C.mcx_([y1,y0], qmp, '01')   # qmp ^= y1 & ~y0
    C.mcx_([x1,x0], qm, '11')    # qm ^= x1 & x0
    return C
if __name__=='__main__':
  for k in range(3):
    c = ctx(k)
    C = W()
    Hp, comps, V = analyze(C, c, show=False)
    print('case',k,c.eta if hasattr(c,'eta') else '')
    for comp in comps:
        if len(comp)!=2: print('BAD', [bs(a) for a in comp]); continue
        a,b = comp
        if (a>>6)&1: a,b=b,a
        print(bs(a), bs(b), 'diff', bs(a^b), np.round(Hp[a,b],3))
    sup = np.where(np.abs(V).sum(1)>1e-9)[0]
    print('image support size', len(sup))
    # is image computational? check projector
    P = V@V.conj().T
    print('image is computational subspace:', np.allclose(P, np.diag(np.diag(P))), np.round(sorted(set(np.round(np.diag(P).real,6))),4))
    if k==1:
        img=set(sup.tolist())
        act=set()
        for comp in comps: act|=set(comp)
        inactive_img=[bs(a) for a in sorted(img-act)]
        print('inactive images',len(inactive_img)); print(' '.join(inactive_img))
        nonimg=[bs(a) for a in range(128) if a not in img]
        print('non-images',len(nonimg)); print(' '.join(nonimg))
