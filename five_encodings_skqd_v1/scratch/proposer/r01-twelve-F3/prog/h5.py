import sys; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
exec(open('prog/h2.py').read().split("txt=open")[0])
ops=fwd_ops()
new=ops[:2]+[('cx',0,5),('ccx',1,1,5,1,0)]+ops[6:12]+[('cx',3,4),('ccx',2,1,4,1,3)]+ops[16:]
lin=[i for i,o in enumerate(new) if o[0]=='cx']
print([(i,new[i]) for i in lin])
for r in range(1,4):
  for rem in itertools.combinations(lin,r):
    o2=[o for i,o in enumerate(new) if i not in rem]
    lam,bad=pivot_table(ctx,o2,1,1)
    im=max(abs(v.imag) for v in lam.values())
    if bad<1e-9 and im<1e-9:
        ms=walsh(lam); print(rem,[new[i] for i in rem],len(ms),gray_cost(ms),flush=True)
