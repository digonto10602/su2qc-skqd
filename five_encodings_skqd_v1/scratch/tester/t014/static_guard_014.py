import sys
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import fenc
from fenc import ks
from fenc.codecs.twelve import TwelveCodec
from fenc.codecs.lsh import LshCodec
from fenc.codecs import get_codec
from skqd.exact import Model
M = Model(2, static_sites=(0,)); print("static_sites", M.lat.static_sites, M.lat.is_static(0), M.lat.is_static(1))
orig = ks.model
ks.model = lambda Lx: M
for C in (TwelveCodec, LshCodec):
    try: C(2); print(C.__name__, "NO ERROR")
    except ValueError as e: print(C.__name__, "ValueError:", str(e)[:90])
ks.model = orig
for n in ("twelve","lsh","spinnet"):
    for L in (2,3,4):
        c = get_codec(n, L); print(n, L, "ok", c.n_qubits)
