# A sampled invariant with moving flash thresholds

For the [two ideal continuous-time models](ctsdm_bound.py), every decision stays inside the nominal window even if **each of the 15 comparator thresholds shifts by up to 0.004** in normalized units. Each shift can change at every decision. Either neighbor is legal at a tie. The 16 DAC levels stay fixed. The table rounds each bound up to six decimal places.

| Feedback | Allowed shift $\eta$ | Bound on $\lvert v_n\rvert$ | Bound on $\lvert v_n\rvert+\eta$ |
|---|---:|---:|---:|
| Direct | 0 | 1.025925 | 1.025925 |
| Retuned pair | 0 | 1.042281 | 1.042281 |
| Direct | 0.004 | 1.043903 | 1.047903 |
| Retuned pair | 0.004 | 1.060260 | 1.064260 |

All four rightmost entries are strictly below $16/15$. The last column adds only the indicated modeled allowance. The shifted rows cover at most 0.03 LSB per comparator. A decision at either outer code is allowed.

The input and three continuous states start at zero with previous code zero. In units of a 640 MHz period, require a continuous input of magnitude at most 0.64 and Lipschitz constant at most 0.026. The shared main feedback edge can move by up to 2 ps from half a period on every cycle. Sampling and the delayed DAC edge are exact. The shifts and timing bounds are hypotheses chosen for this test. They give no measured tolerance for the chip.

One modeled step is 2/15. Our 0.004 allowance is 0.03 LSB. Under this normalization, the [post-trim design bound](../data/claims.csv) below 0.25 LSB (p. 2645, §III.A.3) suggests testing a closed radius of 1/30. It supplies neither a measured distribution nor a calibration of this model. The strip and [impulse-sum](continuous.md) arguments share the same interval kernels and similar worst-case sums. Solver agreement does not independently verify the physical equations or those kernels.

See [larger-shift strip examples](region.md) and the [separate quarter-step proof](offsets.md) for the two different flash criteria.

## Replay

From the repository root, with `z3-solver==4.13.3.0` installed, run

```sh
python -m formal.smt
python -m unittest discover -s formal -p test_smt.py -v
```

For a second run using only the Z3 command-line program after export, use

```sh
mkdir -p .build
python -m formal.smt --smt2 .build/ct-flash.smt2
z3 .build/ct-flash.smt2 | sort | uniq -c
```

The [generator](smt.py) checks every result individually. The script contains 120 expected `unsat` results and 64 expected `sat` results. Each query uses quantifier-free linear real arithmetic with exact rationals. A comment before each query identifies the model, shift, obligation and expected result.

## What the solver checks

Write $z=w-su$ as in [the sampled equations](ctsdm_bound.py), so $v=u+Cz$ and the previous code is $p=u+z_4$. A strip means a pair of parallel linear inequalities. The invariant is

$$
|u|\le 0.64,\qquad |u+z_4|\le 1,\qquad
|H_i z|\le b_i\quad(0\le i<24).
$$

The first normal is $H_0=C$. The remaining normals are rational midpoints of successive interval products $H_i A$. The code proposes radii backwards, budgeting for the discrepancy between each product and the next normal. The last step uses zero as its next normal. **All 24 strips hold at every decision.** Preservation for one arbitrary step yields the bound indefinitely by induction.

For each model and shift, Z3 rules out six kinds of violation.

1. Reset outside the invariant.
2. An invariant state with $\lVert z\rVert_\infty>16$. This coarse auxiliary bound controls coefficient uncertainty.
3. An invariant state with $|v|>0.64+b_0$ or $|v|+\eta\ge16/15$.
4. Disordered thresholds when threshold $j$ lies within $\eta$ of $(2j-16)/15$ for $1\le j\le15$.
5. A real input outside every flash cell. The two outer cells extend to infinity.
6. A legal choice $y=(2i-15)/15$ violating $|y|\le1$, $|e|=|y-v|\le1/15+\eta$ or $|y-p|\le2$.

Then 24 more queries rule out a violation of either side of each strip at the next decision. For each $H_i$, the solver checks the projected transition

$$
H_i z^+ = a_i z + c_i e + r_i + l_i + d_i .
$$

Here $a_i,c_i$ are the midpoints of the interval enclosures of $H_i A,H_i B$. With $E=1/15+\eta$, the allowed magnitude of $r_i$ is 16 times the sum of the four coefficient half-widths in $H_i A$ plus $E$ times the half-width in $H_i B$. This covers the enclosure widths for the specified model coefficients and all states and errors allowed by the previous lemmas.

The slew and edge contributions obey

$$
|l_i|\le\frac{0.026}{32}\sum_{m=1}^{32}\operatorname{mag}(H_iR_m),\qquad
|d_i|\le\frac{2}{1562.5}|y-p|\operatorname{mag}(H_iK).
$$

Here $R_m$ encloses the input derivative kernel over a full subinterval, $K$ encloses the edge kernel over the whole allowed timing range and $\operatorname{mag}$ is the largest absolute endpoint. Each query admits arbitrary errors and jumps within the proved bounds. It uses only the state cap and the next strip, dropping even that strip for the last row. Thus the queries cover a larger set than the physical transitions. The next input obeys its assumed bound, and $u^+ + z_4^+=y$ by the definition of the stored code. This closes the invariant.

## Controls and trust boundary

For each configuration, 16 additional queries require a witness for every code in the invariant. Such witnesses need not occur on a trajectory from reset. The [tests](test_smt.py) also check all ties and both unbounded cells. Increasing the retuned threshold allowance to 0.01 defeats the overload check for this candidate invariant. Halving the first direct strip breaks its preservation check. These are failures of the proposed certificates and do not demonstrate a physical overload.

Z3 checks the encoded implications. The continuous-to-sampled derivation, interval kernels, projection and disturbance bounds, Python translation, logic connecting the lemmas, and solver implementation remain trusted. The method shares the kernel enclosures with the geometric-tail calculation but uses a separate induction argument. It gives no guarantee for floating-point trajectories, intersample voltage headroom, noise, distortion or measured performance.

## Cross-solver check

The [replay script](replay.py) parses each generated SMT-LIB obligation afresh with cvc5 1.3.1. It enables internal proof and model checks. For the four configurations, both Z3 and cvc5 report 120 unsatisfiable violation queries and 64 satisfiable cell queries. A satisfiable cell query shows that a code is possible within the invariant. It need not be reachable from reset. Replaying in a different solver tests solver agreement. Both solvers still rely on the same encoding.
