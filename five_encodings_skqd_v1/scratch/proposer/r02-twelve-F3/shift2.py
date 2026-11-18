import numpy as np, itertools, sys
exec(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/build1.py').read().split("if __name__")[0])
def get_info(base):
    info=[]
    for c,nb in chains:
        if len(nb)!=2: continue
        info.append((run(base,c),run(base,nb[0]),run(base,nb[1])))
    return np.array(info,dtype=np.int64)  # 12x3
POP=np.array([bin(i).count('1')&1 for i in range(256)],dtype=np.int64)
def gate_opts():
    opts=[]
    for side in (0,1):
        for f in range(1,64):      # functional over wires 0..5
            for pol in (0,1):
                for t in range(6):
                    if (f>>t)&1: continue
                    opts.append((side,f,pol,t))
    return opts
OPTS=gate_opts()
def apply_opts(arr):
    # arr: (12,3) -> (nopt,12,3)
    out=np.empty((len(OPTS),)+arr.shape,dtype=np.int64)
    jb=(arr>>J)&1
    for k,(side,f,pol,t) in enumerate(OPTS):
        on=(jb==side)&((POP[arr&f]^pol)==1)
        out[k]=arr^(on.astype(np.int64)<<t)
    return out
def uniform_mask(arrs):
    # arrs: (n,12,3) -> bool n : offsets sets equal
    o1=arrs[:,:,0]^arrs[:,:,1]; o2=arrs[:,:,0]^arrs[:,:,2]
    lo=np.minimum(o1,o2); hi=np.maximum(o1,o2)
    return ((lo==lo[:,:1]).all(1))&((hi==hi[:,:1]).all(1))
def cost(o): return 3+2*(bin(o[1]).count('1')-1)
def search(base,maxshow=10):
    info=get_info(base)
    A1=apply_opts(info)
    sols=[]
    m1=uniform_mask(A1)
    for k in np.where(m1)[0]: sols.append((cost(OPTS[k]),OPTS[k]))
    for k1 in range(len(OPTS)):
        A2=apply_opts(A1[k1])
        m=uniform_mask(A2)
        for k2 in np.where(m)[0]:
            sols.append((cost(OPTS[k1])+cost(OPTS[k2]),OPTS[k1],OPTS[k2]))
    sols.sort()
    return sols
if __name__=='__main__':
    ALIGN=[('cx',U,M),ccx(T2,M,U),('cx',U,M),('cx',MP,M),ccx(T12,M,MP)]
    s=search(TAU+ALIGN)
    print(len(s))
    for x in s[:15]: print(x)
