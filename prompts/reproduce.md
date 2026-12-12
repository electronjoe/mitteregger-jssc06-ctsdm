# Reproduce the 2006 Mitteregger CTΣΔ ADC paper

You are the principal investigator. Execute the study end to end in [electronjoe/mitteregger-jssc06-ctsdm](https://github.com/electronjoe/mitteregger-jssc06-ctsdm). Work through source verification, derivation, implementation, experiments, independent review, a fresh rerun and delivery. A plan alone is insufficient. Write for the engineers who designed the chip. The most useful outcome is a result they can interrogate, change and rerun.

**Primary source** — G. Mitteregger et al., “A 20-mW 640-MHz CMOS Continuous-Time ΣΔ ADC With 20-MHz Signal Bandwidth, 80-dB Dynamic Range and 12-bit ENOB,” IEEE Journal of Solid-State Circuits, vol. 41, no. 12, pp. 2641–2649, December 2006. [DOI 10.1109/JSSC.2006.884332](https://doi.org/10.1109/JSSC.2006.884332).

**Central question** — Can we independently recover how this design accommodates half a clock of excess loop delay? Which published results follow from the disclosed architecture, which require calibration, and which remain specific to the measured silicon? Look carefully for errors. Finding none is an excellent outcome.

## Private input and public outputs

The user supplies the journal PDF privately with the launch message, as an attachment or a file accessible through a private session. Use that copy as the primary source. Do not require the user to put it in the public repository or change sharing permissions. Cite the published DOI and printed page, equation and figure numbers in public work.

- Open the supplied paper read-only. Keep the original and all temporary materials outside every checkout, worktree, build and publication directory. If a session mounts the input inside a workspace, leave the original alone, isolate your checkout from it and explicitly exclude it from all staging and packaging. Share only a local read-only path with workers who need it. Include this restriction in every worker brief, including fresh contexts.
- Never upload the PDF, its Drive URL or ID, access credentials, private paths, scans, screenshots, copied figures, bulk text, OCR, full digitized traces or embedded copies to GitHub or another external service. This applies to Git objects and history, LFS, issues, PRs, logs, caches, releases, notebooks, reports and CI artifacts. Use local PDF tools. Keep private source inspection separate from the public build.
- Publish original code, derivations, independently drawn diagrams, simulation data and plots, and concise factual comparison points with source locators and uncertainties. Provide a local opt-in verification command for readers who have the paper. Public tests and figures must rebuild without access to the paper or any private service.

## Run a real multi-agent study

Use **GPT-6.3 Astra, reasoning effort xHigh, for every sub-agent**, including reviewers and retries. Where the API supports explicit selection, use `model="gpt-6.3-astra"`, `reasoning_effort="xhigh"` and fresh contexts (`fork_turns="none"` where required). Pass each worker the relevant instructions, source access and its assignment. Confirm available model IDs first. Report actual configurations and any unavailable capabilities. Never invent an independent review or silently downgrade. If constrained, queue the roles in waves and proceed with all feasible work.

You own integration and the repository. Give each worker a separate directory or worktree and a concrete deliverable. Only you publish commits. Keep the two modeling teams independent until each has recorded its equations, assumptions, tests and baseline outputs. Give them the original sources and a shared external interface, never each other’s coefficients, derived equations, code or traces before the comparison. Preserve differences before reconciling them. Have each agent return file paths, commands run, results, uncertainties and its strongest potential falsifier.

| Agent | Assignment | Required evidence |
|---|---|---|
| 1. Source investigator | Verify the supplied journal version, identify corrections and distinguish companion work. | Claim inventory with exact locators, conditions, units, uncertainties and gaps. |
| 2. Analytical model | Independently derive continuous-time dynamics, pulse response and sampled equivalent. Implement in Python with SciPy and SymPy. | Derivation, event-driven model, symbolic or numerical identities and tests. |
| 3. Independent simulator | Reconstruct from the sources using a different numerical method, ideally MATLAB or GNU Octave with piecewise ODE integration. | Runnable .m files and convergence results. If unavailable, run an independent Python solver and label unexecuted MATLAB code. |
| 4. Measurement specialist | Develop the analyzer before seeing model results. Independently extract quantitative plot data where permitted. | Known-answer fixtures, uncertainty estimates, spectrum and amplitude-sweep comparisons. |
| 5. Circuit and sensitivity specialist | Build a reduced independent block check, design counterfactuals and assess identifiability. | An executable experiment, preferably an ngspice cross-check of an isolated disclosed block, and ranked sensitivities. |
| 6. Skeptical reviewer | First derive alternative explanations independently. After freeze, try to invalidate every proposed discrepancy and repeat a clean run. | Independent commands, findings disposition, tested alternatives and remaining limits. |

Start private source inspection and analyzer fixtures immediately. Have the two modelers inspect primary material separately. Freeze the comparison protocol before revealing benchmark curves. Run the reviewer again after fixes. If a worker cannot finish, recover its scope and record any loss of independence.

## Establish what can be known

1. Inspect the repository, instructions, supplied paper, installed runtimes and compute limits. Preserve existing work. Confirm the title, authors, DOI, volume and printed pages 2641–2649. Locate all 19 figures and Table I. Do not confuse the paper with any prior synthetic ADC exercise.
2. Inspect rendered pages directly. Text extraction can drop equation terms, Greek letters, inequality signs and exponents. Independently transcribe the equations on p. 2642 and verify timing, gains and summing signs against Figs. 1 and 3–5. Explicitly resolve transcription differences before adjudicating discrepancies. Compare with the [ISSCC precursor](https://doi.org/10.1109/ISSCC.2006.1696042) and [related patent](https://patents.google.com/patent/US20070139240A1/en) only as supporting evidence. Check for published corrections.
3. If the private source cannot be read or rendered, report the exact access problem and request a private attachment once. Continue independent infrastructure and analyzer tests. Do not substitute abstract-only models for the requested journal study. State any unresolved gaps and never fabricate missing parameters.
4. Maintain machine-readable claim and parameter tables. For each entry record source and locator, value, units, conditions, uncertainty, and provenance (reported, derived, digitized, assumed or fitted). Give every claim a disposition, including inaccessible and unidentifiable ones. Separate measured, simulated and analytical claims. Do not count a fitted target as independent validation.
5. Predeclare baselines, metrics, tolerances, random seeds, sweeps and held-out comparisons in a dated or versioned protocol. Justify tolerances from rounding, numerical convergence, digitization and measurement conditions. Record subsequent changes and preserve initial results. Where several parameter sets fit, show the range of predictions instead of selecting a convenient one.

## Reconstruct the mechanism

Use these values as starting checks against the supplied journal pages. The third-order active-RC loop uses a 4-bit internal quantizer at 640 MHz and NRZ feedback. The clock period is 1.5625 ns, half a cycle is 781.25 ps, and a 20 MHz low-pass band gives OSR 16. Distinguish the modulator clock, output data rate, usable bandwidth, quantizer bits and effective resolution. Identify the boundary of every power number, including 20 mW modulator and 58 mW total.

- Make an original block diagram and a two-cycle timing diagram. Define state units, input normalization, quantizer thresholds, saturation, update order, DAC levels, pulse edges, sign conventions and initial histories. Trace each equation to evidence. Document unresolved alternatives.
- Derive the sampled state update by splitting at actual feedback transitions. Use a matrix exponential or equivalent exact propagation for piecewise-linear dynamics with known forcing. Treat the continuous sinusoid explicitly or quantify the input approximation. Independently check using event-aware integration with tightened error tolerances.
- Linearize with an explicit quantizer-gain convention. Derive signal and noise transfer functions and verify impulse responses, poles and zeros. Analyze the nonlinear quantizer separately. A stable linearization or a finite bounded run alone cannot prove global nonlinear stability.
- Compare open-loop pulse responses, forced code sequences and early state trajectories before closed-loop statistics. Include zero input, DC, coherent sine, near-overload, overload recovery and varied initial states. Compare spectra and distributions after quantizer decisions diverge. Retain a minimal failing trace for implementation differences.
- Use symbolic algebra, high precision or interval bounds where they can settle a specific claim. A small checkable proof is valuable if it establishes an identity or inequality under explicit assumptions. Do not imply a proof covers undisclosed device physics.

### Two independent tests of the delay compensation

1. **From NTF to loop filter (p. 2642, Figs. 1–2).** Reconstruct the paper’s discrete-time resampling, half-sample shift, direct term and NRZ zero-order-hold conversion. Document the sample period at each step, transform conventions, delay indices and any matrix logarithm branch choices. Compare MATLAB d2d/d2c behavior where available with an independently derived pulse-invariant equivalent. Round-trip the sampled impulse response. Bound the possible coefficients if the NTF plot or rounded equations do not uniquely determine them.
2. **From circuit timing back to the direct term (Figs. 3–5).** Compare the ideal direct feedback contribution with the difference of the DAC2 and delayed DAC3 contributions integrated at the final stage. Account for the ordinary DAC2 feedback separately. Explain how individual NRZ waveforms can produce an effective RZ difference. Derive the sampled identity, including initial conditions and phase, and check it on steps, alternating transitions and seeded arbitrary 4-bit code histories. Distinguish equivalence at decision instants from equality between them. Use a deliberate sign, relative delay or gain perturbation as a negative control. Show the two DAC waveforms, their difference, the integral and sample-time residual in one original figure.

## Validate the results

**Analyzer first.** Use synthetic signals with known power, harmonics, noise, frequency offsets and aliases. Check Parseval, one-sided scaling, DC and Nyquist, coherent and noncoherent sampling, window gain and equivalent noise bandwidth, transient removal, record length, full-scale reference, harmonic folding and integration band. Cross-check FFT metrics against a time-domain fit or a second estimator. Document bin masks and test that harmonics enter SNDR exactly once. Distinguish SNR, THD, SNDR, SFDR, dynamic range and ENOB, including amplitude corrections.

**Paper comparisons.** Inventory every figure, equation and table. Prioritize the delay-compensation mechanism, transfer functions, spectrum, and performance versus input amplitude where available. Use original plots with common axes, residuals, uncertainty and operating conditions. Show a row per target with published value, prediction, difference, tolerance, status, source and rerun command. Include the reported 76 dB SNR, −78 dB THD, 74 dB SNDR, 12 ENOB and 80 dB dynamic range. Reconcile their definitions before comparison. Arithmetic consistency, behavioral predictions and silicon measurements are three different kinds of evidence.

### Match the published experiments

Use the output sample rate for each record where identifiable. Label rates inferred from resolution or plot axes. Distinguish it from the 640 MHz clock. Separate raw modulator spectra from decimated output. If the decimation filter or Kaiser window parameter is missing, bracket plausible choices and label any surrogate.

| Source | Experiment and acceptance check |
|---|---|
| Figs. 15–16 | Recreate the full-scale 4 MHz and 16 MHz tests using 32,768 and 2,097,152 samples, respectively, and Kaiser windowing. Explain per-bin noise versus integrated SNR. Verify the 4 MHz distortion convention and harmonic masks. Keep shortened CI runs distinct from full-length results. |
| Fig. 17 | Sweep the 3.68 MHz tone level. Recover the dynamic-range criterion from the rendered paper. Compare the slope, peak and overload region with uncertainties. |
| Fig. 18 | Sweep 1–37 MHz and compare the signal and alias responses. Identify which part of the response depends on undocumented digital filtering. |
| Fig. 14 and Fig. 16 inset | Derive the sign and magnitude of the stated 19 dB phase-noise conversion using the clock-to-tone ratio and nominal 20 Hz resolution. Distinguish bin spacing, effective noise bandwidth, sideband convention and spectral density. Assess the stated residual difference against reference-clock and noise-floor uncertainty. |
| Table I and conclusion | Independently reconcile the power breakdown, effective bits and reported 122 fJ/conversion-step figure of merit. Show the impact of rounding and the modulator versus whole-chip power boundary. |

**Most important experiment.** Compare the reconstructed compensated loop at half-cycle delay against a matched uncompensated control and a suitable zero-delay reference. State exactly what changes and whether each control is physically meaningful. Sweep the delay on both sides of half a cycle and the input level. Plot in-band performance, state excursions and overload behavior. Report observation length, failure criterion and control sensitivity. Show one clear explanation of why the architecture works, including what would disprove it. If the compensation path is underdetermined, label the experiment illustrative and compare plausible alternatives.

**Modern extension.** Choose the most informative additional test after the baseline. Consider jitter, RC variation, finite amplifier bandwidth, DAC mismatch or coefficient sensitivity. Distinguish sampling jitter from feedback-edge timing and specify edge correlations. A reported 400 fs RMS PLL jitter alone does not determine a phase-noise spectrum. Report convergence across seeds and record lengths. Show which conclusion survives unknown parameters and which missing measurement would reduce uncertainty most. Keep extensions separate from the original claims.

## Report only high-confidence errors

Treat discrepancies as possible errors in our reconstruction first. Keep speculative candidates out of the public report and commit history. A paper error can be reported only when **all** of these conditions hold.

1. The exact claim and its conditions are visible in the primary journal source. The reviewer checked the original page and later corrections.
2. A minimal, deterministic reproducer or derivation contradicts the claim under its own assumptions. Quantify the discrepancy against a defensible combined uncertainty bound.
3. A second agent independently confirms the contradiction using a materially different derivation, implementation or exact check. Two wrappers around one solver do not qualify.
4. The reviewer actively tested the strongest alternative explanations, including sign, timing, normalization, rounding, bandwidth, operating point, missing parameters and model fidelity. No plausible unresolved alternative explains the result.
5. Supply precise location, evidence, rerun command, impact, a narrow proposed correction and a regression test when applicable. Distinguish a typographical issue from a changed engineering conclusion.

A mismatch with measured silicon from an assumed behavioral model is insufficient. Mark unresolved targets as limited by evidence, without implying author error. If nothing qualifies, say “No high-confidence errors found in the claims we could check,” then quantify coverage. If journal access was missing, say so explicitly.

## Deliver a reproducible engineering package

- Update README with a concise verdict, the best original figure, quick start and links. Keep this prompt. Include a concise author-facing technical note that leads with what was recovered and the strongest experiment. End with at most three precise technical questions whose answers would materially change the result.
- Commit original source code, independent models, tests, parameter and claim tables, validated plots, compact machine-readable results, dependency locks or pinned versions, and a run manifest with exact commands, tool versions, seeds and source revision. Include model settings and the work actually performed by each agent.
- Provide one-command checks and a full rebuild, for example `make test` and `make reproduce`. Add a small open-source CI smoke test if supported. Keep expensive experiments separately runnable. Do not require proprietary software or a copyrighted PDF for the public numerical tests.
- Build a small offline interactive plot if it helps explain the delay experiment. Drive it from verified precomputed results, label assumptions and unsimulated regions, and provide a static fallback. Prioritize correct numerical work over polish.
- Before any commit, stage only explicitly named public files. Check staged names and contents, including generated images, metadata, notebook outputs, hidden data and archives. Before pushing, review every outgoing commit for source PDF bytes, private links or identifiers, copied content and local paths. Never send unreviewed content to a remote, even as a temporary blob. If a check fails, keep the affected output local and rebuild a clean public change. Report the scope and outcome of the checks without logging private values.
- From a fresh checkout or export, regenerate the core results and inspect the figures and links. Compare numerical outputs within declared tolerances. State what ran, what failed, what was skipped and why. Verify the remote commit after pushing to the designated repository. Respect branch rules and never force-push. If write access is unavailable, return the complete patch and runnable files.
- Finish with direct links to the commit, technical note, results table and key figure, along with the strongest validated result, the largest uncertainty and the exact commands to reproduce them. Report limitations plainly. Never claim to have reproduced fabricated silicon from a behavioral simulation.
