"""Phase 0 of noisy_encodings_skqd_v1: shared paths, the row list, provenance, and the representative circuits.

A *row* is one (encoding, variant, lattice).  Encodings:
  dupflux  - the package's duplicated-flux encoding (src/skqd/codec.py), compressed families of the AI compression study
             (2x4_compression_using_ai_v1/families.py: get_family / get_family_ir), class A (operator-exact) and class B
             (exact on its own reference input only);
  twelve, spinnet, lsh - the three Kogut-Susskind encodings of five_encodings_skqd_v1, variant "m7" (the most compressed one).

The *representative circuit* of a row is its largest-k circuit (dupflux: k = 5 from the family or its _k5 add-on, the one
with the most 2q gates; m7: k = KMAX = 4, B = 0, the reference whose preparation has the most CX).  A full m7 circuit is
build_prepare(ref) followed by build_step(theta = k dt) assembled on the codec register + shared ancillas exactly as
five_encodings_skqd_v1/scripts/m3_counts.assemble does.

Everything outside noisy_encodings_skqd_v1/ is imported read-only.  This module imports fenc / c2x4 lazily, so the
GPU-side probe (qiskit 1.4.3) can import the light parts.
"""
from __future__ import annotations

import json
import os
import pickle
import platform
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)                                   # noisy_encodings_skqd_v1
ROOT = os.path.dirname(STUDY)                                   # repository
FENC = os.path.join(ROOT, "five_encodings_skqd_v1")
C2X4 = os.path.join(ROOT, "2x4_compression_using_ai_v1")
NOISE_SRC = os.path.join(C2X4, "noise", "src")
CACHE = os.path.join(STUDY, ".cache", "phase0")
RESULTS = os.path.join(STUDY, "results", "phase0")

ROWS = []
for L, fams in (("2x2", ("compressed_circuit_llm_2x2_classA", "compressed_circuit_llm_2x2_classB")),
                ("2x3", ("compressed_circuit_llm_2x3_classA", "compressed_circuit_llm_2x3_classB")),
                ("2x4", ("compressed_circuit_llm_2x4_classA_v2", "compressed_circuit_llm_2x4_classB_v2",
                         "compressed_circuit_llm_2x4_classA_v1", "compressed_circuit_llm_2x4_classB_v1"))):
    for f in fams:
        cls = "classA" if "classA" in f else "classB"
        ver = "v1" if f.endswith("_v1") else ("v2" if f.endswith("_v2") else "")
        ROWS.append({"id": f"dupflux_{cls}{'_' + ver if ver else ''}_{L}", "encoding": "dupflux",
                     "variant": cls + (f"_{ver}" if ver else ""), "lattice": L, "family": f,
                     "addon": (f + "_k5") if L in ("2x2", "2x3") else None,
                     "probe": not f.endswith("_v1")})          # v1 is superseded by v2 at 2x4: inventory only
for enc in ("twelve", "spinnet", "lsh"):
    for L in ("2x2", "2x3", "2x4"):
        ROWS.append({"id": f"{enc}_m7_{L}", "encoding": enc, "variant": "m7", "lattice": L, "probe": True})

ROW = {r["id"]: r for r in ROWS}
DEVICES_ALL = ["quantinuum_h2_2", "quantinuum_helios_1", "ionq_forte", "ionq_tempo", "ibm_heron_r2_fez",
               "ibm_heron_r3_boston"]
KIND = {"quantinuum_h2_2": "quantinuum", "quantinuum_helios_1": "quantinuum", "ionq_forte": "ionq",
        "ionq_tempo": "ionq", "ibm_heron_r2_fez": "ibm", "ibm_heron_r3_boston": "ibm"}
G2 = 4.0


def set_threads(n: int):
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[v] = str(n)


def add_paths(fenc=True):
    for p in ([os.path.join(ROOT, "src"), NOISE_SRC, C2X4] + ([os.path.join(FENC, "src"), os.path.join(FENC, "scripts")]
                                                                if fenc else [])):
        if p not in sys.path:
            sys.path.insert(0, p)


def git_commit() -> dict:
    try:
        h = subprocess.check_output(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], text=True).strip()
        st = subprocess.check_output(["git", "-C", ROOT, "status", "--porcelain", "--", os.path.relpath(STUDY, ROOT)],
                                     text=True)
        return {"commit": h, "study_folder_untracked_or_dirty": bool(st.strip())}
    except Exception as exc:                                     # recorded, never swallowed silently
        return {"commit": f"unavailable: {exc}"}


