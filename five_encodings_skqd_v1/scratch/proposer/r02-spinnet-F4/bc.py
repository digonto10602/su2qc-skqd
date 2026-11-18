import pickle, sys, itertools
import prog_dev as P
D=pickle.load(open("cases.pkl","rb"))
def transform(terms, i, j):
    # conjugation by CX(i->j): Z_j -> Z_i Z_j
    out=[]
    for S,c in terms:
        S=frozenset(S)
        if j in S: S=S^{i}
        out.append((S,c))
    return out
def greedy(terms, wires):
    cur=terms; cost=P._tourcost([S for S,_ in cur]); seq=[]
    while True:
        best=None
        for i in wires:
            for j in wires:
                if i==j: continue
                t2=transform(cur,i,j); c2=P._tourcost([S for S,_ in t2])+2
                if c2<cost and (best is None or c2<best[0]): best=(c2,i,j,t2)
        if best is None: return cost,seq,cur
        cost,i,j,cur=best; seq.append((i,j))
for key,desc in [(a,eval(b)) for a,b in zip(sys.argv[1::2],sys.argv[2::2])]:
    d=D[key]; c=P.Case(d['n'],d['roles'],d['states'],d['h'])
    r=c.evaluate(desc); (cost,nrot),F,nq,terms,ph=r
    w0=P._tourcost([S for S,_ in terms])
    wires=sorted(set().union(*[S for S,_ in terms]))
    print(key,cost,'walk',w0,'->',greedy(terms,wires)[:2])
