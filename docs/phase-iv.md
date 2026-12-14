# Phase IV · From a proved model to a circuit test

[Paper and headline results](../README.md) · [Experiment specifications](phase-iv-experiments.md) · [Execution brief](../prompts/phase-iv.md) · [Run the SPICE pilot](../spice/README.md)

**Can one overload detector leave a bounded loop alone, intervene before a late stop and restore a clean signal?** Gerhard's team put two switches across the second integrating capacitor. We know where they act. We do not know what drove the switches or when they reopened. Our two pairs of matched runs give us a way to test competing answers.

### Evidence as of this plan

| Status | Achievement | What remains open |
|---|---|---|
| Established in Phases I–III | [Three gain corrections](../formal/physical.md) recover the sampled feedback for exact timing, matched preload and zero input. The analog input path can still differ. | How much error survives real switching and loading? |
| Established in Phase III | The [direct summer at two phases](../formal/phase_controls.md) stays bounded through infinitely many flash excursions at −0.6 dB. At −0.4 dB it crosses our numerical guard after 1,258,781 and 1,136,503 clocks. | Can a realizable detector separate them? A guard crossing says nothing by itself about a physical rail. |
| Completed pilot | [12 ngspice runs, 144 signed comparisons](../spice/results.csv) passed against two numerical references. [See the effects of a slower edge](../spice/sample-two.png). The [fault tests](../spice/challenge_probe.py) caught seven deliberate changes. Review corrected **our** finite-edge reference. | This tests a forced impulse in an ideal current and capacitor network. The loop is open. |
| Proposed | The four studies below, including the new conditional proof, protection experiment, active-RC circuit, transistor cell and measurement comparisons. | No results from these studies are claimed here. |

