import sys, itertools; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
exec(open('prog/h12.py').read().split("def walshw")[0])
lam,bad=pivot_table(ctx,pre+post,1,1)
slots=sorted(lam); vals=np.array([round(lam[s].real,6) for s in slots])
bits={w:np.array([(s>>w)&1 for s in slots]) for w in [0,2,3,4,5,6,7]}
cls=bits[2]*4+bits[3]*2+bits[6]
NPv=[0,2,3,4,5,6,7]
prods=[]
for c1,c2 in itertools.combinations(NPv,2):
    for p1 in (0,1):
        for p2 in (0,1):
            prods.append(((c1,p1,c2,p2), (bits[c1]==p1)&(bits[c2]==p2)))
lins=[(None,np.zeros(len(slots),bool))]+[((w,),bits[w]==1) for w in NPv]
def ok(a):
    key=cls*2+a
    for k in np.unique(key):
        if len(np.unique(vals[key==k]))>1: return False
    return True
sols=[]
for n in (1,2,3):
    for combo in itertools.combinations(range(len(prods)),n):
        acc=np.zeros(len(slots),bool)
        for i in combo: acc^=prods[i][1]
        for ln,lv in lins:
            if ok(acc^lv):
                sols.append((n,ln,[prods[i][0] for i in combo]))
    print(n,len(sols),sols[:5],flush=True)
    if sols: break
