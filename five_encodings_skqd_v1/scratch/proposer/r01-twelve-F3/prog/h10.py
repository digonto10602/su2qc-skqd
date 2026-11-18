import sys; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
exec(open('prog/h2.py').read().split("txt=open")[0])
pre=[('cx',6,7),('cx',0,1),('cx',0,5),('ccx',1,1,5,1,0),('cch',1,1,6,1,0),('z',4),('cx',3,2),('cx',3,4),('ccx',2,1,4,1,3),('cch',2,1,7,1,3)]
post=[('cch',3,1,2,0,0),('ccx',1,0,3,0,0),('cx',1,0),('cx',1,3)]
orig=[('cx',0,5),('cx',1,6),('cx',6,0),('cx',3,4),('cx',2,7),('cx',7,3),('cx',0,3),('cx',1,2)]
V6=[('cx',1,6),('cx',6,0),('cx',7,3),('cx',2,3),('cx',0,3),('cx',1,2)]
extras=[('cx',0,5),('cx',3,4),('cx',2,7)]
for name,blk in [('orig',orig),('V6',V6)]+[('V6+'+str(e),[e]+V6) for e in extras]+[('V6+05+34',[extras[0],extras[1]]+V6),('V6+05+27',[extras[0],extras[2]]+V6),('V6+all',extras+V6)]:
    lam,bad=pivot_table(ctx,pre+blk+post,1,1)
    im=max(abs(v.imag) for v in lam.values())
    if bad<1e-9 and im<1e-9:
        ms=walsh(lam); print(name,len(blk),'GOOD',len(ms),gray_cost(ms),flush=True)
    else: print(name,len(blk),'bad',bad,im,flush=True)
