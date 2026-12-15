# What changes when the C₂ switch has a finite resistance?

[Local data and rerun commands](phase-iv-data.md) · [Phase IV results](phase-iv-results.md)

[Specifications](phase-iv-experiments.md#overload-protection) · [Execution choices](phase-iv-protocol.md) · [Detector bounds](../results/phase4/thresholds.json) · [All policies](phase-iv-data.md#shield_policiescsv) · [All trials](phase-iv-data.md#shield_casescsv)

**None of the 72 planned settings passed the joint test.** In the direct E1 model the 36 midpoint settings left both quieter runs alone. Every one closed before both matched guard crossings, yet both runs still stopped. The 36 low flash probes rescued both louder runs and restored the tone. Every probe also tripped on both quieter runs.

**A later sensitivity test found a useful setting.** Keeping the same controller, we replaced each midpoint by the conservative lower endpoint of the detector interval. Seven of 36 settings passed the joint test. The first, **E015**, senses $|x_3|>4.179$, closes immediately, stays closed for at least four clocks and uses $R_{\rm on}C_2=T/16$. In the direct model it spared all 64 quieter runs and rescued all 63 louder ones that otherwise stopped. With this number copied unchanged to the pair, five louder starts crossed 32 and returned. Sensing the flash input at 3.217 in both models avoided all eligible crossings. See the [new comparisons](phase-iv-results.md#why-the-choice-of-sensor-matters).

These are deterministic, finite tests. We chose the supplementary thresholds after observing midpoint failures. We kept the original comparison, its fallback P029 and both sets of failures. The [source inventory](../data/claims.csv) identifies the switches on p. 2644. The source leaves their control law open. We used no rail clipping, slew limits, extra switch injection, noise or random variation. In the original experiment a sampled state magnitude above 32 ended the simulation. The [continuations](../results/phase4/continuation.csv) measure return and peak excursion separately.

## When the two direct runs diverge

Inputs are continuous 3.68 MHz sines with an amplitude held for each clock, ramping as $\min(n/4096,1)$ to −0.6 or −0.4 dB relative to DAC peak. Phase is $2\pi i/64$ at decision zero. With zero states, idle feedback and upper ties, the unprotected louder runs reproduce the [first excursions and guard clocks](../formal/phase_controls.md).

| Phase | First flash excursion | OFF stop | P001 closes | P001 stop | E015 closes | E015 trips | Clocks closed | E015 excursions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | 3,603 | 1,258,781 | 1,258,773 | 1,258,799 | 29,610 | 72 | 361 | 186,547 |
| 7 | 3,936 | 1,136,503 | 1,136,495 | 1,136,505 | 48,991 | 129 | 582 | 188,604 |

P001 watches $x_2$ at 5.0815, has zero latency and holds at least one clock with $\tau/T=1/16$. Its eight clocks of lead buy 18 and two extra clocks of operation respectively. For E015, the original upper enclosure 4.178163 on quiet $|x_3|$ leaves only **0.000837** of guaranteed quiet margin in the direct model. Total sensing and threshold errors consume this margin. On the loud side the conservative 27.937 deadline bound leaves 23.758 of margin for a first trip. Neither margin guarantees the later switch schedule. The simulated quiet peaks at the two starts were 3.383 and 3.426. The 64-start finite maximum was about 3.864, leaving about 0.315. All tested direct stage-3 levels from 3.87 to 4.75 met the guard and quiet criteria. At 4.8 two starts crossed 32. [Discrete threshold results](../results/phase4/guard_sweep.csv).

In the [aligned trace](phase-iv-data.md#shield_tracecsv), the direct phase-2 sample at 29,610 has $x_3=4.3657$ and $x_2=2.3673$. Half a clock after closing, $x_2$ is −0.00268. At decision 29,614 the switch reopens with $x_2=0.06179$ and $x_3=2.6483$. It closes again two clocks later. Simply zeroing the capacitor at each edge would discard residual charge.

After $2^{21}$ clocks the drive returns to peak 0.5 at the same phase progression. Both E015 runs passed all eight blocks. The largest absolute gain change was 0.000037 dB and the worst SNDR loss was 0.817 dB. Both results are relative to their own unprotected clean controls. The first qualifying pair ends after 65,536 clocks or 102.4 µs. Recovery is a property of the restored tone. The two protected loud runs still have over 180,000 flash excursions each during sustained drive.

## Transfer and deliberately difficult cases

[Transfer counts](../results/phase4/shield_transfer.csv) exclude indices 2 and 7 in the rows below. P029, the first two-phase finite rescue, senses the flash at 0.95 with zero delay, a minimum of one clock and $\tau/T=1/16$. It failed the quiet criterion and serves as the protocol's descriptive fallback. Only direct results entered selection. We applied both choices unchanged to the pair, whose flash measures $x_3$. The full two-phase pair screen is diagnostic. At the two direct louder selection phases P029 spends 36.7–36.9% of the horizon closed. E015 spends 0.017–0.028% closed.

| Model and policy | Quiet spared / 62 | Loud OFF stops / 62 | Rescued and recovered / OFF stops | Loud protected stops |
|---|---:|---:|---:|---:|
| Direct P029 | 0 | 61 | 61 / 61 | 0 |
| Direct E015 | 62 | 61 | 61 / 61 | 0 |
| Pair P029 | 0 | 59 | 59 / 59 | 0 |
| Pair E015 | 62 | 59 | 54 / 59 | 5 |

The direct OFF run at phase 34 and the pair OFF runs at 26, 58 and 60 already survive. E015 stops on the pair at phases 13, 23, 45, 55 and 62. **At phase 55 E015 brings the stop forward from 1,260,892 to 148,592.** The first return at phase 55 was nine clocks later. These are failures of the 32 criterion only. All five returned and all 64 paired trajectories stayed within 64 for $2^{27}$ clocks. For the separate $+1/15$ prehistory with the same zero states, direct OFF at phases 2 and 7 stops after 33,309 and 65,033 clocks. E015 still spares both quieter cases and rescues both louder cases. Prehistories are kept separate.

In a [longer exploratory check](../results/phase4/shield_extended.csv), E015 completed $2^{27}$ sustained clocks (209.7152 ms) for each direct selection phase. Phases 2 and 7 tripped 3,784 and 7,178 times. The [extended check](../results/phase4/long_guard.csv) now covers all 64 phases of both topologies. Direct had 671,185 trips with zero crossings. Six paired starts crossed 32, including phase 30 for the first time after clock four million.

### Four-megahertz bursts

At clock 4,832 we change the peak of a zero-phase 4 MHz sine from 0.5 to 1 or 1.2 for 4, 16, 64 or 160 clocks and then restore 0.5. We kept these challenges outside selection. The table uses idle reset. The same grid with $+1/15$ prehistory is in the trial file.

| E015 | Completed and recovered without relapse | First pair then relapse | Completed without a qualifying pair | Guard stops |
|---|---:|---:|---:|---:|
| Direct | 5 | 0 | 0 | 3 |
| Pair | 1 | 1 | 3 | 3 |

Direct E015 crosses 32 on all three longer peak-1.2 bursts, reaching the guard at 4,849 even when restoration occurs at 4,848. The pair under a 64-clock peak-1 burst passes two blocks and falls 3.349 dB below clean SNDR in block 3. The switch is already open and the gain error is below 0.0001 dB in that block. Both unprotected models stop on all eight bursts, including two stops after restoration. Each legacy proxy at each of its three thresholds passes five of eight direct bursts. Surviving a guard check alone would miss the quality failures.

## Circuit and event convention

Assume a virtual ground and an illustrative $S_2=0.1$ V per state unit with $V_{C_2}=S_2 x_2$. For physical time $t_p$ and clock time $t=t_p/T$, the current balance is

$$
C_2 \frac{d V_{C_2}}{d t_p}
= \frac{C_2 S_2}{T}(p x_1-w^2 x_3)-m\frac{V_{C_2}}{R_{\rm on}}.
$$

Thus $x_2'=p x_1-w^2 x_3-m(T/\tau)x_2$ with $\tau=R_{\rm on}C_2$. For 1 pF this gives illustrative resistances 97.65625 and 781.25 Ω. The two other equations stay $x_1'=u-a$ and $x_3'=q x_1+x_2-(r+j)a+jb$ with the [direct or retuned coefficients](../formal/ctsdm_bound.py). The switch discharges $x_2$ alone. Feedforward still contributes $q x_1$.

* At integer $n$ check the completed update for $\max |x_i|>32$, then quantize $v=x_3-d y_{n-1}$. The pair has $d=0$. An excursion means $|v|>16/15$. On an exact interior tie choose the higher word.
* A sampled open detector latches $|s|>H$ and ignores commands until closure at $n+\delta$. A closed switch reopens at the first integer at or after closure plus dwell with $|s|\le 0.8 H$. For a half-clock delay and one-clock dwell the shortest closure lasts 1.5 clocks. Coincident edges affect the following flow. The states and queued words persist.
* In the first half $(a,b)=(y_{n-1},y_{n-1})$ and in the second $(a,b)=(y_n,y_{n-1})$. The [legacy proxies](methods.md#overload-and-return-to-small-signals) instead reevaluate the flash every clock. L1–L3 zero $x_2$ at both ends and allow intra-clock motion. L4–L6 impose $x_2=0$ continuously during that clock. Each trio uses 0.95, 16/15, 1.2 in order. The ideal held reduction drops the second equation and sets $x_2=0$ in the third.
* A finite rescue requires an OFF stop by the horizon, an earlier closure and protected completion. We score restoration for every survivor as a diagnostic. Only policies sparing both quieter trials and rescuing both louder trials are eligible. Each [block](phase-iv-data.md#shield_blockscsv) contains 32,768 raw decisions. The clean control has a 0.5 peak from clock zero at matching frequency, phase, topology and reset with the switch disabled.
* The [20 MHz meter](../meter.py) uses a Kaiser window with β 17. Require finite SNDR and a detected level within 3 dB of the 0.5 drive in both records. Count a block if it is open throughout its flows with no pending command, reset or excursion, $|10\log_{10}(S_{test}/S_{clean})|\le0.25$ dB using the meter's signal powers, and SNDR loss at most 3 dB. Latency counts through the second consecutive passing block. We log later failures separately. A post-restoration stop prevents acceptance.

## What the simulator computes

The [driver](../phase4/shield.py) builds half-clock matrix exponentials at 50 decimal digits in coordinates $x_1,x_2,x_3,a,b,u_{\sin},u_{\cos}$. The last two rotate at the actual tone frequency with the amplitude fixed within each clock. The [C loop](../phase4/shield.c) uses the nearest integer on a grid $1/K$, $K=30\cdot2^{50}$, and signed 128-bit intermediate products. It rounds each dot product once. This is a numerical recurrence. No interval bound is inferred from its grid spacing.

To avoid drift of the first integrator, let $I_n$ denote the input integral, $S_n=-\sum_{m<n}j_m$ the negative sum of integer word numerators and $p_n$ the previous numerator. Exact main timing gives

$$
x_1(n)=I_n+(2S_n+p_n-p_0)/30.
$$

The non-idle prehistory thus starts at zero charge too. Tabulate the cosine primitive on an 8,000-point phase lattice. During the ramp sum successive differences weighted by the integer clock index before dividing by 4,096. Repeat the resulting periodic primitive after the ramp. A level change updates its constant of integration to preserve continuity. Before a guard check ends a run, even a worst-case extra clock from the guard box keeps the three coordinates below 155 in magnitude by the bounds below with $h=1$. The grid's signed 64-bit range exceeds 273. The largest flow coefficient magnitude is below three and products use the wider accumulator.

### What sampling can miss

For an unprotected run every tested detector shares the same history up to its first trip. We tested ten distinct sensor/threshold combinations across both topologies, both levels and both selection phases. The [first-contact search](phase-iv-data.md#shield_contactscsv) found 53 flow crossings, 27 cases without a crossing through the tested clock count, and no unresolved contacts. We assume a held previous word throughout each clock for the direct flash and test the jump to its next value separately. A continuously active comparator is a different policy.

For direct phase 2 at −0.4 dB the first $|x_3|=4.179$ crossing lies near 29,609.21346, about 0.787 clocks before the sampled command. A 0.95 flash threshold first crosses near 2,201.42747, more than 1,048 clocks before the sampled trip. The detector sees brief excursions between decisions. We used no earlier timing in the sampled policy.

Every case records decision and half-clock peaks. For OFF, P029 and E015 we also refined [24 sustained trajectories](phase-iv-data.md#shield_peakscsv). For each smooth arc of duration $h\le 1/2$ starting at $x$, a forward estimate for the absolute state maxima is

$$
M_1=|x_1|+h(1.2+|a|),\quad B=qM_1+|(r+j)a-jb|,
$$
$$
M_2=\frac{|x_2|+h[pM_1+w^2(|x_3|+hB)]}{1-h^2 w^2},\qquad
M_3=|x_3|+h(B+M_2).
$$

Here $M_2$ follows by bounding the leak's homogeneous decay by one and eliminating $M_3$. With $\lambda=mT/\tau$ let $V=pM_1+w^2M_3+\lambda M_2$. Bounds on second derivatives are $0.048$, $p(1.2+|a|)+w^2(B+M_2)+\lambda V$ and $q(1.2+|a|)+V$, respectively. The flash has the third coordinate's curvature between jumps. The departure from a chord is at most the corresponding bound times $h^2/8$. With the switch closed the capacitor is also bounded by the larger of its starting magnitude and $(pM_1+w^2 M_3)/\lambda$.

Search earlier halves first. Bisect potential contacts to $2^{-20}T$ and mark unresolved if the sides fail to straddle with $10^{-11}$ clearance. Refine possible improvements in absolute maxima through a $10^{-5}$ interpolation tolerance. No peak hit the depth limit. This evaluates the simulated trajectory with binary64 intermediate maps. It excludes neither a different word nor a different switch command caused by accumulated roundoff. The continuous flash peak includes left limits at decisions and the final approach to a possible guard, whereas the decision peak ends with the last valid word.

### Falsifiers and disagreements

* The separate DOP853 check builds the three capacitor currents with 1 pF, 0.1 V per state unit and a 64 µA current unit. It shares E1, exact timing and the input. Four 32-clock forced records cover both topologies and time constants, including both switch and DAC coincidences. The largest half-edge state error tightened from $4.54\times10^{-11}$ or less to below $8.45\times10^{-14}$. Mistakenly discharging $x_2+qx_1$ gives errors above 2.13 in every record. A timing oracle also rejects an inverted first-half switch.
* In one forced clock the maximum endpoint discrepancy against the two-state hold falls from about 0.259 at $\tau/T=1/2$ to 0.0352 or less at 1/16 and below 0.000137 at 1/4096. The separate zero-charge reduction agrees with the integrated two-equation formula within $1.5\times10^{-15}$. See the [numerical checks](../results/phase4/shield.json).
* The [archived comparison](phase-iv-data.md#shield_archivecsv) preserves every guard clock across 128 direct ramps. Three quiet excursion totals changed. The [binary64 replay](phase-iv-data.md#shield_legacycsv) also reproduces the two legacy laws and disabled burst cases over their original 40,960 clocks. In the [first disagreements](phase-iv-data.md#shield_splitscsv), phase 2 at decision 1,541,405 straddles the cut $8/15$ by a few billionths, selecting 7/15 in the archived loop and 9/15 here. Phase 15 first splits at 1,457,835. At decision 916,441 phase 14 straddles −16/15, changing the excursion classification even though every word agrees. The old loop accumulates $x_1$ in binary64 and evaluates long absolute phases. The new loop changes both numerical choices.
* For a direct attempt to refute E015, independently recompute the first closure, subsequent word history and 16 recovery blocks for the two selection phases. A quiet trigger, an earlier guard, failure to complete or lack of a qualifying pair on either phase would overturn the joint result. The regression check also rejects a stuck switch, a pending command, a flash excursion, unresolved carrier, excessive gain change and excessive SNDR loss. Uniform immunity to timing, threshold and component errors remains open.

## Rerun and data key

Use the [pinned Python environment](reproduction.md) and a C11 compiler with signed 128-bit integer support. The smoke check needs no saved data. The full command reads the detector bounds and public Phase III CSV files. Run from the repository root.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m phase4.shield --smoke
python -m phase4.shield
python -m phase4.shield --trace s4-d02-m4-i0-E015 29594 29658
python -m phase4.shield --extended
~~~

The complete run includes the extension. The trace command writes the requested half-open slice to standard output and checks the pre-restoration event hash. Trial IDs encode version s4, direct or pair and phase, ramp level in negative tenths of dB or burst duration and peak in tenths, previous numerator and policy. All cases have nominal E1 timing and no random seed. The complete sweep includes 1,976 trial records, 148 matching clean controls and 11,648 scored blocks. The initial direct 144-record loud screen took 16.6 seconds and about 60 MiB. The full repeat with diagnostics and the extension took 321.1 seconds and 505,228 KiB peak resident memory on one CPU, with CPython 3.12.16, GCC 14.2.0, NumPy 2.3.5, SciPy 1.17.0, mpmath 1.3.0, signed 128-bit products and floating-point contraction disabled. Long extensions keep only counters. The compact CSVs use the following conventions.

| File | Read it as |
|---|---|
| [Policies](phase-iv-data.md#shield_policiescsv) | P001–P072 in planned order, E001–E036 in exploratory order. Failures beginning with q and l identify quiet and loud phases. |
| [Cases](phase-iv-data.md#shield_casescsv) | Clock counts include startup. Trip and excursion indices start at zero. Action times and closed durations allow half clocks. Endpoint resets have zero closed duration. Counts and maxima before restoration use clocks completed through the horizon or guard, including the terminal state. Post fields cover the available tail. Blank times mean the event was absent. |
| [Events](phase-iv-data.md#shield_tracecsv) | Integer words use denominator 15. The seven flag bits from least to most significant encode first half closed, second half closed, pending during the clock, flash excursion, trip, release, and legacy reset. Event hashes cover consecutive signed byte pairs of word numerator and flags. The two halves share the pre-command sample. Pending counts clocks containing any pending interval. Clean and OFF records use the flash for the default sensor field. Use the state column itself for comparisons with another sensor. |
| [Quality](phase-iv-data.md#shield_blockscsv) | One row per complete test block. Clean values are phase matched. Positive latency marks a qualifying pair, later relapse is separate. Cases that stop before any complete block remain in the cases table. |
