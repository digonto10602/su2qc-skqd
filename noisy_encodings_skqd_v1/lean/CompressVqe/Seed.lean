/-
Workstream HC, step HC4: the seed theorems of plan section 4 (notes/PLAN-HC-vqe-compression.md, "New theorems to
state and prove in lean/CompressVqe/").  Conventions of the vendored library `Compress2x4`: an n-qubit basis label
is `Q n = Fin n → Bool`, a CNOT is the permutation matrix `perm (cxE c t _)`, two-qubit gates written as 4 x 4
matrices use the basis |00>, |01>, |10>, |11> with the FIRST qubit as the high bit (control first), `RZZ` and `Ry`
are those of `Sanity.lean` and `Reach.lean`.

What Lean proves here are rules, valid for every register size and every angle.  That a particular circuit is an
instance of a rule (which subspace, which reference set, which commuting pair) stays numerical (X1-X5), as in the
manual's section 6.3.
-/
import Compress2x4

open Matrix NormedSpace Compress2x4

namespace CompressVqe

set_option linter.unusedSectionVars false

variable {m : Type*} [Fintype m] [DecidableEq m]

/-! ### Composition and reordering on an invariant subspace -/

/-- `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V,
and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V.  Segments that are exact on the
valid states compose to an exact unit (the assembler). -/
theorem compose_exact_on_invariant (C1 C2 U1 U2 : Matrix m m ℂ) (V : Set (m → ℂ)) (φ1 φ2 : ℝ)
    (h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))
    (hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)
    (h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v)) :
    ∀ v ∈ V, (C2 * C1) *ᵥ v = Complex.exp ((φ1 + φ2 : ℝ) * Complex.I) • ((U2 * U1) *ᵥ v) := by
  intro v hv
  rw [← Matrix.mulVec_mulVec, h1 v hv, Matrix.mulVec_smul, h2 _ (hinv v hv), smul_smul,
    ← Matrix.mulVec_mulVec]
  congr 1
  rw [← Complex.exp_add]
  congr 1
  push_cast
  ring

/-- `exp_comm_indep_angles`: if A B = B A, then e^{aA} e^{bB} = e^{bB} e^{aA} for all a, b (independent angles):
commuting terms may be reordered whatever their angles. -/
theorem exp_comm_indep_angles (A B : Matrix m m ℂ) (h : A * B = B * A) (a b : ℂ) :
    exp (a • A) * exp (b • B) = exp (b • B) * exp (a • A) := by
  have hc : Commute (a • A) (b • B) := ((show Commute A B from h).smul_left a).smul_right b
  exact (hc.exp).eq

/-- `comm_on_invariant`: circuits C1, C2 that equal commuting operators A1, A2 on a set V that both A1 and A2 map
into itself commute on V. -/
theorem comm_on_invariant (C1 C2 A1 A2 : Matrix m m ℂ) (V : Set (m → ℂ))
    (h1 : ∀ v ∈ V, C1 *ᵥ v = A1 *ᵥ v) (h2 : ∀ v ∈ V, C2 *ᵥ v = A2 *ᵥ v)
    (hA1 : ∀ v ∈ V, A1 *ᵥ v ∈ V) (hA2 : ∀ v ∈ V, A2 *ᵥ v ∈ V) (hcomm : A1 * A2 = A2 * A1) :
    ∀ v ∈ V, C2 *ᵥ (C1 *ᵥ v) = C1 *ᵥ (C2 *ᵥ v) := by
  intro v hv
  rw [h1 v hv, h2 _ (hA1 v hv), h2 v hv, h1 _ (hA2 v hv), Matrix.mulVec_mulVec, Matrix.mulVec_mulVec, hcomm]

/-! ### Shared frames -/

/-- `conj_merge`: two terms in the same frame W (W W' = 1) share it: (W' A W)(W' B W) = W' (A B) W. -/
theorem conj_merge (W W' A B : Matrix m m ℂ) (hW : W * W' = 1) :
    (W' * A * W) * (W' * B * W) = W' * (A * B) * W := by
  calc (W' * A * W) * (W' * B * W) = W' * A * (W * W') * B * W := by simp only [Matrix.mul_assoc]
    _ = W' * (A * B) * W := by rw [hW, Matrix.mul_one]; simp only [Matrix.mul_assoc]

/-- `conj_merge_through`: an operator M that commutes with the frame W can sit between the two terms:
(W' A W) M (W' B W) = W' (A M B) W. -/
theorem conj_merge_through (W W' A B M : Matrix m m ℂ) (hW : W * W' = 1) (hM : W * M = M * W) :
    (W' * A * W) * M * (W' * B * W) = W' * (A * M * B) * W := by
  calc (W' * A * W) * M * (W' * B * W) = W' * A * (W * M) * W' * B * W := by simp only [Matrix.mul_assoc]
    _ = W' * A * M * (W * W') * B * W := by rw [hM]; simp only [Matrix.mul_assoc]
    _ = W' * (A * M * B) * W := by rw [hW, Matrix.mul_one]; simp only [Matrix.mul_assoc]

/-! ### Two-qubit forms (4 x 4 matrices, control = first qubit = high bit) -/

/-- CNOT with control on the first qubit: swaps |10> and |11>. -/
def CX4 : Matrix (Fin 4) (Fin 4) ℂ := !![1, 0, 0, 0; 0, 1, 0, 0; 0, 0, 0, 1; 0, 0, 1, 0]

/-- Sign of Z on the second qubit: |00>, |01>, |10>, |11> -> 1, -1, 1, -1. -/
def ztSign : Fin 4 → ℂ := ![1, -1, 1, -1]

/-- Rz(theta) = exp(-i (theta/2) Z) on the second qubit (identity on the first), as the diagonal matrix it is. -/
noncomputable def RzT (θ : ℝ) : Matrix (Fin 4) (Fin 4) ℂ :=
  Matrix.diagonal fun i => Complex.exp (-((θ : ℂ) / 2) * Complex.I * ztSign i)

/-- `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`). -/
theorem rzz_as_cx_rz_cx (θ : ℝ) : CX4 * RzT θ * CX4 = RZZ θ := by
  ext i j
  fin_cases i <;> fin_cases j <;> simp only [Matrix.mul_apply, Fin.sum_univ_four] <;>
    simp [CX4, RzT, RZZ, ztSign, zzSign, Matrix.diagonal_apply]

/-- Controlled Ry(phi): identity when the first qubit is 0, Ry(phi) on the second when it is 1. -/
noncomputable def CRy (φ : ℝ) : Matrix (Fin 4) (Fin 4) ℂ :=
  !![1, 0, 0, 0; 0, 1, 0, 0;
     0, 0, (Real.cos (φ / 2) : ℂ), -(Real.sin (φ / 2) : ℂ);
     0, 0, (Real.sin (φ / 2) : ℂ), (Real.cos (φ / 2) : ℂ)]

/-- Ry(x) on the second qubit (identity on the first). -/
noncomputable def RyT (x : ℝ) : Matrix (Fin 4) (Fin 4) ℂ :=
  !![(Real.cos (x / 2) : ℂ), -(Real.sin (x / 2) : ℂ), 0, 0;
     (Real.sin (x / 2) : ℂ), (Real.cos (x / 2) : ℂ), 0, 0;
     0, 0, (Real.cos (x / 2) : ℂ), -(Real.sin (x / 2) : ℂ);
     0, 0, (Real.sin (x / 2) : ℂ), (Real.cos (x / 2) : ℂ)]

/-- Z (x) Y. -/
def ZY : Matrix (Fin 4) (Fin 4) ℂ :=
  !![0, -Complex.I, 0, 0; Complex.I, 0, 0, 0; 0, 0, 0, Complex.I; 0, 0, -Complex.I, 0]

/-- (Z (x) Y)^2 = 1, so exp(i a Z (x) Y) = cos a + i sin a Z (x) Y (the closed form `RZY` below). -/
theorem ZY_mul_ZY : ZY * ZY = 1 := by
  ext i j
  fin_cases i <;> fin_cases j <;> simp only [Matrix.mul_apply, Fin.sum_univ_four] <;>
    simp [ZY, Matrix.one_apply]

/-- i Z (x) Y, written out (real entries). -/
def IZY : Matrix (Fin 4) (Fin 4) ℂ := !![0, 1, 0, 0; -1, 0, 0, 0; 0, 0, 0, -1; 0, 0, 1, 0]

theorem I_smul_ZY : Complex.I • ZY = IZY := by
  ext i j
  fin_cases i <;> fin_cases j <;> simp [ZY, IZY]

/-- The two-qubit rotation exp(i a Z (x) Y) in its closed form cos a + i sin a Z (x) Y (valid since (Z (x) Y)^2 = 1,
`ZY_mul_ZY`; i Z (x) Y = `IZY` by `I_smul_ZY`). -/
noncomputable def RZY (a : ℝ) : Matrix (Fin 4) (Fin 4) ℂ :=
  (Real.cos a : ℂ) • (1 : Matrix (Fin 4) (Fin 4) ℂ) + (Real.sin a : ℂ) • IZY

/-- `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation
exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`).  A controlled rotation is one parametrised two-qubit gate. -/
theorem cry_as_rzz (φ : ℝ) : CRy φ = RyT (φ / 2) * RZY (φ / 4) := by
  have hx : φ / 2 / 2 = φ / 4 := by ring
  have hc : (Real.cos (φ / 2) : ℂ) = (Real.cos (φ / 4) : ℂ) ^ 2 - (Real.sin (φ / 4) : ℂ) ^ 2 := by
    have : Real.cos (φ / 2) = Real.cos (φ / 4) ^ 2 - Real.sin (φ / 4) ^ 2 := by
      rw [show φ / 2 = 2 * (φ / 4) by ring, Real.cos_two_mul, ← Real.cos_sq_add_sin_sq (φ / 4)]
      ring
    exact_mod_cast this
  have hs : (Real.sin (φ / 2) : ℂ) = 2 * (Real.sin (φ / 4) : ℂ) * (Real.cos (φ / 4) : ℂ) := by
    have : Real.sin (φ / 2) = 2 * Real.sin (φ / 4) * Real.cos (φ / 4) := by
      rw [show φ / 2 = 2 * (φ / 4) by ring, Real.sin_two_mul]
    exact_mod_cast this
  have h1 : (Real.cos (φ / 4) : ℂ) ^ 2 + (Real.sin (φ / 4) : ℂ) ^ 2 = 1 := by
    exact_mod_cast Real.cos_sq_add_sin_sq (φ / 4)
  ext i j
  fin_cases i <;> fin_cases j <;> simp only [Matrix.mul_apply, Fin.sum_univ_four] <;>
    simp [CRy, RyT, RZY, IZY, hx, Matrix.one_apply, -Complex.ofReal_cos, -Complex.ofReal_sin] <;>
    first
    | ring1
    | linear_combination -h1
    | linear_combination h1
    | linear_combination hc
    | linear_combination -hc
    | linear_combination hs
    | linear_combination -hs

/-! ### Parity wires -/

theorem cxE_symm_eq {n : ℕ} (c t : Fin n) (h : c ≠ t) : (cxE c t h).symm = cxE c t h := by
  ext s : 1
  rfl

/-- `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the
phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries
the parity inside a CNOT network (corollary of `perm_conj_diagonal`). -/
theorem zz_on_parity_wire {n : ℕ} (c t : Fin n) (h : c ≠ t) (f : Bool → ℂ) :
    perm (cxE c t h) * diagonal (fun s : Q n => f (s t)) * perm (cxE c t h) =
      diagonal (fun s : Q n => f (xor (s t) (s c))) := by
  have := perm_conj_diagonal (cxE c t h) (fun s : Q n => f (s t))
  rw [cxE_symm_eq] at this
  rw [this]
  congr 1
  funext s
  simp [cxE, cxFun]

/-! ### Superpositions and global phase -/

/-- `exact_on_span`: a circuit that equals e^{i phi} U (one common phase) on every reference state equals it on
every superposition of the references. -/
theorem exact_on_span {ι : Type*} (s : Finset ι) (C U : Matrix m m ℂ) (v : ι → m → ℂ) (α : ι → ℂ) (φ : ℝ)
    (h : ∀ r ∈ s, C *ᵥ v r = Complex.exp (φ * Complex.I) • (U *ᵥ v r)) :
    C *ᵥ (∑ r ∈ s, α r • v r) = Complex.exp (φ * Complex.I) • (U *ᵥ (∑ r ∈ s, α r • v r)) := by
  rw [Matrix.mulVec_sum, Matrix.mulVec_sum, Finset.smul_sum]
  refine Finset.sum_congr rfl fun r hr => ?_
  rw [Matrix.mulVec_smul, Matrix.mulVec_smul, h r hr, smul_comm]

/-- `phase_invariance` (energy): a global phase c with conj(c) c = 1 does not change <psi|H|psi>. -/
theorem phase_invariance (H : Matrix m m ℂ) (ψ : m → ℂ) (c : ℂ) (hc : (starRingEnd ℂ) c * c = 1) :
    star (c • ψ) ⬝ᵥ (H *ᵥ (c • ψ)) = star ψ ⬝ᵥ (H *ᵥ ψ) := by
  rw [Matrix.mulVec_smul, star_smul, smul_dotProduct, dotProduct_smul, smul_smul]
  simp only [RCLike.star_def]
  rw [hc, one_smul]

/-- `phase_invariance_fidelity`: a global phase c with conj(c) c = 1 does not change |<chi|psi>|^2. -/
theorem phase_invariance_fidelity (χ ψ : m → ℂ) (c : ℂ) (hc : (starRingEnd ℂ) c * c = 1) :
    Complex.normSq (star χ ⬝ᵥ (c • ψ)) = Complex.normSq (star χ ⬝ᵥ ψ) := by
  rw [dotProduct_smul, smul_eq_mul, Complex.normSq_mul]
  have : Complex.normSq c = 1 := by
    have h2 := congrArg Complex.re hc
    rw [Complex.mul_re, Complex.conj_re, Complex.conj_im] at h2
    rw [Complex.normSq_apply]
    simp at h2
    linarith
  rw [this, one_mul]

/-- The global phases of the evaluator are e^{i phi}: conj(e^{i phi}) e^{i phi} = 1. -/
theorem exp_phase_unit (φ : ℝ) : (starRingEnd ℂ) (Complex.exp (φ * Complex.I)) * Complex.exp (φ * Complex.I) = 1 := by
  rw [← Complex.exp_conj, ← Complex.exp_add]
  simp [Complex.conj_ofReal]

end CompressVqe
