exec(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/lib2.py').read())
ALIGN=[('cx',U,M),ccx(T2,M,U),('cx',U,M),('cx',MP,M),ccx(T12,M,MP)]
info=get_info(TAU+ALIGN)
# try all single first gates, then 2-gate completion
best=[]
A1=apply_opts(info)
for k1 in range(len(OPTS)):
    A2=apply_opts(A1[k1])
    for k2 in range(len(OPTS)):
        A3=apply_opts(A2[k2])
        m=uniform_mask(A3)
        if m.any():
            for k3 in np.where(m)[0]:
                best.append((cost(OPTS[k1])+cost(OPTS[k2])+cost(OPTS[k3]),OPTS[k1],OPTS[k2],OPTS[k3]))
    if k1%200==0: print(k1,len(best),flush=True)
    if len(best)>2000: break
best.sort(); print(len(best))
for b in best[:10]: print(b)
