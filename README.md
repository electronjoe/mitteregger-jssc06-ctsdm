# Half a clock later

[**Read the illustrated 18-page report for Gerhard**](docs/half-a-clock.pdf) · [Download PDF](https://raw.githubusercontent.com/electronjoe/mitteregger-jssc06-ctsdm/main/docs/half-a-clock.pdf) · [Revised results](docs/phase-iv-results.md)

We reconstructed the feedback loop in [**A 20-mW 640-MHz CMOS Continuous-Time ΣΔ ADC With 20-MHz Signal Bandwidth, 80-dB Dynamic Range and 12-bit ENOB**](https://doi.org/10.1109/JSSC.2006.884332) by Gerhard Mitteregger, Christian Ebner, Stephan Mechnig, Thomas Blon, Christophe Holuigue and Ernesto Romani. *IEEE Journal of Solid-State Circuits*, 41(12), December 2006, pp. 2641–2649.

## Results for Gerhard and the design team

**Gerhard, which voltage did the overload detector watch? Could it close the switches across the second capacitor between clock edges?** In our reconstruction, changing what the detector watched erased an apparent difference between two ways to implement feedback.

- **What we proved.** Two timed currents can reproduce the intended feedback correction at every decision under the stated ideal assumptions. Ten consecutive clean decisions can guarantee continued operation in range after the input drops under specific limits.
- **What changed after review.** A “stop” meant a sampled model state exceeded 32, a limit we chose. All five paired runs we previously highlighted came back inside it. We found no high-confidence error in the paper.
- **What worked in the model.** After all 72 planned settings missed the combined test, seven of 36 follow-up settings passed on two starts. One of those sensed the input to the bank of comparators, called the flash. It avoided all 63 direct and 61 paired crossings over 2,097,152 clocks and left all 128 quieter trials alone. These were exploratory tests at nominal component values.
- **What remains open.** Changing the integrator time constants by 2% changed which inputs needed protection. We could not establish indefinite operation at high drive or reproduce the chip’s measured noise and distortion together.

[![Four closures of the modeled protection switch. Blue circles are independent circuit samples.](figures/phase4/switch.png)](docs/phase-iv-results.md)

## How we checked it

Two numerical programs reconstructed the loop. We used Lean to check the ideal feedback proof, Python and C to bound and simulate trajectories, and ngspice to test circuit behavior. [Derivation](docs/note.md) · [Proof guide](formal/README.md) · [Measurement comparison](docs/performance.md) · [Evidence table](results/phase4/claims.csv)

**Independent reviews** · [Model](reviews/2026-12-13-a04a3a0.md) · [Proofs](reviews/2026-12-14-230ec13-formal.md) · [Experiments](reviews/2026-12-15-8b2dc61-phase-iv-experiments.md) · [Evidence and reporting](reviews/2026-12-15-8b2dc61-phase-iv-reporting.md)

**Our responses** · [Model](docs/review-response.md) · [Proofs](docs/formal-review-response.md) · [Both Phase IV reviews](docs/phase-iv-review-response.md)

## Run the public checks

From the repository root on Linux with Python 3.12, a C compiler and GNU Make installed, run

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make test smoke phase4-check
make phase4-certify
```

[Longer runs, equipment and local records](docs/reproduction.md#phase-iv) · [Rebuild the report](report/README.md) · [Original assignment](prompts/reproduce.md). The public checks run without the journal paper.
