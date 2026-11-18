exec(open('kill.py').read().split("base=frames()")[0])
base=frames()+core_fr
gs=[]
for t in NP:
    for c1,c2 in itertools.combinations([w for w in NP if w!=t],2):
        for p1 in (0,1):
            for p2 in (0,1): gs.append(('ccx',c1,p1,c2,p2,t))
first=[]
for g in gs:
    l=lam_table(base+[g])
    if l is None: continue
    first.append((len(walsh(l)),g))
first.sort()
res=[]
for n1,g1 in first[:25]:
    for g2 in gs:
        l=lam_table(base+[g1,g2])
        if l is None: continue
        n=len(walsh(l)); res.append((n,g1,g2))
res.sort(); print(res[:20],flush=True)
