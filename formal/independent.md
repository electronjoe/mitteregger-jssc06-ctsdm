# Independent sampled bound

The checker was derived from the equations and decimal constants alone, before
reading the other checker or proof. It uses a scalar feedback convolution,
an input reference delayed by one sample and directed decimal arithmetic.
Run these commands from the repository root with Python 3.

```sh
python -m formal.independent
python -m unittest discover -s formal -p test_independent.py
```

The first command writes `results/independent.json`. The tests recompute
the bounds and do not require that file. Neither command needs third-party
packages.

## Scope and result

Time is measured in 640 MHz clocks. Let $W=w^2$ and use exact decimals

$$
(p,q,r,W,d,j)=(0.6131436144012371,1.6875583496182172,2.3212912842376277,
0.023131885315053186,0.9614542784091373,0).
$$

The paired case uses $q+dW$, $r-dw\tan(w/4)$, $d w/\sin(w/2)$ for $q,r,j$,
respectively, then sets $d=0$. The states start at zero and satisfy

$$
x'_1=u-a,\qquad x'_2=p x_1-Wx_3,\qquad
x'_3=q x_1+x_2-r a-j(a-b).
$$

The input starts at zero, is absolutely continuous on each bounded interval,
and obeys $|u|\le0.64$, $|u'|\le0.026$ almost everywhere. Extend it by zero
before time zero. On clock $k$, $b=y_{k-1}$ and $a$ switches from $y_{k-1}$
to $y_k$ at $k+1/2+\epsilon_k$, with $|\epsilon_k|\le\delta=0.00128$
(two picoseconds). The initial $y_{-1}$ is zero. The decision at $k$ uses
$v_k=x_3(k)-d y_{k-1}$ and outputs one of $(2i-15)/15$, $0\le i<16$.

With midpoint thresholds displaced by at most $\eta$, the following upper
bounds apply for every nonnegative integer $n$. The last column is a lower
bound on $16/15-(|v_n|+\eta)$. Table entries are rounded conservatively.

| Coefficients | $\eta$ | $\lvert v_n\rvert$ | $\lvert v_n\rvert+\eta$ | Margin |
|---|---:|---:|---:|---:|
| Decimal | 0 | 1.013393 | 1.013393 | 0.053273 |
| Decimal | 0.004 | 1.031372 | 1.035372 | 0.031295 |
| Paired | 0 | 1.029916 | 1.029916 | 0.036751 |
| Paired | 0.004 | 1.047894 | 1.051894 | 0.014772 |

## Scalar feedback elimination

Use $S(t)=\sin(wt)/w$, $C(t)=\cos(wt)$ and $A=p/W$. Eliminating the first
two states with zero initial conditions gives the transfer functions from
$u,a,b$ to $x_3$ as $(q s+p)/(s(s^2+W))$, the negative of that expression
minus $(r+j)s/(s^2+W)$, and $j s/(s^2+W)$, respectively.
Their causal impulse responses at $t\ge0$ are $h,-g,jC$, where

$$
h(t)=A(1-C(t))+qS(t),\qquad g(t)=h(t)+(r+j)C(t).
$$

Primitives of $h$ and $g$ are
$L(t)=A(t-S(t))+q(1-C(t))/W$ and $K(t)=L(t)+(r+j)S(t)$.
Use $Z$ for a one-clock delay. Let $F$ be the strictly delayed nominal
feedback being subtracted, including $d Z$. For lag $\ell\ge1$, put
$t=\ell-1$. Integrating the late and early portions of the two successive
clocks affected by one $y$ gives

$$
F_\ell=K(t+1/2)-K(t)+
\begin{cases}
 d,&\ell=1,\\
 K(t)-K(t-1/2)-j(S(t)-S(t-1)),&\ell\ge2.
\end{cases}
$$

The deviation from nominal switching adds the signed integral of
$(y_k-y_{k-1})g(n-k-\tau)$ over $\tau$ from $1/2$ to $1/2+\epsilon_k$.
With $e=y-v$, the equation for $y$ is therefore $(1+F)y$ equal to the
sum of the sampled input response, edge deviation and $e$. These identities
hold for every finite prefix even when switching depends on earlier decisions.

