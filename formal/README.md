# What can be proved about the feedback loop?

[Main study](../README.md) · [Numerical proof record](../results/proofs.json) · [Independent review](review.md) · [Interval review](ct_review.md)

In 2006 Mitteregger and colleagues reported a fabricated converter and measured its performance. The [journal paper](https://doi.org/10.1109/JSSC.2006.884332) describes its loop and delay compensation on pp. 2641–2644. Our first study [reconstructed a plausible loop](../docs/derivation.md) and compared finite waveforms. This follow-up asks which conclusions hold for **all** code sequences, input signals or future decisions within that reconstruction. The guarantees below are additions to the reproduction. We chose the uncertainty ranges for these tests. The [reported offset target](../data/claims.csv) below 0.25 LSB is a design specification. These calculations have no measured offset distribution.

**Scope of findings.** We found no high-confidence error in the paper. Crossing the chosen quantizer limit is a property of our equations and initial conditions. Removal of the direct path is a deliberate control. The authors included delay compensation, and our reconstruction omits the chip’s overload protection.

## Start with the input

The four-bit flash quantizer chooses a code every 1.5625 ns. The largest code has magnitude 1. With levels spaced by $2/15$, the nearest ideal code is within half a step as long as the sampled flash drive satisfies $|v_n|\le16/15$. We call a violation **overload**. Selecting an outer code is allowed. A single violation need not cause runaway. The state limit of 32 used to end simulations is a separate test.

## Phase IV results

* **After restoration.** In either nominal topology, under the [amplitude, slew and detector restrictions](../docs/phase-iv-detectors.md), 24 clean open decisions imply no later flash excursion or closure. An [independent trigonometric argument](../docs/phase-iv-review-shield.md) gives ten. The 251 protected survivors all qualify. Sustained high drive remains open.
* **While driving.** The [error budget](../docs/phase-iv-proof.md) permits arbitrary per-clock state error of 0.004, sensing error of 0.001 and comparator shifts up to 0.004 with the specified reset and input. A [fifth-state extension](../docs/phase-iv-review-proof.md) includes fixed copy settling. The actual finite-amplifier example violates the original state budget.
* **What could cause the 16 MHz histories?** [Ladder constraints](../docs/phase-iv-device.md#which-static-offsets-could-recreate-an-excursion) bound the segment errors required for two exact word prefixes. These are conditional exclusions. Other prefixes could lead to excursions.

Use [the Phase IV checks](../docs/reproduction.md#phase-iv) for the new computer-assisted arguments. They rely on numerical programs and outward arithmetic. The Lean theorem below covers the ideal feedback identity.

## Phase III results

The [formal review](../reviews/2026-12-14-230ec13-formal.md) asked how far these checks reach into the actual experiments. Our [response](../docs/formal-review-response.md) records the changes and outstanding questions. All-time statements concern mathematical solutions of the indicated equations.

| Question | Evidence and boundary |
|---|---|
| Can states stay bounded through recurring overload? | [The polygon proof](saturation.md) includes saturated outputs, both ties and intersample state limits. For the nominal summer and pair it covers the 3.68 MHz staircase at −0.6 dB and phases 0 and π. [Two more direct cases](phase_controls.md) isolate the level change at the same phases as the late stops. |
| What about a full quarter-step comparator shift? | [The 4 MHz proof](offsets.md) covers all shifts up to 1/30 of DAC peak at −4 dB, zero phase and nominal RC and timing, using the nominal flash window. At 16 MHz two fixed vectors just below that limit cause strict excursions. |
| Which starts qualify? | [The peak and slew region](region.md) adds the staircase jump to the first-excursion argument, with a full [coverage table](../results/region_coverage.csv). Smooth starts and staircase starts use different budgets. |
| Can RC, both DAC edges and sampling move together? | [The joint check](joint.md) recomputes the motion and state bounds on every RC cell. Its 69 combinations include 51 certificates and 18 inconclusive cases. Sampling motion is instantaneous and the DAC schedule stays referenced to the grid. |
| What changes for the pair? | [DC partitions](dc_ranges.md) cover all real constants at each of three fixed RC values per design. The [new search and exact checks](held.md) give a guaranteed peak of 0.251520 and a 0.251521 counterexample for the nominal pair. |
| Which reasoning is independent? | A [second derivation](independent.md) starts from the equations and scalar convolutions, with a delayed reference and directed Decimal arithmetic. It checks the original smooth cases. Separate [geometric](../review/saturation_geometry.py) and [numerical](../review/saturation_replay.py) audits challenge the saturation calculation. |

## Original certificates

The three rows below preserve the scope of the original [Phase II record](../results/proofs.json). For the extended models and inputs use the [Phase III index](../results/certificates.json). The first solver calculation assumes nominal RC, fixed sampling and a fixed delayed edge.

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

[Feedback.lean](lean/Feedback.lean) now begins the physical proof with the two three-state plants, their prior words and exact half-clock drives. It derives the transformed coordinates and both jumps. [Physical proof and assumptions](physical.md) lists the theorem statements, hypotheses and existence results.

| Result over the real numbers | Scope |
|---|---|
| Matched feedback | Arbitrary shared words, matched preload, zero analog drive. At every decision the sampled voltages agree. With identical deterministic sample-to-word rules the two closed loops agree by induction. |
| Existence | The fixed-word physical model has trajectories for arbitrary held inputs on each half. A corresponding zero-input closed-loop trajectory exists. |
| Gain identification | In a unit-step difference experiment three exact incremental errors force the three gain conditions. Both half-angle sine and cosine must be nonzero. Two observations can miss a wrong gain, as in the [algebraic example](test_equivalence.py). |
| Input dependence | The general residual uses physical trajectories with the stated derivative and integrability assumptions. With matched preload and the same forced words a unit input step gives a first error $D(1-\cos w)>0$ for $D>0$ and $0<w<\pi$. |

The [integer-polynomial checker](equivalence.py) separately checks the coordinate algebra. Lean does not validate our choice of model, diagram transcription, numerical interval bounds, floating-point arithmetic or hardware.

## Additional checks after external review

* [Quantizer gain](gain.md) uses rational arithmetic and Routh–Hurwitz to locate both endpoints of the linear stability interval for E1. This is a constant-gain analysis.
* [RC tolerance](../docs/rc.md) extends the nonlinear input guarantee to a common fixed RC product anywhere from 98% to 102% of nominal. This calculation uses exact timing, ideal thresholds and the interval checker. See the [separate joint bounds](joint.md) for combined allowances and the remaining inconclusive cases.

## Reproduce and challenge the results

From the repository root, after installing [the pinned packages](../requirements.txt), run

```sh
make formal
make phase3-check
make audit
```

The first command runs the formal tests and compares the original [record](../results/proofs.json) byte for byte. The second replays the [new records](../results/certificates.json) without rewriting them. The third runs both searches, same-phase controls, independent polygon checks, high-precision replay and dense numerical stress of joint timing. Use `make phase3` to regenerate the seven new numerical records, coverage labels, index and three figures. It also repeats the 24,006 finite DC observations excluded from the proof-only check.

**Solver scope.** Both Z3 and cvc5 solve the exported rational linear obligations. The second run enables internal proof and model checks in cvc5. The two solvers share the encoding and continuous-time enclosures. For the underlying queries and detailed results run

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

The [Phase III authors and reviewers](../docs/formal-review-response.md#who-checked-what) also worked with the same public reconstruction. None independently identified physical gains. The [frozen inputs](contract.py) protect certificate reproducibility. A SHA-256 match does not certify the mathematics.

* Extend the quarter-step result to moving edges and component variation. Moving the main transition changes the first integrator’s accumulated charge, so the integer history alone no longer locates it exactly.
* Tighten the paired bounds at phase indices 2 and 7, then try additional phases. Splitting a polygon by two prior words before taking its convex hull could reduce enclosure growth.
* Check the interval kernels, rounding budgets, polygon containment and induction in a proof assistant. The current Lean theorems cover physical identities and existence, with separate assumptions on the analog drive.
* Measured offset distributions, gains, reference levels and settling limits would help test internal swings. An ENOB claim would also need noise and distortion models, the digital filter and calibrated captures.

## Methods in context

The overload argument builds on the impulse norm approach discussed by [Hamoui and Martin, §III-B](https://www.ece.mcgill.ca/~hamoui/FILES/PUBLICATIONS/01259489.pdf). Here we retain the nontrivial signal response. [Al Sammane et al.](https://hvg.ece.concordia.ca/Publications/Conferences/MISWEST%2707.pdf) applied interval methods to a third-order modulator. [Immler](https://saloranta.de/immler/fabian/documents/immler2015reachability.pdf) verified a continuous reachability algorithm in Isabelle/HOL. [Hellwig et al.](https://doi.org/10.1007/978-3-032-10794-7_13) illustrate the recent use of separately checked numerical witnesses for control invariants. These are methodological precedents. The scripts here implement their own problem-specific checks.
