# What changes with starting phase?

These follow-up experiments use the [same equations](methods.md), zero states and zero previous code. The input level is relative to unit DAC peak. The phase grid is $2\pi i/N$ for $i=0,\ldots,N-1$. Fractions describe that grid. The 10th and 90th percentiles describe scatter, with no assumption of independent draws or confidence coverage.

## Which realization ranks first?

At 4 MHz and −4 dB **the ordering changes with phase**. All four realizations completed every trial. These are 32,768 raw clocks after 4,096 settling clocks, with 20 MHz analysis bandwidth. Differences subtract the direct result at the same phase before summarizing.

| Realization | Mean ± sample SD, dB | Median SNDR [P10, P90], dB | Paired difference [P10, P90], dB |
|---|---:|---:|---:|
| Direct | 88.0 ± 0.5 | 88.1 [87.5, 88.5] | Reference |
| Retuned pair | 87.7 ± 1.2 | 87.9 [87.2, 88.4] | −0.1 [−0.9, 0.8] |
| Area only | 88.2 ± 1.1 | 88.2 [87.3, 88.8] | +0.2 [−1.1, 1.1] |
| Zero delay | 88.0 ± 0.6 | 88.2 [87.5, 88.6] | +0.1 [−0.8, 0.9] |

![Phase scatter at 4 MHz and the effect of detuning around 16 MHz](../figures/ensemble.png)

The [32-phase summaries](../results/ensemble_summary.csv) and [trials](../results/ensemble_trials.csv) separate each tone from its ±13 kHz controls. These offsets extend the nominal sampled input period to 640,000 clocks, longer than each record. The 4 MHz paired intervals still span zero at both offsets. The 262,144-clock raw records and both 32,768-point [decimator](performance.md) outputs reuse the same trajectories. Means are arithmetic in dB. Spectral summaries require completion, and paired differences require both completions.

At 16 MHz the direct loop's wide-filter SNDR is **89.5 [87.8, 91.2] dB**. Both offsets give 88.9 [88.8, 89.0] dB to one decimal. These records are 1/64 the original output length. Zero delay trails direct by median 0.3 and 0.2 dB at the lower and upper offsets. Equal feedback allows different signal gain. The [harmonic masks](metrology.md) change when folded lines separate. Extreme SNR or SNDR can reflect repeating codes and window leakage. For example, at 4 MHz one wide-filter direct run reaches 120.7 dB SNR while the phase median is 88.5 dB.

In the [main-edge sweep](../results/ensemble_delay.csv), every phase completed 36,864 clocks at all three frequencies near 4 MHz on grid points 0.300–0.575 T for direct and 0.400–0.550 T for the retuned pair. Completion alone says little about fidelity. At 0.300 T the nominal direct median is 69.7 dB SNDR and the unity-gain pole radius is 1.52.

## When does a run stop?

At 3.68 MHz the unprotected direct loop starts abruptly or multiplies its continuous sine by $\min(1,n/4096)$ held during clock $n$, starting at zero. Each phase runs once per condition. The three counts use **prefixes of that same run**, including startup. A stop follows a boundary state exceeding 32 in magnitude or becoming nonfinite. An overload is a decision with $|v|>16/15$. A run can complete despite many overloads.

![Separate overload and stop counts by start type, and the timing of late stops](../figures/ensemble_overload.png)

At −0.4 dB both starts accumulate late stops. All 24 abrupt starts still running at 36,864 clocks stop later. Only one ramped run reaches the final horizon. The [review appendix](../reviews/2026-12-13-a04a3a0.md) compared the first abrupt count with the second ramp count. Equal horizons change that comparison.

| Clocks | Abrupt stops / 64 | Ramped stops / 64 |
|---:|---:|---:|
| 36,864 | 40 | 8 |
| 266,240 | 55 | 45 |
| 2,097,152 | 64 | 63 |

At −0.6 dB every phase overloads, yet stops stay at 30 abrupt and zero ramped across the three horizons. At −3 dB all four abrupt stops occur within 4,096 clocks. The model supports both startup sensitivity and delayed escape. No finite survivor defines a steady-state amplitude limit. [Counts](../results/ensemble_overload.csv) · [Individual events](../results/ensemble_stops.csv), one-based elapsed clocks with blank stops censored at the final horizon.

## Does a tiny tone measure a noise floor?

At −92 dB all 16 continuous-tone runs end with an exact period-four code suffix and fail the original ±3 dB carrier check. At −91 and −90 dB the suffix occurs in 12 and six runs. Decimation by 16 turns a settled four-word pattern into DC. A low crossing near this transition measures sensitivity to idle patterns. It cannot establish dynamic range.

The [low-level trials](../results/ensemble_low_trials.csv) search lags 1–64 over the last 4,096 of 262,144 retained raw clocks, excluding FIR lookahead. A prefix counts retained samples before the repeating suffix. This checks output words only. [Zero input](../results/ensemble_dc.json) instead repeats at lag 28. Small DC steps of ±0.00001 produce signed output means near the steps. Exact ties normally round up. Reflecting input and output implements ties down. At −91 dB this changes which phases pass, while preserving the total.

The [dither experiment](../results/ensemble_low.csv) compares a held sine against the same held sine plus independent Gaussian samples before feedback. The assumed in-band input noise is 76 dB below the −4 dB sine power. For flat noise to 320 MHz, raw variance is 16 times the assumed 20 MHz noise power. One PCG64 stream per phase uses seed inputs [6416, i] and repeats across levels. No noisy run shows a four-code suffix. Median output SNR at −4 dB falls from 88.3 to 75.5 dB. This illustrates a chosen floor. Noise inside the tone mask can also pass the carrier check.

## How a graph can shift the comparison

[Reading sensitivities](../results/ensemble_metrology.json) give a 3.9 dB rise in input level minus SNR from the first ascending Fig. 17 marker to the peak. Corner choices allow 0.9–6.9 dB. Requiring one line to intersect all seven reading boxes permits slopes 0.927–0.987. Axis calibration, signal gain and noise variation remain confounded.

For ideal exponential bin power the mean of the dB readings is 2.5 dB below the linear mean expressed in dB. The median deficit is 1.6 dB. In white Gaussian Kaiser-17 tests the median highest interior bin is 9.8 and 11.2 dB above each record's linear mean at the two output lengths. These use 32 and eight trials respectively, omitting the first seven and last six one-sided bins, with seeds [6416, record length]. The unknown display processing precludes a universal correction to a visually read floor.

Run [the experiment](../extensions/ensemble.py) after building the kernel with `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLBACKEND=Agg python -m extensions.ensemble`. The [tests](../tests/test_ensemble.py) require no saved results.
