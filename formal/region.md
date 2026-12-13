# Which waveforms have a no-overload certificate?

[Checker](region.py) · [Numerical bounds](../results/region.json) · [All 640 start conditions](../results/region_coverage.csv) · [Simulations](../results/retune_phases.csv)

The analytic counterparts of **all 64 staircase phases** at 4.013 MHz and −4 dB pass for E1 and its nominal tracking pair. So do two abrupt starts per design, at exact phase 0 or π. The other 62 abrupt starts violate the zero-input reset hypothesis. The two redesigned filters and the fixed deletion use different equations. The coverage file joins the simulation by design, start and phase index. A covered input means that the ideal model stays within the flash window indefinitely. A different floating-point realization can make different decisions.

![Amplitude versus slew for three comparator allowances](../figures/region.png)

## Sufficient single-tone peaks

Time is measured in 640 MHz clocks. Use idle reset, a smooth tone starting at zero, fixed sampling, exact delayed feedback, nominal RC and any main-edge error within ±2 ps per clock. Each of 15 ordered thresholds can move independently every decision. Either neighbor at a tie is allowed. Each entry below is a checked **passing peak** in units of DAC peak. It gives no upper limit on operation. For multitone inputs check the aggregate peak, slew and start.

| MHz | Direct, ideal | 0.03 LSB | 0.25 LSB | Pair, ideal | 0.03 LSB | 0.25 LSB |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.73038 | 0.70896 | 0.55185 | 0.71505 | 0.69363 | 0.53657 |
| 3.68 | 0.68412 | 0.66405 | 0.51690 | 0.66924 | 0.64920 | 0.50220 |
| 4 | 0.67899 | 0.65907 | 0.51302 | 0.66416 | 0.64427 | 0.49839 |
| 4.013 | 0.67878 | 0.65887 | 0.51286 | 0.66396 | 0.64407 | 0.49823 |
| 8 | 0.62075 | 0.60254 | 0.46901 | 0.60661 | 0.58844 | 0.45520 |
| 12 | 0.57171 | 0.55494 | 0.43196 | 0.55823 | 0.54151 | 0.41890 |
| 16 | 0.52985 | 0.51431 | 0.40034 | 0.51700 | 0.50152 | 0.38796 |
| 20 | 0.49371 | 0.47923 | 0.37303 | 0.48144 | 0.46702 | 0.36127 |

The [two solvers](smt.md) also check four passing 4 MHz cases at 0.25 LSB. For example, at peak 0.510 and slope 0.02010 the direct sum is ≤1.063524. At 0.498 and 0.01956 the pair gives ≤1.066244. These include the additional threshold allowance in the test. A different [phase-dependent proof](offsets.md) addresses the larger −4 dB signal at exact timing with the nominal flash-window test.

## A clock boundary costs a separate term

Let $u_n=u(n^+)$, $J_{n+1}=u((n+1)^+)-u((n+1)^-)$ and $z_n=w_n-su_n$. The physical state is continuous through a signal jump. Apply the [within-clock identity](continuous.md) up to the left limit, then re-center at the right limit. This gives

$$
z_{n+1}=Az_n+B e_n+\int_0^1 R(t)u'(n+1-t)\,dt+p_n-sJ_{n+1}.
$$

For peak $P$, within-clock derivative bound $L$, jump bound $J$, threshold radius $\eta$ and the original infinite-tail gains, the sufficient test is

$$
P+G_e(1/15+\eta)+G_s L+E_{edge}+G_J J+\eta < 16/15.
$$

Here $G_J$ encloses $\sum_{i\ge0}|CA^i s|$ by the same 24-lag geometric argument. Before a first excursion, $|e_n|\le1/15+\eta$ by the ordered shifted cells, including both outer cells. The final extra $\eta$ is a conservative margin. Peak and slew constrain the entire clock. We bound π above by 355/113, reduce the printed peak to five decimals and round the other allowances up to eight before checking each entry again. The JSON also records the corresponding staircase version for every tone.

For a sine of amplitude $A$ and angular frequency $\omega=2\pi f/640$ with $f$ in MHz, the held gain in clock $n$ is $\min(1,n/4096)$. Its first jump is at 1 and its last at 4096. Each is $A\sin(n\omega+\phi)/4096$, of either sign, with no jump at 0 or 4097. Thus $L\le A\omega$ and $J\le A/4096$. A genuinely continuous linear ramp has $J=0$ and $L\le A(\omega+1/4096)$. The abrupt zero-phase tone has $J=0$ and $L\le A\omega$.

| 4.013 MHz at −4 dB, $\eta=0.004$ | Direct, upper $\lvert v\rvert+\eta$ | Pair, upper $\lvert v\rvert+\eta$ |
|---|---:|---:|
| Abrupt from a zero crossing | 1.035897 | 1.052216 |
| Held gain staircase | 1.036322 | 1.052643 |
| Continuous linear ramp | 1.036303 | 1.052627 |

The checker brackets $10^{-1/5}$ between 0.6309 and 0.631 by fifth powers. The staircase jump term is below 0.000428 in both models. Increasing the offset radius to 1/30 makes the additive test inconclusive at this level. Even the first five absolute error coefficients sum to more than 4.4092. With error allowance 0.1, the peak plus that partial sum alone exceeds 1.07182. Finer time cells cannot repair this particular estimate.
