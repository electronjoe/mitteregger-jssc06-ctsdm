# Phase IV results · Can the loop recover?

[Gerhard Mitteregger et al., JSSC 2006](https://doi.org/10.1109/JSSC.2006.884332) · [Overview](../README.md) · [28 claims](../results/phase4/claims.csv) · [Rebuild](reproduction.md#phase-iv) · [Compact outcomes](../results/phase4) · [Regenerate detailed tables](phase-iv-data.md)

**A one-clock delay changes the answer in the model.** Which node did the overload comparators watch, and how long after a crossing could the switches across C₂ conduct? In the reconstructed loop a one-clock change in the assumed response time changes a digital decision two clocks after the first trip. In an active-RC circuit with an ideal amplifier, closing the switch immediately reproduces all 64 local decisions and the entire sequence of switch states. Applying that same rule to another topology can bring failure forward by over a million clocks.

These experiments extend the analysis of the published architecture. **All new failures are in the reconstruction, numerical methods or proposed substitutes. We found no high-confidence error in the paper.** The chip measurements remain the authors' results.

## What the switch did

![Two sufficient trigger limits and their midpoint above the sampled third state, C₂ voltage and words with and without E015. Four shaded intervals mark closure.](../figures/phase4/switch.png)

Two different ideas are visible here. The green interval shows thresholds that buy time to act on two particular starts. The lower plots show the consequence of choosing **one** of those thresholds. At 29,610 the measured state is 4.366. The new rule closes a shunt on the **second** state. The voltage across C₂ falls from about 237 mV to nearly zero in half a clock. The detector watches the **third** state, which can keep moving. Four closures occupy 17 clocks. Blue circles come from the independent active-RC netlist, initialized 16 clocks before the first trip. Each voltage uses our chosen normalization. [Series and flags](phase-iv-data.md#shield_tracecsv) · [Circuit readings](phase-iv-data.md#rc_switchcsv)

Use the [same 3.68 MHz ramp as Phase III](../formal/phase_controls.md). Increase the amplitude from −0.6 to −0.4 dB relative to DAC peak in separate runs. “Quiet” below means the lower of those two levels. Even at that level the flash can repeatedly exceed its nominal range. A “stop” means a sampled model state crossed the guard at magnitude 32. That guard has no claimed physical voltage equivalent.

| What changed | Result | How much confidence this adds |
|---|---|---|
| [Detect before the stop](phase-iv-detectors.md) | All 36 midpoint settings triggered in time on both loud starts. All 72 loud runs still stopped. The other 36 primary settings disturbed both quiet starts. | A certified detection interval does not guarantee a successful intervention. No planned setting passed the joint objective. |
| [Try earlier closure](phase-iv-shield.md) | Seven of 36 **exploratory** settings passed. We froze the first in grid order, E015, on starts 2 and 7. | This demonstrates existence under our assumptions. Selection prevents treating those two starts as independent predictions. |
| [Transfer to the other 62 phases](../results/phase4/shield_transfer.csv) | E015 spared 62/62 quiet starts on each topology. Among loud controls that stopped, it rescued 61/61 direct and 54/59 paired. | [Integer enclosures](../results/phase4/phase_outcomes.csv) confirm guard outcomes for the entire discrete grid. The phases share a model and known unprotected results. There is no probability or yield interpretation. |
| [Restore peak 0.5](phase-iv-review-shield.md) | Of 256 protected trials, 251 reached restoration. All 251 met the 24-clean-decision test within 51 clocks. A tighter independent derivation needs just **ten** clean decisions. | Thereafter no flash excursion or new closure is possible under the stated input and nominal model assumptions. Indefinite signal quality is a different question. |
| [Recover tone quality](../results/phase4/restore.json) | All 16 measured blocks on the two direct selection runs passed, with at most 0.817 dB SNDR loss against clean controls. | The words are enclosed. FFT measurements are numerical. Three of eight direct burst challenges stopped. |
| [Keep the input loud](../results/phase4/induction.json) | Two direct runs completed 134,217,728 clocks each, about 210 ms. Six attempts to prove perpetual containment remained inconclusive. | Extends the finite horizon 64-fold. Merged enclosures can reach states that real trajectories never visit. |

E015 samples $|x_3|>4.179$, closes with zero added delay, discharges C₂ with time constant $T/16$ and holds for at least four clocks. It releases when $|x_3|\le3.3432$. The certified margin at the quiet end is only 0.000837 in model units. We do not know whether the chip could realize that sensing accuracy, latency or conductance.

![Starts at 13, 23, 45, 55 and 62 stop on the retuned pair. Two selected direct runs pass the eight recovery blocks.](../figures/phase4/transfer.png)

**The exception worth inspecting is phase 55.** In the paired model the guard moved from 1,260,892 to 148,592 clocks with protection. In all, the two selection phases plus the 62 transfer phases give **63/63** rescues on the direct summer and **56/61** on the pair. A surviving unprotected run is excluded from the rescue denominator. [Event counterchecks](phase-iv-review-shield.md) · [Block values](phase-iv-data.md#shield_blockscsv)

## Circuit evidence and its limits

| Test | Outcome | Interpretation |
|---|---|---|
| [Controlled currents](phase-iv-gm.md) and [differential active RC](phase-iv-rc.md) | Across 64 previously withheld words and seven signed observables, the largest difference was $1.93\times10^{-8}$ on paired state 3 at decision 28. Both also passed all 256 code transitions. | Two independent node constructions agree well inside the $10^{-5}$ sample tolerance. Both use E1, the same timing convention and ngspice 44.2. |
| [Closed loop](phase-iv-review-circuit.md) | At 4 MHz, adding a 60 dB, 2 GHz, 20 Ω amplifier changed code 6 to 7 at decision 1. Doubling the overload warm-up changed 42 of 64 finite-model words. | Even with common command history, hidden states and sampler definition matter. We stopped short of long-run prediction using this amplifier. |
| [Conditional theorem](phase-iv-proof.md) | With the nominal paired map, 0.004 arbitrary state error per clock, sensing error 0.001 and cut motion 0.004, flash magnitude plus clearance stays below 1.058356. | The bound is uniform over the specified input class. The measured finite-amplifier residual reached 0.1252, outside its hypotheses. |
| [Keep one more state](phase-iv-review-proof.md) | A forced 2 ps copy pole can exceed the original error budget. With the pole explicitly modeled, even 10 ps plus 0.004 **additional** state error gives an upper limit of 1.059140. | This extends the proof to one fixed settling law from rest. Actual branch dynamics and correlations are unknown. |
| [Gain recovery](phase-iv-proof.md) | Worst error amplification for one step coefficient falls from 172.26 at three readings to 13.72 at eight and 1 at 22. The full-state step fixture hits its guard at 18. | The late step rows are analytical. A separate pulse run survives 40 clocks. A wrong timing model can give a plausible but wrong three-sample fit. |
| [Substitute DAC](phase-iv-device.md) | With SG13G2 MOS devices, adding isolated transitions failed the 1% charge or 2 ps centroid test in 95/132 switched branch events. After refinement 35 passed and two stayed open. | A [four-waveform check](phase-iv-review-device.md) isolates +1.346456 fC of interaction at one operating point. The failed approximation was excluded from the spectral runs. |
| [Calibration and ladder](phase-iv-device.md) | All 23,328 synthetic replica settings met the RC target. 482 missed at least one target stage. Two fixed 16 MHz histories require segment errors of at least 0.222518080 and 0.178019785 LSB under the assumed trim. | Replica accuracy need not transfer. The history exclusions concern two exact prefixes. Other overload paths and the actual trim law remain open. |

### Connecting SPICE to the proof

The [trace adapter](../phase4/link.py) restarts the ideal flow at each observed state and uses the actual word. It compares the next state and held flash separately. It does not restart SPICE. With the recorded digits treated as exact, the ideal 4 MHz, zero and static-gain records pass locally. The finite amplifier and pole-only amplifier fail the state test. The 16 MHz sine exceeds the input slew hypothesis. The latter “pole” is an **amplifier** pole, distinct from the fixed copy pole in the theorem.

We repeated the test allowing twice the maximum observed node or flash change on step refinement, rounded up to the next $10^{-7}$ unit. The nonzero radius leaves exact reset unresolved even on the ideal 4 MHz trace. Both amplifier failures remain. This empirical radius provides sensitivity information. It cannot enclose the simulator's numerical error. [All six comparisons including the earliest violations](phase-iv-data.md#crossjson)

## Where the spectral comparison ends

![First four branch errors and seven synthetic SNR residuals. DAC3 M misses both gates. Four of seven rising markers intersect the reading band.](../figures/phase4/limits.png)

The upper and lower panels are separate tests. **No evaluated setting matched all reported targets.** [Full methods](phase-iv-spectra.md) · [Tone and level scorecard](../results/phase4/spectra_joint.csv) · [Reading grid](phase-iv-data.md#spectra_boxescsv)

* Three of seven quiet full-scale assumptions completed both tones at all four phases. The closest median SNRs were 86.31 and 87.75 dB at 4 and 16 MHz. Closest 4 MHz THD was −96.09 dB. These minima need not come from a single setting.
* In the primary stochastic run (−4 dB), 16 seeds per phase gave 81.25 and 81.77 dB SNR with the wide FIR and −103.92 dB THD. Compare the paper's 76, 76 and −78 dB at its full scale. Input mapping, source distortion, physical noise spectra and decimation remain unresolved.
* All four primary synthetic sampled comparisons missed. For the primary wide-filter mapping four of seven rising boxes intersected the median curve. Even a common vertical shift cannot reconcile all seven on the tested grid. With the same sign bracket and available medians, completing missing peak sites could not reduce the sampled span below 82.6 dB wide or 83.1 dB early. The reading range ends at 81.67 dB. [Independent check and 4,096 resamples](phase-iv-review-spectra.md)
* **The extended study completed all seven drive settings.** Among 896 synthetic tone trials, 272 stopped during startup. The 43,392 level trials included 2,610 stops. In the [expanded comparisons](phase-iv-scales.md), 12 sampled settings missed and 16 were incomplete. Even allowing arbitrary values for stopped trials, at most **five of seven** rising markers can agree with completed observations held fixed. [Independent rank bounds](phase-iv-review-grid.md) give minimum hypothetical completed spans of 83.4 and 83.9 dB.
* All **56 distinct unrestricted comparisons** remain incomplete, including 28 deterministic and 28 synthetic. Some peak-search records stopped. Deterministic tone detection lacks a stochastic null distribution. The synthetic detector used 999 independent null searches. The high-level falling markers remain separate diagnostics.
* [Paired clock shifts](phase-iv-timing.md) produced both gains and losses in measured SNDR when repeating patterns changed. A separate switched charge fixture passed all nine folding comparisons within 0.000538 dB. [Independent waveform checks](phase-iv-review-edges.md)

## What to try with the designers

The most informative next input would be **a short description of the C₂ detector**. Which differential quantity was sensed, could a crossing between decisions trigger it, and what set the release time? Replace just those choices, keep the same 64 starts and two levels, and predict the first trip, first release and five failing paired cases before inspecting any new traces. A short synchronized capture of the detector output and capacitor voltage could distinguish incompatible explanations even without the full netlist.

For the DAC, repeat the four matched waveforms with the summing node clamped and then with its actual impedance. This would separate shared-load interaction from internal switching. For spectral work, a calibrated second level and decimator coefficients would remove two of the largest freedoms.

## Reproducibility and review

The [plan](phase-iv.md), [specification](phase-iv-experiments.md), [execution choices](phase-iv-protocol.md) and prior results stay frozen. Six GPT-6.3 Astra workers at Max effort used separate work areas for protection, controlled currents, active RC, devices, proof and metrology. Six fresh Astra Max reviewers covered switching, circuit equations, device integrals, bounds, edge timing and spectra. The coordinator supplied the held-out words, integrated the comparisons, built the interval and timing extensions, reran experiments and prepared this release. Reviews shared public inputs and sometimes the same simulator traces. They are computational cross-checks within one project.

The new [Arb addendum to the Phase III review](../reviews/2026-12-14-230ec13-formal.md) independently checks earlier interval enclosures. Its 570 checks concern the earlier kernels. We did not count them as a review of these new programs.

The circuit authors submitted their initial forced baselines before receiving the same [64 words](../phase4/words.csv). We used eight complementary pairs, shuffled and oriented with Python seed 1280673. In each eight-word block, odd index-bit parity chooses the complement. Each code appears four times. [The original current reader](phase-iv-gm.md) initially rejected coincident timestamps. The corrected reader requires agreement at repeated times and preserves the offending rows for replay. The first active-RC warm row gives imposed initial conditions. Treating it as a pin measurement would give a wrong residual. The [switch review](phase-iv-review-shield.md) also caught restoration trips included in a stress count. These are corrections to our implementation.

A later sensitivity extension used another fresh Astra Max worker for the six additional drive levels and an independent Astra Max reviewer to recompute the expanded scores.

The [manifest](../results/phase4/manifest.json) pins source files, the compact release and the 60 detailed numerical records produced by the local build. The [data guide](phase-iv-data.md) gives the commands. [Reproduction instructions](reproduction.md#phase-iv) distinguish archive checks, solver runs and the external MOS kit. The independent numerical reviews include deliberate faults. The interval calculations trust their mathematical transcription, arithmetic, code and compiler. The existing [Lean proof](../formal/physical.md) covers the ideal mechanism. It does not verify the Phase IV software.

**Scope left open.** No original process, layout extraction, transistor implementation of the entire converter, calibrated power, production yield or physical stability guarantee. No prediction combines C₂ closure, moving edges and the rejected DAC or amplifier substitutes. The finite experiments and conditional proofs above are evidence about the public reconstruction.
