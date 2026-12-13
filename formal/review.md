# Independent checks of the sampled results

The alternative calculations in [test_review.py](test_review.py) use the same public coefficients. They check different derivations of the most sensitive steps. Run from the repository root with SymPy installed.

```sh
python -m unittest discover -s formal -p 'test_review.py' -v
```

## Can three samples hide a different set of gains?

Take the [step experiment](equivalence.md) and solve the oscillator directly. The main step has aged $n-1/2$ clocks and the delayed step $n-1$ clocks. With $h=w/2$, their combined incremental output error at decision $n\ge1$ is

$$
D+k[\cos((2n-1)h)-1]-g\sin((2n-1)h)+j\sin((2n-2)h).
$$

The three rows for $n=1,2,3$ have determinant $8\cos(h)\sin^4(h)$ in the unknowns $(k,g,j)$. The test expands these rows as Chebyshev polynomials and checks both the determinant and agreement with the recurrence. This gives uniqueness for $0<w<\pi$ using only samples. The earlier [kernel argument](../compare.py) imposed an entire zero tail. At $w=\pi$ the delayed column vanishes. At small positive $w$ the determinant shrinks, so exact identifiability alone offers little guidance about measurement accuracy.

The probe compares changes with a common input and initial conditions. The tuned models still differ by $D(1-\cos w)$ at the first sample of a unit input step with matched preload and identical codes.

## Can a tie rescue the loop after removal?

For the [decimal sampled map](sampled.json), propagate each state as an affine function of DC input. Retain **both neighbors** at every threshold after the initial $+1/15$ code. This includes all trajectories under the upper-tie rule. At each depth the resulting closed intervals match the closures of the [partition](bounded.py) exactly. No extra singleton interval appears. With the direct path removed there are 17 intervals at decision 11 and none at 12. Negating states, codes and input covers the other initial choice. Even arbitrary tie choices cannot prevent a violation by decision 12 in this sampled model.

In the compensated case, the choice at a tie still matters to endpoint membership. Use the specified upper-tie convention and exact cuts for point decisions. The rounded endpoints describe the locations of the boundaries.

## Does the held-input certificate survive a different expansion?

For each of the 36 cases in [the invariant](invariant.py), expand $v_n-\sum_j\mu_j y_{n-j}$ by convolution with $C A^i[B\ I]$. The six columns describe the input, quantization error and four state perturbations. All 36 rational bounds match the backwards calculation exactly. The largest is below 1.0666645926. For the supplied overload sequence, direct threshold comparisons put every decision from 1 to 18 more than $8\times10^{-7}$ from a threshold. The excess over $16/15$ at decision 19 exceeds $10^{-6}$.

These checks concern the sampled model. Transferring the bounds to nominal continuous-time dynamics also relies on the interval enclosures in the original checkers. The [SMT checks](smt.md) use a separate input class with a slew bound. Their cell witnesses show feasibility within an invariant, which is weaker than reachability from reset. None of these decision-time bounds establishes intersample headroom or measured chip behavior.
