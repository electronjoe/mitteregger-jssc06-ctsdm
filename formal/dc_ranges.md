# Which DC steps stay in range, and what happens after an excursion?

At nominal RC, a step to **0.44** in the ideal summer crosses the flash
limit exactly once. The first four code numerators are 1, 3, 15 and 13.
The excursion occurs at decision 2. The flash is back in range at decision
3 and remains there for all time. Changing RC to either endpoint in this
study removes that excursion. With the tracking pair at +2% RC, even the
choice between 0.44 and 0.45 reverses which input overloads.

![All-time flash intervals and finite state-guard observations near both ends of the DC range](../figures/dc-sensitivity.png)

## All real DC inputs, six fixed models

Start all three states and the previous DAC word at zero. Hold the input
constant from time zero in units of DAC peak. At decision 0 the flash reads
zero and selects +1/15. Every subsequent decision uses the same nearest
level rule with upper ties, exact thresholds and saturation at ±1. The main
edge is at half a clock, the delayed copy changes at the next clock and
sampling is exact. An outer code is legal. Overload means $|v_n|>16/15$.

Each row below is an exhaustive classification for the frozen continuous
E1 generator at **one static RC ratio**. Every real input outside that
row's union overloads by decision 3. The rows say nothing about intermediate
RC values, another reset, a changing input, offset, jitter or hardware.

| Feedback | RC change | DC intervals with no overload at any decision |
|---|---:|---|
| Ideal summer | −2% | [−0.5780, −0.5158) ∪ [−0.5051, 0.4225] ∪ [0.4315, 0.4954] |
| Ideal summer | 0% | [−0.5999, −0.5405) ∪ [−0.5252, 0.4378] ∪ [0.4480, 0.5129] |
| Ideal summer | +2% | [−0.6158, −0.5897) ∪ [−0.5842, −0.5658) ∪ [−0.5458, 0.4534] ∪ [0.4647, 0.5307] |
| Tracking pair | −2% | [−0.5752, −0.5085) ∪ [−0.5025, 0.4190] ∪ [0.4279, 0.4917] |
| Tracking pair | 0% | [−0.5940, −0.5342) ∪ [−0.5197, 0.4332] ∪ [0.4428, 0.5075] |
| Tracking pair | +2% | [−0.6080, −0.5801) ∪ [−0.5769, −0.5606) ∪ [−0.5372, 0.4477] ∪ [0.4579, 0.5236] |

The decimals are rounded for display. Brackets include the **true**
endpoint and parentheses exclude it. For example, the first row ends
near 0.49535919, so the displayed 0.4954 itself is outside. Use
[`proof.classification`](../results/dc_ranges.json) for decisions near
a boundary. Each endpoint has two outward bounds, the inclusion flag,
the earlier word numerators and the threshold defining the exact root.
The 40 enclosures are each narrower than $10^{-18}$ in DAC units. That
precision describes the calculation. The nominal central upper limit
moves by about 0.0046 just by replacing the summer with the pair.

### Why the intervals are complete

The [checker](dc_ranges.py) applies [nominal retuning](continuous.md)
before the [RC change](../docs/rc.md). At reciprocal ratio $k$, it
multiplies $p,q,\omega^2,r,j$ by $k^3,k^2,k^2,k,k$ respectively.
The direct subtraction coefficient stays fixed. For the pair it is zero.
There is no retuning after the change. This uses the tracking correction
current, excluding the alternative with its amplitude held fixed.

Write $x=(x_1,x_2,x_3,y_{n-1})$ at a decision. For the three analog states
let $M$ be the scaled generator, $h=(-1,0,-r)^T$, $a=(-1,0,-r-j)^T$ and
$L(t)=\int_0^t\exp(Ms)\,ds$. The input column $U$ is the first column
of $L(1)$ with zero appended. The feedback column $Y$ is $L(1/2)a$ with
one appended. The upper three rows of $F$ are $\exp(M)$ followed by the
column $L(1)h-L(1/2)a$. The last row is zero. The resulting equations are

$$
x_{n+1}=Fx_n+Uu+Yy_n,\qquad v_n=Cx_n,\qquad C=(0,0,1,-d).
$$

The map comes from integrating each model's input and DAC holds. Matching
the two nominal feedback responses alone would not give the input column.

For a fixed prefix $b_j=15y_j$ the next drive is affine in DC input
as in the [direct derivation](bounded.md). A threshold $15v_n=t$ gives

$$
u=\frac{t-\sum_{j=0}^{n-1}CF^{n-1-j}Yb_j}
         {15\sum_{i=0}^{n-1}CF^i U}.
$$

The checker proves the denominator positive and encloses each cut with
outward rounding. For each odd numerator $b$ it intersects the parent's
span with the preimage of $[b-1,b+1)$, also including 16 in the last bin.
These bins cover exactly the in-range decisions. Lower enclosure bounds
serve as sorting keys only. Every distinct pair of adjacent cuts must
have disjoint ordered enclosures before the checker accepts the result.
A shared cut has a single key. This gives exact comparisons and preserves
upper ties through all three subdivisions.

