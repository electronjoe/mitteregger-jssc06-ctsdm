# How a 640 MHz converter handles half a clock of feedback delay

> **Paper under study**<br>
> [**A 20-mW 640-MHz CMOS Continuous-Time ΣΔ ADC With 20-MHz Signal Bandwidth, 80-dB Dynamic Range and 12-bit ENOB**](https://doi.org/10.1109/JSSC.2006.884332)
>
> Gerhard Mitteregger, Christian Ebner, Stephan Mechnig, Thomas Blon, Christophe Holuigue and Ernesto Romani<br>
> *IEEE Journal of Solid-State Circuits*, vol. 41, no. 12, December 2006, pp. 2641–2649 · [DOI 10.1109/JSSC.2006.884332](https://doi.org/10.1109/JSSC.2006.884332)

**We found no high-confidence errors in the claims we could check.** The authors measured a fabricated chip. We reconstructed its feedback mechanism from the paper. Every new proof and overload example below concerns **our idealized equations**. We chose the loop gains, voltage normalization and overload criterion for the model.

The authors built an analog-to-digital converter that makes a four-bit decision every 1.5625 nanoseconds. Each decision takes **half a clock (781.25 ps)** to reach the analog feedback path. How does the circuit stay under control when every correction arrives late?

**We recovered the compensation mechanism in software.** Two feedback paths carry copies of the same decision half a clock apart. Subtracting those copies produces a short pulse whenever the decision changes. We derived one way to set the current and two loop gains so the correction is right at every decision, even with the resonator connected.

**We deliberately switched off the correction in our simulator.** With a 4 MHz input, the corrected loop completed **36,864 clocks**. Without the correction it crossed our preset limit for internal signal size after **29 clocks**. We chose that limit to stop runaway simulations. The chip’s overload threshold is unknown.

[Proofs for our models](formal/README.md) · [Technical note for the designers](docs/note.md) · [Two-clock timing diagram](figures/architecture.png) · [49 numerical comparisons](results/comparison.csv)

## What formal verification adds to our reconstruction

A simulation checks one waveform for a finite time. **The new proofs cover entire families of inputs for every future decision.** We start our model with zero internal states and an idle feedback DAC. We define overload as a quantizer input magnitude above 16/15 of the largest DAC code, where the rounding error exceeds half a code step. This is our test criterion. A crossing can be momentary.

| Question about our model | What we established |
|---|---|
| [Smooth signals](formal/continuous.md) | Both corrected models stay within range at every decision for inputs starting at zero, with peak ≤0.64 and slope ≤0.026 per clock. This covers our zero-phase 4 MHz, −4 dB tone. The main feedback edge may move by ±2 ps each clock. [Two solvers](formal/smt.md) also checked threshold shifts of ±0.004 per comparator. |
| [Abrupt changes](formal/invariant.md) | With direct correction, any sequence held one clock per value is safe through peak **0.254480**. A specific 19-clock sequence with peak ≤**0.254485** overloads. The gap between the guarantee and the counterexample is five millionths of DAC peak. |
| [Constant input from reset](formal/bounded.md) | The corrected model has three separate safe input ranges. In our deliberately uncompensated control, every constant input crosses the quantizer limit by decision 12, counting reset as 0. The 29-clock simulation above uses a different signal and stopping criterion. |
| [What the DAC pair preserves](formal/equivalence.md) | [Lean](formal/lean/Feedback.lean) verified the zero-input feedback identity for every forced code history. Within the ideal model, three exact samples of the incremental feedback error after a forced code step determine the three gain adjustments. Two can agree with the wrong gains. |

The abrupt and constant tests assume exact half-clock timing and ideal thresholds. The smooth test allows a moving feedback edge while sampling stays fixed. These are sufficient conditions for the **ideal equations** with assumed gains. We tested the Python and C simulators against independent calculations. Proving that every floating-point decision matches the equations remains open. The proofs cannot establish the chip's internal voltage limits, noise or measured 12-bit performance.

**A surprise in our model.** A constant step to 0.44 overloads at decision 2, while 0.45 stays in range indefinitely. At decision 1 the two inputs straddle a code threshold, so the larger step receives stronger feedback. The gap depends on our chosen gains, reset state and tie rule. We have no evidence of such a gap in the chip.

![Safe constant inputs from reset and the decisions at 0.44 and 0.45](figures/dc-proof.png)

[Proof guide and assumptions](formal/README.md) · [Machine-readable bounds and counterexample](results/proofs.json) · [Independent checks](formal/review.md)

## How we did it

Six GPT-6.3 Astra agents ran at xHigh reasoning effort for the reconstruction. They checked the nine journal pages, built two models separately, tested the spectrum analyzer on known signals, checked the circuit math and [reviewed the results](docs/review.md). Each modeler recorded a baseline before seeing the other’s work.

| Step | What the 2006 paper describes | What we used | What would improve fidelity |
|---|---|---|---|
| Recover the loop | MATLAB Control System Toolbox (`d2d`, `d2c`) | SciPy computed the response between switching events. SymPy checked the algebra. A second Python model fitted points from Fig. 2 and solved the equations using Runge–Kutta integration. | The original MATLAB scripts and exact filter coefficients |
| Test the feedback | A 130 nm CMOS chip with three digital-to-analog converters (DACs) in the feedback loop | Python checked all 256 four-bit transitions. C ran [987 trials](results/delay.csv) varying delay, input level and compensation. | Transistor-level SPICE simulation with the original circuit, device models and calibration settings |
| Compare spectra | Measured 4 and 16 MHz tones, Kaiser window | NumPy and SciPy analyzed 32,768 and 2,097,152 simulated output samples at an inferred 40 MS/s. We tried two substitute digital filters. | Raw bench recordings, the actual digital filter and calibrated input levels |

Six more GPT-6.3 Astra agents at xHigh worked on the formal extension. They split up the algebra, reachability, constant-input analysis, solver checks and two independent reviews. The coordinator integrated the proofs, including Lean and a second solver. [The guide](formal/README.md) distinguishes the kernel-checked theorems from arguments that rely on the interval code.

**What the cross-check tells us.** The two models inferred slightly different correction gains (0.9615 and 0.9429). In a separate half-amplitude test they first disagreed on the 12th decision. With identical coefficients, both solvers agreed on [all 36,864 decisions](results/distributions.csv). That checks the implementation. The chip’s exact gains remain unknown.

**Where the model falls short.** We had to assume how input voltage maps to digital codes. The model omits transistor noise and distortion. At 4 MHz, one simulated filter gave **88.1 dB signal-to-noise ratio** versus **76 dB measured**. [The measurement analysis](docs/performance.md) examines that gap. MATLAB, Octave and ngspice were unavailable, so the [MATLAB companion](independent_ode.m) remains untested.

**Coverage.** We reviewed all 19 figures and Table I. The suite includes 57 reproduction tests and 27 formal regression tests.

**Where to go next.** With the actual gains, reference voltages and settling limits we could check internal swings between decisions. [Further work](formal/README.md#review-and-open-questions) also includes moving the sampling and feedback edges separately and checking more of the interval arithmetic in a proof assistant.

## What changes when the feedback arrives late

For the switch-off test above, the input was −4 dB relative to the largest feedback code. Removing the direct term raised the largest linearized pole magnitude from **0.449 to 1.509**. The corrected third-order model achieved **88.00 dB** signal-to-noise-and-distortion ratio over 20 MHz. In the lower panels, each square is one run. A cross marks a run that hit the state limit.

![At half a clock the corrected model completes the observation. The fixed second edge narrows the tested delay range.](figures/delay.png)

[Download the offline explorer](figures/explore.html) and open it locally. Select a cell to compare the ideal direct term, a retuned DAC pair, area-only matching and removal. Every cell is a recorded run. GitHub displays the source of the HTML file.

## Rebuild

Use Linux, Python 3.12, a C11 compiler and GNU Make. From the repository root run

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make test
make reproduce
```

For the new bounds alone run `make formal`. For the separate Lean proofs, install Lean 4.19.0 and run `make lean-setup` once, then `make lean`. [Setup and proof dependencies](formal/README.md#reproduce-and-challenge-the-results)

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
