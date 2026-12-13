# Independent review of the continuous-time bound

I found no violation of the two stated bounds. For the default assumptions in [the checker](ctsdm_bound.py), the upper limits on the absolute flash input at each decision are **1.025925** for E1 and **1.042281** for the retuned pair. Both allow outer codes. At $|v|=16/15$ the nearest code is exactly $1/15$ away. Beyond that point the error is larger.

## Points that matter to the proof

- The frozen decimals match the E1 [loop record](../results/exact_baseline.json). The second model uses the [coupled retuning](../docs/circuit.md#3-restoring-the-resonant-return-path) in `engine.Plant.physical()`. The area-only pair in `exact.maps(physical=True)` has different coefficients. The late DAC holds the previous code for the entire cycle. The proof allows the main edge to move in both models, while [the simulator](../engine.py) restricts its `run(edge=...)` option to the direct path.
- Integration by parts gives $L(1)b\,u(n)+\int_0^1 L(t)b\,u'(n+1-t)\,dt$ for the input contribution. Subtracting the new DC state accounts for the minus sign on $s$ in the slew kernel. Lipschitz continuity suffices. A late main edge *shortens* the new code's integration time.
- The quantization bound uses only decisions **before** a hypothetical first violation. No assumption of independent errors or a stable linearization is needed. For a row $v$, $\|vP\|_1\leq\|v\|_1\|P\|_\infty$. Taking $P=A^{24}$ therefore controls every later block, starting with the first omitted lag 24.
- Integer floor and ceiling enclose signed products. Division requires a positive denominator. The exponential remainder majorizes the integrated series too, since each integration length is at most one. The cosine and sinc remainders use the first omitted term on the checked domain.

## Attempts to falsify the calculation

[The tests](test_ct.py) use two separate matrix exponentials per cycle, independent cotangent and cosecant formulas for the DAC gains, and a linear solve for the DC state. The resulting map agrees with `engine.maps` at the nominal edge and both extremes. The identity $M^3=-w^2 M$ supplies a separate closed form for the exponential and its integrals. The tests check the slew enclosure at both ends and the midpoint of all 32 cells.

The table gives **numerical estimates** from 96 impulse samples alongside the checker's outward-rounded bounds. The estimates use 128 midpoint evaluations for slew and the larger absolute response to either extreme edge shift at each lag.

| Contribution | E1 estimate | E1 bound | Pair estimate | Pair bound |
|---|---:|---:|---:|---:|
| Quantization | 0.2996420 | 0.299643 | 0.2996420 | 0.299643 |
| Slew | 0.0657987 | 0.068548 | 0.0666258 | 0.069405 |
| Edge | 0.0177174 | 0.017735 | 0.0332165 | 0.033234 |

The overall bounds also include 0.64 for the input. The checker sums before rounding. A deliberately shortened one-lag check stops when the norm exceeds one. Such a failure cannot establish an overload.

Run from the repository root with [the project dependencies](../requirements.txt).

```sh
python formal/ctsdm_bound.py
python -m unittest discover -s formal -p 'test_ct.py' -v
```

The regression tests sample points. The all-time argument relies on the mathematical reduction, the interval code and exact Python integer and rational operations. It concerns the ideal model after zero reset. It does not verify floating-point paths, intersample voltages, analog headroom, noise, distortion or chip tolerances.
