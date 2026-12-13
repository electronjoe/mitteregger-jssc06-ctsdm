# Joint RC, feedback timing and comparator uncertainty

[Checker](joint.py) · [All cases and margins](../results/joint.json) · [Short tests](test_joint.py) · [RC model](../docs/rc.md) · [Continuous-time argument](continuous.md)

**At peak 0.64 and slew 0.026 per clock, the ideal summer and tracking DAC pair both pass with ±2% common static RC, ±2 ps on every applicable feedback edge and ±0.004 on every threshold.** This statement fixes the sample times. With ideal thresholds the same two designs also pass when individual samples move up to 2 ps from the grid. These are all-time sufficient conditions for the specified continuous equations.

## What is covered

Use the [frozen E1 decimals](ctsdm_bound.py), analytical pair tuning at nominal RC and the [three scaling laws](../docs/rc.md). The clock period is 1562.5 ps. Pick one common reciprocal RC factor $k$ anywhere in $[50/51,50/49]$ and keep it fixed. The tracking pair is called `coupled` in the record. In the held pair only the extra compensation slope stays fixed.

* Reset the continuous state, all past words and the input to zero. Decision 0 occurs exactly at reset. Require a Lipschitz continuous input with the specified peak and slew. An envelope with boundary jumps needs a separate argument.
* Word $y_n$ takes effect on the main path at $n+1/2+\epsilon_n$ and, in either pair, on the copy path at $n+1+\sigma_n$. In the main results each shift may vary arbitrarily in $[-\delta,\delta]$, where $\delta=2/1562.5=4/3125$ clocks. The main DAC currents switch together. Both edges are referenced to the fixed grid, including when sampling moves.
* The flash senses $v_n=x_3(n+\alpha_n)-d y_{n-1}$. Here $d=0$ for either pair. Normally $\alpha_n=0$. The separate moving-sample cases allow $|\alpha_n|\le\delta$ for $n\ge1$. These cases model an instantaneous observation, with no change in the DAC schedule.
* Levels are $(2i-15)/15$, $0\le i\le15$. Each of the 15 midpoint thresholds may shift independently by at most $\eta$ at each decision. Either neighbor is legal at a tie. The strict target is $|v_n|+\eta<16/15$ for every decision. An outer code is allowed.

### Peak 0.64 and slew 0.026

Numbers are upper estimates of $|v_n|+\eta$, rounded up. **Open** means the estimate fails to exclude a first violation. It gives neither a violation witness nor an unconditional trajectory bound. All rows include the full RC range and independent motion of the applicable feedback edges.

| Sampling | Threshold allowance | Ideal summer | Tracking pair | Held pair |
|---|---:|---:|---:|---:|
| Fixed | 0 | 1.034996 | 1.038784 | 1.049314 |
| Fixed | 0.004 | 1.058283 | 1.065340 | Open (1.076627) |
| Fixed | 1/30 | Open (1.234581) | Open (1.240817) | Open (1.256924) |
| Moving | 0 | 1.042703 | 1.061948 | Open (1.073052) |
| Moving | 0.004 | Open (1.067670) | Open (1.084942) | Open (1.096714) |
| Moving | 1/30 | Open (1.245749) | Open (1.267292) | Open (1.284068) |

For the tracking pair with fixed sampling and $\eta=0.004$, moving only the main edge gives 1.055525. Moving both by the **same** shift per word gives 1.058628. The pulse width then stays exactly half a clock. Independent shifts can change that width by up to 4 ps and give 1.065340. Only the independent case permits all combinations.

At peak 0.631 and slew 0.02487, fixed sampling and $\eta=0.004$, the three bounds are 1.046439, 1.053431 and 1.064748. This covers a zero-crossing start of a 4.013 MHz tone at −4 dB relative to DAC peak. Amplitude alone does not admit arbitrary abrupt starts.

### Examples at 0.25 LSB

One step is $2/15$, so 0.004 equals 0.03 LSB and $1/30$ equals 0.25 LSB. The following passing points at $\eta=1/30$ include the full RC interval and independent feedback timing. Each slew limit is rounded up from $2\pi\,4A/640$ for a 4 MHz tone starting at a zero crossing. These are examples, with no claim of maximality.

| Design | Sampling | Peak $A$ | Slew per clock | Upper $\lvert v_n\rvert+\eta$ |
|---|---|---:|---:|---:|
| Ideal summer | Fixed | 0.48 | 0.01885 | 1.056584 |
| Tracking pair | Fixed | 0.48 | 0.01885 | 1.062413 |
| Held pair | Fixed | 0.46 | 0.01807 | 1.056721 |
| Ideal summer | Moving | 0.47 | 0.01846 | 1.056452 |
| Tracking pair | Moving | 0.45 | 0.01768 | 1.055531 |
| Held pair | Moving | 0.44 | 0.01728 | 1.061479 |

An RMS jitter figure supplies no deterministic all-time envelope. The hard timing and offset limits here are assumptions. There is no conclusion about hardware tolerances, analog settling, dynamic RC changes, mismatched stages, noise, spectra or behavior after overload.

