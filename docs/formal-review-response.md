# Phase III · Response to the formal review

[Review of 230ec13](../reviews/2026-12-14-230ec13-formal.md) · [Proof guide](../formal/README.md) · [Certificate index](../results/certificates.json) · [Main study](../README.md)

The original certificates survived replay. The review exposed a gap between their hypotheses and the experiments a reader might expect them to cover. We narrowed the descriptions, kept the original records and tested the missing cases. All findings below concern **our reconstruction**. No new evidence establishes an error in the [2006 paper](https://doi.org/10.1109/JSSC.2006.884332).

## Findings and dispositions

| Finding | What changed | Remaining limit |
|---|---|---|
| 1 · Offset scale | The original 0.004 equals 0.03 LSB. Under our normalization 0.25 LSB equals 1/30. At 4 MHz, −4 dB, zero phase and nominal timing, [all moving threshold vectors](../formal/offsets.md) within that radius pass the original flash test. At 16 MHz we verified two fixed counterexamples below that radius. | The 4 MHz proof does not establish another 1/30 of clearance. The comparator specification on p. 2645 is a design bound. No measured offset distribution is available. |
| 2 · Stimulus coverage | [96 checked single-tone cases](../formal/region.md) cover two models, eight frequencies, three allowances and two start types. At 4.013 MHz the new jump term admits all 128 E1 and pair ramp runs. Four abrupt starts also qualify. [All 640 labels](../results/region_coverage.csv) join the existing simulation grid. | The nominal signals use exact phases. The 124 other abrupt E1 and pair starts have nonzero initial drive. The other 384 grid points use different equations. |
| 3 · DC sensitivity | [Six exact classifications](../formal/dc_ranges.md) cover two plants at three fixed RC settings. We prove there is **no second excursion** at 0.44 in the nominal direct case. The endpoint record preserves inclusion and uncertainty. | The proof does not erase later code or spectral differences. Guard observations at 24,006 starts end at 50,000 clocks or earlier. Intermediate RC ratios need their own proof. |
| 4 · Held and constant inputs | [Separate paired map and duals](../formal/held.md). The paired guarantee ends at 0.251520 and a 0.251521 witness crosses at decision 22. Direct bounds remain 0.254480 and 0.254485. | The exact safe suprema lie in the brackets. Nominal timing, ideal thresholds and idle reset apply. |
| 5 · Moving edges | The [joint proof](../formal/joint.md) carries the preceding word change for a late copy, separates fixed width from independently moving edges and also checks a moving observation after reset. | Motion is bounded in each cycle. RMS alone does not suffice. DAC edges remain tied to the grid when sampling moves. |
| 6 · Shared SMT argument | Z3 and cvc5 recheck one encoding. A [separate directed Decimal derivation](../formal/independent.md) reproduces the smooth cases from the physical equations with a delayed input reference. | Both implementations accept the same generator, idealizations and first-excursion logic. The separate derivation covers the original four smooth cases. |
| 7 · Saturation | [All-time containment](../formal/saturation.md) includes both outer rays, with a required excursion every period at 3.68 MHz and −0.6 dB after startup, for phase 0 and π. [Two more direct phases](../formal/phase_controls.md) have a controlled comparison to certified late guard stops at −0.4 dB. | The returns enclose sets. There is no proof of eventual periodicity or SNDR. At phase indices 2 and 7, containment for the pair remains inconclusive. A guard stop does not establish divergence. |
| 8 · RC resolution | [20 and 320 reciprocal-RC cells](../formal/joint.md#separating-rc-and-slew-refinement), separate time refinements, automatic box search and a fresh timing calculation per cell. The [69-row record](../results/joint.json) has 51 certificates and 18 inconclusive tests. | All stages share one fixed RC error. At peak 0.64 and slope 0.026 the tracking pair closes with moving edges and 0.004 shifts at fixed sampling. Moving the samples too leaves the proof open. |
| 9 · Lean scope | [Physical plants](../formal/physical.md), two DAC histories, both jumps, the driven residual, three-sample converse, zero-input lockstep and existence for held inputs now precede or extend the earlier identities. | General residuals assume admissible trajectories. The model translation, numerical reachability calculations and measured silicon remain outside the Lean kernel. |
| 10 · Reproducibility | [Pinned contract](../formal/contract.py), immutable policies, [negative controls](../formal/test_contract.py), [held search](../formal/held_search.py), [state-box search](../formal/joint.py), independent derivation and separate review. | Hashes detect changed inputs and records. They do not establish proof soundness. Shared assumptions are listed below. |

## What the numbers mean

The flash criterion is $\lvert v\rvert\le16/15$. The smooth and joint calculations impose the additional conservative margin $\lvert v\rvert+\eta<16/15$ for threshold radius $\eta$. The new 4 MHz calculation directly propagates shifted quantizer cells and proves the nominal criterion. The 16 MHz witnesses exceed even the nominal window. In neither case can a single excursion predict a state stop.

For the quarter-step radius at 4 MHz with ±2 ps on the main edge alone, the additive test admits peak 0.51302 for the direct summer and 0.49839 for the pair. With ±2% common RC and all feedback edges moving, the separate joint proof includes an example at 0.48 for both, sampling fixed. The all-time −4 dB result (peak about 0.631) instead uses exact timing and nominal RC. Its tighter result comes from retaining the accumulated DAC charge, last word and polygon geometry. It relies on the input period.

There are four distinct numerical objects.

* The rational [sampled map](../formal/sampled.json) fixes every stored decimal. The paired map has its own input column and sense row. The [held proof](../formal/held.md) allows a per-coordinate update residual of $10^{-10}$ to cover the checked continuous-time transfer within its envelope.
* The [continuous generator](../formal/ctsdm_bound.py) uses five exact decimal rationals and analytical retuning. The direct and paired CT proofs use outward arithmetic. They provide no implicit tolerance on the five coefficients. The independent checker deliberately transcribes its own copy.
* Re-running the floating optimizer can change low bits. The build checks proximity of the sampled map and generator to the fitted baseline within $10^{-11}$ absolute. This comparison does not authorize a coefficient change inside a theorem. Even an intended phase of π can have nonzero floating-point sine.
* The converter uses undisclosed physical gains, references, overload protection and noise sources. None of these calculations identifies those parameters.

## Who checked what

For Phase III, all ten delegated roles used GPT-6.3 Astra with xHigh effort in fresh contexts. Six workers handled the Lean development, DC ranges, held search, joint uncertainty, saturation, and an independent kernel derivation. The coordinator implemented the contract, coverage region, staircase and comparator experiments and integrated the checks. Four separate reviewers examined the new work. These were internal reviews by the same model family. The original [Fable 5.2 critique](../reviews/2026-12-14-230ec13-formal.md) is preserved unchanged.

* **Separate derivation.** The kernel author received equations and decimal constants before seeing our implementation or numerical targets. The first frozen [source](../formal/independent.py) had SHA-256 `4fab3de9dbda6229929d679d152d9bf178831e57bd5d8a7974d5dcd54858ac2f`. After accounting for a shifted reference and reversed integration direction the two implementations agreed on the tested kernel values. The sequence of work is reported here. The Git history alone cannot attest to the isolation.
* **Algebra and independence review.** The reviewer checked the Lean hypotheses, gain signs and change of coordinates. A 100-digit numerical calculation checked the separate derivation at ten phases over 48 lags per plant. Reversing the copy polarity or advancing its switch broke the corresponding Lean argument in local mutations.
* **Discrete and waveform review.** Independent half-clock integration checked all 40 DC endpoint enclosures. Rational impulse columns checked the 36 direct and 27 paired suffix inequalities. The regenerated witnesses and all 640 coverage keys agreed. The [DC tests](../formal/test_dc_ranges.py) and [held tests](../formal/test_held.py) exercise these properties and corrupted inputs.
* **Timing review.** [Switched physical flows](../formal/test_joint_projection.py) test the event order and projected gains. A [separate sweep](../review/joint_sweep.py) checks every reported scenario by numerical quadrature and finite lags. Neither finite calculation proves a bound over an entire RC cell.
* **Saturation review.** The [geometry audit](../review/saturation_geometry.py) checks 217,372 nominal and 28,263 shifted cell branches and pulls the no-excursion constraints back to the starting sets. It shares flow enclosures and startup data. An [80-digit half-clock reconstruction](../review/saturation_replay.py) separately checks the maps, late stops and fixed-offset witnesses. Review also prompted tighter rounding at exact polygon intersections.

## Replay and challenge

Install the [pinned dependencies](../requirements.txt) in a Python 3.12 environment. From the repository root run

~~~sh
make test smoke
make formal
make phase3-check
make audit
make octave
make lean-setup
make lean
make reproduce
make compare
~~~

GNU Octave and the pinned Lean toolchain are separate prerequisites. Use [the build instructions](reproduction.md) for details. The audit is optional for regeneration. The two optimization searches propose candidates. Every accepted certificate must pass the exact or outward checker. Infeasible enclosures and inconclusive cases retain that status. Solver errors abort a run. The [build manifest](../results/manifest.json) records source fingerprints and roles. The [certificate index](../results/certificates.json) binds each record to the model and assumptions.

The most useful follow-ups are joint timing at the quarter-step limit, more ramp phases, per-stage mismatch and independently checked rounding and polygon induction in a proof assistant. None requires assuming an error in the journal.
