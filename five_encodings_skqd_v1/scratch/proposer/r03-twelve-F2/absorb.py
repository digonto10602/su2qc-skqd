import numpy as np, itertools, sys
from analyze import new, st, h
from mtest import tauf, flagsA2, WB, X0,X1,Y0,Y1,MP,M,QJ
def cl_apply(bits, op):
    k=op[0]
    if k=='x': bits[:,op[1]]^=1
    elif k=='cx': bits[:,op[2]]^=bits[:,op[1]]
    elif k in ('ccx','rccx'): bits[:,op[3]]^=bits[:,op[1]]&bits[:,op[2]]
    elif k=='swap': a=bits[:,op[1]].copy(); bits[:,op[1]]=bits[:,op[2]]; bits[:,op[2]]=a
    elif k in ('cz','s','sdg','z','t','tdg','p','rz','cp','h','ch'):
        if k in ('h','ch'): raise ValueError('nonclassical')
    else: raise ValueError(k)
def gf2_solve(A,b):
    """A: m x n (0/1), b: m. returns x or None"""
    A=A.copy()%2; b=b.copy()%2; m,n=A.shape
    M_=np.concatenate([A,b[:,None]],1).astype(np.uint8)
    piv=[]; r=0
    for c in range(n):
        p=None
        for i in range(r,m):
            if M_[i,c]: p=i;break
        if p is None: continue
        M_[[r,p]]=M_[[p,r]]
        for i in range(m):
            if i!=r and M_[i,c]: M_[i]^=M_[r]
        piv.append(c); r+=1
        if r==m: break
    for i in range(r,m):
        if M_[i,-1]: return None
    x=np.zeros(n,np.uint8)
    for i,c in enumerate(piv): x[c]=M_[i,-1]
    return x
def collect(pre, frame, nw):
    bits=np.zeros((80,nw),np.uint8)
    for i,s in enumerate(st):
        for w in range(7): bits[i,w]=(int(s)>>w)&1
    for o in pre: cl_apply(bits,o)
    funcs=[]; labels=[]
    for w in range(nw): funcs.append(bits[:,w].copy()); labels.append((0,w))
    for t,o in enumerate(frame):
        cl_apply(bits,o)
        if o[0] in ('x','cx','ccx','rccx','swap'):
            for w in range(nw): funcs.append(bits[:,w].copy()); labels.append((t+1,w))
    return funcs,labels,bits
if __name__=='__main__':
    A2,A3=7,8
    pre=tauf+flagsA2(A2)
    funcs,labels,out=collect(pre,WB,9)
    F=np.array(funcs).T  # 80 x nf
    F=np.concatenate([F,np.ones((80,1),np.uint8)],1)
    qj=out[:,QJ]
    for c,name in ((MP,'MP'),(M,'M'),(A2,'A2'),(X0,'X0'),(X1,'X1'),(Y0,'Y0'),(Y1,'Y1')):
        tgt=out[:,c]&qj
        x=gf2_solve(F,tgt)
        print(name, 'solvable' if x is not None else 'NO', '' if x is None else [labels[i] if i<len(labels) else 'const' for i in np.nonzero(x)[0]])
