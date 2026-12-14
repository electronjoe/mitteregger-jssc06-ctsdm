# Does the delayed DAC cancel the sampled feedback error?

**The tuned currents bring the sampled error close to zero in the ideal switching limit.** In this model a 2 ps delay in one path brings part of it back. A 1% load change has an even larger effect in the same test. This is the completed [Phase IV pilot](../docs/phase-iv.md) for the [E1 reconstruction](../docs/circuit.md) of [Mitteregger et al.](https://doi.org/10.1109/JSSC.2006.884332).

![At sample two, moving from 1 fs to 20 ps ramps changes the tuned error from nearly zero to −0.308% of modeled DAC peak. Extra delay and capacitance shift the result in opposite directions.](sample-two.png)

## The experiment

Ground the analog input. From rest, force a normalized unit code for one clock, then mathematical zero. The four-bit quantizer is disconnected, so zero need not be an available output. DAC1 and DAC2 turn on at half a clock and DAC3 at one clock. The pulses last one clock between ramp midpoints. A 640 MHz clock lasts 1,562.5 ps.

[The deck](Feedback-Probe.cir) integrates currents from ideal controlled sources into capacitors. One volt represents one modeled DAC peak. The choices of 1 mS and 1.5625 pF set an arbitrary scale. The direct summer and four alternatives share their first integrator. Measure **pair minus direct** at the first three clock boundaries. The [technical note](../docs/note.md) describes positive return, with the opposite sign.

| Change to the paired path | Signed sample 2 in ngspice | Finite-ramp matrix solution |
|---|---:|---:|
| Match pulse area alone | +0.01662382 | +0.01662384 |
| Correct all three gains for the resonator | −1.79 × 10⁻⁷ | −1.54 × 10⁻⁷ |
| Tuned, both edges of the delayed copy 2 ps late | −0.00243529 | −0.00243529 |
| Tuned, final integrating capacitor 1% larger | +0.04206857 | +0.04206860 |

Values are normalized, with 1 fs linear ramps and a 0.1 ps maximum simulation step. With 20 ps centered ramps and the same step, the tuned result is −0.003079695. A sample can lie partway through a ramp. All perturbations are illustrative. None is a measured chip tolerance.

## Replay from the repository root

For just the default 12 measurements, install [ngspice](https://ngspice.sourceforge.io/) on the command path. No model cards or Python are needed for this command.

~~~sh
ngspice -n -b spice/Feedback-Probe.cir
~~~

For the complete check, use the [pinned Python environment](../docs/reproduction.md). The reference run used Linux x86-64, ngspice 44.2, CPython 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and mpmath 1.3.0. The first two commands work without SPICE. The plot command regenerates the figure from the checked CSV. For a new simulation, use a fresh output path. The sweep refuses to overwrite files.

~~~sh
python spice/check_archive.py
python spice/plot_probe.py
mkdir -p .build
python spice/verify_probe.py --csv .build/replay.csv
python spice/check_archive.py .build/replay.csv
python spice/challenge_probe.py
~~~

## Why trust the numbers?

* [The sweep](verify_probe.py) integrates in coordinates $x_1,x_2,x_3$ using matrix exponentials and affine inputs between ramp knots. The deck uses $x_1,x_2+B x_1,x_3$ for each path's gain $B$. The matrix calculation expresses the early correction as the copy current plus an ordinary-current adjustment.
* [A second reference](check_archive.py) evaluates step responses at 70 decimal digits. A centered ramp is a box average of a step. Subtract two such responses one clock apart to obtain a pulse. This check reads the CSV directly and requires exactly one entry for each condition. It shares the equations and coefficients, and uses neither transient integration nor the matrix code.
* For the tuned path, averaging the ideal transient over the edges gives the three residuals $(z,-z,0)$ with $z=G_3 d\,\mathrm{sinc}^2(wd/4)/8$, where $d$ is ramp duration in clocks, $G_3=Dw/\sin(w/2)$ and $\mathrm{sinc}(u)=\sin(u)/u$. This checks the sign and the approach to zero.
* [Seven deliberate faults](challenge_probe.py) must simulate successfully and each exceed the default error budget. All seven did. The load case matters because a reversed shared first integrator can cancel out of the other three comparisons.

**Results.** [All 144 rows](results.csv) passed. Four ramp durations (0.01, 0.1, 1 and 20,000 fs) × three maximum steps (0.05, 0.1 and 0.2 ps) × four variants × three observations give 12 simulation runs. The maximum absolute discrepancy between ngspice and the finite-ramp matrix calculation was 3.33 × 10⁻⁷. Budgets are 5 × 10⁻⁸ for the short ramps and 5 × 10⁻⁷ for 20 ps, including printed precision. The matrix and convolution results agreed within 6 × 10⁻¹⁵ for the recorded ramps and 2 × 10⁻¹⁵ for ideal edges, against a 2 × 10⁻¹³ tolerance.

**Correction to our preliminary checker.** Subtracting nearly equal timestamps distorted the plateau height at the shortest edges. At 0.01 fs, tuned sample 2 in the matrix calculation changed from about −1.18 × 10⁻⁸ to −1.54 × 10⁻⁹ after we specified voltage levels at the interpolation knots. All 144 ngspice values were unchanged. At the 1 fs setting in the table, the tuned residual still differs by about 16% relative to the analytical value. Read it as a numerical estimate near zero. The tolerances are regression checks.

This forced impulse checks one feedback mechanism. It differs from the [forced step used to identify gains](../formal/equivalence.md). It gives no closed-loop recovery, transistor, spectrum, power or yield result. The [Phase IV circuit results](../docs/phase-iv-results.md#circuit-evidence-and-its-limits) extend this pilot to active-RC feedback, sampled protection and a substitute transistor cell. Run [the separate targets](../docs/reproduction.md#phase-iv) to check them.
