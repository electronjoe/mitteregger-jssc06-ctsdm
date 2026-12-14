# How a 640 MHz converter handles half a clock of feedback delay

> **Paper under study**<br>
> [**A 20-mW 640-MHz CMOS Continuous-Time ΣΔ ADC With 20-MHz Signal Bandwidth, 80-dB Dynamic Range and 12-bit ENOB**](https://doi.org/10.1109/JSSC.2006.884332)
>
> Gerhard Mitteregger, Christian Ebner, Stephan Mechnig, Thomas Blon, Christophe Holuigue and Ernesto Romani<br>
> *IEEE Journal of Solid-State Circuits*, vol. 41, no. 12, December 2006, pp. 2641–2649 · [DOI 10.1109/JSSC.2006.884332](https://doi.org/10.1109/JSSC.2006.884332)

## Results for Gerhard and the design team

**Gerhard, could the chip’s overload detector tell these two cases apart?** In our reconstruction without protection, just **0.2 dB** separates two striking outcomes. We ramped up a 3.68 MHz tone over 4,096 clocks and held the starting phase fixed for each comparison.

| Input relative to DAC peak | What we proved for the direct summer at two starting phases |
|---|---|
| −0.6 dB | The flash exceeds its range infinitely often, yet all three internal states stay bounded forever. |
| −0.4 dB | The first crossing of our simulation guard occurs after **1,258,781 clocks** in one run and **1,136,503** in the other. |

**What triggered the switches across C₂, and what allowed them to reopen?** The protection circuit on p. 2644 could change both outcomes. Our [same-phase comparison](formal/phase_controls.md) gives us a way to test how.

### Phase IV · What changes when the currents switch?

**First result from SPICE.** We forced a single code through an ideal circuit with the loop open. With 1 fs switching edges the tuned currents nearly cancelled the second-sample error. Delaying the copy by **2 ps** changed the error to **−0.24% of modeled DAC peak**. Increasing the final capacitance by 1% instead gave **+4.21%**. We chose those disturbances to probe sensitivity. The chip’s actual timing and loads remain unknown. [See the plot](spice/sample-two.png) · [Run the pilot and inspect all 144 comparisons](spice/README.md)

**Next experiment.** Test whether one detector setting can leave both bounded runs alone, close the C₂ switches before both late stops **and restore a clean tone**. Then freeze the setting and try the other 62 starting phases. The [Phase IV plan](docs/phase-iv.md) also describes how we’ll test these assumptions with a transistor model. [Execution brief for Astra Max agents](prompts/phase-iv.md)

### Two more experiments to try

* **Which offset patterns could survive trim?** For a −4 dB tone starting at zero phase with nominal RC and timing, our [4 MHz proof](formal/offsets.md) covers every comparator shift up to 0.25 LSB. At 16 MHz we found two fixed patterns within that limit that cause overload. We could repeat the search using only patterns the trim circuit can produce.
* **Could three samples check the feedback gains?** In our ideal model, [three exact observations after a forced code step](formal/physical.md) uniquely identify the three gain corrections. Two can miss a wrong setting. We could add settling and noise to find out how many samples a practical test would need.

These Phase III results apply to our reconstruction. We found no high-confidence error in the paper. [Response to Fable 5.2’s ten findings](docs/formal-review-response.md)

## What we reconstructed

**We recovered how the converter compensates for a half-clock delay.** At 640 MHz, each four-bit decision takes 781.25 ps to reach the analog feedback path. Two copies of the decision arrive half a clock apart. Subtracting them creates a short current pulse whenever the code changes. We derived how to set the current and two other gains so the feedback contribution matches the ideal summer at every decision, even with the resonator connected. The analog signal paths can still differ.

**What we checked.** We examined the equations, all 19 figures and Table I. The authors measured a fabricated chip. We tested a reconstruction with assumed gains, voltage scaling and ideal components. The [independent review](reviews/2026-12-13-a04a3a0.md) confirmed the core derivation and challenged how **we** designed controls and reported precision. The [first response](docs/review-response.md) addresses its 12 findings.

**How we checked it.** We translated the diagrams into equations, built two Python simulators and compared their decisions. A compiled C loop ran the long sweeps. GNU Octave checked the numerical integration. Lean, two constraint solvers and interval arithmetic checked specific mathematical claims. [Tools, substitutions and limits](#how-we-did-it)

[Technical note for the designers](docs/note.md) · [Two-clock diagram](figures/architecture.png) · [Proofs and assumptions](formal/README.md) · [Comparison table](results/comparison.csv)

## Phase III · Can the loop keep working after overload?

**We can prove the states stay bounded despite recurring overload.** For the same 3.68 MHz ramp at −0.6 dB, starting at phase 0 or π, both the direct summer and the DAC pair must cross our flash limit repeatedly. Every internal state stays below 9.62 in magnitude, even between samples. The [all-time proof](formal/saturation.md) assumes an idle reset, nominal timing and RC, and ideal thresholds.

The [two additional phases in the opening comparison](formal/phase_controls.md) show why short simulations can miss a late stop. Our guard ends a run when a sampled state exceeds 32 in magnitude. Crossing it establishes neither runaway nor a physical voltage limit. Signal quality and the chip’s actual protection behavior remain open.

## What does the correction buy?

**A loop without the correction can work if we redesign it.** We held the delay, notch frequency, clock and peak noise gain limit fixed. Then we compared our reconstruction (E1) with a loop retuned without the direct path. We also retuned both designs for the same objective, reducing in-band quantization noise. At 4.013 MHz and −4 dB, we started each loop at 64 evenly spaced phases.

| Model at half-clock delay | Ramped input, mean SNDR ± SD | Abrupt starts stopped by our simulator |
|---|---:|---:|
| Retuned without direct correction | 78.5 ± 0.4 dB | 20 of 64 |
| E1 with direct correction | 88.0 ± 0.5 dB | 0 of 64 |
| E1 realized with two DAC currents | 87.9 ± 0.3 dB | 0 of 64 |
| Retuned with direct correction | 94.6 ± 0.3 dB | 28 of 64 |

All four completed every ramped trial. E1 gained **9.5 dB** in signal-to-noise-and-distortion ratio (SNDR) over the retuned control. Optimizing both sides increased that gap to **16.1 dB**, but the highest-scoring design lost the most abrupt starts. These are local designs with a peak noise transfer function (NTF) gain cap of 4. Their signal responses and startup tolerances can differ. The differences describe this experiment only.

Each trial includes 4,096 startup clocks and 32,768 measured clocks. We stop if an internal state exceeds 32 in magnitude or becomes nonfinite. A brief quantizer overload can occur in a completed run. The chip’s actual protection thresholds are unknown. [Design constraints and results](docs/retune.md) · [Phase-by-phase data](results/retune_phases.csv)

![Noise shaping, SNDR and the phases where each design survives an abrupt start](figures/retune.png)

## What else changed after review?

* **Starting phase matters.** At 4 MHz the direct, paired, area-only and zero-delay designs have median SNDRs within 0.3 dB. Their order changes with starting phase. Near 16 MHz, moving the tone by just 13 kHz greatly reduces the scatter. [Phase and frequency tests](docs/ensemble.md)
* **Some failures arrive late.** At 3.68 MHz and −0.4 dB, 40 of 64 abrupt starts reached our state limit by 36,864 clocks. By 2,097,152 clocks all 64 had stopped. A gradual start changed those counts to 8 and 63. Our earlier single-start sweep cannot establish a chip overload point or dynamic range. [Cumulative stops](figures/ensemble_overload.png)
* **Clock spectrum matters.** Integrating 17 coarse readings from the review gives 337 fs RMS, or 284–401 fs under an assumed ±1.5 dB level shift. This makes the reported 400 fs plausible under the chosen limits. At equal RMS the shaped timing errors cost about 1 dB less SNDR than white errors in our feedback-edge tests. [Clock study](docs/clock.md)
* **Tuning matters.** With all RC products 40% high, the tracking DAC pair lost about 12 dB on ramped starts. At 40% low, every run stopped. A separate interval calculation covers the entire ±2% range under stricter assumptions below. [RC sweep and proof](docs/rc.md)

**Notation observations.** On p. 2642 the inline coefficient appears to lack a prime. Polynomial division and Fig. 4 identify the half-grid coefficient. In Fig. 4 a half-width pulse also needs a factor of two in its effective slope under our normalization. The current scaling is unspecified. Neither observation establishes an engineering error. [Accounting, blocker and phase-noise questions](docs/review-response.md#what-remains-unresolved)

**Reading the evidence.** The [51 rows](results/comparison.csv) include 27 illustrations against an assumed model, seven checks of a design that Fig. 2 helped select, four new model-only results and one counterfactual. Several rows address the same claim. The [inventory](data/claims.csv) records what each source permits us to conclude.

## What formal verification adds to our reconstruction

A four-bit flash quantizer picks one of 16 codes every clock. With DAC endpoints at ±1, adjacent codes differ by 2/15. We call a flash input above **16/15 in magnitude** an excursion or overload. Picking an outer code is allowed. Crossing the flash limit, crossing our state guard and triggering a chip protection circuit are different events.

### Comparator offsets at the same input level

Our first proof allowed threshold shifts of 0.004 of DAC peak, or **0.03 LSB**. The [post-trim design bound](data/claims.csv) in §III.A.3 is below **0.25 LSB**, equivalent to 1/30 of peak under our assumed scale. There is no measured offset distribution here. Phase III tests the larger allowance directly.

* **4 MHz, −4 dB.** Both models stay inside the nominal flash window forever. Each of the 15 thresholds can move independently by up to 0.25 LSB at every decision. This includes any fixed vector within the limit.
* **16 MHz, −4 dB.** Two specific fixed offset patterns, each just inside the design bound, cause a first excursion at decision 89 for the summer and 31 for the pair. They show possibility, with no estimate of how common either pattern would be.

Both start at zero phase from idle, with exact timing and nominal RC. The 4 MHz result bounds the flash drive itself. Requiring another 0.25 LSB of clearance remains open. [Offsets, search and proof](formal/offsets.md) · [Replayable examples](results/offsets.json)

![Guaranteed flash bounds for every comparator history at 4 MHz and fixed-offset counterexamples at 16 MHz](figures/offsets.png)

### Which experiments have a guarantee?

All rows start with zero states and idle feedback. Signal levels use modeled DAC peak. A hard ±2 ps edge limit is an assumed bound on every clock. The paper’s 400 fs RMS figure cannot establish such a bound.

| Experiment | All-time result and limits |
|---|---|
| [4.013 MHz at −4 dB](formal/region.md) | For E1 and its nominal pair, **all 64 staircase phases** and **2 of 64 abrupt phases** per design stay in range. The other 62 abrupt starts have nonzero initial input. The redesigned filters and deletion have different equations. Only the main edge moves by ±2 ps. Thresholds may move by 0.03 LSB. [All 640 conditions](results/region_coverage.csv) |
| [Smooth inputs with joint uncertainty](formal/joint.md) | From zero input, peak ≤0.64 and slew ≤0.026 per clock, both models pass with any fixed common RC error within ±2%, every applicable feedback edge independently within ±2 ps, and 0.03 LSB shifts at fixed sampling. With ideal thresholds, samples after reset can also move by ±2 ps. Combining both allowances at this peak remains open. |
| [Arbitrary value held for each clock](formal/held.md) | At ideal timing and thresholds every sequence through peak **0.254480** for the direct summer or **0.251520** for the pair stays in range. Specific sequences at **0.254485** and **0.251521** cross at decisions 19 and 22. |
| [Feedback equivalence in Lean](formal/physical.md) | At exact timing Lean derives the two switches from the physical equations. With matched preload and zero input the sampled voltages agree for every forced history and for identical deterministic quantizers. A unit analog step with identical forced words leaves a nonzero first-sample residual. |
| [Linear gain](formal/gain.md) | The frozen linear model requires a constant quantizer gain between approximately 0.44635 and 1.33333. This alone cannot predict nonlinear overload. |

### Why a single excursion can be misleading

With the direct summer a constant 0.44 crosses the limit at decision 2, returns at decision 3 and **never crosses again**. At 0.45 the next larger code changes the feedback and avoids the excursion altogether. These results assume upper ties and ideal timing and thresholds. The central safe DC interval changes when we change the feedback path or the common RC product.

| Fixed RC error | Direct summer | Tracking pair |
|---|---:|---:|
| −2% | −0.5051 to 0.4225 | −0.5025 to 0.4190 |
| Nominal | −0.5252 to 0.4378 | −0.5197 to 0.4332 |
| +2% | −0.5458 to 0.4534 | −0.5372 to 0.4477 |

These are rounded endpoints of the interval containing zero. Use the [complete disjoint intervals](formal/dc_ranges.md) and [endpoint enclosures](results/dc_ranges.json) for decisions near a boundary. The three RC settings are separate tests. With the direct correction deleted and all other gains frozen, every constant crosses by decision 12. The redesigned control above uses different gains. [Fixed deletion proof](formal/bounded.md)

[Proof guide](formal/README.md) · [Checked records](results/certificates.json) · [Independent derivation](formal/independent.md) · [Open questions](formal/README.md#review-and-open-questions)

## How we did it

Six GPT-6.3 Astra agents ran at xHigh reasoning effort for the reconstruction. They checked the nine journal pages, built two models separately, tested the spectrum analyzer on known signals, checked the circuit math and [reviewed the results](docs/review.md). Each modeler recorded a baseline before seeing the other’s work. These are [reported working arrangements](docs/review.md). The initial commit preserves the files together and cannot establish their order.

| Step | What the 2006 paper describes | What we used | What would improve fidelity |
|---|---|---|---|
| Recover the loop | MATLAB Control System Toolbox (`d2d`, `d2c`) | SciPy propagated between switching events. SymPy checked the algebra. A separate Python solver used a sparse Fig. 2 fit and Runge–Kutta integration. GNU Octave checked that fit with an adaptive solver. | The original MATLAB scripts and exact filter coefficients |
| Test the feedback | A 130 nm CMOS chip with three digital-to-analog converters (DACs) in the feedback loop | Python checked all 256 four-bit transitions. C ran [987 delay trials](results/delay.csv). The [ngspice pilot](spice/README.md) tested an ideal switched-current circuit against matrix integration and a 70-digit convolution. | Transistor-level SPICE simulation with the original circuit, device models and calibration settings |
| Compare spectra | Measured 4 and 16 MHz tones, Kaiser window | NumPy and SciPy analyzed 32,768 and 2,097,152 simulated output samples at an inferred 40 MS/s. We tried two substitute digital filters. | Raw bench recordings, the actual digital filter and calibrated input levels |

Six more GPT-6.3 Astra agents at xHigh worked on Phase II. They split up the algebra, reachability, constant-input analysis, solver checks and two independent reviews. The coordinator integrated the proofs, including Lean and a second solver. [The guide](formal/README.md) distinguishes the kernel-checked theorems from arguments that rely on the interval code.

**What the cross-check tells us.** E1 matches the standard [Delta Sigma Toolbox recipe](docs/derivation.md#which-toolbox-design-is-this) `synthesizeNTF(3,16,1,4)`. We have no record of the authors’ exact script. The solvers share a circuit interpretation, state equations and quantizer conventions. The two models inferred slightly different correction gains (0.9615 and 0.9429). In a separate half-amplitude test they first disagreed on the 12th decision. With identical coefficients, both solvers agreed on [all 36,864 decisions](results/distributions.csv). That checks the implementation. The chip’s exact gains remain unknown.

**Where the model falls short.** We assumed how input voltage maps to codes and omitted device noise and distortion. At 4 MHz and −4 dB relative to DAC peak the median signal-to-noise ratio across 32 starts was **88.5 dB** with our 20 MHz filter. The authors measured **76 dB** at their full scale. The two input levels and filters have yet to be matched. [Measurement analysis](docs/performance.md) explains the differences in operating conditions and filtering. [GNU Octave](docs/octave.md) matched Python on all 256 decisions in the sparse-fit sine test. MATLAB and transistor-level SPICE remain untested.

**Phase III checks.** Six additional GPT-6.3 Astra workers and four fresh reviewers ran at xHigh. One worker derived a separate bound from the equations before seeing our checker or its targets. Z3 and cvc5 recheck the same encoded obligations. The [independent calculation](formal/independent.md) uses different kernels and arithmetic. The [review response](docs/formal-review-response.md) lists what each check shares with the others.

**Where to go next.** The actual gains, reference levels, settling limits and a measured offset distribution would connect more of these questions to silicon. [Further work](formal/README.md#review-and-open-questions) includes wider timing coverage, more phases and a machine-checked reachability proof.

## What changes when the feedback arrives late

The original switch-off experiment holds all other gains fixed. Deleting the direct term raises the largest linearized pole magnitude from 0.449 to 1.509. In one 4 MHz, −4 dB zero-phase trial the original completes 36,864 clocks and the deletion reaches our guard at clock 29. That diagnoses the sensitivity of this filter. The redesigned control above answers the architectural question.

Each square below represents one start. Across [32 phases and three frequencies](results/ensemble_delay.csv), all trials finished on the sampled grid from 0.300 to 0.575 clocks for E1 and 0.400 to 0.550 for the DAC pair. Some completed runs lie outside the [linear stability interval](docs/retune.md#conditional-linear-stability). A cross marks a state-limit stop.

![At half a clock the corrected model completes the observation. The fixed second edge narrows the tested delay range.](figures/delay.png)

[Download the offline explorer](figures/explore.html) and open it locally. Select a cell to compare the ideal direct term, a retuned DAC pair, area-only matching and removal. Every cell is a recorded run. GitHub displays the source of the HTML file.

## Rebuild

Use Linux, Python 3.12, a C11 compiler and GNU Make. From the repository root run

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make reproduce
make compare
```

`make compare` checks rebuilt numbers against the committed reference using [declared tolerances](docs/regression.md). Run `make test smoke` for a shorter check on a checkout with the reference data. With GNU Octave installed, `make octave` checks the companion. Run `make formal` before rebuilding to compare the Phase II proofs with the archived record and test the linear gain calculation. Run `make phase3-check` to replay the new certificates and `make audit` for the slower searches and independent checks. For the separate Lean proofs, install Lean 4.19.0 and run `make lean-setup` once, then `make lean`. [Setup and proof dependencies](formal/README.md#reproduce-and-challenge-the-results)

The public build runs offline once dependencies are installed. It does not need the paper, licensed software or any account. The full build simulates more than 33 million clock cycles for the 16 MHz tone alone. For a quick check, `make test` runs known-answer fixtures, both loop models, circuit tests, compiled-kernel checks and the independent convolution review. See [commands, seeds and source fingerprint](docs/reproduction.md) and the [manifest](results/manifest.json).

The optional [SPICE pilot](spice/README.md) is separate from the main rebuild. Run `python spice/check_archive.py` to check every recorded row with the pinned Python packages. With ngspice on your path, run `python spice/verify_probe.py` for fresh transients.

## Read the evidence

| Question | Starting point | Runnable evidence |
|---|---|---|
| Which coefficient belongs at the summer? | [Half-grid derivation](docs/derivation.md) | [Matrix-log and pulse tests](tests/test_exact.py) |
| Can an independent solver recover it? | [RK4 fit](docs/independent.md) | [Aligned trajectories](results/alignment.csv) · [first splits](results/splits.json) |
| Does the two-DAC realization work? | [Charge and resonator proof](docs/circuit.md) | [Waveforms](figures/circuit.png) · [forced histories](results/returns.csv) |
| What happens with finite switching edges? | [SPICE pilot](spice/README.md) · [Phase IV plan](docs/phase-iv.md) | [Circuit](spice/Feedback-Probe.cir) · [signed sample errors](spice/results.csv) |
| How much delay can the model tolerate? | [Controls and limits](docs/methods.md) | [987 runs](results/delay.csv) · [design family](results/family.csv) |
| What survives the measurement conventions? | [Analyzer](docs/metrology.md) · [experiment results](docs/performance.md) | [Full records](results/records.csv) · [clock sensitivity](figures/jitter.png) |
| Which details are missing? | [Source investigation](docs/sources.md) · [claim inventory](data/claims.csv) | [Paper parameters](data/parameters.csv) · [model choices](results/model_parameters.csv) |

The [assignment](prompts/reproduce.md) and [versioned comparison protocol](docs/protocol.md) specify the scope. The [source check](docs/sources.md) is optional for readers with their own copy.
