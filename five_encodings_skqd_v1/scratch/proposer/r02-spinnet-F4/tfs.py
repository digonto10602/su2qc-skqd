import pickle
import prog_dev as P
D=pickle.load(open("cases.pkl","rb"))
for key,base in [('2x3-hop4',('x',('pp','anc'),0,0,0,'y',0,0,'marg',0,(0,2),(0,2,1))),('2x3-hop5',('x',('pp','-'),0,1,0,'y',0,0,'marg',0,(0,2),(0,2,1))),('2x2-hop0',('x',('-','-'),0,1,0,'y',0,0,'marg',0,(),(0,))),('2x3-hop0',('x',('-','anc'),0,1,0,'y',0,0,'marg',0,(0,2),(0,2,1)))]:
    d=D[key]; c=P.Case(d['n'],d['roles'],d['states'],d['h'])
    for fs in range(4):
        r=c.evaluate(base+(fs,))
        if r is None: print(key,fs,None); continue
        (cost,nrot),F,nq,terms,ph=r
        R=P.rotation_ops(c.L,terms,ph,0.37); ops=P.full_ops(F,R)
        print(key,fs,cost,nrot,'err',P.check_exact(c,ops,nq,0.37))
