# Reproduction and inspection

Tested on Linux x86-64, CPython 3.12.16, GCC 14.2.0 and GNU Make. Use a clean checkout. The numerical and solver dependencies are pinned in [requirements.txt](../requirements.txt). The full environment and input/output digests are in the [manifest](../results/manifest.json). The source fingerprint hashes the sorted JSON map of SHA-256 values for code, test, protocol and input files. This identifies the computational revision without depending on the future commit ID containing the outputs. The base revision in the manifest is the original assignment commit.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make test
make reproduce
```

The Makefile fixes the headless plotting backend, OpenBLAS and OpenMP thread counts, and disables compiler contraction in the C11 kernel. The Python rebuild includes Z3 and cvc5. The separate [Lean check](../formal/README.md) uses Lean 4.19.0 and pinned Mathlib. No network calls are required for experiments. Retain the checked-in results for comparisons or delete the generated results and figures in a disposable copy before a full run. Long traces stay in memory. The default build uses no random process except specified seeded experiments and known-answer fixtures.

| Command from the root | Output |
|---|---|
| `make test` | Unit and identity tests plus an independent pure-Python review. Synthetic tones include both nominal record sizes. Does not run full nonlinear records. |
| `make formal` | Formal regression tests, exact and interval calculations, Z3 obligations, cvc5 replay and proof record comparison |
| `make formal-results` | Recompute the proof record and DC classification figure |
| `make lean-setup` then `make lean` | Download the pinned Mathlib dependencies once, then check the proofs over real numbers |
| `make core` | Frozen E1 and ODE records, circuit plot, anchors, cross-checks, DOP853 stress and phase-sensitive blocker checks |
| `make sweeps` | Delay and gain controls, design alternatives, amplitude, recovery, alias and timing studies |
| `make records` | Long FFT experiments, both FIRs, mask and headroom sensitivities, and repetition checks |
| `make plots` | Comparisons, generated graphics and offline explorer from the numerical files |
| `make check` | Structural and numerical checks, metadata, input/output hashes and internal document links |
| `make reproduce` | Python and C rebuild including formal tests and proof record generation. Lean runs separately |
| `node tools/check_explorer.cjs` | Optional offline control-logic check of 924 cells using a minimal DOM stub |
| `python tools/verify_source.py < "$PAPER"` | Optional offline check with Poppler and a separately held local journal copy |

The [Makefile](../Makefile) records the exact entry points. Run the stages in the order shown when starting with no generated data. The [protocol](protocol.md) predates comparison. [Methods](methods.md) records post-baseline additions. The [claim inventory](../data/claims.csv) and [paper parameters](../data/parameters.csv) are curated inputs, so they are never regenerated from a protected document. Follow the DOI and printed locators to check them.

## Replication limits

No MATLAB, GNU Octave or ngspice executable was available. The [MATLAB/Octave companion](../independent_ode.m) is unexecuted. SciPy matrix logarithms, pulse invariance, independent Python RK4 integration, implicit midpoint integration for the resonant cell and DOP853 checks actually ran. SymPy proves restricted transfer and cancellation identities. Rational tests cover every 4-bit transition under ideal charge assumptions. There is no claimed formal proof about undisclosed analog circuitry.

The seed for the forced-code comparison is 2006. Circuit cases use 2006, 2643 and 640. Timing experiments add 2026. The adaptive review uses 66. Per-test fixtures declare their own seeds in code. For independent machines compare the pulse and charge identities, common pre-split states and robust differences between controls before comparing spectra. Deterministic cycles can change with a last-bit change to coefficients or math libraries. In particular the exact period and apparent empty-bin floor of the long 16 MHz run are observations, not portable tolerances. The reference CSV precision is 12 significant digits. PNGs may change with typography or renderer versions.

The offline explorer is a single HTML file. Download it and open it in a local browser. It embeds only model results. Its controls were exercised using Node. A native Chromium launcher was present without the browser binary, so a browser rendering check was unavailable. The [static delay figure](../figures/delay.png) is the fallback.
