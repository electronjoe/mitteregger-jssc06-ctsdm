# Experiments on the closed loop

The [protocol](protocol.md) fixes the first comparison. The [derivation](derivation.md) maps the published gains to one set of normalized states. The notation in the compiled model is $(p,q,r,D,\omega)=(c,b,a,R,\sqrt{w^2})$ in that derivation. Time is measured in clocks. The 640 MHz clock period is 1.5625 ns. The delay is 781.25 ps. With a 20 MHz low-pass band, OSR is 16. A 4-bit flash supplies 16 levels, distinct from the effective number of output bits.

![State equations and two code transitions](../figures/architecture.png)

## Comparison before reconciliation

Two independent teams used the same port conventions and different inference methods. The analytic team chose a spectral factor and inverted a delayed hold. The integration team fitted four approximate points and a notch from Fig. 2, then solved a four-response identification problem with ODE basis trajectories. Each separately read the primed coefficients, timing and signs. Their initial records remain [E1](../results/exact_baseline.json) and [ODE](../results/ode_baseline.json). No measured FFT or amplitude target trained either model.

| Quantity | E1 | ODE fit |
|---|---:|---:|
| Notch, MHz | 15.4919 | 15.5000 |
| p | 0.613144 | 0.583548 |
| q | 1.687558 | 1.640854 |
| r | 2.321291 | 2.273750 |
| D | 0.961454 | 0.942924 |
| First positive pulse sample | 2.344595 | 2.295864 |
| 4 MHz, 0.5 peak, SNDR in 20 MHz | 85.39 dB | 86.36 dB |

The first diverging 4 MHz decision has flash inputs 0.14836 and 0.09152 on opposite sides of 2/15. This is a real model difference. [Split record](../results/splits.json) · [histograms and band metrics](../results/distributions.csv)

After freeze the RK4 code took the E1 coefficients. With 64 substeps per constant-DAC segment the 256-clock forced-code maximum state error is $8.39\times10^{-11}$ or less. With eight substeps in the long sine run it agrees with the compiled exact flow on every code here. The [convergence table](../results/alignment.csv) includes impulse, random drive, zero, DC, sine, near-overload and nonzero initial states. A forced sequence bypasses the quantizer and state guard. A unit impulse followed by zeros is a linear probe outside the physical midrise alphabet. Clock indices start at zero.

The E1 matrix-log and residue approaches use a principal low-frequency branch. The integrated solver separately holds a main and late DAC word, DC and two rotating sine coordinates. Its 8-by-8 exponential maps feed a scalar C loop. The outer levels are ±1 with 2/15 spacing, and the midpoint ties choose the larger code. The prior word and states are zero at startup. The [independent reviewer](../review/postfreeze.py) checked all threshold neighbors and simultaneous timing perturbations with DOP853. For the rational held-input STF versus the response of a continuous tone, see the [transfer equations](derivation.md).

## Delay experiment

The [dataset](../results/delay.csv) has 987 trials. Each design with a full sweep gets 21 main-edge values and 11 levels, and the remaining rows cover controls and longer observations. Zero phase, fresh initial conditions and no protection for every trial. The main edge for decision $n$ is at $(n+\delta)T$. The direct contribution always reads the preceding word. The late DAC always changes at $(n+1)T$. No coefficients follow a swept edge. Changing both edges together is a different experiment, treated at the [isolated node](circuit.md).

| Key | What changes |
|---|---|
| direct | Ideal direct subtraction. Only the main edge moves. |
| removed | Set the direct gain to zero and leave everything else alone. This is an ablation, not an optimized uncompensated design. |
| coupled | Replace the summer by the paired current with the three changes in the [note](note.md). |
| area | Replace the summer with a pair of slope 2D while retaining the original proper coefficients. |
| half | Use slope D at the half-clock edge. This tests an unnormalized half-width pulse. |
| zero | Synthesize the same discrete return for zero latency. This is a conceptual reference. |
| naive | Apply the half-clock latency to that zero-delay synthesis with no compensation. |

The [pole table](../results/linear_gain.csv) varies the flash gain. At K = 1.4 even the direct design has a largest pole magnitude above one. A single linearization is not a nonlinear stability result. The escape guard is on the three internal state magnitudes **at clock boundaries**. It is a reproducible stop rule in the stated coordinates, with no implication for device rails. The over counter means $|v|>16/15$, one half-step beyond the last code. Maximum state, over and elapsed clocks include settling. Metrics only use post-settling data. A blank metric on escape is intentional.

At −4 dB the ideal model completes the short trial from 0.275 through 0.625 T on this grid. For the paired realization with its late edge pinned it completes from 0.400 through 0.550 T. The experiment moves timing and charge together. These are sampled observations, not continuous safe intervals. All 231 short removal trials cross the guard. At 0.5 T and −4 dB the longer 262,144-clock analysis gives 88.11 dB ideal, 87.86 dB coupled and 87.46 dB zero-delay SNDR.

## Overload and return to small signals

Page 2644 describes shorting the second capacitor. It supplies no thresholds, rail model, hold duration or release rule. In [recovery.csv](../results/recovery.csv) a 0.5-peak sine is stepped up at clock 4,832 for 4, 16, 64 or 160 clocks and then restored. Durations and amplitudes are imposed at the input, so the envelope has abrupt edges. The last 32,768 clocks quantify recovery. Threshold zero disables intervention. Otherwise, after a threshold crossing the modeled switch resets state two for one clock. The first proxy zeros it at both ends, with intra-clock evolution. The second, hold = 1, zeros it continuously by changing the generator during that clock. Both maintain the other two states and reevaluate on the next decision.

For a 16-clock burst at peak one, no protection crosses the guard at clock count 4,848. Continuous holding at the 16/15 threshold completes and recovers about 86.8 dB SNDR. The same policy need not rescue a larger burst. Neither proxy identifies chip behavior. The shifted knee in [Fig. 17 comparisons](performance.md) is sensitive to the absolute DAC-to-input scaling as well.

## Protocol additions

* The two frozen design families remain separate. The E1 team also used a wider notch bracket. The integrated [family](../results/family.csv) uses the preregistered ±0.25 MHz, ±0.5 dB grid plus the ODE fit. These are scenario ranges. The plot alone does not give a confidence interval or a unique spectral factor.
* The amplitude grid extends down to −100 dB to find the model's own crossing. Low-level runs with extracted tone amplitude more than 3 dB from the applied level are flagged as unresolved. Only the diagnostic tone-mask power in dB remains. The continuous capacitor hold supplements the initial endpoint reset. Both are retained.
* The 16 MHz line pattern motivated a [post-baseline test](../results/periodicity.csv) of phase and frequency. The nominal run and original coefficients were retained. The reviewer added the full-scale blocker phase check and a closed-system regression at DC. The uncertainty grid for Figs. 2 and 18 was added to examine steep frequency transitions. These additions were exploratory.
* Jitter was evaluated after the unperturbed sweep. An edge-integral implementation initially missed a term in the second state. A comparison against freshly exponentiated maps detected it. The corrected kernel and independent DOP853 check are used throughout. No timing numbers from the rejected implementation enter these results.
