# When is there still time to protect the loop?

**Two different margins.** The 0.000837 slack is for the two-start all-time certificate. For the original finite experiment the largest sampled quiet |x₃| on 64 direct starts was about 3.864027. Starts 2 and 7 reached 3.38258 and 3.42566. All tested direct x₃ choices from 3.87 to 4.75 spared every quiet run and prevented every eligible crossing. These are discrete observations with exact nominal components. [Compare the flash sensor, paired rule and component changes](phase-iv-results.md#why-the-choice-of-sensor-matters).

[Local data and rerun commands](phase-iv-data.md) · [Phase IV results](phase-iv-results.md)

The useful distinction is **detecting trouble, surviving it and recovering afterwards**. One sampled rule passes all three tests on our two direct-summer controls. We found it in a follow-up search after the planned grid failed. The [switch study](phase-iv-shield.md) covers phase transfer, burst tests, independent simulation and implementation details. All threshold levels below are normalized conjectures about E1. None is a comparator voltage from the chip.

## A detection window with a proof

Use the direct E1 summer at phase indices 2 and 7, idle reset, upper ties, nominal components and the [same 4,096-clock staircase](../formal/phase_controls.md). No switch has yet operated. The trigger is strict. A sample at decision $n$ causes closure at $n+\delta$. Guard checks precede decisions, so a closure at the guard clock is too late.

For each sensor, [the interval calculation](../phase4/thresholds.py) takes the larger **all-time upper bound** at −0.6 dB from the two periodic-polygon certificates, including startup. For the two −0.4 dB trajectories it takes the smaller **witnessed lower bound** on the peak through the last usable decision. Before the first trip, both trajectories follow the disabled model exactly. Round the low end up and the high end down to multiples of 0.001. This gives sufficient intervals of thresholds. The exact largest possible interval remains unknown. The record also retains lower witnesses from the first 4,096 quieter decisions.

| Watched magnitude | Delay in clocks | Sufficient for quiet selectivity and timely closure only | Width | Tested midpoint |
|---|---:|---:|---:|---:|
| Second state | 0 or ½ | [2.360, 7.803) | 5.443 | 5.0815 |
| Second state | 1 | [2.360, 5.177) | 2.817 | 3.7685 |
| Third state | 0, ½ or 1 | [4.179, 27.937) | 23.758 | 16.058 |
| Flash input | 0, ½ or 1 | [3.217, 26.976) | 23.759 | 15.0965 |

[Every witness, clock and bound](../results/phase4/thresholds.json) · [Original definition](phase-iv-experiments.md#overload-protection)

A bounded sensor error and a threshold error shrink each end by their **sum** in matching units. For example, the six-decimal quiet upper bound on the third state is 4.178163. A threshold of 4.179 leaves just 0.000837 on that side. Larger uncertainty invalidates this sufficient margin. A midway setting buys sensor margin while consuming time needed to act.

![Nine sufficient threshold intervals and matched phase 2 restoration traces for both policies and a clean control](../figures/phase4/windows.png)

The green row marks the zero-delay case used in the follow-up. The two lower panels use the [restoration trace](phase-iv-data.md#shield_tracecsv). A different word sequence can still restore tone quality.

## The planned settings all missed the joint objective

[All 72 loud runs](phase-iv-data.md#switchedjson) with the 36 midpoint policies closed in time. **Every one still crossed 32.** The [follow-up](phase-iv-results.md#where-the-old-test-ended-too-soon) continued past that limit. The first policy watched the second state. It closed eight clocks early on each trajectory but moved the guard crossing by just +18 and +2 clocks. One policy moved a stop one clock earlier. Each result follows by enclosing the path through the first guard crossing. The simulation guard at magnitude 32 only defines our stopping condition.

The 36 lower flash probes in the [primary grid](phase-iv-data.md#shield_policiescsv) showed the opposite problem in simulation. They intervened in both quiet cases. For a subset, [separate interval replays](phase-iv-data.md#switched_flashjson) verify both loud runs through $2^{21}$ updates at thresholds 0.95, 16/15 and 1.2, with zero delay, one clock minimum dwell and $\tau/T=1/16$.

### An exploratory change

After seeing the midpoint failures, we tried the **lower endpoints** of the sufficient intervals, leaving the other controls fixed. [The interval rerun](phase-iv-data.md#switched_earlyjson) covers all 36 follow-up settings and both louder phases. The first joint success in grid order, E015, watches $|x_3|>4.179$, closes immediately, holds for at least four clocks and reopens on a decision with $|x_3|\le3.3432$. The discharge time constant is $T/16$, about 97.7 ps. Quantization and feedback keep running. Sensor delay, attainable conductance and the release rule are assumptions. The exposure to the first two phases makes this a selected example.

| Direct summer at −0.4 dB | Phase 2 | Phase 7 |
|---|---:|---:|
| First trip, decision index | 29,610 | 48,991 |
| First guard without protection, completed clocks | 1,258,781 | 1,136,503 |
| Trips through 2,097,152 clocks | 72 | 129 |
| Clocks closed | 361 | 582 |
| Peak flash magnitude over the next 262,144 restored decisions, upper bound | 0.780476 | 0.899775 |
| Worst SNDR change relative to matched recovery controls | −0.767 dB | −0.817 dB |

We checked every word in all eight restored blocks and the clean comparison records by interval replay. Their [signed byte hashes and block metrics](../results/phase4/restore.json) separate exact decision histories from floating FFT measurements. The full planned phase transfer and eight burst probes are separate tests.

## A stronger result after restoration

**Ten clean decisions suffice.** The original, more conservative 24-decision test is retained for comparison. Consider either nominal topology, an open switch with no pending command and any starting state of magnitude at most 32 per coordinate with a legal previous or idle word. From that decision onward require a continuous input of magnitude at most 0.5 and slew at most 0.0181 per clock. The 3.68 MHz tone restored to peak 0.5 meets both conditions regardless of phase. The input jump occurs before this interval. For the first 24 decisions require no flash excursion and no switch activity. The only active detector allowed here is the sampled E015 rule. Then **there is no later flash excursion or closure**. The result also holds with protection disabled. It imposes no guarantee on distortion or noise.

To see why, take the [centered E1 recurrence](../formal/ctsdm_bound.py) $z_n=w_n-s u(n)$ with the actual initial state, where $w_n$ contains the three states and the previous word. Before a first failure, the quantization error costs at most $1/15$. The initial norm is at most $32+0.5\|s\|_\infty$. For a target row $C$ (flash or a state coordinate) put $H_i=CA^i$ and $\rho=\|A^{24}\|_\infty<1$. At any $n\ge24$ the homogeneous initial contribution is bounded by

$$
(32+0.5\|s\|_\infty)\frac{\rho}{1-\rho}\sum_{i=0}^{23}\|H_i\|_1 .
$$

The geometric sum bounds every individual remaining row. Add the DC, word and integrated slew contributions with the same outward tail as the earlier proof. [The new checker](../phase4/reentry.py) finds the following [rounded-up totals](../results/phase4/reentry.json).

| From decision 24 onward | Flash magnitude | Third-state magnitude |
|---|---:|---:|
| Direct | ≤0.847411 | ≤1.414080 |
| Pair | ≤0.848010 | ≤0.848010 |

Both are below their respective thresholds 16/15 and 4.179. At the first alleged excursion or trip the same bound applies, giving a contradiction. The remaining state bounds and continuous envelopes are in the record. The two selected E015 runs enter this regime. One clean sample alone would be a poor substitute. With idle history, zero input and initial states $(31,31,0)$, the direct flash starts at zero yet the third state exceeds 32 after one clock.

## How the enclosure works

[The Python checker](../phase4/switched.py) integrates the continuous-time equations separately on each half clock. An augmented generator carries sine, cosine and both held words. The shunt adds $-m(T/\tau)x_2$ only to the equation for $x_2'$. A scale reduction to one eighth of a clock brings its norm below 3. Use the prior degree-40 exponential with its outward remainder, square twice and compose the halves in time order. At a half-clock trip the second half alone is shunted. Keep the [word sum and exact first-state identity](../formal/saturation.md) through release.

For two solutions with the same first state, words and switch schedule, the derivative of $e_2^2+w^2e_3^2$ is $-2m(T/\tau)e_2^2$. Thus the earlier nonexpansion argument survives switching. With grid denominator $30\cdot10^{18}$ the real flow coefficients and each combined drive term are within one grid unit of their representatives. Require bounds of 32, 32, 65, 1 and 1 on the magnitudes of the five multiplied quantities. Two divisions and the drive add three units, for 134 per row. Increase the weighted error radius by 268 each clock. The coordinate radii are at most $r,7r$ since $w\ge1/7$. Account separately for sensing roundoff. Require each tested cell, guard, threshold, dwell and release decision to be unambiguous. Only the initial tie is set explicitly. Reuse the common prefix up to the first trip.

[The transfer checker](../phase4/transfer.py) integrates each half-clock by an outward Taylor recurrence through degree 52 on an eighth-clock step, then squares twice. For norm at most 3 on that step the omitted norm is at most $2\cdot3^{53}/53!$. The sine integral telescopes at amplitude changes. The paired correction uses the alternating remainder at an argument below 0.1. Coefficients and input terms must fit within one grid unit. The [integer loop](../phase4/transfer.c) uses $D=30\cdot10^{22}=AB$, $A=10^{12}$, $B=3\cdot10^{11}$. It supports disabled control or the four-clock immediate switch on the third state or flash. For $r=uB+v$ and $x=fA+g$, compute $rx/D=uf+(vx+uBg)/D$. With $|r|\le10D$ and $|x|\le64D$ the two-product remainder is below $2D(64B+10A)<2\cdot10^{37}$, within signed 128-bit range.

For coordinate limit $G$ of 32 or 64, coefficient rounding costs at most $2G+65+1+1$ units per row. The accumulated word numerator is checked within ±975, divided by 15. Allow another unit for the drive and two divisions. Double the sum for a conservative energy increment, 268 or 396 per clock respectively. The second and third coordinates have radii $r_n$ and $7r_n$ with $r_n$ the accumulated increment. Flash adds two grid units. The first state uses the exact cumulative word and a primitive enclosed to one unit. Any overlap at a branch, including the 32 classification inside the wider experiment, is inconclusive. The ramp starts at an explicit upper tie. The same integer table is reused on each full sine period after startup.

The updated [re-entry calculation](../phase4/reentry.py) bounds the initial contribution from decision 10 onward by the initial norm times the larger of the old infinite tail and the largest individual row norm for indices 10 through 23. The other terms keep their all-time bounds. The [result](../results/phase4/reentry.json) after ten decisions is at most 0.914516 direct and 0.927662 paired at the flash. This is a sufficient condition. We have no minimality result.

### Where the proof stops

The [periodic polygon attempt](../phase4/induction.py) at sustained −0.4 dB preserves pending dwell, switch mode and up to two additional previous words. It splits at both detection and release levels, carries saturated rays and encloses the switched affine images. It adds a one-million cumulative polygon work cap to the live-set limit. In [all six attempts](../results/phase4/induction.json), the enclosure reached the guard before completing a period. Merging can add unreachable points. This result is inconclusive for continued high drive. The theorem after restoration addresses a different input.

The proofs trust the transcription, real-analysis arguments, integer and rational operations, compiler and checkers. They are computer-assisted interval arguments. The [existing Lean proof](../formal/physical.md) concerns the ideal feedback mechanism. It does not certify these programs or a physical detector.

~~~sh
# From a fresh checkout run make phase4-reproduce first, or omit --check
# on the first generation of each local table in the sequence below.
python -m phase4.thresholds --check
python -m phase4.switched --check
python -m phase4.switched --flash --check
python -m phase4.switched --early --check
python -m phase4.restore --check
python -m phase4.reentry --check
python -m phase4.transfer --check
python -m phase4.induction --check
~~~

## What transferred without retuning?

[All 514 interval replays](phase-iv-data.md#transfercsv) resolved. The [64-row outcome table](../results/phase4/phase_outcomes.csv) gives each loud control and protected result. An entry of zero indicates a guard stop before restoration. The core grid spans 64 equally spaced phases, two topologies, two levels and protection on or off. The two extra rows are the long loud tests. Levels in this CSV are **tenths of a decibel**. An enclosed protected row includes 512 more clocks after the normal horizon to check restoration. Guard times count completed clocks.

| At $2^{21}$ clocks | Quiet, no trip with E015 | Loud, stops without it | Loud, stops with it | Rescued / originally stopped |
|---|---:|---:|---:|---:|
| Direct | 64/64 | 63 | 0 | 63/63 |
| Pair | 64/64 | 61 | 5 | 56/61 |

For the 62 starts outside the selection set, these fractions are 61/61 and 54/59. Surviving with the detector disabled does not count as a rescue. Paired indices 13, 23, 45, 55 and 62 stop with the detector on. At 55 the guard moves **earlier**, from 1,260,892 to 148,592. The two longer direct tests at indices 2 and 7 enclose $2^{27}$ clocks (209.7152 ms) of continued drive, including startup, with 3,784 and 7,178 trips. The flash continues to exceed range.

Count the higher-level runs first. Of 128 that triggered, 123 reached restoration. The first 24 clean decisions ended at clock 24 for 113 starts, 25 for eight, 26 for one and 51 for one. Including 128 quiet runs, of the **251** protected records reaching restoration, **235** have 24 clean clocks immediately, **14** qualify by clock 25, one by 26 and the last by 51 (79.6875 ns). This step extends an initial 24-clock check that left 16 cases open. Applying the theorem to the first qualifying interval proves no later excursion or closure in each record if the restored input remains within the stated bounds. The [independent interval review](phase-iv-review-shield.md) first showed ten sufficient. Nine remained inconclusive with that estimate. Our entry counts above retain the original 24-decision requirement.

**Correction in our code.** The review caught restoration trips being included in the stress count. At paired phase 42 the corrected record has 83 before the change and three after it, at offsets 8, 14 and 22. Split counters now agree on the common fields with the independent fast model. This bookkeeping change leaves the trajectories intact.

For the five matched pair crossings all five returned, including phase 55 at clock 148,601. With E027 the model senses flash magnitude at 3.217 and avoids all 61 paired and 63 direct crossings. [Per-phase comparisons](../results/phase4/flash_outcomes.csv)

The [new threshold table](../results/phase4/guard_sweep.csv) separates quiet gap and worst excursion. [Block values](phase-iv-data.md#shield_blockscsv) · [Finite recovery criteria](phase-iv-experiments.md#3-is-the-restored-signal-useful) · [Independent checks and falsifiers](phase-iv-review-shield.md)