Define
$D=(1-Z)(1-2C(1)Z+Z^2)$, $P_c=D(1+F)$ and $E=D/P_c$.
For $\ell\ge2$, $F_\ell$ consists of a constant $A$ plus harmonics of
frequency $w$. Thus $P_c$ has degree at most four, $P_c(0)=1$, and
$P_c(1)=2A(1-C(1))$ since the finite corrections and harmonics contribute
zero at 1 after multiplication by $D$. The computation retains all four
delayed coefficients, including the small fourth coefficient.

## Continuous phases and the omitted terms

For $m\ge0$ and $z\in[0,1]$, set

$$
R_m(z)=\sum_{i=0}^m E_i L(m-i+z)-\mathbf{1}_{m\ge1},\qquad
G_m(z)=\sum_{i=0}^m E_i g(m-i+z).
$$

Integration against $u'$ gives the input response at $n$ as $u(n-1)$
plus the integral of $R_m(z)u'(n-m-z)$ summed over $m$ and integrated
from 0 to 1 in $z$. This follows by taking the primitive of $h$ and
subtracting the step at age 1. Values at phase endpoints have measure
zero. An edge in clock $k<n$ uses $m=n-k-1$, $z=1-\tau$, hence
$z\in[1/2-\delta,1/2+\delta]$. The coefficient of $e$ in $v$ is $E-1$,
which starts at lag 1.

For each $m$ the checker uses the phase basis
$(1,S(z),1-C(z),z-S(z))$. The angle addition formulas give the coefficient
rows of $L(m+z)$ and $g(m+z)$ as

$$
(L(m),h(m),A S(m)+q C(m)/W,A),\qquad
(g(m),q C(m)-(r+j-A)W S(m),A-g(m),0).
$$

All basis functions are nondecreasing on $[0,1]$. The code encloses the
integral of $|R_m|$ by the average of interval upper bounds on 256 equal
bins and bounds $|G_m|$ over the whole edge window.

The first five rows are convolved directly. Starting at $m=5$ both filtered
sequences satisfy the homogeneous recurrence with denominator $P_c$.
Indeed $D$ applied to the raw step is the constant $2A(1-C(1))$ from
$m=3$ on, because its linear term has slope $A$ and its other terms are
constant or harmonic. From $m=5$ on this cancels $P_c$ applied to the
subtracted unit step at age 1. The raw edge is annihilated by $D$ from
$m=3$ on. The same recurrence applies to $E$ from $m=4$ on.

Let $\rho=\sum_{i=1}^4 |(P_c)_i|$. The checker verifies $\rho<1$.
For absolute values, absolute phase integrals or window suprema, the
triangle inequality bounds each new term by $\rho$ times the maximum of
the preceding four. If $M$ bounds the last four retained terms, the next
block of four is bounded termwise by $\rho M$, and so on. Thus the
sum starting at $m=48$ is at most $4\rho M/(1-\rho)$.

## First possible failure

Before the first sample with $|v_n|+\eta\ge16/15$, every error is bounded
by $1/15+\eta$ by the decision intervals, including the endpoint codes.
Ties may be resolved either way. For both tested shifts, adjacent thresholds
remain ordered. Every code difference has magnitude at most 2, also at
startup. Only earlier errors and earlier edges enter $v_n$. Consequently

$$
|v_n|\le0.64+0.026\sum_{m\ge0}\int_0^1|R_m(z)|\,dz
 +(1/15+\eta)\sum_{i\ge1}|E_i|
 +2\delta\sum_{m\ge0}\sup_{|z-1/2|\le\delta}|G_m(z)|.
$$

Adding $\eta$ gives a strict bound below $16/15$ in all four cases,
contradicting the existence of a first failure. No independence, distribution
or periodicity of the edge displacements or threshold errors is required.

## Trust boundary

The checker relies on the stated mathematical model, the derivation above,
the Python interpreter and the standard decimal implementation. It uses
48-digit directed contexts for addition, multiplication and division, exact
sign changes and exact conversion from integers or decimal strings. For
$0\le Wt^2\le1$ the alternating power series for $S,C$ have decreasing
term magnitudes. Consecutive partial sums through indices 17 and 18 enclose
their values, with rounding applied throughout. No square root, trigonometric
library, floating-point pole estimate or sampled trajectory is needed.
Displayed bounds are rounded outward after computing the inequalities.
Tests against exact fractions and direct convolution check implementation
details. The algebra, model transcription and code are subject to human
review. This is a computational certificate for the equations only.
