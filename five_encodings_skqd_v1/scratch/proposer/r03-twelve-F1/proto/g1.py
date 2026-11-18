from gen import *
NEG=[('x',1),('x',3),('rccx',1,3,D.AN),('x',1),('x',3)]
tail=NEG+[('ch',6,4),('ch',D.AN,0)]
ops=D.P_ops(('rccxc',)*4+('rccx',),(0,)*5,((13,('cs',3,4,1)),))
ph,err=solve_frame(ops,tail); print(err, ph)
ops=D.P_ops(('ccx',)*5,(0,)*5)
ph,err=solve_frame(ops,tail); print(err, ph)
pos,_=D.trace(ops,S); al=allowed_patterns(pos[-1],unitary(tail)); print([len(a) for a in al])
