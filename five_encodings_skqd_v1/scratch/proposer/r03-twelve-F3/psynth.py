import random, itertools
def pc(x): return bin(x).count('1')
NW=8
def restore_cost(rows):
    # greedy elimination back to identity; returns list of cx ops
    rows=list(rows); ops=[]
    # BFS-ish: simple gaussian elimination (not optimal)
    n=len(rows)
    for col in range(n):
        piv=[r for r in range(n) if (rows[r]>>col)&1 and r>=col and all(not((rows[r]>>c)&1) for c in range(col)) ]
        pass
    return None
def synth(targets, p, wires, restarts=200, seed=0, maxsteps=80):
    """targets: set of parities (int over wire bits) each containing bit p. returns best (cost, ops) ops: ('cx',a,b) or ('rz',w,t)"""
    rng=random.Random(seed); best=None
    for r in range(restarts):
        rows={w:1<<w for w in wires}
        todo=set(targets)
        ops=[]
        for w in wires:
            if rows[w] in todo: todo.discard(rows[w]); ops.append(('rz',w,rows[w]))
        steps=0
        while todo and steps<maxsteps:
            steps+=1
            cands=[]
            for a in wires:
                for b in wires:
                    if a==b: continue
                    nb=rows[b]^rows[a]
                    hit=1 if nb in todo else 0
                    # score: hits, then reduction of min dist sum
                    cands.append((hit,a,b,nb))
            hits=[c for c in cands if c[0]]
            if hits:
                h,a,b,nb=rng.choice(hits)
            else:
                # choose move minimizing sum over todo of min over wires hamming distance
                def score(a,b,nb):
                    rr=dict(rows); rr[b]=nb
                    return sum(min(pc(t^rr[w]) for w in wires) for t in todo)
                sc=[(score(a,b,nb),rng.random(),a,b,nb) for h,a,b,nb in cands]
                sc.sort(); _,_,a,b,nb=sc[0]
            rows[b]=nb; ops.append(('cx',a,b))
            if nb in todo: todo.discard(nb); ops.append(('rz',b,nb))
        if todo: continue
        # restore: BFS over cx moves greedy (rows to identity)
        rest=restore(rows,wires,rng)
        if rest is None: continue
        c=sum(1 for o in ops if o[0]=='cx')+len(rest)
        if best is None or c<best[0]: best=(c,ops+[('cx',a,b) for a,b in rest])
    return best
def restore(rows,wires,rng,limit=40):
    rows=dict(rows); seq=[]
    def dist(rows): return sum(pc(rows[w]^(1<<w)) for w in wires)
    while dist(rows)>0 and len(seq)<limit:
        cands=[]
        for a in wires:
            for b in wires:
                if a==b: continue
                rr=dict(rows); rr[b]^=rows[a]
                cands.append((dist(rr),rng.random(),a,b))
        cands.sort(); d,_,a,b=cands[0]
        rows[b]^=rows[a]; seq.append((a,b))
    return seq if dist(rows)==0 else None
if __name__=='__main__':
    W=[0,2,3,4,5,6,7]; p=1
    MASKS = [0, 1, 8, 20, 21, 24, 32, 33, 38, 39, 42, 43, 48, 53, 56, 57, 82, 86, 96, 97, 102, 103, 106, 107, 110, 120, 121, 126]
    T=set()
    for m in MASKS:
        par=1<<p
        for k,w in enumerate(W):
            if (m>>k)&1: par|=1<<w
        T.add(par)
    b=synth(T,p,list(range(8)),restarts=300)
    print(b[0])
