# Independent integration of the half-cycle loop

This calculation uses a sparse fit to the design plot and classical fourth-order Runge–Kutta (RK4) integration. Its purpose is to check feedback timing and signs independently. None of its fitted gains are measured component values. All printed page and figure references below refer to [Mitteregger et al., JSSC, December 2006](https://doi.org/10.1109/JSSC.2006.884332).

## Independent reading

I use $T=1/(640\,\mathrm{MHz})$, $w=z^{1/2}$ and positive loop return magnitude under negative feedback. Here is my reading of the three unnumbered equations on p. 2642, with coefficients indexed by ascending powers.

1. $H=(1-N)/N=B(z)/A(z)$, where $N$ denotes the NTF, $A=z^n+\sum_{j=0}^{n-1}a_j z^j$ and $B=\sum_{j=0}^{n-1}b_j z^j$.
2. At period $T/2$, $H'=B'(w)/A'(w)$, with the same degrees and monic denominator. A prime indicates a new sample rate. The coefficients change.
3. With $D=b'_{n-1}$, division of $wB'$ gives

$$
 L(w)=D+\frac{-Da'_0+\sum_{j=1}^{n-1}(b'_{j-1}-Da'_j)w^j}{A'(w)}.
$$

I read the nearby assignment in prose as $k_{3fb}=b_{n-1}$. The first pulse samples at periods $T$ and $T/2$ generally differ. For this calculation, division and Fig. 4 (top) select the primed, half-period coefficient.

The numerical check recovers the response directly at the original decision frequency. In the ideal reconstruction, a new code is first present at $n+1/2$, measured in periods $T$. The first sample of its return is the direct term plus the effect of the final half of that period. For a full-period hold, subsequent samples contain no direct term from that code. This gives a way to identify the return by forcing one pulse, without any sample-rate conversion software.

## States and topology

Fig. 1 on p. 2642 puts local negative feedback around integrators 2 and 3. It takes the signal **before** the direct subtraction. Fig. 3 on p. 2643 draws a return from the third amplifier. In Fig. 3 this node includes the integrated DAC difference. Distinguishing the two taps is important.

Let $t$ be in periods, $u$ be the input, $a$ the main NRZ code delayed by half a period and $b$ the same code delayed by one period (Figs. 3–5). With unity DAC1 scaling and unity additive-error quantizer gain, the ideal equations are

$$
 \dot x_1=u-a,\qquad \dot x_2=p x_1-\omega^2 x_3,\qquad
 \dot x_3=x_2+q x_1-r a,\qquad v[n]=x_3(n)-D y[n-1].
$$

For stage outputs $s_1,s_2,s_3$ in Fig. 1, this chooses $x_1=s_1/k_{1i}$, $x_2=k_{3i}s_2$, $x_3=s_3$, $p=k_{1i} k_{2i} k_{3i}$, $q=k_{1i} k_{3i} k_{4ff}$, $r=k_{3i} k_{2fb}$, $\omega^2=k_{2i} k_{3i} k_{zfb}$. These states are dimensionless in normalized full-scale units. The scaling is arbitrary for the first two states and their excursions have no direct voltage interpretation.

In the circuit interpretation (`rz`), add $-2D(a-b)$ to $\dot x_3$ and use $v[n]=x_3(n)$. The ordinary term $-ra$ remains in place. The difference is zero during the first half and equals $y[n]-y[n-1]$ during the second half. Its **isolated** integral at $n+1$ is $-D y[n]$ when initialized to $-D y[-1]$. Between samples that contribution ramps. In the complete circuit it also acts on $\dot x_2$, through the local return, so an unchanged set of ideal coefficients need not realize the identical transfer function. If $\omega=0$, this interaction disappears.

The lower block in Fig. 4 contains $b'_{n-1}(1-z^{-1/2})/(\omega_n t_s)$. Taking $t_s=T$, a final integrator $\omega_n/s$, and equal normalized code heights literally gives half the required isolated area. The `half_area` variant implements that interpretation. Scaling the pulse height or using a half-period differentiation interval restores the full area. No individual DAC currents are inferred from this drawing.

## Protocol v1 · 2026-12-12 UTC

Frozen before closed-loop traces or any inter-model comparisons. A preliminary pulse fit was used to check that the parameterization was viable. This independent fit stays separate from comparisons on common coefficients.

- Read Fig. 2 on logarithmic frequency and linear dB axes. Set the conjugate zero frequency to approximately 15.5 MHz (about ±0.2 MHz). Use a third zero at DC and a monic real cubic denominator. Fit unweighted dB residuals at 8.9, 50, 100 and 305 MHz, approximately −52.7, −15.1, 2.3 and 11.6 dB. The trace width and horizontal registration suggest roughly ±0.6 dB away from the notch. Reserve 1.03 and 20 MHz (about −67.9 and −46.0 dB) as checks outside the fit, with 1.5 dB tolerance allowing for horizontal uncertainty near the notch. This is a check against the same curve used for fitting.
- Compute the target open-return impulse from the polynomial recurrence for $H=1/N-1$. Use four unit-gain RK4 trajectories to solve for $(p,q,r,D)$ at lags 1–4. This is linear because $x_1$ is fixed by the forced code, and $\omega$ is fixed. Fit `ideal` and `rz` separately. Check lags 5–63 with a maximum absolute residual of $10^{-8}$ normalized units, allowing for cancellation in the cubic recurrence and accumulation over 64 samples. Also run `rz` and `half_area` with **unchanged** ideal gains as controls.
- At decision time $n$, quantize first, then integrate the old and new held feedback separately. The 16 output levels are $(2k-15)/15$ for $0\le k\le15$. Select the higher code at a threshold, saturate beyond the outer thresholds, and set prior code and states to zero. Zero is allowed as initial history and in open-loop probes. Full scale is one peak in this normalization.
- With independently fitted ideal coefficients, exercise 256 decisions at zero input, DC 0.1, a continuous sine of peak 0.5 and frequency $f_s/160$ starting at zero with positive slope, and a forced sequence $(2k-15)/15$ with $k$ from NumPy `default_rng(2006).integers(0,16,256)` and zero input. Record the first 16 decisions and final state. Preserve any first difference on refinement. A quantizer branch change limits the meaningful pointwise comparison to its prefix.
- Compare 1, 2, 4, 8 and 16 RK4 steps per constant-DAC segment with 32, holding the fitted coefficients fixed. Use 16 for reported trajectories. Check a high-frequency continuous-input forced run at 0.31 cycles per sample with 64 decisions as a truncation-error stress test. Expect fourth-order convergence before roundoff or branch changes. Require a 16-to-32 maximum absolute state and quantizer-input difference below $10^{-7}$ in the four baseline cases along the common branch. This tolerance is less than one millionth of a code interval, but a threshold tie can still change a code.
- This model omits overload reset, finite stage ranges, analog noise, mismatch, calibration and digital filtering. Long-run nonlinear stability and measured performance cannot be established from these tests.

## Frozen results

[Raw numerical record](../results/ode_baseline.json) · [RK4 implementation](../ode.py) · [Tests](../tests/test_ode.py)

The fit gives check-point residuals of −0.07 dB at 1.03 MHz and +0.22 dB at 20 MHz. The four effective coefficients are given below. Extra digits distinguish the two numerical models and carry no physical accuracy claim.

| Feedback path | p | q | r | D | Largest absolute return error at lags 5–63 |
|---|---:|---:|---:|---:|---:|
| Direct subtraction | 0.583548 | 1.640854 | 2.273750 | 0.942924 | 8.15 × 10⁻¹⁰ |
| Integrated difference, unchanged gains | 0.583548 | 1.640854 | 2.273750 | 0.942924 | 0.14328 |
| Integrated difference, separate fit | 0.583548 | 1.662688 | 2.268289 | 0.943835 | 8.14 × 10⁻¹⁰ |

The first sampled return of the full target is 2.29586. For the same ideal gains and a physical local return, the full-area pulse gives 2.29495 and the half-area control gives 1.82395. The isolated area check and this complete-loop pulse check answer different questions.

Maximum absolute state change against 32 RK4 steps per half period, in normalized units, is shown below. All three closed-loop records retained their codes under every refinement. The forced records use specified codes by construction. The stress test adds a continuous 0.5-peak sine to the first 64 forced codes.

| Excitation | 1 step | 2 steps | 4 steps | 8 steps | 16 steps |
|---|---:|---:|---:|---:|---:|
| Zero | 3.05e−7 | 1.92e−8 | 1.20e−9 | 7.50e−11 | 4.42e−12 |
| DC | 1.35e−6 | 8.39e−8 | 5.24e−9 | 3.26e−10 | 1.93e−11 |
| 4 MHz | 1.21e−5 | 7.57e−7 | 4.72e−8 | 2.94e−9 | 1.73e−10 |
| Forced | 1.21e−3 | 7.55e−5 | 4.72e−6 | 2.94e−7 | 1.73e−8 |
| Stress | 4.56e−3 | 2.79e−4 | 1.73e−5 | 1.08e−6 | 6.33e−8 |

The change falls by about 16× per doubling, as expected for fourth-order integration. Comparing with a finite 32-step reference increases the apparent ratio at the final doubling. The largest 16-to-32 change at the quantizer input was also 6.33e−8, in the stress case. Step refinement tests numerical consistency only.

## Follow-up derivation after the independent fit

The difference between the two fitted gain sets has an exact explanation under these equations. Write $p_c,q_c,r_c,D_c$ for circuit gains, with differential drive $-2D_c(a-b)$. An impulse of the main feedback waveform gives the ideal smooth return kernel, for $t\ge0$,

$$
 m(t)=\frac{p}{\omega^2}+\left(r-\frac{p}{\omega^2}\right)\cos(\omega t)
      +\frac{q}{\omega}\sin(\omega t).
$$

This follows by taking the inverse Laplace transform of $(p+qs+rs^2)/(s(s^2+\omega^2))$. A unit **code** applies this kernel over a one-period rectangle starting half a period late. For circuit gains the additional kernel is

$$
 2D_c\left[\cos(\omega t)-\mathbf{1}_{t\ge1/2}\cos(\omega(t-1/2))\right].
$$

For lags 2 and higher only $t\ge1/2$ contributes. Matching the constant, cosine and sine terms requires $p_c=p$, $r_c-r=-2D_c(1-\cos(\omega/2))$ and $q_c-q=2D_c\omega\sin(\omega/2)$. At lag 1 the missing delayed cosine has integral $2D_c\sin(\omega/2)/\omega$ over the half period. Equate that to the ideal direct sample $D$. For $0<\omega<\pi$ the resulting mapping is

$$
 p_c=p,\qquad q_c=q+D\omega^2,\qquad
 r_c=r-D\omega\tan(\omega/4),\qquad
 D_c=\frac{D\omega}{2\sin(\omega/2)}.
$$

This predicts the separately fitted gains. With unchanged gains, the first-lag deficit is $D[1-2\sin(\omega/2)/\omega]$. Both formulas have the expected zero-notch limit, obtained by continuity.

By linearity the matched impulse extends to finite forced histories from rest, with zero analog input. A consistent boundary for nonzero history $y[-1]=h$ is

$$
 x_{1c}=x_1,\quad
 x_{2c}=x_2-D\omega^2 x_1+(r_c-r)h,\quad
 x_{3c}=x_3-Dh.
$$

To check the boundary, define $e=x_{3c}-x_3$, $j=x_{2c}-x_2+D\omega^2 x_1$ and $\rho=r_c-r$. With zero input these obey $\dot e=j-\rho a-2D_c(a-b)$ and $\dot j=-\omega^2(e+Da)$. They stay at $(-Dh,\rho h)$ in the first half. In the second half, let $a$ be the new code and $\delta=a-h$. Measured from the transition, $e+Da$ is an undamped oscillator with initial position $D\delta$ and velocity $-2D_c\cos(\omega/2)\delta$. At the next decision its position is zero and velocity is $-2D_c\delta$, restoring $(e,j)=(-Da,\rho a)$. The test exercises three notch frequencies and nonzero initial conditions.

A matched **return** does not guarantee identical signal transfer. The change in $q$ modifies the continuous path from input to quantizer by $D\omega^2/(s^2+\omega^2)$. With the DACs forced to zero, a unit input step therefore changes the decision signal by $D(1-\cos(\omega n))$. A nonvanishing zero-input discrepancy under the mapped gains, a consistent boundary, ideal half-cycle timing and converged integration would falsify the proposed mapping. Different input responses alone are predicted. Physical current ratios, finite amplifier dynamics and switch timing would have to be known to apply this identity directly to silicon.

## Rerun

From the repository root, using the Python dependencies in the main instructions, run

```sh
python ode.py
python -m unittest discover -s tests -p 'test_ode.py' -v
```

The companion [independent_ode.m](../independent_ode.m) uses adaptive `ode45` with the Python fit held fixed. A [follow-up run in GNU Octave](octave.md) checked all five pulse modes and the 256-decision sine against RK4. Run `python tools/check_octave.py` to repeat it. MATLAB remains untested. The following interactive example compares the sampled pulse returns at two tolerances and tests the mapped circuit.

```matlab
u = [1 zeros(1,63)];
a = independent_ode('ideal', u, 0, 0, 0, 1e-8);
b = independent_ode('ideal', u, 0, 0, 0, 1e-11);
c = independent_ode('rz_refit', u, 0, 0, 0, 1e-11);
disp([norm(a.v-b.v,inf) norm(b.v-c.v,inf)])
disp(-b.v(1:8).')
```