def machine() -> dict:
    d = {"node": platform.node(), "platform": platform.platform(), "python": platform.python_version(),
         "executable": sys.executable, "cpu_count": os.cpu_count()}
    try:
        d["cpu_model"] = [l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")][0]
        d["mem_total_GiB"] = round(int([l for l in open("/proc/meminfo") if l.startswith("MemTotal")][0].split()[1])
                                   / 2 ** 20, 2)
    except Exception as exc:
        d["cpuinfo_error"] = str(exc)
    try:
        d["affinity"] = sorted(os.sched_getaffinity(0))
    except Exception:
        pass
    for mod in ("qiskit", "qiskit_aer", "numpy", "scipy", "qiskit_ibm_runtime"):
        try:
            d[mod] = __import__(mod).__version__
        except Exception as exc:
            d[mod] = f"not importable: {type(exc).__name__}"
    return d


def gpu_info() -> dict:
    try:
        out = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.used,memory.total,driver_version",
                                       "--format=csv,noheader,nounits"], text=True).strip()
        name, used, tot, drv = [x.strip() for x in out.split(",")]
        return {"name": name, "memory_used_MiB": int(used), "memory_total_MiB": int(tot), "driver": drv}
    except Exception as exc:
        return {"error": str(exc)}


def provenance(extra=None) -> dict:
    p = {"git": git_commit(), "machine": machine(), "command": " ".join([sys.executable] + sys.argv),
         "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if extra:
        p.update(extra)
    return p


def dump(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as fh:
        json.dump(obj, fh, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    os.replace(path + ".tmp", path)


def cache_path(row_id: str, name: str) -> str:
    return os.path.join(CACHE, row_id, name)


# ---------------------------------------------------------------------------------------------- circuits (coding env)
def dupflux_records(row):
    """[(cid, QuantumCircuit, metadata, ir_gates)] of every circuit of the row (family + k5 add-on)."""
    add_paths(fenc=False)
    import families as F
    out = []
    for name in [row["family"]] + ([row["addon"]] if row.get("addon") else []):
        ir = {cid: g for cid, g, _ in F.get_family_ir(name)}
        for cid, qc, md in F.get_family(name):
            out.append((cid, qc, md, ir[cid]))
    return out


def m7_parts(enc: str, Lx: int, twoB: int, ref: int, k: int):
    """(prepare TermCircuit, step list, codec, dt) of the m7 circuit for (sector, reference, k)."""
    add_paths()
    import fenc  # noqa: F401
    from fenc import ks, terms
    from fenc.codecs import get_codec
    dt = ks.reference(Lx, G2, twoB)["dt"]
    st = terms.build_step(enc, Lx, k * dt, G2, variant="m7")
    prep = terms.build_prepare(enc, Lx, ref)
    return prep, st, get_codec(enc, Lx), dt


def m7_circuit(enc: str, Lx: int, twoB: int, ref: int, k: int):
    """(QuantumCircuit without measurement, n_data, dt): prepare + one coarse step at theta = k dt."""
    import m3_counts as m3
    prep, st, codec, dt = m7_parts(enc, Lx, twoB, ref, k)
    return m3.assemble([prep] + st, codec.n_qubits), int(codec.n_qubits), dt


IR_BASIS = ["cx", "cz", "rz", "ry", "rx", "h", "x", "p", "sx"]


def qiskit_to_ir(qc):
    """IR gate list [(name, [qubits], param)] of the sparse engine (skqd.sparse_sim.apply_ir), via an exact
    optimization-level-0 translation to IR_BASIS (no gate is merged or dropped)."""
    from qiskit import transpile
    t = transpile(qc, basis_gates=IR_BASIS, optimization_level=0)
    ir = []
    if abs(float(t.global_phase)) > 0:
        ir.append(("gphase", [], float(t.global_phase)))
    for ins in t.data:
        nm = ins.operation.name
        if nm in ("barrier", "measure"):
            continue
        qs = [t.find_bit(x).index for x in ins.qubits]
        par = float(ins.operation.params[0]) if ins.operation.params else None
        ir.append((nm, qs, par))
    return ir


def load_rep(row_id: str):
    """(logical QuantumCircuit, ir gates, info) of the representative circuit, from the cache written by p0_inventory."""
    with open(cache_path(row_id, "rep.pkl"), "rb") as fh:
        return pickle.load(fh)
