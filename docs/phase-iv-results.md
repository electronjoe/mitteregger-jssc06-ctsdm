# What did the protection switch actually do?

[Gerhard Mitteregger and colleagues, 2006](https://doi.org/10.1109/JSSC.2006.884332) · [Report](half-a-clock.pdf) · [Claim ledger](../results/phase4/claims.csv) · [Checks and rebuilds](reproduction.md#phase-iv) · [Response to both reviews](phase-iv-review-response.md)

**Which voltage did the detector sense, and could the switch across the second capacitor close between clock edges?** Changing only the signal and threshold in our reconstruction erased the difference between the two models on the original protection test. Every finding here concerns the reconstruction or a substitute circuit. We found no high-confidence error in the paper.

## What counted as success

We started a 3.68 MHz sine at 64 equally spaced phases, raised its amplitude over 4,096 clocks and tested two final peaks relative to the main feedback current. The lower setting was −0.6 dB and the higher one −0.4 dB. Each test lasted 2,097,152 clocks including startup, or 3.2768 ms at 640 MHz.

Originally we **stopped** when any of three normalized state magnitudes exceeded 32 at a clock edge. We chose 32 as a computing limit. There is no known chip voltage associated with it. A **rescue** means the switch acted before an unprotected crossing and kept that same start within 32 for the whole test. This score says nothing about clipping, permanent instability or the quality of the output.

We screened on starts 2 and 7. None of the 72 planned settings spared both lower-level starts, rescued both higher-level starts and passed the recovery test. Seven of 36 **exploratory** settings did. We retained the first in list order, E015, and later tested the others. This was a search on the same model.

## Why the choice of sensor matters

In our direct model the third integrator state, x₃, still needs a correction using the previous digital word. The flash, the bank of comparators making each decision, sees that corrected value. Our paired model delivers the correction through two timed currents. Its x₃ already is its flash input. The same x₃ threshold therefore implements different tests.

All rows below use immediate closure, at least four clocks on, a discharge time constant of one sixteenth of a clock, and release at 80% of the trigger. Every row left all 64 lower-level trials alone. Peaks bound sampled |x₃| during the higher-level trial. We continued beyond 32 with a new enclosure at 64.

| Model and detector | Trigger | Lower-drive sensed peak, upper bound | Crossings avoided / eligible | Higher-drive peak, upper bound |
|---|---:|---:|---:|---:|
| Direct, x₃ (E015) | 4.179 | 3.864027 | 63 / 63 | 9.556 |
| Pair, x₃ (E015 copied unchanged) | 4.179 | 3.173493 | 56 / 61 | 43.191 |
| Pair, x₃ rounded up from quiet peak | 3.200 | 3.173493 | 61 / 61 | 9.632 |
| Direct, flash (E027) | 3.217 | 2.902573 | 63 / 63 | 9.452 |
| Pair, flash (E027) | 3.217 | 3.173493 | 61 / 61 | 9.628 |

[All 38 threshold choices](../results/phase4/guard_sweep.csv) · [Flash results by phase](../results/phase4/flash_outcomes.csv) · [Original comparison](../results/phase4/phase_outcomes.csv)

Run `make phase4-figures` to plot the peaks and crossing counts from this table. The updated comparison appears in the local output `.build/phase4/transfer.png`.

**A bound on when the switch trips does not tell us how well it works.** At starts 2 and 7 the all-time quiet bound 4.178163 left 0.000837 of proof slack below 4.179. Actual sampled peaks there were 3.383 and 3.426. Across 64 starts, the finite quiet gap exceeded 0.314. We tested eight successful direct x₃ values from 3.87 through 4.75. At 3.86 one quiet run tripped. At 4.8 two loud runs exceeded 32. On the pair the sampled successes ran from 3.18 through 3.35. These discrete tests do not certify intervening levels. Direct flash outcomes at 3.5 and 3.6 illustrate why interpolation is risky.

### Where the old test ended too soon

All five paired E015 crossings returned inside 32. At phase 55, protection advanced the first crossing from 1,260,892 to 148,592, but the state was back inside at 148,601. The earlier description of a failure brought forward by 1.74 ms was unjustified.

We extended the higher-level E015 input to **134,217,728 clocks per phase per model**, about 210 ms. The [integer enclosures](../results/phase4/long_guard.csv) resolved all 128 runs. Direct had 671,185 trips, no crossing of 32 and a sampled |x₃| bound of 9.556. Pair had 400,880 trips, six starts above 32 and a sampled bound of 43.191. The additional start, phase 30, crossed at 4,069,613 and returned 21 clocks later. No run exceeded 64. The table records the first return, which alone cannot guarantee lasting recovery. [One proposed all-time argument](../results/phase4/induction.json) failed to close in six variants of the same starting region.

Our [floating-point continuation](../results/phase4/continuation.csv) follows the original protected cases past both limits. For example, the direct x₃ midpoint 16.058 with four-clock dwell and fast discharge reached roughly 6,201. All 63 starts that crossed 32 re-entered at least once and all 63 were outside at the end. This behavior is far outside any calibrated range. The original "stopped" label concealed the scale and duration of the excursions.

### What transfers to other settings?

| Direct detector | Delay in clocks | Minimum on time | Discharge time in clocks | Avoided / 63 | Peak magnitude of x₃ |
|---|---:|---:|---:|---:|---:|
| E015 · stage 3 | 0 | 4 | 1/16 | 63 | 9.56 |
| E019 · stage 3 | ½ | 4 | 1/16 | 63 | 24.11 |
| E025 · flash | 0 | 1 | 1/16 | 63 | 31.44 |
| E026 · flash | 0 | 1 | ½ | 12 | 3,849 |
| E027 · flash | 0 | 4 | 1/16 | 63 | 9.45 |
| E031 · flash | ½ | 4 | 1/16 | 63 | 13.32 |
| E035 · flash | 1 | 4 | 1/16 | 51 | 5,595 |
| E023 · stage 3, extra delay control | 1 | 4 | 1/16 | 23 | 6,153 |

The first seven settings passed on the two selection starts. All use thresholds 4.179 for stage 3 or 3.217 for flash. The extended comparison measures crossings, without repeating the eight-block signal quality test on each alternative.

We varied all integrator time constants together by changing input and feedback gains in inverse proportion to the resistance–capacitance product (RC). We held the switch discharge rate, thresholds and clock fixed. This is one common-error model. The paired results and both E015 and E027 appear in the continuation table.

| Common RC | Lower, unprotected crossings / 64 | Lower, E015 trips on starts that stayed inside | Higher, unprotected crossings / 64 | Higher, E015 avoided / eligible |
|---|---:|---:|---:|---:|
| 98% | 37 | 12 | 64 | 60 / 64 |
| 99% | 1 | 3 | 64 | 61 / 64 |
| 100% | 0 | 0 | 63 | 63 / 63 |
| 101% | 0 | 0 | 33 | 33 / 33 |
| 102% | 0 | 0 | 7 | 7 / 7 |

The seven high-drive crossings at short RC returned. The largest excursion reached about 135. The labels “quiet” and “loud” describe only the chosen inputs.

## After the input drops

Of 128 higher-level E015 runs that triggered, **123 reached restoration** under the original guard. The five crossings ended that test early. At restored peak 0.5, the first sequence of 24 clean decisions ended by clock 24 in 113 runs, 25 in eight, 26 in one and 51 in one. The former headline 251/256 included 128 quieter runs without a trip. Four higher-level controls already stayed inside unaided, leaving 119 actual rescues. With flash rule E027 all 128 reached the clean sequence by clock 27.

A [separate conditional bound](phase-iv-detectors.md) needs only ten consecutive clean decisions to exclude later overload for the specified small, slowly varying input and open E015 switch. It establishes no bound on noise or distortion. [Measured block comparisons](../results/phase4/shield_transfer.csv) against phase-matched controls show 109 of the 119 rescues passed blocks 1 and 2, and ten passed 2 and 3. No later relapse occurred within eight blocks. Across blocks 2–8 the largest downward change in signal-to-noise-and-distortion ratio (SNDR) was 1.649 dB. Differences had both signs. Every surviving ramp passed this test. Some [4 MHz bursts](phase-iv-shield.md#four-megahertz-bursts) did separate the criteria.

## What the circuit and proof checks add

![A 64-clock direct comparison with four closures around a first sampled trip](../figures/phase4/switch.png)

* [Circuit checks](phase-iv-rc.md) used 64 held-out words spanning 39 distinct adjacent transitions and six distinct measured quantities. Two ideal implementations each agreed with the same equations. The 256 single-step combinations test linear response. Replaying imposed words and gates tests wiring and state propagation. [Starting autonomously from reset](../results/phase4/cold_switch.csv) gave the first closure at clock 3 and all 64 decisions and 128 switch states matched at two time steps.
* [Finite amplifier](phase-iv-review-circuit.md) assumptions of 60 dB gain, 2 GHz bandwidth and 20 Ω output resistance changed the 4 MHz code at decision 1 from 6 to 7. The analytic ideal value was −0.148622. Simulated held samples were −0.148619 and −0.115992. These are different readings of an assumed circuit.
* [Bound on error](phase-iv-proof.md) for a 4 MHz tone at −4 dB tolerates a per-stage error of 0.004 per clock, sensing error 0.001 and comparator shift 0.004. With a fixed 10 ps settling time on the copy, the five-state calculation gives 1.059144 including clearance, below 16/15. We have no uniform error bound of that kind for the simulated finite amplifier.
* [Device test](phase-iv-device.md) found 15 misses among 28 branches at the fitted operating point and 80 among 104 under changed conditions. One matched four-waveform test isolated a +1.346456 fC interaction. In the trim study, raising the assumed comparator residual allowance from ⅛ to ¼ of a code step lets both selected histories occur with a perfect ladder.
* [Timing](phase-iv-timing.md) used four shared noise draws across 576 records. Shared-clock median loss was 1.26 dB, with per-draw medians of 1.63, 1.07, 1.14 and 1.16 dB. Clock sampling motion alone improved 45 of 64 comparisons as code patterns changed.

## How much do the noise assumptions matter?

![Substitute current pulse errors and sensitivity of predicted signal-to-noise ratio to assumed noise densities](../figures/phase4/limits.png)

At −4 dB the wide-filter simulation gave signal-to-noise ratios (SNR) of 81.25 dB at 4 MHz and 81.77 dB at 16 MHz. In a [linear power budget](../results/phase4/density.csv), removing the assumed amplifier, feedback and reference noise raises the 4 MHz prediction to 85.78 dB. Doubling all three densities lowers it to 76.57 dB. Matching one number this way cannot identify the actual sources.

The [extra drive levels](phase-iv-scales.md) test tones and stops. Each filter reused one normalized curve across 14 interpretations. The nearest complete SNR values were at −6 dB, the low end of the grid. Lower levels remain untested in this comparison. Absent analog nonlinearities limit any inference from distortion. The [spectral](phase-iv-review-spectra.md) and [extended](phase-iv-review-grid.md) checks independently scored shared tables. They did not regenerate waveforms or independently extract spectra.

## Departures and limits

1. The [specification](phase-iv-experiments.md) preceded the implementation. The [protocol](phase-iv-protocol.md) was committed 53 seconds before the first result commit. Treat those execution details as recorded with the results. Commit history cannot establish when choices were made.
2. E015 and E027 came from the follow-up after all 72 planned settings missed. The original fallback P029 still fails quiet selectivity. The threshold, continuation, RC and other post-review studies reuse the same phases.
3. Our first paired comparison copied a direct threshold. We have added a common flash rule, a pair-specific threshold and nearby values. We have no evidence of the original detector implementation.
4. The full stochastic study used one initial drive. The later seven-drive study shares level data, and the scoring audits share measured powers. The closed-loop amplifier example covers one finite design. The broader gain and bandwidth grid used separate fixtures. The first feedback converter was not built at transistor level and no transistor steering cell ran inside the full loop.
5. [Compact public tables](phase-iv-data.md) now support all four plots and the report. Six detailed reviews require regeneration. The [original release](https://github.com/electronjoe/mitteregger-jssc06-ctsdm/tree/8b2dc61) recorded worker roles and tools as author-reported metadata. Hashes identify files and cannot attest execution settings.

**Most useful next test.** Specify the sensed node, whether the detector acts between edges and how it releases. Freeze those choices and predict the first closure, maximum excursion, return time and residual distortion at new phases and off-grid frequencies. A synchronized detector and capacitor trace could discriminate between the models without access to a complete netlist.
