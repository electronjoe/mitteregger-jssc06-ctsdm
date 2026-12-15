# Independent review of the Phase IV experiments

| | |
|---|---|
| Review date | 2026-12-15 |
| Commit reviewed | `8b2dc614168819a3deb91cbcc47eb2bba5fc487d` (`8b2dc61`, branch `main`) |
| Scope | Commits `d77c8ab` and `890e340` (protocol and `phase4/` experiment code) |
| Reviewer | Claude (Fable 5.2), at the repository owner's request |
| Work reviewed | Produced by another AI model, Astra 6.3 (workers and coordinator, as recorded in `docs/phase-iv-results.md`), not by a human author or by this reviewer |
| Earlier reviews | [2026-12-13 review of a04a3a0](2026-12-13-a04a3a0.md), [2026-12-14 formal review of 230ec13](2026-12-14-230ec13-formal.md) |
| Companion review | [2026-12-15-8b2dc61-phase-iv-reporting.md](2026-12-15-8b2dc61-phase-iv-reporting.md) |
| Environment for reruns | macOS arm64, CPython 3.12.16, Apple clang 21, the pinned `requirements.txt`. No ngspice, no Octave, no process kit |

## Verdict

**I found no error in the experiment code I could rerun, and every protection outcome in the archive reproduces in a simulator that shares no code with the repository. The main limit is the outcome measure. Once the C₂ switch operates, a "stop" at the guard is a bounded excursion that returns, so the pair failures and the midpoint failures are not what the write-up reports.**

In order of importance:

1. With the switch operating, no run that I continued past the guard ran away. The five pair "failures" peak at \|x3\| 33.1 to 43.2, just over the guard of 32, and then complete 2²⁷ clocks. The repository's own kernel shows the same with its guard constant raised.
2. The pair is tested with a threshold certified for the other topology. Placed against the pair's own quiet level, the rule keeps all 64 starts under the guard for 2²⁷ clocks.
3. The certified detection interval and the two margins quoted from it describe the certificate. The interval runs from 4.179 to 27.937. The rule keeps excursions small for thresholds from about 3.87 to 4.7.
4. Inside the paper's ±2% RC trim band the two test levels stop being a quiet and a loud case, and the frozen rule lets 3 or 4 of 64 starts cross the guard.
5. Two starts are too few to select a rule. Two of the seven settings that passed on them fail broadly across the 64 phases.
6. The transistor result counts a nominal fit applied at other operating conditions as evidence of interaction, and the ladder exclusion rests on a comparator residual half the paper's stated bound.
7. Several circuit checks compare a stimulus with itself, and the two-deck agreement is implied by each deck's agreement with its own formula.
8. The synthetic SNR is set by assumed noise densities, the 0.2 dB injection gate does not exercise the production kernel, and the seven-scale extension rereads one curve.
9. Recovery denominators include runs in which the switch never operated, and the block test never discriminated on the ramp family.
10. The six perpetual-drive attempts are one starting box tried six ways, and each ends within 126 clocks of a 4,000-clock period.
11. Pre-registration cannot be established from the history, and ledger commands that read per-case records cannot run from a checkout.

Findings 1 and 2 change a conclusion. Findings 3 to 5 narrow the headline result. The rest reframe a result or note what a test could not have shown.

## What I did

