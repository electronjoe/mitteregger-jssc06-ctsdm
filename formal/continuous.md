# A first-overload argument for continuous inputs

[Checker](ctsdm_bound.py) · [High-precision review](ct_review.md) · [Threshold uncertainty](smt.md) · [All results](README.md)

Suppose an overload occurs for the first time at decision $n$. Every earlier quantization error then has magnitude at most $1/15$. How large could the accumulated effect of **all** those errors be, even if their signs conspired to maximize the next flash input? We add that bound to the contributions of input slew and feedback timing. The total falls below the overload threshold, contradicting the premise.

## Assumptions and result

Start at zero, including the input and previous word. Normalize time to the 640 MHz period and voltage to the DAC endpoint. Allow any input of magnitude at most 0.64 with Lipschitz constant 0.026 per clock, so the slew limit applies even between decisions. A zero-phase 4 MHz sinusoid at −4 dB relative to the modeled peak has amplitude about 0.631 and maximum normalized slope about 0.02478. It qualifies. A 16 MHz tone at the same level does not.

At 4.013 MHz and −4 dB, the abrupt input starts at zero for phase indices 0 and 32 of 64. The 62 other starts and the staircase gain ramp are outside this theorem. RMS jitter alone gives no deterministic bound on every edge.

The main feedback edge may move independently on each cycle within ±2 ps of 781.25 ps. Sampling and the delayed copy stay fixed. Both models here use ideal thresholds. The [solver proof](smt.md) separately allows comparator shifts. We selected these limits to pose a test. They are neither optimized limits nor measured chip parameters.

| Upper bounds on magnitude | Direct | Retuned pair |
|---|---:|---:|
| Instantaneous input | 0.640000 | 0.640000 |
| Earlier quantization errors | 0.299643 | 0.299643 |
| Input slew | 0.068548 | 0.069405 |
| Main edge error | 0.017735 | 0.033234 |
| **Total before rounding individual terms** | **1.025925** | **1.042281** |

Each number is rounded upward. Both totals are strictly below $16/15$. The difference in the timing terms is a comparison of upper bounds. It does not establish which design performs better.

[Phase III](region.md) adds the missing staircase term. The [joint calculation](joint.md) separately treats RC, both edge errors and moving samples for continuous inputs.

## Keep the nonlinearity

Let $w_n=(x_1,x_2,x_3,y_{n-1})$ include the stored word. With $v_n=Cw_n$, write the exact decision as $y_n=v_n+e_n$. This identity gives the nominal sample map $A$ and error column $B$ in [kernels](ctsdm_bound.py). No distribution or independence is assigned to $e_n$.

Within a clock let $M$ be the three-state continuous generator, $b$ the first coordinate vector and $k$ the vector multiplying the newly switched word. Let $F(t)=\exp(Mt)$ and $L(t)=\int_0^t F(\tau)\,d\tau$. The DC reference $s$ satisfies $Cs=1$ and $As+(L(1)b,0)=s$ by direct substitution. Center the state at the present input, $z_n=w_n-su(n)$. Integration of the [switched equations](../engine.py) gives

$$
z_{n+1}=Az_n+B e_n+
\int_0^1 ((L(t)b,0)-s)u'(n+1-t)\,dt+
(y_n-y_{n-1})\int_{1/2}^{1/2-\epsilon_n}(F(t)k,0)\,dt .
$$

The last integral has oriented limits. It accounts for the entire shifted window, and $|y_n-y_{n-1}|\le2$. Lipschitz continuity allows the derivative in the first integral almost everywhere. The output is $u(n)+Cz_n$.

## Cover the infinite tail

Apply row $CA^i$ to each disturbance. For slew, integrate the maximum absolute projected kernel over each of 32 complete time intervals. For edge error, use the maximum over the entire allowed window. For each vector enclosure $V$, the code sums 24 explicit lag bounds and adds

$$
\sum_{i=24}^{\infty} \sup_{v\in V}|CA^i v|
\le \frac{\rho}{1-\rho}
\left(\sum_{r=0}^{23}\|CA^r\|_1\right)\sup_{v\in V}\|v\|_\infty,
\qquad \rho=\|A^{24}\|_\infty < 10^{-6}.
$$

This follows by grouping lags $24q+r$. The [checker](ctsdm_bound.py) encloses the matrix exponential and its integral using polynomials through degree 34 and a norm remainder. Every interval operation rounds outwards using integers. The [separate audit](ct_review.md) checks the derivation and tests the kernels with a second implementation. The all-time argument relies on the analytic derivation and Python enclosure code. The [Lean result](lean/Feedback.lean) concerns the feedback identity at nominal timing.
