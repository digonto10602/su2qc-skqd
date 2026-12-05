/-
Workstream HC (noisy_encodings_skqd_v1/notes/PLAN-HC-vqe-compression.md, section 4): library `CompressVqe`.

Step HC0: the library is empty apart from the axiom audit, which `scripts/hc_lean_registry.py` generates from the theorem
names of `Compress2x4` (vendored) and of `CompressVqe` (one `#print axioms` line per theorem).  Step HC4 adds the seed
theorems of the plan's section 4 under `CompressVqe/` (step HC4: `CompressVqe/Seed.lean`).
-/
import Compress2x4
import CompressVqe.Seed
import CompressVqe.AxiomAudit
