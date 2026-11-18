exec(open("scratch/proposer/r01-spinnet-F3/dbg.py").read().split('print("---- ccx test")')[0].replace("for qv in (1,0):","for qv in ():"))
CCX=np.eye(8,dtype=complex); CCX[[3,7]]=CCX[[7,3]]
def app(state,op):
    if op[0]=='ccx': return P._mat3(state,n,CCX,[op[1],op[2],op[3]])
    return P._apply(state,n,op)
import ast
W=ast.literal_eval(sys.argv[2]); qv=int(sys.argv[3])
S=Cp
for op in W: S=app(S,op)
hp=hs*np.outer(qlab==qv,qlab==qv)
out=P._pivot_g(S,hp,L,n)
rest,idx,vals=out
print("rest",rest)
for i,v in zip(idx,vals):
    print(' '.join('%d:%d'%(w,(i>>k)&1) for k,w in enumerate(rest)),' g=%.4f'%v)
