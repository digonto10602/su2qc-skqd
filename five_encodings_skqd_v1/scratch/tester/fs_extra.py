"""Tester extra: orthonormality of embedded dressed states, leakage of H_full D out of span(D), negative controls."""
import json, sys, time, numpy as np, scipy.sparse as sp
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import fenc
from fenc import ks
from fenc.params import POINTS
from skqd.fullspace import FullSpace
t0=time.time()
M=ks.model(2); fs=FullSpace(M.lat)
D=fs.embed_dressed(M.basis,M.builder); Ds=sp.csr_matrix(D)
g2,m=next(iter(POINTS.items()))
Hf=fs.hamiltonian(g2,m); HD=(Hf@Ds).toarray()
Hd=D.conj().T@HD
out={"commit":"44571a3f+uncommitted","basis_dim":int(M.basis.dim),"D_shape":list(D.shape),
 "orth_err":float(np.abs(D.conj().T@D-np.eye(D.shape[1])).max()),
 "dev_dressed":float(np.abs(Hd-M.H(g2,m).toarray()).max()),
 "leak":float(np.abs(HD-D@Hd).max()),
 "ctrl_mass_m_plus_0.01":float(np.abs(Hd-M.H(g2,m+0.01).toarray()).max()),
 "ctrl_g2_plus_0.1":float(np.abs(Hd-M.H(g2+0.1,m).toarray()).max()),
 "ctrl_hopping_sign":float(np.abs(Hd-(2*np.diag(np.diag(M.H(g2,m).toarray()))-M.H(g2,m).toarray())).max()),
 "herm_Hfull":float(abs(Hf-Hf.conj().T).max()),"wall_s":time.time()-t0}
print(out); json.dump(out,open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/fs_extra.json","w"),indent=1)
