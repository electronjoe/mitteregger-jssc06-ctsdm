# Phase IV supplement · Synthetic noise at six additional drive levels

[Local data and rerun commands](phase-iv-data.md) · [Phase IV results](phase-iv-results.md)

[Nominal confirmations](phase-iv-data.md#scale_tonescsv) · [Phase and offset screen](phase-iv-data.md#scale_tones_screencsv) · [Mask variations](phase-iv-data.md#scale_tones_maskscsv) · [Harmonics and sidebands](phase-iv-data.md#scale_tones_linescsv)

This exploratory extension follows the [primary review](phase-iv-review-spectra.md). We kept the [−4 dB confirmations](phase-iv-data.md#spectra_noisycsv) and [screen](phase-iv-data.md#spectra_noisy_screencsv) and simulated the six other [drive scenarios](phase-iv-experiments.md#measurement-and-noise). The published targets in Figs. 15–16 and Table I on p. 2647 of [Mitteregger et al.](https://doi.org/10.1109/JSSC.2006.884332) were known. The primary review covered the original records only. The [combined comparison](../results/phase4/spectra_ext_joint.csv) treats the seven scales separately.

## Which starts reached the requested duration?

Each cell gives completed starts over attempted starts. A nominal confirmation requires all 16 seeds and four phases per tone. Each short screen column pools **counts** at the center and both ±13 kHz offsets, each with 32 phases and one separate seed. Screen starts cannot replace missing confirmations.

| Peak relative to DAC1, dB | 4 MHz confirmation | 16 MHz confirmation | 4 MHz screen | 16 MHz screen |
|---:|---:|---:|---:|---:|
| −6 | 64/64 | 64/64 | 96/96 | 96/96 |
| −5 | 64/64 | 64/64 | 96/96 | 96/96 |
| −4 (original) | 64/64 | 64/64 | 96/96 | 96/96 |
| −3 | 48/64 | 48/64 | 87/96 | 88/96 |
| −2 | 32/64 | 48/64 | 66/96 | 71/96 |
| −1 | 32/64 | 32/64 | 57/96 | 54/96 |
| 0 | 0/64 | 0/64 | 0/96 | 0/96 |

The state guard stopped **272 of 768** additional confirmations and **345 of 1,152** additional screens. It stops at the first update with maximum absolute state above 32 and leaves all spectral estimates blank. No run stopped for nonfinite arithmetic. All 1,303 completed new records passed the gain check on every port. None had a detected repeating suffix. A flash excursion alone does not halt the simulation.

**All nominal stops occurred during startup.** Across seven scales, each of 896 confirmation outcomes agreed with the [quiet run](phase-iv-data.md#spectra_confirmcsv) at the same drive, frequency and phase. The 17 quiet starts that stopped also stopped for each of 16 noise seeds. The last such stop occurred after 1,678 updates in `scale_tones-00644`, within the 4,096 clocks discarded before analysis. This agreement concerns completion status only.

Of 1,344 paired [short screens](phase-iv-data.md#spectra_screencsv), 999 completed in both runs and 343 stopped in both. Two quiet completions became guard stops with synthetic noise at −2 dB and phase π/4. At 16.000 and 16.013 MHz, `scale_tones_screen-00676` and `scale_tones_screen-00740` each stopped after 24 updates. The matched quiet cases are `screen-01060` and `screen-01124`. A single screen seed cannot estimate a failure probability.

## What changed?

Only the commanded sine peak changes. The [five source densities and injection rules](phase-iv-spectra.md#synthetic-inputs-and-folding) stay fixed in DAC units. For a full-scale assumption $L$ dB the sinusoid has normalized peak $10^{L/20}$. Under the original 1 kΩ and 1.2679 mA conversion its equivalent differential peak is $0.8\times 10^{(L+4)/20}$ V. This probes sensitivity to drive. It does not recalibrate the unknown pin gain, noise densities, transformer or chip full scale.

The [runner](../phase4/scale_tones.py) calls the original [record_case](../phase4/spectra.py) on direct E1 with idle reset, abrupt onset, a half-clock feedback edge and no protection. It uses PCG64 input `[6402006, family, seed, phase]`, family 1 for nominal tones and family 4 for screens. The seeds are 0–15 and 0 respectively. Drive and frequency are absent from the seed, so matched trials share every underlying draw up to the shorter length. The reference noise still multiplies the actual DAC words. Records from different drive levels are paired.

Confirmations use phases 0, π/2, π and 3π/2, with 32,768 and 2,097,152 output samples at 4 and 16 MHz. Screens use 32,768 outputs throughout. The [original meter](phase-iv-spectra.md#model-and-records) evaluates the 640 MS/s raw words and both 40 MS/s FIR outputs. It retains the same Kaiser window, 20 MHz band and ±6 bins around each distinct H1–H5 and DC. The 13,392 mask rows cover all completed confirmations, three ports and nine guard/order choices. The 993 detailed rows cover completed seed-zero confirmations only. They flag folded harmonics, the 4 MHz H5 at output Nyquist and the 16 MHz sideband probes.

## Reproduce and challenge

From the repository root with [pinned Python packages](../requirements.txt) and a C11 compiler, run

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
make .build/kernel.so
python -m phase4.scale_tones --jobs 5
python -m phase4.scale_tones verify
python -m phase4.scale_tones spot
```

The default is one worker. Select `tones` or `screen` to rerun a single batch. Budget about 1.1 GiB per long-record worker plus the coordinator. Five concurrent workers took about 422 seconds (386.5 for confirmations, 34.7 for screens, plus launch time) on this run. Each worker exits after 32 records to bound retained memory. Output order is ascending supplemental drive, then the parent trial order within each drive. The original records stay separate.

`verify` checks identities, lengths, missing fields at stops, Parseval, mask coverage, harmonic folding and the SNDR power sum with a $2\times10^{-7}$ dB CSV tolerance. In the supplementary records the maximum relative Parseval discrepancy was $3.04\times10^{-13}$. The largest carrier disagreement between the windowed FFT and the unweighted sine fit was $3.087\times10^{-5}$ dB. `spot` repeats selected controls at −4 dB and new short, long, guard and detuned records. It checks discrete outcomes exactly and spectral ratios to $10^{-5}$ dB.

**Falsifier.** A replay of a reported guard that completes with the same forcing and update order would change the table. Check the first differing word, previous DAC code and predecision state before reinterpreting any spectral discrepancy. The smallest recorded noninitial cut distance among the completed supplemental cases was $1.40\times10^{-12}$ in `scale_tones-00082` at clock 2,352,726. Double-precision trajectories can depend on math libraries. The counts describe finite simulations under one assumed noise law. They give no proof of boundedness and no estimate of chip yield.
