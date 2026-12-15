import sys, os, numpy as np, glob
S="/home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1"; SC="/tmp/claude-1000/s/777463290331/scratchpad"
sys.path.insert(0,S+"/src"); sys.path.insert(0,S+"/scripts")
import h_chunk as HK
for cell, cid in (("h_vqe_dupflux_2x3","B1_HPD_L3"),("h_vqe_spinnet_2x3","B0_HD_L1")):
    dev="quantinuum_h2_2"
    stored = f"{S}/results/h/noisy/chunks/{cell}/{dev}/{cid}/c000.npz"
    z=np.load(stored); n=len(z["w"])
    nn=min(n,20)
    m=HK.run_chunk(cell, dev, cid, 0, 0, nn, SC+"/chunk_out")
    new=np.load(HK.chunk_file(SC+"/chunk_out", cell, dev, cid, 0))
    print(cell,cid,"n stored",n,"compared first",nn, {k: bool(np.array_equal(z[k][:nn], new[k])) for k in z.files}, "P0", m["P0"])
