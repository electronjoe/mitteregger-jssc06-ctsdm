# Recovering the direct term with the resonator connected

**For Gerhard Mitteregger and colleagues** · [JSSC 41(12), 2641–2649, 2006](https://doi.org/10.1109/JSSC.2006.884332)

We recovered the sampled return in two ways. Advancing the resampled loop by half a clock isolates the first half-grid Markov parameter. Independently, a pair of opposite NRZ currents can supply that term at the decision times, even when the third stage feeds the second. The interesting part is what happens on the **second** decision after a single forced code.

[Follow-up proofs](../formal/README.md) now give a three-observation identification test and all-time overload bounds under explicit reset, input and timing assumptions. These extend the model analysis beyond the measurements.

## Try one code, then silence

Ground the input. Inject a unit word followed by zeros as a mathematical probe. Keep the local return in Fig. 1 active. Relative to the target positive return, our representative design gives the following residuals in normalized code units.

| Realization | First decision | Second decision | Max over 256 clocks |
|---|---:|---:|---:|
| Match isolated charge only | −0.000926 | −0.016624 | 0.146033 |
| Retune paired current and two coefficients | 0 | 8.88 × 10⁻¹⁶ | 3.94 × 10⁻¹³ |
| Half of isolated charge | −0.481190 | −0.008312 | 0.481190 |

The first sample alone nearly hides the difference. With the return resistor connected, the intersample ramp changes what the second integrator sees. Holding all other gains fixed and scaling the pair until the **first** sample is exact still leaves a measurable tail in the normalized equations. The [independent convolution test](../review/independent.md) illustrates that falsifier. The [raw residuals](../results/returns.csv) also include steps, alternating rails, reversed polarity and random words.

The [ngspice pilot](../spice/README.md) repeats this one-word experiment with finite switching edges. It reports the comparison in the opposite sign convention, paired voltage minus direct voltage. At sample two a 2 ps delay on the copy produces −0.00244 in normalized units. This is a test of the reconstructed circuit. The [Phase IV tests](phase-iv-results.md) extend this to autonomous switching. A 64-clock ideal active-RC replay matched every word and mode. In a separate cold 4 MHz test a 2 GHz amplifier pole changed the decision at clock 1. The [independent node analysis](phase-iv-review-circuit.md) separates output feedthrough from that decision change.

![Design magnitude and residuals, unit-pulse tail and change in signal transfer](../figures/transfer.png)

## Why cancellation is possible

Let time be in clocks, let the positive proper return be

$$
P(s)=\frac{p+qs+rs^2}{s(s^2+\omega^2)}
$$

and let the ideal direct term be $D$. Delay the main NRZ hold by half a clock. In the isolated final stage, an extra slope $2D$ for half a clock integrates to $D$ times the code change. Retain the ordinary DAC2 term separately. For a local resonator, remove the explicit summer, add the paired slope $J$ on DAC2 and its negative on DAC3, and choose

$$
J=\frac{D\omega}{\sin(\omega/2)},\qquad
q_{\rm new}=q+D\omega^2,\qquad
r_{\rm new}=r-D\omega\tan(\omega/4).
$$

The net **extra** impulse kernel, measured from the main edge, is $J\cos[\omega(t-1/2)]$ for the first half clock and zero thereafter. Its area is exactly $D$. At the next decision it has seen only one held word. This proves the identity for every code history with consistent initial conditions. The three linear constraints are two zero tail coefficients and one area. Their determinant is $\sin(\omega/2)/\omega^2$, so within this restricted three-parameter replacement the solution is unique away from degeneracies. [Symbolic check](../compare.py) · [direct charge proof](circuit.md)

This construction is ours. It identifies a sufficient realization consistent with the timing. It cannot establish the component values used on the die. Changing $q$ also changes the forward signal path in this realization. Equal sampled feedback need not give identical signal transfer, internal swings or nonlinear codes under a sine.

## Testing the design choice

Fix the half-clock delay, the three NTF zeros and peak magnitude limit of 4. At −4 dB and 4.013 MHz, [retuning the other coefficients](retune.md) gives a functioning control without a direct path. The following are **phase ensembles** with the same 64 starts per design. We discard 4,096 ramp clocks and score 32,768 raw codes through 20 MHz. All ramped trials in the table completed. The last column repeats the experiment without the ramp.

| Design | Largest pole at unity gain | Mean in-band NTF power, dB | Ramp SNDR, dB ± SD | Abrupt stops |
|---|---:|---:|---:|---:|
| Retuned without direct path | 0.955 | −45.2 | 78.5 ± 0.4 | 20/64 |
| E1 direct | 0.449 | −54.6 | 88.0 ± 0.5 | 0/64 |
| E1 pair | 0.449 | −54.6 | 87.9 ± 0.3 | 0/64 |
| Retuned with direct path | 0.871 | −61.3 | 94.6 ± 0.3 | 28/64 |

E1 gains 9.5 dB over this redesigned control while improving its tolerance of abrupt starts. Searching both sides for minimum in-band power at the same peak limit increases the ramped difference to 16.1 dB. That search does not constrain abrupt starts. Neither search proves a global optimum. The control without a direct path actually has a wider linearized delay window in this model. [Pole locations and transfer gains](../results/retune_linear.csv) · [Paired differences](../results/retune_summary.csv)

![Noise shaping and startup tradeoffs at equal peak limits](../figures/retune.png)

The original 4 MHz switch-off test asks a narrower question. Holding E1’s other gains fixed moves the largest pole from 0.449 to 1.509. One zero-phase run hits our state guard at clock 29. Adding half-clock delay to a zero-delay synthesis without retuning similarly gives 1.435 and clock 24. Both diagnose the need to account for delay in design.

At 4 MHz, the direct, coupled, area-only and zero-delay models all have median SNDR near 88 dB across 32 phases. [Their order changes](ensemble.md). An area-only design can score well and still fail the exact-return identity above. With the late edge pinned, the retuned pair is more sensitive to moving the first edge because the pulse width changes.

The analytical and sparse-fit starting points gave $D=0.96145$ and $0.94292$. They share the topology, state equations and normalization. Their first sine-code disagreement occurs at index 11. With identical coefficients, a matrix-exponential implementation and separately written RK4 solver agree on **36,864 consecutive decisions**. This checks integration. A common misreading could survive it. [GNU Octave](octave.md) also checked the sparse-fit pulse and sine independently.

## Where the evidence stops

**No high-confidence errors found in the claims we could check.** We inspected all 19 figures, the three main displays and Table I. The half-grid prime matters on p. 2642. The surrounding algebra and Fig. 4 supply a consistent reading. The current scale of a half-width pulse cannot be recovered from its block label. The power rows leave 4 mW unassigned under one boundary or 8 mW if the total excludes I/O. None of these observations establishes a design error.

The published SNR and THD imply **73.876 dB SNDR** and about 12 bits. We recover **122.07 fJ/step** at the modulator boundary. The ideal model lacks thermal noise, device distortion, actual overload behavior and digital coefficients. In particular, its long 16 MHz run repeats every 520 raw clocks after a transient. The measured noise floor is outside the model's predictive scope. [Measurement results](performance.md) · [reproduction commands](reproduction.md)

## Three questions that would change the result

1. What NTF polynomial and normalized return coefficients were used before and after moving the direct term into the final stage, including the local resonator tap?
2. What were the separate ordinary and differential DAC2 weights, DAC3 weight and effective charge per transition, relative to flash spacing and differential input full scale?
3. Could you specify the decimator response, overload trip and release behavior, and the spectral normalization and masks used for Figs. 15–18?
