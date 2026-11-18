import sys; sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
from pipe import *
A1=7  # ancilla F001 flag  (computed as: not t1 and t3 -> in tau frame wires x1=t1, y1=t3)
tauf=[('cx',M,X0),('cx',M,X1),('cx',MP,Y0),('cx',MP,Y1),('cx',QJ,X0),('cx',QJ,Y0),('cx',X0,X1),('cx',X0,Y0),('cx',X0,Y1)]
flag=[('x',X1),('ccx',X1,Y1,A1),('x',X1)]
W=[('cx',A1,X0),
   ('cx',M,MP),('x',X1),('ccx',X1,MP,M),('x',X1),
   ('cx',M,X0),('ccx',QJ,X0,M),('cx',M,X0),
   ('cx',X1,Y1),('cx',Y0,Y1),('x',Y1),('cswap',Y1,M,MP),('x',Y1),('cx',Y0,Y1),('cx',X1,Y1),
   ('x',Y0),('ccx',QJ,Y0,M),('x',Y0)]
ops=tauf+flag+W
show(ops)
from collections import defaultdict
d=defaultdict(list)
for i in range(n):
    f=apply(ops,int(S[i])); tau=''.join(str(bit(f,w)) for w in (X1,Y0,Y1))
    role='C' if any(i==c for c,_ in weak) else ('L' if any(i in ls for _,ls in weak) else ('S' if len(adj[i])>0 else 'iso'))
    d[tau].append((role,''.join(str(bit(f,w)) for w in (X0,M,MP,QJ))))
for t in sorted(d): print(t, sorted(d[t]))
print('--- strong block couplings in frame (w m mp qj)')
for i in range(n):
    f=apply(ops,int(S[i]))
    if ''.join(str(bit(f,w)) for w in (X1,Y0,Y1))=='011' and bit(f,QJ)==0:
        print(''.join(str(bit(f,w)) for w in (X0,M,MP,QJ)), [(''.join(str(bit(apply(ops,int(S[j])),w)) for w in (X0,M,MP,QJ)), round(H[i,j].real*2*np.sqrt(2))) for j in adj[i]])
print('--- weak chain signs: C -> (L(v=0), L(v=1)) coupling signs')
for c,ls in weak:
    f=lambda s: apply(ops,int(s))
    tau=''.join(str(bit(f(S[c]),w)) for w in (X1,Y0,Y1))
    sg={bit(f(S[l]),MP): round(H[c,l].real*2*np.sqrt(2)) for l in ls}
    print(tau, 'c=',bit(f(S[c]),X0), 's0,s1=',sg[0],sg[1])
