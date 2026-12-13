import Mathlib.Analysis.SpecialFunctions.Trigonometric.Deriv
import Mathlib.Analysis.Calculus.MeanValue
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.LinearCombination
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum

/-!
Ideal feedback error, in the coordinates of ../equivalence.md.
One clock consists of two smooth arcs and two instantaneous changes of
coordinates. The theorem is conditional on those differential equations.
-/

open Set Real
noncomputable section
namespace Feedback

/-- The smooth extension of one half-clock between DAC changes. -/
structure Arc (w : ℝ) where
  z : ℝ → ℝ
  u : ℝ → ℝ
  dz : ∀ t ∈ Icc (0 : ℝ) (1/2), HasDerivAt z (w * u t) t
  du : ∀ t ∈ Icc (0 : ℝ) (1/2), HasDerivAt u (-(w * z t)) t

variable {w : ℝ}

/-- Propagate the first coordinate by conserving the projection onto the
    final observation direction. No assumption about numerical integration. -/
theorem Arc.endpoint (a : Arc w) :
    a.z (1/2) = cos (w/2) * a.z 0 + sin (w/2) * a.u 0 := by
  let θ : ℝ → ℝ := fun t => w/2 - w*t
  let f : ℝ → ℝ := fun t => cos (θ t) * a.z t + sin (θ t) * a.u t
  have hf : ∀ t ∈ Icc (0 : ℝ) (1/2), HasDerivAt f 0 t := by
    intro t ht
    have hθ : HasDerivAt θ (-w) t := by
      simpa [θ] using ((hasDerivAt_id' t).const_mul w).const_sub (w/2)
    have h := (hθ.cos.mul (a.dz t ht)).add (hθ.sin.mul (a.du t ht))
    convert h using 1
    ring
  have eq := constant_of_has_deriv_right_zero (f := f)
    (fun t ht => (hf t ht).continuousAt.continuousWithinAt)
    (fun t ht => (hf t (mem_Icc_of_Ico ht)).hasDerivWithinAt)
    (1/2) (right_mem_Icc.mpr (by norm_num : (0:ℝ) ≤ 1/2))
  simpa only [f, θ, show w/2 - w*(1/2) = 0 by ring, mul_zero, sub_zero,
    Real.cos_zero, Real.sin_zero, one_mul, zero_mul, add_zero] using eq

theorem Arc.endpointU (a : Arc w) :
    a.u (1/2) = cos (w/2) * a.u 0 - sin (w/2) * a.z 0 := by
  let b : Arc w := {
    z := a.u, u := fun t => -a.z t
    dz := by intro t ht; simpa using a.du t ht
    du := by intro t ht; exact (a.dz t ht).neg }
  simpa [b, sub_eq_add_neg] using b.endpoint

/-- In transformed coordinates a main edge adds (k,-g) times the code
    change. The late edge adds (0,j) times the same change. -/
structure Run (w k g j : ℝ) where
  first : ℕ → Arc w
  second : ℕ → Arc w
  change : ℕ → ℝ
  mz : ∀ n, (second n).z 0 = (first n).z (1/2) + k * change n
  mu : ∀ n, (second n).u 0 = (first n).u (1/2) - g * change n
  ez : ∀ n, (first (n+1)).z 0 = (second n).z (1/2)
  eu : ∀ n, (first (n+1)).u 0 = (second n).u (1/2) + j * change n

/-- Every real sequence of code changes is allowed. For k = D the output
    error at each decision is exactly the first coordinate. -/
theorem matched {D g j : ℝ} (a : Run w D g j)
    (hs : sin (w/2) ≠ 0)
    (hg : sin (w/2)*g = D*cos (w/2)) (hj : sin (w/2)*j = D)
    (hz : (a.first 0).z 0 = 0) (hu : (a.first 0).u 0 = 0) (n : ℕ) :
    (a.first n).z 0 = 0 ∧ (a.first n).u 0 = 0 := by
  induction n with
  | zero => exact ⟨hz, hu⟩
  | succ n ih =>
    rw [a.ez, a.eu, Arc.endpoint, Arc.endpointU, a.mz, a.mu,
        Arc.endpoint, Arc.endpointU, ih.1, ih.2]
    constructor
    · linear_combination -a.change n * hg
    · apply mul_left_cancel₀ hs
      linear_combination a.change n * hj - cos (w/2) * a.change n * hg -
        D * a.change n * Real.sin_sq_add_cos_sq (w/2)

/-- Unit change followed by two clocks of rotation without further changes.
    x and y are the immediate transformed coordinates after the unit step. -/
def three (c s D k g j : ℝ) : Prop :=
  let x := k*c - g*s
  let y := j - k*s - g*c
  let C := c*c - s*s
  let S := 2*s*c
  let x' := C*x + S*y
  let y' := C*y - S*x
  x + D - k = 0 ∧ x' + D - k = 0 ∧ C*x' + S*y' + D - k = 0

/-- Necessity for a common input and initial condition subtracted between
    probes. This theorem starts from the three algebraic observations. -/
theorem unique {c s D k g j : ℝ} (circle : s^2 + c^2 = 1)
    (hs : s ≠ 0) (hc : c ≠ 0) (obs : three c s D k g j) :
    k = D ∧ s*g = D*c ∧ s*j = D := by
  obtain ⟨first, second, third⟩ := obs
  have h : 4*s^2 * (D-k) = 0 := by
    linear_combination third - 2*(c*c-s*s)*second + first -
      (2*(k-D) - (s^2+c^2+1)*(k*c-g*s)) * circle
  have hk := sub_eq_zero.mp ((mul_eq_zero.mp h).resolve_left (by positivity))
  subst k
  have gx : s*g = D*c := by linear_combination -first
  have gy : 2*s*c*(j-D*s-g*c) = 0 := by
    linear_combination second - (c*c-s*s)*first
  have jy := (mul_eq_zero.mp gy).resolve_left (by positivity)
  refine ⟨rfl, gx, ?_⟩
  linear_combination s * jy + c * gx + D * circle

/-- The converse from the arcs themselves, for differences between two
    matched-preload runs with a unit step in the forced word difference. -/
theorem identify {D k g j : ℝ} (a : Run w k g j)
    (hs : sin (w/2) ≠ 0) (hc : cos (w/2) ≠ 0)
    (hz : (a.first 0).z 0 = 0) (hu : (a.first 0).u 0 = 0)
    (h0 : a.change 0 = 1) (h1 : a.change 1 = 0) (h2 : a.change 2 = 0)
    (r1 : (a.first 1).z 0 + D - k = 0)
    (r2 : (a.first 2).z 0 + D - k = 0)
    (r3 : (a.first 3).z 0 + D - k = 0) :
    k = D ∧ sin (w/2)*g = D*cos (w/2) ∧ sin (w/2)*j = D := by
  apply unique (Real.sin_sq_add_cos_sq (w/2)) hs hc
  have step (n : ℕ) := And.intro (a.ez n) (a.eu n)
  rw [(step 2).1, Arc.endpoint, a.mz, a.mu, Arc.endpoint, Arc.endpointU, h2] at r3
  rw [(step 1).1, Arc.endpoint, a.mz, a.mu, Arc.endpoint, Arc.endpointU, h1] at r2 r3
  rw [(step 1).2, Arc.endpointU, a.mz, a.mu, Arc.endpoint, Arc.endpointU, h1] at r3
  have firstZ : (a.first 1).z 0 = k*cos (w/2)-g*sin (w/2) := by
    rw [(step 0).1, Arc.endpoint, a.mz, a.mu, Arc.endpoint, Arc.endpointU, hz, hu, h0]
    ring
  have firstU : (a.first 1).u 0 = j-k*sin (w/2)-g*cos (w/2) := by
    rw [(step 0).2, Arc.endpointU, a.mz, a.mu, Arc.endpoint, Arc.endpointU, hz, hu, h0]
    ring
  rw [firstZ] at r1
  rw [firstZ, firstU] at r2 r3
  exact ⟨r1, by linear_combination r2, by linear_combination r3⟩

/-- An explicit half-arc for any initial point. -/
def rotate (w x y : ℝ) : Arc w where
  z := fun t => cos (w*t)*x + sin (w*t)*y
  u := fun t => cos (w*t)*y - sin (w*t)*x
  dz := by
    intro t _
    have h := (hasDerivAt_id' t).const_mul w
    convert (h.cos.mul_const x).add (h.sin.mul_const y) using 1
    ring
  du := by
    intro t _
    have h := (hasDerivAt_id' t).const_mul w
    convert (h.cos.mul_const y).sub (h.sin.mul_const x) using 1
    ring

/-- The tuned hypotheses have a solution for every prescribed sequence. -/
theorem realizable {D g j : ℝ} (d : ℕ → ℝ) (hs : sin (w/2) ≠ 0)
    (hg : sin (w/2)*g = D*cos (w/2)) (hj : sin (w/2)*j = D) :
    ∃ a : Run w D g j, a.change = d ∧ (a.first 0).z 0 = 0 ∧ (a.first 0).u 0 = 0 := by
  let a : Run w D g j := {
    first := fun _ => rotate w 0 0
    second := fun n => rotate w (D*d n) (-(g*d n))
    change := d
    mz := by intro n; simp [rotate]
    mu := by intro n; simp [rotate]
    ez := by
      intro n
      rw [Arc.endpoint]
      simp only [rotate, mul_zero, Real.cos_zero, Real.sin_zero, one_mul, zero_mul,
        add_zero, sub_zero]
      linear_combination d n * hg
    eu := by
      intro n
      rw [Arc.endpointU]
      simp only [rotate, mul_zero, Real.cos_zero, Real.sin_zero, one_mul, zero_mul,
        add_zero, sub_zero]
      apply mul_left_cancel₀ hs
      linear_combination -d n * hj + cos (w/2) * d n * hg +
        D * d n * Real.sin_sq_add_cos_sq (w/2) }
  exact ⟨a, rfl, by simp [a, rotate], by simp [a, rotate]⟩

#print axioms matched
#print axioms identify
#print axioms realizable
end Feedback
