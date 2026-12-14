# Phase IV experiment specifications

[Plan and publication checklist](phase-iv.md) · [Current pilot](../spice/README.md) · [Prior protocol](protocol.md)

These are proposed experiments. Numerical gates below are engineering choices unless explicitly linked to a published quantity. Fix them before collecting new results. Report sensitivity if a nearby choice changes the conclusion.

## Shared conventions

Use the public [E1 coefficients](../formal/ctsdm_bound.py), normalized DAC peak 1, $T=1/(640\,\mathrm{MHz})=1562.5\,\mathrm{ps}$, word $y=(2j-15)/15$ for $j=0,\ldots,15$ and upper ties in deterministic simulations. Allow both adjacent words at a tie in proofs that claim tie independence. Start with zero integrator states and idle feedback, which is unavailable as a normal code. Log a separate start with the smallest positive code ($1/15$) as prehistory. Only compare like resets.

Decision 0 precedes integration. In the ideal model DAC1 and DAC2 receive decision $n$ at $n+1/2$ and DAC3 at $n+1$. Distinguish sampling aperture, latch deadline, edge midpoint and actual current centroid. Assign each delay once. Charge is the time integral of current. Record signed total and incremental charge, polarity, voltage scale, state mapping and aperture. Use **pair minus direct** for all signed voltage differences. The [return convention](note.md) has opposite sign.

Give each record a stable case ID with stimulus, version, corner, seed, phase, reset and topology. Save switch and decision events, word history, pre- and post-event states, first ambiguous comparison and termination reason. Retain detailed traces locally. Publish compact independently generated examples with commands to regenerate the rest. Keep a flash excursion ($|v|>16/15$), hardware clipping, a protection event, a sampled simulation guard ($\max_j|x_j|>32$) and numerical failure distinct.

## Overload protection

The [paper inventory](../data/claims.csv) records two comparators and two switches across C₂ on p. 2644. Their sensing node, thresholds, timing and resistance remain unknown. Test three hypotheses in sequence.

### 1. Can a threshold distinguish the two cases?

With switches disconnected, replay the [direct summer controls](../formal/phase_controls.md) at 3.68 MHz with nominal timing and RC, idle reset and the 4,096-clock staircase. Hold phase $2\pi i/64$ fixed for each $i=2,7$. At −0.6 dB require the archived boundedness and recurring excursions. At −0.4 dB require first excursions at decisions 3,603 and 3,936, then first guard stops at $N_2=1{,}258{,}781$ and $N_7=1{,}136{,}503$ completed clocks. Use [the original checker](../formal/phase_controls.py) and preserve any floating-point split for investigation.

For a symmetric sampled detector try $s=x_2$, then $x_3$, then flash drive $v_n=x_3-Dy_{n-1}$. For each sensor and closing delay $\delta$ in clocks, enclose

$$
L=\max_i\sup_{n\ge0}|s_{i,-0.6}(n)|,\qquad
U=\min_i\max_{n\ge0,\ n+\delta<N_i}|s_{i,-0.4}(n)|.
$$

Here $n$ ranges over integer decisions. For $L$ use [periodic polygons](../formal/saturation.md) including startup for upper bounds and witnessed samples for lower bounds. For $U$ use interval replay through each deadline. Before the first intervention the protected run follows the same path. A strict trigger $|s|>H$ with $L\le H<U$ therefore spares both quieter runs and closes before both stops.

* A certified upper bound on $L$ below a certified lower bound on $U$ gives a usable interval. Report its width and subtract sensing and threshold uncertainty from the margin at each end.
* A certified upper bound on $U$ at or below a lower bound on $L$ rules out that detector for that delay under this objective. Keep the same tie rule in the witnesses and the claim.
* Overlapping numerical enclosures leave the result open. A timely closure only establishes time to act.

### 2. Does closing the switch prevent a stop?

Derive capacitor current balance under an ideal virtual ground. Assume $V_{C_2}=S_2 x_2$ at nominal RC, with scale $S_2$ to be declared. Discharging the [combined coordinate](../formal/physical.md) $x_2+qx_1$ would erase feedforward as well. In clock units change only

$$
x_2'=p x_1-w^2x_3-m(T/\tau)x_2,\quad
\tau=R_{\rm on}C_2,\quad m\in\{0,1\}.
$$

