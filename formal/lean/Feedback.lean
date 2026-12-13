import Mathlib.MeasureTheory.Integral.IntervalIntegral.FundThmCalculus
import Mathlib.Tactic.FieldSimp
import Mathlib.Analysis.SpecialFunctions.Trigonometric.Deriv
import Mathlib.Analysis.Calculus.MeanValue
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.LinearCombination
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum

/-!
Sampled feedback in the normalized model of ../../docs/circuit.md §3.
First prove the oscillator lemmas of ../equivalence.md. The Physical
namespace derives their hypotheses from the two plants, constructs
trajectories, and computes the residual due to a common analog input.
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

/-! ## Physical model in normalized clock units

The input and both DAC words are common to two independently evolved
three-state trajectories. Each half is a smooth extension including its two
endpoints. Only the physical states agree across an edge, not their slopes.
-/

namespace Physical

structure Model where
  w : ℝ
  A : ℝ
  B : ℝ
  O : ℝ
  D : ℝ

/-- Coefficients of the drive into v', of -a in y', and of b in y'. -/
structure Gains where
  drive : ℝ
  main : ℝ
  copy : ℝ

def direct (P : Model) : Gains := ⟨P.B, P.O, 0⟩

/-- ΔB = k w², G₂ = w g, G₃ = w j. The ordinary main term is retained. -/
def pair (P : Model) (k g j : ℝ) : Gains :=
  ⟨P.B + k * P.w^2, P.O + P.w*g, P.w*j⟩

@[ext]
structure State where
  x : ℝ
  v : ℝ
  y : ℝ

abbrev half := Icc (0 : ℝ) (1/2)

structure Flow (P : Model) (G : Gains) (r : ℝ → ℝ) (a b : ℝ) where
  st : ℝ → State
  dx : ∀ t ∈ half, HasDerivAt (fun s => (st s).x) (r t - a) t
  dv : ∀ t ∈ half, HasDerivAt (fun s => (st s).v)
    (P.A * (st t).x + G.drive * (r t - a) - P.w^2 * (st t).y) t
  dy : ∀ t ∈ half, HasDerivAt (fun s => (st s).y)
    ((st t).v - G.main * a + G.copy * b) t

structure Input where
  left : ℕ → ℝ → ℝ
  right : ℕ → ℝ → ℝ

/-- p 0 is the prehistory word. The decision at n supplies p (n+1). -/
structure Trace (P : Model) (G : Gains) (r : Input) (p : ℕ → ℝ) where
  first : ∀ n, Flow P G (r.left n) (p n) (p n)
  second : ∀ n, Flow P G (r.right n) (p (n+1)) (p n)
  mid : ∀ n, (second n).st 0 = (first n).st (1/2)
  edge : ∀ n, (first (n+1)).st 0 = (second n).st (1/2)

variable {P : Model} {G : Gains} {r : Input} {p q : ℕ → ℝ} {k g j : ℝ}

def Trace.sample (a : Trace P G r p) (n : ℕ) : State := (a.first n).st 0

structure Probe (P : Model) (k g j : ℝ) (r : Input) (p : ℕ → ℝ) where
  ref : Trace P (direct P) r p
  impl : Trace P (pair P k g j) r p
  common : (impl.sample 0).x = (ref.sample 0).x

def Probe.error (a : Probe P k g j r p) (n : ℕ) : ℝ :=
  (a.impl.sample n).y - ((a.ref.sample n).y - P.D * p n)

def Probe.preload (a : Probe P k g j r p) : Prop :=
  (a.impl.sample 0).y - (a.ref.sample 0).y = -P.D * p 0 ∧
  (a.impl.sample 0).v - (a.ref.sample 0).v = (P.w*g - P.w*j) * p 0

private theorem sameX {f : ℝ → ℝ} {a b : ℝ} {H : Gains}
    (e : Flow P G f a b) (d : Flow P H f a b) (hx : (e.st 0).x = (d.st 0).x)
    (t : ℝ) (ht : t ∈ half) : (e.st t).x = (d.st t).x := by
  have h : ∀ s ∈ half, HasDerivAt (fun u => (e.st u).x - (d.st u).x) 0 s := by
    intro s hs
    simpa using (e.dx s hs).sub (d.dx s hs)
  have eq := constant_of_has_deriv_right_zero (f := fun u => (e.st u).x - (d.st u).x)
    (fun s hs => (h s hs).continuousAt.continuousWithinAt)
    (fun s hs => (h s (mem_Icc_of_Ico hs)).hasDerivWithinAt) t ht
  exact sub_eq_zero.mp (eq.trans (sub_eq_zero.mpr hx))

