# When the two DACs reproduce the direct feedback path

At **zero analog input**, the retuned pair and the ideal summer give the same sampled voltage for every forced word history, with exact timing and matched initial states. They also give identical words when each runs its own copy of the same deterministic quantizer. With a **unit analog step** and the same forced words, their first post-step voltages differ by $D(1-\cos w)$, strictly positive when $D>0$ and $0<w<\pi$.

[Lean source](lean/Feedback.lean) · [Model and conventions](../docs/circuit.md#3-restoring-the-resonant-return-path) · [Algebraic derivation](equivalence.md) · [Review, finding 9](../reviews/2026-12-14-230ec13-formal.md)

## What enters the proof

Time is in clocks. Write $p_n$ for the previous word at decision $n$, so $p_0$ is the prehistory and decision $n$ supplies $p_{n+1}$. Words can be any real numbers. The two held DAC drives $(a,b)$ equal $(p_n,p_n)$ in the first half and $(p_{n+1},p_n)$ in the second. The copy catches up at the next decision. Sampling is exact.

The two `Trace` objects have separate physical states $(x,v,y)$ and $(X,V,Y)$. Both receive the analog drive $r$. In the notation of the [normalized resonator](../docs/circuit.md#3-restoring-the-resonant-return-path), `Flow`, `direct` and `pair` give

$$
\begin{aligned}
x' &= r-a, & X' &= r-a,\\
v' &= Ax+B(r-a)-w^2y, & V' &= AX+(B+kw^2)(r-a)-w^2Y,\\
y' &= v-Oa, & Y' &= V-(O+wg)a+wj b.
\end{aligned}
$$

The sampled outputs are $y-Dp_n$ and $Y$. Their signed error is pair minus reference. On each half, the functions have extensions satisfying the derivative equations up to both endpoints. At switches the three states of each plant are continuous. The two extensions can have different slopes at the shared endpoint. The proof starts with $X(0)=x(0)$ and derives equality of these first states throughout.

For $0<w<\pi$, the **tuned** gains and **matched** preload are

$$
k=D,\qquad g=D\frac{\cos(w/2)}{\sin(w/2)},\qquad
j=\frac{D}{\sin(w/2)},\qquad
Y_0-y_0=-Dp_0,\qquad V_0-v_0=(wg-wj)p_0.
$$

The physical corrections are $\Delta B=kw^2$, $G_2=wg$ and $G_3=wj$. Other coefficients and the initial reference state remain arbitrary. The zero state with $p_0=0$ is one matched start.

**Coordinate bridge to the [interval model](ctsdm_bound.py).** In each plant set $x=x_1$, $y=x_3$ and $v=x_2+q x_1$, using that plant’s own $q$. Then $A=p$, $B=q_{direct}$, $O=r_{direct}$ and $D=d_{direct}$. In the paired plant the Python coefficient multiplying the copy is $G_3$ and $r_{pair}=O+G_2-G_3=O-Dw\\tan(w/4)$. The symbol $v$ in this note is a resonator coordinate. The numerical checker uses that letter for the sampled flash input. This change of notation and the mapping to the particular decimal generator are external to Lean.

## What Lean derives

`transform` substitutes $z=Y-y+ka$ and $u=(V-v)/w-ga+jb$ into the two plants. It proves $z'=wu$ and $u'=w(kr-z)$. For $d=p_{n+1}-p_n$, `Probe.driven` derives the two coordinate jumps $(k,-g)d$ and $(0,j)d$ from state continuity and the held words. `Probe.observe` recovers the sampled error $z_n+(D-k)p_n$. No Python calculation supplies any of these identities.

The following results are in `Feedback.Physical`.

| Theorem | Statement and boundary |
|---|---|
| `feedback` | At zero input with tuned gains and matched preload, the earlier rotation theorem `Feedback.matched` gives $Y_n=y_n-Dp_n$ and $V_n-v_n=(wg-wj)p_n$ for every decision. The same words drive both plants. |
| `identifyGains` | Compare two forced experiments with a common analog waveform and identical starts for each plant. Their previous words agree initially and differ by one at decisions 1, 2 and 3. If the two experiments have equal sampled errors at those decisions, all three gains are uniquely determined within this model. Subtracting the two driven trajectories cancels the common input before applying `Feedback.identify`. |
| `lockstep` | At zero input the two word sequences may be generated separately. Given a common previous word, matched preload, tuned gains and the same deterministic rule $Q(n,\text{sample})$, both the sampled voltages and the words agree at every decision. The proof uses uniqueness of each physical half-clock endpoint. The common rule resolves ties consistently. |
| `residual`, `matchedResidual` | For tuned gains, shared forced words and an integrable input on each half, the exact signed error includes the input term below. The first theorem allows arbitrary initial $v,y$ differences. The second sets the preload term to zero. |
| `step`, `stepWitness` | With matched preload and a unit step, the first error is $D(1-\cos w)$. For any reference start and forced history, the proof constructs a trajectory with strictly positive error when $D>0$. |

For a decision $n$ and each earlier clock $m$, write $r_{m,0}(t)$ and $r_{m,1}(t)$ for its two local input functions. The kernel checks the residual in the following split form, with constants inside the integrals in the source.

$$
e_n=\cos(wn)z_0+\sin(wn)u_0
+Dw\sum_{m=0}^{n-1}\sum_{i=0}^1
\int_0^{1/2}\sin\!\left(w(n-m-i/2-t)\right)r_{m,i}(t)\,dt .
$$

`DrivenArc.project` differentiates the projection onto the eventual observation direction and applies the fundamental theorem of calculus. `projectClock` cancels the two DAC contributions to that projection. Induction sums the two half-clock integrals per clock. This is the half-clock decomposition of the [signal-path residual](equivalence.md#sufficiency-and-the-remaining-signal-error). Lean works directly with the local functions and integrals.

## Existence and limits

`existsProbe` constructs both physical trajectories for any $w\ne0$, gains, forced words, initial states sharing $x$, and analog values chosen independently on every half-clock and held during that half. The construction adds an affine particular solution to a rotation. `existsPreloaded` constructs a matched pair for any reference state. `existsClosed` iterates the reference with the quantizer inside the recursion and constructs a matching paired trajectory for **every** deterministic $Q$, previous word and reference state at zero input. These results cover the zero-input and step cases above. The general residual assumes that trajectories satisfying the derivative hypotheses exist. Integrability alone does not supply those trajectories.

The correspondence between a circuit diagram and these ideal, real-valued equations remains a modeling judgment. The proof does not verify the simulator, its coefficients or arithmetic, analog settling, edge errors, overload protection, stability, spectral performance or the chip. A shared deterministic rule can include saturation. Equal words in the two zero-input loops provide no bound on either loop's internal states. A nonzero forced-word voltage difference also need not change a quantized word.

## Replay and negative controls

With Lean 4.19.0, Lake and Git available, run from the repository root

```sh
make lean-setup
make lean
```

The [CI workflow](../.github/workflows/smoke.yml) pins the Linux archive checksum. The [Makefile](../Makefile) checks Mathlib revision `c44e0c8ee63ca166450922a373c7409c5d26b00b` and requests the cache for the imported modules. Re-run setup after adding imports. The checker treats warnings as errors. Each of the 13 reported theorems in the Linux replay depended only on `propext`, `Classical.choice` and `Quot.sound`.

In separate temporary copies, reversing the sign of `G.copy * b` in `Flow.dy` broke the derivative proof in `transform`. Switching the second DAC to `p (n+1)` in `Trace.second` broke the two jumps in the second coordinate. Both checks failed as expected. These mutations test whether the proof notices a changed equation or edge convention. A consistent modeling error shared by the equations and their physical interpretation would require independent evidence to detect.
