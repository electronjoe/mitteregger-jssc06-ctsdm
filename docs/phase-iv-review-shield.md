# Independent check of the C₂ switch results

**Prerequisites.** Run `make phase4-reproduce` first. The detailed tables used below are generated locally and omitted from Git. [Record guide](phase-iv-data.md)

[Local data and rerun commands](phase-iv-data.md) · [Phase IV results](phase-iv-results.md)

**The phase-55 crossing survives independent replay.** The paired E015 rule with the direct threshold copied unchanged first crossed 32 at 148,592 instead of 1,260,892. It returned at 148,601. All five original cases returned. The [matched flash test](../results/phase4/flash_outcomes.csv) avoided all 61 paired crossings. In the original test below, failure means crossing our chosen line. It does not establish physical failure or divergence.

Run the [review](../phase4/review_shield.py) on the regenerated results from the repository root.

~~~sh
python -m phase4.review_shield
~~~

It needs Python, NumPy and mpmath from the [pinned environment](../requirements.txt). The replay uses the decimal coefficients from [E1](../results/exact_baseline.json) and the same [stimulus and switch specification](phase-iv-experiments.md#overload-protection). The review had access to the results. It tests the implementation and the argument under shared assumptions.

## Reconstructing the crossings

For the retuned pair the following counts include the startup staircase. A trip is a decision index. A stop counts completed clocks. The guard precedes the decision at that boundary.

| Phase | OFF stop | First trip | E015 stop |
|---:|---:|---:|---:|
| 13 | 61,445 | 61,419 | 728,872 |
| 23 | 296,892 | 296,865 | 328,592 |
| 45 | 107,877 | 107,862 | 620,872 |
| 55 | 1,260,892 | 148,514 | 148,592 |
| 62 | 68,272 | 68,238 | 441,613 |

At phase 55 the third state moves from −4.028995 to −4.194387 at the first trip. Six trips and five releases precede the stop. The last valid sample is 31.541444 and the next state is 32.041366. These figures are numerical. The [separate enclosure](phase-iv-data.md#transfercsv) establishes the stops in the exact E1 model.

### Different propagation and decisions

Write the feedback term in $x_3'$ as $-g a+j b$ with $a$ the main word and $b$ its delayed copy. For a constant switch mode let $r,t$ be the two roots of $z^2+\lambda z+w^2=0$, with $\lambda=0$ or $16$. The scalar mode $m_r=x_2-t x_3$ satisfies

$$
m_r'=r m_r+(p-tq)x_1+t(g a-j b).
$$

Integrate both modes directly. The convolutions of a constant and a ramp over length $h$ are $J_r(h)=(e^{rh}-1)/r$ and $(J_r(h)-h)/r$. Add the response to the change in $a$ over the last half clock. For $x_1$ use the integrated sine and half of each word each clock. Use the complex exponentials at both signs of the input frequency for the two mode integrals. This approach propagates all three states without the production matrix exponential or cumulative word sum. It uses 65 decimal digits for the coefficients and 120 fractional bits on $15x$ for the recurrence. Binary search includes the upper code at each tie. Each closure affects the following flow. The first possible E015 release is four clocks later.

The same first-state balance explains the production shortcut. With integer word numerators $j_k$, initial numerator $j_{-1}$ and zero initial state,

$$
x_1(n)=\int_0^n u(t)\,dt-\frac{2\sum_{k=0}^{n-1} j_k-j_{n-1}+j_{-1}}{30}.
$$

The switch leaves both DAC timing and this identity intact. For the two remaining coordinates the same-word, same-schedule error energy has derivative $-2\lambda e_2^2$. The five coefficient errors cost at most $32+32+65+1+1$ grid units per row. With the drive and two divisions that gives 134. Increasing the energy norm radius by 268 therefore suffices. The signed remainder in the [C implementation](../phase4/transfer.c) costs less than one unit on division, including when the high part and remainder have opposite signs.

## What agreed and what changed

* The replay matched the signed word and flag hashes in [24 simulation records](phase-iv-data.md#shield_casescsv), including every available restoration tail. It covers OFF and E015 at −0.4 dB at direct phases 2, 7 and 55 and paired phases 2, 7, 13, 23, 42, 45, 55 and 62, plus E015 at −0.6 dB at direct phases 2 and 7. All start idle. The script also checks both clean recovery histories and the [threshold witnesses](../results/phase4/thresholds.json).
* All 256 [direct phase-2 E015 trace samples](phase-iv-data.md#shield_tracecsv) match in words and flags. The largest discrepancy across the three states and flash at integer instants is below $5.1\times10^{-12}$ versus a $10^{-9}$ check allowing for printed precision. Deliberately delaying closure by one clock changes flags first at 29,610 and words first at 29,612.
* Independent FFT bin sums matched all 16 [direct phase-2 and phase-7 gain and SNDR changes](../results/phase4/restore.json) within $10^{-7}$ dB, allowing for rounding. The worst loss was 0.816680 dB rounded up. This check shares the Kaiser window and spectral masks.
* A separate comparison of saved counters covers 150 direct switched records and 514 transfer records, including both extended runs. It exposed a project counting defect. An early version counted 86 trips during drive for paired phase 42. The corrected table separates 83 before restoration from three at offsets 8, 14 and 22 afterwards. Offset 26 is the last flagged decision. The first run of 24 clean decisions ends after 51 restored clocks. All compared counters now agree. Agreement of archived counters alone cannot certify word histories.

## A shorter sufficient prefix

The [24-decision test](phase-iv-detectors.md#a-stronger-result-after-restoration) is conservative. A separate interval bound gives **ten clean decisions** under the same nominal assumptions. Start with an open switch, no pending command, legal previous or idle word and each state magnitude at most 32. Assume peak at most 0.5 and Lipschitz constant at most 0.0181 per clock from that point onward. Decisions 0 through 9 must be reached without flash excursion or switch activity. The switch is disabled or uses E015.

| Bound at all decisions from 10 onward | Direct | Pair |
|---|---:|---:|
| Flash magnitude | 0.966838 | 0.980348 |
| Third-state magnitude | 2.016539 | 0.980348 |

The checker uses only the [outward scalar arithmetic](../formal/ctsdm_bound.py) from the earlier implementation. For constant DACs and zero input, solve $x_3''+w^2x_3=p(x_1(0)-at)-qa$ on each half. Recover $x_2$ from $x_3'$. The alternating series through degrees 20 and 21 for cosine and sine at $w/2$ each have error below $1/22!$. Apply the two halves to basis vectors with the current word equal to flash plus an additive error. This gives the centered recurrence matrix $A$ and error column $B$.

For the slew contribution let $s$ be the DC state per unit input including the previous word. The unit step response $l(t)$ in the open plant has first coordinate $t$ and last coordinate zero. For $0\le t\le1$, the sine and cosine remainders give

$$
|l_2(t)|\le pt^2/2+qw^2t^3/6,\qquad
|l_3(t)|\le qt^2/2+pt^3/6.
$$

Integrate these majorants to get $a_*=(1/2,p/6+qw^2/24,q/6+p/24,0)$. For any target row $C$, set $H_i=CA^i$. The integral of $|H_i(l(t)-s)|$ is bounded by $|H_i s|+|H_i|a_*$ with entrywise absolute values. For lags 24 and higher use the row-norm tail

$$
L=\frac{\rho}{1-\rho}\sum_{i=0}^{23}\|H_i\|_1,\qquad \rho=\|A^{24}\|_\infty<1.
$$

Multiply $L$ by $\|s\|_\infty+\|a_*\|_\infty$ for the slew kernel tail and by $\|B\|_\infty$ for the word kernel tail. Scale the full sums by 0.0181 and $1/15$ respectively. Add the DC term $|Cs|/2$. The initial state contributes just one row, bounded for every $n\ge10$ by

$$
(32+\|s\|_\infty/2)\max\left(L,\max_{10\le i<24}\|H_i\|_1\right).
$$

The resulting bounds exclude the first later guard crossing, excursion or closure. Applying this calculation from decision 9 leaves the flash estimate above $16/15$ on both topologies. The shortest sufficient prefix remains unknown. This is a computer-assisted inequality about sampled nominal dynamics. It gives no SNDR guarantee. The [failed polygon attempts](../results/phase4/induction.json) remain inconclusive under sustained high drive because an outer enclosure may contain unreachable points.
