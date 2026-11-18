import sys; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from pipe import *
sol=eval(sys.argv[1]); d=int(sys.argv[2])
gates=TAU+expand(sol, rc=len(sys.argv)>3)
U=matrix(gates); V=U@E
# per weak chain: center label, leaf labels, signs, which leaf center matches
for c,a,b in W:
    lc=np.argmax(abs(V[:,c])); la=np.argmax(abs(V[:,a])); lb=np.argmax(abs(V[:,b]))
    ph=lambda k,l: V[l,k]
    sa=H1[c,a]*ph(a,la)/ph(c,lc); sb=H1[c,b]*ph(b,lb)/ph(c,lc)
    # bright = sa|la>+sb|lb> ; after H on m: amplitude on label with m=mc
    mc=(lc>>d)&1
    print(label(lc), "->", label(la), np.round(sa*2*np.sqrt(2),3), label(lb), np.round(sb*2*np.sqrt(2),3))
