# Arbitrary held inputs for the ideal summer and tracking pair

At each clock the input may jump to **any real value within the peak bound** and remains constant until the next decision. Even the first hold may be nonzero. The following brackets apply separately to each exact rational sampled map and the corresponding continuous-time (CT) model with exact holds.

| Nominal E1 realization | Safe peak for all sequences | Bound on $\lvert v_n\rvert$ | Witness peak | First crossing | Lower bound on $v_n$ there | Gap |
|---|---:|---:|---:|---:|---:|---:|
| Direct correction, ideal summer | 0.254480 | 1.0666645926 | 0.254485 | 19 | 1.0666677139 | 0.000005 |
| Tracking DAC pair | 0.251520 | 1.0666628482 | 0.251521 | 22 | 1.0666675797 | 0.000001 |

Peak is relative to the DAC endpoint. We start with all three states zero and an idle previous word of zero. Decision 0 precedes the first hold. RC is nominal, the clock is 640 MHz, sampling is exact at integer times, the main edge is at half a clock and the paired copy changes at the next boundary. Thresholds are ideal, with no noise or timing motion. The all-time result allows either choice at a tie. Each witness uses upper ties and selects $+1/15$ at reset.

With upper ties, the supremum of safe amplitudes lies between the two listed peaks. These are bounds on **first flash overload** ($|v_n|>16/15$). A top or bottom code can occur while the flash stays in range. A crossing leaves the long-run behavior, state escape, spectra and any physical protection unresolved. The result does not cover intersample state limits, RC variation, other delays, arbitrary within-clock signals or hardware.

[Exact checks](held.py) · [Pair certificate](held_pair.json) · [Original direct certificate](invariant.py) · [Search](held_search.py) · [Tests](test_held.py) · [Full results and input sequences](../results/held.json)

## Reproduction

Run these commands from the repository root. Checking or rebuilding the record takes only standard Python. The tests and the optional search use the pinned dependencies.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m formal.held --check
python -m formal.held
python -m unittest discover -s formal -p 'test_held*.py'
python -m formal.held --search --output held-proposals.json
~~~

The default run writes `results/held.json`. The `--check` run compares it byte for byte. The `--search` run proposes both trees, their multipliers and both sequences from the map, amplitudes and horizons alone. It checks each proposal before writing the optional output, then reports equality with the archived proposals. The `tracking_pair` object in that output has the format of `formal/held_pair.json`. The direct tree expresses the original pivot chain as splits. Multiple optima can give different valid proposals. No optimizer runs during ordinary verification.

The following example tries another amplitude without altering the saved inputs.

~~~python
from dataclasses import replace
from fractions import Fraction
from formal import held
from formal.held_search import search

case = replace(held.PAIR, safe=Fraction('0.251500'))
proposal = search(case, held.sampled(case))
print(held.verify(case, proposal)['v_upper'])
~~~

The model fingerprint hashes the assumptions, rational map and interval endpoints of the CT generator, two DAC vectors and sense row in that order. A second digest identifies the complete certificate. Both use SHA-256 on compact, key-sorted JSON.

## From the two DAC edges to a held-input map

Let $a$ be the three analog states, $p$ the previous word, $y$ the new word, $x=(a,p)$, $v=Cx$ and $e=y-v$. Use $M,h,k,C$ from the [nominal CT equations](ctsdm_bound.py). For the tracking pair $C=(0,0,1,0)$ and the two feedback vectors differ. The old word drives the first half through $h$. On the second half the drive is $(h-k)p+ky$. The input acts through $b_0=(1,0,0)^T$ on both halves.

Write $F(t)=\exp(Mt)$ and $L(t)=\int_0^t F(s)\,ds$. With $t_y=L(1/2)k$, the held update is

$$
x^+ = A_*x+b_*u+d_*e,\qquad
A_*=\begin{pmatrix} F(1)&L(1)h-t_y\\0&0\end{pmatrix}+d_*C,\quad
b_*=\begin{pmatrix}L(1)b_0\\0\end{pmatrix},\quad d_*=\begin{pmatrix}t_y\\1\end{pmatrix}.
$$

The [direct map](sampled.json) retains its archived decimals. For the pair, both endpoints of every interval above must round to the same rational multiple of $10^{-16}$. This defines its sampled $A,b,d,C$. In particular, $Cb$ is $0.9553250917084888$ for the pair and $0.9442263859231769$ for the ideal summer. Feedback matching alone cannot justify sharing the input column.

