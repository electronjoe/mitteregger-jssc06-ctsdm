# Forced currents and the voltage across C₂

[Local data and rerun commands](phase-iv-data.md) · [Phase IV results](phase-iv-results.md)

## Design fixed before the new comparison

On 14 December 2026 we took the [public pilot](../spice/README.md) as the starting point. Its 144 comparisons and seven deliberate faults must pass first. We share E1 and ngspice with the independent active-RC team. This branch uses ideal signed transconductors, bare capacitors, unlimited voltage and forced words. A large state or a flash excursion is possible in an open-loop record. The sampled guard of 32 applies to the autonomous protection study. No quantizer chooses these words.

One volt represents one normalized unit, $T=1562.5$ ps, $g=1$ mS and $C=gT=1.5625$ pF. Define $a$ as the early drive and $b$ as the delayed drive. With $u$ the analog input, currents into the three grounded capacitors in units of 1 mA are

$$
u-a,\qquad p x_1-w^2 x_3-m(T/\tau)x_2,\qquad
x_2+q x_1-(O+G_2)a+G_3 b.
$$

Use the [public decimal generator](../formal/ctsdm_bound.py). The direct reference has $G_2=G_3=0$, $q=Q$ and summer output $x_3-Da$. The paired output is its own $x_3$, with $G_3=Dw/\sin(w/2)$, $G_2=G_3\cos(w/2)$ and $q=Q+Dw^2$. Both share $x_1$. Before integration a matched start for previous word $h$ adds $-Dh$ to paired $x_3$ and $(G_2-G_3)h-Dw^2x_1$ to paired $x_2$. A second start with $h=1/15$ leaves all states zero to show what goes wrong without that correction. State voltages are continuous through every switch. The comparison propagates $v=x_2+qx_1$, so the shunt contributes $-m(T/\tau)(v-qx_1)$ to $v'$. In the circuit the switch connects only the second capacitor to ground.

* Test all 256 matched ordered transitions from rest in the reference path, one period each. Also use alternating 15 and 0 for 64 clocks, a rising analog unit step with identical forced words, a nonzero matched state and a 64-word zero-input holdout supplied after freezing. Start from idle except where explicitly initialized. Voltages are pair minus direct. A point sample at decision 1 follows clock 0. DAC1 and DAC2 move at $n+1/2$, DAC3 at $n+1$. Use centered 1 fs ramps and 0.2 ps maximum step, trapezoidal integration. Extend the final word as needed.
* Vary one of ramp width (0.1 fs, 1 fs, 1 ps, 20 ps), maximum step (0.1, 0.2, 0.4 ps), integrator (trap, Gear 2) and point aperture offset (−2, 0, +2 ps) at a time. Require every state, flash voltage and signed difference to agree with the corresponding finite-edge solution to strictly less than $10^{-5}$ normalized. At short ramps compare cancellation and the first unit step difference $D(1-\cos w)$ to the same tolerance. Reverse DAC3, omit ordinary paired DAC2, then use equal $2D$ gains with $q=Q$. Each faulty case must fail nominal cancellation on at least one sample by more than $10^{-5}$ while still fitting its own model.
* Force populations 15, 0, 13, 1, 5, 12, 2, 14, 7, 8. Close on intervals $[0.5,2)$, $[3,4)$, $[4.5,6)$, $[7,9)$ in clocks. Compare open and $\tau/T=1/16,1/2$ with another run at half maximum step. Check every half-clock including coincident edges. Use a 1 fs centered switch-control ramp with midpoint threshold. Change the shunt to remove the combined voltage in one faulty run. Require a resolvable failure of the correct model.
* Compare driven pulses 15, 0, 15, 15 under 1 fs and 20 ps ramps. At 20 ps test DAC3 shifts of −2 and +2 ps and a separate 40 ps first-order DAC3 settling time. Repeat at half step. On each moving edge integrate signed branch current over ±$T/4$, then subtract the pre-window level for incremental charge, first moment about the nominal edge and excess over the final level in the next half-clock window. These are assumed linear examples. No transistor or cell promotion is involved.
* Keep pilot tests, dry-run costs, exceptions, amendments and holdout results separate. Simulate small batches first on one CPU with about 1 GiB available. Numerical convergence is empirical. Rerun from the repository root with the pinned Python environment and ngspice 44.2.

## Numerical amendment before code freeze