private theorem end_mem : (1/2 : ℝ) ∈ half := right_mem_Icc.mpr (by norm_num)

private theorem Probe.midX (a : Probe P k g j r p) (n : ℕ)
    (hx : (a.impl.sample n).x = (a.ref.sample n).x) :
    ((a.impl.second n).st 0).x = ((a.ref.second n).st 0).x := by
  rw [a.impl.mid, a.ref.mid]
  exact sameX _ _ hx _ end_mem

theorem Probe.sampleX (a : Probe P k g j r p) (n : ℕ) :
    (a.impl.sample n).x = (a.ref.sample n).x := by
  induction n with
  | zero => exact a.common
  | succ n ih =>
    unfold Trace.sample
    rw [a.impl.edge, a.ref.edge]
    exact sameX _ _ (a.midX n ih) _ end_mem

/-- The transformed equations retain the analog input. -/
structure DrivenArc (w k : ℝ) (r : ℝ → ℝ) where
  z : ℝ → ℝ
  u : ℝ → ℝ
  dz : ∀ t ∈ half, HasDerivAt z (w * u t) t
  du : ∀ t ∈ half, HasDerivAt u (w * (k * r t - z t)) t

structure Driven (w k g j : ℝ) (r : Input) (p : ℕ → ℝ) where
  first : ∀ n, DrivenArc w k (r.left n)
  second : ∀ n, DrivenArc w k (r.right n)
  mz : ∀ n, (second n).z 0 = (first n).z (1/2) + k * (p (n+1) - p n)
  mu : ∀ n, (second n).u 0 = (first n).u (1/2) - g * (p (n+1) - p n)
  ez : ∀ n, (first (n+1)).z 0 = (second n).z (1/2)
  eu : ∀ n, (first (n+1)).u 0 = (second n).u (1/2) + j * (p (n+1) - p n)

/-- Subtract the physical equations, including the changed drive coefficient. -/
def transform {f : ℝ → ℝ} {a b : ℝ} (hw : P.w ≠ 0)
    (e : Flow P (pair P k g j) f a b) (d : Flow P (direct P) f a b)
    (hx : (e.st 0).x = (d.st 0).x) : DrivenArc P.w k f where
  z := fun t => (e.st t).y - (d.st t).y + k*a
  u := fun t => ((e.st t).v - (d.st t).v) / P.w - g*a + j*b
  dz := by
    intro t ht
    convert ((e.dy t ht).sub (d.dy t ht)).add_const (k*a) using 1
    simp only [direct, pair]
    field_simp
    ring
  du := by
    intro t ht
    convert ((((e.dv t ht).sub (d.dv t ht)).div_const P.w).sub_const (g*a)).add_const
      (j*b) using 1
    simp only [direct, pair, sameX e d hx t ht]
    field_simp
    ring

/-- Derive all four jump identities from continuity and the two word histories. -/
def Probe.driven (a : Probe P k g j r p) (hw : P.w ≠ 0) : Driven P.w k g j r p where
  first := fun n => transform hw (a.impl.first n) (a.ref.first n) (a.sampleX n)
  second := fun n => transform hw (a.impl.second n) (a.ref.second n) (a.midX n (a.sampleX n))
  mz := by intro n; simp only [transform, a.impl.mid, a.ref.mid]; ring
  mu := by intro n; simp only [transform, a.impl.mid, a.ref.mid]; ring
  ez := by intro n; simp only [transform, a.impl.edge, a.ref.edge]
  eu := by intro n; simp only [transform, a.impl.edge, a.ref.edge]; ring

theorem Probe.observe (a : Probe P k g j r p) (hw : P.w ≠ 0) (n : ℕ) :
    a.error n = ((a.driven hw).first n).z 0 + (P.D - k) * p n := by
  simp only [Probe.error, Trace.sample, Probe.driven, transform]
  ring

/-! ## Feedback and the DC analog residual -/

def held (l h : ℕ → ℝ) : Input := ⟨fun n _ => l n, fun n _ => h n⟩

def dc (c : ℝ) : Input := held (fun _ => c) (fun _ => c)