## Separating RC and slew refinement

These runs fix all timing and thresholds. The first two rows use the archived range enclosure for the derivative kernel on each entire time cell. The next two use endpoint interpolation with a rigorous remainder. All cover peak 0.64 and slew 0.026.

| Reciprocal RC cells | Time rule | Ideal summer | Tracking pair | Held pair |
|---:|---|---:|---:|---:|
| 20 | 8 ranges | 1.064499 | 1.055400 | 1.062174 |
| 320 | 8 ranges | 1.040433 | 1.030894 | 1.041220 |
| 20 | 32 linear intervals | 1.052681 | 1.043750 | 1.050206 |
| 320 | 32 linear intervals | 1.028564 | 1.019204 | 1.029198 |

The 320-cell direct result with eight ranges is at most 1.040432028. Rounding to nearest gives the review's 1.040432. The table rounds upward. At nominal RC the same direct estimate falls from 1.016280 to 1.008190 when only the number of ranges changes from 8 to 32, then to 1.005451 with interpolation.

The joint results use 320 RC cells and 32 linear time intervals. Every 320-cell flash maximum occurs in the last closed cell, $k\in[40795/39984,50/49]$. Other inequalities can have different worst cells. For instance, the fixed-sample tracking result with $\eta=0.004$ has flash margin at least 0.001327491 in cell 319. The smallest jump margin, in cell 243, is at least 0.000125436. The four minimum state margins are at least 0.045120573, 0.047067628, 0.178660824 and 0.081994116. The [record](../results/joint.json) gives each minimum, worst zero-based index, contraction bound and flash budget for every case.

## Accounting for the delayed copy

Use the [nominal sampled map](continuous.md) for the chosen $k$ with $w_n=(x(n),y_{n-1})$, $z_n=w_n-su(n)$ and $C=(0,0,1,-d)$. Keep states on the ideal time grid even when observations move. Write

$$
\bar v_n=u(n)+Cz_n,\quad e_n=y_n-\bar v_n,\quad d_n=y_n-y_{n-1}.
$$

The continuous generator is $M$, its flow is $F(t)=\exp(Mt)$ and $L(t)=\int_0^t F(r)\,dr$. Let $a=(-1,0,-r_k-J_k)^T$ and $b=(0,0,J_k)^T$ multiply the main and copy words. In the ideal summer $J_k=0$. Append a zero fourth component to each pulse vector below. Relative to the grid-aligned map, a change $d_n$ contributes the following terms.

| Edge | Added to $z_{n+1}$ | Added to $z_{n+2}$ |
|---|---|---|
| Main | $d_n\int_{1/2}^{1/2-\epsilon_n}F(t)a\,dt$ | 0 |
| Copy early, $\sigma_n<0$ | $d_n\int_0^{-\sigma_n}F(t)b\,dt$ | 0 |
| Copy late, $\sigma_n>0$ | 0 | $-d_n\int_{1-\sigma_n}^{1}F(t)b\,dt$ |

These are **new forcings**. Ordinary propagation of earlier contributions is still required. Thus the update ending at $n+1$ can contain the late part of $d_{n-1}$ as well as the early part of $d_n$. The prior jump uses $y_{n-2}$, with $d_{-1}=0$. At zero shift the extra forcing vanishes. The [forced-pulse tests](test_joint.py) compare both signs, including consecutive late and early changes, with separate high-precision integration in the original $X$ coordinates.

In each RC cell write $A=A_0+E$, with $A_0$ the entrywise midpoint of the interval transition rounded down to the fixed-point grid. The centered recurrence adds $Ez_n$, $Be_n$, the input derivative integral and the pulse terms to $A_0z_n$. For any tested row $H$ let $H_i=HA_0^i$. Project the main, early and late integrands over their full time windows to get intervals $m_i$, $p_i$ and $l_i$. Set $l_{-1}=0$.

At lag $i$ after the first possible arrival of change $d_n$, the copy uses **either** $p_i$ **or** $l_{i-1}$. With $|d_n|\le D$, independent shifts cost at most

$$
D\delta\left(\operatorname{mag}(m_i)+
\max(\operatorname{mag}(p_i),\operatorname{mag}(l_{i-1}))\right).
$$

For equal shifts the oriented widths have the same sign, so use $D\delta\max(\operatorname{mag}(m_i+p_i),\operatorname{mag}(m_i+l_{i-1}))$. At nominal RC with the coarse rail limit $D=2$, an always-early copy costs at most 0.015502729 and an always-late copy 0.015478248. These agree in scale with the review's single impulse estimate. Allowing the sign to vary gives 0.023314597 because a different lag can dominate for each word. At nominal RC and fixed sampling with 32 time ranges, the main-only estimate 1.042281 becomes 1.065595 for the pair with independent copy timing. Adding $\eta=0.004$ raises the rail-based estimate to 1.087574, which is inconclusive. The jump argument below gives 1.049875 for the same inputs and timing.

