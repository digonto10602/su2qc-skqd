from search import *
def cswapn(V,c,a,b):
    V = g_cx(V,b,a); V=g_x(V,c); V = g_ccx(V,c,a,b); V=g_x(V,c); return g_cx(V,b,a)
def prefix(V):
    V = g_cx(V,0,1); V = g_cx(V,2,3)
    if mode=='s':
        V = cswapn(V,1,0,5); V = cswapn(V,3,2,4); V = g_ncx(V,3,2)
    return V
V0 = np.zeros((D,len(S)),complex); V0[S, np.arange(len(S))] = 1
mode = sys.argv[1] if len(sys.argv)>1 else 'p'
if mode in ('p','s'): V0 = prefix(V0)
W = int(sys.argv[2]) if len(sys.argv)>2 else 60
DEPTH = int(sys.argv[3]) if len(sys.argv)>3 else 8
MAXC = float(sys.argv[4]) if len(sys.argv)>4 else 40
beam = [(score(V0), 0.0, [], V0)]
best = beam[0]
t0=time.time()
seen=set()
for dep in range(DEPTH):
    cand = []
    for sc, cost, seq, V in beam:
        for name, gc, f in GATES:
            if cost+gc > MAXC: continue
            if seq and seq[-1]==name: continue
            V2 = f(V)
            key = hash(np.round(np.abs(V2),6).tobytes())
            if key in seen: continue
            seen.add(key)
            s2 = score(V2)
            cand.append((s2 + 0.15*(cost+gc), s2, cost+gc, seq+[name], f, V))
        if len(seen) > 2000000: seen.clear()
    cand.sort(key=lambda z: z[0])
    beam = [(z[1], z[2], z[3], z[4](z[5])) for z in cand[:W]]; cand=None
    if beam[0][0] < best[0] or (beam[0][0]==best[0] and beam[0][1]<best[1]): best = beam[0]
    print(dep, f"{time.time()-t0:.0f}s", beam[0][0], beam[0][1], beam[0][2], flush=True)
    for b in beam:
        if b[0]==0: print('FOUND', b[1], b[2]); sys.exit()
print('best', best[0], best[1], best[2])