/-- Subtract the equilibrium for a constant analog input. -/
def DrivenArc.removeDC {c : ℝ} (a : DrivenArc w k (fun _ => c)) : Arc w where
  z := fun t => a.z t - k*c
  u := a.u
  dz := fun t ht => (a.dz t ht).sub_const (k*c)
  du := by
    intro t ht
    convert a.du t ht using 1
    ring

def Driven.removeDC {c : ℝ} (a : Driven w k g j (dc c) p) : Run w k g j where
  first := fun n => DrivenArc.removeDC (a.first n)
  second := fun n => DrivenArc.removeDC (a.second n)
  change := fun n => p (n+1) - p n
  mz := by intro n; simp only [DrivenArc.removeDC, a.mz]; ring
  mu := a.mu
  ez := by intro n; simp only [DrivenArc.removeDC, a.ez]
  eu := a.eu

def Model.g₂ (P : Model) := P.D * cos (P.w/2) / sin (P.w/2)
def Model.g₃ (P : Model) := P.D / sin (P.w/2)

abbrev Tuned (P : Model) := Probe P P.D P.g₂ P.g₃

private theorem sine_ne (h : 0 < P.w ∧ P.w < π) : sin (P.w/2) ≠ 0 :=
  (sin_pos_of_pos_of_lt_pi (by linarith) (by linarith)).ne'

private theorem tuning (h : 0 < P.w ∧ P.w < π) :
    sin (P.w/2) * P.g₂ = P.D * cos (P.w/2) ∧ sin (P.w/2) * P.g₃ = P.D :=
  ⟨mul_div_cancel₀ _ (sine_ne h), mul_div_cancel₀ _ (sine_ne h)⟩

private theorem initial (a : Tuned P r p) (hw : P.w ≠ 0) (hi : a.preload) :
    ((a.driven hw).first 0).z 0 = 0 ∧ ((a.driven hw).first 0).u 0 = 0 := by
  change (a.impl.sample 0).y - (a.ref.sample 0).y + P.D * p 0 = 0 ∧
    ((a.impl.sample 0).v - (a.ref.sample 0).v) / P.w - P.g₂*p 0 + P.g₃*p 0 = 0
  rw [hi.1, hi.2]
  constructor
  · ring
  · field_simp
    ring

/-- The feedback identity in physical coordinates, for arbitrary real histories. -/
theorem feedback (a : Tuned P (dc 0) p) (h : 0 < P.w ∧ P.w < π)
    (hi : a.preload) (n : ℕ) :
    (a.impl.sample n).y = (a.ref.sample n).y - P.D * p n ∧
    (a.impl.sample n).v - (a.ref.sample n).v = (P.w * P.g₂ - P.w * P.g₃) * p n := by
  have hw := h.1.ne'
  have h0 := initial a hw hi
  have hz := matched (a.driven hw).removeDC (sine_ne h) (tuning h).1 (tuning h).2
    (by simp only [Driven.removeDC, DrivenArc.removeDC, h0.1, mul_zero, sub_zero]) h0.2 n
  change (a.impl.sample n).y - (a.ref.sample n).y + P.D*p n - P.D*0 = 0 ∧
    ((a.impl.sample n).v - (a.ref.sample n).v) / P.w - P.g₂*p n + P.g₃*p n = 0 at hz
  obtain ⟨hy, hv⟩ := hz
  constructor
  · linear_combination hy
  · field_simp at hv
    linear_combination hv

/-- The same forced words can leave a signal-path error even at sample one. -/
theorem step (a : Tuned P (dc 1) p) (h : 0 < P.w ∧ P.w < π) (hi : a.preload) :
    a.error 1 = P.D * (1 - cos P.w) := by
  have hw := h.1.ne'
  let b := (a.driven hw).removeDC
  have h0 := initial a hw hi
  have hz : (b.first 0).z 0 = -P.D := by
    simp [b, Driven.removeDC, DrivenArc.removeDC, h0.1]
  have hu : (b.first 0).u 0 = 0 := h0.2
  have he : a.error 1 = (b.first 1).z 0 + P.D := by
    rw [a.observe hw]
    simp [b, Driven.removeDC, DrivenArc.removeDC]
  rw [he, show 1 = 0+1 from rfl, b.ez, Arc.endpoint, b.mz, b.mu, Arc.endpoint,
    Arc.endpointU, hz, hu]
  have hc : cos P.w = cos (P.w/2) * cos (P.w/2) - sin (P.w/2) * sin (P.w/2) := by
    rw [← Real.cos_add, add_halves]
  rw [hc]
  linear_combination -b.change 0 * (tuning h).1

