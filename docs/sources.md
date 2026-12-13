# What the journal specifies

The nine printed pages were checked visually, including the small gain labels, summing signs, plot labels and Table I. The byline is Gerhard Mitteregger, Christian Ebner, Stephan Mechnig, Thomas Blon, Christophe Holuigue and Ernesto Romani. The title is *A 20-mW 640-MHz CMOS Continuous-Time ΣΔ ADC With 20-MHz Signal Bandwidth, 80-dB Dynamic Range and 12-bit ENOB*. The issue is *IEEE Journal of Solid-State Circuits* **41**(12), December 2006, pp. 2641–2649, [DOI 10.1109/JSSC.2006.884332](https://doi.org/10.1109/JSSC.2006.884332). The [DBLP issue index](https://dblp.org/db/journals/jssc/jssc41.html) corroborates the title, byline and pages.

The [claim inventory](../data/claims.csv) maps F01–F19 to each printed figure. E1–E3 are local names for the three **unnumbered** displays on p. 2642. E4 and E5 cover hold conversion and the discrete difference block. RC, PN and FOM cover additional mathematical relations. Table I entries are indexed by quantity. A disposition describes which checks are possible. The four power allocations have their own category because the per-block test method is unspecified. The [parameter ledger](../data/parameters.csv) separates printed values, deductions, working assumptions and missing inputs. An “unspecified” row records the result of checking for a value. It supplies no default.

In both tables, `r1` denotes a reporting increment of one displayed unit and `r0.1` one tenth. Under nearest rounding, the corresponding half-widths are 0.5 and 0.05. These are conditional rounding allowances only. The paper supplies no repeatability estimates for the chip tests. Nominal frequencies set the reconstruction timebase. They do not establish exact tone coherence or clock accuracy.

## Read the equations on their own time grids

Use a positive return ratio with a subtracting summer. Write $T$ for the 640 MHz clock period and $w$ for a **one-step advance on the half-period grid**, so $w^2=z$. The following is a compact transcription in our notation. Primes denote resampling, never differentiation.

| Printed location | Relation to reconstruct |
|---|---|
| p. 2642, lower left | $H(z)=1/\mathrm{NTF}(z)-1=B(z)/A(z)$, monic $A$ of degree $n$, $B$ of degree at most $n-1$ |
| p. 2642, upper right | Resample from $T$ to $T/2$ to obtain $H'(w)=B'(w)/A'(w)$ with the same degree convention. A substitution alone would not perform this conversion. |
| p. 2642, across bottom | $L(w)=wH'(w)=D+R(w)/A'(w)$ with $D=b'_{n-1}$ and $R=wB'-DA'$. The physical delay contributes $w^{-1}$. |
| p. 2642, right column | Invert the ZOH discretization on the half grid. Two consecutive half intervals at the same level form one NRZ code hold. |

Thus $R_0=-Da'_0$ and $R_j=b'_{j-1}-Da'_j$ for $1\le j<n$. The inline equality for $k_{3fb}$ in the right column uses an unprimed subscripted coefficient. We use the **primed** coefficient consistently with the immediately preceding constant, the polynomial division and Fig. 4. This specifies the convention unambiguously without assuming equal leading coefficients on different grids. Fig. 2 constrains magnitude, with an approximate 12 dB maximum and an in-band notch. There is no numeric polynomial or unique realization in the article.

## Map the circuit to signed paths

On p. 2642 Fig. 1, take stages $x_1,x_2,x_3$ in forward order and let $d$ be the half-cycle delayed NRZ signal. With the displayed $k_{ji}/(sT)$ integrators, read the successive inputs as $u-k_{1fb}d$, $x_1-k_{zfb}x_3$ and $x_2+k_{4ff}x_1-k_{2fb}d$. The ideal flash input is $x_3-k_{3fb}d$. The local return comes from the third state **before** the direct summer. A wire crossing without a junction on the drawing does not add another DAC input to stage 2.

Figs. 3–5 on p. 2643 and Fig. 12 on p. 2646 show how to realize this timing. The first latch drives DAC1 and DAC2. The complementary latch adds another half cycle for DAC3. DAC2 supplies the ordinary final-stage feedback **and** the early component of the difference. In Fig. 5 the early component minus the late component is positive for an upward step. The overall feedback polarity is set by Fig. 1. Subtracting all of DAC2 as if it were dedicated to the difference would lose an ordinary feedback term.

Fig. 4 starts with $D$ and moves the path through an ideal integrator $\omega_n/s$ using $Ds/\omega_n$. The bottom block is labelled $D(1-z^{-1/2})/(\omega_n t_s)$ with $t_d=t_s/2$. Keep the pulse width, DAC current scale and integrator gain explicit. For equal unit holds, the difference has nonzero duration $T/2$ at each transition. Its isolated integrated contribution is proportional to that duration. The sampled identity requires matching the history and the area. Closing the local $k_{zfb}$ path also couples the third state back into the second between decisions. A check of the final integrator by itself cannot establish equality of those state trajectories.

## Separate the experiments

- **Timebase.** Table I gives 640 MHz internal, 40 MS/s output and 0–20 MHz input. The output rate varies over 20–40 MS/s in the abstract. Figs. 15–16 show a 20 MHz upper limit. At the high output rate the long FFT spacing is 19.0735 Hz, consistent with the approximate 20 Hz on p. 2648. The inference is weaker for Fig. 15. Neither caption gives a separate record rate.
- **Stimulus.** Section IV on p. 2647 specifies a 40 MHz crystal reference, a 1:1 transformer, up to 1.6 V peak-to-peak differential, and Kaiser $\beta=17$. The paper does not give the scaling between volts, internal codes and the graph's dB origin. Nominal 4 and 16 MHz correspond to fractional bins 3276.8 and 838860.8 at the assumed output rate. The 4 MHz fifth harmonic falls on the 20 MHz band boundary if the printed tone is exact.
- **Metrics.** Section IV defines the range by SNR strictly above 0 dB. Fig. 17 also marks its high endpoint near the knee, with some positive-SNR points beyond it. Preserve that endpoint when comparing the annotated 80 dB span. Table I gives a peak SNDR without a tone label. Combining SNR and THD assumes coincident operating conditions and disjoint noise and harmonic power.
- **Different signal paths.** The 620 MHz blocker on pp. 2643–2644 is a modulator simulation. Fig. 18 is a measured 1–37 MHz sweep of the converter. Output folding about 20 MHz and the digital filter both matter. Fig. 14 is a clock simulation in dBc/Hz. Fig. 16 shows an ADC output spectrum with an upper-sideband inset. The nominal 19 dB shift is downward from clock density to the 16 MHz tone's nominal 20 Hz bin. Window normalization, reference noise and the underlying converter floor limit interpretation of the residual.
- **Power.** Table I lists 54 mW across four rows. Sections IV–V report 58 mW for the ADC. Assuming one accounting boundary and rounding each figure to the nearest milliwatt leaves 1.5–6.5 mW unassigned. If 58 mW covers only the 1.2 V supply, exclude the 4 mW I/O row and the residual becomes 8 mW (6–10 mW with rounding). The text mentions reference generation and the table separately labels 1.8 V I/O. Neither determines how the difference was booked. The conclusion uses 20 mW for the modulator figure of merit. The 1.2 mW input pair on p. 2644 is a subcomponent.

## Companion work and corrections

- [ISSCC 2006, DOI 10.1109/ISSCC.2006.1696042](https://doi.org/10.1109/ISSCC.2006.1696042), pp. 131–140, is reference 15 on journal p. 2649. The [conference index](https://dblp.org/db/conf/isscc/isscc2006.html) adds A. Melodia and V. Melini. The title's 14b descriptor is distinct from the 4-bit internal quantizer and 12-bit effective resolution. The [indexed abstract](https://www.researchgate.net/publication/224648437_A_14b_20mW_640MHz_CMOS_CT_spl_Deltaspl_Sigma_ADC_with_20MHz_Signal_Bandwidth_and_12b_ENOB) reports 74 dB SINAD and 20 mW at 40 MS/s, consistent with the journal's modulator summary. Only the conference metadata and abstract were checked. We count the two publications as one design lineage.
- [US 2007/0139240 A1](https://patents.google.com/patent/US20070139240A1/en), G. Mitteregger and C. Ebner, published 21 June 2007, Figs. 1–3 and claims 1–4, 6 and 8, supports the two sequential half-cycle delays, current subtraction into an integrator and thermometer coding. Its example fixes neither the tape-out current ratios nor the journal NTF.
- A public index search on 2026-12-12 for the journal DOI, first author and title fragments with *correction*, *erratum*, *errata* and *corrigendum* found no matching correction. Searches included IEEE Xplore and DBLP domain filters. Direct publisher and Crossref records were unavailable for an exhaustive update check. A later notice explicitly tied to this DOI would supersede this finding.

## Optional offline check

With Poppler installed, set `PAPER` to a local copy kept outside the checkout. From the repository root run

```sh
python tools/verify_source.py < "$PAPER"
```

Only standard input is read. The command tests bibliographic markers, page sequence and caption labels in memory, printing no excerpts. Different text layers may need manual inspection. This is an identification aid. Check the three mathematical displays, Fig. 4 gain labels, Table I and the inequalities in Sections III–IV visually. Public builds do not need the paper.
