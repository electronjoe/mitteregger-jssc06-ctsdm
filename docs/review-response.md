# What changed after the independent review

The [review](../reviews/2026-12-13-a04a3a0.md) examined [a04a3a0](https://github.com/electronjoe/mitteregger-jssc06-ctsdm/tree/a04a3a05f8fcafab073c8864bedcb94dfe8000d8), before the [formal extension](../formal/README.md). We preserved the review, including its preliminary results. We reran its eight numerical checks and tested the consequential claims against new experiments. **The changes below concern our reconstruction and reporting. We found no high-confidence engineering error in the paper.**

## The two most important changes

**What can a redesigned loop do?** A fixed deletion diagnoses one design. The review correctly asked for a redesign. In [the new comparison](retune.md) both searches constrain the peak noise gain and use the same analytic in-band objective. The review used a soft penalty, so we checked the extrema between frequency grid points and reran the nonlinear tests. On the 64 ramped starts, the no-direct design averages 78.5 dB, E1 88.0 dB and the retuned direct design 94.6 dB. E1 also survives every abrupt start. The best ramped design hits our state guard on 28. The additional degree of freedom allows stronger noise shaping here. A general advantage in delay tolerance or startup behavior does not follow.

**Can a start that looks safe fail much later?** Yes. The review's appendix uses different run lengths for the two startups. We record both responses at the same elapsed clock counts, including startup. The following counts are cumulative stops out of 64 at 3.68 MHz and −0.4 dB.

| Start | 36,864 clocks | 266,240 clocks | 2,097,152 clocks |
|---|---:|---:|---:|
| Abrupt | 40 | 55 | 64 |
| 4,096-clock ramp | 8 | 45 | 63 |

The longer run changes the conclusion for this level. By contrast, at −0.6 dB, 30 abrupt and zero ramped cases stop at every horizon, even though **all 128** pass our quantizer overload threshold at least once. The two diagnostics answer different questions. [Every stop and overload count](../results/ensemble_stops.csv) · [Phase and horizon analysis](ensemble.md)

![Stops over time, separated from quantizer overload](../figures/ensemble_overload.png)

## Disposition of all twelve findings

| Finding | Response and evidence |
|---|---|
| 1. Uncompensated control | [Retuned both sides](retune.md) with a peak cap of 4. Kept the deletion and zero-delay designs as diagnostics. The local searches cannot establish an optimal architecture. |
| 2. Precision | [32-phase ensembles](ensemble.md) at nominal tones and ±13 kHz replace the single-start rankings. The ledger uses 32,768-output medians and spreads. [Nine amplitude markers](../results/amplitude_probes.csv) get 16 phases at three frequencies each. |
| 3. Startup | [Equal horizons](../results/ensemble_overload.csv) for seven levels. We withdraw the inference of a unique overload knee from a quiet zero crossing and qualify the review's long-run conclusion above. |
| 4. Low input | [Idle-pattern and dither tests](ensemble.md#does-a-tiny-tone-measure-a-noise-floor) show why the tiny-tone crossing is unfit to estimate DR. Removed that span and the simulated peak-level comparison. Retained the graphical check of the annotated span. |
| 5. Toolbox and independence | [E1 matches the standard toolbox recipe](derivation.md#which-toolbox-design-is-this) to numerical precision. Shared topology and normalization limit the solver cross-check. The original scripts are unknown. [Freeze digests](review.md) identify contents, without proving chronology. |
| 6. Conditional stability | [Exact rational certificate](../formal/gain.md) for the frozen linearized loop and [numerical gain and delay crossings](../results/retune_linear.csv) for the controls. No inference from linear poles alone to nonlinear safety. |
| 7. PLL jitter | [Integrated the review's 17 points](clock.md) and compared timing spectra at equal RMS. The white case is a stress test. It is neither a measured clock nor a universal upper bound. |
| 8. RC variation | [105 cases and an interval bound](rc.md) separate RC product variation from integrator speed and track the DAC current under explicit assumptions. We did not establish which physical variation dominates. |
| 9. Notation and tensions | [Two notation observations](review.md#notation-observations) and the three issues below. None supplies evidence of a faulty design. |
| 10. Protocol and counts | The −4 dB point was specified in [v1](protocol.md) using Fig. 17. We [record that dependence](methods.md#protocol-additions-and-deviations) and exclude independent validation of that choice. Row totals count comparisons, including reused targets. |
| 11. Rebuild | Pinned transitive Python packages, [numerical regression](regression.md), [Octave execution](octave.md), fresh nonlinear CI cases and a manually runnable clean rebuild. |
| 12. Plot readings | [Log-scale bias and reading boxes](metrology.md#reading-uncertainty-and-alias-response), [slope interpretation and decimator sensitivity](performance.md). A ±2 dB stroke estimate does not bound systematic error. |

The original records, masks, delay grid, design family, burst tests and illustrative switch policies remain reproducible single-start diagnostics. We concentrated repeated runs on the primary comparisons, phase-sensitive observations, delay margins, clock and RC extensions. The 2,097,152-output FFT remains a single long record. Its shorter ensemble checks phase sensitivity at different resolution. Treat the frequency and phase grids as specified stimuli, with no probability distribution assumed for the chip.

## What remains unresolved

* **620 MHz interferer.** The raw ideal E1 line is −73.0 dB versus a reported −78 dB simulation. The narrow family spans approximately −73.55 to −72.43 dB. Scaling, analog bandwidth and observation port remain material. At the decimated Nyquist frequency even the phase matters. [Blocker analysis](performance.md#dynamic-range-and-aliases)
* **Power.** Listed rows sum to 54 mW versus 58 mW. The residual is 4 mW (1.5–6.5 including rounding) on a common boundary or 8 mW (6–10) if 58 mW excludes 1.8 V I/O. Neither assumption identifies which functions consume the balance. [Computed alternatives](../results/summary.json)
* **Phase noise.** A local residual near 7 dB is compatible with 5 dB under the reading uncertainty alone. Absolute spectral normalization, measurement offset, unaveraged display bias and background noise limit interpretation. [Metrology](metrology.md)

## What would improve the comparison most?

Obtain the actual loop coefficients, signal and full-scale conventions, overload protection policy and decimator response. Then constrain the two design searches to the same signal response and startup requirement. A measured joint spectrum of the aperture and feedback edges would make the clock study more predictive. [Phase III](formal-review-response.md) now combines fixed common RC error with moving timing and mismatched thresholds under explicit conditions.
