import sys; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
exec(open('prog/h10.py').read().split("orig=")[0])
def rows(blk):
    M=[1<<i for i in range(8)]
    for _,c,t in blk: M[t]^=M[c]
    return M
orig=[('cx',0,5),('cx',1,6),('cx',6,0),('cx',3,4),('cx',2,7),('cx',7,3),('cx',0,3),('cx',1,2)]
R=rows(orig); print([bin(r) for r in R])
base=[('cx',2,7),('cx',1,6),('cx',6,0),('cx',7,3),('cx',0,3),('cx',1,2)]
for name,blk in [('B6',base),('B6+05',[('cx',0,5)]+base),('B6+34',[('cx',3,4)]+base),('B8',[('cx',0,5),('cx',3,4)]+base)]:
    print(name,[bin(r) for r in rows(blk)][:4]==[bin(r) for r in R][:4], rows(blk)==R)
    lam,bad=pivot_table(ctx,pre+blk+post,1,1)
    im=max(abs(v.imag) for v in lam.values())
    if bad<1e-9 and im<1e-9:
        ms=walsh(lam); print(name,len(blk),'GOOD',len(ms),gray_cost(ms),flush=True)
    else: print(name,len(blk),'bad',bad,im,flush=True)
