import itertools, heapq, sys
exec(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/search1.py').read().split("res=[]")[0])
weak.sort()
taus=sorted(set(w[0] for w in weak))  # 6 weak blocks
blockinfo={}
for tau in taus:
    ch=[w for w in weak if w[0]==tau]
    y0=[w for w in ch if w[1]==0][0]; y1=[w for w in ch if w[1]==1][0]
    blockinfo[tau]=((y0[3],y0[4]),(y1[3],y1[4]))
print(blockinfo)
M,MP,U=2,1,0   # bit positions in 3-bit (m=4,mp=2,u=1)
def tval(mask,pol,tau):
    return par(mask & ((tau[0]<<2)|(tau[1]<<1)|tau[2]))^pol
# gates: functions on (tau, x) -> x for j=1 states
G=[]
def addg(name,cost,fn): G.append((name,cost,fn))
for c in (M,MP):
    for t in (M,MP,U):
        if t!=c: addg(f"cx({c}->{t})",1,(lambda c,t:(lambda tau,x: x^(1<<t) if (x>>c)&1 else x))(c,t))
for t in (M,MP,U):
    addg(f"cx(j->{t})",1,(lambda t:(lambda tau,x: x^(1<<t)))(t))
conds=[(mk,pl) for mk in range(1,8) for pl in (0,1)]
for mk,pl in conds:
    extra=2*(bin(mk).count('1')-1)
    for c in (M,MP):
        for t in (M,MP,U):
            if t!=c: addg(f"tof(t{mk}^{pl},{c}->{t})",3+extra,(lambda mk,pl,c,t:(lambda tau,x: x^(1<<t) if ((x>>c)&1 and tval(mk,pl,tau)) else x))(mk,pl,c,t))
    for t in (M,MP,U):
        addg(f"tof(j,t{mk}^{pl}->{t})",3+extra,(lambda mk,pl,t:(lambda tau,x: x^(1<<t) if tval(mk,pl,tau) else x))(mk,pl,t))
for pl in (0,1):
    for t in (M,MP):
        addg(f"tof(j,u^{pl}->{t})",3,(lambda pl,t:(lambda tau,x: x^(1<<t) if ((x)&1)^pl else x))(pl,t))
# nonlinear within block: controls m & (mp|u), mp & u, with polarity on second
for c1 in (M,MP):
    for c2 in (M,MP,U):
        if c2==c1: continue
        for pl in (0,1):
            for t in (M,MP,U):
                if t in (c1,c2): continue
                addg(f"tof({c1},{c2}^{pl}->{t})",3,(lambda c1,c2,pl,t:(lambda tau,x: x^(1<<t) if ((x>>c1)&1 and ((x>>c2)&1)^pl) else x))(c1,c2,pl,t))
print(len(G))

# compact state: list of 24 positions (block-major: y0a,y0b,y1a,y1b)
start=[]
for tau in taus:
    (a1,a2),(b1,b2)=blockinfo[tau]; start+= [a1,a2,b1,b2]
def enc(l):
    v=0
    for x in l: v=(v<<3)|x
    return v
def dec(v):
    l=[0]*24
    for i in range(23,-1,-1): l[i]=v&7; v>>=3
    return l
def goal(l):
    for Wv in range(2,8):
        for Up in range(8):
            ok=True
            for bi in range(6):
                a1,a2,b1,b2=l[4*bi:4*bi+4]
                if {a1,a2}!={Up,Up^Wv} or {b1,b2}!={Up^1,Up^1^Wv}: ok=False;break
            if ok: return (Wv,Up)
    return None
MAXC=int(sys.argv[1]) if len(sys.argv)>1 else 12
s0=enc(start)
dist={s0:0}; par_={s0:None}; pq=[(0,s0)]; sols=[]
while pq:
    d,sv=heapq.heappop(pq)
    if dist[sv]<d: continue
    l=dec(sv)
    g=goal(l)
    if g:
        path=[];x=sv
        while par_[x] is not None: x,nm=par_[x]; path.append(nm)
        sols.append((d,path[::-1],g))
        if len(sols)>=30: break
    if sols and d>sols[0][0]+1: break
    for gi,(name,c,fn) in enumerate(G):
        nd=d+c
        if nd>MAXC: continue
        nl=[fn(taus[i//4],x) for i,x in enumerate(l)]
        ns=enc(nl)
        if dist.get(ns,1e9)>nd:
            dist[ns]=nd; par_[ns]=(sv,name)
            heapq.heappush(pq,(nd,ns))
print('explored',len(dist))
for s in sols: print(s)
