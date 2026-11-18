from s5 import *
import math
from z8 import solve_mod8
rows_n=30
PHN={1:['t'],2:['s'],3:['s','t'],4:['z'],5:['z','t'],6:['sdg'],7:['tdg']}
def solve_frame(sw, extra, ell, even=True, kinds=('rccx',)*5):
    W=variant(kinds,sw)
    ops=base+W
    pos,g=extra if extra else (None,None)
    if extra: ops=ops[:pos]+[g]+ops[pos:]
    tr,ph=run_classical(ops,st)
    vpp=[(t,w) for t in range(len(ops)+1) for w in range(9)]
    mul=2 if even else 1
    Fv=np.zeros((80,len(vpp)),dtype=np.int64)
    for j,(t,w) in enumerate(vpp): Fv[:,j]=mul*((tr[t]>>w)&1)
    Amat=np.concatenate([(R[:rows_n]@Fv)%8, acol[:rows_n]],1)%8
    sg=np.zeros(rows_n,dtype=np.int64)
    for i,cen in enumerate(cens): sg[i]=4*(sum(int((tr[-1][cen]>>w)&1) for w in ell)%2)
    k=solve_mod8(Amat,(-(R[:rows_n]@ph+const[:rows_n])+sg)%8)
    if k is None: return None
    phases={}
    for j,(t,w) in enumerate(vpp):
        v=(mul*k[j])%8
        if v: phases[(t,w)]=v
    A,a,b=k[len(vpp):]
    # emit frame with phases
    out=[]
    for t in range(len(ops)+1):
        for w in range(9):
            v=phases.get((t,w),0)
            out+= [(n,w) for n in PHN.get(v,[])]
        if t<len(ops): out.append(ops[t])
    return out, int(A)%8, int(a)%8, int(b)%8, ops, tr
if __name__=='__main__':
    r=solve_frame((0,0,0,0,0),(0,('cz',2,4)),(1,))
    out,A,a,b,ops,tr=r
    print(A,a,b, sum(1 for o in out if o[0] in PHN.get(1,[])+['t','tdg']), len(out))
    print([o for o in out if o[0] in ('s','sdg','z','t','tdg')])
