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

A follow-up [GNU Octave 9.4.0 run](octave.md) exercised the [companion](../independent_ode.m). MATLAB and transistor-level simulation remain untested. The ngspice pilot uses ideal controlled currents. SciPy matrix logarithms, pulse invariance, independent Python RK4 integration, implicit midpoint integration for the resonant cell and DOP853 checks actually ran. SymPy proves restricted transfer and cancellation identities. Rational tests cover every 4-bit transition under ideal charge assumptions. There is no claimed formal proof about undisclosed analog circuitry.

The white-noise display and dither controls use seed 6416 with the stream splits in [ensemble.py](../extensions/ensemble.py). The seed for the forced-code comparison is 2006. Circuit cases use 2006, 2643 and 640. Timing experiments add 2026. The adaptive review uses 66. Per-test fixtures declare their own seeds in code. The optional retuning search uses seed 2006. For independent machines compare the pulse and charge identities, common pre-split states and robust differences between controls before comparing spectra. Deterministic cycles can change with a last-bit change to coefficients or math libraries. The [independent macOS arm64 rerun](../reviews/2026-12-13-a04a3a0.md) agreed on every status and clock count in the 987 baseline delay trials and on the long 16 MHz period and prefix. The largest reported spectral bucket change was about 0.0006 dB. A change in a cycle is flagged for inspection even when a different floating-point environment could explain it. The reference CSV precision is 12 significant digits. PNGs may change with typography or renderer versions.

The offline explorer is a single HTML file. Download it and open it in a local browser. It embeds only model results. Its controls were exercised using Node. A native Chromium launcher was present without the browser binary, so a browser rendering check was unavailable. The [static delay figure](../figures/delay.png) is the fallback.


## Follow-up work

[The workflow](../.github/workflows/smoke.yml) runs the unit and proof regressions, five nonlinear cases, explorer controls, GNU Octave, Lean, a macOS replay of the Phase III proof records and separate Linux audits on pushes. **Run workflow** additionally requests a clean rebuild with archived outputs moved aside and a numerical comparison to Git. The regular push checks skip this more expensive job. The offline local rebuild is independent of GitHub Actions.

Replaying the retuned controls uses archived design parameters to avoid a local optimizer selecting a different solution across platforms. To repeat the search itself run `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLBACKEND=Agg python -m extensions.retune --optimize`. [Retuning details](retune.md#repeating-the-search) explain the feasibility and objective checks.