For CT transfer, the checker separately composes two half holds. With $F=F(1/2)$, $L=L(1/2)$, $s=Lb_0$, $g=Lh$ and $t=Lk$, the analog part becomes

$$
F^2a+(Fg+g-t)p+ty+(Fs+s)u.
$$

The sense and word-memory rows must agree exactly. Over the entire sampled envelope described below, the maximum per-coordinate difference between this CT update and the sampled update is at most $8.25\times10^{-16}$ for the direct model and $1.17\times10^{-16}$ for the pair. Both fit the $10^{-10}$ disturbance budget. The comparison uses the actual state on each step. It does not assume that rounding preserves the trajectory's word sequence indefinitely. Both CT calculations reuse the [same interval arithmetic and Taylor bounds](ctsdm_bound.py).

## Why the tree covers every history

We use the [direct invariant's envelope and support inequality](invariant.md) with each model's own map. Write $D=[-1,1]^4$, $U$ for the safe peak, $\eta=10^{-10}$ and $\delta=10^{-8}$. Form

$$
G=b[-U,U]+d[-1/15,1/15]+\delta D,\qquad Z=\sum_{i=0}^{23}A^iG.
$$

The checker proves $A^{24}G+\eta D\subseteq\delta D$ by bounding all four coordinates. Until a first overload, $|e|\le1/15$, so every step from $Z$ remains in $Z$, including the step into a hypothetical first overload. This handles the entire history before any suffix.

For each group $Y$ of possible **normalized** words the equality $Cx+e=y$ gives the backward bound

$$
\ell x^+\le(\ell A-\mu C)x+\max_{y\in Y}\mu y
+U|\ell b|+|\ell d-\mu|/15+\eta\|\ell\|_1.
$$

Start at $\ell=C$. Accumulate the scalar terms using the proposed multipliers in units of $10^{-8}$, then add the remaining row's support on $Z$. If the backward walk reaches idle the final support is zero.

Read the integer word numerators newest first. At each matched `prefix`, the lower group contains all words at or below `through`. The upper group contains all words at or above `start`. Each intervening word requires its own child. After the paired prefix $(1,-11,-11)$ both $-3$ and $-1$ need a child. A single continuing pivot would leave one branch unchecked. The checker also bounds each prefix starting at idle using the lower group's multipliers with the last one removed. It rejects missing, duplicate or unreachable children. The direct tree has 12 nodes and depth 12. The paired tree has 9 nodes and depth 8.

All group and idle bounds lie strictly below $16/15$. Joint sign reversal is allowed by the symmetric relation with both choices at ties, giving the negative bound as well. Thus a first overload is impossible at the stated safe peak.

## How the proposals are found and checked

The linear program (LP) uses 24 blocks of independent envelope generators, followed by one block per suffix word with $\eta$ in place of $\delta$. Each block contains the input, error and four disturbance coordinates. The objective maximizes the final $v$. Earlier code constraints are equalities for the matched words, followed in backward order by the interval hull of a trial lower or upper group. The search shrinks the lower group and then the disjoint upper group until the floating objective is below $16/15-10^{-7}$. The remaining words determine the pivots. Differences of the inequality prices give candidate multipliers. The rational checker recomputes the backward bound without using any optimizer objective or tolerances.

The mixed-integer linear program (MILP) independently uses the open update $(A-dC)x+bu+dy$ from idle, with integer levels $15y=2i-15$ for $0\le i\le15$. It minimizes the peak over 19 or 22 holds, subject to the stated cap. At reset $i=8$. With $m=1/1{,}200{,}000$ in endpoint units, each later pre-crossing decision satisfies $|v-y|\le1/15-m$ and the final decision must have $v\ge16/15+m$. The search solves the proposed active equalities again over the rationals, rounds inputs to multiples of $10^{-10}$ and takes the final positive hold to the cap. The last change leaves all earlier decisions unchanged. These heuristics make no minimality claim. A failed optimization, a timeout or a failed exact inequality gives no certificate.

The verifier independently replays the rational recurrence and the CT half holds. For each proposed word $j/15$, both flash values, including the whole CT interval, must lie in $[(j-1)/15,(j+1)/15)$. This also excludes any earlier overload. Both final values must exceed $16/15$. The tests expand the paired dual objectives a second way using exact impulse columns and compare both witnesses with a freshly synthesized floating-point plant. The latter comparison is diagnostic. The negative tests break a multiplier, a branch, a word, an endpoint, the input or sense map and the paired pulse. Lowering the final paired hold by $2\times10^{-6}$ also removes the claimed crossing.