/-! ## Three physical observations identify the corrections -/

def DrivenArc.difference {f : ℝ → ℝ} (a b : DrivenArc w k f) : Arc w where
  z := fun t => a.z t - b.z t
  u := fun t => a.u t - b.u t
  dz := by
    intro t ht
    convert (a.dz t ht).sub (b.dz t ht) using 1
    ring
  du := by
    intro t ht
    convert (a.du t ht).sub (b.du t ht) using 1
    ring

def Driven.difference (a : Driven w k g j r p) (b : Driven w k g j r q) :
    Run w k g j where
  first := fun n => (a.first n).difference (b.first n)
  second := fun n => (a.second n).difference (b.second n)
  change := fun n => (p (n+1) - q (n+1)) - (p n - q n)
  mz := by intro n; simp only [DrivenArc.difference, a.mz, b.mz]; ring
  mu := by intro n; simp only [DrivenArc.difference, a.mu, b.mu]; ring
  ez := by intro n; simp only [DrivenArc.difference, a.ez, b.ez]
  eu := by intro n; simp only [DrivenArc.difference, a.eu, b.eu]; ring

/-- Compare two physical experiments with identical starts and the same analog
input. Their word difference is a unit step over the first three clocks.
Equal sampled errors suffice. Neither error has to vanish on its own. -/
theorem identifyGains (a : Probe P k g j r p) (b : Probe P k g j r q)
    (h : 0 < P.w ∧ P.w < π)
    (hi : a.impl.sample 0 = b.impl.sample 0) (hr : a.ref.sample 0 = b.ref.sample 0)
    (h0 : p 0 = q 0) (h1 : p 1 - q 1 = 1) (h2 : p 2 - q 2 = 1) (h3 : p 3 - q 3 = 1)
    (e1 : a.error 1 = b.error 1) (e2 : a.error 2 = b.error 2) (e3 : a.error 3 = b.error 3) :
    k = P.D ∧ g = P.g₂ ∧ j = P.g₃ := by
  have hw := h.1.ne'
  let d := (a.driven hw).difference (b.driven hw)
  unfold Trace.sample at hi hr
  have hz : (d.first 0).z 0 = 0 := by
    simp only [d, Driven.difference, DrivenArc.difference, Probe.driven, transform,
      hi, hr, h0, sub_self]
  have hu : (d.first 0).u 0 = 0 := by
    simp only [d, Driven.difference, DrivenArc.difference, Probe.driven, transform,
      hi, hr, h0, sub_self]
  have obs (n : ℕ) (hn : p n - q n = 1) (he : a.error n = b.error n) :
      (d.first n).z 0 + P.D - k = 0 := by
    rw [a.observe hw, b.observe hw] at he
    simp only [d, Driven.difference, DrivenArc.difference]
    linear_combination he - (P.D - k) * hn
  have hc : cos (P.w/2) ≠ 0 := (cos_pos_of_mem_Ioo (by constructor <;> linarith)).ne'
  obtain ⟨hk, hg, hj⟩ := identify d (sine_ne h) hc hz hu
    (by change (p 1 - q 1) - (p 0 - q 0) = 1; rw [h1, h0, sub_self, sub_zero])
    (by change (p 2 - q 2) - (p 1 - q 1) = 0; rw [h2, h1, sub_self])
    (by change (p 3 - q 3) - (p 2 - q 2) = 0; rw [h3, h2, sub_self])
    (obs 1 h1 e1) (obs 2 h2 e2) (obs 3 h3 e3)
  exact ⟨hk, mul_left_cancel₀ (sine_ne h) (hg.trans (tuning h).1.symm),
    mul_left_cancel₀ (sine_ne h) (hj.trans (tuning h).2.symm)⟩

/-! ## Physical existence

For constant r on one half, x is affine. A particular solution for y is
(A x + B (r - a))/w² with the plant's own drive coefficient in place of B.
The remaining homogeneous motion uses the explicit rotation above.
-/

