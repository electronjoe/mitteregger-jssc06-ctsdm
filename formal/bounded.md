# Which constant inputs can start from idle?

A smaller step can be harder on the flash. With direct compensation, **0.44**
gives $v_2\approx1.07590$ and crosses the limit. **0.45** gives
$v_2\approx0.80492$ and stays within the limit forever. The larger input
selects $5/15$ instead of $3/15$ at decision 1. The extra feedback arrives
in time for decision 2.

Start the three states and the previous DAC word at zero. Apply a constant
$u$ from time zero in units of the positive DAC endpoint. Decisions start
at $n=0$. Call a trajectory safe when $|v_n|\le16/15$ at every decision.
This is the [experiment's flash overload test](../docs/methods.md).
Selecting an outer code is allowed. The separate state guard at 32 plays
no part in the proof.

## Complete classification

For **direct compensation** the safe set is exactly the union of these
three intervals. Every other real DC input crosses the limit by $n=3$.

| Lower endpoint | Upper endpoint | Included ends |
|---:|---:|---|
| −0.599893867310 | −0.540506333745 | Lower only |
| −0.525246302874 | 0.437781051631 | Both |
| 0.447957182259 | 0.512875548891 | Both |

Each printed endpoint differs from its exact value by less than $10^{-12}$
in both models below. The table of boundary equations gives exact definitions.
The largest safe interval centered on zero has radius about 0.43778105.
The asymmetry starts at $v_0=0$, where the upper tie rule picks $+1/15$.

With **the direct term removed** every real DC input crosses by $n=12$,
the thirteenth decision. The bound is sharp. At $u=0.0985$ the first
overload is $v_{12}\approx2.146529408485$. The code numerators $15y_n$
through that decision are

```text
1, 1, 1, 3, 3, 1, -1, 1, 9, 5, -15, -13, 15
```

The outer code at $n=10$ is already present when $v_{10}\approx-1.05344$
is still within the limit. A first overload alone gives no conclusion
about later recovery or divergence.

## What the proof checks

Run from the repository root with the Python standard library.

```sh
python -m formal.bounded
python -m formal.bounded --exact
python -m unittest discover -s formal -p 'test_bounded.py' -v
```

[The checker](bounded.py) covers two closely related ideal models.

* In the **sampled model**, take $A$, $B=[U\;Y]$ and $C$ in
  [sampled.json](sampled.json) as exact decimal rationals. They are the
  unity-gain representation in [E1](../results/exact_baseline.json).
  The state $x$ includes the previous word as its fourth coordinate.
  Undo the substitution $y=Cx+e$ by setting $F=A-YC$.
  This preserves the decimal residuals. For example,
  $F_{1,4}=-0.499999999999999985$ with one-based indexing.
  `--exact` prints rational endpoints for this model.
* In the **continuous-time model**, use the decimal E1 generator in
  [ctsdm_bound.py](ctsdm_bound.py) with the main edge exactly at $T/2$.
  Its matrix exponential and integral enclosures supply $A,Y,C$ and the
  constant input column $U$. The latter is the first column of the
  unit-clock integral with a zero appended. The exact CT flow has
  $F_{1,4}=-1/2$. The checker takes the entrywise interval hull of both
  maps and verifies that the sense rows agree.

In either model the nonlinear recurrence is

$$
x_{n+1}=Fx_n+Uu+Yy_n,\qquad v_n=Rx_n,\qquad y_n=Q(v_n).
$$

Use $R=C$ for direct compensation and $R=(0,0,1,0)$ for removal.
Keep $F,U,Y$ fixed. For a safe decision the eligible bins for $15v_n$
are $[k-1,k+1)$ for odd $k$ from −15 to 15, with the final bin also
including 16. The selected word is $k/15$.

### Finite search over a continuum

For a fixed history $k_j=15y_j$ the next flash drive is affine in $u$.

$$
15v_n=s_n u+b_n,\qquad
s_n=15\sum_{i=0}^{n-1}RF^iU,\qquad
b_n=\sum_{j=0}^{n-1}RF^{n-1-j}Y k_j.
$$

At each decision the checker proves $s_n>0$, maps every bin boundary
$t$ to the cut $(t-b_n)/s_n$, and intersects each resulting interval
with the parent history's interval. The 16 bins cover the entire safe
range without overlap. Starting with all real inputs and $k_0=1$,
induction therefore gives all and only the surviving histories.

| Path | Decision indices | Surviving histories after each decision |
|---|---|---|
| Direct | 1–3 | 16, 43, 125 |
| Removed | 1–6 | 16, 27, 81, 172, 320, 234 |
| Removed | 7–12 | 127, 37, 29, 14, 17, 0 |

The exact rational cuts define the search order. All 1,020 direct cuts
and all 18,275 removal cuts have outward-rounded enclosures. Within each
search the checker verifies strict separation of adjacent cuts in sorted
order. Hence every interval comparison has the same result in the CT
model. A bin boundary shared by two neighbors uses the same cut. This
also preserves endpoint inclusion. An ambiguous comparison fails the check.
The removal witness lies strictly inside a surviving interval at $n=11$
even after enclosure.

For the direct model these six roots $u=(t-b_n)/s_n$ give the exact
endpoints using the appropriate model's matrices.

| Interval | End | $n$ | Earlier code numerators | $t$ |
|---|---|---:|---|---:|
| First | Lower | 3 | 1, −11, −15 | −16 |
| First | Upper | 1 | 1 | −10 |
| Middle | Lower | 2 | 1, −9 | −16 |
| Middle | Upper | 2 | 1, 3 | 16 |
| Last | Lower | 1 | 1 | 4 |
| Last | Upper | 2 | 1, 5 | 16 |

The first interval's upper end is excluded. Exactly there $15v_1=-10$
selects $k_1=-9$, leading to $15v_2<-16$.

### Why three decisions beyond startup suffice with compensation

Every survivor through $n=3$ has $|u|<0.6$. Suppose its first overload
were at $n\ge4$. For every earlier decision $|e_j|=|y_j-v_j|\le1/15$.
Using $R=C$ gives the exact identity

$$
v_n=u\sum_{i=0}^{n-1}CA^iU + \sum_{i=0}^{n-1}CA^iY e_{n-1-i}.
$$

Since $u$ stays constant, the checker sums the signed step coefficients
before taking the absolute value for $4\le n\le16$. The errors may vary
independently, so it sums absolute error coefficients through lag 15.
The remaining terms for either column $d\in\{U,Y\}$ satisfy

$$
\sum_{i=16}^{\infty}|CA^i d|
\le \frac{\rho}{1-\rho}\,\|d\|_\infty
\sum_{r=0}^{15}\|CA^r\|_1,\qquad
\rho=\|A^{16}\|_\infty<0.00008.
$$

This follows by grouping $i=16q+r$ and summing the geometric bound.
Including both tails, the step gain is below 1.07 and the error gain
below 4.5. Thus $|v_n|<0.6(1.07)+4.5/15=0.942<16/15$, a contradiction.
This argument covers every later decision without assumptions on error
statistics.

[Tests](test_bounded.py) replay exact endpoint ties, check the 125 surviving
histories and independently integrate both half-clock holds for the three
example inputs. The integration is a numerical cross-check. The proof
depends on the interval arithmetic and exhaustive search code. It covers
ideal DC startup, fixed nominal timing and upper ties. It establishes no
physical voltage range, state rail, spectral performance or measured
overload threshold for the chip.
