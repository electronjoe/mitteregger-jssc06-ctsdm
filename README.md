# How a 640 MHz converter handles half a clock of feedback delay

> **Paper under study**<br>
> [**A 20-mW 640-MHz CMOS Continuous-Time ΣΔ ADC With 20-MHz Signal Bandwidth, 80-dB Dynamic Range and 12-bit ENOB**](https://doi.org/10.1109/JSSC.2006.884332)
>
> Gerhard Mitteregger, Christian Ebner, Stephan Mechnig, Thomas Blon, Christophe Holuigue and Ernesto Romani<br>
> *IEEE Journal of Solid-State Circuits*, vol. 41, no. 12, December 2006, pp. 2641–2649 · [DOI 10.1109/JSSC.2006.884332](https://doi.org/10.1109/JSSC.2006.884332)

**We recovered how the converter compensates for a half-clock delay.** At 640 MHz, each four-bit decision takes 781.25 ps to reach the analog feedback path. Two copies of the decision arrive half a clock apart. Subtracting them creates a short current pulse whenever the code changes. We derived how to set the current and two other gains so the correction is exact at every decision, even with the resonator connected.

**No high-confidence errors found in the claims we could check.** We examined the equations, all 19 figures and Table I. The authors measured a fabricated chip. We tested a reconstruction with assumed gains, voltage scaling and ideal components. The [independent review](reviews/2026-12-13-a04a3a0.md) confirmed the core derivation and challenged how **we** designed controls and reported precision. This revision [answers all 12 findings](docs/review-response.md).

**How we checked it.** We translated the diagrams into equations, built two Python simulators and compared their decisions. A compiled C loop ran the long sweeps. GNU Octave checked the numerical integration. Lean, two constraint solvers and interval arithmetic checked specific mathematical claims. [Tools, substitutions and limits](#how-we-did-it)

[Technical note for the designers](docs/note.md) · [Two-clock diagram](figures/architecture.png) · [Proofs and assumptions](formal/README.md) · [Comparison table](results/comparison.csv)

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

A simulation follows one waveform for a finite time. Some of our proofs cover **every future decision**. All start from zero states and an idle DAC. We call a flash input above 16/15 of DAC peak in magnitude an excursion or overload. Choosing an outer code is allowed. A flash excursion, a simulation stop at a state limit of 32 and the chip’s protection circuit are three different events.

| Question about our reconstruction | What we checked |
|---|---|
| [Smooth signals](formal/continuous.md) | The direct summer and the nominal DAC pair stay in range from zero input at peak ≤0.64 and slope ≤0.026 per clock. Only the main edge moves, by at most ±2 ps every clock. Sampling and the late edge are fixed. A 400 fs RMS clock figure cannot guarantee that hard limit. |
| [Threshold errors](formal/smt.md) | Under those assumptions, each comparator can move independently by ±0.004 of DAC peak, **0.03 LSB**. The post-trim design target in §III.A.3 is below 0.25 LSB, equivalent to 1/30 of peak at our assumed scale. The paper gives no measured distribution here. Z3 and cvc5 check the same encoding, which shares its kernels with the smooth-input proof. |
| [RC tolerance](docs/rc.md) | The same smooth inputs stay in range for any fixed common RC error within ±2% with exact timing and ideal thresholds. |
| [Abrupt changes](formal/invariant.md) | Direct summer only, ideal timing and thresholds. Every sequence held one clock per value is safe through peak **0.254480**. One sequence of peak ≤**0.254485** exceeds the limit at decision 19. |
| [Constant input from reset](formal/bounded.md) | The direct summer has three separate safe intervals at ideal timing and thresholds, with upper ties. Deleting the correction with the gains frozen makes every constant cross by decision 12. The redesigned control is a different experiment. |
| [Linear stability](formal/gain.md) | The frozen linear model requires a constant quantizer gain between approximately 0.44635 and 1.33333. |
| [Feedback identity](formal/equivalence.md) | [Lean](formal/lean/Feedback.lean) starts with transformed error coordinates and forced code changes at exact timing. With zero external drive the sampled error vanishes. Three exact incremental observations identify the gains. Two can miss a wrong gain. |

**Which experiments qualify?** At 4.013 MHz and −4 dB only the two zero-crossing phases of the 64 abrupt starts of E1 and its nominal pair meet the smooth theorem’s reset condition. Its continuity assumption excludes the staircase ramps. A 16 MHz tone at this level exceeds the slope limit. None of those exclusions predicts failure. Our proofs concern ideal real-valued equations. They cannot establish bit-for-bit floating-point equivalence, silicon headroom, noise or measured ENOB.

**Why the constant-input ranges have gaps.** With the direct summer, 0.44 overloads at decision 2 while 0.45 stays in range indefinitely. The larger input receives stronger feedback at decision 1. This example depends on our gains, reset and tie rule. We have no evidence of such a gap in the chip.

![Safe constant inputs from reset and the decisions at 0.44 and 0.45](figures/dc-proof.png)

[Proof guide and assumptions](formal/README.md) · [Machine-readable bounds and counterexample](results/proofs.json) · [Independent checks](formal/review.md)

## How we did it

Six GPT-6.3 Astra agents ran at xHigh reasoning effort for the reconstruction. They checked the nine journal pages, built two models separately, tested the spectrum analyzer on known signals, checked the circuit math and [reviewed the results](docs/review.md). Each modeler recorded a baseline before seeing the other’s work. These are [reported working arrangements](docs/review.md). The initial commit preserves the files together and cannot establish their order.

| Step | What the 2006 paper describes | What we used | What would improve fidelity |
|---|---|---|---|
| Recover the loop | MATLAB Control System Toolbox (`d2d`, `d2c`) | SciPy propagated between switching events. SymPy checked the algebra. A separate Python solver used a sparse Fig. 2 fit and Runge–Kutta integration. GNU Octave checked that fit with an adaptive solver. | The original MATLAB scripts and exact filter coefficients |
| Test the feedback | A 130 nm CMOS chip with three digital-to-analog converters (DACs) in the feedback loop | Python checked all 256 four-bit transitions. C ran [987 trials](results/delay.csv) varying delay, input level and compensation. | Transistor-level SPICE simulation with the original circuit, device models and calibration settings |
| Compare spectra | Measured 4 and 16 MHz tones, Kaiser window | NumPy and SciPy analyzed 32,768 and 2,097,152 simulated output samples at an inferred 40 MS/s. We tried two substitute digital filters. | Raw bench recordings, the actual digital filter and calibrated input levels |

Six more GPT-6.3 Astra agents at xHigh worked on the formal extension. They split up the algebra, reachability, constant-input analysis, solver checks and two independent reviews. The coordinator integrated the proofs, including Lean and a second solver. [The guide](formal/README.md) distinguishes the kernel-checked theorems from arguments that rely on the interval code.

**What the cross-check tells us.** E1 matches the standard [Delta Sigma Toolbox recipe](docs/derivation.md#which-toolbox-design-is-this) `synthesizeNTF(3,16,1,4)`. We have no record of the authors’ exact script. The solvers share a circuit interpretation, state equations and quantizer conventions. The two models inferred slightly different correction gains (0.9615 and 0.9429). In a separate half-amplitude test they first disagreed on the 12th decision. With identical coefficients, both solvers agreed on [all 36,864 decisions](results/distributions.csv). That checks the implementation. The chip’s exact gains remain unknown.

**Where the model falls short.** We assumed how input voltage maps to codes and omitted device noise and distortion. At 4 MHz the median signal-to-noise ratio across 32 starts was **88.5 dB** with our 20 MHz filter. The authors measured **76 dB**. [Measurement analysis](docs/performance.md) explains the differences in operating conditions and filtering. [GNU Octave](docs/octave.md) matched Python on all 256 decisions in the sparse-fit sine test. MATLAB and transistor-level SPICE remain untested.

**Where to go next.** With the actual gains, reference voltages and settling limits we could check internal swings between decisions. [Further work](formal/README.md#review-and-open-questions) also includes moving the sampling and feedback edges separately and checking more of the interval arithmetic in a proof assistant.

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

`make compare` checks rebuilt numbers against the committed reference using [declared tolerances](docs/regression.md). Run `make test smoke` for a shorter check on a checkout with the reference data. With GNU Octave installed, `make octave` checks the companion. Run `make formal` before rebuilding to compare the Phase II proofs with the archived record and test the linear gain calculation. For the separate Lean proofs, install Lean 4.19.0 and run `make lean-setup` once, then `make lean`. [Setup and proof dependencies](formal/README.md#reproduce-and-challenge-the-results)

The public build runs offline once dependencies are installed. It does not need the paper, licensed software or any account. The full build simulates more than 33 million clock cycles for the 16 MHz tone alone. For a quick check, `make test` runs known-answer fixtures, both loop models, circuit tests, compiled-kernel checks and the independent convolution review. See [commands, seeds and source fingerprint](docs/reproduction.md) and the [manifest](results/manifest.json).

## Read the evidence

| Question | Starting point | Runnable evidence |
|---|---|---|
| Which coefficient belongs at the summer? | [Half-grid derivation](docs/derivation.md) | [Matrix-log and pulse tests](tests/test_exact.py) |
| Can an independent solver recover it? | [RK4 fit](docs/independent.md) | [Aligned trajectories](results/alignment.csv) · [first splits](results/splits.json) |
| Does the two-DAC realization work? | [Charge and resonator proof](docs/circuit.md) | [Waveforms](figures/circuit.png) · [forced histories](results/returns.csv) |
| How much delay can the model tolerate? | [Controls and limits](docs/methods.md) | [987 runs](results/delay.csv) · [design family](results/family.csv) |
| What survives the measurement conventions? | [Analyzer](docs/metrology.md) · [experiment results](docs/performance.md) | [Full records](results/records.csv) · [clock sensitivity](figures/jitter.png) |
| Which details are missing? | [Source investigation](docs/sources.md) · [claim inventory](data/claims.csv) | [Paper parameters](data/parameters.csv) · [model choices](results/model_parameters.csv) |

The [assignment](prompts/reproduce.md) and [versioned comparison protocol](docs/protocol.md) specify the scope. The [source check](docs/sources.md) is optional for readers with their own copy.
