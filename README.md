# Half a clock later

[**Read the illustrated research report for Gerhard**](docs/half-a-clock.pdf) · [Download the PDF](https://raw.githubusercontent.com/electronjoe/mitteregger-jssc06-ctsdm/main/docs/half-a-clock.pdf) · 18 pages

We reconstructed the feedback loop in [**A 20-mW 640-MHz CMOS Continuous-Time ΣΔ ADC With 20-MHz Signal Bandwidth, 80-dB Dynamic Range and 12-bit ENOB**](https://doi.org/10.1109/JSSC.2006.884332) by Gerhard Mitteregger, Christian Ebner, Stephan Mechnig, Thomas Blon, Christophe Holuigue and Ernesto Romani. *IEEE Journal of Solid-State Circuits*, 41(12), December 2006, pp. 2641–2649.

## Results for Gerhard and the design team

**Gerhard, could the protection switches across the second capacitor (C₂) close between clock edges?** Our detector saw one crossing 0.79 clock late. Waiting one more clock to close the switches changed the code two decisions after the trigger.

- **What we recovered** (pp. 5–7). We proved when two timed feedback currents reproduce the intended correction at every decision.
- **What we added** (pp. 9–12). Across 64 starting phases, our switch rule rescued 56 of 61 runs that otherwise stopped in the paired model. It made one run stop 1.74 milliseconds earlier.
- **What recovery means** (pp. 13–14). For small, slowly changing inputs, ten clean decisions can guarantee the model stays in range. We tested signal quality separately.
- **What remains open** (pp. 15–17). We could not match the measured noise and distortion together. The switch failures belong to our reconstruction. **We found no high-confidence error in the paper.**

[![Four shaded switch closures in our direct model. The middle trace shows the capacitor discharging. Blue circles show the separate circuit simulation.](figures/phase4/switch.png)](docs/phase-iv-results.md)

## How we did it

GPT-6.3 Astra agents built and cross-checked two numerical models. We used Lean to check the feedback proof and ngspice to simulate the circuit. [Derivation](docs/note.md) · [Proof guide](formal/README.md) · [Circuit and recovery tests](docs/phase-iv-results.md) · [Measurement comparison](docs/performance.md) · [Model review](docs/review-response.md) · [Proof review](docs/formal-review-response.md)

## Run the checks

From the repository root on Linux with Python 3.12, a C compiler and GNU Make installed, run

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make test smoke
make phase4-check
```

[Full rebuild and optional tools](docs/reproduction.md) · [Source inventory](data/claims.csv) · [Original assignment](prompts/reproduce.md). The public checks run without the journal paper.
