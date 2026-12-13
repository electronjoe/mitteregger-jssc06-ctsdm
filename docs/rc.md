# How RC trim affects the feedback loop

**A 40% increase in the common RC product costs about 12 dB of SNDR in this model.** At the opposite extreme, a 40% decrease, every trial hits the state limit. Near nominal, the mean changes by at most 0.7 dB on the tested grid within ±2%. Some abrupt starts still overload the quantizer there. For smooth inputs starting at zero we can [bound the flash input](#a-bound-across-the-entire-trim-interval) throughout that interval.

[Simulation and checker](../extensions/rc.py) · [105 operating points](../results/rc.csv) · [Interval bounds](../results/rc_bound.json) · [Tests](../tests/test_rc.py)

The [source inventory](../data/claims.csv) records a ±40% tuning range and less than 2% residual error (p. 2645, §III-A.2). We test both residual endpoints as limiting cases. This follow-up to [review finding 8](../reviews/2026-12-13-a04a3a0.md#8-rc-variation-which-the-paper-calls-dominant-was-not-swept) examines the sensitivity that motivates trim. Ranking RC against other causes of pole variation would require their joint distribution. Replica accuracy, tracking on the die and yield remain unknown.

![Pole radius and ramped SNDR over RC, with abrupt and ramped overload and state-limit counts at selected points](../figures/rc.png)

## What changes with RC?

Let $c=RC/(RC)_0$ and $k=1/c$. Hold the clock at 640 MHz. An RC shift of −40% gives $k=5/3$, or about 1.67. A shift of +40% gives $k=5/7$, or about 0.714. The ±2% RC interval maps to $50/51\le k\le 50/49$. The sweep includes separate points at $k=0.98$ and $1.02$ to expose this distinction. Here $k$ multiplies integrator rates. The linearized quantizer gain stays at one.

Use the [nominal E1 gains](methods.md) for the ideal summer and set the [DAC pair](circuit.md) **once** at nominal RC. Let $a$ and $b$ be the words delayed by half and one clock. In the original state coordinates $X$ we assume

$$
\begin{aligned}
X_1'&=k(u-a),\\
X_2'&=k(pX_1-\omega^2X_3),\\
X_3'&=k(X_2+qX_1-r a)-J_k(a-b).
\end{aligned}
$$

The input and DAC1 scale together, as do the ordinary DAC2 slope and the third integrator. Returning to the simulator's coordinates $x=(X_1/k,kX_2,X_3)$ gives $(p_k,q_k,r_k,\omega_k)=(k^3p,k^2q,kr,k\omega)$. The compensation choices are

| CSV key | Ideal subtraction at the flash | Extra current slope $J_k$ |
|---|---|---|
| `direct` | Fixed $D$ times previous code | 0 |
| `coupled` | None | $kJ$ |
| `held` | None | $J$ |

In voltage units the extra slope is proportional to $I_{\rm diff}T/C_3$. At fixed current it tracks $1/C_3$. That equals tracking $1/RC$ in relative terms if the capacitors scale together and resistors stay fixed. A matched current reference proportional to $1/R$ can also produce $1/RC$ tracking. With resistor variation alone and fixed current, the extra slope stays fixed. The `held` control changes **only** this extra slope law. Holding all DAC currents fixed as resistors vary would also require revisiting the ordinary DAC2 and input-to-DAC1 ratios. The chip's bias correlations and capacitor matching are unspecified.

## Which runs complete?

Each row pools 16 phases $2\pi i/16$ for each of two starts. The sine is 4.013 MHz at −4 dB relative to the largest DAC code. Its 640,000-clock sampled period exceeds the record. The states and stored word start at zero. The abrupt case begins at full amplitude. The other multiplies the amplitude by $\min(n/4096,1)$ held over clock $n$. There is no overload intervention or dither.

* A **stop** occurs after a clock update if a normalized state magnitude exceeds 32 or becomes nonfinite. This guard depends on the state coordinates. The CSV also counts stops by the end of the first 4,096 clocks.
* **Overload** means $|v|>16/15$ at any decision, including startup. `overloads` counts phases with at least one such decision. `finished_over` counts those that still complete. In panels C and D a stop takes precedence.
* For completions, discard 4,096 clocks and run the [20 MHz analyzer](metrology.md) on 32,768 raw output codes. The CSV reports arithmetic means, sample standard deviations and extrema in dB. Blanks mean too few completions. Panel B includes only groups with 16 completions. Phase spread describes this deterministic grid and gives no confidence interval for a chip population.

The three model columns give the **largest pole magnitude** followed by **abrupt / ramped stops**, each out of 16. The last column gives mean ± sample SD for the tracking pair on ramped starts.

| RC change | $k$ | Ideal summer | Tracking pair | Held pair | Tracking SNDR, dB |
|---:|---:|---:|---:|---:|---:|
| −40% | 1.667 | 1.740 · 16 / 16 | 1.085 · 16 / 16 | 1.742 · 16 / 16 | — |
| −23.1% | 1.300 | 1.127 · 16 / 16 | 0.595 · 3 / 0 | 1.128 · 16 / 16 | 89.4 ± 0.4 |
| −16.7% | 1.200 | 0.933 · 16 / 16 | 0.554 · 1 / 0 | 0.933 · 16 / 16 | 89.6 ± 0.4 |
| −2% | 1.0204 | 0.449 · 0 / 0 | 0.463 · 0 / 0 | 0.449 · 0 / 0 | 88.4 ± 0.3 |
| 0% | 1 | 0.449 · 0 / 0 | 0.449 · 0 / 0 | 0.449 · 0 / 0 | 88.0 ± 0.3 |
| +2% | 0.9804 | 0.496 · 0 / 0 | 0.433 · 0 / 0 | 0.496 · 0 / 0 | 87.5 ± 0.5 |
| +40% | 0.714 | 0.739 · 0 / 0 | 0.605 · 0 / 0 | 0.739 · 0 / 0 | 75.8 ± 0.8 |

At $k=1.2$ the direct model has a pole radius below one. Even so, 14 of its 16 ramped starts hit the state limit **after** the ramp, and the other two hit it earlier. The tracking pair completes all ramped runs. It also completes all eight abrupt starts on the original review grid. Halving the phase spacing adds a start at $3\pi/8$ that [stops after 35 clocks](../tests/test_rc.py).

At $k=1.3$ all ramped tracking runs finish with high SNDR, yet every one overloads. At nominal RC, 5 of 16 abrupt tracking runs overload and every run completes. These examples separate linear behavior, completion and flash headroom. They do not determine a safe operating range for the hardware.

## A check at half the sampling frequency

The [tests](../tests/test_rc.py) compare the scaled state equations with integration in the original coordinates. A second check uses the signed reciprocal of the unity-gain NTF at $z=-1$. With $W=\omega_k$,

$$
\frac{1}{\mathrm{NTF}(-1)}=
1-D+\frac{q_k}{W^2}\left(\sec(W/2)-1\right)
-J_k\frac{\tan(W/2)}{W},
$$

where $D=0$ for both pair models. To see this, drive the positive return with alternating codes starting at +1 and take the anti-periodic solution. The main hold is even about decision zero, with value −1 for half a clock on either side. The odd parts of the [proper transfer](note.md) therefore contribute zero at that instant. The even response solves $y''+W^2y=-q_k$ with zero slope at zero and $y(1/2)=0$, giving the secant term. The delayed copy switches from +1 to −1 at zero. Its response through $s/(s^2+W^2)$ is even, with initial right slope −1 and value zero at half a clock, giving $\tan(W/2)/W$ before the subtraction.

For small $W$, the compensation contribution is approximately $-J_k/2$. This explains why the held control stays close to the ideal subtraction while the tracking pair moves away. At $k=5/3$ the tracking pair's reciprocal is about −0.015, down from +0.25 at nominal. The single-frequency formula checks a sign and a scale. The CSV's pole radii use the complete sampled state matrix.

## A bound across the entire trim interval

For each **fixed** $0.98\le c\le1.02$, use the [exact decimal model](../formal/ctsdm_bound.py), ideal thresholds, exact timing, zero initial states and previous code. Let the continuous input start at zero with peak at most 0.64 and Lipschitz constant at most 0.026 per clock. The [checker](../extensions/rc.py) bounds $|v|$ at every decision by **1.064499** for the ideal summer, **1.055400** for the tracking pair and **1.062174** for the held pair. All three are below $16/15$. A zero-phase −4 dB, 4.013 MHz sine qualifies. Arbitrary abrupt starts and the staircase envelope used above fall outside this argument.

Here is the extension to the [continuous-input proof](../formal/continuous.md). Center the sampled state at the DC solution times the present input. The first two entries of that solution scale by $1/k$ and $k$, respectively. Write the centered state as $z_n$. Split $[50/51,50/49]$ into 20 equal closed gain intervals. On each, enclose the sampled transition $A$, error column $B$ and continuous slew kernel $R$ by outward rounding. Use eight full subintervals of time for $R$. Fix a matrix $A_0$ at the entrywise midpoints of the transition enclosure, rounded down to the interval arithmetic grid. Then

$$
z_{n+1}=A_0 z_n + (A-A_0)z_n+B e_n+
\int_0^1 R(t)u'(n+1-t)\,dt.
$$

Assume a first exit from either the centered box $|z|\le(0.30,0.25,0.60,0.60)$ or the flash range. Earlier states lie in the box, so multiplying the interval residual $A-A_0$ by that box bounds the extra forcing. Earlier errors satisfy $|e_n|\le1/15$. For each coordinate row and the flash row, sum the projected magnitudes through 24 lags using $A_0$. The geometric tail from the linked proof applies because $\|A_0^{24}\|_\infty\le10^{-6}$ in every cell. Add the input peak for the flash. The [resulting bounds](../results/rc_bound.json) put all four coordinates strictly inside their box and the flash inside range, excluding a first exit.

This computer-assisted argument depends on the derivation and Python interval implementation. It gives no SNDR guarantee and assumes a common static error, ideal analog dynamics and exact decisions. Dynamic drift, stage mismatch and floating-point decision equivalence remain open. The [Phase III calculation](../formal/joint.md) separately covers joint edge and threshold uncertainty after refining the RC and time partitions.

From the repository root with dependencies installed, run

```sh
make .build/kernel.so
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLBACKEND=Agg python -m extensions.rc
python -m unittest discover -s tests -p 'test_rc.py'
```
