# Independent review before model comparison

Recorded 2026-12-12 UTC. I checked the printed pages of [Mitteregger et al., JSSC 41(12), 2641–2649](https://doi.org/10.1109/JSSC.2006.884332) and worked from them before reading project results. The proof and executable checks here use elementary convolution. They require neither project models nor a fitted NTF.

Run `python3 coupled_review.py` in the directory containing this note with standard Python 3.12.16. The script contains its test inputs. The synthetic gains and notch below are illustrative. They establish mathematical scope, without identifying chip parameters.

## Which coefficient becomes the direct path?

Use the positive magnitude subtracted at the quantizer. Time is in units of the original clock period. Let $v=z^{1/2}$ denote the forward shift on a half-period grid, $h=1/2$. On p. 2642 the two monic transfer functions before and after resampling have leading numerator coefficients $b$ and $b'$ respectively. The constant in the lower equation is

$$D=\lim_{v\to\infty} v H'(v)=b'.$$

This follows from polynomial degrees alone. Writing $H'(v)=v^{-1}(D+P_h(v))$, the first two Markov parameters are $D$ and the first nonzero impulse sample of the strictly proper $P_h$. For a ZOH conversion, a full-period impulse holds the input at one for **two** half periods. So the original first Markov parameter is

$$b=b'+\int_0^h p(t)\,dt,$$

where $p$ is the continuous impulse of the proper remainder after advancing. As an exact check take an original filter $1/s+1/s^2+1/s^3$. Integrating its impulse $1+t+t^2/2$ over one period gives $5/3$. The first half gives $31/48$, and the remaining half gives $49/48$. The synthetic case tests the indexing without rounding or a matrix logarithm.

The distinction survives the notch. For the ideal Fig. 1 signs the remainder can be written

$$P(s)=\frac{A+B s+C s^2}{s(s^2+w^2)},\qquad
p(t)=\frac{A(1-\cos wt)}{w^2}+\frac{B\sin wt}{w}+C\cos wt.$$

Here $w^2=k_{2i}k_{3i}k_{zfb}$, $A=k_{1fb}k_{1i}k_{2i}k_{3i}$, $B=k_{1fb}k_{1i}k_{4ff}k_{3i}$ and $C=k_{2fb}k_{3i}$ with positive gains. For $0<w<\pi$ on the principal branch, $b-b'\ge h C\cos(wh)>0$. The full-period and half-period coefficients therefore have different roles. No inference about the authors' implemented values is required.

## Can a physical DAC pair replace the direct term when the notch is connected?

Start with the isolated last integrator of Figs. 4–5, p. 2643. Write $r(t)$ for the unit-height NRZ hold of the decision codes delayed by half a period. The difference $r(t)-r(t-h)$ is zero on the first half of each period and equals $q_n-q_{n-1}$ on the second. A unit last integrator driven by that difference at gain $a$ has sample increment $ah(q_n-q_{n-1})$. Thus $a=D/h$ and initial contribution $Dq_{-1}$ give $Dq_n$ at decision $n+1$. An inconsistent start leaves a constant offset. The ordinary feedback $C r$ remains present separately. Converting this area into a physical DAC current requires the integrator and DAC scales. For example, taking a full-period denominator with unscaled unit-height half-period pulses would supply only half the required area.

Fig. 1 also returns the third state to the second integrator. Together with Fig. 3 this motivates a stronger test. With the coupling active, injection into the final stage has transfer $s/(s^2+w^2)$ absorbing the final gain in the normalized coefficients. A gain chosen solely from pulse area no longer ensures a vanishing tail. A constructive sufficient alternative preserves the **sampled feedback**. Hold $A$ fixed, remove the direct term, adjust $B$ and ordinary $C$, and add the paired DAC current. Its net change relative to $P$, before the common half-period delay, is

$$K(s)=\frac{\Delta B+(\Delta C+a)s-a s e^{-hs}}{s^2+w^2}.$$

Choose

$$a=\frac{Dw}{\sin(wh)},\qquad \Delta B=Dw^2,\qquad
\Delta C=-Dw\tan(wh/2).$$

The proof is a cancellation in time. On $t\ge0$ the undelayed terms give $a\cos(w(t-h))$ by the cosine subtraction formula. For $t\ge h$ the delayed term cancels this exactly. Consequently $K$ has impulse support $[0,h]$ with integral $a\sin(wh)/w=D$. At a decision instant this whole interval sees just one held code, so $(K*r)(n+1)=Dq_n$. Use zero prior histories and zero difference states, or initialize by propagating the same code prehistory. In the limit $w\to0$ only $a=D/h$ remains. The proof extends to pulse separations $h$ that finish by the next decision, with common delay $d$ satisfying $0\le d$ and $d+h\le1$.

The executable check uses the original three terms, integrating rectangular pulses against sine and cosine separately. It tests impulse, step, alternating extremes and 128 seeded odd 4-bit levels normalized by 15. The regression guard is $2\times10^{-11}$ absolute for 256 observations, including the post-record tail. I found a maximum error of $2.24\times10^{-13}$ over 96 checks. These are tests of the algebra under ideal forcing. They do not establish nonlinear stability, identical physical states or identical signal transfer. In particular, changing $B$ via $k_{4ff}$ also changes the input path.

**Strongest falsifier for a proposed replacement.** Force a single unit code. Check samples 1 and 2 and the tail with the actual notch connected. With $w=2\pi\cdot15.5/640$, $D=1$ and $h=d=1/2$, adjusting only $a$ to hit sample 1 leaves sample 2 at $-0.017325$ instead of zero. With both coefficient changes, sample 2 vanishes. The response at time 0.75 is still 0.499638, versus 1 for the ideal direct term. Reversing the sign of the delayed DAC or moving its edge by 0.01 period also fails the sampled test. These alternatives show why a step or the first decision alone is insufficient.

## Independent checks on interpretation

| Locator | Test and limit |
|---|---|
| pp. 2644–2645 | Overload shorts the second feedback capacitor. A simulation with ordinary quantizer clipping alone cannot test silicon recovery. Trim targets describe a circuit capability, not a measured coefficient distribution. |
| p. 2647, Figs. 15–16 | The Kaiser parameter is 17. Assuming the 40 MS/s output, neither 4 MHz in 32,768 samples nor 16 MHz in 2,097,152 is bin-centered. The 4 MHz fifth harmonic lands at Nyquist and its amplitude depends on phase. Higher harmonics can fold onto the fundamental or other harmonics. Explicit masks must prevent double counting. |
| pp. 2647–2648, Figs. 14 and 16 | From clock SSB phase-noise density to one sideband at the output, $20\log_{10}(16/640)+10\log_{10}(20)=-19.031$ dB. At the inferred 19.0735 Hz spacing it is $-19.237$ dB. A coherent-gain-normalized Kaiser bin requires the noise bandwidth correction. A power-conserving normalized spectrum uses bin spacing. The residual cannot separate window conventions, reference clock and ADC noise. |
| p. 2647, Fig. 17 | Use the positive-SNR criterion and distinguish the span shown from a peak-SNR extrapolation. An absolute input-level origin, overload crossing and mapping to internal DAC units require additional assumptions. |
| pp. 2644, 2648, Fig. 18 | A simulated 620 MHz interferer folding around 640 MHz is distinct from a measured 1–37 MHz sweep around the output Nyquist edge. At 40 MS/s compare a stopband frequency $f$ with its alias $40-f$ in MHz. |
| pp. 2647–2648, Table I and conclusion | Disjoint signal-relative noise and distortion powers imply 73.876 dB SNDR and 11.979 bits, consistent with integer reports. At 12 bits and 40 MS/s, 20 and 58 mW give 122.07 and 354.00 fJ/step. The four power entries sum to 54 mW. Nearest-mW rounding allows at most 2.5 mW combined discrepancy. Allocation of the balance, including reference circuitry and separate I/O supply accounting, is unspecified. |

### A bin normalization check

At 40 MS/s both nominal tones fall exactly 0.2 bins below the nearest integer. With the reported Kaiser parameter, the effect on the highest bin is about $-0.095$ dB for a coherent-gain normalization. A spectrum normalized so that summed one-sided power returns the signal power spreads the carrier over approximately 2.3712 equivalent bins, reducing the peak by another 3.75 dB. A plotted peak near $-3.85$ dB would be consistent with a full-scale tone. The vertical reference and exact source frequencies are uncertain.

The independent calculation uses a continuous Kaiser shape $I_0(\beta\sqrt{1-x^2})$ on $[-1,1]$. Its mean is $\sinh(\beta)/\beta$ and its mean square is $\sum_{k\ge0}\beta^{2k}/[(k!)^2(2k+1)]$ by integrating the squared power series. The Fourier amplitude at offset $u$ in bins follows by replacing $\beta$ in the mean formula with $\sqrt{\beta^2-\pi^2u^2}$. Convert from the symmetric grid length $N-1$ to DFT length $N$. I also checked finite sums with symmetric Kaiser weights at both lengths. They agree with the approximation to within $10^{-6}$ dB in this example. This calculation cannot identify the actual instrument normalization.

### Search scope

I checked subsequent corrections by searching the public DOI and the title with the lead surname, including *erratum*, *correction* and *corrigendum*. I found the [journal record](https://dblp.dagstuhl.de/db/journals/jssc/jssc41.html) and no matching correction. The publisher and Crossref records could not be inspected directly through this search route. This search is non-exhaustive. [US20070139240A1](https://patents.google.com/patent/US20070139240A1/en), claims 1–4 and Figs. 1–3, supports the timing and subtraction and allows separate weighting. It does not supply a measured implementation of the coefficients above.
