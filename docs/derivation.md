# Sampled-loop reconstruction

## Analytical baseline E1

These choices precede the numerical comparison. Evidence comes from
[Mitteregger et al., JSSC 41(12), 2006](https://doi.org/10.1109/JSSC.2006.884332),
pp. 2641–44. Equation names below are local since the displays on p. 2642
are unnumbered.

* Read Fig. 1 from left to right. The DAC returns subtract at the input
  to stage 1, the input to stage 3 and the flash input. The forward branch
  from stage 1 adds to stage 2's output. The local return to stage 2
  subtracts **stage 3's output before** the direct summing junction.
  Figures 3–5 motivate a separate experiment with a delayed DAC pair.
* Use an ideal normalized active-RC loop. Set $T=1/(640\,\mathrm{MHz})=1.5625\,\mathrm{ns}$, time $\tau=t/T$ and $s$ conjugate to
  $\tau$. The nominal delay is $T/2=781.25\,\mathrm{ps}$.
  Frequencies given in MHz convert to radians per clock via $2\pi f/640$.
  A 20 MHz baseband gives OSR 16.
* For E1 choose a monic third-order NTF with one DC zero, notch
  $20\sqrt{3/5}$ MHz, a maximally flat all-pole envelope and Nyquist
  gain 4 in amplitude (12.041 dB). This is the standard optimized-zero toolbox design described below.
  The design uses the bandwidth, topology and approximate peak gain on
  pp. 2641–42. Fig. 2 provides a shape check. No chip component value,
  measured SINAD or individual plot ordinate sets a coefficient.
* Initial states and all previous DAC words are zero unless specified.
  At integer $n$ sample the flash input, then select the code, then
  propagate. The 16 levels are $(2j-15)/15$, $0\le j\le15$.
  Thresholds are adjacent midpoints, exact ties choose the upper code
  and the outer codes saturate. Zero before startup is an idle DAC, outside
  this codebook. Full scale here means unit peak, equal to the assumed
  DAC endpoint. Absolute reference ratios and saturation voltages are
  unknown. E1 omits the overload switches mentioned on p. 2644.
* Compare 256 clocks each of isolated unit DAC pulse, seed 2006 PCG64
  forced codes, zero, DC 0.1 and continuous 4 MHz sine at peak 0.5,
  phase zero. Forced trials use zero external input. Record pre-decision states,
  flash inputs and decisions at each integer clock.
  Additional trials exercise nonzero histories and overload. Compare
  forced trajectories before interpreting disagreement in feedback.
  The exact model targets absolute pulse and transfer residuals below
  $10^{-10}$ over 256 clocks, allowing for accumulated floating
  point error and polynomial cancellation.

## What the p. 2642 algebra fixes

Use forward shifts in the transfer polynomials and zero initial history.
With monic $\mathrm{NTF}(z)=N(z)/D(z)$, the first display on
p. 2642 specifies the positive return
$H=(1-\mathrm{NTF})/\mathrm{NTF}=(D-N)/N$.
Thus $N$ is the monic order-$n$ polynomial whose lower coefficients
are $a_i$ and $D-N$ has coefficients $b_i,\ i=0,\ldots,n-1$.
On the half-period grid $h=z^{1/2}$, the upper-right display
uses primed polynomials $A',B'$ of degrees $n,n-1$, respectively,
with powers descending in steps of $z^{1/2}$. The bottom display
amounts to polynomial division

$$
 h B'(h)/A'(h) = R +
 \frac{-a'_0 R + \sum_{i=1}^{n-1}(b'_{i-1}-a'_i R)h^i}{A'(h)},
 \qquad R=b'_{n-1}.
$$

The coefficient in the last term of the bottom equation and in Fig. 4
is **primed**. In the nearby text the subscripted coefficient appears
without the prime. This calculation uses the half-period coefficient
throughout. The coarse leading coefficient $2.344595$ and the
half-period value $0.961454$ are observably different for E1.

## One synthesis independent of component values

For $\theta=2\pi f_0/640$, set

$$
 N=(z-1)(z^2-2z\cos\theta+1).
$$

Why this notch? For a locally constant denominator and narrow band,
minimize $\int_0^{20} f^2(f^2-f_0^2)^2\,df$ with respect to
$f_0^2$. This gives the square-root rule used by the standard toolbox here.
Choose the stable monic spectral factor with
$|D|^2\propto q^3+|1-z|^6$ on the unit circle. Solve
$z+1/z-2=q\exp(2\pi i k/3)$ for $k=-1,0,1$ and retain the
root inside the unit disk for each pair. A scalar root search chooses
$q>0$ so $N(-1)/D(-1)=4$.
E1 gives $D=z^3-0.632318z^2+0.300209z-0.055929$.
See [the numerical record](../results/exact_baseline.json) for full
precision.

### Which toolbox design is this?

E1 matches Richard Schreier’s Delta Sigma Toolbox `synthesizeNTF(3,16,1,4)`
for lowpass order 3, OSR 16, optimized zeros and peak gain 4.
The [review](../reviews/2026-12-13-a04a3a0.md) identified this equivalence.
See the pinned [interface](https://github.com/Matlab-Toolbox/delta_sigma/blob/014cf72887d9109c59ac7332bf9d6172d9ce9c28/lib/synthesizeNTF.m),
[zero table](https://github.com/Matlab-Toolbox/delta_sigma/blob/014cf72887d9109c59ac7332bf9d6172d9ce9c28/lib/ds_optzeros.m)
and [pole construction](https://github.com/Matlab-Toolbox/delta_sigma/blob/014cf72887d9109c59ac7332bf9d6172d9ce9c28/lib/synthesizeNTF0.m).
The odd multiples of $\pi/3$ in the pole equation have a minus sign.
Rotating them by $\pi$ gives our three cube roots of unity with $q=x^{2/3}$.
The [60-digit check](../extensions/observations.py) solves the quadratics
and scalar peak constraint independently of the double-precision E1 solver.
The largest [coefficient difference](../results/reading_checks.json)
on conversion to doubles was below $10^{-14}$. We checked the equations
without running the original toolbox. The match gives an identifiable
design recipe. The authors’ exact script and chosen gains remain unknown.

### Half-clock resampling and reconstruction

Write $H(z)=\sum_j r_j/(z-p_j)$, where
$r_j=D(p_j)/N'(p_j)$, $p_j$ run over the three zeros of $N$,
and $\lambda_j=\log p_j=0,\pm i\theta$ use the principal branch.
Other branches shift a continuous resonance by integer clock rates.
The low-frequency resonator and the 20 MHz notch region motivate
the principal pair. The integrator is the zero-frequency branch.

1. At $T$, represent each mode by $x^+=p x+r y$, output $x$.
   Under a zero-order hold, two updates of duration $T/2$ at the same
   word must reproduce this update. Thus
   $q_j=\exp(\lambda_j/2)$, $r'_j=r_j/(1+q_j)$.
   This is an explicit ZOH interpretation of the p. 2642 **d2d** step.
   It doubles the update rate while maintaining the word rate.
2. Advance the result by one half clock. Since
   $h r'_j/(h-q_j)=r'_j+q_jr'_j/(h-q_j)$,
   $R=\sum r'_j$ and the dynamic residues become $q_jr'_j$.
   The actual feedback delay reinstates this half clock.
3. For **d2c** with a hold of $T/2$, define
   $J_j(l)=(e^{\lambda_j l}-1)/\lambda_j$, with $J_j(l)=l$
   at DC. Continuous residues are $g_j=q_jr'_j/J_j(1/2)$.
   Summing the strict returns gives
   $G(s)=(a s^2+b s+c)/(s(s^2+w^2))$, with
   $a=\sum g_j,\ b=\sum \lambda_jg_j,\ c=w^2 g_{\rm DC},\ w=\theta$.
   The sign at the summing node is negative.

The numerical **multirate** implementation embeds the held input as a
constant coordinate, with
$M=\left[\begin{smallmatrix}\operatorname{diag}p&r\\0&1\end{smallmatrix}\right]$.
It computes $\exp(\log M/2)$, multiplies the new input column above
the hold row by the half-step transition, and takes twice the augmented
logarithm to convert back. This handles the integrator and its held-input
Jordan block without inverting a singular generator. Results quoted here
are from SciPy. There was no MATLAB run for this reconstruction.

### Independent pulse invariance

Now omit the resampling construction. A DAC word is active on the
half-open interval $[n+\delta,n+1+\delta)$ in clocks. For a unit
pulse at $n=0$, the desired positive return per mode is
$r p^{k-1}$ at $k\ge1$. Direct integration of a continuous mode
at $k\ge2$ gives $g p^{k-1}e^{-\lambda\delta}J(1)$.
Matching the tail fixes $g$. Matching the first sample fixes $R$

$$
 g_j=\frac{r_j e^{\lambda_j\delta}}{J_j(1)},\qquad
 R=\sum_j [r_j-g_jJ_j(1-\delta)]
  =\sum_j r_j\frac{J_j(\delta)}{J_j(1)}.
$$

At $\delta=1/2$ this reproduces the previous derivation term by
term. At zero delay $R=0$ and the continuous numerator changes.
Calling `design(delay=...)` retunes, while `maps(loop, delay=...)`
holds that chosen loop fixed. A zero-delay call with nonzero $R$
still returns the **previous** word at the decision instant. Applying
the current word directly to the same flash decision would introduce
an algebraic loop.

## Event model and transfer functions

State scalings are free. A normalized realization matching Fig. 1 is

$$
 \dot x_1=u-d,\qquad \dot x_2=cx_1-w^2x_3,\qquad
 \dot x_3=bx_1+x_2-a d,\qquad v_n=x_3(n)-R y_{n-1}.
$$

Here $d$ is the ordinary NRZ word and $x_1$ is accumulated
normalized error in clocks. $x_3$ is normalized flash drive before
the direct correction. $x_2$ contributes to its slew per clock.
This chooses $k_{1i}=k_{3i}=k_{1fb}=1,\ k_{2i}=c,\ k_{zfb}=w^2/c,\ k_{4ff}=b,\ k_{2fb}=a,\ k_{3fb}=R$. Rescaling internal states
changes those gains while leaving both transfer functions invariant.
The CT input path to $x_3$ is
$(b s+c)/(s(s^2+w^2))$. The negative of the DAC path is $G(s)$.

Augment these three states by two frozen DAC words and sine/cosine
states with generator
$\left[\begin{smallmatrix}0&\omega\\-\omega&0\end{smallmatrix}\right]$.
Use the old DAC column up to $\delta$, then the new column.
The chronological product
$\exp(M_{\rm new}(1-\delta))\exp(M_{\rm old}\delta)$ gives

$$
 x_{n+1}=F x_n+P y_{n-1}+Q y_n+
    S A\sin\phi_n+C A\cos\phi_n,\qquad
 \phi_n=\phi_0+n\omega.
$$

Constant input uses $S$ at $\omega=0$. A fixed DAC and affine
forcing are integrated to floating point accuracy. Continuous input
at an image frequency uses its **original** angular frequency inside
the matrix exponential.

Let $e_3$ select stage 3, $W=(zI-F)^{-1}$, and linearize by
$y_n=K v_n+\epsilon_n$ with additive output error. Then

$$
 H=R/z-e_3^T W (Q+P/z),\quad
 \mathrm{NTF}_K=\frac{1}{1+KH},\quad
 \mathrm{STF}_K=K e_3^T W S_0\,\mathrm{NTF}_K .
$$

The rational STF is for a unit-clock held input. A steady complex
sinusoid instead uses $S+iC$ at $z=\exp(i\omega)$.
`tone_response` solves the closed system directly, including
frequencies where the open resolvent is singular.
For $K=1$, E1 poles are $0.27719,0.17756\pm0.41260i$.
The NTF has zeros $1,e^{\pm i\theta}$ and the held-input STF
has zeros $-1.12723,0.69533$. A common factor $z$ cancels
from the order-four augmented realization. A stable linearization
places no global bound on the hard-quantized loop.

## Isolated versus connected compensation

The optional `physical=True` experiment in [exact.py](../exact.py)
keeps all other E1 parameters fixed. Let $d_2$ switch at
$n+\delta$ and $d_3$ at $n+1$, following Figs. 3 and 5,
p. 2643. Keep $-a d_2$ for ordinary feedback. Replace the direct
summation by the additional input $-m(d_2-d_3)$ to $\dot x_3$.
The two holds are equal for the first $\delta$ clocks. Their
difference equals $y_n-y_{n-1}$ for the rest of the clock.
For an isolated integrator with $m=R/(1-\delta)$, the incremental
state $e$ obeys

$$
 e_{n+1}=e_n-R(y_n-y_{n-1}).
$$

If $e_0=-R y_{-1}$, then $e_n=-R y_{n-1}$ by induction. In
particular the half-period pulse needs a slope of $2R$ per clock
per unit transition under this normalization. The current scaling of
the two DACs relative to the mathematical differentiator in Fig. 4 is
unknown. The `half_area` and `reversed` entries are negative controls.

This equality applies at decisions. Between them the two waveforms
differ. In the connected realization the analog local feedback senses
the modified stage-3 trajectory. For an initial transition from zero
to one, its extra contribution to the next stage-3 sample is
$-m\sin(w(1-\delta))/w$, obtained by integrating the cosine response
of the resonator. The area formula returns in the limit $w\to0$.
For E1, direct subtraction and this fixed-coefficient substitution
differ by 0.0009264 on the first sample and by up to 0.1460 over
256 samples of the forced impulse. This illustrates sensitivity to
where the resonator senses the correction. The actual component ratios
and any retuning are unknown.

## Reproduction and numerical limits

From the repository root run

```sh
python exact.py
python -m unittest discover -s tests -p 'test_exact.py' -v
```

The JSON record uses decreasing powers for transfer polynomials.
Its `traces` rows contain $x_1,x_2,x_3,v,y$ at clock $n$,
starting at zero. The unit DAC pulse compares the negative of the
flash input with the recurrence for $(D-N)/N$. Nominal maximum
difference is $6.73\times10^{-12}$. The tests repeat the pulse
round trip for five delays and the half-clock hold comparison for
three designs. The latter uses a $10^{-9}$ absolute tolerance for
the large forced responses evaluated through two marginally stable
polynomial recursions. In an initial test harness the half-clock
numerator lacked the leading zero needed by the coefficient-array
convention of `lfilter`. Restoring its one-tick latency removed that
disagreement. The simulations and design equations were unchanged.

For one sensitivity check, `family` crosses three notch frequencies
(15.1, 15.492 and 15.9 MHz) with three Nyquist gains (11.5, 12.041 and
12.5 dB). These exploratory offsets span about a line width on the
logarithmic plot near the notch and half a decibel about the rounded
gain. Over these nine designs the **sampled** coefficient ranges,
rounded outward, are

| Coefficient | Minimum | Maximum |
|---|---:|---:|
| $a$ | 2.2465 | 2.3822 |
| $b$ | 1.5988 | 1.7609 |
| $c$ | 0.5713 | 0.6481 |
| $w^2$ | 0.02197 | 0.02437 |
| $R$ | 0.9342 | 0.9835 |

These are finite scenario ranges. They carry no statistical coverage
and place no bound on individual physical RC values. For example, a
diagonal change of state scale can vary individual gains without
altering the NTF. Under the assumed denominator family the continuous
620 MHz input aliases to 20 MHz with linearized gain from −73.83 to
−72.19 dB, nominal −72.98 dB. The p. 2644 simulation quotes −78 dB
relative to full scale. Its full-scale conditions, amplifier dynamics
and detailed gain choices are insufficient to establish equivalence
with this small-signal test.

A direct falsifier of E1's timing identity would be a forced pulse
mismatch above the declared tolerance after matching the sign, delay,
normalization and initial history. Hard decisions diverging after a
near-threshold sample require a trajectory check before any inference
about delay compensation.