With only the two ramp endpoints encoded, the first 64-clock alternating run passed but reached $5.9662\times10^{-6}$ absolute disagreement. Inserting collinear PWL knots changes the breakpoints visited by ngspice while preserving the linear edge. For 1, 2, 4, 8, 10 and 20 subintervals per ramp the maxima were 5.9662, 1.8775, 1.0050, 0.4432, 0.3451 and 0.1638 in units of $10^{-6}$. Use ten as the nominal setting for all comparisons. Retain the alternating sequence at each setting. The first 64-clock simulation took about 1.6 s and 89,064 KiB peak process RSS. The full baseline plan now includes 256 single transitions, six alternating records, small controls and convergence variants before the unseen record. The gate remains unchanged.

## Results

**The point sample cuts DAC3's transition in two.** With centered 20 ps ramps, every tested full window around an edge has the correct incremental charge. The centroid differs from its step value by only −0.0427 ps. Yet one ideal-clock update from the measured state misses the paired third voltage by −0.00918 on the first full-scale reversal. The proposed state budget is 0.004. A useful characterization would measure signed charge **on each side** of the aperture.

[Deck generator and matrix solution](../phase4/gm.py) · [Independent closed-form checks](../phase4/gm_check.py) · [Baseline](phase-iv-data.md#gmjson) · [Samples](phase-iv-data.md#gm_samplescsv) · [Unseen record](phase-iv-data.md#gm_holdoutcsv) · [Charge windows](phase-iv-data.md#gm_pulsescsv)

### Feedback and the signal path

The 296 transients gave 932 sampling instants and 6,524 comparisons against the finite-edge matrix solution. These cover shared $x_1$, both $x_2$ and $x_3$ voltages, the direct summer and the signed difference. Both paths have separate C₂ and C₃. We interpolated the saved binary voltages at the requested instants. The linear reference changes coordinates, splits at every ramp boundary, switch event and observation, and uses matrix exponentials with affine inputs. The pole test includes a sixth, hidden continuous state. C₂ switch control in SPICE has a finite ramp. The reference changes its conductance at the midpoint.

| Zero input, 1 fs ramps | Samples | Peak absolute SPICE minus matrix | Peak absolute pair minus direct |
|---|---:|---:|---:|
| Matched ordered transitions | 256 | $4.66\times10^{-9}$ | $3.08\times10^{-7}$ |
| Alternating rails, ten ramp subintervals | 64 | $3.46\times10^{-7}$ | $3.11\times10^{-7}$ |
| Matched nonzero start | 3 | $1.48\times10^{-9}$ | $2.67\times10^{-7}$ |
| [Unseen words](../phase4/words.csv) | 64 | $9.93\times10^{-9}$ | $3.09\times10^{-7}$ |

Values are rounded up. The unseen record's largest solver difference was in direct $x_3$ at decision 31. The pair and direct flash voltages each exceeded $16/15$ at 19 decisions. All words were externally imposed, including at those excursions. The [holdout summary](../results/phase4/gm_holdout.json) records the maximum one-step state discrepancy, $6.13\times10^{-7}$ or less. These runs carry no information about word legality.

Force 15 from idle and hold. At decision 1 with zero analog input, signed differences from SPICE were $1.55\times10^{-8}$, $1.54\times10^{-7}$, $1.54\times10^{-4}$ and $0.003080$ for the four ramp widths in increasing order. At 1 fs a unit analog step gives +0.011098860. Subtract the matched zero-input result to remove the finite-edge contribution and obtain +0.01109870543. The [step prediction](../formal/physical.md) is +0.01109870579. Changing just integration method, maximum step or aperture kept the finite-reference discrepancies below $3\times10^{-8}$ in the three-clock controls.

| Change | First rejection | Signed pair minus direct |
|---|---:|---:|
| Reverse DAC3 | 2 | −3.83470235 |
| Omit ordinary paired DAC2 | 1 | +1.15952746 |
| Match area alone | 1 | +0.00092656 |
| Start both plants at zero with previous word $+1/15$ | 1 | +0.06372660 |

The matched previous-word control gives $+1.44\times10^{-7}$ at decision 1. Checking only the first sample would miss the reversed copy. At exact timing its first edge has not yet delivered charge.

### A finite switch changes the identity

With $R_\mathrm{on}=62.5$ or $500~\Omega$ the closed conductance gives $\tau/T=1/16$ or $1/2$. The modeled open switch has $R_\mathrm{off}=10^{15}~\Omega$. At integer samples in the ten-clock schedule, the peak absolute pair-minus-direct differences are 0.04913449 and 0.04373470 respectively. Both occur at decision 5. With shunts disconnected the corresponding maximum is $3.08\times10^{-7}$ or less. Closing a shunt changes the difference dynamics by $-(T/\tau)(x_{2,\rm pair}-x_{2,\rm direct})$ in the second state. The matched preload does not cancel this term.

All 20 half-clock samples in each of the three cases and their half-step repeats matched their own reference within $1.54\times10^{-8}$. The largest change on halving the step was under $6\times10^{-10}$. Columns `closed_before` and `closed_after` describe the two sides of each midpoint. The sampled capacitor voltages are continuous. At half-integers the summer senses a ramp midpoint. Only the integer samples represent decision instants. The wrong shunt across $x_2+qx_1$ instead of C₂ changed paired $x_2$ at decision 1 from −0.01383934 to +0.73404999 for $T/\tau=16$. This is a check of forced switch schedules. No detector, trip or rescue is inferred.

### Charge and aperture

Zero-volt ammeters sense the signed currents entering C₁, paired C₃ from DAC2 including its ordinary component, and paired C₃ from DAC3. For a nominal edge at $t=0$, put $a=T/4$. Integrate on $[-a,a]$ and subtract the measured value at $-a$ for incremental charge. The centroid is the first moment of the incremental current divided by that charge. The tail is the integral relative to the final settled level on $[a,3a]$. Currents are linear between adaptive solver points for this integration. Every evaluated transition has nonzero signed charge.

| DAC3, $+1\to-1$, 20 ps ramp | Total (fC) | Incremental (fC) | Change / signed half-clock | Centroid shift (ps) | Tail (fC) |
|---|---:|---:|---:|---:|---:|
| Centered | 0 | −1503.721 | 0 | −0.04267 | 0 |
| 2 ps early | −7.699 | −1511.420 | +0.256% | −1.04245 | 0 |
| 2 ps late | +7.699 | −1496.022 | −0.256% | +0.95711 | 0 |
| Centered, 40 ps RC pole | +153.972 | −1349.749 | −5.1197% | +17.67227 | +0.00893 |

The comparison uses an ideal step with incremental charge $\Delta I\,a$ and centroid $a/2=195.3125$ ps. The denominator for charge errors is $2a\Delta I$. For a ramp of width $d$ centered at $s$ the incremental charge is $\Delta I(a-s)$ and the first moment is $\Delta I[(a^2-s^2)/2-d^2/24]$. For the RC example, the check integrates $\tau i'+i=i_\text{command}$ against $1$ and $t$, retaining exponential tails from prior commands. Across 90 windows, differences from the analytic integrals stayed below $1.56\times10^{-7}$ fC and $4.77\times10^{-6}$ ps. Halving the step changed charge fractions by less than $5\times10^{-11}$ and centroids by less than $3.36\times10^{-6}$ ps. The 1% and 2 ps criteria are diagnostic here. We used an assumed linear pole and no device model.

At fixed aperture let $d_n$ be the observed paired state after a clock minus the ideal update from its measured starting state. Use the actual previous and current forced words. `d1` through `d3` in row $n+1$ hold this vector. Column `b` subtracts the nominal paired $x_3$ from its observation at the indicated offset. These columns are blank in the scheduled-shunt and wrong-circuit controls. The histories for `early_sample` and `late_sample` match `step`. Their first $b$ values are +0.006602 and −0.004141, both outside 0.001. On the 15, 0, 15, 15 sequence with 20 ps ramps the 40 ps pole gives $\max|d_3|=0.09840$. Removing the pole still gives 0.01222. These forced tests challenge individual hypotheses of the [conditional study](phase-iv-experiments.md#conditional-guarantees).

### Why matching the full window can miss the aperture

Here use **clock units** for the centered ramp width $d$. Write $\Delta_n=y_n-y_{n-1}$ for a code change, with $\Delta_{-1}=0$. For $s$ from 0 to $d/2$, let $C$ and $S$ integrate $(1/2-s/d)$ times $\cos(ws)$ and $\sin(ws)$ respectively. Thus $C=d\,\mathrm{sinc}^2(wd/4)/8$ and $S=(wd/2-\sin(wd/2))/(dw^2)$, with $\mathrm{sinc}(u)=\sin(u)/u$. At zero input, a matched, unshunted pair has signed sampled error $G_3 C\Delta_n$ at $n+1$. A centered ramp averages the previous [ideal edge response](../docs/circuit.md#3-restoring-the-resonant-return-path) from the two sides of the decision. Only its leading half contributes.

The third voltage response to an early unit impulse is $-p/w^2+(p/w^2-O-G_2)\cos(wt)-(q/w)\sin(wt)$. For the delayed impulse it is $G_3\cos(wt)$. Integrating the two sides of the early ramp around $t=1/2$, the arriving leading half of DAC3 and its preceding trailing half yields

$$
(d_n)_3 =
\left[G_3 C -2S\left((p/w^2-O-G_2)\sin(w/2)+(q/w)\cos(w/2)\right)\right]\Delta_n
-G_3(C\cos w+S\sin w)\Delta_{n-1}.
$$

At 20 ps this is $0.003066226\,\Delta_n-0.003044222\,\Delta_{n-1}$. From idle to +1 to −1 the second update predicts −0.009176674. SPICE gives −0.009176664. The post-run [closed-form check](../phase4/gm_check.py) covers 770 signed samples and 750 third-state discrepancies within $1.11\times10^{-7}$. It runs without a matrix exponential or SPICE. These findings depend on the stated E1 gains and on observation at a point.

### Reproduce and audit

Run from the repository root. The archive checker uses the Python standard library alone once the simulations have run. Use [the pinned Python environment](reproduction.md) and ngspice 44.2 for simulation. The full run rewrites the numerical summaries and sample tables. It leaves the historical rejected rows intact.

~~~sh
python -m phase4.gm --quick
python -m phase4.gm
python -m phase4.gm_check
python -m phase4.gm_check --reader
python -m phase4.gm_check --frozen | sha256sum
mkdir -p .build
python -m phase4.gm --deck shunt16 > .build/shunt16.cir
ngspice -n -b -r .build/shunt16.raw .build/shunt16.cir
~~~

Use `--baseline` or `--holdout` in place of `--quick` to regenerate just those records. A reproducible discrepancy of $10^{-5}$ or more at any comparison point rejects the numerical implementation. A missed polarity or shunt fault would also reject it. The smoke run includes both.

**First failed ingestion.** After both teams froze their implementations, the first unseen simulation completed with 508,972 finite rows. The original Python reader rejected three zero time increments at $40.500000128T$ and $48.499999872T$ before any observation was scored. The [five affected rows](phase-iv-data.md#gm_rejectedcsv) reproduce the failure. The widest group spanned $2.17\times10^{-15}$ V or less. The reader now rejects time reversals, nonfinite values and equal-time groups spanning over $10^{-12}$ in any saved SI quantity. It keeps the last row of other equal-time groups. Taking the first instead produced bit-identical samples. The `--reader` test checks the archived groups on the reference build and requires rejection after a 0.005 V perturbation. Equal-time rows can vary by ngspice build.

The deck, tolerance and solver did not change. The 295 baseline runs before the reader change took 61.9 s and 90,056 KiB peak process RSS. A complete rerun with the updated reader and unseen words took 36.9 s and 117,248 KiB peak process RSS under different machine load. All baseline hashes were unchanged. The first 4,773 bytes of this note contain the frozen design and numerical amendment. The `--frozen` option reconstructs the original source including the rejected reader.

~~~text
9038634639d8d4454099193e8b3779cecba0f092acbf749a0ef0b2d7b587bc0a  design and amendment
dd2e8d882eac0fab60b99d46cfb0e9d993073dc2c7983fdedc02845d22c5f5fd  frozen gm.py
a6d76b37d6a6917c5e1f746d4090510baa4e0bdd0dd0b45f4ae8bdc692e480d0  corrected gm.py
03ffe68690ce8813370048f47ff85416422068a21ea884d63c5c74287632ddd8  gm.json
57e8932a7bc6978de8d5759541ed5706140ec700cfba58e72a8e175ee3efbfe6  gm_samples.csv
7cbb33c790cf251d9b99d5d3c2ac8983513f010cd79787eef8c04463e9a5b5bc  gm_pulses.csv
e4b5588d352bc9569da8b1bc34f4bdd13baf6a16f1bac6d058650d23383f609a  words.csv
4995ceaf42e895add09aa911edce8e9455cd733a3c89193d4a5380f1d604550b  gm_holdout.csv
20b910951e794108d8f31c21d490837f92c5c7ad5104776471eaf0c6cd6d06d9  gm_holdout.json
c54baf8f09c4c00cacda3f2eb72a377bce0819b284c2a64105fd617d4eaf1cc7  gm_rejected.csv
~~~
