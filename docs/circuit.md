# Sampled feedback from two switched currents

**Phase IV circuit tests.** The [controlled-current](phase-iv-gm.md) and [differential active-RC](phase-iv-rc.md) implementations were derived separately. They agreed on a withheld 64-clock stimulus to within $1.93\times10^{-8}$ across seven signed observables. A centered 20 ps edge can preserve the total charge and still miss the one-step state budget. The [independent current-balance check](phase-iv-review-circuit.md) explains why. With finite bandwidth the autonomous 4 MHz pair changed a code after one clock. The [SG13G2 transistor experiment](phase-iv-device.md) tests only the two switched DACs on a shared load. The ideal identities below retain their original scope.

**Two NRZ currents can implement the direct term.** Their equal-weight difference lasts half a clock. The charge delivered in that interval reproduces the ideal direct contribution at each decision, for every code history and a consistent initial state. The full loop needs a second check. The resistor returning the last stage to the second stage senses the voltage *between* decisions. In a normalized model, three coefficient changes recover the exact sampled feedback response even with this return path.

[Source](https://doi.org/10.1109/JSSC.2006.884332) · [Code](../circuit.py) · [Numerical results](../results/circuit.json) · [Tests](../tests/test_circuit.py)

![Two NRZ DAC currents, their compensation current, the resulting ramp and the residual at fixed decision times](../figures/circuit.png)

Run from the repository root with no fitted coefficients or input files.

```sh
python circuit.py
python -m unittest discover -s tests -p test_circuit.py -v
```

## 1. Isolating the charge

Figure 1 (p. 2642) separates ordinary DAC2 feedback, applied before integrator 3, from the direct term subtracted at its output. Figures 3–5 (p. 2643), §III-A.4 (pp. 2645–2646) and Figure 12 (p. 2646) place two oppositely signed currents at the same integrating node. DAC2 supplies **both** the ordinary contribution and the earlier half of the pair. DAC3 supplies the later copy. Subtracting all of DAC3 from all of DAC2 still leaves ordinary NRZ feedback.

Use clock units $t=t_{phys}/T$, where $T=1/640$ µs. Let $q_n$ denote the code decided at $t=n$. For the examples, a thermometer population $j=0,\ldots,15$ gives $q=(2j-15)/15$. The proof works with any real sequence. Neither the mapping nor the illustrative component values specify a measured DAC full scale.

| Interval | $q_a$, DAC2 drive | $q_b$, DAC3 drive | $q_a-q_b$ |
|---|---|---|---|
| $[n,n+1/2)$ | $q_{n-1}$ | $q_{n-1}$ | $0$ |
| $[n+1/2,n+1)$ | $q_n$ | $q_{n-1}$ | $q_n-q_{n-1}$ |

The cell currents are NRZ. Their difference returns to zero when DAC3 catches up. The code for $q_{-1}$ is held throughout the prehistory. At an integer edge the integrator voltage is continuous and the DAC3 update first affects the following interval.

Write $O$ for the ordinary output slope in voltage units per clock per normalized code, $D=k_{3fb}$ for the desired direct weight (the constant split off in the last equation on p. 2642) and $G$ for the extra slope on each side. Voltage is normalized to $V_0$. A normalized current of one unit means $I_0=CV_0/T$. With the negative feedback sign of Figure 1, capacitor KCL gives

$$
y'=-(O+G)q_a+Gq_b,\qquad y_{\rm ord}'=-O q_a,\qquad e=y-y_{\rm ord}.
$$

Integrate over one period and telescope. For the decision at $n+1$,

$$
e(n+1)=e(n)-\tfrac12G(q_n-q_{n-1})
=e(0)-\tfrac12G(q_n-q_{-1}).
$$

Hence $G=2D$ and $e(0)=-Dq_{-1}$ give **$e(n+1)=-Dq_n$ exactly**. A preload error persists unchanged. A constant history alone would never expose a wrong gain. At the half-clock edge the ideal direct voltage jumps while the actual voltage starts a ramp. Sampling early by $0<\epsilon<1/2$ leaves a residual $2D\epsilon(q_n-q_{n-1})$. Sampling at the end of the ramp or during the following flat half yields zero residual for this isolated term.

**Pulse-area convention.** Figure 4 (p. 2643) labels the direct weight $b'_{n-1}$ and moves a derivative through an integrator with gain $\omega_n/s$. To compare its lower diagram with a current-driven capacitor, specify how its discrete difference becomes a pulse. A rectangular pulse of height $H$ at that integrator input produces a change $H\omega_n T/2$ per unit code change. In this convention $H=2D/(\omega_n T)$. Taking $D/(\omega_n T)$ as the actual height without any pulse normalization produces $D/2$ at the output. An area-normalized half-clock pulse includes the factor of two in its shape. The unit-cell drawing supplies no current ratios to resolve this normalization experimentally. The tests check charge and both gain choices.

## 2. Checking the implementation

The executable uses SI current and capacitance, merging actual DAC edges and decision times. It sums charge over each open interval and subtracts an independent integral of the *nominal* ordinary current. Event times in this sweep are exact multiples of $T/1000$. There is no numerical time grid between events. A separate exact rational transition check starts from each of the 16 consistent initial states and tests every successor.

| Test | Result in units of $V_0$ |
|---|---:|
| 256 ordered pairs, rational arithmetic | 0 maximum absolute error |
| Same transitions, physical-current calculation | $4.44\times10^{-16}$ maximum |
| 64-clock step and alternating rails, plus six random records | $6.39\times10^{-14}$ maximum |
| Rail step $-1\to+1$, both extra gains halved | +1 at first decision after step |
| Rail step, both extra polarities reversed | +4 |
| Rail step, total DAC2 edge late by $0.01T$ | +0.055 |
| Rail step, leave ordinary feedback in the residual | −0.75 at the second decision |

A reproducible ideal residual above the protocol bound for a consistent preload and exactly matched charge would falsify the numerical implementation. For silicon, a stronger discriminant would be measured signed charge per unit code transition at the third-stage summing node, with the ordinary component independently calibrated.

## 3. Restoring the resonant return path

The return resistor in Figure 3 means that moving a direct term inside the last integrator can change more than the last voltage. Here is a sufficient sampled realization for an ideal linear loop. It establishes feasibility. The actual coefficients are undisclosed.

Normalize the first state to $x'=r-q_a$ and combine the second-stage and feedforward drives into $v$. Let $r$ denote the analog input. Represent the external-direct reference by

$$
v'=A x+B(r-q_a)-w^2 y,\qquad
y'=v-Oq_a,\qquad y_{\rm out}=y-Dq_a .
$$

Here $w$ is a resonant angular frequency in radians per clock, distinct from Figure 4's integrator constant. With the usual Figure 1 signs and the input scaled to the first feedback level, $w^2=k_{2i} k_{3i} k_{zfb}$, $A=k_{1i}k_{1fb}k_{2i}k_{3i}$, $B=k_{1i}k_{1fb}k_{3i}k_{4ff}$ and $O=k_{3i}k_{2fb}$. This gives the feedback-path transfer function $(A/s+B+O s)/(s^2+w^2)$ before adding $D$ in parallel. Negative feedback enters the output with the opposite sign. $s$ here is the Laplace variable for clock units.

For the implementation let $\tilde v,\tilde y$ be its two corresponding states. Its output is $\tilde y$ itself. Choose

$$
\tilde v'=A x+(B+\Delta B)(r-q_a)-w^2\tilde y,\qquad
\tilde y'=\tilde v-(O+G_2)q_a+G_3 q_b.
$$

For $h=w/2$, $0<w<\pi$, a solution preserving the **sampled code-to-output response** is

$$
G_2=D w\cot h,\qquad G_3=D w\csc h,\qquad \Delta B=D w^2.
$$

As $w\to0$, both gains approach $2D$ and $\Delta B$ vanishes. For finite $w$, moving the equal-current pair alone generally leaves an error. Equivalently, one can retain an equal-current pair of weight $G_3$ and change the ordinary slope to $O+G_2-G_3$.

### Proof for arbitrary code histories

Set $r=0$ to isolate the feedback transfer. Both realizations use the same $x$. Take $\delta y=\tilde y-y$ and $\delta v=\tilde v-v$. Initialize their differences at a decision with previous code $p$ by

$$
\delta y=-Dp,\qquad \delta v=(G_2-G_3)p.
$$

During the first half both derivatives of the differences vanish. For the second half let $q$ be the new code, $d=q-p$ and $z=\delta y+Dq$. Then

$$
z''=-w^2 z,\qquad z(0)=Dd,\qquad z'(0)=-G_2 d
$$

in local time from the half-clock edge. At the next decision,

$$
z(1/2)=d(D\cos h-G_2\sin h/w)=0,\quad
z'(1/2^-)=-d(Dw\sin h+G_2\cos h)=-G_3d.
$$

Thus $\delta y=-Dq$ and $\delta v=(G_2-G_3)q$. This is the same initial relation with the next code, which proves the identity by induction. The proof applies to the sampled feedback path for externally forced histories. If $B$ also multiplies the analog input, the change in input-to-output response at fixed codes is $Dw^2/(s^2+w^2)$. A unit step gives $D(1-\cos w)$ at the first decision. Recovering the feedback response alone does not establish identical signal response or closed-loop decisions for arbitrary inputs.

### Independent numerical check

The code integrates both three-state realizations by implicit midpoint with aligned switching boundaries. It never inserts the expected sampled response in the physical path. For the unmodified pair $G_2=G_3=2D$ and $\Delta B=0$, an additional check convolves a one-clock unit pulse with the kernel $\cos(wt)$ analytically. Put $S=\sin(h)/h$. The signed output error is $D(1-S)$ at sample 1 and

$$
-2DS\big[\cos(w(n-1))-\cos(w(n-3/2))\big],\quad n\ge2.
$$

The impulse starts at code index zero with zero prehistory. This linear probe may use zero even though the 16-level example has no zero code.

| Substeps per clock | Equal pair, peak error | Retuned, peak error | Equal pair, impulse vs formula |
|---:|---:|---:|---:|
| 8 | 0.180097 | $4.52\times10^{-5}$ | $2.55\times10^{-5}$ |
| 32 | 0.180142 | $2.83\times10^{-6}$ | $1.59\times10^{-6}$ |
| 128 | 0.180145 | $1.77\times10^{-7}$ | $9.94\times10^{-8}$ |

The first two error columns use 64 forced codes with seed 2006, zero reference states and the preload above. The impulse comparison uses 64 decision periods. The example takes $A=1/8$, $B=1/4$ and $w=0.14$ rad per clock. The computed adjustments are $(G_2,G_3,\Delta B)=(1.9967323,2.0016343,0.0196)$. The retuned numerical error falls by a factor of about 16 on each refinement. The equal-pair error persists. This tests an ideal return path and states, without transistor settling, overload reset or amplifier limits. This example used numerical integration. A [separate ngspice pilot](../spice/README.md) tests the E1 coefficients with finite ramps and altered loading. The [proposed active-RC tests](phase-iv-experiments.md#differential-circuit) would add amplifier and device dynamics.

## 4. Which uncertainties matter here?

The isolated test keeps decision edges fixed, holds each parameter shift constant throughout the record and uses the same codes for both signs of each shift. Every record starts at the nominal voltage. Timing means **feedback edges only**. Moving both DACs together uses identical shifts. The table pools the squared error over seeds, decisions 1 through $N$ and signs before taking the square root. The ordering uses the longer record.

| Perturbation | RMS at 64 | RMS at 1,024 |
|---|---:|---:|
| DAC2 total gain ±1% | 0.06327 | 0.38186 |
| DAC3 gain ±1% | 0.04579 | 0.27944 |
| Capacitance ±1% | 0.02159 | 0.10309 |
| Both gains ±1% | 0.02158 | 0.10308 |
| DAC2 edge ±0.01 clock | 0.02969 | 0.02759 |
| DAC3 edge ±0.01 clock | 0.02139 | 0.02006 |
| Both edges ±0.01 clock | 0.01844 | 0.01629 |

These are normalized voltage errors for *unshaped* forced codes and an ideal integrator with unlimited swing. A gain mismatch leaves a component proportional to an accumulated code sum. This explains the length dependence and the large variation across seeds. A constant timing offset instead shifts the area boundary. For a DAC2 delay increment $\epsilon$ with $|\epsilon|<1/2$, the error at integer $n\ge1$ is $(O+2D)\epsilon(q_{n-1}-q_{-1})$, bounded by $2(O+2D)|\epsilon|$. DAC3 is exactly on a decision. Its corresponding factor is $-2D\epsilon(q_{n-2}-q_{-1})$ for a late edge, or $-2D\epsilon(q_{n-1}-q_{-1})$ for an early edge. The ordering can change with record length, excitation, feedback shaping and disturbance sizes. It gives no direct ranking of chip SNDR losses.

**Non-uniqueness.** The capacitor observes only current divided by capacitance. Scaling both current sources and the capacitor together by 1.1 leaves the entire voltage trace unchanged. For isolated compensation, any pulse contained in the decision interval with product $G\times\mathrm{width}=D$ gives the same samples. A tested example moves DAC3 to $0.9T$ and multiplies the extra currents by 1.25, holding DAC2's ordinary component fixed. Its intermediate ramp differs. The waveform and combined ordinary feedback, plus the effective return-path gain, would constrain the implementation much more tightly than sampled outputs alone.

For the rank table in the JSON, the outer array index of `rms_by_sign_seed` selects negative then positive perturbations. The inner index follows the listed seeds. These histories are prefixes of the same streams at each length. With three seeds the ordering of nearby entries, especially common gain and capacitance, carries little weight.

## Protocol C1, frozen before running the circuit experiments

- Read Figures 1, 3–5 and 12 of [Mitteregger et al.](https://doi.org/10.1109/JSSC.2006.884332), pp. 2642–2643, 2646. Force codes, keep decision times fixed and compare signed capacitor voltage against the external direct term after removing the nominal ordinary DAC2 contribution. No fit to the NTF or output measurements.
- Use normalized direct gain 1 and ordinary slope 0.75 per clock, one voltage unit of 0.1 V and an ideal 1 pF capacitor. All four values are assumptions for a dimensioned block test. Check all 256 adjacent code pairs exactly and numerically. Exercise a step, alternating rails and uniformly random histories of 64 and 1,024 decisions at seeds 2006, 2643 and 640 using NumPy PCG64. Include the initial sample. Allow at most 1e-10 voltage units of absolute error for double precision charge accumulation, with an exact rational check as the reference.
- Break gain, polarity, initial state and ordinary-path subtraction separately. Rank one-at-a-time ±1% physical gain (DAC2 total, DAC3, both), ±1% capacitance and ±0.01 clock edge shifts (DAC2, DAC3, both) by pooled RMS sampled residual. Hold the nominal ordinary reference fixed. Keep each seed and length separate in the results.
- Test the return path to integrator 2 separately at assumed angular frequency 0.14 rad per clock with 64 forced decisions, seed 2006. Compare unmodified and retuned current realizations against an external direct path. Use implicit midpoint with 8, 32 and 128 subdivisions per clock. A fourfold refinement should give approximately 16-fold error reduction for a second-order method. Require ratios in [12, 20] for the retuned result and peak error below 1e-4 normalized at the finest resolution. Compare the unmodified result with a closed-form impulse calculation.
