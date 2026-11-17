from common import *
import hashlib
mode = sys.argv[1]
psi = state(3, 0, 5); psi2 = state(2, None, 6); psi3 = state(3, 2, 7)
if mode == "tiny":          # force table-cache eviction on every insertion (source untouched: module attribute set from outside)
    skqd_run._TABLE_BYTES = 1
h = hashlib.sha256()
for rep in range(2):
    for (Lx, p, sh, c) in ((3, psi, 200000, 1), (2, psi2, 100000, 2), (3, psi3, 300000, 3), (3, psi, 200000, 1)):
        got = skqd_run.sample("twelve", Lx, p, sh, skqd_run.circuit_rng(77, sh, c))
        h.update(repr(list(got.items())).encode())
print(mode, h.hexdigest(), "tables cached:", len(skqd_run._tables), "bytes:", skqd_run._table_bytes)
