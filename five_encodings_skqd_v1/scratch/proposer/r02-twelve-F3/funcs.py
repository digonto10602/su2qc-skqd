exec(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/build1.py').read().split("if __name__")[0])
ALIGN=[('cx',U,M),ccx(T2,M,U),('cx',U,M),('cx',MP,M),ccx(T12,M,MP)]
base=TAU+ALIGN
par=lambda v: bin(v).count('1')&1
rows=[]
for c,nb in chains:
    if len(nb)!=2: continue
    rows.append((c,run(base,c),run(base,nb[0]),run(base,nb[1])))
for name,fn in [('x0',lambda c:c&1),('y0',lambda c:(c>>2)&1)]:
    for side in ('center','leaves'):
        sol=[]
        for f in range(128):
            for p in (0,1):
                ok=True
                for c,cc,a,b in rows:
                    tgt=fn(c)
                    if side=='center':
                        if par(f&cc)^p!=tgt: ok=False;break
                    else:
                        if par(f&a)^p!=tgt or par(f&b)^p!=tgt: ok=False;break
                if ok: sol.append((bin(f).count('1'),format(f,'07b'),p))
        sol.sort(); print(name,side,sol[:6])
