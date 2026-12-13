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

## Change one thing

Use a 4 MHz sinusoid at −4 dB relative to unit DAC peak. Keep the proper filter fixed for the removal test. After 4,096 settling clocks, measure 32,768 more through 20 MHz. A state magnitude above 32 ends the run.

| Model | Main edge | Largest pole magnitude, unity gain | Result |
|---|---:|---:|---:|
| Ideal direct | ½ T | 0.449 | 88.00 dB SNDR |
| Direct removed | ½ T | 1.509 | Limit at clock 29 |
| Retuned DAC pair | ½ T | 0.449 | 87.16 dB SNDR |
| Match isolated charge only | ½ T | 0.407 | 87.20 dB SNDR |
| Zero-delay synthesis | 0 | 0.449 | 87.13 dB SNDR |
| Same zero-delay filter, delayed | ½ T | 1.435 | Limit at clock 24 |

The area-only loop can perform well despite failing the exact-return test. Conversely the retuned pair is more sensitive to moving only the first edge because the pulse width changes. Across ten design choices the compensated ideal loop gives **86.60–88.64 dB** and removing the direct term reaches the state limit in **22–29 clocks**. This checks the mechanism under a range of assumptions. It gives no global stability guarantee.

![Delay controls and nonlinear observations](../figures/delay.png)

The two independent starting points gave $D=0.96145$ and $0.94292$. Their first sine-code disagreement occurs at index 11. Once given the same coefficients, a matrix-exponential implementation and a separately written event-aware RK4 solver agree on **36,864 consecutive decisions**. Neither used the measured SNR as a target.

## Where the evidence stops

**No high-confidence errors found in the claims we could check.** We inspected all 19 figures, the three main displays and Table I. The half-grid prime matters on p. 2642. The surrounding algebra and Fig. 4 supply a consistent reading. The current scale of a half-width pulse cannot be recovered from its block label. The power rows leave a 4 mW allocation question. None of these observations establishes a design error.

The published SNR and THD imply **73.876 dB SNDR** and about 12 bits. We recover **122.07 fJ/step** at the modulator boundary. The ideal model lacks thermal noise, device distortion, actual overload behavior and digital coefficients. In particular, its long 16 MHz run repeats every 520 raw clocks after a transient. The measured noise floor is outside the model's predictive scope. [Measurement results](performance.md) · [reproduction commands](reproduction.md)

## Three questions that would change the result

1. What NTF polynomial and normalized return coefficients were used before and after moving the direct term into the final stage, including the local resonator tap?
2. What were the separate ordinary and differential DAC2 weights, DAC3 weight and effective charge per transition, relative to flash spacing and differential input full scale?
3. Could you specify the decimator response, overload trip and release behavior, and the spectral normalization and masks used for Figs. 15–18?
