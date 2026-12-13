# What can be proved about the feedback loop?

[Main study](../README.md) · [Numerical proof record](../results/proofs.json) · [Independent review](review.md) · [Interval review](ct_review.md)

In 2006 Mitteregger and colleagues reported a fabricated converter and measured its performance. The [journal paper](https://doi.org/10.1109/JSSC.2006.884332) describes its loop and delay compensation on pp. 2641–2644. Our first study [reconstructed a plausible loop](../docs/derivation.md) and compared finite waveforms. This follow-up asks which conclusions hold for **all** code sequences, input signals or future decisions within that reconstruction. The guarantees below are additions to the reproduction. We chose the uncertainty ranges for these tests. The paper supplies no measured tolerances for these particular tests.

**Scope of findings.** We found no high-confidence error in the paper. Crossing the chosen quantizer limit is a property of our equations and initial conditions. Removal of the direct path is a deliberate control. The authors included delay compensation, and our reconstruction omits the chip’s overload protection.

## Start with the input

The four-bit flash quantizer chooses a code every 1.5625 ns. The largest code has magnitude 1. With levels spaced by $2/15$, the nearest ideal code is within half a step as long as the sampled flash drive satisfies $|v_n|\le16/15$. We call a violation **overload**. Selecting an outer code is allowed. A single violation need not cause runaway. The state limit of 32 used to end simulations is a separate test.

The original three safety calculations start from idle with zero integrator states and zero previous code. Decision 0 is taken before the first clock of integration. The following questions have different answers because the allowed waveforms differ.

| Input and feedback | What is guaranteed | How to inspect the claim |
|---|---|---|
| Smooth input from zero, direct correction or retuned pair | At peak ≤0.64 and slope magnitude ≤0.026 per clock, the flash stays within range for all time, even with a shared main edge error up to ±2 ps and a shift up to ±0.004 on each comparator threshold at every decision. | [Continuous-time bound](continuous.md) and [SMT induction](smt.md) |
| Arbitrary value held for each clock, direct correction | Every sequence of peak ≤0.254480 is safe. A sequence with peak ≤0.254485 crosses the limit at decision 19. | [Invariant, history constraints and witness](invariant.md) |
| One constant applied from time zero, direct correction | Three disjoint intervals contain all and only safe starts. Every other input crosses by index 3. Removing the correction makes every constant input cross by index 12. | [Partition and infinite tail](bounded.md) |

The last two rows use exact half-clock timing and ideal thresholds. They apply both to the [decimal sampled coefficients](sampled.json) and, via outward interval bounds, to the exact flows of the decimal continuous-time E1 equations. The DC classification and supplied witness choose the upper code at ties. The held-input guarantee and the smooth-input proofs allow either neighbor. A value outside a sufficient bound alone tells us nothing about a particular signal. In particular, a smooth tone can exceed the worst-case held-input bound without overloading.

![Three safe DC intervals and two nearby input values that receive different feedback](../figures/dc-proof.png)

**Interpretation after the [formal review](../reviews/2026-12-14-230ec13-formal.md).** The original DC and held-input certificates cover the direct summer alone. The comparator allowance is 0.03 LSB. The main edge tolerance is a hard bound, with sampling and the delayed edge fixed. The original strip induction and impulse sum use closely related budgets and shared interval kernels. The two solvers recheck the same implications. The reviewers listed below were internal agents with access to the same reconstruction.

## What the Lean kernel checks

[Feedback.lean](lean/Feedback.lean) works over the real numbers. Subtraction of the two ideal models gives a rotating error between switches. The [coordinate calculation](equivalence.md) supplies the differential equations and the two jumps. Lean starts from those equations, including smooth one-sided arc extensions. It derives the half-clock rotation by differentiating a conserved projection. It checks three theorems.

| Theorem | Meaning |
|---|---|
| `matched` | With the tuned gains and matching initial error coordinates, both coordinates are zero at **every** decision for **any** real sequence of forced code changes, with zero external drive in the error equations. |
| `realizable` | For every such sequence there exists a trajectory satisfying the hypotheses. This rules out a proof that succeeds only because the model is inconsistent. |
| `identify` | In a unit-step difference experiment, zero incremental errors at decisions 1, 2 and 3 force all three gain conditions within this model. Sine and cosine of the half-angle must be nonzero. |

This last result strengthens the [continuous-tail argument](../docs/note.md). Three exact observations suffice in the ideal model. Two can miss a wrong gain. At half-angle cosine 4/5 and sine 3/5 the [exact example](test_equivalence.py) gives step errors 0, 0 and 36/25. These statements concern identifiability with ideal observations. They give no error bars for noisy bench calibration.

A separate [integer-polynomial checker](equivalence.py) checks the subtraction and coordinate algebra. The mapping from diagrams to equations, subtraction of two probes with a common drive, and the general forced integral in [the derivation](equivalence.md) remain outside Lean. In particular a unit analog input step with identical forced codes leaves a first-sample difference $D(1-\cos w)$. Agreement on the feedback path does not imply agreement for arbitrary signals. The overload calculations likewise have their own trust boundaries.

## Additional checks after external review

* [Quantizer gain](gain.md) uses rational arithmetic and Routh–Hurwitz to locate both endpoints of the linear stability interval for E1. This is a constant-gain analysis.
* [RC tolerance](../docs/rc.md) extends the nonlinear input guarantee to a common fixed RC product anywhere from 98% to 102% of nominal. This calculation uses exact timing, ideal thresholds and the interval checker. The separate allowances for timing errors and shifted thresholds have **not** been proved jointly with RC variation.

## Reproduce and challenge the results

From the repository root, after installing [the pinned packages](../requirements.txt), run

```sh
make formal
```

This runs the formal regression tests, recomputes the [record](../results/proofs.json) and compares it byte for byte. Both Z3 and cvc5 solve the exported rational linear obligations. The second run enables internal proof and model checks in cvc5. The two solvers share the encoding and continuous-time enclosures. For the underlying queries and detailed results run

```sh
mkdir -p .build
python formal/ctsdm_bound.py
python -m formal.smt --smt2 .build/proof.smt2
python -m formal.replay .build/proof.smt2
python formal/bounded.py --exact
python formal/invariant.py
python formal/equivalence.py
```

The `--exact` endpoints refer to the rational sampled map. The continuous-time endpoint definitions and enclosing accuracy are in [the DC proof](bounded.md). Run `make formal-results` to refresh the numerical record and figure. Bounds in the record are rounded outward. The step inputs are stored as integers in units of $10^{-10}$, and their codes as integers in units of $1/15$.

**Lean is a separate build.** With Git and Lean 4.19.0 including Lake available, run

```sh
make lean-setup
make lean
```

The first command needs network access for the pinned Mathlib revision, its dependencies and compiled caches. After setup the second command is offline. Both targets accept `MATHLIB=/path/to/mathlib4` for an existing checkout at the pinned revision. The [CI job](../.github/workflows/smoke.yml) specifies the Linux archive and checksum. The kernel run treats warnings as errors and prints each theorem's dependencies. We observed only `propext`, `Classical.choice` and `Quot.sound`. No proof placeholders or custom axioms were used.

## Review and open questions

Six fresh GPT-6.3 Astra agents ran at xHigh for the geometric invariant, DC partition, algebraic derivation, SMT induction, [continuous-time audit](ct_review.md) and [independent proof review](review.md). The coordinator wrote the continuous-time enclosure, Lean proofs, second-solver replay, summary and plot. The algebra author also reviewed the Lean transcription. These checks share a model. They offer no independent identification of the actual circuit.

The most useful follow-ups would be to measure or disclose a calibrated reference scale, the implemented gains and internal swing limits. Those would permit interval calculations over realistic coefficients and checks **between** decisions. A separate study could vary sampling time and the late DAC edge independently and include settling and recovery. Moving the interval enclosures and the induction over all code histories into a proof assistant would reduce the trusted numerical code. A claim about ENOB would also need noise and distortion models, the digital filter and calibrated captures.

## Methods in context

The overload argument builds on the impulse norm approach discussed by [Hamoui and Martin, §III-B](https://www.ece.mcgill.ca/~hamoui/FILES/PUBLICATIONS/01259489.pdf). Here we retain the nontrivial signal response. [Al Sammane et al.](https://hvg.ece.concordia.ca/Publications/Conferences/MISWEST%2707.pdf) applied interval methods to a third-order modulator. [Immler](https://saloranta.de/immler/fabian/documents/immler2015reachability.pdf) verified a continuous reachability algorithm in Isabelle/HOL. [Hellwig et al.](https://doi.org/10.1007/978-3-032-10794-7_13) illustrate the recent use of separately checked numerical witnesses for control invariants. These are methodological precedents. The scripts here implement their own problem-specific checks.
