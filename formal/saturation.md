# A bounded trajectory with infinitely many flash excursions

For the **3.68 MHz, −0.6 dB staircase at phase zero or π**, all three states stay bounded for all real time in both nominal E1 realizations. Every trajectory also has infinitely many decisions with $|v|>16/15$. The quantizer keeps selecting the outer word through each excursion. The feedback loop has no rescue switch in this model.

[Checker](saturation.py) · [Numerical record](../results/saturation.json) · [Tests](test_saturation.py) · [Archived phase runs](../results/ensemble_stops.csv)

| Exact CT model | Maximum of the three absolute states at decisions, upper bound | Same bound including time between decisions | $\lvert v\rvert$ at decisions, upper bound | Window with a mandatory excursion |
|---|---:|---:|---:|---|
| Direct summer | 4.250737 | 8.672540 | 3.289283 | $4200+4000k$ through $4743+4000k$ |
| Analytically retuned DAC pair | 3.276997 | 9.611105 | 3.276997 | $4200+4000k$ through $4646+4000k$ |

Each window includes both endpoints and applies for every integer $k\ge0$. The bounds are conservative. The enclosing sets repeat after 4,000 clocks. Whether any individual trajectory repeats remains open.

## Input, reset and scope

Use the [continuous-time E1 equations](continuous.md) with their exact decimal coefficients, nominal RC, ideal thresholds, a main edge at half a clock and a delayed pair edge on the next sampling boundary. Sample at integer times in units of the 640 MHz clock. The three states and the previous DAC word start at zero. Decision 0 precedes the first integration. Either nearest code is allowed at every tie. For $0\le t<1$ the input is

$$
u(n+t)=10^{-3/100}\min(n/4096,1)\sin(\omega(n+t)+\phi),
\qquad \omega=2\pi\,23/4000,\qquad \phi=2\pi i/64.
$$

Only the gain is held constant within a clock. Its first change is at 1, its last at 4096. The all-time result covers indices $i=0,32$. Negating every state, input and word takes one phase to the other, exchanging the two reset choices. All subsequent legal choices are also symmetric.

This leaves **62 of the 64 phases** undecided by this calculation. No neighborhood in frequency, level, timing, RC or comparator offset is certified here. Exact periodic forcing matters. The claims concern an ideal mathematical loop. They imply neither convergence nor an SNDR, physical voltage or hardware protection guarantee. No equivalence to a floating-point orbit is assumed.

## A late stop at a different level

At −0.4 dB, replace the factor $10^{-3/100}$ by $10^{-2/100}$. Take the direct model and choose the upper code at reset. A separate interval replay verifies the first post-update guard stop $\max_i |x_i|>32$.

| Phase index | First excursion, decision index | Excursions before stop | First stop, clock count | Largest absolute state at stop |
|---:|---:|---:|---:|---:|
| 2 | 3,603 | 112,579 | 1,258,781 | [35.088541, 35.088542] |
| 7 | 3,936 | 101,880 | 1,136,503 | [37.283042, 37.283043] |

The clock count starts at 1 after decision 0. Add one to the first-excursion index for comparison to the archive’s `first_over_clock`. Both rows agree with the archived counts. Crossing 32 ends the simulator record. It establishes neither mathematical divergence nor a physical rail crossing. For the matching phases at −0.6 dB, see the [separate controlled comparison](phase_controls.md). These levels do not locate a stability boundary.

## Recover the first state from the words

Write $j_n=15 y_n\in\{-15,-13,\ldots,15\}$, $p_n=j_{n-1}$ with $p_0=0$, $s_n=-\sum_{i<n}j_i$ and $P_n=\int_0^n u(t)\,dt$. The two half holds give exactly

$$
x_1(n)=P_n+(s_n+p_n/2)/15,
\qquad (s_{n+1},p_{n+1})=(s_n-j_n,j_n).
$$