Keep both other equations. A switch command preserves state continuity and queued DAC words. Reopen from residual charge. Finite resistance retains three states including a fast discharge mode. Compare the ideal held limit with the two equations remaining at $x_2=0$. Replay disabled protection and [both legacy proxies](methods.md#overload-and-return-to-small-signals) that zero the endpoints or hold continuously.

Start open. At each integer boundary check the preceding update for a guard stop, then sample and quantize before switching. Latch one trip and ignore new commands while pending. Apply coincident switch and DAC changes together to the following flow. Reopen at the first decision after the minimum dwell with $|s|\le0.8H$. Leave detection disabled while closed. Challenge sampled detection separately by bracketing continuous crossings within each flow. Mark unresolved grazing contacts.

Use nested loops in sensor order above, then delay $\delta=0,1/2,1$, threshold, minimum dwell of 1 or 4 clocks and $\tau/T=1/16,1/2$ in that order. Test the midpoint of a certified interval when available. For the flash also test 0.95, 16/15 and 1.2 in order even if no gap is certified. Keep empirically selected thresholds separate from certified ones.

Run through $2^{21}$ clocks. Record first trip, lead time, retriggers, time closed, intersample peaks, excursions and stops. Count a **finite rescue** only when the matched unprotected run stops, the protected run closes before that stop and completes the horizon. Record the first such rescue for both louder runs. Take each policy that also spares both quieter runs to the recovery test, in grid order. Distinguish a quiet run with no trigger in the finite horizon from one certified never to trigger.

### 3. Is the restored signal useful?

For survivors restore peak 0.5 without restarting phase or state. Separately repeat the [4 MHz burst grid](../study.py) starting at clock 4,832, peaks 1 and 1.2 for 4, 16, 64 and 160 clocks. Over eight successive 32,768-raw-clock blocks after restoration require two consecutive blocks open throughout, without pending trips or excursions, within 0.25 dB of clean tone gain and at most 3 dB below clean SNDR. Compare phase-matched controls at peak 0.5 without bursts or protection using the [20 MHz meter](../meter.py). Use the meter's `signal` powers $S$ at equal drive and require $|10\log_{10}(S_{\rm test}/S_{\rm clean})|\le0.25$ dB. Its `gain` field measures the window. Use `sndr_db` for the second comparison. Both tones must be resolved. Report latency to the first qualifying pair, later relapse, stops and incomplete recoveries separately. A permanently closed switch cannot pass this test.

Freeze the first setting that spares both quieter runs for the full horizon, rescues both louder runs and passes recovery after both louder runs. Score the separate burst grid as a challenge, without selecting on it. If none qualifies, report why each tested candidate failed. Leave untested settings open. Apply a frozen setting across the remaining 62 phases without retuning. These phases test transfer of a new policy, and their unprotected results are already public. Repeat for the retuned pair using its own flash input $v_n=x_3$. Its [boundedness result](../formal/saturation.md) covers phases 0 and π at −0.6 dB. Indices 2 and 7 remain open for the pair.

Compare switched matrix exponentials with a separately integrated circuit under forced words, including edge coincidences. Interval-check the first success and failure per sensor. With identical $x_1$, words and switch schedules, squared error $e_2^2+w^2e_3^2$ has derivative $-2m(T/\tau)e_2^2$. Use nonexpansion to control accumulated rounding until the first ambiguous event.

**Stretch proof.** Retain the original input integral and word sum under nominal DAC1 timing. Split polygons by mode, pending delay, remaining dwell and guard. Retain saturated rays, rederive rounding and intersample bounds, and require startup inclusion and 4,000-clock return containment for indefinite boundedness under sustained forcing. Stop after two refinements or one million live polygons. Ambiguous events, budget exhaustion and nonfinite arithmetic are inconclusive. Check decisions and switch events before reporting a counterexample.

## Differential circuit

### Rebuild the mechanism from physical currents

First require the [archived sweep and all seven faults](../spice/README.md) to pass their checks. Extend the controlled-current deck. In parallel, independently derive a fully differential active-RC netlist from node currents, with three amplifier stages, a return resistor, feedforward, common-mode control and physical summing nodes. Use separate component calculations and stimulus encoders. Freeze both baselines before exchanging traces. Include a mapping from differential voltages to the three E1 states and declare which voltages are observable.

With ideal amplifiers and unlimited swing, test matched preloads, all 256 ordered code transitions, alternating rails and unseen 64-clock records. Require absolute normalized sample errors below $10^{-5}$ against the corresponding finite-edge solution. Vary edge width, step size, integration method and aperture independently. Recover zero-input cancellation toward the step limit. A unit **analog** step must retain the [first-sample difference](../formal/physical.md) $D(1-\cos w)\approx0.01110$ in that limit. Reverse polarity, omit ordinary DAC2 feedback, and match pulse area alone. Investigate any missed fault before proceeding.

### Add one physical effect at a time

* **Amplifiers.** Measure loaded gain, poles, phase margin, output resistance, common-mode recovery, slew and clipping. Sweep assumed 40/60/80 dB gain and 1/2/4 GHz unity crossings. The [reported](../data/parameters.csv) 2 GHz illustration and 300 MHz integrator scale leave stage assignments open. Probe small and large steps, 4/16 MHz tones and the 620 MHz blocker. Record each stage's error relative to its moving ideal trajectory at 781.25 and 1,562.5 ps.
* **DACs.** Drive 15 steering elements per DAC. Track compliance, mismatch, asymmetry, glitches and centroid. With 1 pF per side and 0.1 V differential per state unit, $CV/T=64$ µA. For differential contributions of ±$I$ per cell, E1 gives illustrative currents of $(R+G_2)CV/(15T)$ and $G_3 CV/(15T)$, about 18.09 and 8.21 µA respectively. Here $R$ denotes the ordinary DAC2 slope in the pilot. Provide common-mode bias. Repeat at doubled capacitance and current.
* **Calibration.** Search a seven-bit replica bank by comparing $I\Delta t/C$ with $IR$ for the replica resistance $R$. Check against exhaustive evaluation of all 128 codes over ±40% initial RC error. Include replica mismatch, switch resistance and gradients. Trim 15 comparators simultaneously at zero differential input with discrete settings. Restore ladder errors and measure residuals separately. Add overdrive-dependent resolution, kickback, bubbles and missed deadlines. Compare attainable residuals with the [16 MHz offset witnesses](../formal/offsets.md) (masks 2404 and 5586) and 4 MHz control. A random search that misses a pattern cannot exclude it. Use an explicit trim feasibility calculation if the law is known.
* **Variation.** Start at nominal 1.2 V, then screen supported low and high supplies and process and temperature corners. Use 32 fixed mismatch draws per corner after confirming mismatch is enabled. Score strict residuals below 2% RC and 0.25 LSB offset separately, keeping failed calibrations in the denominator. The reported 1.0–1.4 V range describes functionality. With assumed distributions or trim laws, report sensitivity only.

### Give one device block a physical basis

Use the low-voltage CMOS devices in [IHP's early-access 130 nm SG13G2 kit](https://github.com/IHP-GmbH/IHP-Open-PDK) as an explicit substitute. Pin its revision, [model cards](https://ihp-open-pdk-docs.readthedocs.io/en/latest/contents/device_libraries/mosfets.html), ngspice and compiled OSDI model hashes. Run the [official transistor example](https://ihp-open-pdk-docs.readthedocs.io/en/latest/analog/ngspice.html) first. Build a current mirror with differential switches and finite drivers, instantiated at both weights. Characterize both directions over load, common mode, process, supply and temperature.

Fit the fast model on isolated transitions. For unseen bursts compare each branch's incremental signed charge and time centroid. For each nominal edge, integrate the branch current minus its pre-transition level from a quarter clock before to a quarter clock after that edge. Divide its first moment about the nominal edge by signed charge. Check the next window separately for uncaptured tails. Normalize charge errors to the nominal switched half-clock charge. Define centroid only for a resolved transition with nonzero charge. Report glitches separately, including cancelled pulses. Require errors below 1% in charge and 2 ps in centroid on every eligible test before promotion. If a result is below the numerical floor or a transition cannot be resolved, mark it inconclusive. Vary numerical settings until changes are below 10% of each effect used in a claim and smaller than the margin to the gate.

**Optional layout.** Require applicable KLayout design-rule and layout-versus-schematic checks. Validate Magic parasitic extraction on a known interconnect first. Its [kit guide](https://ihp-open-pdk-docs.readthedocs.io/en/latest/verification/pex/magic.html) is unfinished. Report actual parasitic coverage and replay identical stimuli. Stop at schematic evidence if extraction fails.

### Close the loop briefly

Have the active-RC netlist generate its own words. Compare 256-clock cold starts and 64-clock windows around overload. Warm up hidden states using preceding words and test whether doubling the history changes the result. Locate the first decision split, force the preceding history and isolate analog error. Any unexplained split outside the numerical uncertainty band blocks promotion. Long behavioral runs must flag any state, history, load or timing outside the characterized domain. No substitute-cell result establishes original process accuracy, yield or chip power.

## Conditional guarantees

### Can a circuit error budget preserve the 4 MHz flash guarantee?

Start with the nominal retuned E1 pair on an ideal decision grid with idle reset, no protection, zero initial states and input starting at zero. Let $f_n$ denote the exact one-clock E1 flow for the actual input and observed previous and current words. Freeze the physical state projection $X_n$ before testing. Use

$$
d_n=X_{n+1}-f_n(X_n),\qquad v_n=X_{3,n}+b_n .
$$

Propose $\|d_n\|_\infty\le0.004$, $|b_n|\le0.001$ and independent midpoint shifts up to 0.004. Require every observed word to be legal under those shifted cuts, including the outer rays. For all continuous inputs from zero with peak at most 0.631 and Lipschitz constant 0.0248 per clock, including the zero-phase −4 dB 4 MHz sine, aim to prove $|v_n|+0.004<16/15$ forever.

Before a first violation, word error relative to $X_{3,n}$ is at most $1/15+0.005$. Add $(d_n,0)$ to the [centered recurrence](../formal/ctsdm_bound.py). For each row $CA^i$ bound the disturbance contribution by 0.004 times the sum of the first three absolute entries for lags 0–23, then add 0.004 times the full geometric tail. A planning calculation with 32 time cells and nominal edges suggests the following target.

$$
0.631+4.494635(1/15+0.005)+0.066202+8.509863(0.004)+0.005
<1.058357<16/15.
$$

The terms are input, decision error, slew, state discrepancy and sensing plus threshold clearance. This is a feasibility estimate. Recompute with exact outward bounds, verify contraction and have a separate worker rederive the inequality. Require strict slack. A failed bound is inconclusive.

### Try to break the hypotheses

Restart the reference calculation at each observed state while SPICE runs continuously. Count edge motion and pulse tails in $d_n$ and sampling motion in $b_n$. Include late copies across clock boundaries. Test forced transitions and different prehistories for state error. Test word legality only on autonomous closed-loop records. Log the worst trace, clock, word and corner for each bound. Reject a resolved excess, mismatched reset or illegal code. Inject a synthetic 0.005 state error into an exact fixture and require rejection. Missing state observability or ambiguous numerical comparisons leave the test open.

A finite pass only covers tested records. A circuit-wide theorem needs uniform error bounds including hidden states. A useful extension is an interval invariant for one specified DAC settling pole. DAC1 timing or gain error invalidates the exact integer shortcut for the first state in the [polygon proof](../formal/saturation.md). Keep that coordinate explicitly or use the disturbance method. RMS jitter gives no hard bound. Staircases, abrupt starts and recovery require separate entry enclosures.

### Can three measurements still identify the gains?

Repeat [the forced step test](../formal/equivalence.md) with two histories differing by a known nonzero code step and identical initial states and analog input. Difference the pair-minus-direct analog observations at decisions 1–3 and divide by the step to get $r_1,r_2,r_3$. The digital words alone omit the needed voltages. For $k=\Delta B/w^2$ use

$$
r_3-2\cos(w)r_2+r_1=4\sin^2(w/2)(D-k).
$$

At known E1 $w$ and fixed $D$, independent absolute error up to $\epsilon$ on each normalized difference permits worst-case uncertainty $\cot^2(w/2)\epsilon\approx172.26\epsilon$ in $k$. Recheck the conditioning, bound all three gains jointly and predict held-out samples using injected known gains. Empty intervals challenge the assumed model or budget. If intervals are wide, compare 3, 8 and 32 observations, then add timing calibration and explicit settling terms. Report whether the largest feasible gain error meets the independently frozen circuit tolerance.

## Measurement and noise

**Can a single parameter set explain the reported SNR, THD and rising level sweep?** At 4 MHz E1 direct gives 88.55 dB median SNR and 88.24 dB median SNDR over 32 phases at −4 dB relative to DAC peak with the wide FIR. [Fig. 15 reports 76 dB SNR at full scale](performance.md). The input scaling and filters are unresolved. Only with equal carriers, unchanged quantization and independent added noise would the difference imply added noise power of about $2.37\times10^{-8}$ times carrier power, or 87 µV rms for a 1.6 V peak-to-peak differential sine. This is a scale check. Exclude our fitted −83 dB floor and 76 dB dither from prediction.

### Freeze the comparison

Map differential pin voltage to DAC units using input transconductance and DAC1 peak current. Check small-signal gain, transformer loss, a second level and source distortion where data exist. Without calibration, run −6 through 0 dB in 1 dB steps as separate full-scale scenarios. For a plotted Fig. 17 level $x$ use $L_{\rm DAC}=L_{\rm FS}+x-x_{\rm FS,plot}$ in dB. Assume $x_{\rm FS,plot}=0$ in the primary comparison. Separately test −3.2 dB as a sensitivity case informed by the plotted peak. The prior −4 dB choice was also informed by Fig. 17. Keep every scenario and both filters. The published spectra are known. Only new undisclosed records can provide blind validation.

1. **Level dependence.** At 3.68 MHz test [the nine Fig. 17 levels](../data/anchors.csv) using 32,768 outputs and the same confirmation phases as the tone tests. Sample the reading boxes at the center and both horizontal endpoints, then refine the horizontal grid to 0.1 dB. Bracket the rising SNR zero with 0.5 dB steps. Fixed gain and constant noise predict unit slope. The seven rising markers permit a single straight line of slope 0.927–0.987 under [our reading assumptions](../results/reading_checks.json). A fixed horizontal shift preserves the slope. Test compression and level-dependent noise separately. Compare the seven boxes and the 77.70–81.67 dB span to peak on one scale. Require phase-consistent tone detection against zero-input controls at 1% false alarm using the maximum detection statistic over the frozen search. For a stochastic model compare against at least 999 independent zero-input replicates of the whole search with the same dependence across conditions. Use a conservative rank test counting ties and the observed statistic. Keep these seeds separate from confirmation seeds. For deterministic runs without a defensible null distribution report detectability as unresolved. Flag idle patterns. The upper zero is unobserved.
2. **Noise contributions.** Independently estimate resistor, amplifier, DAC, reference and source spectra. Propagate through their injection paths with folding, cross terms and decimation. Compare quiet, single-source and joint runs with common random draws. Separate deterministic settling and DAC nonlinearity. Test aperture and DAC timing correlation. [The current engine](../engine.py) restricts timing perturbations to the direct path and excludes simultaneous C₂ hold. Extend and test it before combining effects. Require known injected powers within 0.2 dB in linear fixtures after timestep refinement. Use switched transient tests to check folding.

### Score every run

Discard 4,096 raw clocks, preserve FIR margins, and compare 640 MS/s raw with both substitute filters at inferred 40 MS/s. Screen 32 phases with ±13 kHz controls using 32,768 outputs. Confirm phases 0, π/2, π and 3π/2 at nominal 4 and 16 MHz with 32,768 and 2,097,152 outputs respectively. Check repeating codes. Follow [the spectral protocol](metrology.md) with Kaiser β 17, a 20 MHz band, linear power sums and ±6 bins around DC, carrier and distinct folded H2–H5. Vary guards and orders. Flag H5 at Nyquist for 4 MHz and harmonic collisions at 16 MHz. Verify Parseval and independent sine fits. At 16 MHz distinguish 19.07 Hz bin spacing from 45.23 Hz equivalent noise bandwidth.

Compare full-length medians with 76 dB SNR at both tones and −78 dB THD at 4 MHz, using ±0.5 dB only as a rounding screen. Treat 74 dB SNDR and 12 bits as dependent checks. Require simultaneous agreement on the same scale and filter, including a median inside each rising reading box and a zero-to-peak span in range. Report the last two markers separately. Any stop or unresolved tone on a required record prevents a pass. This tests aggregate metrics. Publish line spectra, sidebands and aliases as diagnostics with no claim of matching spectral shape. For stochastic predictions, use 16 independent noise seeds per confirmation phase and level. Compute medians over phases within seed, then across seeds. Report all misses, phase percentiles, unresolved tones and 95% intervals resampling whole seeds separately from reading and model uncertainty. If any required record is unavailable, label the joint test incomplete.
