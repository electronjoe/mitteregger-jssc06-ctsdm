# Steering current and calibration

[Local data and rerun commands](phase-iv-data.md) · [Phase IV results](phase-iv-results.md)

**The nominal predictor transferred poorly.** [Rebuilding the transistor events](../results/phase4/devices_summary.json) gave 15 misses, 11 inside and two unresolved at the fitted operating point. Under changed conditions 80 missed and 24 were inside. Thus 95 of 132 missed a 1% charge or 2 ps centroid test. This aggregate mixes multiple causes. Direct evidence of interaction comes from one matched four-waveform comparison, +1.346456 fC on one branch.

**The assumed residual after trim determines the inference.** A least significant bit (LSB) here is one ideal code step. For two prescribed 16 MHz histories the [necessary ladder segment errors](../results/phase4/residuals.csv) are about 0.2225 and 0.1780 LSB at a hypothetical ⅛ LSB comparator residual allowance. At 3/16 LSB they fall to 0.0975 and 0.0530. Allowing residuals strictly below ¼ LSB, as in the paper, permits both histories with a perfect ladder. All fixed-radius exclusions below use the stricter ⅛ assumption. The witnesses obey the same total-offset limit of 0.249975 LSB.

[SPICE records](phase-iv-data.md#device_spicejson) · [Calibration and exact histories](phase-iv-data.md#devicejson) · [Repeat the work](#reproduction) · [Protocol](#device-protocol-addendum--14-december-2026)

## What the isolated transitions missed

The transistor study is a schematic of **DAC2 and DAC3** on a shared load. It uses [IHP SG13G2 low-voltage devices](https://github.com/IHP-GmbH/IHP-Open-PDK/tree/e73adb4045731ddec21634146d536380057f6a26/ihp-sg13g2/libs.tech). All sizes, drivers, common-mode bias and loading are our choices. The original chip’s process, DAC1, amplifiers, reference generation, extracted layout, power, yield and noise are outside this test.

### First failure and matched control

Preload word index 8 (level $1/15$), then command 15. Observe the M branch of DAC3 around its nominal edge at 1,562.5 ps. For a seven-cell update the normalizing half-clock charge is 44.91114 fC. The measured incremental charge is smaller because the window spans both sides of the edge.

| First failing measurement | SG13G2 simulation | Frozen sum of isolated responses | Prediction minus simulation | Movement on refinement |
|---|---:|---:|---:|---:|
| Signed incremental charge | +20.11635 fC | +18.21010 fC | −4.24449% of reference | 0.00758 percentage points |
| Centroid relative to nominal edge | +254.377 ps | +263.447 ps | +9.070 ps | 0.059 ps |

For a follow-up, omit the rest of the burst and drive the first update on either path alone, both paths, or neither. Keep the same preload, bias and aperture in all four simulations. In the DAC3 M branch we get

| Updated paths | Incremental charge, fC |
|---|---:|
| Both | +20.116308 |
| DAC3 only | +18.949583 |
| DAC2 only | −0.179730 |
| Neither | within $2\times10^{-10}$ of zero |

The interaction $Q_{23}-Q_2-Q_3+Q_{\rm hold}$ is **+1.346456 fC**, or **2.99804%** of reference. The sum of the four absolute charge changes on the last step refinement was below 0.000018 percentage points. Any additive response with a common baseline has zero interaction. This is one reason the waveform sum misses the paired update. It does not identify the contribution of each transistor parasitic. A direct challenge is to reproduce the four charges independently, then repeat with the summing nodes held more tightly.

### Circuit and observable

[The deck generator](../phase4/device_spice.py) creates 15 NMOS tail mirrors per weight, each steered by two NMOS switches. A diode-connected reference device serves each array. In the notation of the [pilot](../spice/README.md), the nominal mirror reference currents are

$$
I_2=(R+D w\cot(w/2))\frac{CV}{15T}=18.092765\;\mu\mathrm A,
\qquad I_3=\frac{Dw}{\sin(w/2)}\frac{CV}{15T}=8.212323\;\mu\mathrm A.
$$

Here $R$ is the ordinary DAC2 slope, $C=1$ pF per side, $V=0.1$ V per state unit and $T=1562.5$ ps. Code $j$ steers $j$ cells to P in DAC2 and to M in DAC3. We measure current into the sinks through four 0 V sensors, including displacement current. The signed differential current injected into the final integrator would be $I_{2M}-I_{2P}+I_{3M}-I_{3P}$. Our test terminates each summing node with a parallel RC load and an ideal bias source injecting $15(I_2+I_3)/2$. No integrator-state trajectory is inferred from these load voltages. The M source ramps trail P by 2 ps. Gate resistance and capacitance add delay after the source ramps. The doubled case doubles mirror and switch multiplicities, reference and bias currents and load capacitance with unchanged gate drivers.

At index 8 the nominal DC differential sink magnitudes were 19.299 and 9.555 µA. The simple mirrors do not force the reference currents at every operating point. In the nominal 32-draw mismatch test those signed values had sample SDs 2.324 and 1.272 µA. See the per-case node extrema and first-cell source voltages in `min_max_V` (P, M, tail 2, tail 3) and the nine sets of DC statistics. These are operating points and compliance probes. We do not assert saturation of every transistor. We used each corner’s `_mismatch` library with `mm_ok=1` and the same 32 ngspice seeds 1312006–1312037 per corner. Repeating the first seed had to reproduce the current and changing it had to move the current. All 288 DC draws completed. One mismatch draw also received a transient test.

### Fit and score

1. Start with both arrays at index 0. Exercise DAC2 up and down at $0.5T,2.5T$, then DAC3 at $5T,7T$. Extract the four branch responses for each isolated rail transition from $-T/4$ to $0.95T$. Subtract the left endpoint and divide by 15. Freeze these piecewise-linear waveforms, holding the final change thereafter. Add the appropriate up and down responses per changed thermometer bit. Use doubled amplitude for the doubled-current case. The JSON hashes identify the unrounded kernels in acquisition order, packed as little-endian binary64 time in ps and four currents in µA.
2. Apply the same paired word at $n+1/2$ and $n+1$ clocks. Challenge with 8 preloaded, then 15, 0, 15, 7, a different seven-cell selection, 8 and 8. Also test 0→15→0 at all nine PVT settings, two other common-mode voltages, 330 Ω, doubled current and capacitance, and one mismatch realization. Branch names P and M refer to load nodes. An extra idle surrogate drives both steering gates high before switching. True zero is unavailable as a code. That surrogate is outside the fit.
3. For each switched branch take $i_0=i(t_e-T/4)$ at the left edge of the aperture. Integrate $Q=\int(i-i_0)dt$ and the signed centroid $\int(t-t_e)(i-i_0)dt/Q$ over $t_e\pm T/4$. Integrate the linear interpolation exactly, including boundary knots. The centroid measures the incremental current over the aperture, so even an instantaneous step has centroid $T/8$. Divide the error in $Q$ by $Q_0=|\Delta j|I_kT/2$. Require $|Q|>10^{-4}Q_0$ in both traces. Report total charge and the following half-clock integral relative to its far endpoint separately. This next window can contain switching on the other DAC. It is a diagnostic for coupled tails.
4. Compare maximum steps 10 and 5 ps with Gear at relative tolerances $10^{-5}$ and $10^{-6}$, then 2.5 ps trapezoidal at $10^{-7}$. Use absolute tolerances $10^{-13}$ A and $10^{-9}$ V. For each metric add the absolute changes in the fit and observation on the last refinement. Require the sum below 10% of the reported error magnitude and below the distance to its gate. An unresolved metric leaves the event open unless the other metric has a resolved excess. This empirical numerical test is not a rigorous error enclosure.

The first sweep gave 95 excesses, 28 inside both gates and 9 open. We repeated every open metric using 1.25 and 0.625 ps trapezoidal steps at $10^{-8}$. Final counts were **95 excesses, 35 inside, 2 open**. The first nominal rail edge on 2P and 2M duplicates the isolated stimulus through the scoring window. Its exactly zero residuals stay below resolution. Four code-preserving swap windows and four hold windows were excluded from the 132. The swap gave individual absolute incremental integrals from 0.56 to 1.06 fC despite zero net code change. A deliberately added 20 ps model delay triggered rejection on all 20 eligible nominal burst measurements.

For equal devices with identical gate histories we combined parallel elements using multiplicity, dividing driver resistance and multiplying gate capacitance by the group size. At both current scales, comparing with all 92 explicit transistors on 8→15 gave differences below $5.1\times10^{-6}$ of reference charge and 0.0036 ps. Every mismatch test used separate devices.

## Which static offsets could recreate an excursion?

The [published inventory](../data/claims.csv) gives simultaneous trim at zero and a residual design limit below a quarter LSB. The trim step, available settings, resistor errors and correlations below are hypothetical. One LSB in these calculations is $2/15$ of DAC peak. Here we use nominal RC, ideal timing, zero phase, idle reset and the −4 dB sine, with no kickback or missed decisions.

The [archived patterns](../formal/offsets.md) have magnitude 0.249975 LSB at every cut. Adjacent signs sometimes differ. A nearest 0.25 LSB trim without clipping leaves at most 0.125 LSB per comparator before the ladder returns. An adjacent sign flip therefore needs at least $2(0.249975)-2(0.125)=0.24995$ LSB of ladder segment error. With clipped trim the exact patterns are attainable using suitable raw offsets at the end codes. With a 0.5 LSB step they are attainable without clipping even on an ideal ladder.

**Could less extreme shifts produce the same words?** Yes. The [history checker](../phase4/device_history.py) bounds the infimum of the largest absolute segment error over *all* static post-ladder shifts bounded by 0.249975 LSB, for unclipped 0.25 LSB trim.

| History at 16 MHz | First excursion | Limiting decisions | Ladder taps | Necessary to sufficient segment error, LSB | Explicit construction budget |
|---|---:|---|---|---|---:|
| Direct, mask 2404 | 89 | 39 and 24 | 6 and 5 | 0.222518080–0.222518081 | 0.23 |
| Pair, mask 5586 | 31 | 29 and 30 | 5 and 4 | 0.178019785–0.178019786 | 0.18 |

The infima refer to absolute change from a nominal one-LSB segment after normalizing the ladder’s total span. A 0.04 LSB segment limit excludes both histories under these assumptions. Other trajectories are open. Both explicit constructions in the JSON reproduce every prior comparison with at least $10^{-5}$ LSB clearance. The existing 4 MHz proof covers all the resulting shifts, with all-time upper bounds 1.049280 and 1.048425 on flash magnitude. A separate floating search over 32,768 fixed sign patterns per topology at 0.124975 LSB found no 16 MHz excursion through decisions 0–127.

### Why the history bound works

Number the 15 interior taps $i=1,\ldots,15$. A high comparison requires $e_i\le 7.5v_n-(i-8)$ for the fixed shift $e_i$ in LSB. A low one requires the opposite strict inequality. Conditional on the prior words, the prequantization value $v_n$ is fixed. Replay those words with the [fixed-point flow](../formal/saturation.py) and intersect the allowed intervals with the total shift cap.

Let $[l_i,u_i]$ be the resulting shift intervals. A comparator contributes at most $r=0.125$ LSB after nulling, so its ladder tap displacement must lie between $a_i=l_i-r$ and $b_i=u_i+r$. Set $a_i=b_i=0$ at endpoints 0 and 16. If adjacent tap displacements differ by at most $E$, then

$$
E\ge \max_{i\ne j}\frac{a_i-b_j}{|i-j|}.
$$

This is sufficient for closed intervals. The sequence $d_j=\max_i(a_i-E|i-j|)$ is within the intervals and changes by at most $E$ per step. The code can move it toward zero using the corresponding upper envelope. Recover a valid comparator residual by intersecting $[d_i-r,d_i+r]$ with the permitted shifts. For necessity use outer sample bounds and allow equality. For sufficiency reverse the enclosure endpoints, insist on $10^{-12}$ LSB comparison and trim clearance and check the construction with exact fractions. The displayed bounds round outward.

For example, the direct history requires tap 6’s shift above +0.23453148 LSB and tap 5’s at most −0.23798659. Even granting 0.25 LSB of difference between the two comparator residuals leaves over 0.222518 LSB for that segment. A counterexample would be a smaller-segment ladder and valid null settings reproducing all 89 words.

**Checker correction.** The first exploratory replay added the word to the accumulated feedback integer. It first changed decision 2’s input from 0.44319218 to 0.70813099 and hit a false early-excursion assertion at decision 4. Adding the previous word instead gave 0.57566159 and stopped at 5. The [original recurrence](../formal/offsets.py) subtracts the current signed word. We fixed our new replay before obtaining any history bounds. A floating matrix replay of the constructed offsets also gave first excursions at 89 and 31.

## Replica and comparator sensitivity

These [calibrations](../phase4/device.py) use invented distributions and a specified search law independent of the MOS model. The paper’s 7-bit bank, simultaneous comparator trim at zero, reference period and design targets are listed in the [parameter inventory](../data/parameters.csv). No result below is a yield estimate. We repeat the same 32 PCG64 draws, seeds 1302006–1302037, at all nine corners.

| Synthetic test | TT at 1.2 V, 27 °C | Nine corners |
|---|---:|---:|
| Replica alone, absolute RC error <2% | 2,592 / 2,592 | 23,328 / 23,328 |
| All three targets, same test | 2,544 / 2,592 | 22,846 / 23,328 |
| All 15 at null, <0.25 LSB, 0.25 LSB trim step | 32 / 32 | 284 / 288 |
| Same test after ladder restoration | 31 / 32 | 274 / 288 |
| All 15 at null, <0.25 LSB, 0.5 LSB trim step | 32 / 32 | 288 / 288 |
| Same test after ladder restoration | 8 / 32 | 95 / 288 |

**Replica.** A 4 µA source charges the selected capacitor for 25 ns, assuming the 40 MHz reference. Compare that voltage to the drop across the replica resistance. Starting at code 0, try adding 64, 32, …, 1, retaining each bit if the charged voltage is at least the resistive drop. Compare the magnitudes of the residuals at the final code and its next neighbor, keeping the smaller code at a tie. This last comparison needs an extra analog measurement beyond the seven bit trials. We check monotonicity and compare with the lowest-index optimum over all 128 codes. All tests agreed.

Each of the 81 initial settings multiplies the resistor by 0.60 through 1.40 in 0.01 increments. The replica and three target resistances start at 25,000, 1,562.5, 3,125 and 6,250 Ω. Each has independent 0.35% Gaussian scatter and the targets add fractional gradients −0.005, 0, +0.005. Add a series switch of $12F$ Ω with 5% scatter. Capacitance in pF starts at 0.68 and adds $0.008w$ per selected binary weight $w$. Each weight has fractional SD $0.01/\sqrt{w}$ and each bank has a 0.35% common capacitance error. We use independent standard normal draws for these perturbations. The corner multiplier $F$ is

$$
F=F_{\rm process}(1.2/V_{DD})[1+0.0015(\theta_{\rm C}-27)],\quad
F_{\rm TT}=1,\quad F_{\rm SS}=1.16,\quad F_{\rm FF}=0.86.
$$

With common RC variation alone the worst target residual was 0.464%. Switches alone raised it to 1.300%. With all terms the worst was 2.4604%. For example, at nominal supply and temperature, seed 1302035 with +30% initial error selected code 12. The replica was +0.491% high but the last stage was +2.389% high.

**Flash.** In parallel, null the 15 independent raw offsets of SD $0.60F$ LSB. Four binary comparisons with a half-step reference bias choose the nearest code from −8 through +7. Ties go up. Compare against exhaustive search. Then restore the ladder. Its 16 resistors start at one unit each, with independent SD 0.025 plus a linear gradient −0.01 to +0.01, normalized to a total span of 16 LSB. This random model has no 0.04 hard segment bound. Thirteen arrays reached a trim limit outside the nearest-code range at the finer step. They remain in the score. A coarser step widened coverage but left less tolerance for ladder error.

**Deadlines.** With restored thresholds, separately exercise both ideal E1 plants at nominal RC for 256 decisions each, −4 dB at 4 and 16 MHz, phase zero, idle or $1/15$ prehistory. The initial digital latch has eight high bits in both cases. For overdrive $u$ in LSB, assume resolution time $F[250+80\ln(1+1/|u|)]$ ps. A bit unresolved by $T/2-120$ ps holds its previous value. Add signed kickback of $0.05\Delta j/15$ LSB to the next input and count all high bits as the code. Record a bubble if a low bit precedes a high bit in ascending threshold order. Across 4,608 histories and 1,179,648 clocks there were 35,371 late **bits**, no natural bubbles, no flash excursions and no guards. A separate injected inverted adjacent pair at decision 13 triggered the bubble counter. These short synthetic records do not establish robustness. In the JSON, dynamic row $i$ refers to corner $i\mathbin{//}32$ in stored order and seed $1302006+(i\bmod 32)$.

## Reproduction

Use the repository’s [pinned environment](reproduction.md) and one CPU. Run from the root. Generate the synthetic calculations, then check them. If the local MOS record is present the second command also checks its arithmetic and counts without loading device models. The [compact summary](../results/phase4/devices_summary.json) records both initial and refined counts.

~~~sh
export OMP_NUM_THREADS=1 OMP_THREAD_LIMIT=1 OPENBLAS_NUM_THREADS=1
python -m phase4.device
python -m phase4.device --check
~~~

The optional analog rerun requires ngspice 44.2 with OSDI, curl, a linker and OpenVAF-Reloaded. We used Linux x86-64 and ngspice binary SHA-256 `5854f6506e3e54e0553b687401a5d82aec82229c2c28a93b7eb37b6e079dda84`. The [external installer](../phase4/device_kit.py) verifies every model card and Verilog-A input against SHA-256 and uses the public kit at `e73adb4045731ddec21634146d536380057f6a26`. A full checkout at that revision works too. The installer accepts an existing checkout and never needs access to the journal paper. Keep the kit outside the project.

Here is the tested compiler setup on Debian 13 x86-64. Skip the LLVM download if `libLLVM.so.18.1` is already installed. The [OpenVAF-r release](https://github.com/OpenVAF/OpenVAF-Reloaded/releases/tag/v24.0.2mob) has a version string ending in “unknown”, so use its archive and executable hashes.

~~~sh
set -e
work=$(mktemp -d)
export PDK_ROOT="$work/kit"
curl -fsSL https://github.com/OpenVAF/OpenVAF-Reloaded/releases/download/v24.0.2mob/openvaf-r-v24.0.2mob-linux-x86_64.tar.gz -o "$work/compiler.tar.gz"
echo "b12b7b1726d103e18c2588c3a1f91f8475cf03df8a3bde14d919797d221e3110  $work/compiler.tar.gz" | sha256sum -c
tar xzf "$work/compiler.tar.gz" -C "$work" --strip-components=2
echo "ca1037be094cbfecb1249a1f220c9c390bc265015dd177ec27800ed365d6ef3a  $work/openvaf-r" | sha256sum -c
export PATH="$work:$PATH"
curl -fsSL https://deb.debian.org/debian/pool/main/l/llvm-toolchain-18/libllvm18_18.1.8-18+b1_amd64.deb -o "$work/llvm.deb"
echo "b7494ab739370262e8a2204cc1e24b74c7fab3adcc87c7812a7c208f3ccd229b  $work/llvm.deb" | sha256sum -c
dpkg-deb -x "$work/llvm.deb" "$work/llvm"
export LD_LIBRARY_PATH="$work/llvm/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
python -m phase4.device_kit "$PDK_ROOT" --fetch --compile
python -m phase4.device --pdk "$PDK_ROOT" --smoke
make phase4-device PDK_ROOT="$PDK_ROOT"
python -m phase4.device --pdk "$PDK_ROOT" --check --traces "$work/traces"
python -m phase4.review_device --traces "$work/traces"
~~~

The Make target generates and checks the PDK JSON. The last two commands add an independent integration from the raw transient files. The regression check requires identical files including model and kernel hashes. Different toolchains may need fresh numerical comparisons. Optional NPZ traces contain the generated netlist and matrix columns for time (ps), currents 2P, 2M, 3P, 3M (µA), then P, M, first-cell tail 2 and tail 3 (V). A clean kit build yielded the same OSDI hashes as the original build. The JSON lists both compiled hashes and all card hashes. An early installer omitted two statistical include files that ngspice parses even when the corresponding section is inactive. We added both to the verified inputs.

[The official MOS example](https://ihp-open-pdk-docs.readthedocs.io/en/latest/analog/ngspice.html) gave 1.145621 µA at printed precision before the array tests. The separate HBT example gave 649.2777 µA versus 649.2800 µA documented, also with compatibility mode selected. We did not pursue this 3.6 ppm difference. The steering cell uses only MOS devices. We ran no optional layout or parasitic extraction.

**Cost.** The initial two-clock explicit-array pilot took 52 s. We found an eight-thread system startup setting and imposed a one-thread limit on subsequent SPICE children. The DC mismatch results and the first two kernel hashes agreed across settings. With the limit, a full clean analog run including refinements, interaction tests and local traces took 150 s. Synthetic checks took about 5 s. Peak resident memory was under 70 MiB per process. No tested PVT condition was dropped.

## Device protocol addendum · 14 December 2026

These are implementation choices for the [predeclared tests](phase-iv-experiments.md#differential-circuit). The nominal MOS smoke example, mismatch enable test and a single DC sizing check were already visible. Use the E1 values and 1 pF, 0.1 V scale. Simulate the two final-stage DACs with SG13G2 low-voltage NMOS devices, mirror W/L = 4/0.6 µm, switches 1/0.18 µm, 16 ps source ramp, 2 ps relative skew and 1.5 kΩ into 12 fF per gate. Use a shared 100 Ω common-mode return to 0.60 V per side with independent fixed bias. Challenge at 330 Ω, 0.45 and 0.75 V and doubled C and I. Use TT at 1.2 V and 27 °C first. Screen one-factor changes to 1.08 and 1.32 V, −40 and 100 °C, SS and FF, then slow/low/hot and fast/high/cold. Check mismatch on 32 fixed seeds per corner starting at 1312006 with a DC test. Time a sample before scaling.

Fit a linear superposition of isolated rail transitions for both directions of both weights on a nominal array. Test separate paired bursts, holds and a code-preserving swap. Gate each P and M branch at its own nominal edge. Use nominal switched units times unit current times half a clock as the charge reference. Preserve the sign of incremental charge. Check the next window against a plateau separately, including coupling from the other DAC. Score cases as numerically open where step and solver changes exceed the margins or 10% of a claimed effect. Block promotion on a single resolved excess. Include a deliberate extra 20 ps model delay.

Calibration is a separate synthetic experiment. Use 32 common draws per corner from seed family 1302006. Screen 81 points over ±40% initial RC and check each search against all 128 codes. Let the reference period be 25 ns. Include switch resistance, mismatch and a gradient across three target stages. Simultaneously trim 15 comparators at zero in 0.25 LSB increments over codes −8 to +7. Repeat at 0.5 LSB. Restore ladder error separately. Score strict <2% at all stages and <0.25 LSB at all comparators, retaining clipped cases. Test feasibility of both archived static masks with and without trim clipping. Separately search signs at 0.124975 LSB through 128 decisions at 16 MHz. Check new strict witnesses by fixed-point replay. Replay the 4 MHz control. Challenge decision timing with overdrive-dependent latency, kickback, missed decisions and an explicit bubble. Treat these assumptions as illustrations only.

### Exploratory history test

After the sign search, before testing other shifts, retain each *output history* through the last decision before its first 16 MHz excursion. For every threshold infer all stationary shifts that could have produced those same words, allowing a different value at each cut. Bound how much one ladder segment must change under the assumed nonclipped 0.25 LSB trim and a total shift bounded by 0.249975 LSB. Fix the end taps. Test 0.04 LSB per segment first. Seek an explicit feasible construction if that limit suffices or at a larger segment error if it fails. A negative result here excludes one history, with no implication about other paths to an excursion.

### Exploratory superposition test

The first resolved excess was the DAC3 M branch for the nominal 8→15 transition. Hold the same preload. Activate either DAC alone, both, or neither, keeping the same command times. Compare the paired branch charge to the sum of separately excited incremental charges with the hold background removed. A linear superposition must give zero for that interaction. Keep the original gates and model. Repeat at the two finer steps used for resolving open comparisons. This is a local diagnostic after observing the failure.
