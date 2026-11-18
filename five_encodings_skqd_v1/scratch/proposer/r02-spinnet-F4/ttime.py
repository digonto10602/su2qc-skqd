import pickle,sys,time
import prog_dev as P
D=pickle.load(open("cases.pkl","rb"))
key=sys.argv[1]; desc=eval(sys.argv[2])
d=D[key]; c=P.Case(d['n'],d['roles'],d['states'],d['h'])
t0=time.time(); r=c.evaluate(desc); t1=time.time()
print(key, None if r is None else r[0], 'eval s',round(t1-t0,2))
if r:
    (cost,nrot),F,nq,terms,ph=r
    R=P.rotation_ops(c.L,terms,ph,0.37); ops=P.full_ops(F,R)
    t2=time.time(); e=P.check_exact(c,ops,nq,0.37); print('check',e,round(time.time()-t2,2))