- Read line by line: `shield.c`, `shield.py`, `thresholds.py`, `switched.py`, `transfer.c`, `transfer.py`, `restore.py`, `reentry.py`, `induction.py`, `proof.py`, `proof_trace.py` and `device_history.py`. I read the first 200 lines of `proof_gains.py` and not the rest.
- Checked the enclosure arithmetic of `switched.py` and `transfer.c` by hand: the 134-unit row budget, the split 128-bit product, truncation direction, the energy-norm argument with the shunt closed, and the trigger, release and tie rules.
- Ran `make phase4-check` in a fresh venv. It exits 0 on this machine.
- Wrote a binary64 simulator of the switched loop from the equations in `docs/phase-iv-shield.md`. It imports nothing from `phase4/`. I used it to replay the archive and then to vary threshold, dwell, shunt time constant, release ratio, RC, guard and horizon.
- Raised the guard constant in a scratch copy of `phase4/shield.c` from 32 to 200 and reran the repository kernel on the pair failures and on six other settings. That is the fourth script. It is the first script in the [appendix](#appendix-reproducer). Results from it are simulations, not enclosures.
- Compared the 42 flow coefficients and a sample of 920 drive-table entries that `transfer.py` feeds its C loop with 60-digit mpmath values, recomputed the three gains of the conditional theorem in floating point, tried to falsify the re-entry theorem by sampling, and reran the ladder calculation at other comparator residuals. That is the third script.
- Ran all twelve exploratory x3 and flash variants named in finding 5 on all 64 phases with the repository's own kernel. That is the second script.
- Two delegated reading passes, by separate Claude agents working to my brief, covered the circuit and device modules (`gm*.py`, `rc*.py`, `link.py`, `device*.py`) and the measurement modules (`spectra*`, `scale_*`, `timing.py`, `edges.c`, `folding.py`). I checked every item I cite from them against the source lines quoted below. I reran two of their scripts myself, the ladder recomputation and the noise budget. Numbers I took from them without rerunning are marked *delegated*.

I could not run any SPICE deck. The per-case records are not in Git, so `gm_holdout.csv`, `rc_unseen.csv`, `rc_closed*.csv`, `cross.json`, `device.json`, `device_spice.json`, `transfer.csv`, `switched*.json`, `shield_cases.csv` and the spectral tables were unavailable. I reviewed those experiments by reading their generators and checking the compact summaries for consistency. I did not review `phase4/review_*.py`, the write-ups as prose, the manifest or the PDF. The companion review owns those.

## What holds up

| Claim | Independent evidence |
|---|---|
| Unprotected controls | My simulator gives first excursions 3,603 and 3,936, stops at 1,258,781 and 1,136,503, and 112,579 and 101,880 excursions for phases 2 and 7. All match the frozen values |
| Threshold witnesses | Simulated peaks before the stop are 7.803936 and 8.853756 for x2, and 29.0865 and 27.9375 for x3. `thresholds.json` records lower witnesses 7.803936, 8.853755, 29.086492 and 27.937520 |
| E015 on the two selection starts | First trips 29,610 and 48,991, 72 and 129 trips, 361 and 582 clocks closed, 186,547 and 188,604 excursions. All match `docs/phase-iv-detectors.md` |
| The 64-phase transfer table | All 128 rows of `phase_outcomes.csv` agree with my simulator in six fields each: unprotected status and stop clock, E015 status and stop clock, trip count and the 24-clean-decision entry. That includes the five pair guard crossings and their clocks. Finding 1 concerns what those five are |
| Entry counts | 235 runs enter at 24 clocks, 14 at 25, one at 26 and one at 51, as reported |
| 2²⁷-clock runs | Phases 2 and 7 give 3,784 and 7,178 trips and 11,953,770 and 12,138,634 excursions, matching `shield_extended.csv` |
| Sustained drive on the direct summer, extended | With E015 all 64 direct phases complete 2²⁷ clocks at −0.4 dB in my simulator: 671,185 trips, none followed by a stop, largest \|x3\| 9.556. No −0.6 dB run trips in 2²⁷ clocks on either topology. The largest quiet \|x3\| is 3.8649. The repository tests two phases at this length |
| Enclosure logic | No rounding, indexing or semantic error found in `switched.py` or `transfer.c`. The row budget is 32 + 32 + 65 + 1 + 1 for coefficient rounding plus 3 for two truncations and the drive. The energy norm of two rows of 134 is below 268. `w² ≥ 1/49` is checked before the factor 7 is used |
| Enclosure inputs | All 42 flow coefficients and 920 sampled drive-table entries of `transfer.py`, both topologies, open and closed, lie within 0.5 grid units of 60-digit mpmath values. The budget is 1 |
| Conditional theorem | Floating-point gains for the pair are 4.494631 (decisions), 8.509861 (state error) and 2.5625 (slew, fine quadrature). The archived upper bounds are 4.494634, 8.509863 and 2.669397 at 32 cells. The archive rounds up, as it should |
| Re-entry theorem | Of 800,000 sampled starts, 67,056 have 24 clean decisions. None has a later excursion or trip. Largest later \|v\| is 0.789 against the bound 0.8474, and largest \|x3\| is 1.295 against 1.4141 |
| "A one-clock delay changes the answer" | On all 64 direct phases the x3 rule rescues 63 of 63 at zero and half-clock delay and 23 of 63 at one clock. The flash rule falls from 63 to 51. The repository tested two phases |
| Unprotected stops are runaways | Moving the guard from 32 to 16, 64 or 1,000 leaves the set of unprotected stops unchanged on both topologies and moves each stop by at most 123 clocks. With no guard every later decision is a flash excursion. In eight runs extended to 2²⁵ clocks \|x3\| grows by about 16 per clock, to 5 × 10⁸ |
| Release ratio and long dwell | Release at 0.5 H to 1.0 H, dwell of 3 to 16 clocks and a shunt of T/64 to T/8 all leave the direct result at 63 of 63 |
| Protocol pins | The ten SHA-256 values in `docs/phase-iv-protocol.md` match the files at `8b2dc61`. The specification is unchanged since `983f421` |
| CI path | `make phase4-check` passes on macOS arm64 with Apple clang |
| Ladder arithmetic | `device_history.py` uses exact rationals on outward enclosures. A separate float simulation with a closed form and a linear program, written by the delegated pass and rerun by me, gives 0.222518 and 0.178020 LSB. Finding 6 concerns the assumption, not the arithmetic |
| Finite-amplifier split | *Delegated.* A hand-derived six-state model without SPICE gives held flash −0.115994 against the archived −0.115992, the same 6 → 7 split at decision 1, the same 0.1252 state residual and the same 42 of 64 changed words |
| Stopped spectral trials | *Delegated.* Any stop makes a comparison incomplete with no median, so the reported 81.25 and 81.77 dB carry no survivorship. The 4 MHz medians were regenerated to all printed digits |

The protection study deserves a separate note. It carries a fixed-point recurrence, an integer enclosure in Python and a second enclosure in C with its own input tables. A simulator written for this review agrees with the archived C enclosure at every one of 128 rows and with the fixed-point recurrence wherever I ran both. The write-ups label the selected rule as exploratory and keep the failed planned grid, the fallback and the five pair failures in view. That is the right way to report a search.

## Findings

Severity reflects how much the finding changes a reader's conclusion.

| # | Severity | Finding |
|---|---|---|
| 1 | High | A protected "stop" is a guard crossing from which the loop returns |
| 2 | Medium | The pair is tested with a threshold certified for the other topology |
| 3 | Medium | The certified interval and its quoted margins do not say where the rule works |
| 4 | Medium | Inside the RC trim band the two levels stop separating |
| 5 | Medium | Two starts are too few to select a rule |
| 6 | Medium | The transistor and ladder results are narrower than their headlines |
| 7 | Medium | Several circuit checks cannot fail |
| 8 | Medium | The spectral comparison measures its assumptions |
| 9 | Low | Recovery denominators and the power of the block test |
| 10 | Low | The perpetual-drive attempts are one attempt |
| 11 | Low | Chronology and what a checkout can verify |

### 1. A protected "stop" is a guard crossing from which the loop returns

**What the repository says.** `docs/phase-iv-results.md`: "A 'stop' means a sampled model state crossed the guard at magnitude 32. That guard has no claimed physical voltage equivalent." The same page then scores protection by stops: "All 72 loud runs still stopped", 56 of 61 rescues on the pair, and "Applying that same rule to another topology can bring failure forward by over a million clocks". `claims.csv` marks rows `mid` and `pair` "falsified".

**The problem.** Without protection the guard is a fair proxy for runaway. With the switch operating it is not, and nothing in `phase4/` looks past it.

*Unprotected.* After crossing 32 a run never comes back. With the guard removed, all 63 direct and 61 pair runs that cross it have a flash excursion at every later decision, and \|x3\| is between 1.4 × 10⁷ and 3.4 × 10⁷ by clock 2²¹. Moving the guard to 16, 64 or 1,000 changes no outcome and moves each stop by at most 123 clocks.

*Protected.* In every protected run I continued past the guard the state came back and the run completed. That holds at every threshold from 3.2 to 16.058, on both topologies, and for the dwell, shunt and RC variants in section 9 of the first script. The guard therefore sorts protected runs by whether a bounded excursion peaked above or below 32. The write-up reports that sort as rescue and failure.

**Evidence.** The six pair starts that E015 "fails", continued for 2²⁷ clocks with the guard at 10⁶:

| Pair phase | Clock of the guard-32 stop | Largest \|x3\| in 2²⁷ clocks | Trips |
|---:|---:|---:|---:|
| 13 | 728,872 | 33.698 | 4,369 |
| 23 | 328,592 | 33.116 | 2,496 |
| 30 | 4,069,613 | 43.191 | 5,311 |
| 45 | 620,872 | 33.698 | 4,369 |
| 55 | 148,592 | 33.116 | 2,494 |
| 62 | 441,613 | 43.191 | 5,421 |

Phase 30 is counted as a rescue at the 2²¹ horizon and crosses later. No other pair phase exceeds 32 in 2²⁷ clocks. With the guard at 64, E015 unchanged gives 61 of 61 on the pair at 2²¹.

The repository's kernel agrees. In a scratch copy I changed one constant in `phase4/shield.c`, `GUARD` from `32*K` to `200*K`, and ran `phase4.shield` unmodified. Under E015 all 64 pair phases complete 2²¹ clocks. Five exceed 32 and the largest \|x3\| is 43.2. For phases 13, 23, 45, 55 and 62 it gives 108, 42, 99, 37 and 74 trips and peaks of 33.698, 33.116, 33.698, 33.116 and 43.191, the same as my simulator.

Largest \|x3\| against threshold, 64 phases, 2²¹ clocks, guard at 10⁶, other E015 settings unchanged. "Cross 32" equals the number of stops at the archived guard. No run stops in any column.

| Direct, threshold on \|x3\| | 3.9 | 4.179 | 4.7 | 4.8 | 5.0 | 5.5 | 6.0 | 8.0 | 16.058 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Runs that cross 32 | 0 | 0 | 0 | 2 | 2 | 6 | 29 | 63 | 63 |
| Largest \|x3\| | 8.8 | 9.6 | 17.2 | 37.4 | 54.4 | 6,184 | 6,052 | 6,194 | 6,201 |
| Median of per-run peaks | 7.4 | 7.9 | 6.4 | 6.5 | 7.2 | 9.0 | 27.6 | 5,910 | 5,664 |

| Pair, threshold on \|x3\| | 3.2 | 3.3 | 3.6 | 4.0 | 4.179 | 4.5 | 5.0 | 6.0 | 16.058 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Runs that cross 32 | 0 | 0 | 5 | 1 | 5 | 17 | 34 | 57 | 61 |
| Largest \|x3\| | 9.6 | 18.9 | 54.7 | 33.6 | 43.2 | 111.6 | 6,180 | 6,243 | 6,209 |

**What follows.**

- *The pair result.* The five failures are excursions 3% to 35% past a line the write-up says has no physical meaning, on a loop that then runs 64 times the horizon. "The guard moved from 1,260,892 to 148,592" compares a runaway with a peak of 33.1.
- *The midpoint result.* At the certified midpoint 16.058 the x3 rule trips in time, the state goes to about 6,200 and it comes back. That is not useful protection. It is also not "closed in time and still stopped", and the lesson drawn from it, that a certified detection interval does not guarantee a successful intervention, needs a measure of success that is not the guard. I tested the x3 midpoint only. For the x2 midpoint P001 the repository kernel at guard 200 still stops all 63, which shows its peaks pass 200 and not whether they return.
- *The useful quantity.* Peak excursion against threshold has a clear structure. It stays near 9 to 17 up to 4.7 on the direct summer, reaches the fifties near 5 and jumps to about 6,000 beyond. A stop count at 32 flattens this into pass and fail.
- *Scale.* `docs/phase-iv-shield.md` uses an illustrative 0.1 V per state unit. The guard is then 3.2 V and E015's own direct peak of 9.6 is 0.96 V, against a 1.2 V supply. The model has no clipping, as the write-up says.

Every rescue count later in this review is a count at the archived guard unless I say otherwise.

I did not continue the 4 MHz burst stops or the legacy proxies past the guard. I did not rerun the interval enclosures at a higher guard. Their arithmetic budget assumes states below 32, so that needs a rederived bound. The 2²⁵-clock growth figure in "What holds up" is from a run the appendix does not print.

**Suggested change.** Continue every protected run past the guard and report its peak and whether it returns. Define failure by non-return within a stated window, or by a declared physical limit, and give counts at two guard values. Reword the pair and midpoint results accordingly.

### 2. The pair is tested with a threshold certified for the other topology

**What the repository says.** `docs/phase-iv-shield.md`: "The retuned pair supplies a counterexample to generalizing that result." `claims.csv` row `pair` reads "same E015 applied unchanged" with the obstacle "other settings open".

**The problem.** E015's threshold, 4.179, is the certified upper bound on quiet \|x3\| for the *direct* summer at phases 2 and 7, rounded up (`thresholds.py:68`, `transfer.c:11`). The pair's third state is a different quantity. It is the pair's own flash input, and it runs lower. Over 64 phases and 2²¹ clocks the largest quiet \|x3\| is 3.864 on the direct summer and 3.173 on the pair. The same number therefore sits 8% above the direct quiet level and 32% above the pair's. Finding 3 shows the direct rule itself lets runs cross the guard once the threshold is 25% above quiet.

The specification says to "repeat for the retuned pair using its own flash input". The code selects on the direct summer only (`shield.py:457`) and applies that choice to the pair unchanged. `docs/phase-iv-shield.md` discloses this.

**Evidence.** Pair, 64 phases, 2²¹ clocks, archived guard, other E015 settings unchanged:

| Threshold on \|x3\| | 3.2 | 3.3 | 3.4 | 3.6 | 3.8 | 4.0 | 4.179 | 4.3 | 4.5 | 5.0 | 6.0 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Rescued of 61 | 61 | 61 | 59 | 56 | 57 | 60 | 56 | 55 | 44 | 27 | 4 |

At 3.2 and 3.3 no quiet run trips, no surviving run is stopped and the largest \|x3\| is 9.6 and 18.9, like the direct summer under E015. Both settings then hold for 2²⁷ clocks on all 64 phases: no guard crossing in 732,470 and 501,079 trips, and no quiet trip.

The pair has no certified quiet bound at phases 2 and 7, so these thresholds come from simulated peaks. The largest quiet \|x3\| over 2²⁷ clocks is 3.1749, which leaves 0.025 at 3.2 and 0.125 at 3.3. The pair's good band is thin. I did not score restored tone quality at these settings.

**Suggested change.** Report the pair with a threshold derived from the pair, as the specification asked, and keep the unchanged-transfer row as the sensitivity result it is. State both in units of each topology's quiet peak.

### 3. The certified interval and its quoted margins do not say where the rule works

**What the repository says.** `docs/phase-iv-detectors.md` tabulates [4.179, 27.937) for the third state under the heading "Safe to spare both quiet cases and close in time in both loud cases". `docs/phase-iv-shield.md` adds: "the original upper enclosure 4.178163 on quiet \|x3\| leaves only **0.000837** of guaranteed quiet margin" and "On the loud side the conservative 27.937 deadline bound leaves 23.758 of margin for a first trip." The results page repeats 0.000837.

**The problem.** Both margins are properties of the certificate. Neither locates the edge of the working region, and they err in opposite directions.

The upper end is the largest \|x3\| before the guard (`thresholds.py:87`). The witness for phase 7 is decision 1,136,497, six clocks before the stop. It measures how late a detector can still fire. The repository tested one value inside the interval, the midpoint 16.058, and then the lower endpoint, and nothing between.

The lower end is a polygon bound that holds for all time. It is loose. The simulated quiet peaks at phases 2 and 7 are 3.383 and 3.426, and the largest over all 64 phases is 3.864 at 2²¹ clocks and 3.865 at 2²⁷.

**Evidence.** Direct summer, 64 phases, 2²¹ clocks, archived guard, other E015 settings unchanged:

| Threshold on \|x3\| | 3.9 to 4.7 | 4.8 | 4.9 | 5.0 | 5.5 | 6.0 | 7.0 | 8.0 | 16.058 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Rescued of 63 | 63 | 61 | 59 | 61 | 57 | 34 | 8 | 0 | 0 |

Every threshold I tested from 3.9 to 4.7 gives 63. The repository's own kernel gives the same counts at the thresholds both programs ran. Below 3.865 a quiet run trips. The peak table in finding 1 shows the same edge without reference to the guard: the largest excursion is 17 at 4.7 and 37 at 4.8.

The working band is therefore about 3.87 to 4.7. Only 0.52 of the certified 23.758 lies inside it, about 2%, and the band extends 0.31 *below* the certified lower end. The quiet margin of the selected rule is about 0.31 in simulation, not 0.000837. The loud-side margin is about 0.5, not 23.758.

So E015 is not a knife-edge, which is good news the write-up does not give. It works because the polygon bound happened to land inside a band it did not map.

**Suggested change.** Publish peak excursion and rescue count against threshold for each sensor in place of a midpoint and an endpoint. Quote margins to the simulated quiet peak and to the first failing threshold, labelled as finite observations, beside the certified numbers.

### 4. Inside the RC trim band the two levels stop separating

**What the repository says.** All protection runs use nominal RC. `docs/phase-iv-shield.md` closes with "Uniform immunity to timing, threshold and component errors remains open." The paper trims RC to ±2%, which the Phase III proofs used.

**The problem.** The experiment is built on one quiet level and one loud level 0.2 dB apart. A common RC error inside the trim band moves the runaway boundary by more than that, so the design's two classes dissolve. The frozen rule also lets a few runs cross the guard.

**Evidence (preliminary).** Direct summer, 64 phases, 2²¹ clocks, E015 unchanged. RC × 0.98 means every integrator time constant is 2% short, with its input and DAC gains scaled alike. That is one reading of a common capacitor error, and it is algebraically the scaling in the formal review's reproducer. The threshold and the shunt rate are held.

| RC | −0.6 dB: unprotected stops | −0.6 dB: runs E015 trips | −0.4 dB: unprotected stops | −0.4 dB: E015 rescues |
|---|---:|---:|---:|---:|
| × 0.98 | 37 | 49 | 64 | 60 of 64 |
| × 0.99 | 1 | 4 | 64 | 61 of 64 |
| × 0.995 | 2 | 2 | 64 | 64 of 64 |
| nominal | 0 | 0 | 63 | 63 of 63 |
| × 1.005 | 0 | 0 | 56 | 56 of 56 |
| × 1.01 | 0 | 0 | 33 | 33 of 33 |
| × 1.02 | 0 | 0 | 7 | 7 of 7 |

At −2% more than half the "quiet" starts stop without protection. At +2% nine in ten "loud" starts survive without it. E015 rescues every −0.6 dB stop at every RC shown. At −0.4 dB three runs cross the guard at −1% and four at −2%. With the guard removed all seven return, after peaks of up to 41 and 135. At −2% the rule also trips on 12 quiet runs that would have survived. The 63 of 63 headline is a nominal-RC result.

This is one modelling choice the paper does fix a range for, and the rule degrades inside that range. The degradation is mild, which is also worth saying.

**Suggested change.** Rerun the transfer table at RC ± 1% and ± 2% with the frozen rule. Define quiet and loud by unprotected outcome at each RC and not by level.

### 5. Two starts are too few to select a rule

**What the repository says.** "Seven of 36 **exploratory** settings passed. We froze the first in grid order, E015, on starts 2 and 7." Only E015 and the fallback P029 were taken to the other 62 phases.

**The problem.** Passing on phases 2 and 7 does not predict transfer. I ran the seven winners and five neighbours on all 64 direct phases with `phase4.shield`.

| Setting | Sensor, threshold | Delay | Dwell | τ/T | Phases 2 and 7 | Rescued of 63 |
|---|---|---:|---:|---:|---|---:|
| E015 | x3, 4.179 | 0 | 4 | 1/16 | pass | 63 |
| E019 | x3, 4.179 | ½ | 4 | 1/16 | pass | 63 |
| E025 | flash, 3.217 | 0 | 1 | 1/16 | pass | 63 |
| E026 | flash, 3.217 | 0 | 1 | 1/2 | pass | **12** |
| E027 | flash, 3.217 | 0 | 4 | 1/16 | pass | 63 |
| E031 | flash, 3.217 | ½ | 4 | 1/16 | pass | 63 |
| E035 | flash, 3.217 | 1 | 4 | 1/16 | pass | **51** |
| E013 | x3, 4.179 | 0 | 1 | 1/16 | fail | 53 |
| E016 | x3, 4.179 | 0 | 4 | 1/2 | fail | 15 |
| E023 | x3, 4.179 | 1 | 4 | 1/16 | fail | 23 |
| E021 | x3, 4.179 | 1 | 1 | 1/16 | fail | 1 |
| E033 | flash, 3.217 | 1 | 1 | 1/16 | fail | 4 |

Every setting spares all 64 quiet runs. The counts are at the archived guard. E026 passes the joint test on both selection starts and rescues 12 of 63. Its failures are not marginal: in the repository kernel with the guard at 200, 51 of its runs exceed 32 and 11 exceed 200. For E035 the figures are 12 and 4. Had the grid listed the flash before the third state, or the slow shunt before the fast one, the frozen rule could have been E026 and the transfer headline would read 12 of 63. E013, E021, E016 and E033 also stop phase 34, the one start that survives without protection.

The table also carries a result the write-up could use. The fast shunt matters most (63 against 12 or 15), then delay (63 against 23 or 51), then dwell.

**Suggested change.** Report the 64-phase record of all seven winners. Select on a larger subset of phases and transfer to the rest, or state that grid order chose among settings whose transfer ranges from 12 to 63.

### 6. The transistor and ladder results are narrower than their headlines

**The 95 of 132.** `docs/phase-iv-device.md` opens: "**In the substitute circuit, the two DAC updates interact.** Adding four isolated transistor responses missed the 1% charge or 2 ps centroid gate in **95 of 132** paired branch measurements."

The four kernels are fitted at the nominal case only (`device_spice.py:281`, `Case()`). Prediction rescales them by `case.scale` and nothing else (`device_spice.py:428`). Of the test cases, one burst and one rail pair are nominal. The other thirteen rail cases are eight off-nominal corners, a different load, two common modes, a doubled scale and a mismatch draw (`device_spice.py:41-43`, `361-368`). Each rail case has two words on two DACs with two branches, so 8 events. That is 104 of the 132 events at conditions the fit never saw. At most 28 events share the fit's conditions, so at least 67 of the 95 misses come from cases where a nominal kernel is applied elsewhere. Those misses show that the fit does not transfer across corners. They do not show that two updates interact. The direct interaction evidence is the four-waveform check: one branch, one transition, +1.346 fC. The per-event split is in `device_spice.json`, which is not in Git, so I could not count nominal misses exactly.

**The ladder exclusion.** `claims.csv` row `ladder` is "proved": the two 16 MHz histories need segment errors of at least 0.2225 and 0.1780 LSB. The arithmetic is exact, and a separate float calculation agrees. The result depends on `RADIUS = Q(1, 8)` (`device_history.py:9`): each comparator keeps at most 0.125 LSB after trim, half of an assumed 0.25 LSB step. The paper states a residual below 0.25 LSB. Calling the repository's own functions with other residuals gives:

| Comparator residual after trim | 0.125 LSB | 0.1875 LSB | 0.25 LSB |
|---|---:|---:|---:|
| Necessary segment error, direct | 0.2225 | 0.0975 | 0 |
| Necessary segment error, pair | 0.1780 | 0.0530 | 0 |

At the paper's bound no ladder error is needed for either history. The document says the trim step is hypothetical. The ledger word "proved" and the results-page sentence do not carry that the exclusion disappears at the paper's own bound. The formal review's first finding was the same kind of gap.

**Suggested change.** Split the 132 into fit-condition and off-condition events and attribute only the first group to interaction. State the ladder result as a function of comparator residual, with zero at 0.25 LSB.

### 7. Several circuit checks cannot fail

**What the repository says.** "Two independent node constructions agree well inside the 10⁻⁵ sample tolerance", across "64 previously withheld words and seven signed observables", and both "passed all 256 code transitions". For the switch, the active-RC netlist "reproduces all 64 local decisions and the entire sequence of switch states".

**What I found, by reading.** The two generators share no code, and the write-ups say what they do share. These points narrow what the agreement shows.

- *The cross-check adds nothing to the separate checks.* `gm_holdout.json` records 9.92 × 10⁻⁹ against the controlled-current deck's own reference, and `rc_unseen.json` records 1.44 × 10⁻⁸ against the active-RC deck's. Both references are closed forms of the same E1 flow. The deck-to-deck 1.93 × 10⁻⁸ is within their sum, as it must be.
- *Seven observables are six.* `link.py:26` compares the first deck's single `x1` with both `pair_x1` and `direct_x1` of the second.
- *The withheld words are structured.* `words.csv` is eight complementary pairs in an ABBABAAB pattern and exercises 39 of the 256 ordered transitions, at zero analog input and zero preload.
- *The 256-transition test is one clock per case.* `rc_forced.py:120` and `gm.py:322-324` run a single word after a single previous word and sample at decision 1. The network is linear with ideal sources, so all 256 results are combinations of two responses.
- *The charge check integrates the stimulus.* `rc_charge.py:28-32` integrates nodes `a` and `b`, the forced control voltages that the same module wrote, and multiplies by the nominal gain. No branch current of the circuit is measured in its 48 windows.
- *Two of the six switch runs are tautological.* In forced mode `rc_switch.py:72-73` drives the word and gate from the fast model's arrays, then `rc_switch.py:88` and `115-116` compare those nodes with the same arrays.
- *The autonomous switch runs start from the fast model.* The initial state, previous word, phase and threshold come from the fast trace (`rc_switch.py:55-61`, `70`). The amplifier is an ideal nullor and the detector is behavioural source logic (`rc_switch.py:35-48`). The circuit then integrates the same equations for 64 clocks. *Delegated:* the smallest distance of \|x3\| from either switching level in that window is 0.0196, against a recorded sensor error of 3.2 × 10⁻⁵, and 42 of the 64 words are rail codes.

None of this is an error. The decks are a transcription check of resistor values, signs and timing, and they pass it. "Independent" and "reproduces" suggest more.

**Suggested change.** Drop the charge windows and the forced word and mode matches from the pass counts or say what they test. Describe the 256 transitions as a linearity check. Start one autonomous switch run from a state the circuit reached by itself.

### 8. The spectral comparison measures its assumptions

I verified these by reading the cited lines and by rerunning one script. The detailed reruns were delegated.

- **The synthetic SNR is the assumed densities.** `spectra.py:39-41` fixes five white densities: a 1 kΩ resistor, a 5 nV/√Hz amplifier, 5 pA/√Hz into 1 kΩ, 10 nV/√Hz on a 1.2 V reference and a 50 Ω source. The specification says "independently estimate". The document calls them explicit engineering assumptions. A linear budget from those numbers and the signal transfer function gives 81.17 dB at −4 dB, against the archived 81.245. Amplifier, DAC and reference carry 81% of the added noise. The resistor and source alone would give 85.7 dB. I found no fit to the paper's 76 dB, which would need 3.3 times the modelled noise power. So "81.25 against 76" and "four of seven boxes" report the consequences of three unsourced round numbers.
- **The 0.2 dB gate does not touch the production kernel.** `spectra_noise.py:123-155` filters Python white noise through `signal.lfilter` with the model's impulse response and compares with a frequency-domain sum of the same response. It never calls `spectra.c`. The check passes at −0.0007, +0.0017 and +0.0028 dB, as archived. The end-to-end comparison is the ungated `spectra_budget.csv`. *Delegated:* its 16 MHz rows differ from the linear prediction by about 0.8 to 1.2 dB per source.
- **The seven-scale extension rereads one curve.** Noise is fixed in DAC units, so every scale is scored on the same level sweep. In `spectra_ext_joint.csv` all 14 wide rows have zero crossing −86.167754558, peak site −2.7 and span 83.467754558, and all 14 early rows have 84.025374114. The span misses the reading range for every scale by construction. The new information is the tone SNRs and the stop counts, not 28 comparisons.
- **576 timing records are 4 draws.** `timing.py:119` uses seeds 6402200 to 6402203 and reuses each across 16 conditions and all nine scenarios. *Delegated:* per-seed medians of the shared-clock loss are 1.63, 1.07, 1.14 and 1.16 dB. All losses above 10 dB come from one periodic-code control, and aperture motion alone improves SNDR in 45 of 64 cases. The 1.259 dB median is a description of four draws against a baseline that is not neutral.

**Suggested change.** Present the synthetic SNR as a function of the three free densities. Add a gate that injects known power through `spectra.c`. Report the extension as tone results and stops.

### 9. Recovery denominators and the power of the block test

**The 251.** "Of 256 protected trials, 251 reached restoration. All 251 met the 24-clean-decision test within 51 clocks." Half of the 256 are quiet runs in which E015 never tripped, on either topology. The trials in which the switch did something number 128, of which 123 reached restoration. Among those, 113 enter at 24 clocks, 8 at 25, one at 26 and one at 51.

**The block test.** In `shield_transfer.csv`, `loud_recovered` equals the number of survivors in every row: 62 of 62 and 57 of 57 for E015, 62 of 62 twice for P029. No run that completed the horizon failed the eight-block test on the ramp family. The re-entry theorem explains why: once 24 clean decisions pass, the loop cannot overload again at that input. The measured SNDR change against the clean control ranges from −0.82 to +0.65 dB across the 16 blocks in `restore.json`, with both signs. The "0.817 dB loss" is the edge of block-to-block scatter. It is not damage from the switch.

**Suggested change.** Report 123 of 128. Say that the quality test adds nothing beyond re-entry for this input, and keep it for the bursts where it did discriminate.

### 10. The perpetual-drive attempts are one attempt

`induction.json` lists six inconclusive attempts. They are two phases times three word-memory depths from one starting box, the rectangle inherited from the −0.6 dB proof (`induction.py:52`). Each reaches the guard 115 to 126 clocks after the base clock, in a period of 4,000. The result is correctly labelled inconclusive. It is far from a near miss, and the box was sized for a trajectory that peaks near 3.4, not one that reaches 8.6 between trips.

The simulation in "What holds up" gives the conjecture more support than the write-up claims: 64 phases, 2²⁷ clocks, 671,185 trips and no stop.

### 11. Chronology and what a checkout can verify

- **Commit times.** The specification was committed at 07:28:56 +07:00 in `983f421`. The protocol was committed at 08:52:21 in `d77c8ab` and the experiments at 08:53:14 in `890e340`, 53 seconds later. All seven Phase IV commits fall inside 46 minutes. The protocol says "Hashes can identify inputs, not prove chronology", which is accurate. A reader should treat the specification's gates as pre-registered by 84 minutes and the protocol's execution choices as recorded with the results.
- **Ledger commands.** `python -m phase4.link --check` fails on a fresh checkout with `FileNotFoundError: results/phase4/gm_holdout.csv`. I expect the same of the other ledger rows whose record is outside Git, and did not try each. The 1.93 × 10⁻⁸ figure, the 72 midpoint stops and the per-event transistor counts can be checked only after a two-hour rebuild that needs ngspice 44.2.
- **Open parts of the pre-registered plan.** I found the closed loop run only at 60 dB and 2 GHz. The 40/60/80 dB by 1/2/4 GHz sweep covers fixtures. DAC1 was not built as a transistor cell and no steering cell was placed in a loop. Both are consistent with the write-up's scope statement.

## Recommended next steps

1. Continue protected runs past the guard, report peak excursion and return, and restate the pair and midpoint results (finding 1).
2. Select a pair threshold from the pair and report it beside the unchanged-transfer row (finding 2).
3. Publish peak excursion and rescue count against threshold for each sensor, with margins to simulated quiet peaks (finding 3).
4. Rerun the transfer table at RC ± 1% and ± 2% (finding 4).
5. Report the 64-phase record of all seven two-phase winners (finding 5).
6. Split the 132 transistor events by fit condition, and state the ladder result against comparator residual (finding 6).
7. Remove or relabel the checks that compare a stimulus with itself (finding 7).
8. Gate known noise power through `spectra.c`, and present SNR against the free densities (finding 8).
9. Report 123 of 128 for restoration (finding 9).
10. Extend the 2²⁷-clock enclosure from two direct phases to all 64. The simulation says it will resolve (finding 10).

## Appendix: reproducer

Four scripts. Save the first three in the repository root and run them with the pinned environment. None changes a tracked file.

### Independent simulator and sensitivity runs

`python phase4_experiment_checks.py` runs all nine sections. A list of section numbers runs a subset. On the loaded review machine sections 1 and 3 to 6 took about half an hour and the three 2²⁷-clock sections about fifteen minutes each. The C kernel is compiled into a temporary directory. The simulator computes half-clock maps with mpmath, keeps the first state as an exact word sum and uses binary64 for the other two.

<details>
<summary>phase4_experiment_checks.py</summary>

```python
"""Reviewer checks of the Phase IV protection experiment at 8b2dc61. Run from the repo root.

The simulator below is written from the equations in docs/phase-iv-shield.md and imports nothing from phase4/.
It reads results/phase4/phase_outcomes.csv only to compare. Sections: python phase4_experiment_checks.py [1 2 ...]
"""
import csv, ctypes, functools, math, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np, mpmath as mp

KERNEL = r'''
#include <math.h>
#include <stdint.h>
/* G[mode]: half-clock map, rows x1,x2,x3, columns x1,x2,x3,a,b,sin,cos at the start of the half.
   key[t] is the input integral; x1(n) = key - k1*(2*S - jprev)/30 is exact in the word sum S. */
enum {STOP, TRIP1, TRIPS, CLOSED, OVER, OVER1, ENTRY, NOUT};
int run(long horizon, long extra, const double *G, const double *key, const double *amp, const double *sn,
        const double *cs, long k0, double d, double H, double ratio, long dwell, double guard, double k1,
        double *peak, long *out) {
    double x2 = 0, x3 = 0;
    long S = 0, jp = 0, on = -1, clean = 0;
    for (int i = 0; i < NOUT; i++) out[i] = -1;
    out[TRIPS] = out[CLOSED] = out[OVER] = 0;
    peak[0] = peak[1] = 0;
    for (long n = 0; n <= horizon + extra; n++) {
        /* tables: clocks 0..8095 (ramp and one 4000-clock period), then the restored tail */
        const long t = n < 8096 ? n : n < horizon ? 4096 + (n - 4096) % 4000 : 8096 + (n - horizon);
        const double x1 = key[t] - k1*(2*S - jp)/30.0;
        if (fabs(x1) > guard || fabs(x2) > guard || fabs(x3) > guard) { out[STOP] = n; return 1; }
        if (n == horizon + extra) break;
        const double yp = jp/15.0, v = x3 - d*yp;
        long j = 2*(long)floor(v*7.5) + 1;            /* nearest level, upper ties */
        if (j > 15) j = 15;
        if (j < -15) j = -15;
        if (n == 0) j = 1;
        const int over = fabs(v) > 16.0/15, was_open = on < 0;
        if (H > 0) {                                  /* sampled |x3| detector, zero delay */
            if (on >= 0) { if (n >= on + dwell && fabs(x3) <= ratio*H) on = -1; }
            else if (fabs(x3) > H) {
                on = n;
                if (n < horizon) { if (out[TRIP1] < 0) out[TRIP1] = n; out[TRIPS]++; }
            }
        }
        const int closed = on >= 0;
        if (n < horizon) {
            out[CLOSED] += closed; out[OVER] += over;
            if (over && out[OVER1] < 0) out[OVER1] = n;
            if (fabs(x2) > peak[0]) peak[0] = fabs(x2);
            if (fabs(x3) > peak[1]) peak[1] = fabs(x3);
        } else {
            clean = (!was_open || closed || over) ? 0 : clean + 1;
            if (clean == 24 && out[ENTRY] < 0) out[ENTRY] = n - horizon + 1;
        }
        const double *g = G + 21*closed, y = j/15.0, a = amp[t];
        const long k = (2*(k0 + 46*n)) % 16000, kh = (k + 46) % 16000;
        double si = a*sn[k], co = a*cs[k];
        const double m1 = g[0]*x1 + g[1]*x2 + g[2]*x3 + (g[3] + g[4])*yp + g[5]*si + g[6]*co;
        const double m2 = g[7]*x1 + g[8]*x2 + g[9]*x3 + (g[10] + g[11])*yp + g[12]*si + g[13]*co;
        const double m3 = g[14]*x1 + g[15]*x2 + g[16]*x3 + (g[17] + g[18])*yp + g[19]*si + g[20]*co;
        si = a*sn[kh]; co = a*cs[kh];
        x2 = g[7]*m1 + g[8]*m2 + g[9]*m3 + g[10]*y + g[11]*yp + g[12]*si + g[13]*co;
        x3 = g[14]*m1 + g[15]*m2 + g[16]*m3 + g[17]*y + g[18]*yp + g[19]*si + g[20]*co;
        S += j; jp = j;
    }
    return 0;
}
'''
E1 = ['0.6131436144012371', '1.6875583496182172', '2.3212912842376277', '0.023131885315053186', '0.9614542784091373']
N21 = 2**21
mp.mp.dps = 40


@functools.lru_cache(None)
def kernel():
    d = Path(tempfile.mkdtemp())
    (d/'k.c').write_text(KERNEL)
    subprocess.run(['cc', '-O2', '-std=c11', '-shared', '-fPIC', '-ffp-contract=off', str(d/'k.c'), '-o', str(d/'k.so'), '-lm'], check=True)
    f = ctypes.CDLL(str(d/'k.so')).run
    P, L, F = ctypes.c_void_p, ctypes.c_long, ctypes.c_double
    f.argtypes, f.restype = [L, L, P, P, P, P, P, L, F, F, F, L, F, F, P, P], ctypes.c_int
    return f


@functools.lru_cache(None)
def halfmaps(pair, tau, rc):
    """rc scales every integrator time constant together, with its input and DAC gains (a common capacitor error)."""
    p, q, r, w2, d = map(mp.mpf, E1)
    j = mp.mpf(0)
    if pair:
        w = mp.sqrt(w2)
        q, r, j, d = q + d*w2, r - d*w*mp.tan(w/4), d*w/mp.sin(w/2), mp.mpf(0)
    k, om, out = 1/mp.mpf(rc), 2*mp.pi*46/8000, []
    for rate in (0, 1/mp.mpf(tau)):
        A = mp.zeros(7)
        A[0, 3], A[0, 5] = -k, k                                        # x1' = u - a
        A[1, 0], A[1, 1], A[1, 2] = k*p, -rate, -k*w2                   # x2' = p x1 - w2 x3 - x2/tau when closed
        A[2, 0], A[2, 1], A[2, 3], A[2, 4] = k*q, k, -k*(r + j), k*j    # x3' = q x1 + x2 - (r+j) a + j b
        A[5, 6], A[6, 5] = om, -om
        E = mp.expm(A/2)
        out.append([[float(E[i, c]) for c in range(7)] for i in range(3)])
    return np.ascontiguousarray(out), float(d)


@functools.lru_cache(None)
def lattice():
    ang = [2*mp.pi*i/16000 for i in range(16000)]
    return np.array([float(mp.sin(a)) for a in ang]), np.array([float(mp.cos(a)) for a in ang])


@functools.lru_cache(None)
def drive(phase, db, horizon, extra, rc):
    """3.68 MHz sine at phase 2*pi*phase/64, amplitude held per clock: staircase to 10^(db/20) over 4096 clocks, 0.5 after horizon."""
    cs = lattice()[1]
    om = 2*np.pi*46/8000
    cos = lambda n: cs[(2*(125*phase + 46*n)) % 16000]
    n = np.arange(8097)
    amp, c = 10**(db/20)*np.minimum(n, 4096)/4096, cos(n)
    inc = amp[:-1]*(c[:-1] - c[1:])/om
    key = np.zeros(8097)
    key[1:4097] = [math.fsum(inc[:m]) for m in range(1, 4097)]
    key[4097:] = key[4096] + amp[4096]*(c[4096] - c[4097:])/om
    at_h = key[4096] + amp[4096]*(c[4096] - cos(horizon))/om
    tail = at_h + .5*(cos(horizon) - cos(horizon + np.arange(extra + 1)))/om
    return np.r_[amp[:8096], np.full(extra + 1, .5)], np.r_[key[:8096], tail]/rc


def sim(phase, db, pair, H=0., *, horizon=N21, extra=0, tau=1/16, dwell=4, ratio=.8, guard=32., rc=1.):
    G, d = halfmaps(pair, tau, rc)
    amp, key = drive(phase, db, horizon, extra, rc)
    sn, cs = lattice()
    peak, out = np.zeros(2), np.zeros(7, np.int64)
    kernel()(horizon, extra, G.ctypes.data, key.ctypes.data, amp.ctypes.data, sn.ctypes.data, cs.ctypes.data,
             125*phase, d, H, ratio, dwell, guard, 1/rc, peak.ctypes.data, out.ctypes.data)
    r = dict(zip('stop trip1 trips closed over over1 entry'.split(), map(int, out)))
    return dict(r, peak_x2=peak[0], peak_x3=peak[1])


OFF = {}
def off(pair, db=-.4, rc=1.):
    if (pair, db, rc) not in OFF:
        OFF[pair, db, rc] = [sim(i, db, pair, rc=rc) for i in range(64)]
    return OFF[pair, db, rc]


def rescue(label, pair=False, H=4.179, **kw):
    base = off(pair, rc=kw.get('rc', 1.))
    on = [sim(i, -.4, pair, H, **kw) for i in range(64)]
    stopped = [i for i in range(64) if base[i]['stop'] >= 0]
    fails = [i for i in stopped if on[i]['stop'] >= 0]
    print('   %-18s %-6s rescued %2d/%2d | survivors newly stopped %s | stops brought forward %d | still stop %s' % (
        label, 'pair' if pair else 'direct', len(stopped) - len(fails), len(stopped),
        [i for i in range(64) if base[i]['stop'] < 0 and on[i]['stop'] >= 0],
        sum(on[i]['stop'] < base[i]['stop'] for i in fails), fails if len(fails) <= 8 else '%d phases' % len(fails)), flush=True)


def section1():
    print('1. Archived outcomes (results/phase4/phase_outcomes.csv) against the independent simulator')
    for i, exp in ((2, (3603, 1258781, 112579)), (7, (3936, 1136503, 101880))):
        r = sim(i, -.4, False)
        print('   OFF phase %d: first excursion, stop, excursions %s; frozen %s; peak x2 %.6f x3 %.4f' % (i, (r['over1'], r['stop'], r['over']), exp, r['peak_x2'], r['peak_x3']))
        r = sim(i, -.4, False, 4.179)
        print('   E015 phase %d: first trip %d, trips %d, clocks closed %d, excursions %d' % (i, r['trip1'], r['trips'], r['closed'], r['over']))
    bad, entries, qtrip, qpeak = 0, {}, 0, {False: 0., True: 0.}
    for row in csv.DictReader(open('results/phase4/phase_outcomes.csv')):
        i = int(row['phase'])
        for pair, k in ((False, 'direct'), (True, 'pair')):
            a, b, q = off(pair)[i], sim(i, -.4, pair, 4.179, extra=512), sim(i, -.6, pair, 4.179, extra=512)
            mine = ('guard' if a['stop'] >= 0 else 'enclosed', a['stop'] if a['stop'] >= 0 else N21, 'guard' if b['stop'] >= 0 else 'enclosed',
                    b['stop'] if b['stop'] >= 0 else N21, b['trips'], b['entry'] if b['stop'] < 0 else 0)
            bad += mine != (row[k+'_off'], int(row[k+'_off_clocks']), row[k+'_on'], int(row[k+'_on_clocks']), int(row[k+'_trips']), int(row[k+'_entry']))
            qtrip += q['trips'] > 0 or q['stop'] >= 0
            qpeak[pair] = max(qpeak[pair], q['peak_x3'])
            for kind, e in (('loud', b), ('quiet', q)):
                if e['stop'] < 0:
                    entries[kind, e['entry']] = entries.get((kind, e['entry']), 0) + 1
    print('   rows differing in OFF status/clock, E015 status/clock, trips or 24-clean entry: %d of 128' % bad)
    print('   quiet runs with a trip or stop: %d of 128; largest quiet |x3| direct %.4f, pair %.4f' % (qtrip, qpeak[False], qpeak[True]))
    print('   entry histogram (kind, clocks): %s' % dict(sorted(entries.items())))


def section2():
    print('2. E015 on every phase for 2^27 clocks (the repository encloses phases 2 and 7 only)')
    for pair in (False, True):
        t = time.time()
        loud = [sim(i, -.4, pair, 4.179, horizon=2**27) for i in range(64)]
        quiet = [sim(i, -.6, pair, 4.179, horizon=2**27) for i in range(64)]
        if not pair:
            print('   direct phases 2 and 7: trips %d and %d, excursions %d and %d (archived 3784, 7178, 11953770, 12138634)' % (
                loud[2]['trips'], loud[7]['trips'], loud[2]['over'], loud[7]['over']))
        print('   %-6s loud stops %s | trips total %d, per phase %d to %d | largest |x3| among survivors %.3f | quiet: stops %d, runs with a trip %d, largest |x3| %.4f | %.0f s' % (
            'pair' if pair else 'direct', [(i, r['stop']) for i, r in enumerate(loud) if r['stop'] >= 0], sum(r['trips'] for r in loud),
            min(r['trips'] for r in loud), max(r['trips'] for r in loud), max(r['peak_x3'] for r in loud if r['stop'] < 0),
            sum(r['stop'] >= 0 for r in quiet), sum(r['trips'] > 0 for r in quiet), max(r['peak_x3'] for r in quiet), time.time() - t), flush=True)


def section3():
    print('3. Threshold sweep with the other E015 settings fixed (zero delay, dwell 4, tau T/16, release 0.8 H), 2^21 clocks')
    for pair, levels in ((False, (3.9, 4.0, 4.179, 4.3, 4.5, 4.7, 4.8, 4.9, 5.0, 5.5, 6.0, 7.0, 8.0, 16.058)),
                         (True, (3.2, 3.3, 3.4, 3.6, 3.8, 4.0, 4.179, 4.3, 4.5, 5.0, 6.0, 7.0))):
        qpeak = max(sim(i, -.6, pair)['peak_x3'] for i in range(64))
        print('   %s: largest unprotected quiet |x3| over 64 phases %.4f (a threshold below it trips a quiet run)' % ('pair' if pair else 'direct', qpeak))
        for H in levels:
            rescue('H %.3f' % H, pair, H)


def section4():
    print('4. Other controller settings at |x3| > 4.179, direct summer')
    for d in (1, 2, 3, 5, 8, 16):
        rescue('dwell %d' % d, dwell=d)
    for t in (64, 32, 8, 4, 2):
        rescue('tau T/%d' % t, tau=1/t)
    for r in (.5, .6, .9, 1.):
        rescue('release %.1f H' % r, ratio=r)


def section5():
    print('5. Common RC error inside the +-2% trim band, direct summer, E015 unchanged')
    for rc in (.98, .99, .995, 1., 1.005, 1.01, 1.02):
        text = []
        for db in (-.6, -.4):
            base = off(False, db, rc)
            on = [sim(i, db, False, 4.179, rc=rc) for i in range(64)]
            stopped = [i for i in range(64) if base[i]['stop'] >= 0]
            text.append('%.1f dB: unprotected stops %2d, E015 trips on %2d runs (%2d of them unprotected survivors), rescues %2d/%2d' % (
                db, len(stopped), sum(o['trips'] > 0 for o in on), sum(on[i]['trips'] > 0 for i in range(64) if i not in stopped),
                sum(on[i]['stop'] < 0 for i in stopped), len(stopped)))
        print('   RC x%.3f | %s | %s' % (rc, *text), flush=True)


def section6():
    print('6. Guard level (the repository stops a run at max |x| > 32)')
    for pair in (False, True):
        for g in (16., 64., 1e3):
            alt = [sim(i, -.4, pair, guard=g) for i in range(64)]
            on = [sim(i, -.4, pair, 4.179, guard=g) for i in range(64)]
            shift = [a['stop'] - b['stop'] for a, b in zip(alt, off(pair)) if b['stop'] >= 0 and a['stop'] >= 0]
            print('   %-6s guard %-5g unprotected stops %d (at 32: %d), stop clock moves by %d to %d | E015 stops %s' % (
                'pair' if pair else 'direct', g, sum(a['stop'] >= 0 for a in alt), sum(b['stop'] >= 0 for b in off(pair)),
                min(shift), max(shift), [i for i, o in enumerate(on) if o['stop'] >= 0]), flush=True)


def section7():
    print('7. Pair with the threshold placed against its own quiet level, 2^27 clocks')
    for H in (3.2, 3.3):
        loud = [sim(i, -.4, True, H, horizon=2**27) for i in range(64)]
        quiet = [sim(i, -.6, True, H, horizon=2**27) for i in range(64)]
        print('   pair H %.1f: loud stops %s | trips total %d | quiet: stops %d, runs with a trip %s, largest |x3| %.4f' % (
            H, [(i, r['stop']) for i, r in enumerate(loud) if r['stop'] >= 0], sum(r['trips'] for r in loud),
            sum(r['stop'] >= 0 for r in quiet), [(i, r['trip1']) for i, r in enumerate(quiet) if r['trips'] > 0],
            max(r['peak_x3'] for r in quiet)), flush=True)


def section8():
    print('8. What a protected "stop" is: the same runs with the guard moved out of the way')
    for pair in (False, True):
        free = [sim(i, -.4, pair, guard=1e300) for i in range(64)]
        gone = [(f['over'] - b['over'])/(N21 - b['stop']) for f, b in zip(free, off(pair)) if b['stop'] >= 0]
        print('   unprotected %-6s no guard: %d runs cross 32; afterwards at least %.1f%% of decisions are flash excursions; largest |x3| by 2^21 is %.2g to %.2g' % (
            'pair' if pair else 'direct', len(gone), 100*min(gone), min(f['peak_x3'] for f, b in zip(free, off(pair)) if b['stop'] >= 0),
            max(f['peak_x3'] for f in free)), flush=True)
    for pair, levels in ((False, (3.9, 4.179, 4.5, 4.7, 4.8, 5.0, 5.5, 6.0, 8.0, 16.058)), (True, (3.2, 3.3, 3.6, 4.0, 4.179, 4.5, 5.0, 6.0, 16.058))):
        for H in levels:
            at32 = [sim(i, -.4, pair, H) for i in range(64)]
            free = [sim(i, -.4, pair, H, guard=1e6) for i in range(64)]
            print('   %-6s H %-6g guard 32: %2d stop | guard 1e6: %2d stop, %2d runs exceed |x3| 32, largest |x3| %.1f, median of per-run peaks %.1f' % (
                'pair' if pair else 'direct', H, sum(r['stop'] >= 0 for r in at32), sum(r['stop'] >= 0 for r in free),
                sum(r['peak_x3'] > 32 for r in free), max(r['peak_x3'] for r in free), float(np.median([r['peak_x3'] for r in free]))), flush=True)
    for i, r in enumerate(sim(i, -.4, True, 4.179, guard=1e6, horizon=2**27) for i in range(64)):
        if r['stop'] >= 0 or r['peak_x3'] > 32:
            print('   pair phase %2d, E015, guard 1e6, 2^27 clocks: stop %d, trips %d, largest |x3| %.3f (guard-32 stop at %d)' % (
                i, r['stop'], r['trips'], r['peak_x3'], sim(i, -.4, True, 4.179, horizon=2**27)['stop']), flush=True)


def section9():
    print('9. Sections 4 and 5 again with the guard at 1e6, direct summer, |x3| > 4.179')
    for label, kw in (('E015', {}), ('dwell 1', dict(dwell=1)), ('dwell 2', dict(dwell=2)), ('tau T/4', dict(tau=1/4)), ('tau T/2', dict(tau=1/2)),
                      ('RC x0.98', dict(rc=.98)), ('RC x0.99', dict(rc=.99))):
        at32 = [sim(i, -.4, False, 4.179, **kw) for i in range(64)]
        free = [sim(i, -.4, False, 4.179, guard=1e6, **kw) for i in range(64)]
        print('   %-9s guard 32: %2d stop | guard 1e6: %2d stop, %2d runs exceed |x3| 32, largest |x3| %.1f' % (
            label, sum(r['stop'] >= 0 for r in at32), sum(r['stop'] >= 0 for r in free), sum(r['peak_x3'] > 32 for r in free),
            max(r['peak_x3'] for r in free)), flush=True)


if __name__ == '__main__':
    for k in (sys.argv[1:] or '134562789'):
        globals()['section' + k]()
```

</details>

<details>
<summary>Output on the review machine</summary>

```text
1. Archived outcomes (results/phase4/phase_outcomes.csv) against the independent simulator
   OFF phase 2: first excursion, stop, excursions (3603, 1258781, 112579); frozen (3603, 1258781, 112579); peak x2 7.803936 x3 29.0865
   E015 phase 2: first trip 29610, trips 72, clocks closed 361, excursions 186547
   OFF phase 7: first excursion, stop, excursions (3936, 1136503, 101880); frozen (3936, 1136503, 101880); peak x2 8.853756 x3 27.9375
   E015 phase 7: first trip 48991, trips 129, clocks closed 582, excursions 188604
   rows differing in OFF status/clock, E015 status/clock, trips or 24-clean entry: 0 of 128
   quiet runs with a trip or stop: 0 of 128; largest quiet |x3| direct 3.8640, pair 3.1735
   entry histogram (kind, clocks): {('loud', 24): 113, ('loud', 25): 8, ('loud', 26): 1, ('loud', 51): 1, ('quiet', 24): 122, ('quiet', 25): 6}
3. Threshold sweep with the other E015 settings fixed (zero delay, dwell 4, tau T/16, release 0.8 H), 2^21 clocks
   direct: largest unprotected quiet |x3| over 64 phases 3.8640 (a threshold below it trips a quiet run)
   H 3.900            direct rescued 63/63 | survivors newly stopped [] | stops brought forward 0 | still stop []
   H 4.000            direct rescued 63/63 | survivors newly stopped [] | stops brought forward 0 | still stop []
   H 4.179            direct rescued 63/63 | survivors newly stopped [] | stops brought forward 0 | still stop []
   H 4.300            direct rescued 63/63 | survivors newly stopped [] | stops brought forward 0 | still stop []
   H 4.500            direct rescued 63/63 | survivors newly stopped [] | stops brought forward 0 | still stop []
   H 4.700            direct rescued 63/63 | survivors newly stopped [] | stops brought forward 0 | still stop []
   H 4.800            direct rescued 61/63 | survivors newly stopped [] | stops brought forward 0 | still stop [6, 38]
   H 4.900            direct rescued 59/63 | survivors newly stopped [] | stops brought forward 0 | still stop [6, 27, 38, 59]
   H 5.000            direct rescued 61/63 | survivors newly stopped [] | stops brought forward 0 | still stop [27, 59]
   H 5.500            direct rescued 57/63 | survivors newly stopped [] | stops brought forward 0 | still stop [4, 9, 18, 19, 36, 52]
   H 6.000            direct rescued 34/63 | survivors newly stopped [] | stops brought forward 0 | still stop 29 phases
   H 7.000            direct rescued  8/63 | survivors newly stopped [] | stops brought forward 0 | still stop 55 phases
   H 8.000            direct rescued  0/63 | survivors newly stopped [] | stops brought forward 0 | still stop 63 phases
   H 16.058           direct rescued  0/63 | survivors newly stopped [] | stops brought forward 1 | still stop 63 phases
   pair: largest unprotected quiet |x3| over 64 phases 3.1735 (a threshold below it trips a quiet run)
   H 3.200            pair   rescued 61/61 | survivors newly stopped [] | stops brought forward 0 | still stop []
   H 3.300            pair   rescued 61/61 | survivors newly stopped [] | stops brought forward 0 | still stop []
   H 3.400            pair   rescued 59/61 | survivors newly stopped [] | stops brought forward 1 | still stop [4, 36]
   H 3.600            pair   rescued 56/61 | survivors newly stopped [] | stops brought forward 1 | still stop [4, 13, 27, 36, 59]
   H 3.800            pair   rescued 57/61 | survivors newly stopped [] | stops brought forward 0 | still stop [13, 27, 45, 59]
   H 4.000            pair   rescued 60/61 | survivors newly stopped [] | stops brought forward 0 | still stop [45]
   H 4.179            pair   rescued 56/61 | survivors newly stopped [] | stops brought forward 1 | still stop [13, 23, 45, 55, 62]
   H 4.300            pair   rescued 55/61 | survivors newly stopped [] | stops brought forward 0 | still stop [5, 9, 13, 37, 41, 45]
   H 4.500            pair   rescued 44/61 | survivors newly stopped [] | stops brought forward 0 | still stop 17 phases
   H 5.000            pair   rescued 27/61 | survivors newly stopped [] | stops brought forward 0 | still stop 34 phases
   H 6.000            pair   rescued  4/61 | survivors newly stopped [] | stops brought forward 0 | still stop 57 phases
   H 7.000            pair   rescued  0/61 | survivors newly stopped [] | stops brought forward 0 | still stop 61 phases
4. Other controller settings at |x3| > 4.179, direct summer
   dwell 1            direct rescued 53/63 | survivors newly stopped [34] | stops brought forward 3 | still stop 10 phases
   dwell 2            direct rescued 60/63 | survivors newly stopped [] | stops brought forward 1 | still stop [29, 61, 63]
   dwell 3            direct rescued 63/63 | survivors newly stopped [] | stops brought forward 0 | still stop []
   dwell 5            direct rescued 63/63 | survivors newly stopped [] | stops brought forward 0 | still stop []
   dwell 8            direct rescued 63/63 | survivors newly stopped [] | stops brought forward 0 | still stop []
   dwell 16           direct rescued 63/63 | survivors newly stopped [] | stops brought forward 0 | still stop []
   tau T/64           direct rescued 63/63 | survivors newly stopped [] | stops brought forward 0 | still stop []
   tau T/32           direct rescued 63/63 | survivors newly stopped [] | stops brought forward 0 | still stop []
   tau T/8            direct rescued 63/63 | survivors newly stopped [] | stops brought forward 0 | still stop []
   tau T/4            direct rescued 62/63 | survivors newly stopped [] | stops brought forward 0 | still stop [9]
   tau T/2            direct rescued 15/63 | survivors newly stopped [34] | stops brought forward 14 | still stop 48 phases
   release 0.5 H      direct rescued 63/63 | survivors newly stopped [] | stops brought forward 0 | still stop []
   release 0.6 H      direct rescued 63/63 | survivors newly stopped [] | stops brought forward 0 | still stop []
   release 0.9 H      direct rescued 63/63 | survivors newly stopped [] | stops brought forward 0 | still stop []
   release 1.0 H      direct rescued 63/63 | survivors newly stopped [] | stops brought forward 0 | still stop []
5. Common RC error inside the +-2% trim band, direct summer, E015 unchanged
   RC x0.980 | -0.6 dB: unprotected stops 37, E015 trips on 49 runs (12 of them unprotected survivors), rescues 37/37 | -0.4 dB: unprotected stops 64, E015 trips on 64 runs ( 0 of them unprotected survivors), rescues 60/64
   RC x0.990 | -0.6 dB: unprotected stops  1, E015 trips on  4 runs ( 3 of them unprotected survivors), rescues  1/ 1 | -0.4 dB: unprotected stops 64, E015 trips on 64 runs ( 0 of them unprotected survivors), rescues 61/64
   RC x0.995 | -0.6 dB: unprotected stops  2, E015 trips on  2 runs ( 0 of them unprotected survivors), rescues  2/ 2 | -0.4 dB: unprotected stops 64, E015 trips on 64 runs ( 0 of them unprotected survivors), rescues 64/64
   RC x1.000 | -0.6 dB: unprotected stops  0, E015 trips on  0 runs ( 0 of them unprotected survivors), rescues  0/ 0 | -0.4 dB: unprotected stops 63, E015 trips on 64 runs ( 1 of them unprotected survivors), rescues 63/63
   RC x1.005 | -0.6 dB: unprotected stops  0, E015 trips on  0 runs ( 0 of them unprotected survivors), rescues  0/ 0 | -0.4 dB: unprotected stops 56, E015 trips on 64 runs ( 8 of them unprotected survivors), rescues 56/56
   RC x1.010 | -0.6 dB: unprotected stops  0, E015 trips on  0 runs ( 0 of them unprotected survivors), rescues  0/ 0 | -0.4 dB: unprotected stops 33, E015 trips on 64 runs (31 of them unprotected survivors), rescues 33/33
   RC x1.020 | -0.6 dB: unprotected stops  0, E015 trips on  0 runs ( 0 of them unprotected survivors), rescues  0/ 0 | -0.4 dB: unprotected stops  7, E015 trips on 51 runs (44 of them unprotected survivors), rescues  7/ 7
6. Guard level (the repository stops a run at max |x| > 32)
   direct guard 16    unprotected stops 63 (at 32: 63), stop clock moves by -16 to -1 | E015 stops []
   direct guard 64    unprotected stops 63 (at 32: 63), stop clock moves by 1 to 20 | E015 stops []
   direct guard 1000  unprotected stops 63 (at 32: 63), stop clock moves by 43 to 123 | E015 stops []
   pair   guard 16    unprotected stops 61 (at 32: 61), stop clock moves by -16 to -1 | E015 stops [1, 6, 8, 12, 13, 20, 23, 33, 38, 40, 41, 45, 47, 52, 55, 62]
   pair   guard 64    unprotected stops 61 (at 32: 61), stop clock moves by 1 to 16 | E015 stops []
   pair   guard 1000  unprotected stops 61 (at 32: 61), stop clock moves by 41 to 120 | E015 stops []
2. E015 on every phase for 2^27 clocks (the repository encloses phases 2 and 7 only)
   direct phases 2 and 7: trips 3784 and 7178, excursions 11953770 and 12138634 (archived 3784, 7178, 11953770, 12138634)
   direct loud stops [] | trips total 671185, per phase 37 to 65070 | largest |x3| among survivors 9.556 | quiet: stops 0, runs with a trip 0, largest |x3| 3.8649 | 542 s
   pair   loud stops [(13, 728872), (23, 328592), (30, 4069613), (45, 620872), (55, 148592), (62, 441613)] | trips total 376584, per phase 6 to 55873 | largest |x3| among survivors 23.771 | quiet: stops 0, runs with a trip 0, largest |x3| 3.1749 | 436 s
7. Pair with the threshold placed against its own quiet level, 2^27 clocks
   pair H 3.2: loud stops [] | trips total 732470 | quiet: stops 0, runs with a trip [], largest |x3| 3.1749
   pair H 3.3: loud stops [] | trips total 501079 | quiet: stops 0, runs with a trip [], largest |x3| 3.1749
8. What a protected "stop" is: the same runs with the guard moved out of the way
   unprotected direct no guard: 63 runs cross 32; afterwards at least 100.0% of decisions are flash excursions; largest |x3| by 2^21 is 1.4e+07 to 3.4e+07
   unprotected pair   no guard: 61 runs cross 32; afterwards at least 100.0% of decisions are flash excursions; largest |x3| by 2^21 is 1.4e+07 to 3.4e+07
   direct H 3.9    guard 32:  0 stop | guard 1e6:  0 stop,  0 runs exceed |x3| 32, largest |x3| 8.8, median of per-run peaks 7.4
   direct H 4.179  guard 32:  0 stop | guard 1e6:  0 stop,  0 runs exceed |x3| 32, largest |x3| 9.6, median of per-run peaks 7.9
   direct H 4.5    guard 32:  0 stop | guard 1e6:  0 stop,  0 runs exceed |x3| 32, largest |x3| 12.0, median of per-run peaks 6.4
   direct H 4.7    guard 32:  0 stop | guard 1e6:  0 stop,  0 runs exceed |x3| 32, largest |x3| 17.2, median of per-run peaks 6.4
   direct H 4.8    guard 32:  2 stop | guard 1e6:  0 stop,  2 runs exceed |x3| 32, largest |x3| 37.4, median of per-run peaks 6.5
   direct H 5      guard 32:  2 stop | guard 1e6:  0 stop,  2 runs exceed |x3| 32, largest |x3| 54.4, median of per-run peaks 7.2
   direct H 5.5    guard 32:  6 stop | guard 1e6:  0 stop,  6 runs exceed |x3| 32, largest |x3| 6183.7, median of per-run peaks 9.0
   direct H 6      guard 32: 29 stop | guard 1e6:  0 stop, 29 runs exceed |x3| 32, largest |x3| 6051.8, median of per-run peaks 27.6
   direct H 8      guard 32: 63 stop | guard 1e6:  0 stop, 63 runs exceed |x3| 32, largest |x3| 6194.2, median of per-run peaks 5910.0
   direct H 16.058 guard 32: 63 stop | guard 1e6:  0 stop, 63 runs exceed |x3| 32, largest |x3| 6201.2, median of per-run peaks 5663.9
   pair   H 3.2    guard 32:  0 stop | guard 1e6:  0 stop,  0 runs exceed |x3| 32, largest |x3| 9.6, median of per-run peaks 7.2
   pair   H 3.3    guard 32:  0 stop | guard 1e6:  0 stop,  0 runs exceed |x3| 32, largest |x3| 18.9, median of per-run peaks 7.0
   pair   H 3.6    guard 32:  5 stop | guard 1e6:  0 stop,  5 runs exceed |x3| 32, largest |x3| 54.7, median of per-run peaks 6.5
   pair   H 4      guard 32:  1 stop | guard 1e6:  0 stop,  1 runs exceed |x3| 32, largest |x3| 33.6, median of per-run peaks 6.9
   pair   H 4.179  guard 32:  5 stop | guard 1e6:  0 stop,  5 runs exceed |x3| 32, largest |x3| 43.2, median of per-run peaks 8.0
   pair   H 4.5    guard 32: 17 stop | guard 1e6:  0 stop, 17 runs exceed |x3| 32, largest |x3| 111.6, median of per-run peaks 13.8
   pair   H 5      guard 32: 34 stop | guard 1e6:  0 stop, 34 runs exceed |x3| 32, largest |x3| 6180.1, median of per-run peaks 36.5
   pair   H 6      guard 32: 57 stop | guard 1e6:  0 stop, 57 runs exceed |x3| 32, largest |x3| 6242.9, median of per-run peaks 5832.0
   pair   H 16.058 guard 32: 61 stop | guard 1e6:  0 stop, 61 runs exceed |x3| 32, largest |x3| 6209.1, median of per-run peaks 5826.8
   pair phase 13, E015, guard 1e6, 2^27 clocks: stop -1, trips 4369, largest |x3| 33.698 (guard-32 stop at 728872)
   pair phase 23, E015, guard 1e6, 2^27 clocks: stop -1, trips 2496, largest |x3| 33.116 (guard-32 stop at 328592)
   pair phase 30, E015, guard 1e6, 2^27 clocks: stop -1, trips 5311, largest |x3| 43.191 (guard-32 stop at 4069613)
   pair phase 45, E015, guard 1e6, 2^27 clocks: stop -1, trips 4369, largest |x3| 33.698 (guard-32 stop at 620872)
   pair phase 55, E015, guard 1e6, 2^27 clocks: stop -1, trips 2494, largest |x3| 33.116 (guard-32 stop at 148592)
   pair phase 62, E015, guard 1e6, 2^27 clocks: stop -1, trips 5421, largest |x3| 43.191 (guard-32 stop at 441613)
9. Sections 4 and 5 again with the guard at 1e6, direct summer, |x3| > 4.179
   E015      guard 32:  0 stop | guard 1e6:  0 stop,  0 runs exceed |x3| 32, largest |x3| 9.6
   dwell 1   guard 32: 11 stop | guard 1e6:  0 stop, 11 runs exceed |x3| 32, largest |x3| 52.6
   dwell 2   guard 32:  3 stop | guard 1e6:  0 stop,  3 runs exceed |x3| 32, largest |x3| 51.8
   tau T/4   guard 32:  1 stop | guard 1e6:  0 stop,  1 runs exceed |x3| 32, largest |x3| 41.3
   tau T/2   guard 32: 49 stop | guard 1e6:  0 stop, 49 runs exceed |x3| 32, largest |x3| 3691.5
   RC x0.98  guard 32:  4 stop | guard 1e6:  0 stop,  4 runs exceed |x3| 32, largest |x3| 135.1
   RC x0.99  guard 32:  3 stop | guard 1e6:  0 stop,  3 runs exceed |x3| 32, largest |x3| 41.3
```

</details>

### Exploratory settings on all 64 phases

This one uses the repository's kernel through `phase4.shield`. Run `python family_checks.py`. It takes a few minutes.

<details>
<summary>family_checks.py</summary>

```python
"""Exploratory x3 and flash settings on all 64 direct phases, with the repository's own kernel (phase4.shield)."""
from phase4 import shield as s
P = s.policies()
off = [s.simulate(s.Stimulus(i, -4)).summary['stop_clock'] for i in range(64)]
stopped = [i for i in range(64) if off[i] is not None]
quiet = {}
for name in ('E015', 'E019', 'E023', 'E035', 'E031', 'E027', 'E025', 'E026', 'E021', 'E033', 'E013', 'E016'):
    p = P[name]
    loud = [s.simulate(s.Stimulus(i, -4), False, p).summary for i in range(64)]
    fails = [i for i in stopped if loud[i]['stop_clock'] is not None]
    if (p.sensor, p.H) not in quiet:        # a quiet run that never trips does not depend on delay, dwell or tau
        q = [s.simulate(s.Stimulus(i, -6), False, p).summary for i in range(64)]
        quiet[p.sensor, p.H] = sum(r['trips'] == 0 and r['stop_clock'] is None for r in q)
    print('%s %-5s delay %-3s H %-6s dwell %d tau %-6s | phases 2 and 7 %s | rescued %2d/%2d | quiet spared %2d/64 | survivors newly stopped %s | still stop %s' % (
        name, p.sensor, p.delay, p.H, p.dwell, p.tau, 'pass' if 2 not in fails and 7 not in fails else 'fail',
        len(stopped) - len(fails), len(stopped), quiet[p.sensor, p.H],
        [i for i in range(64) if off[i] is None and loud[i]['stop_clock'] is not None],
        fails if len(fails) <= 10 else '%d phases' % len(fails)), flush=True)
```

</details>

<details>
<summary>Output on the review machine</summary>

```text
E015 x3    delay 0   H 4.179  dwell 4 tau 0.0625 | phases 2 and 7 pass | rescued 63/63 | quiet spared 64/64 | survivors newly stopped [] | still stop []
E019 x3    delay 0.5 H 4.179  dwell 4 tau 0.0625 | phases 2 and 7 pass | rescued 63/63 | quiet spared 64/64 | survivors newly stopped [] | still stop []
E023 x3    delay 1   H 4.179  dwell 4 tau 0.0625 | phases 2 and 7 fail | rescued 23/63 | quiet spared 64/64 | survivors newly stopped [] | still stop 40 phases
E035 flash delay 1   H 3.217  dwell 4 tau 0.0625 | phases 2 and 7 pass | rescued 51/63 | quiet spared 64/64 | survivors newly stopped [] | still stop 12 phases
E031 flash delay 0.5 H 3.217  dwell 4 tau 0.0625 | phases 2 and 7 pass | rescued 63/63 | quiet spared 64/64 | survivors newly stopped [] | still stop []
E027 flash delay 0   H 3.217  dwell 4 tau 0.0625 | phases 2 and 7 pass | rescued 63/63 | quiet spared 64/64 | survivors newly stopped [] | still stop []
E025 flash delay 0   H 3.217  dwell 1 tau 0.0625 | phases 2 and 7 pass | rescued 63/63 | quiet spared 64/64 | survivors newly stopped [] | still stop []
E026 flash delay 0   H 3.217  dwell 1 tau 0.5    | phases 2 and 7 pass | rescued 12/63 | quiet spared 64/64 | survivors newly stopped [] | still stop 51 phases
E021 x3    delay 1   H 4.179  dwell 1 tau 0.0625 | phases 2 and 7 fail | rescued  1/63 | quiet spared 64/64 | survivors newly stopped [34] | still stop 62 phases
E033 flash delay 1   H 3.217  dwell 1 tau 0.0625 | phases 2 and 7 fail | rescued  4/63 | quiet spared 64/64 | survivors newly stopped [34] | still stop 59 phases
E013 x3    delay 0   H 4.179  dwell 1 tau 0.0625 | phases 2 and 7 fail | rescued 53/63 | quiet spared 64/64 | survivors newly stopped [34] | still stop [0, 2, 4, 5, 10, 20, 31, 36, 42, 52]
E016 x3    delay 0   H 4.179  dwell 4 tau 0.5    | phases 2 and 7 fail | rescued 15/63 | quiet spared 64/64 | survivors newly stopped [34] | still stop 48 phases
```

</details>

### Theorem gains, re-entry sampling, interval inputs and the ladder residual

Run `python proof_checks.py`. It takes about five minutes, most of it building the interval tables of `phase4.transfer`.

<details>
<summary>proof_checks.py</summary>

```python
"""Reviewer checks of the Phase IV interval results at 8b2dc61. Run from the repo root: python proof_checks.py"""
import json, math
import numpy as np, mpmath as mp
from scipy.linalg import expm

E1 = ['0.6131436144012371', '1.6875583496182172', '2.3212912842376277', '0.023131885315053186', '0.9614542784091373']
P, QQ, R, W2, D = map(float, E1)
W = math.sqrt(W2)


def plant(pair):
    """Sampled 4-state recurrence in the notation of docs/phase-iv-proof.md, from expm only."""
    q, r, j, d = (QQ + D*W2, R - D*W*math.tan(W/4), D*W/math.sin(W/2), 0.) if pair else (QQ, R, 0., D)
    M = np.array([[0, 0, 0], [P, 0, -W2], [q, 1, 0]])
    aug = np.zeros((6, 6)); aug[:3, :3] = M; aug[:3, 3:] = np.eye(3)
    flow = lambda t: (expm(aug*t)[:3, :3], expm(aug*t)[:3, 3:])
    h, k = np.array([-1, 0, -r]), np.array([-1, 0, -(r + j)])
    F1, L1 = flow(1.); _, Lh = flow(.5)
    B = np.r_[Lh@k, 1.]
    C = np.array([0, 0, 1., -d])
    A = np.zeros((4, 4)); A[:3, :3] = F1; A[:3, 3] = L1@h - B[:3]; A += np.outer(B, C)
    x1 = W2*(1 + d)/P
    s = np.array([x1, r - q*x1, 1 + d, 1.])
    return A, B, C, s, flow, M, h, k, d


# 1. Conditional theorem: recompute the three gains of the nominal pair in binary64.
A, B, C, s, flow, *_ = plant(True)
rows = [C]
for _ in range(400):
    rows.append(rows[-1]@A)
rows = np.array(rows)
g_word = abs(rows@B).sum()
g_state = abs(rows[:, :3]).sum()
ts = (np.arange(4000) + .5)/4000
kern = np.array([np.r_[flow(t)[1][:, 0], 0.] - s for t in ts])          # (L(t)e1, 0) - s
g_slew = abs(rows@kern.T).sum(0).mean()
total = .631 + (1/15 + .005)*g_word + .0248*g_slew + .004*g_state + .005
rec = json.load(open('results/phase4/proof.json'))['nominal_pair']
print('1. pair gains (float): word %.6f state %.6f slew %.6f -> |v|+0.004 <= %.6f' % (g_word, g_state, g_slew, total))
for c in rec:
    print('   archived %d cells: word %s state %s slew %s total %s' % (c['cells'], c['decision_gain_upper'][:9],
          c['state_gain_upper'][:9], c['slew_gain_upper'][:9], c['abs_flash_plus_shift_upper'][:12]))

# 2. Re-entry theorem: try to falsify it by sampling starts whose first 24 decisions are clean.
rng = np.random.default_rng(20261215)
for pair in (False, True):
    A, B, C, s, flow, M, h, k, d = plant(pair)
    F, L = flow(.5)
    m = 400000
    x = rng.uniform(-1, 1, (m, 3))*rng.choice([[.5, 1.5, 1.5], [2, 3, 3], [8, 8, 8], [32, 32, 32]], m)
    prev = rng.choice(np.r_[np.arange(-15, 16, 2), 0], m)/15
    ph = rng.uniform(0, 2*np.pi, m)
    om = 2*np.pi*3.68/640
    aug = np.zeros((5, 5)); aug[:3, :3] = M; aug[0, 3] = 1; aug[3, 4] = om; aug[4, 3] = -om
    E = expm(aug/2)                                                       # carries (sin, cos) exactly
    Fu = E[:3, 3:]
    ok = np.ones(m, bool); worst_v = np.zeros(m); worst_x3 = np.zeros(m); late = np.zeros(m, bool)
    for n in range(424):
        v = x[:, 2] - d*prev
        over = abs(v) > 16/15
        trip = abs(x[:, 2]) > 4.179
        if n < 24:
            ok &= ~over & ~trip & (abs(x).max(1) <= 32)
        else:
            late |= ok & (over | trip)
            worst_v = np.maximum(worst_v, np.where(ok, abs(v), 0)); worst_x3 = np.maximum(worst_x3, np.where(ok, abs(x[:, 2]), 0))
        y = (2*np.clip(np.floor(v*7.5), -8, 7) + 1)/15
        for half, a in ((0, prev), (1, y)):
            t = n + half/2
            u = .5*np.c_[np.sin(om*t + ph), np.cos(om*t + ph)]
            x = x@F.T + u@Fu.T + np.outer(prev, h)@L.T + np.outer(a - prev, k)@L.T
        prev = y
    print('2. re-entry %-6s: %d of %d sampled starts have 24 clean decisions; later excursion or trip in %d; max |v| %.4f, max |x3| %.4f after decision 24'
          % ('pair' if pair else 'direct', ok.sum(), m, late.sum(), worst_v.max(), worst_x3.max()))
rec = json.load(open('results/phase4/reentry.json'))
print('   archived bounds: direct flash %s x3 %s; pair flash %s x3 %s' % tuple(rec[k]['bounds'][t]['total'] for k in ('direct', 'pair') for t in ('flash', 'x3')))

# 3. Enclosure inputs of phase4/transfer.py against 60-digit mpmath: flow coefficients and drive table.
from phase4 import transfer as tr
mp.mp.dps = 60
Dg = tr.D
worst_c = worst_t = 0
for pair in (False, True):
    p, q, r, w2, d = map(mp.mpf, E1)
    j = mp.mpf(0)
    if pair:
        w = mp.sqrt(w2)
        q, r, j, d = q + d*w2, r - d*w*mp.tan(w/4), d*w/mp.sin(w/2), mp.mpf(0)
    om = 2*mp.pi*46/8000
    full = {}
    for rate in (0, 16):
        halves = []
        for second in (False, True):                 # columns x1 x2 x3 sin cos prev new
            G = mp.zeros(7)
            G[0, 3] = 1
            G[0, 6 if second else 5] = -1
            G[1, 0], G[1, 1], G[1, 2] = p, -rate, -w2
            G[2, 0], G[2, 1] = q, 1
            if second:
                G[2, 6], G[2, 5] = -(r + j), j
            else:
                G[2, 5] = -r
            G[3, 4], G[4, 3] = om, -om
            halves.append(mp.expm(G/2))
        full[rate] = halves[1]*halves[0]
    mine = [f for rate in (0, 16) for i in (1, 2) for f in (full[rate][i, 1], full[rate][i, 2], full[rate][i, 0],
                                                            full[rate][i, 5] + full[rate][i, 0]/2, full[rate][i, 6])] + [d]
    theirs = tr.flow(pair, 0)[1] + tr.flow(pair, 16)[1] + [tr.flow(pair, 0)[2]]
    worst_c = max(worst_c, max(abs(mp.mpf(int(t)) - Dg*m) for t, m in zip(theirs, mine, strict=True)))
    # drive table for phase 2 at -0.4 dB with the restored tail
    idx, end = 2, 2**21
    tab = tr.stimulus(idx, -4, pair, end, 512)
    val = lambda row: int(row[0])*tr.LIMB + int(row[1])
    amp = mp.power(10, mp.mpf(-4)/200)
    cosk = lambda n: mp.cos(2*mp.pi*((125*idx + 46*n) % 8000)/8000)
    sink = lambda n: mp.sin(2*mp.pi*((125*idx + 46*n) % 8000)/8000)
    key = [mp.mpf(0)]
    for n in range(4096):
        key.append(key[-1] + amp*n/4096*(cosk(n) - cosk(n + 1))/om)
    def truth(n):                                    # (clock, amplitude, integral) for table row n
        if n <= 4096:
            return n, amp*min(n, 4096)/4096, key[n]
        if n < 8096:
            return n, amp, key[4096] + amp*(cosk(4096) - cosk(n))/om
        c = end + n - 8096
        at = key[4096] + amp*(cosk(4096) - cosk(end))/om
        return c, mp.mpf(.5), at + (cosk(end) - cosk(c))/(2*om)
    for n in list(range(0, 8096, 97)) + [4095, 4096, 4097, 8095, 8096, 8097, 8300, 8607]:
        c, a, integ = truth(n)
        row = tab[5*n:5*n + 5]
        worst_t = max(worst_t, abs(mp.mpf(val(row[0])) - Dg*integ))
        for m_, rate in enumerate((0, 16)):
            for i_, i in enumerate((1, 2)):
                true = full[rate][i, 0]*integ + a*(full[rate][i, 3]*sink(c) + full[rate][i, 4]*cosk(c))
                worst_t = max(worst_t, abs(mp.mpf(val(row[1 + 2*m_ + i_])) - Dg*true))
print('3. transfer.py against mpmath, in grid units of 1/(3e21): worst flow coefficient error %s, worst drive-table error %s (budget 1 each)'
      % (mp.nstr(worst_c, 3), mp.nstr(worst_t, 3)))

# 4. Ladder exclusion against the comparator residual left after trim, using the repository's own functions.
from fractions import Fraction as Q
from formal import offsets
from phase4 import device_history as dh
for pair, mask, last in ((False, 2404, 89), (True, 5586, 31)):
    samples = list(dh.observations(pair, offsets.witness(pair, mask, last)['words']))
    out = []
    for radius in (Q(1, 8), Q(3, 16), Q(1, 4)):
        dh.RADIUS = radius
        out.append('%.4f LSB -> %.6f' % (radius, max(dh.slope(*dh.intervals(samples, None)[2:])[0], 0)))
    print('4. %-6s necessary ladder segment error by comparator residual: %s' % ('pair' if pair else 'direct', '; '.join(out)))
```

</details>

<details>
<summary>Output on the review machine</summary>

```text
1. pair gains (float): word 4.494631 state 8.509861 slew 2.562524 -> |v|+0.004 <= 1.055705
   archived 32 cells: word 4.4946341 state 8.5098625 slew 2.6693970 total 1.0583559447
   archived 64 cells: word 4.4946341 state 8.5098625 slew 2.6160435 total 1.0570327786
2. re-entry direct: 33384 of 400000 sampled starts have 24 clean decisions; later excursion or trip in 0; max |v| 0.7886, max |x3| 1.2947 after decision 24
2. re-entry pair  : 33672 of 400000 sampled starts have 24 clean decisions; later excursion or trip in 0; max |v| 0.7879, max |x3| 0.7879 after decision 24
   archived bounds: direct flash 0.847410912 x3 1.414079726; pair flash 0.848009905 x3 0.848009905
3. transfer.py against mpmath, in grid units of 1/(3e21): worst flow coefficient error 0.493, worst drive-table error 0.499 (budget 1 each)
4. direct necessary ladder segment error by comparator residual: 0.1250 LSB -> 0.222518; 0.1875 LSB -> 0.097518; 0.2500 LSB -> 0.000000
4. pair   necessary ladder segment error by comparator residual: 0.1250 LSB -> 0.178020; 0.1875 LSB -> 0.053020; 0.2500 LSB -> 0.000000
```

</details>

### The repository kernel with a higher guard

Make a scratch copy with `git archive HEAD | tar -x -C <dir>`. In the copy change `#define GUARD (32*K)` to `#define GUARD (200*K)` in `phase4/shield.c`. Save the script in the copy's root and run `python guard200_checks.py` there. The fixed-point grid represents magnitudes up to 273, so 200 is the practical ceiling. I ran the two halves as separate files and joined them here.

<details>
<summary>guard200_checks.py</summary>

```python
"""Run inside a scratch copy of the tree whose phase4/shield.c has GUARD changed from 32*K to 200*K."""
from phase4 import shield as s
e = s.policies()['E015']
for i in (13, 23, 45, 55, 62, 2):
    r = s.simulate(s.Stimulus(i, -4), True, e).summary
    print('repository kernel, guard 200, pair phase %2d E015: stop %s, trips %d, closed %.0f clocks, peak |x3| %.3f, peak |x2| %.3f' % (
        i, r['stop_clock'], r['trips'], r['closed_T'], r['peak_x3'], r['peak_x2']))
P = s.policies()
for name in ('E015', 'E026', 'E035', 'E023', 'E016', 'P001', 'P037'):
    p = P[name]
    for pair in (False, True):
        if pair and name != 'E015':
            continue
        r = [s.simulate(s.Stimulus(i, -4), pair, p).summary for i in range(64)]
        print('repository kernel, guard 200: %s %-6s %-5s delay %-3s H %-7s dwell %d tau %-6s | stops %2d | runs exceeding |x3| 32: %2d | largest |x3| among completed %.1f' % (
            name, 'pair' if pair else 'direct', p.sensor, p.delay, p.H, p.dwell, p.tau, sum(x['stop_clock'] is not None for x in r),
            sum(x['peak_x3'] > 32 for x in r), max([x['peak_x3'] for x in r if x['stop_clock'] is None] or [0])), flush=True)
```

</details>

<details>
<summary>Output on the review machine</summary>

```text
repository kernel, guard 200, pair phase 13 E015: stop None, trips 108, closed 701 clocks, peak |x3| 33.698, peak |x2| 2.669
repository kernel, guard 200, pair phase 23 E015: stop None, trips 42, closed 348 clocks, peak |x3| 33.116, peak |x2| 2.958
repository kernel, guard 200, pair phase 45 E015: stop None, trips 99, closed 657 clocks, peak |x3| 33.698, peak |x2| 2.669
repository kernel, guard 200, pair phase 55 E015: stop None, trips 37, closed 328 clocks, peak |x3| 33.116, peak |x2| 2.958
repository kernel, guard 200, pair phase 62 E015: stop None, trips 74, closed 582 clocks, peak |x3| 43.191, peak |x2| 2.591
repository kernel, guard 200, pair phase  2 E015: stop None, trips 823, closed 5096 clocks, peak |x3| 9.491, peak |x2| 2.601
repository kernel, guard 200: E015 direct x3    delay 0   H 4.179   dwell 4 tau 0.0625 | stops  0 | runs exceeding |x3| 32:  0 | largest |x3| among completed 9.6
repository kernel, guard 200: E015 pair   x3    delay 0   H 4.179   dwell 4 tau 0.0625 | stops  0 | runs exceeding |x3| 32:  5 | largest |x3| among completed 43.2
repository kernel, guard 200: E026 direct flash delay 0   H 3.217   dwell 1 tau 0.5    | stops 11 | runs exceeding |x3| 32: 51 | largest |x3| among completed 159.5
repository kernel, guard 200: E035 direct flash delay 1   H 3.217   dwell 4 tau 0.0625 | stops  4 | runs exceeding |x3| 32: 12 | largest |x3| among completed 76.7
repository kernel, guard 200: E023 direct x3    delay 1   H 4.179   dwell 4 tau 0.0625 | stops 21 | runs exceeding |x3| 32: 40 | largest |x3| among completed 115.2
repository kernel, guard 200: E016 direct x3    delay 0   H 4.179   dwell 4 tau 0.5    | stops 13 | runs exceeding |x3| 32: 49 | largest |x3| among completed 139.4
repository kernel, guard 200: P001 direct x2    delay 0   H 5.0815  dwell 1 tau 0.0625 | stops 63 | runs exceeding |x3| 32: 63 | largest |x3| among completed 5.5
repository kernel, guard 200: P037 direct flash delay 0   H 1.2     dwell 1 tau 0.0625 | stops  0 | runs exceeding |x3| 32:  0 | largest |x3| among completed 7.5
```

</details>
