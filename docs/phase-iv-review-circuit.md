# Independent review of the circuit records

The [new run from reset](phase-iv-rc.md#what-the-imposed-tests-can-establish) complements this saved-state study. Distinguish the expected mathematical value −0.148622 from the ideal circuit's held sample −0.148619. Imposed words, modes and charge windows check stimulus delivery. The independent comparisons concern the responses.

**Prerequisites.** Run `make phase4-reproduce` first. The detailed tables used below are generated locally and omitted from Git. [Record guide](phase-iv-data.md)

[Local data and rerun commands](phase-iv-data.md) · [Phase IV results](phase-iv-results.md)

**The 60 dB, 2 GHz finite amplifier changes decision 1 of the −4 dB, 4 MHz cold start even if the half-completed DAC3 edge is removed from the voltage reading.** Output resistance couples a command change directly to the observed pins. Holding the capacitor charges fixed at decision 1, the last output goes from −0.11599423 with the old copy to −0.11678818 at the midpoint. Both give code 7. The ideal midpoint is −0.14862174 and gives code 6. The cut is −2/15. The [recorded hold](phase-iv-data.md#rc_closedcsv) is −0.11599204. The difference between hold and midpoint therefore includes about 0.000794 from output loading alone.

Run `python -m phase4.review_circuit` from the repository root with the [pinned packages](../requirements.txt). The [review program](../phase4/review_circuit.py) uses NumPy and SciPy. It reads public tables without invoking the project models or ngspice. The review saw both designs and results before rederiving the equations. It shares E1, declared test inputs and assumptions with the [current deck](phase-iv-gm.md) and [active-RC deck](phase-iv-rc.md). Both decks used the same simulator. The checks below test the exported observations and specified models. They give no independent evidence of component values on silicon.

## A separate node calculation

Use differential variables in units of 0.1 V. Let $x$ be the output pins, $z$ the summing nodes, $c=x-z$ the feedback capacitor voltages, and $l$ the amplifier pole states. For the balanced linear model common mode cancels. In clock units put

$$
H=\begin{pmatrix}0&0&0\\p&0&-w^2\\q&1&0\end{pmatrix},\qquad
f=(u-a,0,Fb-Ea)^T .
$$

A crossed input adds its conductance to $H$ and a straight input subtracts it. A current entering a summing node reduces the corresponding slope. Let $L$ be diagonal with the row sums of $|H|$ plus the analog conductance $(1,0,0)$. Let $B$ use the column sums of $|H|$. All conductances are normalized to $1/(1562.5~\Omega)$. The current equations at summing nodes and output pins give

$$
c'=Hx+Lz+f,\qquad (l-x)/r=c'+Bx+H^T z,\qquad
l'=-2\pi f_p T(l+A z).
$$

Here $r=20/1562.5$ and $f_p=f_u/\sqrt{A^2-1}$. Eliminating the output currents gives

$$
[I+r(H+L+B+H^T)]z=l-c-r[(H+B)c+f].
$$

Consequently $x$ can move instantly with $f$ even while $c,l$ are fixed. In the ideal case $z=0$ and a shunt across C₂ adds $-16c_2$ to its slope when closed. On each affine drive segment the check integrates basis responses using explicit DOP853, rescaling the segment to unit length. Absolute and relative tolerances are $2\times10^{-15}$ and $2\times10^{-13}$. This is a floating-point comparison.

For a direct start use $(q,E,F)=(Q,R,0)$. For the paired path require $x_{3,p}-x_{3,d}=-Dh$ through a constant previous level $h$ at zero input. Its derivative requires $q-Q=Dw^2$ to cancel the second-state drift. After a unit change at the main edge, the difference response before the copy is $-D(1-\cos wt)-G_2\sin(wt)/w$. Requiring $-D$ after half a clock gives $G_2=Dw\cot(w/2)$. Canceling the remaining slope gives $F=Dw\sin(w/2)+G_2\cos(w/2)$ and $E=R+G_2$. The review uses this construction for both decks.

## Results and counterexamples

| Observation | Independent check |
|---|---|
| 256 ordered transitions and [64 held-out clocks](../phase4/words.csv) with centered 1 fs edges | Peak error below $9.93\times10^{-9}$ for the current deck and $1.76\times10^{-8}$ for active RC. The holdout cross comparison stayed below $1.93\times10^{-8}$ for states, flashes and signed difference. |
| Reversed DAC3, measured minus tuned prediction | Below $3.2\times10^{-7}$ on clock 1. Clock 2 gives −3.83470235 and −3.83470173. The decks exercise different second words. Both fit the negative-copy equations. |
| Unit analog step | Both first differences were within $10^{-5}$ of $D(1-\cos w)=0.01109871$. Cancellation requires a separate input-path qualification. |
| [90 current windows](phase-iv-data.md#gm_pulsescsv) and [48 active-RC windows](phase-iv-data.md#rc_chargecsv) | Errors below $1.56\times10^{-7}$ fC and $4.77\times10^{-6}$ ps. Twelve holds have undefined centroid. |
| [Linear amplifier grid](phase-iv-data.md#rc_settlingcsv) | All 216 endpoint rows across nine gain and bandwidth pairs, six stimuli, two observation times and two solver steps agreed within $1.56\times10^{-6}$. |
| [Switch replay](phase-iv-data.md#rc_switchcsv) | Independent E015 decisions and modes match all six 64-clock records. Peak state difference at 128 boundaries per record was $3.034\times10^{-6}$ or less. |

For charge, integrate the signed current directly by 32-point Gauss quadrature on each smooth piece. One mA times one ps is one fC. The two normalizations use 1 and 0.064 mA per unit slope. For the 40 ps pole use the difference of two filtered ramps, retaining past contributions. A unit ramp starting at zero has filtered response $t+\tau(e^{-t/\tau}-1)$ for $t>0$. Subtract the initial current before computing incremental charge and centroid. Check the following half-clock tail where exported. The active-RC table infers current from the command and ideal transconductance. Full-window agreement still allows a third-state defect of −0.00917667 on the second clock of a 20 ps reversal, outside 0.004.

**Startup qualification.** The first row of each finite overload warm-up records an imposed capacitor and pole start. Solving the pin equation gives initial pin minus stored $x_2$ of −0.00934448 at 72 and −0.02269609 at 56. Treat that row’s initial aperture and outgoing update as initialization diagnostics. The scored clocks start at 88. No inference about a unique hidden-state history follows from those two starts.

For E015 take only the [initial boundary](phase-iv-data.md#shield_tracecsv) at 29,594, the quadratures, previous word and policy as inputs. Quantize $x_3-Dh$, close at $|x_3|>4.179$ and hold closed for at least four clocks. Then reopen at the first decision with $|x_3|\le0.8H$ where $H=4.179$. Independent ideal step integration closes at 29,610, 29,616, 29,627 and 29,633 for 17 clocks in total. At the first closure a substituted flash sensor would see about 3.40425 and miss the trip at 4.36570. The first review run demanded exact equality for analog plateaus and stopped at 29,595 on 0.6000000000000001 versus 0.6. The corrected comparison allows $10^{-12}$ on plateaus and keeps discrete mode and decision checks exact. This replay tests a local segment. It does not establish entry or subsequent recovery.

## Timing and folding spot checks

The [folding fixture](../results/phase4/folding.json) integrates ten tones with opposite signs over the two half clocks. Direct quadrature verifies the coherent cross term $1.09351\times10^{-5}$ and all nine stored powers within 0.000538 dB. These are deterministic tones. The [timing check](phase-iv-data.md#timingcsv) independently orders every main, copy and sample event on one 4 MHz record at phase zero, seed 6402200. It propagates the two holds and continuous sine with a degree-14 Taylor series on intervals below 0.51 clocks. After 4,096 startup clocks, 32,768 raw codes give 85.87468432 dB SNDR with Kaiser 17 and six guard bins. This checks one independent-edge scenario. It supplies no measured jitter spectrum.

A state or signed comparison at or above $10^{-5}$, a missed clock-2 polarity fault, a changed E015 word or mode, or a lost clock-1 decision split would overturn the corresponding check. The charge regressions use $10^{-5}$ fC and $10^{-4}$ ps. These limits test numerical agreement for the assumed models. Slew, clipping, common-mode dynamics, device accuracy, the full jitter grid and long protection trajectories remain outside this review.