For lags $0\le i<24$ compute each projection explicitly. With $\rho=\|A_0^{24}\|_\infty<1$, use $T=\sum_{i<24}\|H_i\|_1\rho/(1-\rho)$ for the remaining sum of row norms. For a vector enclosure $V$ the tail costs at most $T\sup\|V\|_\infty$. The timing tail adds this cap for each of the three integrands and also $\operatorname{mag}(l_{23})$ for the delayed arrival at lag 24, all multiplied by $D\delta$.

### Time integration and box selection

For $R(t)=(L(t)(1,0,0)^T,0)-s$ and $f=H_i R$, an interval of length $h$ starting at $t$ obeys

$$
\int_t^{t+h}|f(r)|\,dr\le
\frac{h}{2}(|f(t)|+|f(t+h)|)+
\frac{h^3}{12}\sup_{[t,t+h]}|f''|.
$$

This follows by integrating the linear interpolant's absolute envelope and its pointwise error bound $\sup|f''|\,(r-t)(t+h-r)/2$. Enclose the curvature using $R''=(MF(t)(1,0,0)^T,0)$ over the entire clock. Sum the same geometric tails for the endpoints and curvature. Multiply the final integral by the slew limit.

To recover the archived box, start at radius zero and evaluate the four coordinate budgets, including the residual $E[-B_z,B_z]$, on all three 20-cell runs with eight time ranges and exact events. Round each resulting coordinate bound to the next strictly higher multiple of its grid spacing, respectively $(0.05,0.05,0.1,0.1)$, keeping any larger current radius. This gives $(0.25,0.20,0.60,0.50)$ then $(0.30,0.25,0.60,0.60)$. The search only proposes a box. The verifier rechecks every inequality with the final radius $B_z$ in every cell. At $\eta=1/30$ we double those radii to accommodate larger error histories and recompute the residual.

### Sample motion and induction order

Assume all previous states, sampled flashes, aperture errors and jumps satisfy their proposed bounds. At decision $n$ first sum the four coordinate budgets and require strict containment of $z_n$. Only past errors and jumps enter. Let $P$ bound $|v_n-\bar v_n|$. Fixed sampling has $P=0$. For a moving sample with $n\ge1$, the main word throughout $[n-\delta,n+\delta]$ is $y_{n-1}$. Before the copy edge the delayed word is $y_{n-2}$ and afterwards it is $y_{n-1}$. The continuous state agrees at the edge itself. The ordering follows from $2\delta<1/2$ and includes a sample on either side of the copy. At reset the observation is exact.

Write $Z_i$ for the box radii, $S$ for the input slew limit and $G=(q_k,1,0,-r_k)$. If $|Gz_n|\le g$, the maximum change of any continuous coordinate from $x(n)$ over this window is bounded by

$$
P(g)=\frac{\delta}{1-\delta\|M\|_\infty}
\max\left(Z_4+S\delta,\ |p_k|Z_1+\omega_k^2 Z_3,\ g+|J_k|D\right).
$$

Indeed the derivative at time $t$ is bounded by the displayed maximum plus $\|M\|_\infty\|x(t)-x(n)\|_\infty$. Integrate in either direction and solve for the supremum. The copy term covers both word orders. First take $g_0=|q_k|Z_1+Z_2+|r_k|Z_4$ and $P_0=P(g_0)$. Compute a projected bound $g_1$ for $Gz_n$ using past errors at most $1/15+\eta+P_0$. Set $P=P(\min(g_0,g_1))$. This is consistent because earlier refined aperture bounds are at most $P_0$. The current observation never enters this slope calculation.

Next verify $|\bar v_n|+P+\eta<16/15$. Ordered thresholds then imply $|y_n-v_n|\le1/15+\eta$ and $|e_n|\le1/15+\eta+P$. Finally use

$$
d_n=(C-(0,0,0,1))z_n+e_n.
$$

The initial jump has magnitude $1/15$. Later jumps are multiples of $2/15$. Try $D=2j/15$ in increasing order starting at $j=1$. If the projected difference bound plus the current error cap is strictly below $D+2/15$, then $|d_n|\le D$. The chosen $D$ may differ between static RC cells. Rows marked `rails` use the unconditional $D=2$. All closure checks must succeed for the same cell, box, jump limit, timing and input assumptions. For example, the tracking pair with both DAC edges moving and ideal thresholds has an inconclusive 1.077944 estimate with the rail limit. The code-spacing argument reduces its maximum jump cap to $2/3$ and closes the proof at 1.038784.

## Replay and trust boundary

From the project root run

```sh
python -m unittest discover -s formal -p test_joint.py -v
python -m formal.joint --check
```

Omit `--check` to regenerate the record. The quick tests need no saved results. A full single-process run covered 1,022 plant enclosures across 69 cases in about 170 seconds on the development Linux environment with CPython 3.12.16 and precomputed integrated Taylor coefficients. Time varies by host. All upper estimates round up and margins round down. An inconclusive inequality cannot certify a case.

The derivation and Python integer interval implementation remain trusted. This checker shares the nominal plant, Taylor enclosure and geometric-tail method with the original proof. The forced-pulse checks are numerical regressions. They do not independently verify every implication or every RC value.
