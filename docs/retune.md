# Retuning the half-clock loop

**The loop can work without a direct path.** After a 4,096-clock ramp, the retuned control without that path completed all 64 trials. E1 delivered **9.5 dB more SNDR** on the same phases. Retuning both designs for in-band noise increased the gap to **16.1 dB**, with an important cost. On abrupt starts the retuned direct design escaped on 28 phases, the retuned control on 20 and E1 on none.

This experiment addresses [review findings 1 and 6](../reviews/2026-12-13-a04a3a0.md). The [original protocol](protocol.md) changed one coefficient to isolate the effect of removing E1's correction. That test measures sensitivity to a particular edit. The new control asks what the remaining coefficients can do when chosen for the actual delay.

![In-band and out-of-band NTF magnitude, completed SNDR ranges and abrupt starts by phase](../figures/retune.png)

## Equal peak gain

Both searches use the [same sampled model](derivation.md), 640 MHz clock, half-clock NRZ delay, unit quantizer gain $K$, DC zero and notch at $20\sqrt{3/5}$ MHz. Both vary `engine.Plant` gains $p,q,r$. The direct design can also vary the coefficient $d$ of the previous word. The control fixes $d=0$. Neither uses the extra current path ($j=0$). Free gains lie in $[0,8]$ in these normalized coordinates. Each candidate must have largest augmented pole magnitude $\rho\le0.98$ and NTF amplitude at most 4 (12.0412 dB) from DC through Nyquist.

Minimize the mean squared magnitude of the noise transfer function over the signal band $B=20$ MHz. The table reports

$$
10\log_{10}\!\left(\frac{1}{B}\int_0^B
\left|\mathrm{NTF}\left(e^{2\pi i f/f_s}\right)\right|^2\,df\right).
$$

This metric measures the transfer of additive white error. The search uses no quantized records or escape counts. E1 and its [compensated DAC pair](methods.md) retain their original coefficients for comparison.

| Design | Band mean, dB | Peak frequencies, MHz | $\rho$ | Signal gain at 4.013 / 20 MHz, dB |
|---|---:|---:|---:|---:|
| Retuned without direct path | −45.24 | 54.07, 113.69 | 0.955 | +0.069 / +1.794 |
| E1 direct | −54.60 | 320 | 0.449 | +0.049 / +1.071 |
| E1 pair | −54.60 | 320 | 0.449 | +0.050 / +1.097 |
| Retuned direct | −61.31 | 111.21, 230.05 | 0.871 | +0.026 / +0.633 |
| E1 with direct term removed | — | — | 1.509 | — |

All four stable designs reach the same peak within $10^{-6}$ in amplitude. The continuous-tone signal transfer function (STF) is unity at DC. It differs across designs, especially near the band edge. The comparison matches input level, timing, zeros and peak limits. It imposes no common STF shape, state swing, circuit cost or startup tolerance. The unstable fixed removal has no steady-state performance entry.

## Startup and conditional SNDR

The [640 trial records](../results/retune_phases.csv) use 64 phases $2\pi i/64$ for $i=0,\ldots,63$ per design and start. The tone is 4.013 MHz, detuned from the original 4 MHz to avoid a 160-clock input period. Amplitude is −4 dB relative to the outer code, applied immediately or multiplied by $\min(n/4096,1)$ and held at that scale over clock $n$. The sine evolves continuously inside each clock. States and the previous word start at zero. There is no dither or overload protection.

After discarding 4,096 startup clocks, [the analyzer](metrology.md) uses 32,768 raw codes and the 20 MHz band. The [summary](../results/retune_summary.csv) gives arithmetic means and sample standard deviations in dB **only for completions**. An escape means a nonfinite state or a clock-boundary magnitude above 32. An overrange event means flash input magnitude above $16/15$. Both counts include startup. In the table, “over” counts completed trials with at least one event. The CSV also counts individual events and decisions, including those in truncated runs.

| Design | Abrupt escapes / 64 | Abrupt over | Abrupt SNDR, dB | Ramp escapes / 64 | Ramp over | Ramp SNDR, dB |
|---|---:|---:|---:|---:|---:|---:|
| Retuned without direct path | 20 | 9 | 78.5 ± 0.4 | 0 | 0 | 78.5 ± 0.4 |
| E1 direct | 0 | 20 | 88.1 ± 0.4 | 0 | 0 | 88.0 ± 0.5 |
| E1 pair | 0 | 22 | 88.0 ± 0.4 | 0 | 0 | 87.9 ± 0.3 |
| Retuned direct | 28 | 6 | 94.7 ± 0.4 | 0 | 0 | 94.6 ± 0.3 |
| Fixed removal | 64 | 0 | — | 64 | 0 | — |

All escapes occurred in the first 57 clocks. Subtracting the control's SNDR only on phases where **both** runs completed gives the following differences. Compute them before rounding.

| Relative to retuned control without direct path | Abrupt mean ± SD, dB | Matched phases | Ramp mean ± SD, dB | Matched phases |
|---|---:|---:|---:|---:|
| E1 direct | +9.6 ± 0.6 | 44 | +9.5 ± 0.6 | 64 |
| E1 pair | +9.5 ± 0.6 | 44 | +9.4 ± 0.6 | 64 |
| Retuned direct | +16.2 ± 0.5 | 36 | +16.1 ± 0.6 | 64 |

