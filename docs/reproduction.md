# Reproduction and inspection

Tested on Linux x86-64, CPython 3.12.16, GCC 14.2.0 and GNU Make. Use a clean checkout. The direct and transitive Python dependencies for this environment are pinned in [requirements.txt](../requirements.txt). The full environment and input/output digests are in the [manifest](../results/manifest.json). The source fingerprint hashes the sorted JSON map of SHA-256 values for code, test, protocol and input files. This identifies the computational revision without depending on the future commit ID containing the outputs. The base revision in the manifest is the original assignment commit.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make test smoke
make formal
make phase3-check
make audit
make reproduce
make compare
```

The Makefile fixes the headless plotting backend, OpenBLAS and OpenMP thread counts, and disables compiler contraction in the C11 kernel. The Python rebuild includes Z3 and cvc5. The separate [Lean check](../formal/README.md) uses Lean 4.19.0 and pinned Mathlib. No network calls are required for experiments. Retain the checked-in results for comparisons or delete the generated results and figures in a disposable copy before a full run. Long traces stay in memory. The default build uses no random process except specified seeded experiments and known-answer fixtures.

| Command from the root | Output |
|---|---|
| `make test` | Unit and identity tests plus an independent pure-Python review. Synthetic tones include both nominal record sizes. Does not run full nonlinear records. |
| `make smoke` | Five fresh nonlinear runs against checked-in data, including two filtered 529,408-clock records |
| `make compare` | Compare the rebuilt baseline and post-review experiments with Git HEAD using [numerical tolerances](regression.md). Use `REF=<revision>` for a compatible alternative |
| `make octave` | Check the companion with GNU Octave and the archived or rebuilt ODE baseline |
| `make formal` | Formal regression tests, exact and interval calculations, Z3 obligations, cvc5 replay and proof record comparison |
| `make formal-results` | Recompute the proof record and DC classification figure |
| `make phase3-check` | Verify all seven Phase III records, their assumptions and coverage labels. Excludes the empirical DC sweep |
| `make phase3` | Regenerate those records, the 640-case coverage file, the finite DC observations, the index and three figures |
| `make audit` | Search for held and offset witnesses, check additional phases, validate polygon containment and independently replay numerical controls |
| `make lean-setup` then `make lean` | Download the pinned Mathlib dependencies once, then check the proofs over real numbers |
| `make core` | Frozen E1 and ODE records, circuit plot, anchors, cross-checks, DOP853 stress and phase-sensitive blocker checks |
| `make sweeps` | Delay and gain controls, design alternatives, amplitude, recovery, alias and timing studies |
| `make records` | Long FFT experiments, both FIRs, mask and headroom sensitivities, and repetition checks |
| `make extensions` | Retuned designs at frozen gains, phase ensembles, matched horizons, dither, clock and RC experiments, amplitude markers and toolbox checks |
| `make plots` | Comparisons, generated graphics and offline explorer from the numerical files |
| `make check` | Structural and numerical checks, metadata, input/output hashes and internal document links |
| `make reproduce` | Python and C rebuild including formal tests and proof record generation. Lean runs separately |
| `node tools/check_explorer.cjs` | Optional offline control-logic check of 924 cells using a minimal DOM stub |
| `python tools/verify_source.py < "$PAPER"` | Optional offline check with Poppler and a separately held local journal copy |

The [Makefile](../Makefile) records the exact entry points. Run the stages in the order shown when starting with no generated data. The [protocol](protocol.md) records the initial design. Its chronology cannot be established from the first release commit alone. [Methods](methods.md) records post-baseline additions. The [claim inventory](../data/claims.csv) and [paper parameters](../data/parameters.csv) are curated inputs, so they are never regenerated from a protected document. Follow the DOI and printed locators to check them.

## Optional ngspice pilot

The [Phase IV plan](phase-iv.md) starts with a [standalone circuit check](../spice/README.md). The pilot lives under `spice/` and has its own [results](../spice/results.csv). The historical manifest, `make reproduce` and the push workflow cover the earlier studies. Run these additional commands from the root with the same Python environment.

~~~sh
python spice/check_archive.py
python spice/verify_probe.py
python spice/challenge_probe.py
~~~

The first checks all signed rows using high-precision convolution. The last two require ngspice (tested with 44.2) and run the deck against the matrix reference and seven injected faults. The [replay instructions](../spice/README.md#replay-from-the-repository-root) include how to write and independently check a new CSV.

## Replication limits

A follow-up [GNU Octave 9.4.0 run](octave.md) exercised the [companion](../independent_ode.m). MATLAB and the original transistor design remain untested. Phase IV uses a separate substitute DAC cell. The ngspice pilot uses ideal controlled currents. SciPy matrix logarithms, pulse invariance, independent Python RK4 integration, implicit midpoint integration for the resonant cell and DOP853 checks actually ran. SymPy proves restricted transfer and cancellation identities. Rational tests cover every 4-bit transition under ideal charge assumptions. There is no claimed formal proof about undisclosed analog circuitry.

The white-noise display and dither controls use seed 6416 with the stream splits in [ensemble.py](../extensions/ensemble.py). The seed for the forced-code comparison is 2006. Circuit cases use 2006, 2643 and 640. Timing experiments add 2026. The adaptive review uses 66. Per-test fixtures declare their own seeds in code. The optional retuning search uses seed 2006. For independent machines compare the pulse and charge identities, common pre-split states and robust differences between controls before comparing spectra. Deterministic cycles can change with a last-bit change to coefficients or math libraries. The [independent macOS arm64 rerun](../reviews/2026-12-13-a04a3a0.md) agreed on every status and clock count in the 987 baseline delay trials and on the long 16 MHz period and prefix. The largest reported spectral bucket change was about 0.0006 dB. A change in a cycle is flagged for inspection even when a different floating-point environment could explain it. The reference CSV precision is 12 significant digits. PNGs may change with typography or renderer versions.

The offline explorer is a single HTML file. Download it and open it in a local browser. It embeds only model results. Its controls were exercised using Node. A native Chromium launcher was present without the browser binary, so a browser rendering check was unavailable. The [static delay figure](../figures/delay.png) is the fallback.


## Follow-up work

[The workflow](../.github/workflows/smoke.yml) runs the unit and proof regressions, five nonlinear cases, explorer controls, GNU Octave, Lean, a macOS replay of the Phase III proof records and separate Linux audits on pushes. **Run workflow** additionally requests a clean rebuild with archived outputs moved aside and a numerical comparison to Git. The regular push checks skip this more expensive job. The offline local rebuild is independent of GitHub Actions.

Replaying the retuned controls uses archived design parameters to avoid a local optimizer selecting a different solution across platforms. To repeat the search itself run `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLBACKEND=Agg python -m extensions.retune --optimize`. [Retuning details](retune.md#repeating-the-search) explain the feasibility and objective checks.

## Phase IV

Begin at a fresh checkout of this revision, with the Python environment above activated. Use **GNU Make** so the [additional recipes](../GNUmakefile) include the earlier Makefile. The [results guide](phase-iv-results.md) explains the evidence, [ledger](../results/phase4/claims.csv) gives individual commands and [manifest](../results/phase4/manifest.json) identifies the archive.

~~~sh
python -m pip install -r requirements.txt
make phase4-check
~~~

This is the [public CI path](../.github/workflows/phase4.yml). It needs the pinned Python stack and a C11 compiler supporting signed 128-bit integers. No process kit or simulator is required. It checks the compact release and its source hashes, the earlier pilot, two interval derivations, gain fits, the ten-decision recovery bound, selected fresh enclosures and switch events, timing, folding and known signal controls. It does not rerun every circuit or every spectrum. Allow several minutes on one core.

### Detailed records

The [result index](phase-iv-data.md) names all 60 detailed records. These are local build products. The Git repository carries compact summaries and SHA-256 values for each detailed file. Run the two regeneration targets below, or use the corresponding simulation-only record set if supplied separately. With a matching record set, place the files under `results/phase4/` preserving the relative paths and run `make phase4-verify`. Use `python -m phase4.archive --mos` to check the optional external-kit file too. Run `make phase4-review` for just the independent programs and `make phase4-figures` to redraw the four charts from local data and summaries.

### Full numerical and SPICE rebuild

Use a disposable checkout. The following overwrites Phase IV generated tables and figures. Install ngspice **44.2** with its standard startup files accessible, then run from the root.

~~~sh
ngspice --version
make phase4-reproduce
~~~

This target runs the [pilot](../spice/README.md), threshold and switching proofs, fast protection grid, gain and error analysis, both circuit suites, paired timing, switched folding, calibration, the entire archived metrology grid, plots and final checks in sequence. It generates 59 local files, including the rejected timestamp example. It uses the public summary for the transistor panel. The separate MOS command below computes the 60th record. During a full replay the device review is conditional on that optional file's presence. Run this target from an unmodified checkout. The detailed tables do not need to be downloaded first.

The release used Linux x86-64, CPython 3.12.16, GCC 14.2, single-threaded BLAS and ngspice 44.2. We rebuilt the numerical experiments from a separate export in parallel batches, then scored complete tables and checked the integrated release. The normal Make target serializes them to limit memory. Example times from the execution host are approximately 5 min 21 s for 1,976 fast cases, 2 min 46 s for the enclosure grid, 10 min 17 s for the 15,296 synthetic level trials and 4 min 30 s for 999 null searches. The longest tone job used about 1.1 GiB. Allow at least 2 GiB free memory per simultaneous long job and roughly two hours for the serial run including the scale extension, depending on CPU. Set `JOBS4=4` to use four processes for the two supplementary batches if memory permits. The optional MOS replay took another 151 s. Costs exclude setup, development iterations and manual inspection.

**Check numerical meaning before interpreting differences.** The manifest deliberately demands byte equality for the reference environment. It is stricter than the scientific tolerances. A different math library can change a limit cycle or the low digits in a solver record. A different renderer can change PNG bytes. Keep the reference, inspect the first changed word, mode, raw value or output pixel, then use the [experiment gates](phase-iv-experiments.md), `make phase4-review` and individual checks to assess the impact. Do not refresh hashes to make a regression disappear. Most of the computational comparisons are numerical, even when a word history is proved exactly. The new manifest uses the earlier computational inputs as well as the new sources. It excludes itself. Git records the complete publication tree.

### External transistor study

The [MOS guide](phase-iv-device.md#reproduction) gives exact tool setup, downloaded input hashes, model checks and the waveform option. Use the named SG13G2 revision with OSDI models built by the documented OpenVAF-r toolchain. Keep the kit, binaries and transient files outside the checkout.

~~~sh
make phase4-device PDK_ROOT="$PDK_ROOT"
~~~

This compares the MOS replay against the checked-in archive. For the stronger waveform-level review use the external trace directory described in the guide and `python -m phase4.review_device --traces "$work/traces"`. Neither the public checks nor the behavioral spectra depend on an installed kit. The first device approximation failed its qualification test.

### Earlier builds and data

The original `make reproduce` and `make compare` cover Phases I–III. If a clean job moves both entire output directories away, the new GNU Make wrapper restores just the **separate Phase IV subdirectories** from Git for the legacy documentation link check. It never restores a Phase I–III output. We reran the earlier build with its generated directories empty and compared 12,428 rows across 32 CSVs, 13 JSONs and ten exact proof or coverage files. Use the new targets above to check or regenerate Phase IV.
