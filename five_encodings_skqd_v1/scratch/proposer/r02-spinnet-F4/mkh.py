import pickle, sys, time, pprint, prog_dev as P
D=pickle.load(open("cases.pkl","rb"))
ns={}; exec(open(sys.argv[1]).read(),ns); CH=ns['CH']   # case -> desc
H={}
tot=0
for k in sorted(D):
    d=D[k]; c=P.Case(d['n'],d['roles'],d['states'],d['h'])
    desc=CH[k]
    t0=time.time(); r=c.evaluate(desc,maxs=2)
    (cost,nt),ops,nq,terms,ph=r
    lab=c.labels(nq)
    sup=[tuple(sorted(lab[w] for w in S)) for S,_ in terms]
    t1=time.time(); r2=c.evaluate(desc,support_labels=sup,strict=True)
    assert r2 is not None and r2[0][0]==cost, (k,r2 and r2[0])
    print(k,cost,round(t1-t0,2),round(time.time()-t1,3),flush=True)
    tot+=cost
    e=(desc,sup)
    H.setdefault(c.signature(),[])
    if e not in H[c.signature()]: H[c.signature()].append(e)
print('total',tot)
open(sys.argv[2],'w').write('H = '+pprint.pformat(H,width=110,compact=True)+'\n')
