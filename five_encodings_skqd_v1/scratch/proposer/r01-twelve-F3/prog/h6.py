import sys; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
exec(open('prog/h2.py').read().split("txt=open")[0])
ops=fwd_ops()
new=ops[:2]+[('cx',0,5),('ccx',1,1,5,1,0)]+ops[6:12]+[('cx',3,4),('ccx',2,1,4,1,3)]+ops[16:]
g1=('rccx',5,1,6,0,2); g2=('rccx',0,0,2,0,6)
lam,bad=pivot_table(ctx,new+[g1,g2],1,1)
sl=[sum(((s>>w)&1)<<k for k,w in enumerate(W)) for s in lam]
print(len(sl))
# annihilator: masks a with parity(a&s) constant over slots
ann=[a for a in range(1,128) if len(set(bin(a&s).count('1')%2 for s in sl))==1]
print('ann',ann, [bin(ann[0]&sl[0]).count('1')%2 if ann else None])
