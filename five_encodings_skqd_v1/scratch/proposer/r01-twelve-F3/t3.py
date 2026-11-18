from sim8 import *
N=8
def img(vecs, seq):
    cols=np.zeros((2**N,len(vecs)))
    for k,v in enumerate(vecs):
        for s,a in v: cols[s,k]=a
    sm=Sim(N,cols)
    for it in seq: sm.apply(it)
    for k in range(len(vecs)):
        w=sm.V[:,k]; nz=np.nonzero(np.abs(w)>1e-9)[0]
        print(' + '.join(f"{w[i].real:+.3f} {fmt8(i)}" for i in nz))
def st(x0,x1,qm,J,y0,y1,qmp,JR):
    return x0|(x1<<1)|(y0<<2)|(y1<<3)|(qmp<<4)|(qm<<5)|(J<<6)|(JR<<7)
r=np.sqrt(.5)
vecs=[[(st(0,0,0,0,1,1,0,0),1)], [(st(0,0,0,1,0,1,0,1),r),(st(0,0,0,1,1,0,1,1),r)], [(st(0,0,0,0,0,0,0,0),1)],
      [(st(0,0,0,1,0,0,0,1),1)]]
img(vecs, remap(seqR0,RM))
print('full')
vecs=[[(st(1,1,0,0,0,0,0,0),1)], [(st(1,0,0,1,0,1,0,1),.5),(st(1,0,0,1,1,0,1,1),.5),(st(0,1,1,1,0,1,0,1),-.5),(st(0,1,1,1,1,0,1,1),-.5)]]
img(vecs, frames())
img(vecs, [('cx',6,7)]+remap(seqR0,RM))
