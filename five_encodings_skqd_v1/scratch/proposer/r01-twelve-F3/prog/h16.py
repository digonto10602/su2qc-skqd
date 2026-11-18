import sys, ast; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
exec(open('prog/h14.py').read().split("tests=")[0])
NPv=[0,2,3,4,5,6,7]
moves=[('cx',w,8) for w in NPv]
for c1,c2 in itertools.combinations(NPv+[8],2):
    if 8 in (c1,c2): continue
    for p1 in (0,1):
        for p2 in (0,1): moves.append(('rccx',c1,p1,c2,p2,8))
def sc(fl):
    try: r=score(fl)
    except Exception as e: return None
    return r
beam=[((999,0,0),[])]
seen=set()
for depth in range(3):
    cand=[]
    for _,fl in beam:
        for m in moves:
            f2=fl+[m]; key=tuple(sorted(f2))
            if key in seen: continue
            seen.add(key)
            r=sc(f2)
            if r: cand.append((r,f2))
    cand.sort(key=lambda x:x[0]); beam=cand[:6]
    print('depth',depth+1,[(r,f) for r,f in cand[:6]],flush=True)