These are descriptive spreads across deterministic phases. The abrupt-start differences describe selected survivors. The ramp allows comparison on every phase here. A longer run, a different tone or a different start could change the results.

## Conditional linear stability

Linearize the decision as $y_n=K v_n+\epsilon_n$. Vary one parameter at a time around $K=1$ and delay $\delta=0.5$ in clocks, with coefficients fixed. For the E1 pair the second edge stays at $T$. Starting at nominal, scan 200 equal steps toward each bound of $[0.05,2]$ for $K$ or $[0,1]$ for $\delta$. Refine the first sampled sign change of $\rho-1$ with Brent's method. These are numerical estimates of the interval about nominal. A scan can miss a narrow crossing.

| Design | $K$ interval at $\delta=0.5$ | Gain relative to unity, dB | $\delta$ interval at $K=1$ |
|---|---:|---:|---:|
| Retuned without direct path | (0.7948, 1.5092) | (−1.99, +3.57) | [0, 0.8092) |
| E1 direct | (0.4464, 1.3333) | (−7.01, +2.50) | (0.3933, 0.6683) |
| E1 pair | (0.4464, 1.3333) | (−7.01, +2.50) | (0.4409, 0.5826) |
| Retuned direct | (0.7831, 1.3708) | (−2.12, +2.74) | (0.3914, 0.6463) |

Zero delay for the retuned control is the end of the modeled domain, with $\rho<1$. All other endpoints denote unit-circle crossings. The control has a smaller nominal radial margin $1-\rho$ than E1 but a wider delay interval. These measures answer different questions.

For the analytic E1 target, $\mathrm{NTF}_1(-1)=4$ gives $H(-1)=1/4-1=-3/4$. Thus $1+K H(-1)=0$ at **$K=4/3$**, matching the upper crossing at $z=-1$. Equal peak amplitude alone cannot justify that formula for the retunes, whose maxima are away from Nyquist. E1 also loses linear stability when $K$ drops below about 0.4464. This supports a conditional-stability mechanism in the reconstruction. It does not identify an effective gain during clipping, a hardware overload threshold or a protection policy.

Moving the E1 edge earlier lengthens the first DAC pulse segment. At delays 0.500 and 0.375 the positive first return samples are 2.345 and 2.764, respectively, from `h.d - maps(h, delay, 0.)[2, 4]`. The real pole crosses −1 near 0.3933. The [zero-phase delay sweep](../results/delay.csv) includes completed trials between 0.275 and 0.375 despite $\rho>1$ at unity gain. Conversely, both retunes have $\rho<1$ at nominal and still escape on some starts. A finite nonlinear run and a small-signal pole test establish different properties.

The [exact rational check](../formal/gain.md) for the **rounded four-state matrix** brackets the lower endpoint and puts the upper one about $4.06 \times 10^{-13}$ above $4/3$. That distinction matters when testing an endpoint exactly.

## Repeating the search

The [linear results](../results/retune_linear.csv) contain all coefficients and margins. In [the implementation](../extensions/retune.py), write $\mathrm{NTF}=N/D$ with $N=z(z-1)(z^2-2z\cos w+1)$. The extra factor $z$ retains the word memory. Multiplying the first four return samples by $N$ yields the coefficients of $D-N$ by convolution. The return is linear in the free gains at fixed delay and $w$, so unit coefficients supply a polynomial basis. The retunes need not cancel the memory pole as E1 does.

* The objective uses 96-point Gauss–Legendre quadrature. The tests repeat it with 192 points.
* For each topology PCG64 seed 2006 scales the corresponding E1 gains independently by uniform factors in $[0.05,1.1]$. Take the first 12 feasible starts. SLSQP enforces the peak initially at 161 frequencies. Add violating extrema and repeat up to 20 solves per start. The search targets $4-10^{-7}$ to allow for numerical error.
* For $x=\cos(2\pi f/f_s)$, $A=|N|^2$ and $B_d=|D|^2$ are polynomials in $x$. Check both endpoints and all real roots in $(-1,1)$ of $A'B_d-A B_d'$, evaluating the complex ratio at each frequency. This catches peaks between grid points. When two peaks are active, refine the gains and Lagrange multipliers by solving the first-order stationarity equations. Check feasibility again.
* Select the lowest objective among successful feasible results. In this run 6 of 12 direct and 3 of 12 control starts returned accepted fits. This is a local search with no global optimality claim. The continuous peak check uses floating-point roots. The [tests](../tests/test_retune.py) compare with a dense grid, the state-space solve and an intentionally missed off-grid violation.

After building `.build/kernel.so`, run from the repository root.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLBACKEND=Agg python -m extensions.retune
python -m unittest discover -s tests -p 'test_retune.py'
```

Append `--optimize` to the first command to repeat both searches and compare the objective within $10^{-5}$ dB. Solver paths and accepted-start counts may vary across platforms. Both commands that generate records use the frozen gains rounded to ten decimal places to keep solver variation out of the phase comparison.
