# GNU Octave check of the half-clock loop

With the Python dependencies installed and `octave-cli` on `PATH`, run this command from the repository root.

```sh
python tools/check_octave.py
```

The [checker](../tools/check_octave.py) runs [independent_ode.m](../independent_ode.m) headlessly and reads its traces from a temporary MAT file. Missing Octave, a solver failure or a failed comparison produces a nonzero exit status. The reference uses the [sparse fit](../results/ode_baseline.json) at 15.5 MHz and [Python RK4](../ode.py) with 32 steps per half clock. The separate E1 design has different gains.

## Results

The follow-up run used GNU Octave 9.4.0 on Linux x86-64. Each entry is the largest absolute difference in normalized units over the full record. The limits follow the [ODE protocol](independent.md) for pulse returns and trajectory refinement. The same return limit applies to the mapped pair.

| Comparison | Observed | Limit |
|---|---:|---:|
| Ideal pulse, changing relative tolerance from 10⁻⁸ to 10⁻¹¹ | 3.03 × 10⁻¹¹ | 10⁻⁷ |
| Ideal vs mapped pair, sampled pulse return | 5.68 × 10⁻¹⁴ | 10⁻⁸ |
| Ideal and mapped returns vs polynomial recurrence | 2.54 × 10⁻¹¹ | 10⁻⁸ |
| All five pulse modes vs RK4, states and quantizer input | 7.47 × 10⁻¹¹ | 10⁻⁷ |
| Closed-loop sine vs RK4, states and quantizer input | 1.42 × 10⁻¹¹ | 10⁻⁷ |
| Closed-loop sine, unequal codes out of 256 | 0 | 0 |

The pulse forces one unit code followed by 63 zeros with the analog input grounded. Its positive return is the negative of the sampled quantizer input. All five modes use relative tolerance 10⁻¹¹ for comparison with RK4. In `rz_refit`, Octave maps the ideal gains analytically while Python uses the separately identified pair. Only `ideal` and `rz_refit` should match the target polynomial. For `rz`, `half_area` and `none`, each trace must match its own RK4 counterpart.

The default sine is a 4 MHz, 0.5-peak input from rest with ideal direct feedback and relative tolerance 10⁻¹⁰. Every comparison with RK4 includes the final state and requires exact code equality. The solvers share the state equations, scaling, timing and quantizer convention. Agreement tests numerical implementation. It cannot establish the physical gains or long-run stability. MATLAB remains untested.