private def solve (hw : P.w ≠ 0) (G : Gains) (c a b : ℝ) (s : State) :
    Flow P G (fun _ => c) a b :=
  let d := c - a
  let m := (P.A * s.x + G.drive * d) / P.w^2
  let l := P.A * d / P.w^2
  let v := G.main * a - G.copy * b + l
  let o := rotate P.w (s.y - m) ((s.v - v) / P.w)
  { st := fun t => ⟨s.x + d*t, v + P.w * o.u t, m + l*t + o.z t⟩
    dx := by
      intro t _
      simpa only [mul_one] using (((hasDerivAt_id' t).const_mul d).const_add s.x)
    dv := by
      intro t ht
      convert (((o.du t ht).const_mul P.w).const_add v) using 1
      dsimp only [m, l, d]
      field_simp
      ring
    dy := by
      intro t ht
      convert ((((hasDerivAt_id' t).const_mul l).const_add m).add (o.dz t ht)) using 1
      dsimp only [v]
      ring }

private theorem solveStart (hw : P.w ≠ 0) (G : Gains) (c a b : ℝ) (s : State) :
    (solve hw G c a b s).st 0 = s := by
  cases s
  simp only [solve, rotate, mul_zero, Real.cos_zero, Real.sin_zero, one_mul, zero_mul,
    add_zero, sub_zero, mul_div_cancel₀ _ hw, add_sub_cancel, add_sub_cancel_left]

private def starts (hw : P.w ≠ 0) (G : Gains) (l h p : ℕ → ℝ) (s : State) : ℕ → State
  | 0 => s
  | n+1 =>
    let x := starts hw G l h p s n
    let y := (solve hw G (l n) (p n) (p n) x).st (1/2)
    (solve hw G (h n) (p (n+1)) (p n) y).st (1/2)

/-- Build a switched physical trajectory by iterating the two flows. -/
private def build (hw : P.w ≠ 0) (G : Gains) (l h p : ℕ → ℝ) (s : State) :
    Trace P G (held l h) p :=
  let f := fun n => solve hw G (l n) (p n) (p n) (starts hw G l h p s n)
  { first := f
    second := fun n => solve hw G (h n) (p (n+1)) (p n) ((f n).st (1/2))
    mid := fun n => solveStart hw G _ _ _ _
    edge := by
      intro n
      dsimp only [f]
      rw [solveStart, starts] }

private theorem buildStart (hw : P.w ≠ 0) (G : Gains) (l h p : ℕ → ℝ) (s : State) :
    (build hw G l h p s).sample 0 = s := by
  simp only [Trace.sample, build, solveStart, starts]

/-- All coefficients, both initial states (with common x), all words and
independently held analog values on every half are admissible. -/
theorem existsProbe (hw : P.w ≠ 0) (k g j : ℝ) (l h p : ℕ → ℝ) (s t : State)
    (hx : t.x = s.x) :
    ∃ a : Probe P k g j (held l h) p, a.ref.sample 0 = s ∧ a.impl.sample 0 = t := by
  let a : Probe P k g j (held l h) p :=
    { ref := build hw (direct P) l h p s
      impl := build hw (pair P k g j) l h p t
      common := by rw [buildStart, buildStart, hx] }
  exact ⟨a, buildStart hw _ _ _ _ _, buildStart hw _ _ _ _ _⟩

theorem existsPreloaded (hw : P.w ≠ 0) (l h p : ℕ → ℝ) (s : State) :
    ∃ a : Tuned P (held l h) p, a.ref.sample 0 = s ∧ a.preload := by
  let t : State := ⟨s.x, s.v + (P.w * P.g₂ - P.w * P.g₃) * p 0, s.y - P.D * p 0⟩
  obtain ⟨a, hr, hi⟩ := existsProbe hw P.D P.g₂ P.g₃ l h p s t rfl
  refine ⟨a, hr, ?_⟩
  unfold Probe.preload
  rw [hr, hi]
  dsimp only [t]
  constructor <;> ring

/-! ## The analog residual as a sum of exact half-clock integrals -/

open MeasureTheory

def Input.integrable (r : Input) : Prop :=
  ∀ n, IntervalIntegrable (r.left n) volume 0 (1/2) ∧
    IntervalIntegrable (r.right n) volume 0 (1/2)

def projection (θ z u : ℝ) := cos θ * z + sin θ * u

def moment (w k θ : ℝ) (f : ℝ → ℝ) :=
  ∫ t in (0 : ℝ)..(1/2), sin (θ - w*t) * (w*k * f t)

/-- Project onto the eventual sample direction. The derivative of this
projection contains only the input term, with the physical sign. -/
private theorem DrivenArc.project {f : ℝ → ℝ} (a : DrivenArc w k f)
    (hf : IntervalIntegrable f volume 0 (1/2)) (θ : ℝ) :
    projection (θ - w/2) (a.z (1/2)) (a.u (1/2)) =
      projection θ (a.z 0) (a.u 0) + moment w k θ f := by
  let F := fun t => projection (θ - w*t) (a.z t) (a.u t)
  let G := fun t => sin (θ - w*t) * (w*k * f t)
  have hg : IntervalIntegrable G volume 0 (1/2) := by
    apply (hf.const_mul (w*k)).continuousOn_mul
    exact (Real.continuous_sin.comp (show Continuous (fun t => θ - w*t) from
      continuous_const.sub (continuous_const.mul continuous_id))).continuousOn
  have hd : ∀ t ∈ uIcc (0 : ℝ) (1/2), HasDerivAt F (G t) t := by
    rw [uIcc_of_le (by norm_num : (0 : ℝ) ≤ 1/2)]
    intro t ht
    have hθ : HasDerivAt (fun x => θ - w*x) (-w) t := by
      simpa using ((hasDerivAt_id' t).const_mul w).const_sub θ
    convert (hθ.cos.mul (a.dz t ht)).add (hθ.sin.mul (a.du t ht)) using 1
    dsimp only [G]
    ring
  have he := intervalIntegral.integral_eq_sub_of_hasDerivAt hd hg
  simp only [F, show w*(1/2) = w/2 by ring, mul_zero, sub_zero] at he
  exact (eq_add_of_sub_eq' he.symm)

/-- The net projection of both DAC jumps vanishes for every angle. -/
private theorem cancel (h : 0 < P.w ∧ P.w < π) (θ : ℝ) :
    cos θ * P.D - sin θ * P.g₂ + sin (θ - P.w/2) * P.g₃ = 0 := by
  apply mul_left_cancel₀ (sine_ne h)
  rw [Real.sin_sub]
  linear_combination -sin θ * (tuning h).1 +
    (sin θ * cos (P.w/2) - cos θ * sin (P.w/2)) * (tuning h).2

private theorem projectClock (a : Driven P.w P.D P.g₂ P.g₃ r p)
    (h : 0 < P.w ∧ P.w < π) (hr : r.integrable) (θ : ℝ) (n : ℕ) :
    projection (θ - P.w) ((a.first (n+1)).z 0) ((a.first (n+1)).u 0) =
      projection θ ((a.first n).z 0) ((a.first n).u 0) +
      (moment P.w P.D θ (r.left n) + moment P.w P.D (θ - P.w/2) (r.right n)) := by
  have l := (a.first n).project (hr n).1 θ
  have u := (a.second n).project (hr n).2 (θ - P.w/2)
  rw [a.mz, a.mu] at u
  rw [a.ez, a.eu, show θ - P.w = θ - P.w/2 - P.w/2 by ring]
  unfold projection at l u ⊢
  linear_combination l + u + (p (n+1) - p n) * cancel h (θ - P.w/2)

def convolution (P : Model) (r : Input) (θ : ℝ) (n : ℕ) :=
  ∑ m ∈ Finset.range n, (moment P.w P.D (θ - P.w*m) (r.left m) +
    moment P.w P.D (θ - P.w*m - P.w/2) (r.right m))

private theorem projectMany (a : Driven P.w P.D P.g₂ P.g₃ r p)
    (h : 0 < P.w ∧ P.w < π) (hr : r.integrable) (θ : ℝ) (n : ℕ) :
    projection (θ - P.w*n) ((a.first n).z 0) ((a.first n).u 0) =
      projection θ ((a.first 0).z 0) ((a.first 0).u 0) + convolution P r θ n := by
  induction n with
  | zero => simp [convolution]
  | succ n ih =>
    rw [show θ - P.w*((n+1 : ℕ) : ℝ) = θ - P.w*n - P.w by push_cast; ring,
      projectClock a h hr, ih]
    simp only [convolution, Finset.sum_range_succ, add_assoc]

/-- The exact analog residual, including arbitrary preload error. The two
integrals per clock are in local time. No quadrature or time grid is used. -/
theorem residual (a : Tuned P r p) (h : 0 < P.w ∧ P.w < π) (hr : r.integrable) (n : ℕ) :
    a.error n = projection (P.w*n) (a.error 0)
      (((a.impl.sample 0).v - (a.ref.sample 0).v) / P.w - P.g₂*p 0 + P.g₃*p 0) +
      convolution P r (P.w*n) n := by
  have hw := h.1.ne'
  have he := projectMany (a.driven hw) h hr (P.w*n) n
  rw [a.observe hw n, a.observe hw 0]
  simp only [sub_self, zero_mul, add_zero]
  rw [sub_self, show ∀ z u : ℝ, projection 0 z u = z by simp [projection]] at he
  exact he

theorem matchedResidual (a : Tuned P r p) (h : 0 < P.w ∧ P.w < π)
    (hr : r.integrable) (hi : a.preload) (n : ℕ) :
    a.error n = convolution P r (P.w*n) n := by
  have hw := h.1.ne'
  have he := projectMany (a.driven hw) h hr (P.w*n) n
  have h0 := initial a hw hi
  rw [a.observe hw n]
  simp only [projection, sub_self, Real.cos_zero, Real.sin_zero, zero_mul, one_mul,
    add_zero, h0.1, h0.2, mul_zero, zero_add] at he ⊢
  exact he

/-- A physical witness against extending feedback equality to analog inputs. -/
theorem stepWitness (h : 0 < P.w ∧ P.w < π) (hd : 0 < P.D) (p : ℕ → ℝ) (s : State) :
    ∃ a : Tuned P (dc 1) p, a.ref.sample 0 = s ∧ a.preload ∧ 0 < a.error 1 := by
  obtain ⟨a, hs, hi⟩ := existsPreloaded h.1.ne' (fun _ => 1) (fun _ => 1) p s
  refine ⟨a, hs, hi, ?_⟩
  rw [step a h hi]
  have hc := Real.cos_lt_cos_of_nonneg_of_le_pi le_rfl h.2.le h.1
  rw [Real.cos_zero] at hc
  exact mul_pos hd (sub_pos.mpr hc)

/-! ## A closed-loop corollary for zero analog input only

A common deterministic quantizer may depend on the decision index. Its
action is unconstrained even outside the nominal flash range. The two
histories are initially separate. The sampled relation makes them agree.
-/

abbrev Quantizer := ℕ → ℝ → ℝ

def refDecides (Q : Quantizer) (d : Trace P (direct P) (dc 0) p) : Prop :=
  ∀ n, p (n+1) = Q n ((d.sample n).y - P.D*p n)

def pairDecides (Q : Quantizer) (e : Trace P (pair P P.D P.g₂ P.g₃) (dc 0) q) : Prop :=
  ∀ n, q (n+1) = Q n (e.sample n).y

def aligned (P : Model) (u : ℝ) (s t : State) : Prop :=
  t.x = s.x ∧ t.y - s.y = -P.D*u ∧ t.v - s.v = (P.w*P.g₂ - P.w*P.g₃)*u

/-- Uniqueness of the endpoint of a physical half-clock, for either plant. -/
private theorem sameEnd {f : ℝ → ℝ} {a b a' b' : ℝ} (hw : P.w ≠ 0)
    (e : Flow P G f a b) (d : Flow P G f a' b')
    (ha : a = a') (hb : b = b') (hi : e.st 0 = d.st 0) :
    e.st (1/2) = d.st (1/2) := by
  subst a' b'
  have hx := sameX e d (congrArg State.x hi)
  let o : Arc P.w :=
    { z := fun t => (e.st t).y - (d.st t).y
      u := fun t => ((e.st t).v - (d.st t).v) / P.w
      dz := by
        intro t ht
        convert (e.dy t ht).sub (d.dy t ht) using 1
        rw [mul_div_cancel₀ _ hw]
        ring
      du := by
        intro t ht
        convert ((e.dv t ht).sub (d.dv t ht)).div_const P.w using 1
        rw [hx t ht]
        field_simp
        ring }
  have hy := o.endpoint
  have hv := o.endpointU
  simp only [o, hi, sub_self, zero_div, mul_zero, add_zero, sub_zero] at hy hv
  have hX := hx (1/2) end_mem
  have hY := sub_eq_zero.mp hy
  have hV := sub_eq_zero.mp ((div_eq_zero_iff.mp hv).resolve_right hw)
  exact State.ext hX hV hY

/-- Matching words at both edges and matching initial states determine
the next sample uniquely. -/
private theorem sameNext (hw : P.w ≠ 0) (a : Trace P G r p) (b : Trace P G r q)
    (n : ℕ) (h0 : p n = q n) (h1 : p (n+1) = q (n+1)) (hi : a.sample n = b.sample n) :
    a.sample (n+1) = b.sample (n+1) := by
  unfold Trace.sample
  rw [a.edge, b.edge]
  apply sameEnd hw _ _ h1 h0
  rw [a.mid, b.mid]
  exact sameEnd hw _ _ h0 h0 hi

/-- No common future word history is assumed. The same deterministic
quantizer, same prehistory and matched initial states imply lockstep. -/
theorem lockstep (h : 0 < P.w ∧ P.w < π) (Q : Quantizer)
    (d : Trace P (direct P) (dc 0) p) (e : Trace P (pair P P.D P.g₂ P.g₃) (dc 0) q)
    (hd : refDecides Q d) (he : pairDecides Q e) (h0 : p 0 = q 0)
    (hi : aligned P (p 0) (d.sample 0) (e.sample 0)) (n : ℕ) :
    p n = q n ∧ (e.sample n).y = (d.sample n).y - P.D*p n := by
  have hw := h.1.ne'
  let b := build hw (pair P P.D P.g₂ P.g₃) (fun _ => 0) (fun _ => 0) p (e.sample 0)
  have hb : b.sample 0 = e.sample 0 := buildStart hw _ _ _ _ _
  let a : Tuned P (dc 0) p := ⟨d, b, by rw [hb]; exact hi.1⟩
  have ha : a.preload := by
    simp only [Probe.preload, a, hb]
    exact hi.2
  have sense (m : ℕ) : (b.sample m).y = (d.sample m).y - P.D*p m :=
    (feedback a h ha m).1
  have agree : p n = q n ∧ b.sample n = e.sample n := by
    induction n with
    | zero => exact ⟨h0, hb⟩
    | succ m ih =>
      have hm : p (m+1) = q (m+1) := by rw [hd, he, ← ih.2, sense]
      exact ⟨hm, sameNext hw b e m ih.1 hm ih.2⟩
  exact ⟨agree.1, by rw [← agree.2, sense]⟩

/-- Iterate the ideal summer with the actual quantizer in the recursion. -/
private def closed (hw : P.w ≠ 0) (Q : Quantizer) (s : State) (u : ℝ) : ℕ → State × ℝ
  | 0 => (s, u)
  | n+1 =>
    let last := closed hw Q s u n
    let next := Q n (last.1.y - P.D * last.2)
    let mid := (solve hw (direct P) 0 last.2 last.2 last.1).st (1/2)
    ((solve hw (direct P) 0 next last.2 mid).st (1/2), next)

private theorem closedStarts (hw : P.w ≠ 0) (Q : Quantizer) (s : State) (u : ℝ) (n : ℕ) :
    starts hw (direct P) (fun _ => 0) (fun _ => 0) (fun m => (closed hw Q s u m).2) s n =
      (closed hw Q s u n).1 := by
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [starts, ih]
    rfl

/-- The zero-input feedback claim has actual closed-loop trajectories
for every quantizer, starting reference state and previous word. -/
theorem existsClosed (h : 0 < P.w ∧ P.w < π) (Q : Quantizer) (s : State) (u : ℝ) :
    ∃ (p : ℕ → ℝ) (a : Tuned P (dc 0) p), p 0 = u ∧ a.ref.sample 0 = s ∧
      a.preload ∧ refDecides Q a.ref ∧ pairDecides Q a.impl := by
  have hw := h.1.ne'
  let p := fun n => (closed hw Q s u n).2
  let d := build hw (direct P) (fun _ => 0) (fun _ => 0) p s
  have hd : refDecides Q d := by
    intro n
    have hs : d.sample n = (closed hw Q s u n).1 := by
      simp only [d, p, Trace.sample, build, solveStart, closedStarts]
    rw [hs]
    rfl
  have hs : d.sample 0 = s := buildStart hw _ _ _ _ _
  obtain ⟨b, hr, hi⟩ := existsPreloaded hw (fun _ => 0) (fun _ => 0) p s
  let a : Tuned P (dc 0) p := ⟨d, b.impl, by rw [hs, ← hr]; exact b.common⟩
  have ha : a.preload := by
    simp only [Probe.preload, a, hs, hr] at hi ⊢
    exact hi
  refine ⟨p, a, rfl, hs, ha, hd, ?_⟩
  intro n
  rw [(feedback a h ha n).1]
  exact hd n

#print axioms lockstep
#print axioms existsClosed
#print axioms feedback
#print axioms identifyGains
#print axioms existsProbe
#print axioms existsPreloaded
#print axioms residual
#print axioms matchedResidual
#print axioms step
#print axioms stepWitness

end Physical
end Feedback
