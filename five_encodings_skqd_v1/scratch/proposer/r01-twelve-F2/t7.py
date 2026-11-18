import sys; sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
import numpy as np, itertools, cmath
from sim import *; from circ import walsh_mux, inv
from pipe import weak, S, H, bit
X0,X1,Y0,Y1,MP,M,QJ = range(7); A1,A2,A3=7,8,9
n=10
OFF=sys.argv[1] if len(sys.argv)>1 else 'rccx'
tauf=[('cx',M,X0),('cx',M,X1),('cx',Y0,Y1),('cx',QJ,Y1),('cx',MP,Y0),('cx',QJ,X0),('cx',QJ,Y0),('cx',X0,X1),('cx',X0,Y0)]
flags=[('x',X1),('x',Y0),('rccx',X1,Y0,A1),('x',Y0),('x',Y1),('rccx',X1,Y1,A2),('x',X1),('x',Y1)]   # A1=tau in{000,001}; A2=tau in {000,011}
sflag=[('rccx',A2,Y0,A3)]
sfr=[('ch',QJ,M),('ch',QJ,MP),('x',QJ),('ch',QJ,X0),('x',QJ),('x',MP),('rccx',M,MP,QJ),('x',MP)]
def strong(th): return sfr+[('s',M),('h',M)]+walsh_mux(M,[X0,QJ,A3],lambda c: -2*th if c==(0,0,1) else 0.0)+[('h',M),('sdg',M)]+inv(sfr)
W=[('cx',A1,X0),('cx',M,MP),('x',X1),('ccx',X1,MP,M),('x',X1),('cx',M,X0),('ccx',QJ,X0,M),('cx',M,X0),
   ('cx',X1,Y1),('x',Y1),('cswap',Y1,M,MP),('x',Y1),('cx',X1,Y1),
   ('x',Y0),(OFF,QJ,Y0,M),('x',Y0)]
R=[X0,X1,Y0,Y1,A1,A2]
def cost(v): return 0 if v==0 else (1 if v==2 else 2)
def solveD(pre):
    eqs=[]
    for c,ls in weak:
        vc=apply(pre,np.eye(2**n)[:,[S[c]]].astype(complex),n)[:,0]; kc=int(np.argmax(np.abs(vc)))
        for l in ls:
            vl=apply(pre,np.eye(2**n)[:,[S[l]]].astype(complex),n)[:,0]; kl=int(np.argmax(np.abs(vl)))
            assert bit(kl,M)==0 and bit(kc,M)==0 and bit(kc,MP)==0 and bit(kl,QJ)==1 and all(bit(kl,r)==bit(kc,r) for r in R)
            z=vl[kl]/vc[kc]*np.sign(H[l,c].real)
            eqs.append((bit(kl,MP),[bit(kc,r) for r in R],int(round(-np.angle(z)/(np.pi/2)))%4))
    sols={}
    for v in (0,1):
        E=[(x,T) for vv,x,T in eqs if vv==v]
        sols[v]=[a for a in itertools.product(range(4),repeat=7) if all((a[0]+sum(ai*xi for ai,xi in zip(a[1:],x)))%4==T for x,T in E)]
    best=None
    for a in sols[0]:
        for a2 in sols[1]:
            cst=sum(cost(x) for x in a[1:])+sum(cost((y-x)%4) for x,y in zip(a[1:],a2[1:]))
            if best is None or cst<best[0]: best=(cst,a,tuple((y-x)%4 for x,y in zip(a,a2)))
    cst,a,b=best
    ops=[]
    def ph(k,q):
        return {0:[],1:[('s',q)],2:[('z',q)],3:[('sdg',q)]}[k]
    ops+=ph(a[0],QJ)+ph(b[0],MP)
    for tgt,coef in ((QJ,a[1:]),(MP,b[1:])):
        for r,k in zip(R,coef):
            if k==2: ops.append(('cz',tgt,r))
            elif k in (1,3): ops.append(('cp',(np.pi/2 if k==1 else -np.pi/2),tgt,r))
    return ops,cst
pre=tauf+flags
D,dc=solveD(pre+W)
print('D',D,dc)
def full(ctx):
    th=ctx.theta; phi=cmath.phase(ctx.eta)
    wk=W+D+[('ch',QJ,MP)]
    rot=[('h',QJ)]+walsh_mux(QJ,[M,MP,A2],lambda c: th if c==(0,0,0) else 0.0)+[('h',QJ)]
    core=pre+sflag+strong(th)+sflag+wk+rot+inv(wk)+inv(pre)
    return [('p',-phi,X0),('p',-phi,X1)]+core+[('p',phi,X0),('p',phi,X1)]
if __name__=='__main__':
    from fenc.compress import tasks
    for c in tasks.get('twelve-hop').cases('full'):
        for th in (0.37,-0.91,1.7):
            ctx=c.context(th); ops=full(ctx); err,bad=check(ops,ctx,3)
            print(c.key,th,'err',err,'nbad',len(bad),'cx',cx_count(ops))
