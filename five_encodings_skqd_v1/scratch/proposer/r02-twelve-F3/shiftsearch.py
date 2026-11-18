import itertools
exec(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/build1.py').read().split("if __name__")[0])
ALIGN=[('cx',U,M),ccx(T2,M,U),('cx',U,M),('cx',MP,M),ccx(T12,M,MP)]
base=TAU+ALIGN
# precompute codes after base
info=[]
for c,nb in chains:
    if len(nb)!=2: continue
    info.append((run(base,c),run(base,nb[0]),run(base,nb[1])))
def ap(g,x):
    return run([g],x)
# shift gate: functional control: list of wires (xor) with polarity, side pol on j, target b
wires=[0,1,2,3,4,5]
funcs=[]
for k in (1,2):
    for comb in itertools.combinations(wires,k):
        funcs.append(comb)
def tof_func(x,side,comb,pol,b):
    if ((x>>J)&1)!=side: return x
    v=pol
    for w in comb: v^=(x>>w)&1
    return x^(1<<b) if v else x
sols=[]
opts=[(side,comb,pol,b) for side in (0,1) for comb in funcs for pol in (0,1) for b in (1,2,3,4,5) if b not in comb]
print(len(opts))
for o1,o2 in itertools.combinations(opts,2):
    S_=None; ok=True
    for cc,a,bb in info:
        x=[cc,a,bb]
        for (side,comb,pol,b) in (o1,o2):
            x=[tof_func(y,side,comb,pol,b) for y in x]
        s={x[0]^x[1],x[0]^x[2]}
        S_=s if S_ is None else S_&s
        if not S_: ok=False;break
    if ok:
        cost=sum(3+2*(len(o[1])-1) for o in (o1,o2))
        sols.append((cost,o1,o2,[format(v,'07b') for v in S_]))
sols.sort()
print(len(sols))
for s in sols[:20]: print(s)
