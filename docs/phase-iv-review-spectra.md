# Scoring audit of Phase IV metrology

This review recomputes scores from shared line powers and tables. It does not independently generate the bitstreams or measure their spectra.

**Prerequisites.** Run `make phase4-reproduce` first. The detailed tables used below are generated locally and omitted from Git. [Record guide](phase-iv-data.md)

[Local data and rerun commands](phase-iv-data.md) · [Phase IV results](phase-iv-results.md)

**The tone misses survive all nine mask choices. All 32 full joint comparisons remain incomplete.** The joint rule requires complete records across the search. A separate calculation below bounds how much the missing peak records could change the result.

Run `python -m phase4.review_spectra` at the repository root with Python and [NumPy](../requirements.txt). The [review](../phase4/review_spectra.py) reads the published CSVs directly. It checks the [protocol](phase-iv-protocol.md) hash of the [sparse readings](../data/anchors.csv) and the [measured targets](../data/claims.csv) for [Mitteregger et al.](https://doi.org/10.1109/JSSC.2006.884332), p. 2647, Figs. 15–17. It shares the simulated records, mask definitions, gain flags and resampling plan with [the study](phase-iv-spectra.md). It uses independent scoring code. The review had access to the results and added the challenges below afterward.

## Could the masks explain the misses?

The audit reconstructs distinct harmonic power from the locally generated integrated line bands for completed quiet cases and synthetic seed zero. It checks the noise-plus-distortion sum and invariance of SNDR to relabeling harmonics for every completed confirmation. The raw 16 MHz harmonics H2–H5 all fall outside 20 MHz. At 40 MS/s only one distinct folded harmonic remains at 8 MHz. Counting H3 again there would raise THD by 3.0103 dB. The audit rejected that injected error, a removed phase, a failed gain check and a detection statistic tied with the tenth-largest null maximum.

Across guards of 6, 8 and 12 bins and highest orders 3, 5 and 9, these are the most favorable **separate** medians across eligible scales and both FIRs. Eligibility requires all four phases at both tones, with 32,768 output samples at 4 MHz and 2,097,152 at 16 MHz. The synthetic median also requires all 16 seeds.

| Direct E1, idle reset | Lowest SNR at either tone | Highest 4 MHz THD |
|---|---:|---:|
| Quiet, −6 through −4 dB | 86.281 dB | −96.089 dB |
| Five synthetic sources, −4 dB | 81.236 dB | −101.893 dB |
| Nearest edge of rounding window | 76.5 dB | −78.5 dB |

The other four quiet scales had guard stops. The synthetic study sampled one scale. Filter choice also changes the sign of the short-record 4 MHz joint-minus-sum [noise power contrast](../results/phase4/spectra_budget.csv). Recombining paired linear powers gives +8.23 × 10⁻¹² wide and −5.20 × 10⁻¹¹ early. At 16 MHz both are negative. These contrasts cannot assign a physical noise contribution to each source.

## Would a single SNR correction rescue the rising sweep?

Recounting all [288 boxes](phase-iv-data.md#spectra_boxescsv) from phase records leaves zero quiet hits on the seven rising markers. For each synthetic marker, let $[m_i,M_i]$ enclose its eleven median SNRs at 0.1 dB spacing, and $[a_i,b_i]$ be its vertical reading interval. Even granting each marker an independent horizontal choice, a common additive SNR correction must belong to every $[a_i-M_i,b_i-m_i]$. If the largest lower endpoint exceeds the smallest upper endpoint, no such correction exists. The gap in all four cases comes from the lower endpoint of marker 2 and upper endpoint of marker 7.

| Plot origin | FIR | Rising boxes hit | Gap in dB | 95% seed interval in dB |
|---:|---|---:|---:|---:|
| 0 dB | Wide | 4/7 | 0.570 | 0.516–0.626 |
| 0 dB | Early | 3/7 | 0.559 | 0.490–0.596 |
| −3.2 dB | Wide | 0/7 | 0.131 | 0.100–0.157 |
| −3.2 dB | Early | 0/7 | 0.094 | 0.059–0.128 |

Each interval uses 4,096 paired resamples of 16 whole seeds with PCG64 input `[6402006, 3]`. Every draw recomputes medians and extrema. All gaps stayed positive. These are conditional percentile intervals. Small changes to the readings or curve shape could erase the smaller gaps. A change in physical gain or noise law can reshape the curve. The constant correction test does not cover such changes.

The minimum projection over the four phases and all seeds at every rising synthetic site exceeds the largest of 999 null maxima. This yields the smallest available conservative rank, 0.001. Its interpretation depends on the common draws across levels, the frozen single frequency and the simulated zero-input law. Deterministic detectability remains unresolved.

## Could missing records change the endpoint verdict?

Only 69 of 101 synthetic peak sites have complete records. Holding the observed medians fixed, the best observed level is −2.7 dB and the first gap is −3.4 dB. **Any assignment to the missing sites** therefore puts a maximizing grid point at or above −3.4 dB. Even allowing the rising zero anywhere in its bracket, the latest it can occur is −86.0 dB wide or −86.5 dB early. The spans are at least **82.6 and 83.1 dB**, respectively, above the 81.67 dB reading limit. This argument uses the sampled peak convention. Ending at marker 7 instead admits the primary spans of 78.97 and 79.53 dB. The upper zero is unknown. The [full verdicts](../results/phase4/spectra_joint.csv) remain incomplete.

**Falsifier and limits.** A complete earlier site with SNR at least as high as the reported maximum, or a different sign bracket under the same records, would require rechecking the span bound. An eligible pair of tone medians inside both SNR windows and a simultaneous 4 MHz THD hit would overturn the tone result. The review checks CSV arithmetic to 0.0000002 dB and paired power contrasts to 10⁻¹⁸ in normalized power. It did not regenerate raw words, repeat the FFT or verify the original chip measurements. Calibrated drive, raw captures and the actual decimator would test how well these model choices apply to the chip.
