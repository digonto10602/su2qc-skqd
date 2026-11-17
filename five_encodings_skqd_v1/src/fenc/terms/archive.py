"""M4 -- vendored su2qc-encoding archive entries and programs (plan 003 section 4.1, METHODS section 5).
Step 4.0: stubs only; implemented in plan 003 step 4.1."""
from __future__ import annotations


def entry(encoding: str, entry_id: str) -> dict:
    """The vendored archive JSON plus "path" (absolute program path); ValueError on a sha256 mismatch."""
    raise NotImplementedError("fenc.terms.archive.entry: plan 003 step 4.1")


def program_circuit(encoding: str, entry_id: str, alpha: float, beta: float):
    """(QuantumCircuit, n_data, n_outer) of the archive step program built at (alpha, beta)."""
    raise NotImplementedError("fenc.terms.archive.program_circuit: plan 003 step 4.1")
