import sys; sys.path.insert(0,"src")
import fenc
from fenc import ks, terms, verify
from fenc.codecs import get_codec
from fenc.terms import term_sequence
Lx=int(sys.argv[1]); g2=4.0
M=ks.model(Lx); th=0.1
allb=[int(b) for t in (0,2) for b in M.basis.sector(t)]
for enc in ("spinnet","lsh","twelve"):
    codec=get_codec(enc,Lx); cache={}
    def pats(b,qs):
        if b not in cache:
            k,a=codec.encode(b); cache[b]=[int(x) for x in k]
        return {tuple((key>>q)&1 for q in qs) for key in cache[b]}
    worst=[]
    for kind,idx in term_sequence(Lx):
        if kind=="diag": continue
        tc=terms.build_term(enc,Lx,kind,idx,th,g2)
        qs=list(tc.qubits)
        full=set(); [full.update(pats(b,qs)) for b in allb]
        cov=set(); [cov.update(pats(b,qs)) for b in verify.local_cover(Lx,kind,idx)]
        worst.append((kind+str(idx),len(full),len(cov),full<=cov))
    print(enc,Lx,"all local-bit patterns covered:",all(w[3] for w in worst)); print("   ",[(w[0],w[1],w[2]) for w in worst if not w[3]]); print("   covered:",[w[0] for w in worst if w[3]])
