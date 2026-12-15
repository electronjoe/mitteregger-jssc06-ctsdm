# A conditional flash bound and a forced gain test

The new [five-state calculation](#primary-check-of-the-10-ps-settling-case) supplements the original disturbance bound. It closes the fixed 10 ps case in the main program.

[Local data and rerun commands](phase-iv-data.md) · [Phase IV results](phase-iv-results.md)

[Phase IV hypotheses](phase-iv-experiments.md#conditional-guarantees) · [Execution protocol](phase-iv-protocol.md) · [E1 generator](../formal/ctsdm_bound.py)

## Choices before calculation · 14 December 2026

Use the nominal retuned E1 pair, idle reset, no protection, fixed sample grid, DAC peak units and the complete 32-cell, 24-lag calculation in the specification. Also check 64 cells and a larger 0.006 state budget as a sensitivity test. Settle only the DAC3 copy through a unit-DC-gain pole, initially idle. Test 1 and 2 ps, also a 2 ps pure delay, numerically and by bounds where possible. Synthetic examples include zero input, a zero-phase 4 MHz tone, forced rails, every ordered transition, a 1/15 prehistory and deliberate sensor, word, reset and 0.005 state faults. Project the states as $(x_1,x_2,x_3)$ of the generator, removing $q x_1$ from a combined second coordinate if necessary. Read flash drive separately. Use the observed words to restart the reference each clock.

For gain identification use a forced step difference of $2/15$ from idle, zero analog input, both polarities, and pair minus direct signs. Plant $(\Delta B,G_2,G_3)$ at the exact tuned values times $(1.001,0.9995,1.00075)$. Score 3, 8 and 32 analog observations, reserve the next eight and compare a common test at decisions 33–40. Use absolute budgets $10^{-5}$ and $10^{-4}$ on the **normalized differences**, with exact centers and a deterministic error pattern. Include a 2 ps delayed copy followed by 1 ps exponential settling, separately fitting nominal timing, calibrated delay alone and both effects. Inject a single 0.001 error as a model check. No random seeds or fits to published performance.

The coordinator fixed an illustrative 1% limit on the **largest relative coefficient error** before these experiments. Check both recovery against the planted coefficients and deviation from the ideal tune. Also test a strict $10^{-5}$ normalized error on held-out predictions. These are separate engineering objectives. The branch-charge gate in the device study does not establish gain accuracy.

**Additional controls after the first trials.** The step runs reached the project’s sampled-state guard at decision 18. Keep the analytical 32-observation step result and stop the full-state check there. Test a single-clock difference followed by common alternating codes as a separate 40-clock experiment. Add a centroid-matched pure delay to challenge identification of the pole, a 10 ps pole to test the limits of the proof, a 5 ps aperture probe, and 2 ps main-edge motion. The first synthetic aperture pilot used the binary floating-point value 0.631, just above the exact decimal peak, so the checker correctly excluded it. Use the actual −4 dB amplitude in the 320-clock synthetic tone fixtures.

## What the checks establish

**The conditional bound holds.** At every decision the flash magnitude plus 0.004 is at most **1.058355944751**, leaving at least **0.008310721916** before $16/15$. This covers every allowed input and error sequence in the theorem below. The 4 MHz, −4 dB sine starting at zero is one such input.

**A 2 ps settling time can break a hypothesis without breaking the flash guarantee.** A forced rail change exceeds the 0.004 state budget. Keeping the pole in the mathematics still certifies the autonomous loop with that pole alone. A separate forced test shows how three readings can give a gain error near **17%** if the timing model is wrong. A fourth reading already exposes the inconsistency in this example.

These claims apply to models. The comparison with physical voltages requires the state mapping, timing and error limits to hold in that circuit, including the effect of hidden state. Finite traces can falsify those hypotheses. They cannot establish them uniformly.

### Replay

Run from the repository root with the [pinned environment](reproduction.md). The first line checks the all-time proof using only Python and the public repository. The second regenerates all three files using NumPy and SciPy for the finite cross-checks. The third verifies the local results.

~~~sh
python -m phase4.proof --theorem --check
python -m phase4.proof
python -m phase4.proof --check
~~~

| Computation | Evidence |
|---|---|
| [Interval proof](../phase4/proof.py) | [Bounds at 32 and 64 time cells](../results/phase4/proof.json) |
| [Trace tests](../phase4/proof_trace.py) | [Forced, autonomous and broken cases](phase-iv-data.md#proof-tracesjson) |
| [Joint gain calculation](../phase4/proof_gains.py) | [Trials, feasible witnesses and forecast intervals](phase-iv-data.md#proof-gainsjson) |

## Proof for an arbitrary bounded state error

Time is in units of $T=1562.5$ ps. Use the [nominal E1 pair](../formal/physical.md) in its three generator coordinates, with $P$ the first coefficient, $q$ the retuned feedforward, $r$ the effective ordinary slope and $J=G_3$. Write

$$
M=\begin{pmatrix}0&0&0\\P&0&-w^2\\q&1&0\end{pmatrix},
\quad h=(-1,0,-r)^T,\quad k_m=(-1,0,-r-J)^T.
$$

Within clock $n$, let $a$ change from $y_{n-1}$ to $y_n$ at $n+1/2$. The reference flow $f_n$ integrates

$$
x'=Mx+e_1 u+h y_{n-1}+k_m(a-y_{n-1}).
$$

Here $e_j$ is a coordinate unit vector. Require $X_0=0$, $y_{-1}=0$, $u(0)=0$, $|u|\le0.631$ and Lipschitz constant at most 0.0248 per clock. For the tone, $10^{-1/5}<0.631$ and $0.631\pi/80<0.0248$. There is no protection. At each integer decision, assume

$$
d_n=X_{n+1}-f_n(X_n),\quad \|d_n\|_\infty\le0.004,\qquad
v_n=X_{3,n}+b_n,\quad |b_n|\le0.001.
$$

Every word must be legal for the actual drive and an ordered flash whose midpoints can move independently by at most 0.004 each clock. Either tie is legal. Adjacent cuts remain ordered since $0.004<1/15$. At every decision before a hypothetical first $|v_n|+0.004\ge16/15$, we have

$$
|y_n-X_{3,n}|\le 1/15+0.004+0.001.
$$

For an interior word, the adjacent cuts give the bound. For $+1$ the lower cut is at least $14/15-0.004$ and the first-violation hypothesis gives the upper limit. The negative ray follows by sign reversal. This deals explicitly with saturation.

Let $F(t)=\exp(Mt)$ and $L(t)=\int_0^t F(s)\,ds$. With $C=(0,0,1,0)$, $B_s=(L(1/2)k_m,1)^T$ in stacked notation and $B_x$ its first three entries, define

$$
A=\begin{pmatrix}F(1)&L(1)h-B_x\\0&0\end{pmatrix}+B_s C,\quad
s=(w^2/P,\ r-qw^2/P,\ 1,\ 1)^T .
$$

Substitution gives $Cs=1$ and $As+(L(1)e_1,0)^T=s$. Center $(X_n,y_{n-1})^T$ at $s u(n)$ to obtain $z_n$. Variation of constants and integration of the almost-everywhere input derivative add the state disturbance to the [centered recurrence](../formal/continuous.md).

$$
z_{n+1}=Az_n+B_s(y_n-X_{3,n})
+\int_0^1[(L(t)e_1,0)^T-s]u'(n+1-t)\,dt+(d_n,0)^T .
$$

Defining the word error this way preserves the exact nonlinear decision. No independence, linearized quantizer or stochastic disturbance assumption enters. The sample is $v_n=u(n)+Cz_n+b_n$.

Put $a_i=CA^i$. The [integer interval arithmetic](../formal/ctsdm_bound.py) uses scale $10^{34}$, a degree-34 exponential with norm remainder and complete time cells for the continuous kernel. With $\rho=\|A^{24}\|_\infty\le0.000000156743$, grouping $i=24\ell+j$ gives

$$
\sum_{i\ge24}\|a_i\|_1\le
H=\frac{\rho}{1-\rho}\sum_{j=0}^{23}\|a_j\|_1
\le0.000001555932.
$$

For each vector enclosure $V$ use $\sum_{i<24}\sup_{v\in V}|a_i v|+H\sup_{v\in V}\|v\|_\infty$. For state error use just the first three absolute entries of each explicit row and the same full tail. The individual 32-cell upper limits are rounded upward.

| Contribution to $\lvert v_n\rvert+0.004$ | Gain bound | Contribution bound |
|---|---:|---:|
| Present input | 1 | 0.631000000000 |
| Prior decisions | 4.494634144948 | 0.322115447055 |
| Continuous slew | 2.669397071622 | 0.066201047377 |
| State discrepancy | 8.509862579968 | 0.034039450320 |
| Current sensing and clearance | 1 | 0.005000000000 |

Adding before rounding gives the stated strict bound. Since $z_0=0$, a first violation is impossible. The 64-cell bound is 1.057032778651. With a state budget of 0.006 the 32-cell bound becomes 1.075375669911 and leaves the question open. These are sufficient conditions on decision instants. The argument does not constrain excursions between samples or imply fidelity to the manufactured ADC.

## One hidden state changes the conclusion

Let DAC3 alone settle through a fixed unit-gain pole. On clock $n$ its actual command $p(t)$ obeys $\tau p'=y_{n-1}-p$, $p(0)=0$, with time constant $\tau$ in clocks. Its value is always a convex combination of the incoming value and the held command. Hence $p\in[-1,1]$ is invariant. Write $p_n=p(n)$.

The pole adds $J(p-y_{n-1})e_3$ to the state derivative. Since $F(t)e_3=(0,-w\sin wt,\cos wt)^T$, the one-clock discrepancy equals

$$
(d_n^{\rm pole},0)^T=J\tau V(p_n-p_{n+1}),\quad
V=\frac{\int_0^1(F(1-t)e_3,0)^T e^{-t/\tau}\,dt}{\tau(1-e^{-1/\tau})}.
$$

The fixed vector $V$ lies in $(0,[-w^2,0],[1-w^2/2,1],0)^T$. Thus $\|d_n^{\rm pole}\|_\infty\le2J\tau$. For the forced words $y_0=-1,y_1=+1$, the copy first changes at clock 1. At clock 2 the magnitude of its third-coordinate discrepancy is at least

$$
J\tau(2-\alpha)(1-\alpha)(1-w^2/2),\qquad
\alpha=e^{-1/\tau}\le(1+1/\tau+1/(2\tau^2))^{-1}.
$$

The lower bound at 2 ps is 0.004870379864, a direct falsifier of a uniform 0.004 state budget on this forced history.

In closed loop the pole discrepancies are differences of successive values of the same hidden state. Summing the convolution by parts and using $p_0=0$ bounds the flash contribution by

$$
J\tau\left(|a_0 V|+\sum_{i=0}^{23}|(a_i-a_{i+1})V|+2H\right)
\le J\tau\,5.572686104033 .
$$

The following 32-cell bounds retain the same sensor, cut and input assumptions. The last column also permits an arbitrary additive endpoint error of 0.004 per state **in addition** to the specified pole. That error cannot change the pole law.

| Pole | All-word state upper bound from pole alone | Flash plus clearance, pole alone | Flash plus clearance, with extra error |
|---|---:|---:|---:|
| 1 ps | 0.002463696848 | 1.031181199025 | 1.065220649345 |
| 2 ps | 0.004927393696 | 1.038045903618 | 1.072085353938, open |
| 10 ps | 0.024636968476 | 1.092963540367, open | 1.127002990687, open |

This argument needs a fixed pole, a known command history and exact edge timing for the copy. In particular an RMS jitter value is insufficient to bound the physical discrepancy on every clock.

## Falsifying the hypotheses on traces

Use `check_trace` in [proof_trace.py](../phase4/proof_trace.py) from a circuit adapter. Feed uninterrupted circuit states sampled on the **nominal** integer grid. Preserve the filter history in the circuit. Restart just the mathematical reference on each row, using the observed words. A sample taken later for the comparator belongs in `flash`, so its effect on sensing enters $b_n$. Edge delays, pulse tails and cross-boundary copied words enter $d_n$.

~~~python
from phase4.proof_trace import check_trace

report = check_trace(states, words, case_id="pair_corner_A", previous=0,
                     flash=flash, autonomous=True, amplitude="0.631",
                     frequency_mhz=4, dc=0, x_radius=0, v_radius=0)
~~~

* For $N$ clocks supply $N+1$ state triples in generator units and $N$ word **numerators** in $-15,-13,\ldots,15$. Idle history alone can be zero. Supply $N$ flash voltages for decisions $0,\ldots,N-1$. The final state completes the last discrepancy test. A previous word of $+1/15$ uses `previous=1`.
* The reference input is `dc` plus a zero-phase sine. The adapter supports 0 through 300 MHz. It propagates the sine by augmenting the generator, evaluating starting phase separately each clock via quadrant reduction and a Machin-series enclosure of $\pi$. Decimal strings give exact rational parameters. Binary readings are taken as recorded. The optional absolute radii apply to every observed value in their channel. A nonzero state radius can leave the exact initial reset unresolved. Use `None` for a missing value.
* `state`, `sensing`, `reset`, `word` and `clearance` give `status`, counts, `worst`, `first_outside` and `first_ambiguous`. Worst means first maximum displayed upper bound. Comparisons use unrounded intervals. Events name the clock, word, previous word, component and absolute bounds. Discrepancies include signed intervals. For word numerator $j$, the smallest required shift is the maximum of zero, $(j-1)/15-v$ and $v-(j+1)/15$. Omit the lower test at $-15$ and the upper test at $+15$. This tests consistency with some allowed shifts at that decision. `clearance` compares $|v|$ strictly to $16/15-0.004$.
* Overall `status` distinguishes `finite_pass`, `forced_only`, `outside_input_domain`, `inconclusive` and `rejected`. Missing observations or straddling intervals prevent a full pass. A resolved excess takes precedence. Forced records skip word legality and clearance. With no flash measurement they can test state discrepancies alone. A confirmed `contradiction_candidate` would require rechecking the proof and code immediately. That flag needs an in-domain autonomous record satisfying all hypotheses but violating the claimed clearance.

### Finite challenges

These are synthetic controls using piecewise SciPy matrix exponentials. The copy command before a delayed transition is the one retained from the preceding clock. The checker encloses the reference on the supplied readings. It does not certify the numerical integration producing them. Each ordered transition from $a$ to $b$ uses the three forced commands $(a,b,b)$ from idle, so the late change to $b$ is included.

| Single change | Ordered histories outside the state budget | Largest recorded discrepancy, upper |
|---|---:|---:|
| Ideal edges | 0/256 | 0.000000001 |
| 1 ps copy pole | 0/256 | 0.002435294 |
| 2 ps copy pole | 12/256 | 0.004870659 |
| Copy 2 ps late | 12/256 | 0.004870587 |
| Shared main edge 2 ps late | 168/256 | 0.013203616 |

The 320-clock autonomous −4 dB tone with the 2 ps pole passed, with a maximum discrepancy bounded by 0.001298843 on those readings. At a 2 ps sampling delay the largest $|b_n|$ was at most 0.000832551. At 5 ps the first miss came at clock 2 and the maximum reached about 0.002083. A further test added deterministic signed state, sensing and individual cut perturbations of magnitudes 0.00399, 0.00099 and 0.00399. Its largest required cut shift was about 0.003808 and its flash magnitude stayed below 0.823.

Adding exactly 0.005 to the first state on the first update was rejected. Other controls rejected an illegal rail word and a sensing error of 0.0011 at clock 4. Both $+1/15$ histories failed the reset condition even though their state discrepancies passed. A state enclosure spanning 0.0039 to 0.0041, a missing second coordinate and a missing autonomous flash remained inconclusive. The archived examples include the simulated words and selected rounded pre- and post-clock values.

## What a forced step can identify

Take two identical resets, force opposite steps from idle, and difference their **pair minus direct** analog readings. Divide by $2/15$. Four independent readout errors of magnitude $\eta$ can give $30\eta$ uncertainty in this normalized difference. For $\epsilon=10^{-5}$ this would require per-reading error at most $3.33\times10^{-7}$ under that worst-case accounting. Words alone do not supply these voltages.

Let $\gamma=(\Delta B,G_2,G_3)^T$, $k=\Delta B/w^2$ and $i=1,2,\ldots$. The [sampled oscillator](../formal/equivalence.md) gives $r_i=D+H_i\gamma$ with

$$
H_i=\left(\frac{\cos(w(i-1/2))-1}{w^2},
-\frac{\sin(w(i-1/2))}{w},\quad C_3(i-1-\delta)\right).
$$

Here $\delta$ is the added copy delay in clocks. For a copy with a unit-gain settling pole, $C_3(t)=0$ for $t\le0$. For $t>0$ integrate the command $1-e^{-s/\tau}$ against $\cos(w(t-s))$ from $s=0$ to $t$ to get

$$
C_3(t)=\frac{\sin(wt)}{w}
-\tau\,\frac{\cos(wt)+w\tau\sin(wt)-e^{-t/\tau}}{1+(w\tau)^2}.
$$

Use just the first term for $\tau=0$. We keep $w,D$ fixed at E1. Delay and settling values are supplied to each fit. Their identifiability is tested separately below.

### Conditioning and a sharp limit

At nominal timing, the first three differences obey

$$
r_3-2\cos(w)r_2+r_1=4\sin^2(w/2)(D-k).
$$

With independent absolute observation errors bounded by $\epsilon$, the sum of the absolute inversion weights is $\cot^2(w/2)$, between **172.255205968523 and 172.255205968524**. The sign pattern $(+,-,+)$ attains the bound. For any number of observations let the radius in a coordinate mean the largest change from the center under $\|H\Delta\gamma\|_\infty\le\epsilon$. Two feasible vectors for arbitrary noisy readings can differ by up to twice that radius. The table gives the centered radii divided by $\epsilon$, rounded for display. All three unknowns vary jointly.

| Step readings | $k$ | $\Delta B$ | $G_2$ | $G_3$ | Largest next-eight prediction radius |
|---:|---:|---:|---:|---:|---:|
| 3 | 172.255206 | 3.984588 | 2.497350 | 6.985057 | 137.500094 |
| 8 | 13.719827 | 0.317365 | 2.021941 | 3.215066 | 16.337449 |
| 32 | 1 exactly | 0.023132 | 2.001937 | 2.123116 | 1.342206 |

**Twenty-two consecutive readings are the first to attain unit radius for $k$.** A step perturbation has the form $-\Delta k+A\cos((i-1)w)+B\sin((i-1)w)$. For fixed $\Delta k$, $A,B$ can be set freely through $G_2,G_3$ because $\sin(w/2)>0$. Since $20w<\pi<21w<2\pi$, the three coefficients

$$
(\sin(10w),-\sin(21w),\sin(11w))
$$

are positive. Applied to decisions 1, 12 and 22 they cancel both oscillatory terms by the sine subtraction formula. Divide by their sum to recover the constant with no error amplification. A pure constant change of magnitude $\epsilon$ attains that radius. For $N\le21$ put $\phi=(N-1)w/2<\pi/2$. The perturbation $-1-\cos(\phi)/2+\cos((i-1)w-\phi)$ stays within unit magnitude on all $N$ rows but has a constant term of magnitude greater than one. The computed radius factor at 21 is 1.104950. This result concerns the ideal oscillator and a full step.

### Joint uncertainty and withheld readings

The planted vector is approximately $(0.022262490353,1.918240818418,1.926206734550)$. For each test intersect the slabs $|H_i\gamma-(r_i^{\rm obs}-D)|\le\epsilon$. Treat every feasible vector as possible. We use centers on a decimal grid of spacing $10^{-18}$ and verify their error below $10^{-16}$. The deterministic noisy cases add the repeating sequence $(9,-9,9,-4,7,0,-8,6)\epsilon/10$. Compare predictions with noiseless planted readings. The 1% gate applies to the largest relative coefficient error. The JSON also checks against the ideal tuned vector and gives separate forecast intervals for each held-out sample. At 32 fitted readings the next eight are the common holdout.

| Step readings | Worst gain error at $\epsilon=10^{-4}$, centered | At $10^{-5}$, centered | At $10^{-5}$, noisy | Worst next-eight error at $10^{-5}$, centered |
|---:|---:|---:|---:|---:|
| 3 | 1.78982% | 0.178982% | 0.340066% | 0.001375001 |
| 8 | 0.14256% | 0.014256% | 0.004810% | 0.000163374 |
| 32 | 0.01102% | 0.001102% | 0.000142% | 0.000013422 |

The centered 32-reading set passes the gain gate and misses the stricter $10^{-5}$ prediction gate. Perturbations can shrink the feasible set by pushing different observations toward opposite sides of their allowed intervals. One favorable noisy record gives no worst-case guarantee.

**A stopped step and a shorter excitation.** In both nominal and delayed full-state simulations the first sampled state above 32 occurs at decision 18, around 35.27. Only decisions 1–17 are compared on those runs. Longer step results use the analytical difference model, cross-checked through decision 40 by integrating the subtracted oscillator alone. For a separate test give opposite words for just one clock. Then give both histories the same alternating $+1/15,-1/15,\ldots$ words. The full-state sampled peak is about 5.329702 over 40 clocks. All three matrix checks agree with the corresponding analytical readings within $10^{-9}$ in normalized differences on the compared records.

For this pulse, keep the first row. Subsequently use $H_i-H_{i-1}$ and remove the constant $D$. After differencing, the three-reading radius factor for $k$ is $(1+\cot^2(w/2))/2=86.627603$. The 32-reading factor is 7.587665. At $\epsilon=10^{-5}$ the centered 32-reading pulse test bounds the largest relative gain error to 0.007884% but just misses the forecast gate at $1.00262\times10^{-5}$. The noisy pulse fixture passes at about $1.2170\times10^{-6}$. These are separate simulations of a different stimulus.

### Calibrated and omitted timing terms

The following step cases include both a 2 ps delay and a 1 ps pole in the data, with the noisy pattern and $\epsilon=10^{-5}$.

| Assumed copy | Worst relative error, 3 readings | 8 readings | 32 readings |
|---|---:|---:|---:|
| Nominal edge, no settling | 16.9844% | Empty | Empty |
| Delay only, 2 ps | 5.9014% | Empty | Empty |
| Delay 2 ps and pole 1 ps | 0.34122% | 0.004810% | 0.000141% |
| Pure delay 3 ps | 0.34122% | 0.004810% | 0.000142% |

With both effects ignored, the first four readings alone need $\epsilon\ge0.000473344726$. Correcting just the 2 ps delay still needs at least 0.000163535319. A deliberate 0.001 error in reading 4 of an otherwise centered ideal run needs at least 0.000125725667. For each, the alternating signed $3\times3$ minors of the first four rows form a left null vector. The absolute dot product with the observed right-hand side, divided by the sum of absolute weights, gives these lower bounds.

**Why the 3 ps fit survives.** The filtered command equals an average over exponential delays $Z$ of mean $\tau$ and variance $\tau^2$. Compare to the pure delay $\delta+\tau$. At decision 1 both copy responses vanish. At later decisions use $t=i-1-\delta\ge1-\delta$. For the unrestricted function $\sin(w(t-Z))/w$, Taylor expansion about the mean bounds the averaging error by $w\tau^2/2$. Zeroing the causal tail for $Z>t$ changes the result by at most $\mathbb E[(Z-t)_+]=\tau e^{-t/\tau}$. Thus the absolute difference between the two normalized readings is at most

$$
G_3\left(w\tau^2/2+\tau e^{-(1-\delta)/\tau}\right)
\le 0.000000060002
$$

for the planted gains **at every step decision**. The actual first 40 differences are bounded by 0.000000059999. Under the allowed errors these two timing models can remain indistinguishable. Branch-current measurements within a clock would be more informative.

### How to audit the gain intervals

The checker encloses each coefficient by rotations from short arguments and bounds the omitted exponential by $(1+t/(32\tau))^{-32}$. The first three slab equations give a verified nonzero determinant and a magnitude cap per gain by interval inversion. Round each row to an integer grid at scale $10^{34}$. Bound its possible projection error by the dot product of its coefficient radii and those caps.

Expand the slabs by that error for an outer polytope and shrink for an inner one. For each, enumerate every independent triple of active faces using integer determinants. Check all inequalities before accepting a vertex. Boundedness follows from the first three independent rows. A nonempty bounded polytope has a vertex. Inner vertices are also checked against the gain caps. Coordinate extrema and linear predictions follow from the vertices, preserving the correlations between gains. The upper limits use outer vertices. The lower limits use attainable inner points. Each nonempty trial also includes a decimal witness checked directly on all the original interval rows.

The proof relies on the stated physical equations, the analytical steps here, the interval routines and Python integer arithmetic. The floating-point matrix checks and trace challenges are separate finite evidence. This work does not demonstrate hidden-state bounds for an active-RC implementation, a calibrated chip or a statistical noise model.

### Primary check of the 10 ps settling case

The original conservative bound above treats settling as a free disturbance. The [updated primary checker](../phase4/proof.py) also retains a fifth state, the settled copy value. For time constant $\tau=10/1562.5$ clocks let $\alpha=\exp(-1/\tau)$, enclosed by $[0,2^{-150}]$. The new state at the next clock is $(1-\alpha)y_{n-1}+\alpha b_n$. The correction to the integrators is the impulse response to $b_n-y_{n-1}$ decaying over that clock. The two columns receive opposite signs. The fifth slew kernel is −1 because its constant-input equilibrium is the input. Only the first three coordinates receive the 0.004 disturbance.

The resulting [64-cell upper bound](../results/phase4/proof.json) is 1.059143327375 including sensing and threshold clearance. The [separate interval derivation](phase-iv-review-proof.md) gives a slightly tighter 1.059140 using different integration bounds. Both are below 16/15. No claim here covers arbitrary settling laws or a finite amplifier violating the state budget.
