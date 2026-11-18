import sys,importlib.util; sys.path.insert(0,"scratch/proposer/r01-spinnet-F3")
from common import *
spec=importlib.util.spec_from_file_location("prog","scratch/proposer/r01-spinnet-F3/prog.py"); P=importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
ctx=get(sys.argv[1]); roles=ctx.roles; L=roles['link']; st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h,complex); n=ctx.n_data
vx,vy=roles['x']['vertex'],roles['y']['vertex']; oth={s:[w for w in roles[s]['links'] if w!=L] for s in 'xy'}
print(roles, "signfit", P._sign_fit(st,h,L,vx,vy,oth))
trans=[]; pw={}
for s in 'xy':
    o=oth[s]
    if len(o)==2: trans.append(('cx',o[0],o[1])); pw[s]=o[1]
    else: pw[s]=o[0]
px,pq=pw['x'],pw['y']
imag=np.abs(h.imag).max()>np.abs(h.real).max()
pre=trans+[('cx',px,pq)]+([('s',L)] if imag else [])
sset=P._sign_fit(st,h,L,vx,vy,oth) or []
sg=np.array([-1 if ((s>>L)&1 and sum((s>>w)&1 for w in sset)%2) else 1 for s in st]); hs=sg[:,None]*h*sg[None,:]
qlab=np.array([sum((s>>w)&1 for w in oth['x']+oth['y'])%2 for s in st])
C=np.zeros((2**n,len(st)),complex)
for i,s in enumerate(st): C[s,i]=1
Cp=P._run(pre,n,C)
for qv in (1,0):
    hp=hs*np.outer(qlab==qv,qlab==qv)
    for W in P._frames(L,vx,vy,px,pq)[qv]:
        out=P._pivot_g(P._run(W,n,Cp),hp,L,n)
        print(qv,W,'invalid' if out is None else P._walsh_fit(*out)[:2])
print("---- ccx test")
CCX=np.eye(8,dtype=complex); CCX[[3,7]]=CCX[[7,3]]
def app(state,op):
    if op[0]=='ccx': return P._mat3(state,n,CCX,[op[1],op[2],op[3]])
    return P._apply(state,n,op)
for W in ([('cx',px,L),('cx',vy,vx),('ccx',L,vx,vy)],[('cx',px,L),('cx',vy,vx),('rccx',L,vx,vy)]):
    S=Cp
    for op in W: S=app(S,op)
    hp=hs*np.outer(qlab==1,qlab==1)
    out=P._pivot_g(S,hp,L,n)
    print(W,'invalid' if out is None else P._walsh_fit(*out))
    # diagnose: where do code states go
    for i,s in enumerate(st):
        if qlab[i]!=1: continue
        col=S[:,i]; nzi=np.nonzero(np.abs(col)>1e-9)[0]
        print('  ',format(s,'07b'),'L%d vx%d vy%d px%d Q%d a%d'%((s>>L)&1,(s>>vx)&1,(s>>vy)&1,(s>>2)&1,(s>>4)&1,(s>>0)&1),'->',[(format(k,'07b'),np.round(col[k],3)) for k in nzi], 'coupled' if np.abs(hp[i]).max()>0 else 'dark')
