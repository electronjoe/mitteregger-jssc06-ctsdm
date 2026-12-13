# Three samples determine the feedback correction

Within the [ideal resonator model](../docs/circuit.md#3-restoring-the-resonant-return-path), three consecutive decision samples after a forced code step uniquely determine the three adjustments that recover the direct feedback term. This converse uses sampled outputs alone. The [earlier support calculation](../compare.py) instead imposes cancellation of the continuous impulse tail.

Run from the repository root with standard Python.

```sh
python3 formal/equivalence.py
python3 -m unittest discover -s formal -p 'test_equivalence.py' -v
```

## A recurrence for any history

Use the reference and implementation of [§3](../docs/circuit.md#3-restoring-the-resonant-return-path), with common analog input $r$, first state $x$ and forced codes. Only the three gains vary. Put

$$
0<w<\pi,\quad c=\cos(w/2),\quad s=\sin(w/2),\quad
k=\Delta B/w^2,\quad g=G_2/w,\quad j=G_3/w.
$$

Let $a,b$ denote the two held DAC words. In terms of implementation minus reference state differences, define

$$
z=\delta y+k a,\qquad u=\delta v/w-g a+j b.
$$

When both words are $p$ at a decision, the implementation output minus the reference output is $z+(D-k)p$. On each open half clock, subtraction gives $z'=wu$ and $u'=w(kr-z)$. Write $R(\theta)$ for the matrix with rows $(\cos\theta,\sin\theta)$ and $(-\sin\theta,\cos\theta)$. Over a half ending at $t$, the state vector rotates by $R(w/2)$ and gains

$$
m(t)=kw\int_{t-1/2}^t R(w(t-\tau))\begin{pmatrix}0\\1\end{pmatrix} r(\tau)\,d\tau .
$$

Let $d=q-p$ be the new code minus the old one. The physical states are continuous. Switching $a$ at the midpoint adds $(k,-g)d$ to the coordinates. Switching $b$ at the next decision adds $(0,j)d$. Thus, with $X_n=(z_n,u_n)^T$ at the instant both DACs hold the preceding code,

$$
X_{n+1}=R(w)X_n+R(w/2)m(n+1/2)+m(n+1)+
\begin{pmatrix}J_z\\J_u\end{pmatrix}d,\qquad
J_z=kc-gs,\quad J_u=j-ks-gc.
$$

## Why the gains are necessary

Compare two runs with identical initial states in each realization and identical analog input. Force their code histories to differ by a unit step at decision 0. Let $r_1,r_2,r_3$ denote the differences between their sampled output errors at decisions 1, 2 and 3. Both the preload and the input moments cancel. Put $C=c^2-s^2$ and $S=2sc$. The recurrence gives

$$
r_1=J_z+D-k,\qquad r_2=C J_z+S J_u+D-k,\qquad
r_3-2C r_2+r_1=4s^2(D-k).
$$

If all three errors vanish, the last equation forces $k=D$. The first then gives $J_z=0$ and the second gives $J_u=0$ since $S>0$. Solving yields

$$
\boxed{\Delta B=Dw^2,\qquad G_2=Dw c/s,\qquad G_3=Dw/s.}
$$

Two samples can mislead. At $(c,s)=(4/5,3/5)$ and $D=1$, the choice $(k,g,j)=(0,5/3,7/12)$ gives exactly $(r_1,r_2,r_3)=(0,0,36/25)$. Any nonzero step height scales the three errors together.

## Sufficiency and the remaining signal error

Conversely, the boxed gains give $J_z=J_u=0$. For zero input, $X_{n+1}=R(w)X_n$ for every pair of successive codes. Starting with $\delta y=-Dp$ and $\delta v=(G_2-G_3)p$ gives $X_0=0$, hence by induction every sampled error is zero. An initial mismatch preserves $z^2+u^2$. Two successive zero output errors require both coordinates to vanish because $S>0$.

With the same forced codes in each realization and arbitrary locally integrable input, iteration gives the exact sampled error

$$
z_n=\cos(nw)z_0+\sin(nw)u_0
+Dw\int_0^n\sin(w(n-t))r(t)\,dt .
$$

For matched preload and a unit analog step the first error is $D(1-\cos w)$. The feedback correction alone therefore cannot guarantee equal closed-loop decisions for arbitrary signals.

## What is checked

[The checker](equivalence.py) expands 17 identities in integer polynomials, including both differential equations after subtraction, the jumps, the two forced half rotations combined, the gain conditions, preload energy, the input step and the three observations. Input moments are free variables. Each use of the unit circle in a polynomial reduction has an explicit multiple of $c^2+s^2-1$ on the right. The [tests](test_equivalence.py) include a sign reversal and the exact two-sample counterexample.

The trusted computation is Python integer arithmetic and the small polynomial normalizer. The model transcription, edge timing, continuity, forced-oscillator integral, trigonometric identities and positivity, division by nonzero factors and induction are mathematical assumptions or arguments outside the checker. This is an algebraic certificate for the stated model. It does not verify a simulator, finite-precision behavior, stability or the chip's parameters.

The [expanded Lean proof](physical.md) starts with separate physical plants, derives both jumps and proves the sampled feedback identity. It also checks the three-observation converse, a general input residual and a strictly positive step example. The [source](lean/Feedback.lean) and the numerical saturation and overload arguments have different trust boundaries.
