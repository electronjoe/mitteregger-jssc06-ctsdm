# Recovering a half-clock of feedback delay

**The sampled feedback is recoverable.** A third-order, 16-level loop synthesized for 640 MHz can absorb 781.25 ps of delay. For one reconstruction, removing just the direct term sends the largest linearized pole magnitude from **0.449 to 1.509**. A four-bit nonlinear run then crosses the state limit in **29 clocks**. With the correction it completes 36,864 clocks and returns **88.00 dB** in-band SNDR in this ideal model.

Two delayed currents can also recover the same sampled feedback **with the resonator connected**. Matching only the isolated pulse area leaves a tail. Adjusting the paired current and two loop coefficients cancels it. This is a constructive solution. The journal does not identify the chip's gains, digital filter or noise budget.

**No high-confidence errors found in the claims we could check.** See the [technical note](docs/note.md), [49 numerical comparisons](results/comparison.csv), [independent review](docs/review.md) and [original paper](https://doi.org/10.1109/JSSC.2006.884332).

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

The public build runs offline once dependencies are installed. It does not need the paper, licensed software or any account. The full build includes two million output samples at 16 MHz. For a quick check, `make test` runs known-answer fixtures, both loop models, circuit tests, compiled-kernel checks and the independent convolution review. See [commands, seeds and source fingerprint](docs/reproduction.md) and the [manifest](results/manifest.json).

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
