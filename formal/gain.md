# A gain interval for the linearized loop

At nominal timing replace the quantizer by a **constant real gain** $K$. We can settle the whole positive axis for the frozen E1 sampled matrix, including gains between the points of a sweep. The characteristic roots are strictly inside the unit disk precisely on an open interval with endpoints approximately **0.446353974 and 1.333333333**. The corresponding gain changes from unity are −7.01 and +2.50 dB.

This supports the mechanism of conditional stability discussed on p. 2644. Actual saturation changes with the signal and its history. This calculation gives neither a trip amplitude nor a proof of operation after the chip shorts a capacitor. See [finite starts](../docs/ensemble.md) and [nonlinear guarantees](README.md).

## Two checks of the crossings

For the target transfer $N/D$ the return is $(D-N)/N$. The characteristic polynomial becomes $(1-K)N+KD$. Since $N(-1)/D(-1)=4$, its value at −1 is $(4-3K)D(-1)$ and a pole reaches −1 at **exactly 4/3**. This calculation uses the value at Nyquist. A peak of 4 elsewhere would not suffice.

[The exact-arithmetic check](gain.py) starts from the four-state [finite decimals](sampled.json), including the preceding code. Rounding makes the upper crossing differ from 4/3 by less than $10^{-12}$. In the nominal closed map, $B_e$ is the second column of $B$, multiplying the additive quantizer error. Substituting $e=(K-1)Cx$ gives $M=A+(K-1)B_e C$. Compute

$$
q(s) = \det((1+s)I-(1-s)M) = \sum_{i=0}^4 a_i s^i.
$$

The substitution $z=(1+s)/(1-s)$ takes the left half-plane to the unit disk. A zero leading coefficient corresponds to a pole at $z=-1$. Since $q(1)=16$, strict stability requires all coefficients positive. Each is affine in $K$. The constant term requires $K>0$, the leading term gives the upper endpoint, and the three others are positive at both ends.

For positive coefficients the quartic Routh–Hurwitz criterion reduces to

$$
H=a_3a_2a_1-a_4a_1^2-a_3^2a_0>0.
$$

This also gives $a_3a_2>a_4a_1$. The coefficients of $H$ in descending powers of $K$ have signs $+,+,-,-$. Descartes' rule gives exactly one positive root. Exact sign checks bracket it between two rationals $2^{-48}$ apart inside $(0,1)$. The coefficients of $H$ and the endpoints are [recorded](../results/gain.json). The script uses SymPy over the rationals and the two classical criteria above. This part has no Lean proof.

Run `python -m formal.gain` to print the certificate. [Regression tests](test_gain.py) also construct the closed map directly from the sampled continuous-time generator and check both sides of each crossing. The [retuning study](../docs/retune.md) locates crossings numerically for other filters. The certificate applies only to nominal E1.
