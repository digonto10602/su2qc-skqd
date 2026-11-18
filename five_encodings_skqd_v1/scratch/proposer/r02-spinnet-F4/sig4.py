import pickle, prog_dev as P
D=pickle.load(open("cases.pkl","rb"))
for k in sorted(D):
    d=D[k]; c=P.Case(d['n'],d['roles'],d['states'],d['h'])
    print(k, c.signature(), d['n'], {E:(c.ends[E]['ang'] is not None, len(c.ends[E]['o'])) for E in 'xy'}, len(c.pure))
