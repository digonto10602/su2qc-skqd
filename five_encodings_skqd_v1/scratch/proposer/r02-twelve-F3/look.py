exec(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/search1.py').read().split("res=[]")[0])
seqs=[ [((0,1),1,2),((0,1),2,4),((2,0),4,2),((4,0),4,1)] ]
def cval(cd,tau):
    mk,ng=cd; return par(mk & ((tau[0]<<2)|(tau[1]<<1)|tau[2]))^ng
for seq in seqs:
    for tau,y,C,P1,P2 in sorted(weak):
        c,p1,p2=C,P1,P2
        for g in seq:
            c=apply(g,tau,c);p1=apply(g,tau,p1);p2=apply(g,tau,p2)
        print(tau,y,'C',format(c,'03b'),'offs',format(c^p1,'03b'),format(c^p2,'03b'),' W',format(p1^p2,'03b'))
