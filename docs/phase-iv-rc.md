# Differential active-RC reconstruction

[Local data and rerun commands](phase-iv-data.md) · [Phase IV results](phase-iv-results.md)

**The ideal circuit reproduced the held-out forced history. The finite amplifier changed a decision after one clock.** The measured held flash voltage at decision 1 of the −4 dB, 4 MHz start was −0.115992 in the finite model. The ideal mathematical state was −0.148622. The ideal-amplifier circuit held −0.148619 at the sampler. The [two readings](../results/phase4/diagnostics.json) differ slightly because the sampled circuit has finite hold timing. The cut at −2/15 lies between them. Replacing the decision circuit with the preceding forced word reproduced the finite stage output to within $7.1\times10^{-9}$ in DAC units. These are finite simulations of assumed components. No device or chip parameters were inferred from that agreement.

[Experiment specification](phase-iv-experiments.md#differential-circuit) · [Protocol](phase-iv-protocol.md) · [Circuit generator](../phase4/rc_core.py) · [Blind trace](phase-iv-data.md#rc_unseencsv) · [Closed-loop comparisons](phase-iv-data.md#rc_closedjson) · [C₂ replay](../results/phase4/rc_switch.json)

## Rebuild

Use the pinned Python environment, NumPy 2.3.5, SciPy 1.17.0 and ngspice 44.2 on the command path. The run used CPython 3.12.16, Linux x86-64, one BLAS thread and the standard SPARSE solver. The final command needs both [the 64 withheld codes](../phase4/words.csv) and the E015 segment of [the protection trace](phase-iv-data.md#shield_tracecsv). The short smoke test writes no outputs. The full command regenerates all active-RC CSV and JSON files.

~~~sh
export OPENBLAS_NUM_THREADS=1
python -m phase4.rc smoke
python -m phase4.rc all
~~~

Separate actions in run order are `forced`, `unseen`, `charge`, `amplifiers`, `closed` and `switch`. Only `switch` depends on the protection trace. To inspect the actual standalone deck for a three-word test, run

~~~sh
python -c 'from phase4.rc_core import Solver, pair_deck; print(pair_deck([1.,-1.,1.],Solver())[0])'
~~~

The 34-decision forced smoke run cost 2.2 s before adding two eight-clock feedback controls. The 377-decision grid took 24.9 s, blind reruns 7.1 s, charge 1.1 s, amplifiers 11.5 s, closed loops 107.1 s and switch variants 22.5 s. Peak process RSS in the closed suite was about 124 MiB. These individual timings vary with host load. The switch development run used the coordinator’s isolated export of the E015 rows. The public command selects those rows by segment and policy. No external model cards are needed.

## From summing-node currents to states

The [published model inventory](../data/claims.csv) locates the architecture on pp. 2642–2646. Component values below realize the [public E1 decimals](../formal/ctsdm_bound.py). The independent construction shares those coefficients, timing, the public pilot and ngspice with the other SPICE study. Each path has its own three amplifiers and six feedback capacitors. Every stage has two inverting summing nodes $z_+,z_-$ and buffered output pins $o_+,o_-$. A pair of series controlled sources enforces $o_+-V_{cm}=o_+-V_{cm}+z_--z_+$ with zero input current. A separate source enforces $o_- = 2V_{cm}-o_+$. This is an ideal nullor with common mode fixed at 0.6 V and unlimited output swing.

Each capacitor is $C=1$ pF. Use $S=0.1$ V differential per normalized state and $T=1562.5$ ps. **The fixed state projection is $x_i=(o_{i+}-o_{i-})/S$**, including for the finite amplifier. It is observable in simulation at the three pairs of output pins. Only the decision word would necessarily be externally visible. With ideal gain this projection equals differential capacitor voltage divided by $S$. Finite gain breaks that equality. The held flash voltage is a separate observation.

In the positive half, with injected current $I_+$ flowing into the summing node, current balance gives

$$
C\frac{d(o_+-z_+)}{dt_{phys}}=\sum_k (z_+-v_k)/R_k-I_+ .
$$

Subtract the negative half. A crossed resistor pair from another stage contributes $+(T/RC)x$ in clocks, a straight pair contributes $-(T/RC)x$. A positive differential current into the summing nodes contributes a **negative** output slope. Use $R_0=T/C=1562.5$ Ω and $I_0=CS/T=64$ µA. The network follows.

| Stage | Resistor inputs per side | Differential current into the summing nodes |
|---|---|---|
| 1 | Crossed analog pins via $R_0$ | $I_0 a$ |
| 2 | Crossed stage 1 via $R_0/p$, straight stage 3 via $R_0/w^2$ | 0 |
| 3 | Crossed stage 1 via $R_0/q$, crossed stage 2 via $R_0$ | $I_0(Ea-Fb)$ |

Each side receives half the stated current with opposite signs. Thus $x_1'=u-a$, $x_2'=p x_1-w^2x_3$ and $x_3'=q x_1+x_2-Ea+Fb$. For direct use $(q,E,F)=(Q,R,0)$ and the buffered summer $x_3-Da$. For the pair use $(Q+Dw^2,R+G_2,G_3)$ and observe $x_3$. Here $G_3=Dw/\sin(w/2)$ and $G_2=G_3\cos(w/2)$. $Q,R$ denote the second and third E1 decimals. For previous word $p_0$, the matched changes to direct $x_2,x_3$ are $(G_2-G_3)p_0-Dw^2x_1$ and $-Dp_0$. This includes the feedforward correction for nonzero initial $x_1$.

The [charge check](phase-iv-data.md#rc_chargecsv) integrates the simulated controls multiplied by the ideal transconductances, signed toward increasing output. In a window ±$T/4$ about each edge, total and pre-level-subtracted charges are $KCS(y_{old}+y_{new})/4$ and $KCS(y_{new}-y_{old})/4$ for $K=-1,-(R+G_2),G_3$. In the +1 to −1 reversal they are zero total and +50.00, +212.02 and −96.24 fC incremental. The signed incremental centroid of a linear ramp of duration $d$ is $T/8-d^2/(6T)$ relative to the edge. For a hold, the centroid is undefined and the field is blank. All 48 windows include both directions, a hold and idle startup at two widths and two steps. These currents are ideal controlled sources with no compliance limit.

## Forced comparisons

[The comparison code](../phase4/rc_forced.py) uses an independent causal step response. With additions $s,c$ to $x_1',x_3'$ from rest, put $h=\sin(wt)/w$ and $k=(1-\cos(wt))/w^2$. Then

$$
x_1=st,\qquad x_2=s[pk+q(h-t)]-cw^2 k,\qquad
x_3=s[p(t-h)/w^2+qk]+ch .
$$

Average this response over each ramp with six-point Gaussian quadrature on its positive-time support only. Superpose all changes on the initial rotation and constant prehistory. Sines use an augmented matrix exponential. The deck independently writes absolute PWL times for the half-clock drive and integer copy. It holds the last word. The signed voltage difference always means pair minus direct.

[All 377 decisions](phase-iv-data.md#rc_forcedcsv) passed the $10^{-5}$ absolute gate on both paths’ three states, flashes and signed difference against the corresponding finite-ramp solution. Faults were separately required to violate the nominal pair prediction.

| Test | Result in normalized units |
|---|---|
| 256 separately initialized ordered transitions | Maximum absolute reference error $1.754\times10^{-8}$ |
| 64 alternating rails from idle | Maximum absolute reference error $8.168\times10^{-8}$ |
| 64 withheld codes from idle | Maximum error $1.439\times10^{-8}$ at 0.5 ps and $3.502\times10^{-9}$ at 0.25 ps |
| Unit analog step with first word +1 | Signed first difference +0.011098861 at 1 fs. Step limit $D(1-\cos w)=0.011098706$ |
| Reverse DAC3, omit ordinary DAC2, match area alone | Peak deviations from tuned prediction 3.83470, 1.15953 and 0.02272 |
| 20 ps ramps | Largest error across the 377 comparisons $3.006\times10^{-7}$ |

For the +1, −1, +1 test the first signed difference fell from +0.003080 at 20 ps to $1.55\times10^{-7}$ at 1 fs and $2.30\times10^{-9}$ at 0.01 fs. The smallest result is close to the numerical floor. Advancing the aperture by 2 ps at 1 fs raised it to +0.002464. Delaying by 2 ps gave about $8\times10^{-10}$. The grid also includes 0.1 fs, 0.25–2 ps maximum steps, Gear 2 and trapezoidal comparisons, $+1/15$ prehistory, and a nonzero three-state preload. Forced rails and arbitrary words may exceed practical swing. The forced comparison intentionally keeps unlimited swing and does not apply a closed-loop guard.

**Numerical failures retained.** Before freezing, a tightly toleranced trapezoidal startup aborted around 21.5 fs. A two-knot 1 fs ramp under Gear 2 gave a $1.50\times10^{-5}$ alternating-rail error at 0.4 ps. The bias accumulated at corner restarts. Collinear knots at fractions 0, .005, .495, .5, .505, .995, 1 reduced it. The frozen default is Gear order at most 2, 0.5 ps maximum, relative tolerance $10^{-7}$, 1 pV, 1 fA and $10^{-19}$ C absolute controls. The two short trapezoidal cross-checks completed. Several exploratory long trapezoidal trials stalled. No long trapezoidal convergence claim is made.

The pre-exchange SHA-256 digests were

~~~
eef31c377430d1ffe2a86dbb3b0b7630ece9d521848a54a9be117f4ee2c77f30  phase4/rc_core.py
ed5e5d623ce928362258a84aadf037041f5582eaefc2258358f3dd3927dc6e7c  phase4/rc_forced.py
5237a78c57ed221d2b4f84b83abfc50165ffc198f0c3978415b1f9421b88633a  phase4/rc.py (original dispatcher)
612453808c909a028fc89719b21c90e400d2529ce78195f22f2ca153e128cdbb  results/phase4/rc_forced.csv
a752e8f3820843e0e44708f21ff4bca83f15867993831245bcc9dd7b1316b939  results/phase4/rc_forced.json
~~~

The dispatcher subsequently gained the other commands. The forced implementation and grid stayed frozen. The withheld CSV digest is in [the blind summary](../results/phase4/rc_unseen.json).

## What finite gain and bandwidth change

The [amplifier macro](../phase4/rc_amp.py) drives a 1 pF dominant-pole state via $g_m(V_{z-}-V_{z+})$. Its shunt resistance sets the requested gain $A$. Set $f_p=f_u/\sqrt{A^2-1}$ and $g_m=2\pi f_p C A$. Buffers drive both pins through 20 Ω each. A common-mode servo senses their mean, with DC gain 9 and a 200 MHz pole. No noise, transistor swing or power model is implied.

The [27 loaded AC tests](phase-iv-data.md#rc_amplifiercsv) cross 40/60/80 dB with 1/2/4 GHz and three loads. Each fixture puts 1 pF per side and the next stage’s parallel resistances to virtual ground. The loaded gain, two poles and output impedance are extracted from complex AC data, checked against the two-pole transfer and a differential current test. At 60 dB and 2 GHz, loaded unity crossings were 1.892, 1.921 and 1.942 GHz. The first pole was 2 MHz and the output poles spanned 7.96–8.19 GHz. Unity-feedback margins across the grid were 65.45°–83.88° for these fixtures. This gives no ADC stability margin.

For separate large-signal tests the model limits the pole charging current to 0.35 mA and buffer command to ±0.8 V differential. A 100 mV differential step produced 0.266–0.350 V/ns secant slew from 1 to 2 ns and loaded peak 0.777–0.800 V. After a 100 µA per pin common-mode pulse ended, recovery to 1% of peak took 312–327 ps. Halving the step to 0.25 ps changed recovery by at most 0.44 ps. [Settling samples](phase-iv-data.md#rc_settlingcsv) compare each stage with the moving ideal state at 781.25 and 1,562.5 ps for inputs .02, 1, −4 dB at 4/16 MHz and peak 1 at 620 MHz with idle feedback, plus a forced DAC step at zero input. The 60 dB, 2 GHz linear macro gave final stage errors −0.00304, −0.01216 and −0.07405 at the three tone frequencies after one clock. Across all 312 rows, halving 1 ps changed endpoint errors by at most $1.34\times10^{-6}$.

## Autonomous tests

[The loop](../phase4/rc_closed.py) stores the analog flash input on 100 fF through a 0.1 Ω tracking gate during the last 4% of a clock. The conductance falls to zero over 1 fs ending 2 fs before the integer midpoint. The stored voltage controls a 16-level upper-tie quantizer. Two buffered 25 Ω, 100 fF holds copy the resulting word on disjoint phases. Interpolation between new and saved words gives 1 fs ramps centered at $n+1/2$ and $n+1$. The first code is computed from the initial held flash voltage. No future decisions are supplied during autonomous operation. An abrupt switch model failed at its first capture, very low copy-hold resistance slowed integration and clock release coincident with the ramp center produced repeated timestamps near decision 158. The stated conductance ramps, hold resistances and distinct release time apply to all final records.

[Normal](phase-iv-data.md#rc_closedcsv) and [refined](phase-iv-data.md#rc_closed_refinecsv) traces use 2 and 1 ps. Rows marked `auto` are scored, `warm` are forced and `terminal` records the final boundary. The sample held until $n+.25$ is `flash`, $j=0,\dots,15$ gives $y=(2j-15)/15$ and `previous` is normalized. $b$ includes the full measured held-minus-integer displacement. Each $d$ restarts an ideal one-clock step-edge flow at the measured state using its actual words and continuous input. Cold tones start at zero phase with peak $10^{-4/20}$. The finite closed-loop macro is linear, with no slew or clipping limiter.

* At zero input, 4 and 16 MHz from idle, and 4 MHz from matched $+1/15$ prehistory, the ideal pair matched all 256 decisions per run. In the cold idle 4 MHz case, maxima were $2.02\times10^{-7}$ for $|d|_\infty$ and $1.25\times10^{-5}$ for $|b|$.
* At 4 MHz static 60 dB gain with ideal buffers first split at 6. Adding a 2 GHz pole moved the split to 1. With 20 Ω outputs the first split remained at 1 and $|d|_\infty$ reached 0.1252, $|b|$ 0.00636. The finite 16 MHz case split at 2. A nominal cutoff bound cannot be transferred to those finite amplifiers.
* Overload windows use a 4 MHz sine of peak .97, scoring clocks 88–151. Initialize the differential feedback capacitor voltages, previous word and dominant-pole voltages from the ideal history 16 or 32 clocks earlier. The first warm row stores this imposed start. With 20 Ω outputs the instantaneous pin voltage differs by up to 0.02270 in normalized units. Exclude these warm rows from scoring. See the [independent node check](phase-iv-review-circuit.md). The servo starts at zero. Force the intervening ideal words. The ideal windows both first exceeded $16/15$ at 117 and agreed on all words. The finite windows split from ideal immediately at 88, first exceeded the flash range at 113 and 111 respectively and differed from each other on 42 of 64 words. Doubling history also changes the approximate starting boundary, so this test cannot isolate hidden-state memory. It fails the proposed transfer check.

No guard crossed and no word changed on step refinement over the 12 records. The [first splits](phase-iv-data.md#rc_closedjson) include separate PWL forced-prefix replays. Worst absolute repeat error at a split was below $4.6\times10^{-6}$ in stage 3. The $10^{-5}$ forced-state gate does not bound held aperture error. Threshold margins and refinement differences are numerical diagnostics without interval certification.

## Independent C₂ switch replay

[The E015 deck](../phase4/rc_switch.py) starts at the recorded direct state and previous word at 29,594 with the original 3.68 MHz quadratures. A conductance across each second-stage capacitor connects through $R_0/16=97.65625$ Ω when closed. Its centered 1 fs transition preserves charge continuity. The forced test takes both switch flags and words from the trace. The autonomous test uses only the initial conditions, stimulus and policy. Its two-phase counter closes at $|x_3|>4.179$ for at least four clocks and reopens when $|x_3|\le0.8H$. The flash separately senses $x_3-Da$.

[All six runs](phase-iv-data.md#rc_switchcsv) matched the 64 words and 128 half-clock modes, including closures at 29,610, 29,616, 29,627 and 29,633. Total closure was 17 clocks. The largest state difference at half and full clocks was $3.034\times10^{-6}$ versus the ideal step-edge trace. The 0.1 Ω held flash differed by up to $3.212\times10^{-5}$. A separate 0.01 Ω hold sensitivity reduced that to $9.08\times10^{-6}$ with unchanged modes and words. Both widths of numerical step, 0.5 and 0.25 ps, are in the [summary](../results/phase4/rc_switch.json). This replay establishes neither the approach to that state nor long recovery.

**Falsifiers.** An ordered transition or unseen signed reference discrepancy of $10^{-5}$ or more, a missed injected fault, a resolution-dependent decision, or a different E015 word or mode invalidates the corresponding numerical check. The loops test the stated macromodels in short windows. The finite-error and history failures preclude using these simulations to claim long-record performance or hardware protection.

## What the imposed tests can establish

The two forced decks share the same equations and simulator. Their difference lies inside the sum of their two separate errors. One of seven quantities duplicates the first state. The 64-word sequence contains 39 distinct adjacent code changes or repeats. The 256 forced single-clock combinations exercise linear response. Timing a commanded charge or matching imposed words and switch gates checks stimulus delivery. Only the observed state response and autonomous decisions test the corresponding predictions.

The saved 64-clock switch comparison starts at an imposed state at clock 29,594. A [new reset experiment](../phase4/cold.py) instead uses zero state and zero previous word. It applies the −0.4 dB sine immediately at its crest. The circuit computes its own words and switch commands. At 0.5 and 0.25 ps maximum solver steps the switch first closed at decision 3 and was closed for nine clocks total. [All 64 words and 128 half-clock gate states matched](../results/phase4/cold_switch.csv). This is a short ideal-amplifier test under a deliberately abrupt stimulus.
