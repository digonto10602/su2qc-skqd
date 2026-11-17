import sys, json
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
import numpy as np
from fenc import ks, skqd_run
from fenc.codecs import get_codec
from skqd.krylov import sample_counts

def state(Lx, twoB, seed):
    """random complex state: twoB=None -> all labels, else the sector."""
    dim = ks.model(Lx).basis.dim
    idx = np.arange(dim) if twoB is None else np.asarray(ks.model(Lx).basis.sector(twoB))
    r = np.random.default_rng(seed)
    v = r.standard_normal(len(idx)) + 1j*r.standard_normal(len(idx))
    psi = np.zeros(dim, dtype=complex); psi[idx] = v/np.linalg.norm(v)
    return psi

def exact_sparse(codec, psi):
    """{string: complex amplitude <s|sum_b psi_b enc(b)>} -- own implementation, codec.encode only."""
    A = {}
    for b in np.nonzero(psi)[0]:
        k, a = codec.encode(int(b))
        for kk, aa in zip(np.asarray(k).tolist(), np.asarray(a).tolist()):
            A[kk] = A.get(kk, 0) + psi[b]*aa
    return A

def pearson(counts, probs, shots, min_exp=20.0):
    from scipy.stats import chi2
    keys = list(probs); p = np.array([probs[k] for k in keys]); o = np.array([counts.get(k,0) for k in keys], float)
    e = shots*p; big = e >= min_exp
    obs = list(o[big]); exp = list(e[big])
    if (~big).any(): obs.append(o[~big].sum()); exp.append(e[~big].sum())
    obs, exp = np.array(obs), np.array(exp); keep = exp>0
    st = float(np.sum((obs[keep]-exp[keep])**2/exp[keep])); dof = int(keep.sum()-1)
    return st, dof, float(chi2.sf(st, dof))

def tv(counts, probs, shots):
    keys = set(probs)|set(counts)
    return 0.5*sum(abs(counts.get(k,0)/shots - probs.get(k,0.0)) for k in keys)
