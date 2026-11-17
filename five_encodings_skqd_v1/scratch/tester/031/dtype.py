import sys; sys.path.insert(0,"../../../src")
import fenc; from fenc import ks
M=ks.model(4); idx=M.basis.sector(2); h=M.H(4.0,0.75)[idx][:,idx]
print(h.dtype, h.nnz, h.shape)
