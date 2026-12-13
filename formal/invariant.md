# How large can an arbitrary held input be?

For the **direct-compensation E1 model**, let the input change arbitrarily once per clock and stay constant until the next clock. Start with all states and the preceding DAC word zero. Use the nominal half-clock feedback delay. Unit amplitude is the assumed DAC endpoint.

| Peak input allowed | Result from idle |
|---|---|
| $0.254480$ | Every such sequence satisfies $\lvert v_n\rvert\le 1.0666645926<16/15$ at every decision, including either choice at a tie. |
| $0.254485$ | One 19-clock input gives $v_{19}\ge 1.0666677139>16/15$ with upper ties. All earlier decisions stay in range. |

This brackets the supremum of safe amplitudes for upper ties to **five millionths of the DAC endpoint**. The same bracket holds separately for the frozen sampled matrix and for exact flows of the reconstructed continuous-time equations with held inputs. The two proofs do not require the systems to agree on every code.

The input may jump on the very first clock. Abrupt reversals make this test demanding. A larger smooth tone can still be safe. Here overload means crossing the [model's flash limit](../docs/methods.md#delay-experiment). The last code is allowed. This crossing does not establish runaway or a physical rail voltage.

Run with standard Python 3.10 or newer from the repository root.

~~~sh
python formal/invariant.py
python -m unittest discover -s formal -p 'test_invariant.py' -v
~~~

[Proof checker and input sequence](invariant.py) · [Frozen sampled coefficients](sampled.json) · [Regression tests](test_invariant.py)

## Exact model and admissible transitions

Read the decimals for $A,B=[b\ d],C$ as rationals. They come from the linear section of the [E1 record](../results/exact_baseline.json) at unit quantizer gain. In the [sampled coordinates](../docs/derivation.md#event-model-and-transfer-functions), $x=(x_1,x_2,x_3,y_{\rm prev})$, $v=Cx$ and $y$ is a closest level in $\mathcal Y=\{-15,-13,\ldots,15\}/15$. Substitute $e=y-v$ exactly. The update is

$$
x^+=Ax+bu+de+\xi,\qquad |u|\le U=0.254480,\qquad
\|\xi\|_\infty\le\eta=10^{-10}.
$$

The sampled model has $\xi=0$. The extra allowance lets the same invariant cover the small discrepancy in the continuous-time flow. With $|v|\le16/15$, every actual code has $|e|\le 1/15$.

For a set $S$, let $T(S)$ contain all successors under the update with $x\in S$, $y=Cx+e\in\mathcal Y$ and $|e|\le1/15$. A state whose current flash input is outside the limit has no successor under this relation. To prevent a vacuous conclusion, we exhibit a set containing idle, prove **every** state in it satisfies the limit, and show that all its successors remain inside.

## A finite envelope for the infinite history

Let $D=[-1,1]^4$, $\delta=10^{-8}$ and

$$
W=b[-U,U]+d[-1/15,1/15],\qquad
G=W+\delta D,\qquad Z=\sum_{i=0}^{23}A^iG .
$$

Sums of sets are Minkowski sums. This zonotope is a sum of line segments. Its support in a row direction $\ell$ is the maximum of $\ell x$ over the set. Compute it by addition using

$$
h_G(\ell)=U|\ell b|+|\ell d|/15+\delta\|\ell\|_1,\qquad
h_Z(\ell)=\sum_{i=0}^{23}h_G(\ell A^i).
$$

The checker evaluates $h_G(\ell A^{24})$ on each coordinate row. The maximum is at most $9.4\times10^{-9}$, so $A^{24}G+\eta D\subseteq\delta D$ by symmetry. Shifting the sum gives $AZ+W+\eta D\subseteq Z$, hence $T(Z)\subseteq Z$. This finite inclusion accounts for the entire tail.

At clock boundaries the resulting bounds on $|x_1|,|x_2|,|x_3|$ are $0.9273501298$, $0.6577510806$ and $1.6493345353$. But $h_Z(C)>1.07933$ exceeds the flash limit. Allowing the error to vary freely at every clock loses too much information.

## Restore the most recent code constraints

Use the smaller inductive set

$$
\mathcal I=\left(\bigcup_{j=0}^{11}T^j(\{0\})\right)\cup T^{12}(Z).
$$

Idle belongs to $\mathcal I$. The successor operation distributes over unions. Since $0\in Z$ and $T(Z)\subseteq Z$, both $T^{12}(\{0\})$ and $T^{13}(Z)$ lie inside $T^{12}(Z)$. Thus $T(\mathcal I)\subseteq\mathcal I\subseteq Z$. We still need to show $\mathcal I$ is safe.

Work backwards from row $\ell=C$. For any rational multiplier $\mu$ and any group $Y\subseteq\mathcal Y$ of possible codes, the equation $Cx+e=y$ gives

$$
\ell x^+\le
(\ell A-\mu C)x+
\max_{y\in Y}\mu y+U|\ell b|+
|\ell d-\mu|/15+\eta\|\ell\|_1 .
$$

Accumulate the scalar terms and replace $\ell$ by $\ell A-\mu C$ at each step. After a suffix, the earlier state is in $Z$, so add $h_Z(\ell)$. If the history has ended at idle, add zero instead.

The checker covers all histories with 24 groups and 12 startup checks. The sequence of pivots, **newest code first**, in units of $1/15$, is

$$
(1,-11,-11,-3,9,9,7,-7,-11,-1,11,9).
$$

At each position, earlier positions in this list have matched exactly. One multiplier vector bounds every lower word and another bounds every higher word. Only equality continues to the next position. At the last position equality joins the lower group. If the matched history is too short to supply the next word, the startup check bounds that exact prefix from zero. No idle word is inserted into the 16-code alphabet.

For example, if the last code was negative, $\mu=0.28287560$ already gives $v_n\le 1.054532$. If the last code was at least $3/15$, $\mu=-0.38627003$ gives $v_n\le 1.030240$. Only $+1/15$ needs another split to bound a possible positive excursion. This keeps the check small even though there are $16^{12}$ possible word strings of length 12.

The largest upper bound is at most $1.0666645926$. Joint sign reversal of states, inputs, codes, errors and disturbances preserves the relation allowing either tie. It gives the lower bound as well. Consequently every actual quantizer decision is covered by $T$ on $\mathcal I$, completing induction.

## Continuous-time transfer and the upper witness

The [interval flow checker](ctsdm_bound.py) supplies the direct model matrix $M$, DAC forcing $h$ and rigorous enclosures of $F=\exp(M/2)$ and $L=\int_0^{1/2}\exp(Mt)\,dt$. Write $s=L(1,0,0)^T$ and $g=Lh$. A half hold updates the three analog states by $x_{\rm a}^+=Fx_{\rm a}+su+gy_{\rm held}$. Use the previous word first and the new word second. The two holds give

$$
A_*=\begin{pmatrix} F^2 & Fg\\ 0 & 0\end{pmatrix}+d_*C,\qquad
b_*=\begin{pmatrix}Fs+s\\0\end{pmatrix},\qquad
d_*=\begin{pmatrix}g\\1\end{pmatrix}.
$$

The sense row is checked equal to $C$. Using the coordinate radii of $Z$, the checker bounds

$$
\|(A_*-A)x+(b_*-b)u+(d_*-d)e\|_\infty
\le 8.25\times 10^{-16}<\eta
$$

throughout the envelope for admissible $u,e$. Thus each continuous-time step from $\mathcal I$ is included in the sampled relation. This is a local bound on each step from the **actual** current state. It needs no assumption about accumulated simulator roundoff.

The chronological integers in `WITNESS` are input levels in units of $10^{-10}$. The rational replay selects the closest code at each decision with upper ties. The continuous-time replay uses the two half holds directly. Before applying a word $j/15$ it verifies that the entire flash interval lies in $[(j-1)/15,(j+1)/15)$. The first tie is at zero and selects $+1/15$. Both checks verify a strict crossing after 19 holds. Reducing just the final input to $0.254480$ removes this crossing in the rational replay.

Linear programming suggested the multipliers. Mixed-integer optimization suggested the input sequence. Neither solver participates in verification. The argument trusts the stated model, the set inclusions and induction above, the Python checker and its rational and outward-rounded arithmetic. It covers the nominal direct path only. The retuned DAC pair has a [different signal response](equivalence.md#sufficiency-and-the-remaining-signal-error). This bracket makes no claim about that pair, intersample headroom, other edge timings, noise, performance or silicon.
