# Independent review of the Phase IV bounds

**Prerequisites.** The interval and gain calculations run on a fresh checkout with the pinned packages. Comparing the detailed gain file additionally needs `python -m phase4.proof`. [Record guide](phase-iv-data.md)

[Local data and rerun commands](phase-iv-data.md) · [Phase IV results](phase-iv-results.md)

**Keeping the settled DAC value in the sampled state resolves three previously inconclusive cases.** The flash bound survives a fixed 2 ps or 10 ps copy pole together with 0.004 additional state error. This also covers 10 ps without extra error. A 2 ps pole still violates the original one-clock state budget on a forced transition. The choice of reference flow matters.

Run `python -m phase4.review_proof` from the repository root with the [pinned packages](../requirements.txt). The [review code](../phase4/review_proof.py) imports only the five E1 decimals from the [model](../formal/ctsdm_bound.py). It computes the bounds and solves the gain problems independently, then compares with the [trial archive](phase-iv-data.md#proof-gainsjson) if present. The review used the public equations and saw the [primary results](phase-iv-proof.md) before calculation.

## One more state for the copy pole

Use the retuned pair with idle reset, no protection, nominal sampling and feedback edges, clock units and DAC peak units. Let $a$ change from the previous word $y_-$ to the current word at half a clock. Use $q$ for the retuned feedforward and $L=r+G_2$ for the entire main slope. The third equation is

$$
x_3'=q x_1+x_2-L a+G_3 b,\qquad \tau b'=y_- - b,\qquad b(0)=0 .
$$

Here $b$ denotes the filtered copy. The sensor error is separate. During clock $n$, $b(n+t)-y_-=(b_n-y_-)e^{-t/\tau}$. Put $\alpha=e^{-1/\tau}$ and $b_{n+1}=\alpha b_n+(1-\alpha)y_-$. The free response to a unit third-state impulse is $(0,-w\sin(wt),\cos(wt))^T$. Integrating this at age $1-t$ against the decaying copy error gives an extra state increment $J(b_n-y_-)$, with $c=\cos w$, $s=\sin(w)/w$ and

$$
J=\frac{G_3\tau}{1+w^2\tau^2}
\begin{pmatrix}0\\-w^2[s-\tau(c-\alpha)]\\ c-\alpha+w^2\tau s\end{pmatrix}.
$$

The complex integral is $\tau(e^{iw}-\alpha)/(1+iw\tau)$. Take $-w$ times its imaginary part for the second coordinate and its real part for the third. The update vanishes for a settled word. Equivalently $b_n-y_-=-(b_{n+1}-b_n)/(1-\alpha)$, consistent with the primary variation bound. Numerical quadrature checks both signed entries to $10^{-13}$.

Keep $(x,y_-,b)$ and subtract its DC equilibrium times the current input $u(n)$. The equilibrium for unit drive is $S=(w^2/p,L-G_3-qw^2/p,1,1,1)^T$. The last entry follows because the filter has unit DC gain. Substitute $y_n=C(x,y_-,b)+e_n$ with $C$ selecting $x_3$. If $A,B$ denote the resulting sampled matrix and current-word column, the centered update is

$$
z_{n+1}=Az_n+B e_n+(d_n,0,0)+\int_0^1 R(t)u'(n+1-t)\,dt .
$$

Assume zero initial states and $u(0)=0$, peak at most 0.631, Lipschitz constant at most 0.0248 per clock and $\|d_n\|_\infty\le0.004$ **after accounting for this exact pole**. There is no disturbance in the two memory updates. Require $|v_n-x_{3,n}|\le0.001$ and legal codes with each cut allowed to move by 0.004 and either tie choice. Before a first $|v_n|+0.004\ge16/15$, adjacent cuts give $|e_n|\le 1/15+0.005$. On a rail use the last cut on one side and the assumed clearance on the other.

With $s_t=\sin(wt)/w$ and $h_t=(1-\cos(wt))/w^2$, integration of the free first column gives

$$
R(t)=(t,\;p h_t-q(t-s_t),\;q h_t+p(t-s_t)/w^2,\;0,\;0)^T-S .
$$

Every component is nondecreasing. The only delicate derivative is $s_t[p-qw\tan(wt/2)]$, nonnegative by the check at $t=1$. Thus endpoint intervals enclose each cell. Stack the first 32 rows $CA^i$ as $W$. For $H=|A^{32}|$ entrywise and $\rho=\|H\|_\infty<10^{-8}$, the sum of all omitted absolute entries is at most

$$
T=\frac{\sum_{ij}(|W|H)_{ij}}{1-\rho}.
$$

Indeed the subsequent blocks are bounded by $|W|H^k$ for $k\ge1$. Sum the absolute entries of $WB$, the first three columns of $W$, and the cell averages of $|WR|$ respectively. Add $T$ times the corresponding maximum forcing magnitude for each tail. Call these gains $g,d,s_u$. The first violation is impossible because $0.636+(1/15+0.005)g+0.004d+0.0248s_u$ has the following strict upper limits.

| Fixed copy model | Cells | Upper limit | Forced reversal, approximate absolute third-state error against ideal |
|---|---:|---:|---:|
| Ideal | 32 | 1.058351 | 0 |
| Ideal | 64 | 1.057030 | 0 |
| 1 ps | 64 | 1.057135 | 0.00243529 |
| 2 ps | 64 | 1.057262 | 0.00487066 |
| 10 ps | 64 | 1.059140 | 0.02435618 |

The reversal forces $y_0=-1,y_1=+1$. In clock 2, $b_2=-(1-\alpha)$ and the signed residual is $-(2-\alpha)J$. This falsifies a uniform bound of 0.004 against the ideal flow at 2 and 10 ps. It gives no autonomous overload witness. The calculation with 0.006 unstructured error and ideal edges stays inconclusive. The pole cases cover only the listed fixed parameters.

## Return to open operation

The [re-entry test](../phase4/reentry.py) has different hypotheses. Start after the final amplitude change with $|x_j(0)|\le32$, a legal prior word or idle and no pending action. Require **24 open, unmodified clocks** with $|v_n|\le16/15$ at decisions 0 through 23. For the sampled $x_3$ detector require that the prefix also passed the guard and left no closure pending. Use ideal direct or ideal pair dynamics, unshifted quantization, nominal edges, $|u|\le0.5$ and Lipschitz constant at most 0.0181 from the start of this prefix onward. The input may start at nonzero amplitude.

For each target row $F$, use the same construction with $F$ replacing $C$. The homogeneous contribution for every $n\ge24$ is bounded by

$$
(32+\|S\|_\infty/2)\max\left(T,\max_{24\le i<32}\|FA^i\|_1\right).
$$

Add $|FS|/2+g/15+0.0181s_u$. In the direct model $C$ subtracts $D y_-$ and $S_3=1+D$. Induction excludes a further excursion, guard stop or sampled $|x_3|>4.179$ trip. From clock 24 onward the sampled flash is strictly below **0.846406 direct** and **0.846992 pair** in magnitude. One clean sample would be insufficient. With $x=(0,2,0)$, idle word, zero input and an upper tie, both next flash values are about 1.835992.

For continuous peaks after clock 24 let $a_j$ bound the sampled magnitudes and $Z_j$ the one-clock suprema. The nearest endpoint gives $Z_1\le a_1+0.75$. Away from the middle edge the third-state curvature is bounded by $1.5q+pZ_1+w^2 Z_3$. The derivative jump is at most $2L$. Linear interpolation on a unit interval has error at most one eighth the maximum smooth curvature plus one quarter the jump, by the integrated and peak magnitudes of its Green function. Hence

$$
Z_3\le\frac{a_3+(1.5q+pZ_1)/8+L/2}{1-w^2/8},
\qquad Z_2\le a_2+(pZ_1+w^2 Z_3)/2 .
$$

All three continuous magnitudes stay below **2.973869 direct** and **3.372019 pair**. These limits exclude the first 24 clocks. They establish neither spectral quality nor recovery under continued switching.

## An exact radius and a numerical challenge

For $N$ ideal consecutive normalized step observations, the error response spans a constant $-\Delta k$ and two free harmonics at $w$. The two sine columns are shifted by half a clock and linearly independent. Reverse the observations and average with the original response. This preserves the constant and feasibility while eliminating the sine about the midpoint. For unit observation error the problem reduces to fitting $-\Delta k+a\cos\theta$ within $[-1,1]$, with $\theta=(i-(N+1)/2)w$.

For $3\le N\le21$, the smallest cosine is $m=\cos((N-1)w/2)>0$ and the largest is $M=1$ for odd $N$ or $\cos(w/2)$ for even $N$. The two endpoint inequalities give the exact centered radius

$$
\max|\Delta k|=\frac{M+m}{M-m},\qquad a=\frac{2}{M-m}\ \text{at the positive extremum}.
$$

For $N=3$ this yields $\cot^2(w/2)\approx172.255206$. At 22 the two cosine signs force radius at most one, attained by a constant. Adding rows preserves that value. This applies to the ideal full step. The full-state step simulation stops at decision 18, so the longer step calculation addresses the difference equations only.

The independent check used complex exponentials for the three response columns and SciPy HiGHS dual simplex for every $N=3,\ldots,32$ and all 32 gain trials. It first minimized the largest normalized residual, then optimized both signs of each gain and forecast over the joint feasible region. All six empty cases agreed. Across feasible trials the largest difference from the archived endpoints for the worst recovery, detuning and both eight-decision forecast errors was $9.92\times10^{-13}$, below the $10^{-9}$ comparison tolerance. The centered 32-reading pulse forecast misses $10^{-5}$ even though the gains pass. A pure 3 ps copy delay still fits the noisy 2 ps delay plus 1 ps pole fixture. Those observations cannot resolve the timing model.

The bounds trust the algebra and 50-decimal-place interval arithmetic in mpmath. Cosine and sinc use degree 34 with remainder in $[0,1/36!]$, and $0<\alpha<2^{-150}$ for these poles. Printed diagnostics use nearest floating-point values. The gain and quadrature checks use floating point, with primal, dual and objective residuals checked below $10^{-7}$ in scaled LP units. The original rational gain enclosures remain the evidence for strict gates. None of these model checks establishes the error budgets of a physical circuit.
