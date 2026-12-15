# Independent review of edge timing and switched charge

**Prerequisites.** Run `python -m phase4.timing` first to generate timing.csv. [Record guide](phase-iv-data.md)

[Local data and rerun commands](phase-iv-data.md) · [Phase IV results](phase-iv-results.md)

**The largest increase and decrease in raw SNDR both coincide with changes in repeating codes.** For the retuned pair at 16 MHz the measured loss can exceed 50 dB or have the opposite sign. The timing equations pass an independent short-record check. Predicting a silicon penalty from an RMS clock value remains unsupported.

Run `python -m phase4.review_edges` from the repository root. The [review](../phase4/review_edges.py) used local tables and public equations, the [E1 decimals](../formal/ctsdm_bound.py), the original [timing implementation](../phase4/timing.py) as the target and the [folding fixture](../phase4/folding.py) as the stimulus. It needs the [pinned Python packages](../requirements.txt) and a C11 compiler. A repeat took 1.12 s and about 101 MiB with Python 3.12.16 and GCC 14.2. The archived transient powers are checked without running SPICE.

## Why the sign of the measured loss can change

All 576 [timing rows](phase-iv-data.md#timingcsv) have complete lengths, virtual peaks within the guard and consistent paired losses within rounding of three eight-decimal fields. The 64 quiet controls repeat 16 deterministic settings. The source draws are normalized over the retained clocks. Shifting one clock to follow the same word changes the copy RMS to 399.97556–400.00286 fs over the four seeds.

For the extremes, regenerate the words with the C loop and independently sum a two-sided FFT after dropping 4,096 clocks. Use 32,768 samples, mean removal, Kaiser 17, ±6 bins about the nearest carrier bin, DC through bin 6 excluded, and both frequency signs through 20 MHz. Each suffix starts just after the last index $i$ with $y_i\ne y_{i+40}$, or at zero for a complete match. Indices start at the first retained clock. A suffix of only 40 words provides no evidence of repetition.

| Seed, phase | Motion | Quiet SNDR (dB) | Moved SNDR (dB) | Quiet suffix start | Moved suffix start |
|---|---|---:|---:|---:|---:|
| 6402203, 0 | Independent | 137.710365 | 86.283738 | 0 | 32728 |
| 6402202, $\pi$ | Aperture only | 89.267891 | 137.456056 | 32414 | 4027 |

The carrier spans 40 clocks. A repeating 40-word record places every higher distinct line above the band. The window heavily downweights the initial irregular part of the second moved record. These two results describe finite code histories. The regression requires the same suffixes and agreement within $10^{-6}$ dB. Different floating-point environments can change late decisions.

## Step response from the oscillator

Use clock units, idle reset, ideal steps and no protection. For the [retuned pair](../formal/physical.md) put $q=Q+Dw^2$, $L=R+Dw\cot(w/2)$ and $J=Dw/\sin(w/2)$. With main and copy drives $a,b$, differentiation gives

$$
x_3''+w^2 x_3=P x_1+q(u-a)-L a'+J b',\qquad x_1'=u-a.
$$

Write $S=\sin(wt)/w$ and $C=1-\cos(wt)$ at nonnegative age $t$. Integrating the impulse and ramp terms gives the unit step responses in state order

$$
h_a(t)=
\begin{pmatrix}
-t\\
(L-P/w^2)C+q(t-S)\\
-P(t-S)/w^2-qC/w^2-LS
\end{pmatrix},
\qquad
h_b(t)=\begin{pmatrix}0\\-JC\\JS\end{pmatrix}.
$$

Both vanish before their edges. Superpose every earlier word change at its actual main and copy times. For the sine alone integrate $P x_1+qu$ from reset against the sine and cosine kernels, then recover $x_2=x_3'-q x_1$. The physical sample includes every arrived edge. The virtual state at integer $n$ excludes the copy due at $n$ even if early.

At −4 dB relative to DAC peak, test 4, 4.013, 16 and 16.013 MHz at respective phases $0.17+0.51i$ radians for $i=0,1,2,3$. Each has autonomous and forced alternating-rail records of 96 clocks. Include all 27 displacement triples from $\{-0.01,0,0.01\}$ and uniform shifts within those limits, seed 641409. All 384 autonomous words and 384 forced words agreed exactly. Raising Gauss–Legendre order from 32 to 48 changed the trace by at most $4.10\times10^{-12}$. Maximum discrepancy against [the C loop](../phase4/edges.c) over states, peaks and samples was $1.13\times10^{-11}$ or less, below the $10^{-8}$ gate. Using the virtual state for an on-time observation after a copy advanced by 0.01 clock misses $2J S(0.01)=0.03849525$ on a rail reversal. This is a direct falsifier of the observation convention.

## Coherent folding

For a peak $A$ sine with phase $\phi$ and angular frequency $k$ per clock, integrate with signs $+1,-1$ over the two halves. The signed result at clock $n$ is

$$
-\frac{4A}{k}\sin^2(k/4)\cos(kn+k/2+\phi).
$$

The image at $2\pi-k$ has the opposite sign and reflected phase. At 16 and 624 MHz, choose image-to-base amplitude ratio $(2\pi-k)\tan^2(k/4)/k$ and phases $0.37,-0.37$. The charges cancel. Adding $\pi$ to the image phase doubles the base waveform. Both tests agree within $10^{-12}$, challenging the phase information lost by summing powers alone.

On the seeded 160-clock fixture, direct real quadrature over each half agreed with the analytic waveform and its own 8-to-16-node refinement within $1.80\times10^{-14}$. The joint cross term was $1.0935121\times10^{-5}$ in squared normalized units. The worst of nine [archived power comparisons](../results/phase4/folding.json) was 0.000538 dB or less against a 0.2 dB limit. Omitting the sign change gives −29.68666 dB image power error. This checks coherent charge folding. Broadband spectra, physical switch errors and stochastic source correlations remain separate questions.