Indeed, each earlier DAC word has acted for a full clock except the most recent one, which has acted for half a clock. For $n\ge4096$, $P_{n+4000}=P_n$ because 23 complete cycles of sine integrate to zero. The integral up to the end of the ramp remains in $P_n$. Resetting that integral at the start of the period would change the proof.

At a fixed clock and integer key $(s,p)$ only the two resonator coordinates $X=(x_2,x_3)$ need enclosure. Let $F=\exp M$, $L(t)=\int_0^t\exp(Mr)\,dr$, $H=L(1)h$ and $B=L(1/2)k$, with $M,h,k$ from [the CT model](ctsdm_bound.py). Let $U_n$ be the contribution of the sine alone over clock $n$ from zero initial state. For $i=2,3$ the update is

$$
x_i^+= F_{i2}x_2+F_{i3}x_3 + F_{i1}s/15
 +(H_i-B_i+F_{i1}/2)p/15 + B_i j/15
 + (U_{n,i}+F_{i1}P_n).
$$

The sampled sense is $v=x_3-dp/15$, with $d=0$ in the pair. The interior word $j$ is legal on $[(j-1)/15,(j+1)/15]$. The lower extreme extends to $-\infty$, the upper to $+\infty$. The closed intervals overlap at ties. In particular there is no branch rejection at $16/15$ in the boundedness proof.

## Enclose the exact flow

The checker appends two rotating sine and cosine coordinates to the three-state generator. Its exponential supplies both drive columns and the one-clock rotation. The phase table uses products of binary powers of that rotation. The initial phase uses the same exponential method for $\pi/32$. Machin’s formula $\pi=16\arctan(1/5)-4\arctan(1/239)$ and alternating remainders enclose π. Integer power comparisons enclose each amplitude.

The augmented series runs through degree 40 with infinity norm at most 3 and tail at most $2\cdot3^{41}/41!$. The ratio is below one half after the first omitted term. The [existing outward arithmetic and propagator](ctsdm_bound.py) supply the DAC columns. The checker accumulates $P_n$ from the first drive row for all 4,096 ramp clocks and one full period. It repeats only the post-ramp entries.

Each row coefficient, combined drive term, $P_n$ and $d$ has a fixed-point representative with checked error at most $1/D$, $D=30\cdot10^{16}$. Integer word and half-word fractions are exact on that grid. The one-row error budget in grid units for evaluating a point is

$$
32+32+65+1+1+1+2=134.
$$

The first five terms bound the magnitudes of $x_2,x_3,s/15,p/15,j/15$. The next term covers the combined drive. Two integer divisions each cost at most one unit. The checker verifies the state and word-sum budgets before use. Sensing costs at most two units for the coefficient and division. These numerical allowances enclose the real map, with no extra model perturbation.

## Startup through clock 4,174

At fixed words the free $X$ dynamics preserve $\|(x_2,w x_3)\|_2$, where $w^2=-M_{23}$ and $1/7\le w\le1$. Thus a point replay can increase a scaled error radius $r$ by just $2\cdot134$ grid units per step. The coordinate errors are at most $r$ and $7r$. This avoids wrapping the rotating error in a new axis-aligned box at every step. The same argument applies to the late-stop controls.

Both reset ties are replayed. From decision 1 the checker requires the entire sensed interval to lie strictly in one quantizer cell at every replayed decision. It also verifies the side of the excursion threshold and the guard at each clock. Any ambiguity stops certification.

| Model, phase zero | Reset word | First excursion index | Excursions in decisions 0–4173 | Entry slack, lower bound |
|---|---:|---:|---:|---:|
| Direct | −1/15 | 3,780 | 3 | 0.120823 |
| Direct | +1/15 | 3,953 | 4 | 0.148886 |
| Pair | −1/15 | 4,036 | 4 | 0.097708 |
| Pair | +1/15 | 3,692 | 4 | 0.146162 |

