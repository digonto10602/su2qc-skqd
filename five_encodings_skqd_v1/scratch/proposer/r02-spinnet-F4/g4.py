import pickle
import prog_dev as P
D=pickle.load(open("cases.pkl","rb"))
d=D['2x3-hop4']; c=P.Case(d['n'],d['roles'],d['states'],d['h'])
print(d['roles'])
for desc in [('x',('pp','anc'),0,0,0,'y',0,0,'marg',0,(0,2),(0,2,1)),('x',('pp','anc'),1,0,0,'y',0,0,'marg',0,(0,2),(0,2,1)),('x',('pp','anc'),-1,0,0,'y',0,0,'marg',0,(0,2),(0,2,1))]:
    r=c.evaluate(desc)
    if r is None: print(desc,None); continue
    (cost,nrot),F,nq,terms,ph=r
    print(desc,cost,nrot,P._cx_cost(F))
    for S,v in terms: print('   ',sorted(S),round(v,4))
