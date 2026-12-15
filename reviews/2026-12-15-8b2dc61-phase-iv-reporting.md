# Independent review of the Phase IV evidence and reporting

| | |
|---|---|
| Review date | 2026-12-15 |
| Commit reviewed | `8b2dc614168819a3deb91cbcc47eb2bba5fc487d` (`8b2dc61`, branch `main`) |
| Scope | commits `405aa2a`, `fb0641d`, `0c999b0`, `9b6bdc7`, `8b2dc61` (author's review programs, published results, documentation, release checks and the PDF report) |
| Work reviewed | Produced by Astra 6.3 (the repository records GPT-6.3 Astra agents at Max effort), not by a human and not by this reviewer |
| Reviewer | Claude (Fable 5.2), at the repository owner's request |
| Earlier reviews | [2026-12-13 review of a04a3a0](2026-12-13-a04a3a0.md) and [2026-12-14 review of the formal analysis at 230ec13](2026-12-14-230ec13-formal.md) |
| Companion review | [2026-12-15-8b2dc61-phase-iv-experiments.md](2026-12-15-8b2dc61-phase-iv-experiments.md), written in parallel on the first two Phase IV commits |
| Environment for reruns | macOS arm64, CPython 3.12.16, Apple clang, the pinned `requirements.txt`. No ngspice, no Octave, no process kit |

## Verdict

**Every Phase IV number I could rerun is right, most of them exactly. The lead result needs restating: the five paired-model failures, and the run that stops 1.74 ms earlier, belong to a trigger level that was derived for a different node and carried over without translation.** Stated at the flash input, the same rule is already in the repository's follow-up grid as E027. It rescues 63 of 63 direct and 61 of 61 paired runs in my replay, and the repository's own interval checker agrees.

The release is also much less checkable than it reads. In order of importance:

1. The trigger level 4.179 means something different in the two models. The paired result changes with nearly every nearby level, and the specification asked for that sensitivity to be reported.
2. Six of the seven "independent" review programs and 13 of the 20 commands in the claims ledger fail on a fresh checkout. They need 59 detailed records that are not published anywhere.
3. `make phase4-check` passed with 15 of 18 deliberately wrong published values. It recomputes two archived results and one of the 128 phase outcomes. The other published values are guarded only by a hash stored beside them.
4. The "0.000837" margin is the slack of a proof bound. The simulated quiet runs peak 0.3 to 1.1 below the trigger, and the direct result is unchanged for trigger levels from 3.9 to 4.75.
5. Two results labelled proved exist only in reviewer code and have no second derivation. Both survive my checks. "Ten clean decisions" is conservative: five suffice in my relaxation and three do not.
6. The PDF is the document an outsider will read. It has no source in the repository, is tied to no check, and carries three numbers that appear nowhere else. I reproduced all three.
7. The spectral and grid reviews recount the study's own tables. They do not rerun a simulation or an FFT.
8. The README rewrite removed every direct link to the independent reviews and several scope statements.
9. Departures from the frozen protocol are described where they occur but never collected.

Finding 1 changes a conclusion. Findings 2 and 3 limit what a reader can verify. The rest narrow a statement or point to cheap improvements.

## What I did

- Read the plan, protocol and specification, `docs/phase-iv-results.md`, the detector, shield, spectra, scale, timing and active-RC notes, and the shield, proof, circuit, spectra and grid review notes in full. Skimmed the device and current-deck notes, the data guide and the device and edge review notes.
- Read `review_shield.py`, `review_proof.py`, `review_edges.py` and `review_spectra.py` line by line, and the first third of `review_grid.py`, `review_circuit.py` and `review_device.py`. Read `archive.py`, `GNUmakefile`, the workflow, `summarize.py`, `proof.py`, `reentry.py`, `transfer.py`, `transfer.c` and `edges.c`.
- Extracted the text and link targets of all 18 PDF pages and rendered pages 9 and 12 to check the tables. Traced about 80 numbers from the README and PDF to the ledger, the notes, the tracked results and the generating code.
- Ran `make phase4-check`, `make test smoke` and `make phase4-review`, then each review program and each distinct ledger command in its own pristine copy of the tree.
- Regenerated every detailed record that does not need ngspice in a scratch copy, 43 of the 60, compared hashes with the manifest, and ran the four review programs those records allow.
- Changed one published value at a time in scratch copies to see what the CI target notices, and injected faults into one experiment module.
- Wrote an independent replay of the switch experiment from the continuous equations, a linear-programming check of the clean-decision claim and a float recomputation of the conditional-bound gains. All scripts and their output are in the [appendix](#appendix-reproducer).
- Reran the repository's integer enclosure with the trigger level changed, and once with the sensed node changed.

I did not run anything that needs ngspice or the SG13G2 kit. That covers both circuit decks, the trace link, the closed-loop and switch decks, the SPICE side of the folding fixture and the transistor study, and therefore `review_circuit.py` and `review_device.py`. For those I checked only that the ledger, the notes and the tracked summaries agree with each other. I did not audit the interval code in `phase4/` for soundness. That is the companion review's subject. My replay and my two recomputations are floating point and prove nothing by themselves.

## What holds up

| Claim | Independent evidence |
|---|---|
| CI path | `make phase4-check` passes on macOS arm64 in 66 s from a fresh checkout and leaves the tree clean. `make test smoke` passes. The public workflow passed on `9b6bdc7` and `8b2dc61` in 49 s and 36 s |
| All 256 loud outcomes | My replay shares only the five E1 decimals and the written rule. It reproduces every unprotected and protected stop clock for 64 phases and both models, every trip count, and the offset of the first 24 clean decisions in all 123 surviving runs |
| Rescue counts | 63 of 63 direct and 56 of 61 paired. Paired phases 13, 23, 45, 55 and 62 stop. Phase 55 moves from 1,260,892 to 148,592 with a first trip at 148,514 |
| The interval table | `transfer.csv` (514 enclosures), regenerated here with a different OS, CPU and compiler, has the SHA-256 in the manifest. So do `shield_cases.csv` (1,976 trials), `timing.csv` and twelve other records. `phase_outcomes.csv` rebuilt from it is identical to Git |
| Tracked summaries | Eleven of the thirteen I rebuilt are byte-identical to Git, including `thresholds.json`, `restore.json`, `induction.json`, `proof.json`, `shield_transfer.csv` and all three spectral scorecards. `shield.json` and `timing_checks.json` differ only in residuals near 10⁻¹¹ |
| Spectral headline numbers | `spectra_joint.csv`, `spectra_budget.csv` and `spectra_ext_joint.csv` come out byte-identical from records simulated here: 81.245 and 81.772 dB, 79.58 and 80.15 dB at −6 dB, 272 of 896 stops, 12 misses and 16 incomplete |
| Review programs on regenerated records | `review_edges`, `review_shield`, `review_spectra` and `review_grid` pass in full here (5, 156, 2 and 6 s). So do `spectra verify`, `scale_tones verify` and the detailed totals in `archive.audit(True)` |
| First closure | Trip at 29,610 with x₃ = 4.3657, flash 3.4042, x₂ = 2.3673 and −0.00268 half a clock later. Closures at 29,610, 29,616, 29,627 and 29,633 for 17 clocks. The continuous crossing is at 29,609.21346, 0.787 clock earlier. Closing one clock later first changes the word at 29,612 |
| Restored words | For direct phases 2 and 7 the SHA-256 of my 262,144 restored words, and of the clean control's, equals the archived value. Worst SNDR change −0.767 and −0.817 dB |
| Tone recovery in all 119 rescued runs | My meter passes blocks 1 and 2 in 109 runs and blocks 2 and 3 in the other 10, with no later failure. The largest SNDR loss is 1.649 dB, at direct phase 3 |
| Ten clean decisions | No counterexample in a linear-programming relaxation from five decisions upward. Real trajectories exist with one, two and three clean decisions followed by an excursion. See finding 5 |
| Conditional bound and copy pole | My float matrices give word and state gains of 4.494631 and 8.509861 with an ideal copy and 4.541439 and 8.377993 with a 10 ps pole, equal to the review program's to six decimals. My slew gain, 2.5625, is below its cell bounds of 2.6159 and 2.6692, as it should be |
| Ledger against tracked files | The threshold intervals, the 3,784 and 7,178 trips, six inconclusive induction attempts, 17 closed clocks in six circuit replays, 1.058355944751, 95/35/2, +1.346456 fC, 81.245 and 81.772 dB, 12 misses and 16 incomplete, and "at most five of seven" all match |
| PDF against the notes | One disagreement, in the sixth decimal, in about 80 values (finding 6). The tables on pp. 6, 7, 9 and 12 match `results/returns.csv`, `README.md` at `9b6bdc7`, `formal/phase_controls.md`, `formal/saturation.md` and `phase_outcomes.csv`. The −6 dB row on p. 16 matches `spectra_ext_joint.csv` |
| The review programs can fail | `review_edges` rejected three of three faults I put into `phase4/edges.c`. `review_shield` rejected a changed stop clock for paired phase 55 whether I changed one table or both. `review_spectra` rejected a changed per-case SNR even when I changed both tables that hold it |
| Wording of the detailed notes | `phase-iv-results.md` calls the 36 follow-up settings exploratory, says the phases carry "no probability or yield interpretation", and says the reviews "are computational cross-checks within one project" |

The engineering of the release is careful in the ways the earlier reviews asked for. Stops stay in denominators, negative results are kept, every review note says what it shares with the study, and the PDF links each page to a pinned commit.

## Findings

Severity reflects how much the finding changes a reader's conclusion.

| # | Severity | Finding |
|---|---|---|
| 1 | High | The paired-model failures come from an untranslated trigger level and vanish at the corresponding one |
| 2 | High | Six of seven review programs and 13 of 20 ledger commands cannot run from the repository |
| 3 | High | The CI check passes with wrong published values |
| 4 | Medium | The 0.000837 margin describes a bound, not the trajectories |
| 5 | Medium | Two "proved" results exist only in reviewer code |
| 6 | Medium | The PDF has no source, no check and three numbers of its own |
| 7 | Medium | The spectral and grid reviews recount shared tables |
| 8 | Low | The README rewrite dropped the links to the independent reviews and several caveats |
| 9 | Low | Protocol departures are not collected, and smaller points |

### 1. The paired-model failures come from an untranslated trigger level and vanish at the corresponding one

**What the repository says.** `README.md:12`: "our switch rule rescued 56 of 61 runs that otherwise stopped in the paired model. It made one run stop 1.74 milliseconds earlier." PDF p. 12: "it rescued every direct run that needed help and missed five paired runs", under the heading "Phase 55 is the most revealing exception". `docs/phase-iv-review-shield.md:5`: "The same sampled policy can help one loop and hurt the other." The ledger row `pair` reads "Universal E015 transfer to paired topology … falsified".

**The problem.** E015 closes the switch when the sampled third state exceeds 4.179. In the direct model the flash input is v = x₃ − D·y₍ₙ₋₁₎ with D = 0.9615, so x₃ carries the previous word on top of the flash input. In the paired model the flash input is x₃ itself. The same number therefore sits about 0.96 higher on the pair, measured at the flash, than on the model it was derived for.

The repository shows the offset twice. Its sufficient intervals are [4.179, 27.937) for the third state and [3.217, 26.976) for the flash input (`docs/phase-iv-detectors.md:17-18`). And PDF p. 11 says of the first trip: "Our detector sampled the third stage at 4.366. The flash saw only 3.404. A detector watching the flash with the same threshold would have missed that event." On the pair, E015 is that flash detector.

**Evidence.** I replayed all 64 phases with the E015 rule and only the trigger level changed. The release level stays at 0.8 of the trigger.

| Trigger on \|x₃\| | Quiet runs tripped | Paired runs rescued | Phases still stopping | Stops earlier than unprotected |
|---:|---:|---:|---|---|
| 3.2, 3.217, 3.25, 3.3, 3.35 | 0 of 64 | **61 of 61** | none | none |
| 3.4 | 0 | 59 | 4, 36 | 36 |
| 3.5 | 0 | 56 | 4, 13, 27, 36, 45 | 36 |
| 3.6 | 0 | 56 | 4, 13, 27, 36, 59 | 36 |
| 3.8 | 0 | 57 | 13, 27, 45, 59 | none |
| 4.0 | 0 | 60 | 45 | none |
| 4.1 and **4.179** (published) | 0 | 56 | 13, 23, 45, 55, 62 | 55 |
| 4.25 | 0 | 54 | 5, 13, 30, 37, 41, 45, 62 | none |
| 4.5 | 0 | 44 | 17 phases | none |

The replay is binary64. At 4.179 it reproduces all 256 archived stop clocks, so I trust its counts. The repository's own integer enclosure agrees at every level where I ran it. With `#define H` in `phase4/transfer.c:11` changed and nothing else touched, `phase4.transfer` gives:

| Model, sensed node | Trigger | Quiet runs tripped | Loud runs rescued | Still stopping | Unresolved |
|---|---:|---:|---:|---|---:|
| Pair, x₃ | 3.217 | 0 of 64 | 61 of 61 | none | 0 |
| Pair, x₃ | 3.300 | 0 of 64 | 61 of 61 | none | 0 |
| Pair, x₃ | 4.000 | 0 of 64 | 60 of 61 | 45 | 0 |
| Pair, x₃ (the published E015) | 4.179 | 0 of 64 | 56 of 61 | 13, 23, 45, 55, 62 | 0 |
| Direct, x₃ (the published E015) | 4.179 | 0 of 64 | 63 of 63 | none | 0 |
| Direct, flash input (E027) | 3.217 | 0 of 64 | 63 of 63 | none | 0 |

The two 4.179 rows are controls and reproduce the published outcome.

**The follow-up grid already contains the translated rule.** `shield_policies.csv`, regenerated here with the hash the manifest records, lists the seven follow-up settings that passed on the direct model. E015 and E019 watch x₃ at 4.179. E025, E026, E027, E031 and E035 watch the flash input at 3.217. E027 is E015 with the sensor moved to the flash input: zero delay, four clocks, T/16. The same file shows E027 passing the two-phase screen on the pair as well. E015 was frozen because it comes first in grid order. Only E015 and the fallback P029 went on to the 64 phases.

In my replay E027 rescues **63 of 63 direct and 61 of 61 paired runs** with no quiet trip in either model. The interval checker agrees, in the last row above and in the first, since on the pair the flash input is x₃. For the direct row I changed two expressions in `transfer.c` so that the detector reads the flash input. The replay also matches the repository's own E027 case records exactly where they exist, for phases 2 and 7 of both models: first trip, trip count, clocks closed and excursion count.

Four things follow.

- **The five failures belong to one level of one sensor.** With the detector stated at the flash input there are none. Phase 55 stops earlier than its unprotected run only at 4.1 and 4.179 among the 18 levels I tried. It is not evidence that the rule hurts the paired loop.
- **The headline could have been the opposite one.** A single rule from the same follow-up grid rescues all 124 runs that otherwise stop.
- **The paired outcome is erratic in the trigger level.** The set of failing phases changes at almost every step between 3.4 and 4.3. Any single count above that range is one sample from that dependence.
- **The direct result is robust.** It is 63 of 63 with no quiet trip at every level from 3.9 to 4.75, 61 at 5.0 and 34 at 6.0. See finding 4.

The specification asks for this in its second sentence: "Report sensitivity if a nearby choice changes the conclusion" (`docs/phase-iv-experiments.md:5`). No other level of the x₃ detector was run across the phases.

No published count is wrong. The detailed notes say the rule was "applied unchanged" and that "other settings" are open. The trouble is the reading the README and PDF give to the paper's first author: that the rule fails on the realization closest to his chip, and that one such failure is revealing.

**Suggested change.** Run E027 through the 64-phase transfer in the interval checker and publish it beside E015 with the level sweep. Reword the README bullet, PDF pp. 2 and 12, the title of `transfer.png` and the first line of the shield review. The phase-55 run remains a good example of sensitivity to the trigger level.

### 2. Six of seven review programs and 13 of 20 ledger commands cannot run from the repository

**What the repository says.** `docs/phase-iv-review-shield.md:7`: "Run the review on the published results from the repository root." The circuit note says its program "reads public tables", the spectra note that it "reads the published CSVs directly". `phase4/review_grid.py:1` says it uses "only the compact public tables". The claims ledger gives one command per claim. The protocol says "New checks should consume public files only" (`docs/phase-iv-protocol.md:9`).

**What I found.** `make phase4-review` stops at its first line with `FileNotFoundError: results/phase4/gm_samples.csv`. Run one at a time from a pristine copy:

| Program | Result on a fresh checkout | First missing record |
|---|---|---|
| `review_circuit` | fails | `gm_samples.csv` (needs ngspice) |
| `review_device` | fails | `device_spice.json` (needs ngspice and the external kit) |
| `review_edges` | first of three checks passes, then fails | `timing.csv` |
| `review_proof` | **passes**, printing "gain archive comparison skipped (no file)" | none |
| `review_spectra` | fails | `spectra_null.csv` |
| `review_grid` | fails | `spectra_null.csv` |
| `review_shield` | prints the ten-decision bounds, then fails | `shield_cases.csv` |

The ledger fares the same. Of its 20 distinct commands, seven exit zero from a fresh checkout: `thresholds --check`, `restore --check`, `induction --check`, `review_proof`, `archive`, and the two generators `shield` and `timing`, which rewrite the tracked `shield.json` and `timing_checks.json` with different low digits on this machine. Twelve fail on a missing record or on ngspice. `transfer --check` computes for the full sweep and then opens `transfer.csv`, which is absent. Counted by claim, the listed command works for 8 of 28.

The 59 records are ignored by Git and exist in no release. `docs/reproduction.md:83` offers "the corresponding simulation-only record set if supplied separately". None is supplied. Regenerating them takes ngspice 44.2 and, by the guide's estimate, two hours.

The manifest then demands byte equality. I regenerated the 43 records that need no ngspice. Fifteen match the manifest. Twenty-eight do not, and because the reference bytes are unpublished the hash cannot say by how much. The tracked summaries can: eleven of the thirteen I rebuilt from those records are byte-identical to Git. So the differences reach no published summary, and the review programs pass on my records. A reader learns that only after rebuilding everything, and `python -m phase4.archive --full`, the first step of `make phase4-verify`, still stops here with "byte differences" in `shield.json` and `timing_checks.json`.

The four figures have the same dependency. `phase4/figures.py` reads `shield_trace.csv`, `rc_switch.csv`, `transfer.csv`, `shield_blocks.csv` and `spectra_boxes.csv`. The plan's checklist asked for "original figures from compact public data" (`docs/phase-iv.md:55`).

**Why it matters.** The review programs are the release's answer to "who checked this?". An outside reader can run one of them. The data guide is honest that the detailed records are local. The review notes and docstrings are not, and the ledger's `command` column reads as a way to check each claim.

**Suggested change.** Publish the record set. The 43 records I regenerated total 22 MB. Failing that, change each review note to say what must be generated first, and have each program report missing records instead of raising. Add a ledger column that says whether the command runs from a fresh checkout.

### 3. The CI check passes with wrong published values

**What the repository says.** `README.md` gives `make phase4-check` as the way to "run the checks". `docs/reproduction.md:79` says it "checks the compact release and its source hashes … two interval derivations, gain fits, the ten-decision recovery bound, selected fresh enclosures and switch events". PDF p. 18 calls it "a short repeatable check" that runs "selected recovery checks".

**What I found.** I changed one published value in a scratch copy, brought that file's hash in the manifest up to date, as a release that had archived the wrong value would have, and ran the target.

| Changed value | `make phase4-check` |
|---|---|
| Paired phase 55 protected stop, 148,592 → 1,300,000 | passes |
| Direct phase 30 unprotected stop, 195,919 → 196,919 | passes |
| Paired transfer rescues, 54 of 59 → 59 of 59 | passes |
| Trips in the 134-million-clock run, 3,784 → 9,999 | passes |
| Ledger text, "251 of 256" → "256 of 256" | passes |
| Ledger text, "10 open clean decisions suffice" → "3" | passes |
| A recovery block's SNDR change, +0.379 → −0.1 dB | passes |
| Quiet third-state bound, 4.178163 → 4.100000 | passes |
| 4 MHz SNR at −6 dB, 79.58 → 76.12 (the paper's value) | passes |
| Quiet 4 MHz SNR at −6 dB, 86.31 → 76.12 | passes |
| First DAC branch centroid error, −0.84 → +0.5 ps | passes |
| Held-out circuit errors, 10⁻⁸ → 10⁻⁵ and 10⁻³ | pass |
| First sustained-drive attempt, "inconclusive" → "proved" | passes |
| Timing control error, 0.179 → 0.001 | passes |
| Conditional bound, 1.058355944751 → 1.048355944751 | **rejected** |
| 24-decision flash bound, 0.847410912 → 0.747410912 | **rejected** |
| Folding cross power | **rejected** |

Fifteen of eighteen pass. The reason is in `phase4/archive.py`. It hashes the tracked files against a manifest stored beside them, so it detects drift after release and nothing before. Its `audit` (lines 55-82) checks the held-out word list, that the ledger has 28 non-empty rows whose `artifact` file exists, which phases stop in the phase table, three device counts and two row counts. It reads no number from the ledger. For 12 of the 28 claims the `artifact` is a prose note under `docs/`, so the existence test is all there is.

Beyond fixture checks of the timing, folding, shunt and spectral code, the target recomputes `proof.json`, `reentry.json`, the ten-decision inequality, the gain radii and one switch case: `transfer --phase 2 --check` covers direct phase 2 and none of the 64 paired phases. The headline paired failures and the phase-55 stop are never recomputed. They could be: enclosing paired phase 55 with and without the switch took 4 s here, and the whole 514-row table took 8 to 16 minutes on a loaded machine against the guide's 2 min 46 s.

Two smaller observations from the same experiments. `check_folding` accepted a 0.1 dB shift in an archived SPICE power, because it enforces the 0.2 dB gate and not the reported 0.000538 dB. And the manifest's `agent_model`, `effort`, `fresh_context`, `spice`, `workers` and `reviewers` fields are string literals in `archive.py:121-125`. They record what the author intended, not what ran.

The guide does say the check is selective, and the data guide says "a hash checks identity and does not replace reading or recomputing a result". A reader of the README or PDF has no way to know how selective.

**Suggested change.** Run the full `phase4.transfer` sweep in CI and compare it with `phase_outcomes.csv`. Add `thresholds --check`, `restore --check` and `induction --check`, which pass from a fresh checkout in one to two minutes each. Parse the ledger's numbers and compare them with the artifacts. Say in the README which claims the check recomputes.

### 4. The 0.000837 margin describes a bound, not the trajectories

**What the repository says.** PDF p. 10, under "The narrow margin matters": "the proven upper bound was 4.178163. That leaves only 0.000837 before our trigger. A small sensing error could erase the guarantee that the switch stays open." `docs/phase-iv-results.md:26` and the ledger row `detect` say the same.

**What I found.** Each sentence is true of the guarantee. None reports what the quiet runs do. In my replay the largest sampled |x₃| over 2,097,152 clocks at −0.6 dB is 3.3826 at phase 2 and 3.4257 at phase 7. Over all 64 phases it ranges from 3.09 to 3.864, the maximum at phase 1. The repository's own `shield_cases.csv` holds the same values to twelve digits in its `peak_x3` column (3.38257800315, 3.42566067149 and 3.86402681689). That file is one of the unpublished records. The only published lower witness for phase 2 is 2.015, taken from the first 4,096 decisions.

So the simulated margin to the trigger is 0.32 at the worst phase and about 0.8 at the two selection phases, 400 to 1,000 times the published figure. The sweep in finding 1 confirms it from the other side: the direct outcome is 63 of 63 with no quiet trip for every trigger from 3.9 to 4.75.

**Why it matters.** A designer reads "0.000837" as "this rule needs a comparator accurate to 0.02%". The model says a few percent would do. The tight number measures how conservative the periodic-polygon bound is at these two phases. The published trigger level is that bound rounded up to 0.001, so the looseness of a proof chose the rule's one free number.

**Suggested change.** Print the observed quiet peak beside each certified bound, and the band of trigger levels over which the result is unchanged. Keep 0.000837 as the margin of the proof.

### 5. Two "proved" results exist only in reviewer code

The ledger marks `entry` (ten clean decisions suffice) and `pole` (a fixed 10 ps copy pole plus 0.004 state error keeps the bound at 1.059140) as proved. Both come from the review programs. `entry` is the function at `review_shield.py:39` and `pole` is the fifth state in `review_proof.py:20`. The ledger says so for the first: "ten derived in reviewer code". The primary checkers give 24 decisions and leave the 10 ps case open. Nobody reviewed the reviewers. The first result is the third bullet of the README and all of PDF p. 13. Its numbers, 0.966838 and 0.980348, appear in no results file.

I checked both.

**Ten clean decisions.** The argument in `docs/phase-iv-review-shield.md` is a first-violation induction and I found no gap in it. As a test I bounded the worst flash input after k clean decisions by linear programming over every start in the ±32 box, every previous word, every rounding error within ±1/15 and every piecewise-linear input within the peak and slope limits.

| Clean decisions k | Largest later flash input, direct | Pair | Status |
|---:|---:|---:|---|
| 3 | 1.7774 | 1.7778 | real trajectories exist: three clean decisions, then v = 1.78 direct and 1.75 pair |
| 4 | 1.0782 | 1.0787 | not excluded, no real trajectory found |
| 5 | 0.9443 | 0.9450 | excluded |
| 10 | 0.8342 | 0.8348 | excluded (the published bounds are 0.966838 and 0.980348) |
| 12 | 0.8330 | 0.8336 | excluded |

The limit is 16/15 = 1.0667. So the claim holds in this relaxation with room to spare, and the "shortest sufficient prefix", which the note leaves unknown, is four or five. My inputs are a subclass of the theorem's and the arithmetic is floating point, so this supports the published result and does not replace it.

**Copy pole.** I rebuilt the five-state recurrence from `expm` of the continuous equations and summed the three gains numerically. Word and state gains agree with the review program to six decimals at 0, 1, 2 and 10 ps. My totals, 1.0557 to 1.0578, sit below its upper limits of 1.057030 to 1.059140, as a finer quadrature should.

One structural point. `review_proof.py` never reads `proof.json`. The agreement between the two derivations (1.058351 against 1.058356 at 32 cells) was seen by a person, not by a program. I removed the sensing term from the decision budget in a copy of `proof.py`. `review_proof` still passed. The module's own controls accepted the fault and wrote a bound of 1.053861. With that record and two hashes brought up to date, `make phase4-check` passed.

**Suggested change.** Move the ten-decision bound into `reentry.py` and the fifth-state bound into `proof.py`, archive their numbers, and let the review programs compare against the archive. Report the bracket of four or five decisions.

### 6. The PDF has no source, no check and three numbers of its own

`docs/half-a-clock.pdf` is now the first link in the README and the piece written for the paper's first author. Four things set it apart from the rest of the release.

- **No source.** The file was produced by ReportLab. No generating script, text source or figure source is tracked, and ReportLab is not in `requirements.txt`. `.gitignore` excludes `*.pdf`, so the file was added by force. A correction means rebuilding from material outside the repository, and a reviewer cannot diff it.
- **No check.** Nothing ties its numbers to the results. They were right when I traced them, by hand.
- **Three numbers appear nowhere else.** PDF p. 14 says 109 rescued runs passed blocks 1 and 2 and 10 passed blocks 2 and 3, and that "the largest SNDR loss across the rescued runs was 1.65 dB". The total of 119 is in `shield_transfer.csv`. The split and the 1.65 dB are in no note, ledger row or tracked file. The ledger's `quality` row covers 16 blocks on two direct runs. The page's "Block data guide" link opens a description of `shield_blocks.csv`, a record that is not published. My replay gives 59 + 50 = 109, 4 + 6 = 10 and 1.649 dB, so the numbers are right. The reader could not have known.
- **One value differs from the notes.** PDF p. 15 gives the ideal flash voltage at decision 1 as −0.148619. `docs/phase-iv-rc.md:5` gives −0.148622 and the circuit review −0.14862174. My own calculation of the ideal paired model gives −0.14862175. The PDF's figure may be the simulated hold of the ideal circuit. I could not trace it without the SPICE record, and the decision does not depend on it.

Its wording is careful where it matters. It says "in a model of your circuit" on p. 2, defines the stop on p. 7 as a limit "we chose" with "no known physical voltage equivalent", describes the 72 failed settings before the 36 follow-up ones on p. 10, and says on p. 12 that the counts "cannot estimate the chance of failure on a chip". Its links are pinned to `9b6bdc7`, one commit before the PDF itself, which is right.

Where it reads more strongly than the notes:

- pp. 2 and 12 carry finding 1 without the notes' "applied unchanged".
- p. 10 presents the narrow margin as a property of the rule (finding 4).
- p. 13 gives ten decisions as the result. The note behind it says the shortest prefix is unknown and the ledger says the number comes from reviewer code.
- p. 16 says "the closest complete SNR results came at −6 dB". That is the lowest drive on the pre-registered grid, and the model's SNR was still falling by about 0.8 dB per dB there (79.58, 80.42, 81.25 dB at −6, −5, −4). "Closest" is set by where the grid ends. By extrapolation the SNR would pass 76 dB near −10 dB. The distortion mismatch is a different matter: the model has no source of harmonic distortion beyond the quantizer, so −103 against −78 dB says what was left out, not what was found.
- p. 8 states the quarter-step threshold result without the old README's caveat that "requiring another 0.25 LSB of clearance remains open".

**Suggested change.** Track the generator and its inputs. Add the tone-recovery totals to `shield_transfer.csv` and the ledger. Generate the PDF's numbers from the tracked results, or add a check that greps them.

### 7. The spectral and grid reviews recount shared tables

What each review program shares with the work it checks, from its imports and file reads:

| Program | Project imports | Compared against | What it could catch |
|---|---|---|---|
| `review_shield` | `formal.ctsdm_bound.I` (interval type) for the ten-decision bound | 24 of 1,976 archived cases, both counter tables | A wrong word history in those 24 cases, including all five paired failures. Its replay uses a different propagation and integer grid |
| `review_proof` | the five E1 decimals | hard-coded caps. `proof-gains.json` if present | An error in its own derivation. Nothing in `proof.json` |
| `review_edges` | E1, and `phase4.timing` and `phase4.folding` as the targets | its own superposition and quadrature | Errors in `edges.c`. Rejected three of three |
| `review_circuit` | none | archived ngspice samples | A node-equation error in either deck. Not an error common to both decks or to ngspice |
| `review_device` | none | archived transistor currents | Integration and grading errors. Not the transients |
| `review_spectra` | none | the study's per-case CSVs | Aggregation errors: medians, resampling, mask sums |
| `review_grid` | none | the same CSVs plus the extension | The same, and the rank bounds |

`review_spectra` and `review_grid` are the weakest as reviews. They recompute medians, bootstrap intervals and box counts from per-case values the study wrote. A wrong word, FFT bin or mask in the study would pass through both unchanged. The spectra note says so in its last paragraph: "It did not regenerate raw words, repeat the FFT or verify the original chip measurements." The titles of the two notes ("Independent review of …") and the link texts "Independent check" and "Independent rank bounds" in `phase-iv-results.md:58-59` do not.

All four programs that I could feed with regenerated records pass, and each rejected the faults I tried (see "What holds up"). `review_shield` accepted a consistent change to paired phase 30, which is not among its 24 replayed cases, as expected. The limit is what each compares against, not whether it runs.

**Suggested change.** Call the two spectral programs audits of the scoring. If an independent spectral check is wanted, regenerate a handful of records from a second simulator and a plain FFT, as `review_shield` does for 24 switch cases.

### 8. The README rewrite dropped the links to the independent reviews and several caveats

Commit `8b2dc61` cut the README from 188 lines to 34. Most of what went is still in `docs/` and `formal/`. Three losses matter.

- **No link to `reviews/`.** The old README linked the first independent review directly. The new one has two links labelled "Model review" and "Proof review". They open `docs/review-response.md` and `docs/formal-review-response.md`, the author's replies. A reader who follows "review" reaches the response and has to find the review from there.
- **The stop lost its definition.** The old text said: "The stop is a limit we imposed on model states. We have no evidence the chip behaves this way." The new bullet says the rule "made one run stop 1.74 milliseconds earlier", in physical time, with no definition of a stop. The PDF defines it. The README does not.
- **The selection history is gone.** The old README said 72 planned settings all missed and that seven of 36 follow-up settings passed. The new one says "our switch rule rescued".

Smaller: the page range "(pp. 9–12)" for the switch work starts one page early, since p. 9 is the Phase III bound. The Phase I–III results table, the guarantee table with its coverage limits, and the "read the evidence" index are no longer reachable from the front page except through the PDF.

**Suggested change.** Link `reviews/` from the README, label the response links as responses, and restore the one-line definition of a stop and the words "after 72 planned settings failed".

### 9. Protocol departures are not collected, and smaller points

The protocol ends: "Record deviations, scope, reviews, commands and actual costs in the release." `docs/phase-iv-results.md` has no list of deviations. The ones I found, each disclosed somewhere:

- The headline rule comes from a follow-up grid run after the frozen one failed. The protocol's fallback clause says "No upgrade of this fallback to success". The notes label E015 exploratory. The ledger marks `direct` as "proved" and the README does not qualify it.
- Review programs and figures consume unpublished files (finding 2).
- Nearby-choice sensitivity was not reported for the trigger level (finding 1).
- The stochastic comparison used one drive level, later extended to seven. The scale note says so.

Smaller points:

- `phase4.shield --smoke` reports "115523584 KiB" here and the spectra runner "peak RSS 1411252224 KiB (Linux)". `ru_maxrss` is in bytes on macOS.
- `shield.json` and `timing_checks.json` are tracked outputs that hold platform-dependent low digits, so rerunning the ledger's own commands dirties the tree.
- The manifest edit in `9b6bdc7` changed one hash by hand. That was a legitimate source change. It shows that the manifest is maintained, not derived.
- The ledger uses "proved" for finite-horizon outcomes established by unverified C and Python interval code. The notes say "computer-assisted". The PDF says "we proved" and adds on p. 13 that "confidence depends on the equations and the checking program".

## Recommended next steps

1. Rerun the paired transfer with the trigger stated at the flash input, publish the level sweep from the interval checker, and reword the README, PDF pp. 2 and 12 and the shield review (finding 1).
2. Publish the detailed record set, or mark in each review note and ledger row what a fresh checkout can run (finding 2).
3. Put the full transfer sweep and the three passing `--check` commands in CI, and compare ledger numbers with artifacts (finding 3).
4. Report observed quiet peaks and the working band of trigger levels beside the certified margin (finding 4).
5. Move the ten-decision and fifth-state bounds into the primary checkers and archive their numbers (finding 5).
6. Track the PDF generator and feed it from the results (finding 6).
7. Describe the spectral reviews as scoring audits (finding 7).
8. Restore the review links and the definition of a stop in the README (finding 8).
9. Add a deviations list to `phase-iv-results.md` (finding 9).

## Appendix: reproducer

Save the scripts in one folder outside the repository, create a virtual environment with the pinned `requirements.txt`, and run each from the repository root at `8b2dc61` with `OPENBLAS_NUM_THREADS=1`. The scripts need a C compiler and GNU Make. The scripts that take a scratch folder export the committed tree there with `git archive` and change only that export. None writes inside the checkout. Times are from the review machine under load. Absolute paths in the outputs are shortened.

**`switch_review.py`.** Independent replay of all 64 phases in both models, the recovery blocks and the first closure. Run `python switch_review.py`. Takes about 90 seconds.

<details>
<summary>switch_review.py</summary>

```python
"""Reviewer replay of the C2 switch experiment at 8b2dc61. Binary64 throughout, so nothing here is a proof.

Shares with the repository: the five printed E1 decimals, the stimulus and the written E015 rule
(docs/phase-iv-shield.md). Imports nothing from it. The one-clock maps come from scipy.linalg.expm and the
loop is 40 lines of C compiled on the fly. Reads results/phase4/phase_outcomes.csv and restore.json only to
compare. Run from the repository root:  python switch_review.py
"""
import csv, ctypes, hashlib, json, math, subprocess, tempfile
from pathlib import Path
import numpy as np
from scipy.linalg import expm

P, Q, R, W2, D = 0.6131436144012371, 1.6875583496182172, 2.3212912842376277, 0.023131885315053186, 0.9614542784091373
W = math.sqrt(W2)
OMEGA, END, BLOCK, H = 2*math.pi*23/4000, 2**21, 32768, 4.179

KERNEL = r'''
#include <math.h>
/* m[mode][row][7]: next x = m . (x1, x2, x3, previous word, new word, u sin, u cos). mode 1 = C2 shunted. */
long run(long end, long horizon, const double *m, double d, const double *sc, double peak, int ramp,
         int protect, double thr, int delay, long w0, long w1, double *trace,
         signed char *words, signed char *flags, double *out, int flash_sensor) {
    double x[3] = {0, 0, 0}, prev = 0;
    long on = -1;
    for (int i = 0; i < 7; i++) out[i] = 0;
    out[1] = out[2] = -1;
    for (long n = 0; n < end; n++) {
        if (fabs(x[0]) > 32 || fabs(x[1]) > 32 || fabs(x[2]) > 32) { out[0] = n; return n; }
        double v = x[2] - d*prev, j = floor((v + 1)*7.5 + .5);
        double y = (2*(j < 0 ? 0 : j > 15 ? 15 : j) - 15)/15;
        int over = fabs(v) > 16./15, was_open = on < 0, trip = 0;
        if (protect) {
            double s = flash_sensor ? fabs(v) : fabs(x[2]);
            if (on < 0 && s > thr) { on = n + delay; trip = 1; }
            else if (on >= 0 && n - on >= 4 && s <= .8*thr) on = -1;
        }
        int active = on >= 0 && on <= n;
        if (n < horizon) {
            if (over && out[1] < 0) out[1] = n;
            if (trip && out[2] < 0) out[2] = n;
            out[3] += trip; out[4] += active; out[5] += over;
            if (fabs(x[2]) > out[6]) out[6] = fabs(x[2]);
        } else if (words) {
            words[n - horizon] = (signed char)lrint(15*y);
            flags[n - horizon] = (signed char)(over | 2*(!was_open || on >= 0));
        }
        if (n >= w0 && n < w1) {
            double *t = trace + 6*(n - w0);
            t[0] = x[0]; t[1] = x[1]; t[2] = x[2]; t[3] = v; t[4] = y; t[5] = active;
        }
        double amp = n >= horizon ? .5 : ramp ? peak*(n < 4096 ? n/4096. : 1.) : peak;
        double us = amp*sc[2*(n % 4000)], uc = amp*sc[2*(n % 4000) + 1], z[3];
        const double *a = m + 21*active;
        for (int i = 0; i < 3; i++)
            z[i] = a[7*i]*x[0] + a[7*i+1]*x[1] + a[7*i+2]*x[2] + a[7*i+3]*prev + a[7*i+4]*y + a[7*i+5]*us + a[7*i+6]*uc;
        x[0] = z[0]; x[1] = z[1]; x[2] = z[2]; prev = y;
    }
    return 0;
}
'''
_dir = tempfile.mkdtemp()
Path(_dir, 'k.c').write_text(KERNEL)
subprocess.run(['cc', '-O2', '-std=c11', '-ffp-contract=off', '-shared', '-fPIC', f'{_dir}/k.c', '-o', f'{_dir}/k.so', '-lm'], check=True)
_run = ctypes.CDLL(f'{_dir}/k.so').run
_run.restype = ctypes.c_long


def generator(pair, shunt):
    """Continuous equations on (x1, x2, x3, main word a, delayed copy b, u sin, u cos)."""
    q, main, copy = (Q+D*W2, R+D*W/math.tan(W/2), D*W/math.sin(W/2)) if pair else (Q, R, 0.)
    M = np.zeros((7, 7))
    M[0, [3, 5]] = -1, 1                       # x1' = u - a
    M[1, [0, 1, 2]] = P, -shunt, -W2           # x2' = p x1 - w^2 x3 - (T/tau) x2
    M[2, [0, 1, 3, 4]] = q, 1, -main, copy     # x3' = q x1 + x2 - main a + copy b
    M[5, 6], M[6, 5] = OMEGA, -OMEGA
    return M


def clock_map(pair, shunt):
    """First half a = b = previous word, second half a = new word. Columns: x, previous, new, u sin, u cos."""
    E = expm(generator(pair, shunt)/2)
    A, Ba, Bb, Bu, Rot = E[:3, :3], E[:3, 3], E[:3, 4], E[:3, 5:], E[5:, 5:]
    return np.column_stack((A@A, A@(Ba+Bb)+Bb, Ba, A@Bu+Bu@Rot))


def replay(pair, phase, level_db=-.4, protect=True, thr=H, delay=0, post=False, clean=False, watch=(0, 0), end=END, flash_sensor=False):
    m = np.ascontiguousarray(np.stack((clock_map(pair, 0.), clock_map(pair, 16.))))
    k = OMEGA*np.arange(4000)+2*math.pi*phase/64
    sc = np.ascontiguousarray(np.column_stack((np.sin(k), np.cos(k))))
    total = END+8*BLOCK if post else end
    words, flags = np.zeros(8*BLOCK, np.int8), np.zeros(8*BLOCK, np.int8)
    trace, out = np.zeros((max(1, watch[1]-watch[0]), 6)), np.zeros(7)
    ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p)
    _run(ctypes.c_long(total), ctypes.c_long(min(END, end)), ptr(m), ctypes.c_double(0. if pair else D), ptr(sc),
         ctypes.c_double(.5 if clean else 10**(level_db/20)), ctypes.c_int(not clean), ctypes.c_int(protect),
         ctypes.c_double(thr), ctypes.c_int(delay), ctypes.c_long(watch[0]), ctypes.c_long(watch[1]), ptr(trace),
         ptr(words) if post else None, ptr(flags) if post else None, ptr(out), ctypes.c_int(flash_sensor))
    keys = ('stop', 'first_over', 'first_trip', 'trips', 'closed', 'excursions')
    return dict(zip(keys, map(int, out[:6])), peak3=out[6], words=words, flags=flags, trace=trace)


def meter(words):
    """Carrier power and SNDR within 20 MHz for each of 8 blocks: Kaiser 17, +-6 bins, linear sums."""
    v = words.reshape(8, BLOCK)/15.
    p = np.abs(np.fft.rfft((v-v.mean(1, keepdims=True))*np.kaiser(BLOCK, 17)))**2
    k = np.arange(p.shape[1])
    carrier = np.abs(k-round(BLOCK*23/4000)) <= 6
    noise = (k > 6) & (k <= BLOCK//32) & ~carrier
    s = p[:, carrier].sum(1)
    return 10*np.log10(s), 10*np.log10(s/p[:, noise].sum(1))


def entry_end(flags):
    run = 0
    for i, f in enumerate(flags[:512]):
        run = 0 if f else run+1
        if run == 24:
            return i+1
    return 0


if __name__ == '__main__':
    ref = {int(r['phase']): r for r in csv.DictReader(open('results/phase4/phase_outcomes.csv'))}
    archive = {r['phase']: r for r in json.load(open('results/phase4/restore.json'))}
    for pair, top in ((False, 'direct'), (True, 'pair')):
        off = [replay(pair, i, protect=False) for i in range(64)]
        on = [replay(pair, i, post=True) for i in range(64)]
        quiet = [replay(pair, i, level_db=-.6) for i in range(64)]
        bare = [replay(pair, i, level_db=-.6, protect=False) for i in range(64)]
        stopped = [i for i in range(64) if off[i]['stop']]
        failed = [i for i in stopped if on[i]['stop']]
        rescued = [i for i in stopped if not on[i]['stop']]
        want = lambda i, key: int(ref[i][f'{top}_{key}_clocks']) if ref[i][f'{top}_{key}'] == 'guard' else 0
        print(f'{top}: unprotected stops {len(stopped)}/64, rescued {len(rescued)}/{len(stopped)}, E015 stops at phases {failed}')
        print(f'{top}: stop clocks equal to phase_outcomes.csv in {sum(off[i]["stop"] == want(i, "off") for i in range(64))}/64 unprotected '
              f'and {sum(on[i]["stop"] == want(i, "on") for i in range(64))}/64 protected runs; '
              f'trip counts equal in {sum(on[i]["trips"] == int(ref[i][top+"_trips"]) for i in range(64))}/64')
        print(f'{top}: at -0.6 dB, E015 runs with a trip {sum(r["trips"] > 0 for r in quiet)}, with a stop {sum(r["stop"] > 0 for r in quiet)}; '
              f'largest sampled |x3| without protection {max(r["peak3"] for r in bare):.6f} (phases 2, 7: {bare[2]["peak3"]:.6f}, {bare[7]["peak3"]:.6f})')
        ends = [entry_end(on[i]['flags']) for i in range(64) if not on[i]['stop']]
        same = sum(entry_end(on[i]['flags']) == int(ref[i][top+'_entry']) for i in range(64) if not on[i]['stop'])
        print(f'{top}: 24 clean decisions first complete at offset (runs): {sorted((e, ends.count(e)) for e in set(ends))}; equal to the archive in {same}/{len(ends)}')
        first, worst, gains, relapse = [], [], [], 0
        for i in rescued:
            control = replay(pair, i, protect=False, clean=True, post=True)
            (s1, q1), (s0, q0) = meter(on[i]['words']), meter(control['words'])
            ok = (on[i]['flags'].reshape(8, BLOCK) == 0).all(1) & (np.abs(s1-s0) <= .25) & (q0-q1 <= 3)
            pairs = [b for b in range(7) if ok[b] and ok[b+1]]
            first.append(pairs[0]+1 if pairs else 0)
            relapse += bool(pairs) and not ok[pairs[0]:].all()
            worst.append((q0-q1).max()); gains.append(np.abs(s1-s0).max())
            if not pair and i in archive:
                h = hashlib.sha256(on[i]['words'].tobytes()).hexdigest() == archive[i]['recovery']['sha256_int8']
                hc = hashlib.sha256(control['words'].tobytes()).hexdigest() == archive[i]['control']['sha256_int8']
                print(f'direct phase {i}: first excursion {off[i]["first_over"]}, unprotected stop {off[i]["stop"]}, first trip {on[i]["first_trip"]}, '
                      f'trips {on[i]["trips"]}, clocks closed {on[i]["closed"]}, excursions {on[i]["excursions"]}; worst SNDR change {-(q0-q1).max():.3f} dB '
                      f'(archive {min(b["sndr_delta_db"] for b in archive[i]["blocks"]):.3f}); restored and control word hashes equal to archive: {h}, {hc}')
        print(f'{top}: of {len(rescued)} rescued runs, first passing pair of blocks starts at block (runs): {sorted((f, first.count(f)) for f in set(first))}, a later block fails in {relapse}; '
              f'largest SNDR loss in any of the 8 blocks {max(worst):.3f} dB at phase {rescued[int(np.argmax(worst))]}; largest gain change {max(gains):.6f} dB')
        if pair:
            print(f'pair phase 55: unprotected stop {off[55]["stop"]}, first trip {on[55]["first_trip"]}, protected stop {on[55]["stop"]}, trips {on[55]["trips"]}')
    # Direct phase 2 around the first trip.
    t = replay(False, 2, watch=(29594, 29680), end=29680)['trace']
    late = replay(False, 2, delay=1, watch=(29594, 29680), end=29680)['trace']
    row = t[29610-29594]
    closed = t[:64, 5].astype(int)
    starts = [29594+k for k in range(1, 64) if closed[k] and not closed[k-1]]
    print(f'direct phase 2, decision 29610: x2 {row[1]:.4f}, x3 {row[2]:.4f}, flash {row[3]:.4f}; closures start at {starts}, '
          f'{closed.sum()} closed clocks in 29594..29657; x2 at 29614 {t[20, 1]:.5f}')
    print('direct phase 2: closing one clock later first changes the word at decision', 29594+int(np.flatnonzero(t[:, 4] != late[:, 4])[0]))
    x, yprev, y = t[15, :3], t[14, 4], t[15, 4]                       # state and words at decision 29609
    amp, arg = 10**(-.02), OMEGA*(29609 % 4000)+2*math.pi*2/64
    G = generator(False, 0.)
    def x3_at(s):
        z = np.r_[x, yprev, yprev, amp*math.sin(arg), amp*math.cos(arg)]
        if s > .5:
            z = expm(G/2)@z; z[3] = y; s -= .5
        return (expm(G*s)@z)[2]
    lo, hi = 0., 1.
    for _ in range(40):
        mid = (lo+hi)/2
        lo, hi = (mid, hi) if abs(x3_at(mid)) <= H else (lo, mid)
    half = np.r_[row[:3], t[15, 4], t[15, 4], amp*math.sin(arg+OMEGA), amp*math.cos(arg+OMEGA)]
    print(f'direct phase 2: |x3| first exceeds 4.179 at {29609+hi:.5f}, {1-hi:.3f} clock before the sampled trip; '
          f'x2 half a clock after closing {(expm(generator(False, 16.)/2)@half)[1]:.5f}')
```

</details>

<details>
<summary>Output of switch_review.py on the review machine</summary>

```text
direct: unprotected stops 63/64, rescued 63/63, E015 stops at phases []
direct: stop clocks equal to phase_outcomes.csv in 64/64 unprotected and 64/64 protected runs; trip counts equal in 64/64
direct: at -0.6 dB, E015 runs with a trip 0, with a stop 0; largest sampled |x3| without protection 3.864027 (phases 2, 7: 3.382578, 3.425661)
direct: 24 clean decisions first complete at offset (runs): [(24, 60), (25, 4)]; equal to the archive in 64/64
direct phase 2: first excursion 3603, unprotected stop 1258781, first trip 29610, trips 72, clocks closed 361, excursions 186547; worst SNDR change -0.767 dB (archive -0.767); restored and control word hashes equal to archive: True, True
direct phase 7: first excursion 3936, unprotected stop 1136503, first trip 48991, trips 129, clocks closed 582, excursions 188604; worst SNDR change -0.817 dB (archive -0.817); restored and control word hashes equal to archive: True, True
direct: of 63 rescued runs, first passing pair of blocks starts at block (runs): [(1, 59), (2, 4)], a later block fails in 0; largest SNDR loss in any of the 8 blocks 1.649 dB at phase 3; largest gain change 0.000075 dB
pair: unprotected stops 61/64, rescued 56/61, E015 stops at phases [13, 23, 45, 55, 62]
pair: stop clocks equal to phase_outcomes.csv in 64/64 unprotected and 64/64 protected runs; trip counts equal in 64/64
pair: at -0.6 dB, E015 runs with a trip 0, with a stop 0; largest sampled |x3| without protection 3.173492 (phases 2, 7: 3.173492, 2.079661)
pair: 24 clean decisions first complete at offset (runs): [(24, 53), (25, 4), (26, 1), (51, 1)]; equal to the archive in 59/59
pair: of 56 rescued runs, first passing pair of blocks starts at block (runs): [(1, 50), (2, 6)], a later block fails in 0; largest SNDR loss in any of the 8 blocks 1.508 dB at phase 10; largest gain change 0.000056 dB
pair phase 55: unprotected stop 1260892, first trip 148514, protected stop 148592, trips 6
direct phase 2, decision 29610: x2 2.3673, x3 4.3657, flash 3.4042; closures start at [29610, 29616, 29627, 29633], 17 closed clocks in 29594..29657; x2 at 29614 0.06179
direct phase 2: closing one clock later first changes the word at decision 29612
direct phase 2: |x3| first exceeds 4.179 at 29609.21346, 0.787 clock before the sampled trip; x2 half a clock after closing -0.00268
```

</details>

**`threshold_sweep.py`.** Rescue counts against the trigger level, and the flash-referred rule E027. Imports `switch_review.py`. Run `python threshold_sweep.py`. Takes about five minutes.

<details>
<summary>threshold_sweep.py</summary>

```python
"""How do the rescue counts depend on the trigger level? Reviewer experiment at 8b2dc61, binary64, 2^21 clocks.

Same rule as E015 (sample |x3|, close at once, T/16, at least four clocks, release at 0.8 of the trigger) with only
the trigger level changed. The last two lines sense the flash input instead, at 3.217: the repository's E027.
Needs switch_review.py in the same folder. Run from the repository root.
"""
from switch_review import replay

for pair, top, levels in ((False, 'direct', (3.9, 4.0, 4.1, 4.179, 4.25, 4.3, 4.4, 4.5, 4.75, 5.0, 6.0)),
                          (True, 'pair', (3.2, 3.217, 3.25, 3.3, 3.35, 3.4, 3.5, 3.6, 3.7, 3.8, 3.9, 4.0, 4.1, 4.179, 4.25, 4.3, 4.5, 5.0))):
    off = [replay(pair, i, protect=False)['stop'] for i in range(64)]
    stopped = [i for i in range(64) if off[i]]
    for thr in levels:
        loud = [replay(pair, i, thr=thr)['stop'] for i in range(64)]
        quiet = [replay(pair, i, level_db=-.6, thr=thr) for i in range(64)]
        bad = [i for i in stopped if loud[i]]
        new = [i for i in range(64) if loud[i] and not off[i]]
        print(f'{top:6s} trigger {thr:5.3f}: quiet runs tripped {sum(r["trips"] > 0 for r in quiet):2d}/64, rescued {len(stopped)-len(bad)}/{len(stopped)}, '
              f'still stopping {bad}, earlier than unprotected {[i for i in bad if loud[i] < off[i]]}'
              + (f', stops where the unprotected run finished {new}' if new else ''), flush=True)
for pair, top in ((False, 'direct'), (True, 'pair')):
    off = [replay(pair, i, protect=False)['stop'] for i in range(64)]
    loud = [replay(pair, i, thr=3.217, flash_sensor=True) for i in range(64)]
    quiet = [replay(pair, i, level_db=-.6, thr=3.217, flash_sensor=True) for i in range(64)]
    stopped = [i for i in range(64) if off[i]]
    print(f'{top:6s} flash input sensed at 3.217 (E027): quiet runs tripped {sum(r["trips"] > 0 for r in quiet)}/64, rescued '
          f'{sum(not loud[i]["stop"] for i in stopped)}/{len(stopped)}, still stopping {[i for i in stopped if loud[i]["stop"]]}, '
          f'most clocks closed in one run {max(r["closed"] for r in loud)}')
```

</details>

<details>
<summary>Output of threshold_sweep.py on the review machine</summary>

```text
direct trigger 3.900: quiet runs tripped  0/64, rescued 63/63, still stopping [], earlier than unprotected []
direct trigger 4.000: quiet runs tripped  0/64, rescued 63/63, still stopping [], earlier than unprotected []
direct trigger 4.100: quiet runs tripped  0/64, rescued 63/63, still stopping [], earlier than unprotected []
direct trigger 4.179: quiet runs tripped  0/64, rescued 63/63, still stopping [], earlier than unprotected []
direct trigger 4.250: quiet runs tripped  0/64, rescued 63/63, still stopping [], earlier than unprotected []
direct trigger 4.300: quiet runs tripped  0/64, rescued 63/63, still stopping [], earlier than unprotected []
direct trigger 4.400: quiet runs tripped  0/64, rescued 63/63, still stopping [], earlier than unprotected []
direct trigger 4.500: quiet runs tripped  0/64, rescued 63/63, still stopping [], earlier than unprotected []
direct trigger 4.750: quiet runs tripped  0/64, rescued 63/63, still stopping [], earlier than unprotected []
direct trigger 5.000: quiet runs tripped  0/64, rescued 61/63, still stopping [27, 59], earlier than unprotected []
direct trigger 6.000: quiet runs tripped  0/64, rescued 34/63, still stopping [4, 6, 9, 15, 17, 18, 19, 21, 23, 25, 27, 29, 30, 36, 38, 43, 46, 49, 50, 51, 52, 53, 55, 56, 57, 58, 59, 61, 62], earlier than unprotected []
pair   trigger 3.200: quiet runs tripped  0/64, rescued 61/61, still stopping [], earlier than unprotected []
pair   trigger 3.217: quiet runs tripped  0/64, rescued 61/61, still stopping [], earlier than unprotected []
pair   trigger 3.250: quiet runs tripped  0/64, rescued 61/61, still stopping [], earlier than unprotected []
pair   trigger 3.300: quiet runs tripped  0/64, rescued 61/61, still stopping [], earlier than unprotected []
pair   trigger 3.350: quiet runs tripped  0/64, rescued 61/61, still stopping [], earlier than unprotected []
pair   trigger 3.400: quiet runs tripped  0/64, rescued 59/61, still stopping [4, 36], earlier than unprotected [36]
pair   trigger 3.500: quiet runs tripped  0/64, rescued 56/61, still stopping [4, 13, 27, 36, 45], earlier than unprotected [36]
pair   trigger 3.600: quiet runs tripped  0/64, rescued 56/61, still stopping [4, 13, 27, 36, 59], earlier than unprotected [36]
pair   trigger 3.700: quiet runs tripped  0/64, rescued 56/61, still stopping [4, 13, 27, 36, 59], earlier than unprotected []
pair   trigger 3.800: quiet runs tripped  0/64, rescued 57/61, still stopping [13, 27, 45, 59], earlier than unprotected []
pair   trigger 3.900: quiet runs tripped  0/64, rescued 59/61, still stopping [13, 45], earlier than unprotected []
pair   trigger 4.000: quiet runs tripped  0/64, rescued 60/61, still stopping [45], earlier than unprotected []
pair   trigger 4.100: quiet runs tripped  0/64, rescued 56/61, still stopping [13, 23, 45, 55, 62], earlier than unprotected [55]
pair   trigger 4.179: quiet runs tripped  0/64, rescued 56/61, still stopping [13, 23, 45, 55, 62], earlier than unprotected [55]
pair   trigger 4.250: quiet runs tripped  0/64, rescued 54/61, still stopping [5, 13, 30, 37, 41, 45, 62], earlier than unprotected []
pair   trigger 4.300: quiet runs tripped  0/64, rescued 55/61, still stopping [5, 9, 13, 37, 41, 45], earlier than unprotected []
pair   trigger 4.500: quiet runs tripped  0/64, rescued 44/61, still stopping [0, 2, 5, 9, 13, 14, 17, 25, 32, 34, 37, 41, 45, 46, 49, 52, 57], earlier than unprotected []
pair   trigger 5.000: quiet runs tripped  0/64, rescued 27/61, still stopping [0, 1, 3, 4, 5, 8, 10, 11, 14, 17, 18, 19, 20, 23, 28, 29, 32, 35, 36, 37, 39, 40, 41, 42, 44, 45, 46, 49, 50, 51, 52, 55, 56, 59], earlier than unprotected []
direct flash input sensed at 3.217 (E027): quiet runs tripped 0/64, rescued 63/63, still stopping [], most clocks closed in one run 2441
pair   flash input sensed at 3.217 (E027): quiet runs tripped 0/64, rescued 61/61, still stopping [], most clocks closed in one run 4679
```

</details>

**`threshold_enclosure.py`.** The repository's own integer enclosure with the trigger level, and optionally the sensed node, changed in a scratch export. Run `python threshold_enclosure.py /path/to/empty/scratch 3217 direct flash`. Takes two to four minutes per setting.

<details>
<summary>threshold_enclosure.py</summary>

```python
"""Rerun the repository's own integer enclosure (phase4/transfer.py and transfer.c) with one constant changed.

Reviewer check at 8b2dc61. Exports the committed tree to a scratch folder, replaces the trigger level 4.179 in
transfer.c by the value given, and encloses all 64 phases of one model at -0.6 and -0.4 dB with and without the
switch. With "flash" the detector reads the flash input x3 - D*y instead of x3 (two expressions changed; in the
paired model the two are the same node). Nothing in the repository is modified.
Run from the repository root:  python threshold_enclosure.py /path/to/empty/scratch 3300 pair x3
                               python threshold_enclosure.py /path/to/empty/scratch 3217 direct flash
"""
import subprocess, sys
from pathlib import Path

root, scratch, level, model, sensor = Path.cwd(), Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
work = scratch/f'tree{level}{model}{sensor}'
work.mkdir(parents=True)
subprocess.run(f'git archive HEAD | tar -x -C "{work}"', shell=True, check=True, cwd=root)
source = work/'phase4/transfer.c'
text = source.read_text()
assert '#define H (4179*(D/1000))' in text
text = text.replace('#define H (4179*(D/1000))', f'#define H ({level}*(D/1000))')
if sensor == 'flash':
    assert text.count('if(mag(y)-7*r>limit)') == 1 and text.count('else if(mag(y)+7*r<=limit)') == 1
    text = text.replace('if(mag(y)-7*r>limit)', 'if(mag(z)-e>limit)').replace('else if(mag(y)+7*r<=limit)', 'else if(mag(z)+e<=limit)')
source.write_text(text)
code = '''
from phase4.transfer import test
quiet = loud = 0
stops, unresolved, bad, earlier, entries = [], [], [], [], []
for i in range(64):
    q = {r['policy']: r for r in test(i, -6, PAIR)}
    l = {r['policy']: r for r in test(i, -4, PAIR)}
    unresolved += [(i, r['status']) for r in (*q.values(), *l.values()) if r['status'] not in ('enclosed', 'guard')]
    quiet += q['E015']['trips'] > 0 or q['E015']['status'] != 'enclosed'
    if l['OFF']['status'] == 'guard':
        stops.append(i)
        if l['E015']['status'] != 'enclosed':
            bad.append(i)
            earlier += [i] if l['E015']['completed'] < l['OFF']['completed'] else []
        else:
            entries.append(l['E015']['entry_end'])
print('MODEL model, SENSOR sensed at', LEVEL/1000, ': quiet runs tripped or stopped', quiet, '/ 64; loud unprotected stops', len(stops),
      '; rescued', len(stops)-len(bad), '; still stopping', bad, '; earlier than unprotected', earlier,
      '; unresolved enclosures', unresolved, '; latest 24-clean-decision offset', max(entries, default=None))
'''.replace('LEVEL', str(level)).replace('PAIR', str(model == 'pair')).replace('MODEL', model).replace('SENSOR', sensor)
subprocess.run([sys.executable, '-c', code], cwd=work, check=True)
```

</details>

<details>
<summary>Output of threshold_enclosure.py on the review machine</summary>

```text
direct model, flash sensed at 3.217 : quiet runs tripped or stopped 0 / 64; loud unprotected stops 63 ; rescued 63 ; still stopping [] ; earlier than unprotected [] ; unresolved enclosures [] ; latest 24-clean-decision offset 26
pair model, x3 sensed at 3.217 : quiet runs tripped or stopped 0 / 64; loud unprotected stops 61 ; rescued 61 ; still stopping [] ; earlier than unprotected [] ; unresolved enclosures [] ; latest 24-clean-decision offset 27
pair model, x3 sensed at 3.3 : quiet runs tripped or stopped 0 / 64; loud unprotected stops 61 ; rescued 61 ; still stopping [] ; earlier than unprotected [] ; unresolved enclosures [] ; latest 24-clean-decision offset 26
pair model, x3 sensed at 4.0 : quiet runs tripped or stopped 0 / 64; loud unprotected stops 61 ; rescued 60 ; still stopping [45] ; earlier than unprotected [] ; unresolved enclosures [] ; latest 24-clean-decision offset 30
pair model, x3 sensed at 4.179 : quiet runs tripped or stopped 0 / 64; loud unprotected stops 61 ; rescued 56 ; still stopping [13, 23, 45, 55, 62] ; earlier than unprotected [55] ; unresolved enclosures [] ; latest 24-clean-decision offset 51
direct model, x3 sensed at 4.179 : quiet runs tripped or stopped 0 / 64; loud unprotected stops 63 ; rescued 63 ; still stopping [] ; earlier than unprotected [] ; unresolved enclosures [] ; latest 24-clean-decision offset 25
done
```

</details>

**`prefix_review.py`.** Linear-programming bound and real trajectories for the number of clean decisions. Run `python prefix_review.py`. Takes about two minutes.

<details>
<summary>prefix_review.py</summary>

```python
"""How many clean decisions are needed after restoration? Reviewer check at 8b2dc61. Floating point, not a proof.

Inputs are continuous and piecewise linear with |u| <= 0.5 and slope <= 0.0181 per clock, a subclass of the
theorem's. For a prefix of k clean decisions and each later decision n, a linear program maximises the flash
input v_n over every start in the +-32 box, every previous word in [-1, 1], every allowed input and every
rounding error in +-1/15, given that decisions 0..n-1 were clean (|v| <= 16/15, |x3| <= 4.179). An optimum at
or below 16/15 for all n >= k means that no first excursion can follow k clean decisions in this relaxation.
LP optima above the limit are then replayed through the real quantizer to look for actual trajectories.
Run:  python prefix_review.py
"""
import math
from functools import lru_cache
import numpy as np
from scipy.linalg import expm
from scipy.optimize import linprog

P, Q, R, W2, D = 0.6131436144012371, 1.6875583496182172, 2.3212912842376277, 0.023131885315053186, 0.9614542784091373
W, LIM, TRIP, PEAK, SLEW, N = math.sqrt(W2), 16/15, 4.179, .5, .0181, 48
LEVELS = np.r_[0, (2*np.arange(16)-15)/15]


@lru_cache(None)
def clock_map(pair):
    """x' = F x + gp*prev + gy*y + gu*u_n + gd*(u_{n+1}-u_n), with u linear across the clock."""
    q, main, copy = (Q+D*W2, R+D*W/math.tan(W/2), D*W/math.sin(W/2)) if pair else (Q, R, 0.)
    M = np.zeros((7, 7))
    M[0, [3, 5]] = -1, 1
    M[1, [0, 2]] = P, -W2
    M[2, [0, 1, 3, 4]] = q, 1, -main, copy
    M[5, 6] = 1                                    # u' = slope
    E = expm(M/2)
    A, Ba, Bb, Bu, Bs = E[:3, :3], E[:3, 3], E[:3, 4], E[:3, 5], E[:3, 6]
    return A@A, A@(Ba+Bb)+Bb, Ba, A@Bu+Bu, A@Bs+Bs+Bu/2, (0. if pair else D)


@lru_cache(None)
def affine(pair):
    """x_n and v_n as linear functions of theta = (x0[3], prev0, e[N], u[N+1])."""
    F, gp, gy, gu, gd, d = clock_map(pair)
    size = 4+N+N+1
    x = np.zeros((3, size)); x[:, :3] = np.eye(3)
    prev = np.zeros(size); prev[3] = 1
    xs, vs = [], []
    for n in range(N):
        v = x[2]-d*prev
        y = v.copy(); y[4+n] += 1                  # word = flash input + rounding error
        xs.append(x); vs.append(v)
        un = np.zeros(size); un[4+N+n] = 1
        du = np.zeros(size); du[4+N+n+1] = 1; du -= un
        x = F@x+np.outer(gp, prev)+np.outer(gy, y)+np.outer(gu, un)+np.outer(gd, du)
        prev = y
    return xs, vs, size


def worst(pair, n, target):
    xs, vs, size = affine(pair)
    rows, rhs = [], []
    for i in range(n):                             # every decision before n is clean
        for r, b in ((vs[i], LIM), (xs[i][2], TRIP)):
            rows += [r, -r]; rhs += [b, b]
    for i in range(N):                             # input slope
        r = np.zeros(size); r[4+N+i+1], r[4+N+i] = 1, -1
        rows += [r, -r]; rhs += [SLEW, SLEW]
    bounds = [(-32, 32)]*3+[(-1, 1)]+[(-1/15, 1/15)]*N+[(-PEAK, PEAK)]*(N+1)
    res = linprog(-(vs[n] if target == 'flash' else xs[n][2]), A_ub=np.array(rows), b_ub=np.array(rhs), bounds=bounds, method='highs')
    assert res.status == 0, res.message
    return -res.fun, res.x


def clean_run(pair, theta):
    """Replay through the real quantizer (upper ties). Returns the number of clean decisions and what ended them."""
    F, gp, gy, gu, gd, d = clock_map(pair)
    x, prev, u = theta[:3].copy(), theta[3], theta[4+N:]
    for n in range(N):
        v = x[2]-d*prev
        if abs(v) > LIM or abs(x[2]) > TRIP or np.abs(x).max() > 32:
            return n, v, x[2]
        y = (2*min(15, max(0, math.floor((v+1)*7.5+.5)))-15)/15
        x = F@x+gp*prev+gy*y+gu*u[n]+gd*(u[n+1]-u[n])
        prev = y
    return N, 0., 0.


if __name__ == '__main__':
    rng = np.random.default_rng(20261215)
    for pair in (False, True):
        name = 'pair' if pair else 'direct'
        table = {n: (worst(pair, n, 'flash'), worst(pair, n, 'x3')) for n in range(1, N)}
        print(f'{name}: LP bound on the first decision after k clean ones (later decisions are constrained more, so n = k is the worst)')
        for k in range(1, 13):
            v = max(table[n][0][0] for n in range(k, N))
            x3 = max(table[n][1][0] for n in range(k, N))
            print(f'  k={k:2d}  |v| <= {v:8.4f}  |x3| <= {x3:8.4f}  {"excursion or trip not excluded" if v > LIM or x3 > TRIP else "excluded"}')
        best = {}
        for n in range(1, 7):
            theta = table[n][0][1]
            for trial in range(20000):
                t = theta.copy()
                if trial:
                    t[:3] += rng.normal(0, .003*(1+trial % 7), 3)
                t[:3] = np.clip(t[:3], -32, 32)
                t[3] = LEVELS[np.argmin(np.abs(LEVELS-t[3]))] if trial % 2 == 0 else rng.choice(LEVELS)
                count, v, x3 = clean_run(pair, t)
                if 0 < count < N and count not in best:
                    best[count] = (v, x3, t[:4].round(6).tolist())
        for count in sorted(best):
            v, x3, start = best[count]
            print(f'  real trajectory with {count} clean decisions, then v = {v:+.4f}, x3 = {x3:+.4f}; start (x1, x2, x3, previous word) = {start}')
```

</details>

<details>
<summary>Output of prefix_review.py on the review machine</summary>

```text
direct: LP bound on the first decision after k clean ones (later decisions are constrained more, so n = k is the worst)
  k= 1  |v| <=  98.4601  |x3| <=  97.3705  excursion or trip not excluded
  k= 2  |v| <=  11.3989  |x3| <=  12.2330  excursion or trip not excluded
  k= 3  |v| <=   1.7774  |x3| <=   2.7389  excursion or trip not excluded
  k= 4  |v| <=   1.0782  |x3| <=   2.0396  excursion or trip not excluded
  k= 5  |v| <=   0.9443  |x3| <=   1.5829  excluded
  k= 6  |v| <=   0.9186  |x3| <=   1.5511  excluded
  k= 7  |v| <=   0.8407  |x3| <=   1.4624  excluded
  k= 8  |v| <=   0.8377  |x3| <=   1.3816  excluded
  k= 9  |v| <=   0.8373  |x3| <=   1.3809  excluded
  k=10  |v| <=   0.8342  |x3| <=   1.3775  excluded
  k=11  |v| <=   0.8341  |x3| <=   1.3747  excluded
  k=12  |v| <=   0.8330  |x3| <=   1.3743  excluded
  real trajectory with 1 clean decisions, then v = +98.1475, x3 = +97.1861; start (x1, x2, x3, previous word) = [32.0, 32.0, -2.028121, -1.0]
  real trajectory with 2 clean decisions, then v = +11.1388, x3 = +10.1773; start (x1, x2, x3, previous word) = [14.163472, -31.997936, -2.022239, -1.0]
  real trajectory with 3 clean decisions, then v = +1.7753, x3 = +2.7368; start (x1, x2, x3, previous word) = [0.255908, -1.657742, 0.105093, -1.0]
pair: LP bound on the first decision after k clean ones (later decisions are constrained more, so n = k is the worst)
  k= 1  |v| <=  99.1691  |x3| <=  99.1691  excursion or trip not excluded
  k= 2  |v| <=  11.3145  |x3| <=  11.3145  excursion or trip not excluded
  k= 3  |v| <=   1.7778  |x3| <=   1.7778  excursion or trip not excluded
  k= 4  |v| <=   1.0787  |x3| <=   1.0787  excursion or trip not excluded
  k= 5  |v| <=   0.9450  |x3| <=   0.9450  excluded
  k= 6  |v| <=   0.9192  |x3| <=   0.9192  excluded
  k= 7  |v| <=   0.8414  |x3| <=   0.8414  excluded
  k= 8  |v| <=   0.8383  |x3| <=   0.8383  excluded
  k= 9  |v| <=   0.8380  |x3| <=   0.8380  excluded
  k=10  |v| <=   0.8348  |x3| <=   0.8348  excluded
  k=11  |v| <=   0.8348  |x3| <=   0.8348  excluded
  k=12  |v| <=   0.8336  |x3| <=   0.8336  excluded
  real trajectory with 1 clean decisions, then v = +98.8565, x3 = +98.8565; start (x1, x2, x3, previous word) = [32.0, 32.0, -1.066667, -1.0]
  real trajectory with 2 clean decisions, then v = +11.0019, x3 = +11.0019; start (x1, x2, x3, previous word) = [13.99797, -32.0, -1.066667, -1.0]
  real trajectory with 3 clean decisions, then v = +1.7516, x3 = +1.7516; start (x1, x2, x3, previous word) = [0.214551, -1.572214, 1.064023, -1.0]
```

</details>

**`pole_review.py`.** Float recomputation of the gains in the conditional bound with a DAC3 copy pole. Run `python pole_review.py`. Takes a few seconds.

<details>
<summary>pole_review.py</summary>

```python
"""Float recomputation of the three gains behind the conditional flash bound, with and without a DAC3 copy pole.

Reviewer check at 8b2dc61. The matrices come from scipy.linalg.expm of the continuous equations written out
below; nothing is imported from the repository. Sums are truncated at 200 lags and the slew kernel uses a
4,000-point midpoint rule, so the totals are estimates, not upper bounds.
Run:  python pole_review.py
"""
import math
import numpy as np
from scipy.linalg import expm

P, Q, R, W2, D = 0.6131436144012371, 1.6875583496182172, 2.3212912842376277, 0.023131885315053186, 0.9614542784091373
W = math.sqrt(W2)
q, MAIN, COPY = Q+D*W2, R+D*W/math.tan(W/2), D*W/math.sin(W/2)     # retuned pair


def gains(ps):
    tau = ps/1562.5
    # z = (x1, x2, x3, b, a, t, u): b is the DAC3 copy, a the main word, t the copy's target, u a constant input.
    M = np.zeros((7, 7))
    M[0, [4, 6]] = -1, 1
    M[1, [0, 2]] = P, -W2
    M[2, [0, 1, 4, 3]] = q, 1, -MAIN, COPY
    if ps:
        M[3, [3, 5]] = -1/tau, 1/tau
    E = expm(M/2)
    if not ps:                      # ideal copy: b jumps to its target at the clock boundary
        E = E.copy()
    def clock(x, b, prev, y, u):
        z = np.r_[x, b if ps else prev, prev, prev, u]
        z = E@z
        z[4] = y
        z = E@z
        return z[:3], z[3]
    # Linear one-clock map on w = (x, prev, b) with word y and input u.
    basis = np.eye(7)
    cols = []
    for k in range(7):               # order x1 x2 x3 prev b y u
        e = basis[k]
        x, b = clock(e[:3], e[4], e[3], e[5], e[6])
        cols.append(np.r_[x, e[5], b if ps else e[5]])
    T = np.array(cols).T
    Aw, By, Bu = T[:, :5], T[:, 5], T[:, 6]
    C = np.array([0, 0, 1., 0, 0])
    A = Aw+np.outer(By, C)           # y = x3 + e
    S = np.linalg.solve(np.eye(5)-A, Bu)          # equilibrium per unit constant input with e = 0
    assert abs(C@S-1) < 1e-9
    # Response to an input step of age t within the clock, feedback words frozen (they enter through A and By).
    Mx = M[:3, :3]
    def forcing(t):
        G = np.zeros((4, 4)); G[:3, :3] = Mx; G[0, 3] = 1
        return np.r_[expm(G*t)[:3, 3], 0, 0]
    ts = (np.arange(4000)+.5)/4000
    Rk = np.array([forcing(t)-S for t in ts])
    g = d = s = 0.
    row = C.copy()
    for _ in range(200):
        g += abs(row@By); d += np.abs(row[:3]).sum(); s += np.abs(Rk@row).mean()
        row = row@A
    return g, d, s, .636+(1/15+.005)*g+.0248*s+.004*d


if __name__ == '__main__':
    print('pole   word gain   state gain  slew gain   0.636+(1/15+0.005)g+0.0248s+0.004d   (16/15 = 1.066667)')
    for ps in (0, 1, 2, 10):
        print('%2d ps  %.6f   %.6f    %.6f    %.6f' % (ps, *gains(ps)))
```

</details>

<details>
<summary>Output of pole_review.py on the review machine</summary>

```text
pole   word gain   state gain  slew gain   0.636+(1/15+0.005)g+0.0248s+0.004d   (16/15 = 1.066667)
 0 ps  4.494631   8.509861    2.562524    1.055705
 1 ps  4.498590   8.492584    2.558175    1.055812
 2 ps  4.502726   8.475510    2.554210    1.055942
10 ps  4.541439   8.377993    2.534327    1.057833
```

</details>

**`mutation_check.py`.** One wrong published value at a time against `make phase4-check`. Run `python mutation_check.py /path/to/empty/scratch`. Takes about twelve minutes.

<details>
<summary>mutation_check.py</summary>

```python
"""Which published numbers does `make phase4-check` recompute? Reviewer check at 8b2dc61.

Each case copies the tracked tree to a scratch folder, changes one published value, brings the SHA-256 of that
one file in the manifest up to date (as a release that had archived the wrong value would have), and runs the
CI target. Nothing in the repository is modified.
Run from the repository root:  python mutation_check.py /path/to/empty/scratch
"""
import hashlib, json, shutil, subprocess, sys
from pathlib import Path

root, scratch, R = Path.cwd(), Path(sys.argv[1]), 'results/phase4/'
CASES = [
    ('control, nothing changed', None, '', ''),
    ('pair phase 55 protected stop 148,592 -> 1,300,000', 'phase_outcomes.csv',
     'guard,1260892,guard,148592,6,0', 'guard,1260892,guard,1300000,6,0'),
    ('direct phase 30 unprotected stop 195,919 -> 196,919', 'phase_outcomes.csv',
     '30,guard,195919,enclosed', '30,guard,196919,enclosed'),
    ('pair transfer rescues 54/59 -> 59/59', 'shield_transfer.csv',
     'pair,E015,transfer,62,0,62,0,0,59,5,54,57,54,54', 'pair,E015,transfer,62,0,62,0,0,59,0,59,62,59,59'),
    ('extended run trips 3,784 -> 9,999', 'shield_extended.csv', ',29610,3784,3784,', ',29610,9999,9999,'),
    ('ledger: 251 of 256 -> 256 of 256 reach restoration', 'claims.csv',
     '251 of 256 reach restoration', '256 of 256 reach restoration'),
    ('ledger: 10 clean decisions -> 3', 'claims.csv', '10 open clean decisions suffice', '3 open clean decisions suffice'),
    ('recovery block SNDR change +0.379 -> -0.1 dB', 'restore.json', '"sndr_delta_db": 0.3785892', '"sndr_delta_db": -0.1'),
    ('quiet third-state bound 4.178163 -> 4.100000', 'thresholds.json', '4.178163', '4.100000'),
    ('conditional bound 1.058355944751 -> 1.048355944751', 'proof.json', '1.058355944751', '1.048355944751'),
    ('24-decision flash bound 0.847410912 -> 0.747410912', 'reentry.json', '"total": "0.847410912"', '"total": "0.747410912"'),
    ('seven-level study, 4 MHz SNR at -6 dB 79.58 -> 76.12', 'spectra_ext_joint.csv', ',79.577710068,', ',76.123456,'),
    ('quiet study, 4 MHz SNR at -6 dB 86.31 -> 76.12', 'spectra_joint.csv', ',86.310772529,', ',76.123456,'),
    ('first DAC branch centroid error -0.84 -> +0.5 ps', 'devices_summary.json', '-0.8416364607573144', '0.5'),
    ('held-out current-deck error 9.9e-9 -> 9.9e-5', 'gm_holdout.json', '9.92313375913767e-09', '9.92313375913767e-05'),
    ('held-out active-RC error 1.4e-8 -> 1.4e-3', 'rc_unseen.json', '1.4384895719032897e-08', '1.4384895719032897e-03'),
    ('first sustained-drive attempt inconclusive -> proved', 'induction.json',
     '"status": "inconclusive-outer-guard",', '"status": "proved-outer-closed",'),
    ('timing control error 0.179 -> 0.001', 'timing_checks.json', '0.17913346012164766', '0.00113346012164766'),
    ('folding cross power 1.09e-5 -> 0.5', 'folding.json', '1.0935121266151746e-05', '0.5'),
]
for label, name, old, new in CASES:
    work = scratch/'tree'
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    subprocess.run(f'git archive HEAD | tar -x -C "{work}"', shell=True, check=True, cwd=root)
    if name:
        path = work/R/name
        text = path.read_text(encoding='utf-8')
        assert old in text, (name, old)
        path.write_text(text.replace(old, new, 1), encoding='utf-8')
        manifest = work/R/'manifest.json'
        data = json.loads(manifest.read_text())
        for section in ('inputs', 'outputs'):
            if R+name in data[section]:
                data[section][R+name] = hashlib.sha256(path.read_bytes()).hexdigest()
        manifest.write_text(json.dumps(data, indent=2, sort_keys=True)+'\n')
    p = subprocess.run(['make', 'phase4-check', f'PYTHON={sys.executable}'], cwd=work, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    lines = p.stdout.strip().splitlines()
    where = next((l for l in reversed(lines) if 'Error' in l and 'make' not in l), '')
    print(f'{"passes  " if p.returncode == 0 else "REJECTED"} {label}' + (f'  [{where.strip()[:60]}]' if p.returncode else ''), flush=True)
shutil.rmtree(scratch/'tree', ignore_errors=True)
```

</details>

<details>
<summary>Output of mutation_check.py on the review machine</summary>

```text
passes   control, nothing changed
passes   pair phase 55 protected stop 148,592 -> 1,300,000
passes   direct phase 30 unprotected stop 195,919 -> 196,919
passes   pair transfer rescues 54/59 -> 59/59
passes   extended run trips 3,784 -> 9,999
passes   ledger: 251 of 256 -> 256 of 256 reach restoration
passes   ledger: 10 clean decisions -> 3
passes   recovery block SNDR change +0.379 -> -0.1 dB
passes   quiet third-state bound 4.178163 -> 4.100000
REJECTED conditional bound 1.058355944751 -> 1.048355944751  [ArithmeticError: proof.json changed]
REJECTED 24-decision flash bound 0.847410912 -> 0.747410912  [ArithmeticError: changed re-entry record]
passes   seven-level study, 4 MHz SNR at -6 dB 79.58 -> 76.12
passes   quiet study, 4 MHz SNR at -6 dB 86.31 -> 76.12
passes   first DAC branch centroid error -0.84 -> +0.5 ps
passes   held-out current-deck error 9.9e-9 -> 9.9e-5
passes   held-out active-RC error 1.4e-8 -> 1.4e-3
passes   first sustained-drive attempt inconclusive -> proved
passes   timing control error 0.179 -> 0.001
REJECTED folding cross power 1.09e-5 -> 0.5  [ArithmeticError: folded phase]
```

</details>

**`proof_fault.py`.** One wrong term in the primary proof module against the review program and the CI target. Run `python proof_fault.py /path/to/empty/scratch`. Takes under a minute.

<details>
<summary>proof_fault.py</summary>

```python
"""Would anything notice a wrong term in the primary conditional proof? Reviewer check at 8b2dc61.

In a scratch export, drop the sensing error from the decision term of phase4/proof.py, regenerate proof.json with
the faulty module, bring the two manifest hashes up to date and run the review program and the CI target.
Run from the repository root:  python proof_fault.py /path/to/empty/scratch
"""
import hashlib, json, subprocess, sys
from pathlib import Path

root, work = Path.cwd(), Path(sys.argv[1])/'prooftree'
work.mkdir(parents=True)
subprocess.run(f'git archive HEAD | tar -x -C "{work}"', shell=True, check=True, cwd=root)
source = work/'phase4/proof.py'
text = source.read_text()
old, new = 'decision=(Q(1, 15)+SENSE+SHIFT)*g_word', 'decision=(Q(1, 15)+SHIFT)*g_word'
assert text.count(old) == 1
source.write_text(text.replace(old, new))
run = lambda *a: subprocess.run(a, cwd=work, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
print('review_proof with the faulty proof.py:', 'passes' if run(sys.executable, '-m', 'phase4.review_proof').returncode == 0 else 'fails')
print('proof --theorem --check against the archive:', 'passes' if run(sys.executable, '-m', 'phase4.proof', '--theorem', '--check').returncode == 0 else 'fails')
print('regenerating proof.json with the fault:', 'accepted by its own controls' if run(sys.executable, '-m', 'phase4.proof', '--theorem').returncode == 0 else 'refused')
bound = json.loads((work/'results/phase4/proof.json').read_text())['nominal_pair'][0]['abs_flash_plus_shift_upper']
manifest = work/'results/phase4/manifest.json'
data = json.loads(manifest.read_text())
data['inputs']['phase4/proof.py'] = hashlib.sha256(source.read_bytes()).hexdigest()
data['outputs']['results/phase4/proof.json'] = hashlib.sha256((work/'results/phase4/proof.json').read_bytes()).hexdigest()
manifest.write_text(json.dumps(data, indent=2, sort_keys=True)+'\n')
p = run('make', 'phase4-check', f'PYTHON={sys.executable}')
print(f'make phase4-check with the regenerated record (bound now {bound}):', 'passes' if p.returncode == 0 else 'fails: '+p.stdout.strip().splitlines()[-2][:100])
```

</details>

<details>
<summary>Output of proof_fault.py on the review machine</summary>

```text
review_proof with the faulty proof.py: passes
proof --theorem --check against the archive: fails
regenerating proof.json with the fault: accepted by its own controls
make phase4-check with the regenerated record (bound now 1.053861310606): passes
```

</details>

**`ledger_commands.py`.** Every distinct ledger command in its own pristine export. Run `python ledger_commands.py /path/to/empty/scratch 1200`. Takes about half an hour.

<details>
<summary>ledger_commands.py</summary>

```python
"""Run every distinct command of results/phase4/claims.csv in its own pristine copy of the tracked tree.

Reviewer check at 8b2dc61. Reports the exit status, wall time, last output line and any tracked file the command
changed. Run from the repository root after `make .build/kernel.so`:
    python ledger_commands.py /path/to/empty/scratch [seconds allowed per command]
"""
import csv, hashlib, shutil, subprocess, sys, time
from pathlib import Path

root, scratch = Path.cwd(), Path(sys.argv[1])
limit = int(sys.argv[2]) if len(sys.argv) > 2 else None
commands = {}
for r in csv.DictReader((root/'results/phase4/claims.csv').open(encoding='utf-8')):
    commands.setdefault(r['command'], []).append(r['id'])


def digest(base):
    return {str(p.relative_to(base)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(base.rglob('*')) if p.is_file() and '.build' not in p.parts and '__pycache__' not in p.parts}


for command, ids in commands.items():
    work = scratch/'fresh'
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    subprocess.run(f'git archive HEAD | tar -x -C "{work}"', shell=True, check=True, cwd=root)
    (work/'.build').mkdir()
    shutil.copy(root/'.build/kernel.so', work/'.build/kernel.so')
    before, start = digest(work), time.time()
    try:
        p = subprocess.run([sys.executable, *command.split()[1:]], cwd=work, text=True, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=limit)
        code, text = p.returncode, p.stdout
    except subprocess.TimeoutExpired:
        code, text = f'over {limit} s', ''
    after = digest(work)
    changed = [k for k in before if after.get(k) != before[k]]
    last = (text.strip().splitlines() or [''])[-1][:70]
    print(f'{command:38s} {",".join(ids):28s} exit {code}  {time.time()-start:4.0f} s  {last}' +
          (f'  [rewrote {", ".join(changed)}]' if changed else ''), flush=True)
shutil.rmtree(scratch/'fresh', ignore_errors=True)
```

</details>

<details>
<summary>Output of ledger_commands.py on the review machine</summary>

```text
python -m phase4.thresholds --check    detect                       exit 0    99 s  flash 1 3.217 26.976 15.0965
python -m phase4.switched --check      mid                          exit 1    71 s  FileNotFoundError: [Errno 2] No such file or directory: '<scratch>/...
python -m phase4.shield                grid,burst                   exit 0   375 s  Shield checks complete 374.2 s, 643907584 KiB  [rewrote results/phase4/shield.json]
python -m phase4.transfer --check      direct,pair,extended,return  exit 1   468 s  FileNotFoundError: [Errno 2] No such file or directory: '<scratch>/...
python -m phase4.review_shield         entry                        exit 1     0 s  pair True ten clean decisions, flash and x3 bounds 0.980348 0.980348
python -m phase4.restore --check       quality                      exit 0    40 s  7 129 {'sha256_int8': '961b6afdde2761cfb58bc733b2d0ef5f0e038c76aea0f7c
python -m phase4.induction --check     sustain                      exit 0   478 s  {'phase': 7, 'extra_words': 2, 'status': 'inconclusive-outer-guard', '
python -m phase4.link --check          circuits                     exit 1     0 s  FileNotFoundError: [Errno 2] No such file or directory: '<scratch>/...
python -m phase4.rc switch             switch                       exit 1     5 s  FileNotFoundError: [Errno 2] No such file or directory: 'results/phase
python -m phase4.rc closed             finite                       exit 1     0 s  FileNotFoundError: [Errno 2] No such file or directory: 'ngspice'
python -m phase4.proof --check         idealbudget,gains            exit 1     6 s  checked results/phase4/proof.json
python -m phase4.review_proof          pole                         exit 0     4 s  gain archive comparison skipped (no file)
python -m phase4.device --check        mos,replica,ladder           exit 1     7 s  FileNotFoundError: [Errno 2] No such file or directory: 'results/phase
python -m phase4.review_device         interaction                  exit 1     0 s  FileNotFoundError: [Errno 2] No such file or directory: 'results/phase
python -m phase4.timing                jitter                       exit 0     9 s  opposite_copies 64 1.4642605899999999  [rewrote results/phase4/timing_checks.json]
python -m phase4.review_edges          folding                      exit 1     2 s  768 decisions, state/sample/peak max error, refinement, wrong sample: 
python -m phase4.spectra verify        tones,search                 exit 1     2 s  FileNotFoundError: [Errno 2] No such file or directory: 'results/phase
python -m phase4.review_spectra        shape                        exit 1     0 s  FileNotFoundError: [Errno 2] No such file or directory: 'results/phase
python -m phase4.review_grid           grid7                        exit 1     0 s  FileNotFoundError: [Errno 2] No such file or directory: 'results/phase
python -m phase4.archive               silicon                      exit 0     0 s  Checked 28 claims, phase outcomes, device classifications and search c
```

</details>

**Other commands.** Each of these ran in a scratch copy of the tracked tree.

- *Review programs on a fresh checkout:* `for m in circuit device edges proof spectra grid shield; do python -m phase4.review_$m; done`.
- *Regeneration without ngspice,* in two concurrent chains, the first through `phase4.device` and the second from `phase4.spectra reproduce`: `python -m phase4.thresholds`, `phase4.switched`, `phase4.switched --flash`, `phase4.switched --early`, `phase4.restore`, `phase4.reentry`, `phase4.transfer`, `phase4.induction`, `phase4.shield`, `phase4.proof`, `phase4.timing`, `phase4.device`, `phase4.spectra reproduce`, `phase4.scale_tones --jobs 4`, `phase4.scale_levels --jobs 4`, `phase4.scale_score`, `phase4.summarize`. Then SHA-256 of each file against `manifest.json`.
  - Identical to `local_regeneration` (15): `proof-gains.json`, `shield_archive.csv`, `shield_cases.csv`, `shield_contacts.csv`, `shield_legacy.csv`, `shield_peaks.csv`, `shield_policies.csv`, `shield_trace.csv`, `spectra_boxes.csv`, `spectra_ext_boxes.csv`, `switched.json`, `switched_early.json`, `switched_flash.json`, `timing.csv`, `transfer.csv`.
  - Different (28): `device.json`, `proof-traces.json`, `shield_blocks.csv`, `shield_splits.csv`, the four `scale_tones*.csv`, `spectra_ext_groups.csv`, the four `spectra_ext_levels_*.csv` and 15 other `spectra_*.csv` tables.
  - Not regenerated (17): `cross.json`, `device_spice.json`, `gm.json`, the four `gm_*.csv` and the ten `rc_*` records.
  - Tracked summaries rebuilt and identical to Git (11): `thresholds.json`, `restore.json`, `reentry.json`, `induction.json`, `proof.json`, `shield_extended.csv`, `shield_transfer.csv`, `phase_outcomes.csv`, `spectra_joint.csv`, `spectra_budget.csv`, `spectra_ext_joint.csv`. Different (2): `shield.json` (20 residual fields, largest change 4 × 10⁻¹⁴) and `timing_checks.json` (two fields, largest change 8 × 10⁻¹²).
- *Review programs on the regenerated records:* `python -m phase4.review_edges`, `review_shield`, `review_spectra`, `review_grid`, `python -m phase4.spectra verify`, `python -m phase4.scale_tones verify` and `python -c "from phase4.archive import audit; audit(True)"`. All pass.
- *Faults in `phase4/edges.c`,* each followed by `python -c "from phase4.review_edges import check_edges, check_folding; check_edges(); check_folding()"`: `y[2]-=amp*cos(w-h);` to `cos(w+h)`, `y[0]+=amp;` to `amp*1.0001`, and `sin(w*(e-copy))/w` to `sin(w*(e-copy))*cos(w*(e-copy))/w`. All three end in `ArithmeticError: edge or quadrature disagreement`.
- *Fault in `folding.json`:* first `base` run, `observed` multiplied by 10^0.01 and `difference_dB` raised by 0.1. The same command passes.
- *Faults in regenerated records,* each followed by `python -m phase4.review_shield`: the paired phase 55 protected stop 148592 to 148600 in `transfer.csv` (rejected), the same in `transfer.csv` and `shield_cases.csv` (rejected at `s4-p55-m4-i0-E015`), and paired phase 30 trips 31 to 32 in both (passes).
- *Fault in `spectra_noisy.csv`:* `81.175324103` to `78.175324103`, then `python -m phase4.review_spectra`. Rejected, and rejected again with the same change in `spectra_noisy_masks.csv`.
- *Ideal flash input at decision 1:* the paired generator of `switch_review.py` at 4 MHz, zero phase and peak 10^(−0.2), with the first word +1/15, gives x₃(1) = −0.14862175.
- *PDF:* text from `page.get_text()` and link targets from `page.get_links()` in PyMuPDF 2.2, in a separate environment.
