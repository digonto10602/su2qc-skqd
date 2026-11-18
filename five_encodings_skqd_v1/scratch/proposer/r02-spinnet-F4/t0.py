import pickle,sys
import prog_dev as P
D=pickle.load(open("cases.pkl","rb"))
key=sys.argv[1]; desc=eval(sys.argv[2])
d=D[key]; c=P.Case(d['n'],d['roles'],d['states'],d['h'])
print(d['roles'], 'n',d['n'])
r=c.evaluate(desc); (cost,nrot),F,nq,terms,ph=r
print(cost,nrot,'frame',P._cx_cost(F))
for S,v in terms: print('   ',sorted(S),round(v,4))
