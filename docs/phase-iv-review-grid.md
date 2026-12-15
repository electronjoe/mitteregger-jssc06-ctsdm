# Scoring audit of the seven synthetic drive assumptions

This review recomputes scores from shared line powers and tables. It does not independently generate the bitstreams or measure their spectra.

**Prerequisites.** Run `make phase4-reproduce` first. The detailed tables used below are generated locally and omitted from Git. [Record guide](phase-iv-data.md)

[Local data and rerun commands](phase-iv-data.md) · [Phase IV results](phase-iv-results.md)

**A stopped trial can hide a higher peak.** The highest fully observed 3.68 MHz median occurs at −2.7 dB. A neighboring level, −2.6 dB, loses exactly one of the four phases for every seed. The surviving observations force its median above every earlier candidate, even if every missing value could be chosen freely.

**All 28 [full comparisons](../results/phase4/spectra_ext_joint.csv) remain incomplete.** When scoring the peak only at fully observed levels, 12 comparisons miss and 16 remain incomplete.

Run `python -m phase4.review_grid` from the repository root using Python and [NumPy](../requirements.txt). The [review code](../phase4/review_grid.py) reads only locally generated simulation tables and public inputs. It shares the simulated observations, [sparse readings](../data/anchors.csv), scoring rules and paired resampling plan with [the study](phase-iv-spectra.md). It imports neither simulator nor scorer. The extra challenges below were developed with the primary results visible. Targets refer to Mitteregger et al., [JSSC 2006](https://doi.org/10.1109/JSSC.2006.884332), p. 2647, Figs. 15–17.

## How much could the missing phases change?

For each 0.1 dB candidate from −10 through 0 dB, replace unavailable SNRs by negative infinity to find a lower bound and positive infinity for an upper bound. Keep each completed observation fixed. Take the median over phases and then the median over seeds in each case. Both operations preserve ordering. For example, if the surviving SNRs in a seed are $a\le b\le c$, its four-phase median must lie in $[(a+b)/2,(b+c)/2]$. These limits only bound hypothetical completions. They supply no usable spectrum for a stopped run. The table rounds the SNR bounds outward to 0.00001 dB.

| FIR | Highest upper bound through −2.7 dB | SNR bounds at −2.6 dB | Rising zero bracket | Minimum possible span |
|---|---:|---:|---:|---:|
| Wide | 82.22991 dB | 82.28939–82.33548 dB | −86.5 to −86.0 dB | 83.4 dB |
| Early | 82.71756 dB | 82.75842–82.79872 dB | −87.0 to −86.5 dB | 83.9 dB |

The latest zero in each bracket and earliest possible maximizer give these conservative spans. Both exceed the 81.67 dB reading limit for the sampled peak convention. Of 101 peak sites, 69 have complete observations. At −2.5 dB, two phases per seed stop, so the same method gives no finite bound on that median. No upper SNR zero follows. The bounds sharpen the [whole-site sensitivity check](phase-iv-review-spectra.md) by retaining each available phase.

Applying the same bounds to all eleven horizontal sites in each rising reading box permits **at most five of seven boxes** in any of the 28 scenarios. Five actual hits occur at −5 dB with plot origin 0 dB and the early FIR. The other plot origin, −3.2 dB, permits at most three. The two overload markers are separate diagnostics.

## Do alternative harmonic masks rescue the tones?

Only the −6, −5 and −4 dB drives completed both nominal tones at all 16 seeds and four phases. Across both FIRs and all nine choices of guard and harmonic order, even choosing a separate mask for each metric gives minimum 4 and 16 MHz SNRs of 79.570 and 80.153 dB and a maximum 4 MHz THD of −101.068 dB. These miss the nearest rounding limits of 76.5, 76.5 and −78.5 dB. This comparison uses 32,768 output samples at 4 MHz and 2,097,152 at 16 MHz.

The 16 MHz SNR alone excludes a match under hypothetical completions at −3 and −2 dB with the primary masks. Its lower bounds exceed 82.53 and 83.22 dB respectively across both FIRs. At −1 and 0 dB the missing phases preclude this argument. In the official comparison, all four of these drives remain incomplete.

## Coverage and controls

| Shared synthetic records | Complete | Guard stops |
|---|---:|---:|
| Short screen at the nominal tones and ±13 kHz | 999 | 345 |
| Nominal tone confirmations | 624 | 272 |
| 3.68 MHz sweep, 678 distinct levels | 40,782 | 2,610 |

The assumed nominal drives range from −6 through 0 dB relative to the outer code. The translated reading boxes extend as high as +2.4 dB. Each drive uses the same normalized noise law. Shared cases count once here even when several comparisons use them. The review checks 16,848 harmonic masks and 1,245 seed-zero probes, including sums of distinct integrated harmonics and whether changing harmonic order leaves SNDR unchanged.

The review reconstructs case keys and clocks, checks guard censoring and power identities, and recalculates all 2,202 [port summaries](phase-iv-data.md#spectra_ext_groupscsv) and 252 [reading boxes](phase-iv-data.md#spectra_ext_boxescsv). It checks phase quantiles, medians, zero interpolation, peak and prefix searches, slopes and 4,096 paired whole-seed resamples using PCG64 input `[6402006, 3]`. Comparisons allow 0.0000002 dB for tabulated ratios and 0.00051 Hz for rounded probe bin frequencies. Stopped records cannot contribute to an official median.

The [999 null replicates](phase-iv-data.md#spectra_nullcsv) each contain four quadratures. The reviewer takes the smallest signed projection over phases for each port, then the largest of those three values. Each seed’s rank includes all null maxima at least as large as its own phase minimum, plus one, divided by 1,000. Every seed must reach 0.010 or less. Reusing this distribution at every 3.68 MHz level requires common draws across levels and a fixed DAC-normalized noise law. Under zero drive the level choice then leaves every trajectory unchanged. This argument would require a new check if the noise densities changed with drive.

All 622 complete levels pass at every port. The smallest signed projection across them is $7.0743\times10^{-6}$. It exceeds the largest null maximum, $3.2155\times10^{-7}$, giving the minimum rank of 0.001. The wider diagnostic search from −102 through −70 dB at 0.5 dB spacing yields the same sole sign reversal for each FIR as the scored −93 through −81 dB search.

Reversing one of 64 wide-port projections at −86 dB leaves all spectral powers unchanged and moves the worst rank from 0.001 to 1.000. Replacing it with the ninth-largest null maximum passes at exactly 0.010. Tying the tenth-largest fails at 0.011.

**Limits and falsifier.** The audit checks the tabulated FFT carrier against the 3 dB gain limit and accepts the archived fit flags and signed projections as inputs. It cannot establish the random draws, FFT bins, missing device parameters or hardware performance from summary records. A corrected earlier candidate whose upper median bound reaches the −2.6 dB lower bound would invalidate the strict ordering. A different startup, continuous drive search, physical noise law, or endpoint definition requires a new analysis.
