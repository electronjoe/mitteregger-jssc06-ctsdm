# Numerical regression checks

A digest can identify the outputs of a run. To find out whether the run still gives the same answers, [compare_results.py](../tools/compare_results.py) checks numerical values against a separate reference. The [independent review](../reviews/2026-12-13-a04a3a0.md) reported agreement between macOS arm64 and Linux x86-64 on trial outcomes despite many file-level differences.

## Compare a rebuild

From a checkout with the dependencies installed, run

```sh
make reproduce
make compare
```

The second command checks files already in `results/`. Running it on an untouched checkout compares the archived data with itself. The script resolves the requested revision once and reads the reference files with `git show`. To compare against the original reviewed revision, use `python tools/compare_results.py --ref a04a3a0` in a clone containing that commit.

For a source export without Git history, preserve a copy of the original results before rebuilding. For example, starting with no `reference-results/` directory, run

```sh
cp -R results reference-results
make reproduce
python tools/compare_results.py --extensions --directory reference-results
```

Use `--results DIR` to point to a different rebuilt directory. A discrepancy gives a nonzero exit status and identifies the first failing file and field. CSV row numbers start at one after the header. JSON array indices start at zero.

## Replay the short cases

On a fresh checkout, run

```sh
make .build/kernel.so
python tools/compare_results.py --smoke
```

This runs five zero-phase cases in memory and reads `delay.csv` and `headroom.csv` from the checked-out results. After regenerating files, use `--smoke --ref HEAD` to keep the archived reference. All five runs start at −4 dB relative to the largest DAC code and include 4,096 settling clocks.

* At 4 MHz and half-clock delay, check the direct and retuned paired designs and the deletion of the direct term. The two corrected runs each retain 32,768 codes. The deletion reaches the guard after 29 clocks. The checks cover the pole radius, state peaks, counters, outcome and available band metrics.
* At 4 and 16 MHz, run the direct model for 529,408 clocks each and measure 32,768 outputs through the wide decimation filter. The full comparison also checks the 2,097,152-output record at 16 MHz.

The [regression unit tests](../tests/test_regression.py) change known values in small fixtures to check failure reporting. They can run before any outputs exist.

## What must agree

The default **Make target** passes `--extensions` and checks **12,428 rows in 32 CSV files and 13 JSON records**. It covers the original grid plus the post-review phase, delay, stop, low-input, retuning, clock, RC and amplitude tables, the gain and RC certificates, reading checks, derived summary and display statistics. The original reviewed revision predates those files. To compare only the common baseline use `python tools/compare_results.py --ref a04a3a0` (6,685 rows in 18 CSV files and six JSON records). Both modes cover the 987 original delay trials, 216 amplitude trials, 4,800 spectral buckets, spectra and period tests, alias, masks, headroom, recovery and the two model baselines.

In addition, the extended comparison requires exact text agreement on ten files. These are the original proof record, the seven Phase III records, the coverage CSV and the [certificate index](../results/certificates.json). The DC file includes finite-grid event classifications. If only those differ, separate the numerical issue from the mathematical classification with `python -m formal.dc_ranges --check` on a checkout with the saved file. `make phase3-check` replays all Phase III proofs and excludes the grid. None of the floating-point tolerances below apply to theorem bounds.

The human-facing comparison and model parameter tables, rendered figures and environment manifest are outside this numerical diff. `make check` performs additional consistency checks. `make formal` compares the Phase II proof record separately, so run it **before** rebuilding to check the archived proof record.

| Quantity | Acceptance rule |
|---|---|
| CSV rows, field names, text, missing values, JSON structure, booleans and integer fields | Same order for rows and arrays, same keys for objects, exact values for labels and missing fields |
| Trial settings listed in `EXACT`, counts, status, clocks and repeating-word statistics | Exact, including the prefix and number of repeats at the tested lag |
| Bucket peak, mean and residual power in dBc | Absolute difference ≤ 0.001 dB |
| Other fields ending in `_db` or `_sndr`, ensemble `snr_`, `sndr_`, `thd_`, `delta_` and `vs_no_direct_db_` fields, `dbfs` and tabulated `ntf_` or `stf_` gains at fixed frequencies | Absolute difference ≤ 0.00001 dB |
| Unresolved amplitude rows | Status and blanks must match. Two finite `dbfs` readings below −160 dBFS are treated as indistinguishable |
| ENOB columns | Absolute difference ≤ 0.000001 bit |
| Linear signal, noise and distortion powers | Relative difference ≤ 0.00001, with zero matched exactly |
| Circuit clock period, capacitance and current units | Relative difference ≤ 10⁻⁹ |
| Remaining floating-point values | Absolute **or** relative difference ≤ 10⁻⁹ |

The spectral allowance covers the review's largest reported bucket difference of about 0.0006 dB. The tighter band-metric limit still exceeds the reported cross-platform variation. Relative power checks keep very small nonzero terms visible. An undetectable carrier can leave a numerical residual far below every driven level, so the floor of that diagnostic has its own rule.

These limits test the same deterministic inputs and starting states. Changing the phase or frequency can change the quantizer's trajectory by several dB. The original [phase and offset probes](../results/periodicity.csv) are compared one row at a time. Their spread describes sensitivity to the stimulus and gives no extra allowance for a change at fixed phase. A different math library can also alter a threshold decision and the eventual repeating pattern. If that happens, inspect the first split and the phase sweeps before interpreting a failed comparison as a change in engineering performance.
