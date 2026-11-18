import pickle,sys,time
import prog_dev as P
D=pickle.load(open("cases.pkl","rb"))
key=sys.argv[1]; desc=eval(sys.argv[2])
d=D[key]; c=P.Case(d['n'],d['roles'],d['states'],d['h'])
t0=time.time(); r=c.evaluate(desc); t1=time.time()
(cost,nrot),F,nq,terms,ph=r
lab=c.labels(nq)
sl=[tuple(sorted(lab[w] for w in S)) for S,_ in terms]
print(cost, sl, round(t1-t0,2))
t0=time.time(); r2=c.evaluate(desc, support_labels=sl); print('fixed',r2[0],round(time.time()-t0,2))
