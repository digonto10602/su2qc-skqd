import sys; sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
import numpy as np, itertools
from sim import *; from circ import *
from pipe import weak, S, H, bit
n=9
eflag=[('cx',Y0,Y1),('x',X1),('x',Y1),('rccx',X1,Y1,A2),('x',X1),('x',Y1),('cx',Y0,Y1)]
Wx=[('cx',A1,X0),('cx',M,MP),('x',X1),('T',X1,MP,M),('x',X1),('cx',M,X0),('T',QJ,X0,M),('cx',M,X0),
    ('cx',X1,Y1),('cx',Y0,Y1),('x',Y1),('cx',MP,M),('T',Y1,M,MP),('cx',MP,M),('x',Y1),('cx',Y0,Y1),('cx',X1,Y1),
    ('x',Y0),('T',QJ,Y0,M),('x',Y0)]
tpos=[i for i,o in enumerate(Wx) if o[0]=='T']
R=[X0,X1,Y0,Y1,A1,A2]
def mk(choice):
    out=[]
    for o in Wx:
        if o[0]=='T':
            ch=choice[len([1 for p in tpos if p<Wx.index(o)])] if False else None
        out.append(o)
    W2=[];k=0
    for o in Wx:
        if o[0]=='T':
            c=choice[k];k+=1
            _,a,b,t=o
            W2.append(('ccx',a,b,t) if c==0 else (('rccx',a,b,t) if c==1 else ('rccx',b,a,t)))
        else: W2.append(o)
    return W2
def cost(v): return 0 if v==0 else (1 if v==2 else 2)
def solve(choice):
    W2=mk(choice); pre=tauf+flag+eflag+W2
    eqs=[]
    for c,ls in weak:
        vc=apply(pre,np.eye(2**n)[:,[S[c]]].astype(complex),n)[:,0]; kc=int(np.argmax(np.abs(vc)))
        for l in ls:
            vl=apply(pre,np.eye(2**n)[:,[S[l]]].astype(complex),n)[:,0]; kl=int(np.argmax(np.abs(vl)))
            assert bit(kl,M)==0 and bit(kc,M)==0 and bit(kc,MP)==0 and bit(kl,QJ)==1 and all(bit(kl,r)==bit(kc,r) for r in R)
            z=vl[kl]/vc[kc]*np.sign(H[l,c].real)   # need F(l)/F(c)=conj(z)
            T=int(round(-np.angle(z)/(np.pi/2)))%4
            eqs.append((bit(kl,MP),[bit(kc,r) for r in R],T))
    best=None
    sols={0:[],1:[]}
    for v in (0,1):
        E=[(x,T) for vv,x,T in eqs if vv==v]
        for a in itertools.product(range(4),repeat=7):
            if all((a[0]+sum(ai*xi for ai,xi in zip(a[1:],x)))%4==T for x,T in E): sols[v].append(a)
    for a in sols[0]:
        ca=sum(cost(x) for x in a[1:])
        for a2 in sols[1]:
            cb=sum(cost((y-x)%4) for x,y in zip(a[1:],a2[1:]))
            if best is None or ca+cb<best[0]: best=(ca+cb,a,a2)
    return best
for choice in itertools.product((0,1,2),repeat=4):
    b=solve(choice)
    saved=3*sum(1 for c in choice if c)
    if b: print(choice,'fixcost',b[0],'net per side',34-saved+b[0], b[1],b[2])