Set $A=F+YC$ and $e_n=y_n-v_n$. The exact recurrence now reads
$x_{n+1}=Ax_n+Uu+Ye_n$. For $n\ge4$, let $S$ bound the absolute signed
step sum through lag $n-1$, and $G$ bound the absolute impulse sum for
the error column. Both use the [16-lag geometric tail](bounded.md) with
the sense row of the actual model. A first overload would require
$|v_n|>16/15$, yet all earlier errors are at most $1/15$ in magnitude
and $|v_n|\le S|u|+G/15$. Every survivor satisfies the stricter bounds
below. The last column uses unrounded inputs and gains.

| Feedback | RC change | Surviving prefixes at 1, 2, 3 | $S$ upper | $G$ upper | Absolute flash upper bound from 4 |
|---|---:|---|---:|---:|---:|
| Ideal summer | −2% | 16, 47, 130 | 1.015778 | 4.823691 | 0.908653 |
| Ideal summer | 0% | 16, 43, 125 | 1.067459 | 4.495741 | 0.940078 |
| Ideal summer | +2% | 16, 41, 124 | 1.146015 | 4.213495 | 0.986633 |
| Tracking pair | −2% | 16, 48, 128 | 1.023957 | 4.661674 | 0.899753 |
| Tracking pair | 0% | 16, 44, 127 | 1.067810 | 4.496596 | 0.934098 |
| Tracking pair | +2% | 16, 41, 122 | 1.110406 | 4.330396 | 0.963813 |

## A separate recovery proof for 0.44

For the nominal summer, the checker uses an enclosure covering both
the continuous flow and the exact decimals in [sampled.json](sampled.json).
The trajectory starts at idle with the same clock and quantizer rules.
The check retains the saturated top cell at decision 2 without truncating
its input. These values are rounded.

| Decision | Flash input | Code numerator | Absolute error, upper bound |
|---:|---:|---:|---:|
| 0 | 0 | 1 | 0.066667 |
| 1 | 0.259153 | 3 | 0.059154 |
| 2 | 1.075904 | 15 | 0.075904 |
| 3 | 0.828467 | 13 | 0.038200 |

All four errors have magnitude below 0.076, including the error at the
excursion. Suppose the same holds up to decision $n-1$, with $n\ge4$.
The nominal gains for both maps give

$$
|v_n| < 0.44\times1.07 + 0.076\times4.5 = 0.8128 < 16/15.
$$

The new error is at most $1/15<0.076$, closing the induction. Recovery
here means permanent return to the flash range. The proof gives no
equivalence of later codes or spectra, no convergence result and no
physical protection guarantee.

## State stops on the grid

The [binary64 simulator](../engine.py) uses the same intended models,
starts and timing for 4,001 DC values $i/2000$ from −1 to +1 per row.
It stops after a clock if any absolute state exceeds 32. Otherwise it
runs 50,000 clocks. The model has no protection switch in this experiment.
The overload status agreed with the continuum result at all 24,006
points. The table gives the nearest stopped points moving outward from
zero and counts **all** completed groups, including isolated points.

| Feedback | RC change | First stop on negative side | First stop on positive side | Completed groups | Completed | Overloaded and completed |
|---|---:|---:|---:|---:|---:|---:|
| Ideal summer | −2% | −0.7210 | 0.6660 | 13 | 2,801 | 695 |
| Ideal summer | 0% | −0.7395 | 0.6720 | 5 | 2,849 | 675 |
| Ideal summer | +2% | −0.7465 | 0.6795 | 12 | 2,907 | 688 |
| Tracking pair | −2% | −0.7165 | 0.6435 | 18 | 2,797 | 693 |
| Tracking pair | 0% | −0.7350 | 0.6675 | 6 | 2,829 | 674 |
| Tracking pair | +2% | −0.6980 | 0.6750 | 10 | 2,882 | 693 |

For the nominal summer the input 0.6715 first overloaded at decision 2,
last overloaded at 12 and completed. At 0.6720 those indices were 2
and 52, and the guard stopped the run after clock 53. At 0.6725 the
run completed again. This sequence rules out treating the nearest stop as
a monotone cutoff for the grid. Neither the intervening inputs nor later
times are certified by this observation.

The [record](../results/dc_ranges.json) separates `proof` from
`observations`. Every maximal group of consecutive grid points with
the same stop status is in `guard_runs`. The corresponding groups for
flash overload are in `overload_runs`. Each `event` flag indicates
whether the event occurred. Both endpoints retain the first and last
observed zero-based overload indices, overload count and elapsed clocks
at a stop. A missing event is encoded as `null`. Last overload means
last **observed** before stopping or the horizon. Floating trajectories
may depend on arithmetic and platform.

## Replay

From the repository root with the pinned dependencies, run the checks
without a prior simulation, compare the saved mathematical record, or
rebuild the entire record and figure.

```sh
python -m unittest discover -s formal -p 'test_dc_ranges.py' -v
python -m formal.dc_ranges --check
make .build/kernel.so
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLBACKEND=Agg python -m formal.dc_ranges
```

The [tests](test_dc_ranges.py) use a second calculation with
`mpmath.iv` and $M^3=-\omega^2M$ to integrate the two half-clock holds.
They check all 40 boundary equations and replay the 0.44 continuous
trajectory and a 20-lag tail. An exact sampled replay also checks the
prefix. These are internal checks sharing the nominal input decimals,
clock conventions and induction argument. The proof uses the repository's
integer interval arithmetic and trusts its implementation. Negative
controls include an incorrect word, a cap too small for the excursion,
a cap too large to close induction, unresolved cut order, a grid point
inside an endpoint enclosure and a changed inclusion flag.