All findings above concern the reconstruction. We have identified no high-confidence engineering error in [Mitteregger et al.](https://doi.org/10.1109/JSSC.2006.884332). The proposed work can narrow the assumptions needed to explain a mechanism even if the original schematics, process models and measurements remain unavailable.

## Order of work

| Priority | Question and deliverable | Decision that follows |
|---|---|---|
| 1 · [Protection](phase-iv-experiments.md#overload-protection) | Plot threshold intervals for three possible sensors. Compare disabled, idealized and finite switches. Show recovery traces and all 64 phases. | Identify a feasible policy, rule out a class under stated assumptions, or show where uncertainty prevents either conclusion. |
| 2 · [Circuit](phase-iv-experiments.md#differential-circuit) | Rebuild the loop independently as a differential active-RC circuit. Measure the errors from settling, skew, load, trim and a 130 nm substitute steering cell. | Decide which physical effects a fast model can represent within a declared tolerance. |
| 3 · [Assurance](phase-iv-experiments.md#conditional-guarantees) | Prove a conditional error budget for the 4 MHz case. Actively seek traces outside it. Quantify uncertainty in the three-observation gain test. | Separate a theorem about bounded errors from evidence about whether a particular circuit meets its hypotheses. |
| 4 · [Measurement](phase-iv-experiments.md#measurement-and-noise) | Predict SNR at both tones, 4 MHz distortion and the rising level sweep with one frozen parameter set. Publish a noise budget, failed cases and sensitivity to unknown calibration. | Say which observations can coexist under one set of assumptions and which missing data dominate. |

**Minimum useful release.** Reproduce the pilot, resolve or bound the detector test for both direct phases, compare finite-switch and disabled runs, cross-check a short forced history in a second circuit, and attempt the conditional proof with a failing control. Publish informative negatives. An unavailable device kit can block the transistor study while these tests proceed. A failed circuit check blocks extrapolation from that circuit. It leaves the mathematical study available on its own terms.

**Why two time scales?** At 0.1 ps maximum step, one $2^{21}$-clock run alone needs at least 32 billion integration steps. Use SPICE for short waveforms, a fast event model for long runs, and outward-rounded arithmetic for proofs. Time a small batch first. Record wall time, peak memory and proposed run counts before expanding each grid. Keep the two matched phases and negative controls first. Report curtailed sweeps with their actual denominators.

## Who does what

For **every** delegated action use a fresh GPT-6.3 Astra worker at **Max** reasoning effort, including retries and independent reviewers. Select `model="gpt-6.3-astra"`, `reasoning_effort="max"` and `fork_turns="none"`. Confirm availability and record actual settings. Queue roles in waves of at most six. The coordinator owns integration and publication. Each worker uses an isolated directory, records its assumptions, returns runnable tests and names the strongest way its conclusion could fail.

1. **Freeze the comparison.** Start from a recorded main commit. Verify the [prior build](reproduction.md) and pilot. Freeze the [common interface](phase-iv-experiments.md#shared-conventions), parameter origins, tests, tolerances, seed lists and resource limits in a versioned protocol. Mark known results and prior choices. Hold back new stimuli. Record each subsequent change, reason and affected comparisons.
2. **Build in parallel.** Assign six workers to protection and fast simulation, the controlled-current deck, independent active-RC design, device and calibration tests, the conditional proof, and metrology. Give both circuit teams the same external stimulus and observation definitions. Keep their component choices, code and outputs separate until each baseline is hashed. Record shared use of E1 and ngspice. Neither team is blind to the public pilot.
3. **Integrate in dependency order.** Compare signed traces before spectra. Reconcile the first discrepancy while preserving original outputs. Run protection on the fast model and replay key transitions in the circuit. Freeze any reduced device model before scoring unseen bursts. Check the proof hypotheses on separate traces. Only then run long predictions that rely on those models.
4. **Challenge with fresh reviewers.** Assign one each to switch logic and reachability, independent node and charge analysis, theorem replay, and spectra and provenance. Require at least one deliberately broken case per review. Use independent mathematics or code for each central claim. Preserve disagreements. A repeat with one solver measures repeatability. Record shared assumptions and any review that could not run.
5. **Publish the result and its limits** following the checklist below. No worker can publish independently.

Planning used the same Max configuration. Four workers developed the experimental designs. A fifth independently checked the pilot, and a sixth reviewed the integrated plan. That review tightened the policy selection rule so a switch stuck closed cannot qualify, and clarified the recovery and noise measurements. These are planning and pilot roles. Record research execution separately.

## What to ask the designers

The plan can start from public data. Answers to three questions would change the experiments most.

1. Which voltage did the overload comparators watch, could they trip between clocks, and what released the C₂ switches?
2. Which pulse timing, load or post-trim offset correlations could be shared as representative ranges?
3. What mapped the input level to DAC peak, and which decimator and spectral masks were used for the 4 and 16 MHz captures?

## Publication checklist

- [ ] Give a fresh checkout one quick test and one full rebuild, with optional device dependencies isolated. Proposed targets are `make phase4-check` and `make phase4-reproduce`. Until implemented, use the [existing commands](../spice/README.md#replay-from-the-repository-root). Add a fast, pinned public CI check and document longer manual jobs.
- [ ] Add a concise achievement table in `docs/phase-iv-results.md` backed by `results/phase4/claims.csv`. For each claim give the model and domain, evidence type, status, quantitative margin or first failure, denominators, uncertainty, command, artifact, reviewer and remaining obstacle. Distinguish proved, observed, falsified, inconclusive and untested. Preserve every stopped case. Label defects in our code explicitly. Apply the [original error standard](../prompts/reproduce.md#report-only-high-confidence-errors) to any proposed paper correction.
- [ ] Generate original figures from compact public data. Lead with the threshold interval and a time-aligned trace of sensor, switches, capacitor voltage and output quality. Use the same axes for controls. Mark missing tests, uncertainty, guard stops and untested regions. Include captions, units, text alternatives and accessible tables.
- [ ] Pin tool and kit versions, command lines, seeds, source and output hashes, platform, solver settings, run budgets and actual agent roles. Rebuild in a clean export. Compare within frozen tolerances, rerun old checks, inspect links and plots, and record failures, deviations and skipped jobs.
- [ ] Update **Results for Gerhard and the design team** near the top of the [README](../README.md#results-for-gerhard-and-the-design-team) with the strongest result, how much confidence it adds, the largest remaining uncertainty and one next experiment. Update the [technical note](note.md), [circuit guide](circuit.md), [formal guide](../formal/README.md), [measurement discussion](performance.md) and [reproduction guide](reproduction.md) where affected. Preserve earlier protocols and reviews.
- [ ] Keep private source material and derived copies outside every checkout. Follow the [privacy and publication rules](../prompts/reproduce.md#private-input-and-public-outputs) for every agent and every Git object. Stage only named public files. Inspect metadata, plots, logs, paths, staged content and every outgoing commit before any upload.
- [ ] Commit reviewed changes, fetch main again and resolve any intervening changes without overwriting work. Push to [electronjoe/mitteregger-jssc06-ctsdm](https://github.com/electronjoe/mitteregger-jssc06-ctsdm) without force. Verify the remote commit, tree, rendered entry points and CI. Report links to the revision, results, key figure and rerun commands, including unresolved checks.
