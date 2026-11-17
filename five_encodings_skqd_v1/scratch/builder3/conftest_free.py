import sys
sys.path.insert(0,'src')
import fenc.ks as ks
def term_list(Lx):
    M=ks.model(Lx)
    return [("diag",0)]+[("hop",l) for l in range(M.lat.n_links)]+[("plaq",p) for p in range(len(M.lat.plaquettes))]
