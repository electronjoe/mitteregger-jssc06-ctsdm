# Phase IV · Can one scale and filter match the measurements?

**What the two noise checks measure.** The original 0.2 dB calibration compares two evaluations of a linear filter in Python. The added [injection test](../phase4/power.py) drives the production nonlinear C loop for both tones with each of five sources separately and all together. For 4,096 decisions it reconstructs the noise from the first integrator increment, removing the exact sine integral and restoring the average of both half-clock feedback words. The reference fluctuation multiplies that actual average. Both the signed error below 10⁻¹¹ per step and the 0.2 dB power limit must pass.

This tests delivery to the integrator. After quantization the [measured output increments](../results/phase4/spectra_budget.csv) can depart from the linear prediction, particularly at 16 MHz. [Density sensitivity](../results/phase4/density.csv) uses the predicted linear signal gain, measured quiet noise floor, and summed predicted increments. The amplifier, feedback and reference powers scale as the square of their common density multiplier. We assumed the densities in the absence of independent device estimates. The later scoring audits consume shared measurements.

[Local data and rerun commands](phase-iv-data.md) · [Phase IV results](phase-iv-results.md)

**Scope.** This note preserves the primary comparison with one synthetic drive scale. The [supplement](phase-iv-scales.md) adds six more drive levels with the same noise law. Read the two studies together.