Choose a base near a rising zero crossing at clock 4,174. Use even $s$ from 380 through 398, odd $p$ from −7 through 7, and retain keys whose representative $P_{4174}+(s+p/2)/15$ lies in $[-0.08,0.28]$. For each of the 24 resulting keys take the closed rectangle $[-0.3,0]\times[-0.3,0.3]$ in $X$. The representative only selects a list of keys. Membership requires a matching key and containment of the entire replay box. All subsequent state bounds use the error allowance for $P_n$.

## Periodic containment with saturated feedback

For each key and legal word, intersect the current convex polygon with the corresponding horizontal strip enlarged by the sensing allowance. Retain each inside vertex and both integer brackets of each edge intersection with a strip boundary. These points enclose the intersection even when it degenerates to a point or segment. Apply the affine update, enclosing each image vertex with a square of radius 134 grid units. For each new key take the convex hull of all its image squares. This merge can add histories. It cannot delete any legal successor.

The checker verifies the state guard on every source polygon, includes both sides of every tie and requires a nonempty image. After 4,000 steps it checks key membership and strict inclusion of every returned vertex in its original rectangle. By convexity this covers each returned polygon.

| Model | Source polygons | Cell branches | Returning keys | Return slack, lower bound |
|---|---:|---:|---:|---:|
| Direct | 49,939 | 108,887 | 7 | 0.091374 |
| Pair | 49,749 | 108,485 | 7 | 0.028985 |

The startup box enters the base. The intermediate polygon families contain all successors and the last family returns inside the base. Periodicity of the input **and its accumulated integral** now allows induction over all periods.

For intersample bounds write $a,b,c$ for the decision bounds on the absolute states. On each clock take the three absolute suprema $Z_i$ and integrate from the nearer endpoint, at distance at most $1/2$. The derivative bounds yield

$$
Z_1\le a+1,\qquad
Z_2\le b+(|M_{21}|Z_1+w^2Z_3)/2,\qquad
Z_3\le c+(|M_{31}|Z_1+Z_2+|h_3|+2|k_3-h_3|)/2.
$$

Substitution gives a positive divisor $1-w^2/4$. The calculation uses the full DAC swings and applies through the switching instants by continuity of the states.

## Why another excursion is inevitable

This is a separate contradiction check. At clock 4,200 take the full family from the unconditional proof. Suppose every decision from then through a test window satisfies $|v|\le16/15$. Intersect with that additional closed strip before splitting into legal words. Keep distinct histories separate, even if their keys coincide. The extra strip is used **only** to refute an excursion-free path.

Represent each surviving branch by a polygon of centers plus a common error ball in the weighted norm used for startup. Start with radius zero. Enlarge the no-excursion strip and every word strip by $2+7r$ grid units. This retains the center of each eligible true state. Transform the clipped center vertices and take their hull within that branch, increasing $r$ by 268. For an interior point one may use the same convex combination of the images. The weighted norm bounds its rounding error by convexity, while the propagated old error preserves its norm.

For the direct model all branches are empty by decision 4,743 after 178,930 source polygons. For the pair they are empty by 4,646 after 81,564 polygons. Thus at least one strict excursion must occur in each indicated window. The windows recur by the already proved containment. The check gives no exact count or limiting rate.

## Reproduction and trust

From the repository root run

~~~sh
python -m unittest formal.test_saturation -v
python -m formal.saturation --check
~~~

Omit `--check` to regenerate the JSON instead of comparing it byte for byte. Its SHA-256 values identify the integer maps and drive tables. The tests derive separate switched matrix exponentials and a trigonometric sum for the staircase integral, check both reset choices and both outer rays, and challenge the guard, ties, rounding and containment. They need no saved results. Replaying the complete proof requires the second command.

The argument trusts the transcribed nominal equations, the interval routines shared with the CT proof, Python integer arithmetic, the polygon operations and the inductions above. The high-precision regressions are numerical checks. No proof assistant verifies this argument. The late-stop replay verifies two specific witnesses. The all-time proof on this page applies only to the two stated phases and their stated models. The [geometry audit](../review/saturation_geometry.py) checks successor inclusion and independently pulls the excursion test back through the relevant windows.
