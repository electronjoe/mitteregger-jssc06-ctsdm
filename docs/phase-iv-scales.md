# Seven drive levels with the same noise sources

**Interpretation.** The −6 dB result is at the lower edge of the tested grid. It establishes no optimum. Each filter has one normalized curve, reused over 14 mappings. Seven drives add tone and crossing information. The [review](phase-iv-review-grid.md) is a scoring audit on shared powers. See the [density sensitivity](../results/phase4/density.csv).

**How much could an input-scale assumption explain?** We varied the external sine drive from −6 through 0 dB relative to the DAC. The closest complete synthetic wide-filter medians were 79.58 and 80.15 dB SNR at 4 and 16 MHz, still above the reported 76 dB. The 4 MHz waveform also had far less distortion. The best of the 28 comparisons intersected only five of seven rising markers.

[Primary assumptions](phase-iv-spectra.md) · [Tone experiment](phase-iv-scale-tones.md) · [Independent rank and coverage checks](phase-iv-review-grid.md) · [All 28 scores](../results/phase4/spectra_ext_joint.csv)

## How many trials finished?

Each row has 16 noise seeds at each of four phases per nominal tone, so 64 trials per tone and drive. The reported medians require **all 64**. The duration is 32,768 filtered outputs at 4 MHz and 2,097,152 at 16 MHz. These are simulations of the direct E1 model without protection.

| Drive, dB | 4 MHz complete | 16 MHz complete | 4 MHz SNR, dB | 16 MHz SNR, dB | 4 MHz THD, dB | Rising hits, wide / early |
|---|---:|---:|---:|---:|---:|---:|
| −6 | 64 | 64 | 79.58 | 80.15 | −103.47 | 4 / 3 |
| −5 | 64 | 64 | 80.42 | 80.98 | −103.74 | 4 / 5 |
| −4 | 64 | 64 | 81.25 | 81.77 | −103.92 | 4 / 3 |
| −3 | 48 | 48 | — | — | — | 3 / 3 |
| −2 | 32 | 48 | — | — | — | 2 / 0 |
| −1 | 32 | 32 | — | — | — | 0 / 0 |
| 0 | 0 | 0 | — | — | — | 0 / 0 |

SNR and THD columns use the wide filter. Rising counts use the primary plot origin. Both filters and both origins contribute to the 28 choices. The 272 missing tone trials all hit the simulation guard during startup. The independent study also checked all 1,344 short screen records, including both detunings. Their 345 guard stops have a separate denominator.

The extension keeps the [original five source densities](../phase4/spectra.py) in DAC units and the same nominal full-scale conversion used to set them. It changes the drive in front of those sources. This tests uncertainty in delivered signal level. Changing the converter's gain and re-referring each noise source would be another experiment. This is a sensitivity study prompted by the first results, with no fit to measured targets.

## Which inferences survive missing observations?

The 3.68 MHz sweep uses 678 distinct levels, including the complete horizontal uncertainty grids under both mappings, 0.5 dB zero brackets and the separate −10 to 0 dB peak search. Mapped reading boxes can require drives as high as +2.4 dB. Reuse the 239 levels already measured, and simulate **439 additional levels** with 16 seeds and four phases each. Of 43,392 attempts, 2,610 stopped and 622 levels had all 64 completions. The same draws across levels make the zero-input maximum independent of the chosen drive label. We kept the same 999 null replicates, worst-phase test and whole-seed resampling procedure.

* **Sampled grid.** Twelve comparisons missed. Sixteen were incomplete. All 28 unrestricted peak searches remain incomplete. These 28 *include* the original four synthetic rows. Combining them with the 28 deterministic rows gives 56 distinct comparisons.
* **Missing peak sites matter.** The observed-only maximum is at −2.7 dB. At −2.6 dB exactly one phase stopped in every seed. Without taking a single new spectral value on faith, bound each possible median by replacing every missing number with the lowest and highest rank in turn. Even the low endpoint at −2.6 dB beats the highest possible value at any site through −2.7 dB. Holding the recorded zero brackets fixed, this forces a span of at least 83.4 dB wide or 83.9 dB early, outside the 77.70–81.67 dB reading range.
* **Why that is a conditional exclusion.** The rank argument keeps every completed observation and its weight. A changed physical model could change the completed observations too. Even under arbitrary filling of the missing values, no tested synthetic setting reaches seven rising boxes. A mathematical completion does not recover a stopped waveform.

The [independent review](phase-iv-review-grid.md) lists bounds, broken controls and what would overturn this assessment. No actual power spectrum, distortion law, clipping behavior or calibrated chip prediction follows from these hypotheses.

## Rebuild after the primary spectrum batches

~~~sh
python -m phase4.scale_tones --jobs 1
python -m phase4.scale_levels --jobs 1
python -m phase4.scale_score
python -m phase4.scale_tones verify
python -m phase4.review_grid
~~~

[Running the primary batches and checking hashes](reproduction.md#phase-iv) · [Local result index](phase-iv-data.md)

The new [scorer](../phase4/scale_score.py) rejects missing or reordered case keys and requires exact agreement on the original −4 dB rows. We used five processes for the additional tones and four for the [additional levels](../phase4/scale_levels.py). These jobs took about 422 and 391 seconds respectively. The Make recipe defaults to a single worker. On a sufficiently large machine increase `JOBS4` to parallelize these two batches.