[Joint decisions](../results/phase4/spectra_joint.csv) · [Every reading box](phase-iv-data.md#spectra_boxescsv) · [Phase and seed summaries](phase-iv-data.md#spectra_groupscsv) · [Conditional noise budget](../results/phase4/spectra_budget.csv)

[The specification](phase-iv-experiments.md#measurement-and-noise) compares Figs. 15–17 and Table I on p. 2647 of [Mitteregger et al., JSSC 2006](https://doi.org/10.1109/JSSC.2006.884332). The only measurements used here are the previously published [sparse readings](../data/anchors.csv) and [headline ratios](performance.md). The new records are simulations. All targets and the prior −4 dB operating point were known beforehand.

## Which quiet cases meet the tone targets?

Only three of seven assumed full scales let all four phases complete **both** nominal tones. None of the six resulting scale and FIR combinations reaches a rounding window. These are four-phase medians in dB. A pair of values gives the wide and early FIR results, in that order.

| Peak relative to outer code | 4 MHz SNR | 16 MHz SNR | 4 MHz THD | 4 MHz SNDR |
|---|---|---|---|---|
| −6 dB | 86.31 / 87.55 | 87.75 / 89.44 | −102.50 / −105.34 | 86.23 / 87.48 |
| −5 dB | 114.52 / 114.54 | 88.34 / 88.72 | −96.09 / −96.31 | 88.82 / 92.50 |
| −4 dB | 88.31 / 89.94 | 90.71 / 91.68 | −101.37 / −106.10 | 88.00 / 89.84 |
| Measured target | 76 | 76 | −78 | 74 |

Across all nine guard and harmonic-order choices, the lowest 4 and 16 MHz median SNRs among these complete settings were 86.28 and 87.75 dB. The closest median 4 MHz THD was −96.09 dB. At −3, −2, −1 and 0 dB, respectively, only 3, 2, 2 and 0 of four starts completed at 4 MHz, and 3, 3, 2 and 0 at 16 MHz. We withhold the affected medians.

**A high SNR can be misleading.** At −5 dB and 4 MHz, phases π and 3π/2 end in 160-clock code patterns. Their wide-FIR SNRs exceed 137 dB because the harmonic masks capture most residual power. The corresponding SNDRs are 96.17 and 80.50 dB. The last case contributes a THD of −80.50 dB, over 56 dB above its noise floor. With 32 starts at −4 dB the wide-FIR SNR/SNDR medians are 88.546/88.241 dB, repeating the earlier screen. Increasing 16 MHz record length while also changing phase count would mix two effects.

Of 1,344 screen records, 343 reached the guard. Of 56 confirmations, 17 reached it, and 30 of 39 completed records have a repeating suffix. The 2,712 distinct quiet level records include 163 stops and 303 additional wide-FIR carrier failures. At −92 dB every quadrature fails the gain test. At −90 dB two pass while two fail. Even with no applied tone, changing only the previous word from idle to +1/15 changes the observed terminal code period from 28 to 2. Across all 28 scale, mapping and filter combinations, no available four-phase median enters any of the seven rising boxes. No adjacent pair brackets an SNR zero with complete gain checks. No defensible quiet dynamic range follows from these records.

## What changes with five synthetic noise sources?

All 128 confirmation records completed with no detected repeating suffix. At the one synthetic full-scale mapping tested, both filters miss all three independent tone targets. Values in brackets are 95% whole-seed bootstrap intervals in dB.

| Filter | 4 MHz SNR | 16 MHz SNR | 4 MHz THD |
|---|---|---|---|
| Wide | 81.25 [81.22, 81.26] | 81.772 [81.769, 81.774] | −103.92 [−104.44, −103.66] |
| Early | 81.74 [81.72, 81.76] | 82.244 [82.243, 82.248] | −104.95 [−105.38, −104.65] |

At 3.68 MHz the primary mapping intersects **four of seven** rising reading boxes with the wide FIR and **three of seven** with the early FIR. The coarse and refined grids agree on the counts. The peak-informed −3.2 dB mapping intersects none. All 77 rising sites per mapping have complete synthetic medians and pass the matched 1% detection test with worst rank 0.001. On the primary wide setting the SNR slope is 0.9965 dB/dB [0.9958, 0.9972]. The fitted carrier slope is 1.0001 and the output-noise slope is 0.0039. These assumptions produce little compression or noise growth. Marker 8 and 9 centers give 78.95 and 80.18 dB against 40.3 and 27.6 dB. On the alternate mapping, 37 and 336 of the respective 704 attempts stop and no complete median lies inside either box.

**Which endpoint defines the span?** The synthetic zero is −86.168 dB for wide and −86.725 dB for early relative to DAC peak. Ending at the plotted seventh marker with the primary mapping gives plausible spans of 78.97 and 79.53 dB. Instead, the highest fully observed median in the dense search occurs at −2.7 dB for each filter. This gives **83.47 [83.45, 83.50] dB** and **84.03 [83.98, 84.07] dB**, both above the reading interval. There are 1,074 stops among 15,296 synthetic level records. Only 69 of the 101 candidate peak locations have all 64 trials, and the first gap occurs at −3.4 dB. As a sensitivity check, ending the search before that gap gives a peak at −3.5 dB and spans of 82.67 and 83.23 dB.

The `sampled_joint` comparison misses in all four synthetic scenarios. The full `joint` decision remains **incomplete** wherever a required record or any peak-search location is missing. The bootstrap intervals condition on the observed sites and cannot fill those gaps.

**Single-source penalties can double count a change in code behavior.** At 16 MHz with 32,768 outputs and the wide FIR, the joint increase in normalized noise power is $1.333 \times 10^{-9}$. Summing the five increases individually overshoots that by $2.61 \times 10^{-10}$ (95% interval $[2.52,2.70] \times 10^{-10}$). Each source can independently disrupt quiet repeating codes. The joint-minus-sum difference is much smaller and positive at 4 MHz, $8.23 \times 10^{-12}$. This experiment cannot uniquely allocate chip noise among physical sources.

## Scope and rerun

From the repository root after installing [the pinned requirements](../requirements.txt), use a C11 compiler, Python, NumPy and SciPy. BLAS and FFT work use one thread.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
make .build/kernel.so
python -m phase4.spectra check
python -m phase4.spectra benchmark
python -m phase4.spectra reproduce
python -m phase4.spectra verify
python -m phase4.spectra spot
```

The `reproduce` command repeats the controls and runs every primary batch. Individual batch names are `confirm`, `preload`, `screen`, `levels`, `sensitivity`, `noisy_screen`, `noisy`, `null` and `noisy_levels`. Once they are present use `python -m phase4.spectra score` to rebuild summaries, event examples and the noise budget. `verify` audits saved records. `spot` repeats selected short and long trajectories and compares the saved measurements. The [implementation](../phase4/spectra.py) compiles [the C loop](../phase4/spectra.c) with contraction off. It retains signed odd word numerators in memory, generates noisy forcing in chunks or reuses one draw table per phase and seed, and performs both FIR convolutions by overlap-save. No raw captures need to be downloaded.

[Short examples](phase-iv-data.md#spectra_eventscsv) contain the sampled drive, previous and current words, decision state, independently integrated half-clock state and next state. For another clock interval, including a failure, run

```sh
python -m phase4.spectra trace --case confirm-00052 --start 0 --end 35
```

### Model and records

* All case IDs refer to this Phase IV run of the [published E1 decimal model](../formal/ctsdm_bound.py), direct summer, nominal timing and RC, no protection, abrupt sine onset, initially zero states and idle feedback. [Preload controls](phase-iv-data.md#spectra_preloadcsv) separately use previous word +1/15. Feedback switches at half a clock. Decision zero precedes integration, and exact ties go up. There is no hardware clipping model. Flash excursions count decisions with $|v|>16/15$. A guard stops the record after the first update with $\max_j |x_j|>32$. Nonfinite states have a separate flag.
* `phase` is $i$ in $2\pi i/32$, `hz` is the applied frequency and `n` the output length. `first` and `nearest_at` count from decision zero. `nearest_cut` is a floating-point distance within the ladder after the initial decision. It gives no interval guarantee. `clocks` counts completed updates including startup and margins. `period` is the shortest lag 1–4096 with at least 4,096 equal terminal word pairs. `prefix` counts retained raw words preceding that suffix. Repeated digital outputs do not prove periodic state.
* The [screen](phase-iv-data.md#spectra_screencsv) covers 32 phases, both tones and offsets 0 and ±13 kHz at each integer scale −6 through 0 dB with 32,768 outputs. The [confirmations](phase-iv-data.md#spectra_confirmcsv) use quadrature phases $i=0,8,16,24$ and 32,768 or 2,097,152 outputs at nominal 4 or 16 MHz respectively. The nominal 4 MHz quadratures intentionally duplicate a screen subset. The raw record always spans the same duration with 16 times as many samples, including **33,554,432** retained raw clocks for the long 16 MHz FFT.
* Discard 4,096 raw clocks at 640 MS/s. The [two surrogate FIRs](performance.md) center their first retained output there and use full margins, including 1,024 extra raw clocks at the end. The inferred rate is 40 MS/s. Apply the [same Kaiser-17 protocol](metrology.md) at each port, including mean removal and a 20 MHz band. Sum linear powers in disjoint ±6-bin masks around the carrier and distinct H2–H5 after DC exclusion. For the long output FFT, 19.0735 Hz spacing corresponds to 45.2266 Hz effective noise bandwidth. H5 at 4 MHz reaches output Nyquist, where its amplitude depends on phase. At 16 MHz, H2 and H3 fold together, H4 overlaps the carrier and H5 reaches DC. Raw 16 MHz has no in-band H2–H5 and blank THD.
* `carrier` in dB uses a unit-peak sine reference. Linear carrier power is $10^{\mathrm{carrier}/10}/2$. Subtract SNR in dB before conversion to get the noise power. `projection` is the signed fitted peak along the expected signal phase. `gain_ok` requires both the FFT and independent unweighted DC-plus-quadratures fit within 3 dB of commanded peak. Failure leaves the raw ratios as diagnostics only. Blank summary medians denote missing phases, failed gain checks or undefined metrics. We never pool the surviving subset into a required median.

[Line and sideband probes](phase-iv-data.md#spectra_confirm_linescsv) give individual bin powers and integrated neighborhoods in dBc relative to integrated signal. For 16 MHz they include the 4 MHz spur location and both signs of the selected offset frequencies. [Mask sweeps](phase-iv-data.md#spectra_confirm_maskscsv) vary guards 6/8/12 and highest orders 3/5/9. Companion files hold [synthetic seed-zero probes](phase-iv-data.md#spectra_noisy_linescsv) and [mask sweeps for all confirmation seeds](phase-iv-data.md#spectra_noisy_maskscsv). A matching aggregate ratio would leave spectral shape unresolved.

### Comparisons and detectability

The pin-to-code conversion would be $g_{\rm in}V_{\rm peak}/I_{\rm DAC1,peak}$ with the actual transformer loss included in $V_{\rm peak}$. No two-level calibration, loss, source distortion or measured device noise spectra were available here. In the [quiet sweep](phase-iv-data.md#spectra_levelscsv), plotted level $x$ maps to $L_{\rm DAC}=L_{\rm FS}+x-x_{\rm FS,plot}$ in dB. Use both $x_{\rm FS,plot}=0$ and the peak-informed $-3.2$ dB. Reuse identical physical input cases across scenarios. At 3.68 MHz each of nine boxes has a center and two horizontal endpoints, then the full 0.1 dB grid. `inside` counts horizontal sites with an available SNR median inside the vertical interval. `coarse` restricts this count to the three initial sites. A single box needs at least one hit. Markers 8 and 9 are separate overload diagnostics.

[Scoring](../phase4/spectra_score.py) uses medians and P10/P90 over phases in dB, then the median of each statistic over seeds. Bracket the first rising SNR zero with adjacent complete 0.5 dB pairs on −102 to −70 dB for quiet and −93 to −81 dB for synthetic forcing, then interpolate linearly. Compare to the highest available four-phase median on the −10 to 0 dB DAC grid at 0.1 dB spacing. This peak depends on the grid and startup. We also report the span to the **fixed** seventh marker separately. The upper zero is unknown. The `center_slope`, `carrier_slope` and `noise_slope` fields are separate straight-line fits versus drive at the seven rising centers, so gain compression and changing output-noise power can be inspected separately.

For deterministic sequences no defensible null ensemble is available. Even a numerically resolved carrier cannot certify a 1% false-alarm rate. For [synthetic levels](phase-iv-data.md#spectra_noisy_levelscsv), the matched statistic is the minimum signed projection over the four quadratures. Rotate the sine fit to the predicted phase using the independently evaluated unity-gain STF and elapsed startup. A large positive statistic requires **all four** rotations to agree. Common draws within seed and phase make every zero-input level exactly the same experiment. Each of [999 independent null replicates](phase-iv-data.md#spectra_nullcsv) therefore requires four trajectories and takes the largest statistic over raw and both filtered outputs. There is one frozen 3.68 MHz frequency. The conservative rank is $(1+\#\{M_{\rm null}\ge t\})/1000$. We require every confirmation seed to pass at 1%, using the worst rank. Under the global zero-input null this conjunction is contained in a rejection for any one preselected seed. This calibration only covers this search and noise law.

The independent tone screens use ±0.5 dB around 76 dB SNR at each tone and −78 dB THD at 4 MHz. The 74 dB SNDR and 12 ENOB checks are dependent. A joint pass also requires all seven rising boxes, no unresolved or stopped required records, a detected rising zero and 77.70–81.67 dB to the sampled peak. A failed or unavailable required record cannot yield a joint pass. The 95% percentile intervals use 4,096 bootstrap resamples of whole seeds, preserving phases and the same seed indices across levels and filters. Peak searches in those intervals use the same set of fully observed sites. The intervals describe simulated noise variation only. Reading uncertainty, model uncertainty and deterministic phase spread are separate.

### Synthetic inputs and folding

The only stochastic scale is −4 dB. It reuses the previous operating point. At 0.8 V differential peak, assume 1 kΩ effective differential input resistance and 1.2679 mA peak DAC1 current. Take independent one-sided white densities on the raw clock grid.

| Source | Assumption | Injection |
|---|---|---|
| Input resistor | $\sqrt{4k_B(300\,\mathrm K)(1000\,\Omega)}$ V/√Hz | Input-referred |
| Amplifier | 5 nV/√Hz | Input-referred |
| DAC1 | 5 pA/√Hz | Additive first-stage feedback current |
| Reference | 10 nV/√Hz divided by 1.2 V | Fractional DAC1 gain |
| Generator | 50 Ω Johnson noise at 300 K | Input-referred |

Convert absolute voltage densities to normalized units by dividing by 1.2679 V and current by 1.2679 mA. Multiply each density by $\sqrt{640\,\mathrm{MHz}/2}$ for an independent Gaussian sample held over one clock. The reference sample multiplies the actual previous and new DAC1 words during the respective half-clocks. No fitted floor or target-SNR dither is included. These are explicit engineering assumptions. The model omits measured bandwidths, colored correlations, second-DAC noise, settling, nonlinearity and timing errors.

NumPy PCG64 uses seed input `[6402006, family, seed, phase]`. Family 0 is for checks, 1 for 16 confirmation seeds 0–15, and 2 for null seeds 0–998. The bootstrap uses `[6402006, 3]`. Family 4, seed 0 supplies a separate [synthetic screen](phase-iv-data.md#spectra_noisy_screencsv) with one fresh set of draws per phase and all three offsets. It carries no seed interval. Noise channels are in table order. Reuse exactly the same underlying draws across levels, tones and source subsets for paired comparisons. [Single and joint short trials](phase-iv-data.md#spectra_sensitivitycsv) use 32,768 outputs. [Full-length stochastic confirmations](phase-iv-data.md#spectra_noisycsv) use the original two lengths.

[Linear budget code](../phase4/spectra_noise.py) uses unit quantizer gain and separates DAC1 error applied before and after the half-clock edge. Let $H_a,H_b$ denote the corresponding two output impulse transforms. Additive noise sees $|H_a+H_b|^2$. Reference noise sees

$$
\langle y_{n-1}^2\rangle |H_a|^2+\langle y_n^2\rangle |H_b|^2+
2\langle y_{n-1}y_n\rangle\Re(H_aH_b^*).
$$

The averages use matched quiet words as an exogenous multiplier. This approximates reference modulation. For each source, apply the FIR power response, fold all raw frequency bins to the output rate, then exclude DC, signal and harmonic masks. The raw comparison simply restricts the band. The finite window's convolution is omitted in this linear estimate. The matched nonlinear simulations retain it. Power deltas compare mean linear noise power with the matched quiet mean. `interaction` subtracts the sum of single-source deltas from the joint delta. It can reflect finite draws, changes in quantization and other interactions. A signed delta is never clipped to zero.

## Controls and limits

[Regression checks](../phase4/spectra_checks.py) match every word of four 529,408-clock controls against the earlier C engine. The two FIR implementations agree within $4 \times 10^{-15}$ in the initial four zero-phase comparisons. A separate smoke check uses multiple phases with a $10^{-12}$ tolerance. Very deep nulls are sensitive to the numerical path. Meter agreement uses $10^{-6}$ dB except for ratios below −140 dB, where it allows 0.001 dB. Both engines share the reconstructed coefficients and state propagator.

A second calculation splits the first 64 noisy clocks into half-clock flows. Maximum one-step state disagreement is $1.11 \times 10^{-15}$, rising to $5.11 \times 10^{-4}$ when the reference sign is deliberately reversed. Unit-white-noise injection into linear fixtures differs from expected raw/wide/early noise power by −0.00069, +0.00165 and +0.00283 dB. Midpoint integration with 4, 8 and 16 steps per half-clock gives maximum power errors of 0.000078, 0.0000194 and 0.00000485 dB against exact current integrals. The 0.2 dB gate applies to these linear tests. Single-source differences in a closed nonlinear loop need not agree within it.

Across the 4,126 quiet records, 16,384 synthetic records and 3,996 null trajectories, overlapping batches intentionally repeat some inputs. Initial wall times were 106 s for confirmations, 43 s for the quiet screen, 109 s for the quiet level grid and under 1 s for preloads. Synthetic runs took 61 s for the paired sensitivity study, 15 s for the screen, 397 s for long and short confirmations, 643 s for the level grid and 326 s for the null ensemble. Two independent batches ran concurrently. Their times sum to approximately 28 minutes before scoring and checks. The long-record process peaked near 1.10 GiB and the level process below 0.19 GiB. A prior packed-FFT timing trial took 4.6 s and 1.04 GiB for a 16 MHz record including both filters. Rebuild times vary.

The records are finite double-precision trajectories. Different math libraries can alter a near-threshold decision, a periodic suffix and the spectrum. The tests expose these changes. Only compact event windows are retained. Regenerate other trajectories by case ID. No promoted device model, measured decimator, timing perturbations or physical process corners enter these calculations. The 24 stochastic combinations at the other six input scales, two plot mappings and two filters remain untested.

**How to disprove the result.** Recover a complete four-phase nominal run of the same E1 equations, reset, record lengths, scale and FIR with both SNR medians inside 75.5–76.5 dB and 4 MHz THD inside −78.5 to −77.5 dB. Check the first differing word against the event traces, then independently sum the disjoint spectral masks. This would overturn the negative tone result for that setting. Calibrated differential input levels, raw codes and the actual decimator would instead test the choice of model and its relationship to the chip.
