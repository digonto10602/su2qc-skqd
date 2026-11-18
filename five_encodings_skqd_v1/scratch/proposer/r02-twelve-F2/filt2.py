import pickle, itertools
from collections import Counter
sols=pickle.load(open("sols3c.pkl","rb"))
QT={'x1y0':lambda t:t[0]&t[1],'x1y1':lambda t:t[0]&t[2],'y0y1':lambda t:t[1]&t[2]}
def need(reps):
    res=set()
    for bit in range(7):
        found=None
        for qs in [(),('x1y0',),('x1y1',),('y0y1',),('x1y0','x1y1'),('x1y0','y0y1'),('x1y1','y0y1'),('x1y0','x1y1','y0y1')]:
            for a,b,c,d in itertools.product((0,1),repeat=4):
                if all(((v>>bit)&1)==(a^(b&t[0])^(c&t[1])^(d&t[2])^sum(QT[q](t) for q in qs)%2) for t,v in reps):
                    found=qs;break
            if found is not None: break
        res|=set(found)
    return tuple(sorted(res))
cnt=Counter()
best={}
for s in sols:
    n=need(s[7]); cnt[n]+=1
    best.setdefault(n,[]).append(s)
print(cnt)
for n in best:
    print(n); 
    for s in best[n][:6]: print("  ",s[:7])
