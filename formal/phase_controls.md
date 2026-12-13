# Holding the phase fixed across the late-stop controls

The direct summer admits a comparison at the **same phase, reset and tie rule**. For indices 2 and 7 the 3.68 MHz staircase at −0.6 dB has bounded states and infinitely many flash excursions. At −0.4 dB both upper-tie runs first cross the sampled state guard after more than a million clocks.

| Phase index | Maximum absolute state at decisions, −0.6 dB | Including intersample motion, −0.6 dB | Mandatory excursion window at −0.6 dB | First stop clock at −0.4 dB |
|---:|---:|---:|---|---:|
| 2 | ≤4.178163 | ≤8.435635 | $4200+4000k$ through $4557+4000k$ | 1,258,781 |
| 7 | ≤4.133596 | ≤8.566284 | $4200+4000k$ through $4632+4000k$ | 1,136,503 |

Windows use inclusive decision indices, starting at zero, for all integers $k\ge0$. The stop clock counts completed updates. A flash excursion means $|v|>16/15$. The sampled guard is $\max_i |x_i|>32$. These two levels do not establish a monotone stability boundary or divergence beyond a stop.

Use the [saturation proof’s exact nominal CT models and input](saturation.md) with phase $2\pi i/64$, idle reset, exact half-clock main edge, exact sampling and ideal thresholds. The −0.6 dB proof includes either tie choice, so in particular it covers upper ties as used in the two −0.4 dB controls.

## Repeating the calculation

From the repository root run

~~~sh
python -m formal.phase_controls
~~~

The [script](phase_controls.py) checks its own expected values and reads no result files. It reuses the saturation proof’s flow, polygon propagation, window test, point replay and intersample bounds. It provides an additional application of that checker.

Use base clock 4,168 for phase index 2 or 4,155 for index 7, near a rising zero crossing. Keep the 24 keys with $370\le s<420$ of the same parity as the base clock, odd $p$ from −7 through 7 and representative first state in $[-0.08,0.28]$. Each resonator rectangle is $[-0.34,0.03]\times[-0.36,0.36]$. Both reset choices enter. After 4,000 steps the direct-model return slacks are at least 0.098628 and 0.012555. Starting at decision 4,200, the separate search for histories without excursions exhausts 85,893 and 952,367 polygons respectively.

**The DAC pair remains inconclusive at these two phases.** The same construction reaches a source polygon that fails the guard test at decision 5,305 for phase 2 and 5,901 for phase 7. A merged polygon can include unreachable points. Neither event proves an actual stop. The separate [pair result for phases zero and π](saturation.md) still holds.
