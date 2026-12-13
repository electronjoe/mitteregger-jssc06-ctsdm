# Reading the output spectra and amplitude sweep

**The published ratios agree arithmetically.** Combining 76 dB SNR and −78 dB THD for the same 4 MHz tone gives 73.88 dB SNDR. At full scale, 74 dB gives 11.999 effective bits. The plotted harmonics and signal range support those rounded numbers. The available plots leave the exact harmonic masks, amplitude reference and reference-clock contribution unresolved.

This audit uses [Mitteregger et al., JSSC 41, 2641–2649 (2006)](https://doi.org/10.1109/JSSC.2006.884332), especially pp. 2647–2648, Sec. IV, Figs. 14–18 and Table I. It runs independently of any loop model. The analyzer and ten synthetic tests were frozen on 2026-12-12 before viewing any model results. The separate arithmetic audit adds four tests, including full-length synthetic records. Reproduce from the repository root with

```sh
python -m unittest discover -s tests -p 'test_meter.py' -v
python -m unittest discover -s tests -p 'test_anchor_checks.py' -v
python anchor_checks.py
```

The audit reports sensitivity triples in the order **nominal, low, high**. These ranges describe reading uncertainty. The journal gives no raw captures, replicate statistics or calibrated measurement error bars here.

## Independent measurement convention

The 640 MHz modulator has OSR 16 for a 20 MHz low-pass band. For the published output spectra use 40 MS/s, the conversion rate in Table I. This choice agrees with the 20 MHz Nyquist limit and the approximately 20 Hz spacing in Fig. 16. A raw 640 MS/s FFT of that same length would have 305.18 Hz spacing. The laboratory reference was a 40 MHz crystal oscillator. The differential input reached 1.6 V peak-to-peak, equivalent to 0.8 V peak. A normalized model needs its own explicit voltage and full-scale mapping.

Call [meter.analyze](../meter.py) with the real record, sample rate, actual tone frequency, upper band edge in Hz and full-scale **sine peak** in sample units. Remove settling with `discard` before the FFT. The remaining length is the transform length. Use `spectrum=True` for arrays. The symmetric Kaiser window uses the reported β = 17. The exact endpoint construction, FFT power display and masks are our conventions.

For weights $w$, coherent gain $g=\sum w/N$ and equivalent noise bandwidth $E=N\sum w^2/(\sum w)^2$ in bins, define

$$
X_k=\operatorname{DFT}\{w(x-\bar x)\}_k,\qquad
p_k=\frac{c_k |X_k|^2}{N\sum w^2},\qquad
P_\mathrm{FS}=A_\mathrm{FS}^2/2.
$$

Here $c_k=2$ except at DC and the even-length Nyquist bin, where it is 1. Parseval gives $\sum p_k=\sum w^2(x-\bar x)^2/\sum w^2$. The lower-level `periodogram` retains DC. Integrate the `power` array directly. For a power-per-bin plot use $10\log_{10}(p_k/P_\mathrm{FS})$. The alternative `spectrum_dbfs` display uses $E p_k$ in that ratio so a coherent full-scale sine peaks at 0 dBFS. Summing this display in linear units requires division by $E$.

| Mask value | Allocation |
|---|---|
| 0 | Exclude DC and its guard, and bin centers above the requested band. |
| 1 | Sum the bins around the nearest carrier bin as signal $S$. |
| 2 | Sum the distinct folded harmonic masks as distortion $D$. |
| 3 | Sum every remaining in-band bin as noise $U$, including unclassified spurs. |

The default guard is six neighbors per side, rounding up the Kaiser first-null estimate $\sqrt{1+(\beta/\pi)^2}$. At a band edge the mask is clipped. For coherent boxcar tests use `beta=0`, which defaults to zero guard. In short records, masked noise can bias SNR high. A larger guard also removes close-in sidebands. There is no interpolation of missing noise bins. Provide the actual tone frequency, since even a four-bin error can spoil the result. An unresolved overlap of distinct lines raises an exception. Exact collisions remain in the first assigned bin group, with H0 denoting DC. Review `lines` and `mask` when interpreting an edge case.

- SNR, THD and SNDR use $10\log_{10}$ of $S/U$, $D/S$ and $S/(U+D)$, respectively. Moving a harmonic between distortion and noise preserves SNDR. At fixed signal power, rounding the stated SNR and THD to the nearest dB permits 73.38–74.38 dB SNDR.
- SFDR uses the signal divided by the residual power in one guard-width neighborhood on both sides of the strongest remaining bin. Multiple close spurs can form one cluster.
- ENOB is $(\mathrm{SNDR}-10\log_{10}1.5)/(20\log_{10}2)$. The optional `enob_corrected` first subtracts the measured carrier level in dBFS. That extrapolation assumes fixed additive error power. It is unreliable in overload.
- Dynamic range requires a level sweep. The plotted criterion is positive SNR. Record both the low crossing and the rule for terminating the useful input range.

Tests cover even and odd lengths, Parseval, DC, Nyquist, known powers, transient trimming, band limits, folded collisions and guard selection. Independent least-squares fits use DC plus both quadratures at known frequencies. For synthetic lines spanning fractional-bin offsets from 0 to 0.88 the ratio tolerance is 0.0001 dB. With seeded white noise the FFT and unweighted time fit allow 0.15 dB, reflecting different time weights and masked noise. A clean nominal sine alone yields about 138 dB SNDR under these masks. That finite value reflects window leakage.

## Spectra and distortion, Figs. 15–16

| Input | Output samples | Bin spacing | Gain $g$ | $E$ in bins | Effective width | Peak, dBFS/bin |
|---|---:|---:|---:|---:|---:|---:|
| 4 MHz | 32,768 | 1220.703 Hz | 0.301668 | 2.371247 | 2894.59 Hz | −3.845 |
| 16 MHz | 2,097,152 | 19.0735 Hz | 0.301677 | 2.371176 | 45.2266 Hz | −3.845 |

Both nominal tones land 0.2 bin below the nearest center. The last column comes from a direct cosine projection at that center for a unit full-scale sine, independently checked with the FFT. The coherent-gain display would peak near −0.095 dBFS in both cases. Plotted tops near −3 ± 1 and −4.7 ± 1.5 dB are compatible with the power-per-bin convention. This is supporting evidence only. Actual frequencies, output gain and ordinate reference can change the comparison.

For spectrally flat noise distributed over the output band at 76 dB integrated SNR, the expected mean bin power relative to integrated carrier power is $-76-10\log_{10}(N/2)$ dBc, approximately −118.14 and −136.21 dBc. The coherent-gain display raises each by 3.75 dB. A 64-fold record increase lowers the mean noise per bin by 18.06 dB at constant SNR. The visible trace envelope, especially a crowded or averaged spectrum, need not coincide with the mean linear bin power.

At 4 MHz the default H2–H5 masks land at 8, 12, 16 and 20 MHz. The fifth harmonic is at Nyquist, where sampling phase can suppress or enhance it. A Nyquist cosine of peak $A$ contributes $A^2$ at zero phase. A sine at zero phase vanishes. From the sparse top readings, subtract the carrier level and sum the resulting linear power ratios.

| Included lines | Apparent THD | Reading envelope |
|---|---:|---:|
| H2–H4 | −78.30 dB | −80.83 to −75.78 dB |
| H2–H5 | −77.27 dB | −80.21 to −74.09 dB |

Both readings admit −78 dB. They are proxies because individual tops miss lobe energy, and the plotted endpoint overlaps the frame. At 16 MHz, H2 and H3 coincide at 8 MHz, H4 folds onto the carrier and H5 onto DC. Coincident amplitudes add with phase. The individual distortion orders cannot be recovered from these samples alone. A visible 4 MHz spur in Fig. 16 also falls outside these harmonic assignments.

## Dynamic range, Fig. 17

At 3.68 MHz, seven ascending markers yield a fitted slope of 0.956 dB/dB and a zero crossing at −82.85 dB. Interpolating only the two bracketing markers gives −82.88 dB, with adverse reading limits −84.37 to −81.40 dB. The peak marker lies at input −3.2 ± 0.5 dB and SNR 75.7 ± 1 dB. The resulting span to peak is 79.68 dB, or 77.70–81.67 dB with endpoint uncertainties. The drawn range arrow spans roughly −83 to −3.7 dB, consistent with the stated 80 dB.

Above the knee the response drops steeply. At about −1.3 dB input the plotted SNR is still about 28 dB. The upper zero crossing is unobserved. Using the peak as an upper endpoint explains the annotated range but adds a convention to the positive-SNR criterion. Do not silently align the peak to 0 dBFS. If the model is translated horizontally to align peaks, the aligned peak location is a calibration target. The low-level slope, overload drop and span remain useful checks.

## Clock phase noise, Fig. 14 and Fig. 16 inset

A timing fluctuation $\delta t$ produces phase excursions $2\pi f_\mathrm{clk}\delta t$ on the clock and $2\pi f_\mathrm{in}\delta t$ on the sampled tone. For small phase noise at a fixed offset, clock single-sideband density in dBc/Hz converts to an upper-sideband power relative to the carrier by adding

$$
20\log_{10}(16/640)+10\log_{10}(B/1\,\mathrm{Hz}).
$$

The sign is negative in the clock-to-output direction. Using both sidebands would add 3.01 dB for symmetric noise. Figure 16 shows the upper side only. The conversion presumes locally flat density across one bin and a sampling-time mechanism. DAC pulse jitter needs a separate model.

| Width $B$ | Shift | Apparent residual at +200 kHz |
|---|---:|---:|
| Nominal 20 Hz | −19.03 dB | +6.03 dB |
| Actual spacing 19.0735 Hz | −19.24 dB | +6.24 dB |
| Coherent-gain width 45.2266 Hz | −15.49 dB | +2.49 dB |

The last column provisionally takes the inset as carrier-relative. The background is about −129 ± 2 dB near the broad peak, against the simulated clock's −116 ± 1.5 dBc/Hz. Reading limits alone allow ±3.5 dB on that difference. Removing a hypothetical flat −136 dB contribution in linear power lowers the nominal gap to 5.06 dB. The distant background is only a sensitivity estimate. No independent floor measurement or reference-clock spectrum is available here.

A second interpretation assumes a shared power scale for the main and inset plots. Subtract the predicted full-scale peak from the observed top to estimate integrated carrier level. Under this assumption, using the actual spacing with power-per-bin scaling gives **+7.09 dB**, exactly the same as using the effective width with coherent-gain scaling. The window factor cancels. The extra carrier reading adds about ±1.5 dB. Near 1 kHz the uncorrected nominal gap exceeds 30 dB, so a single 5 dB offset does not describe the entire trace. A local difference of that order is plausible. Separating PLL, external clock and converter noise would require a calibrated spectrum and reference measurement.

## Reading uncertainty and alias response

[The sparse anchors](../data/anchors.csv) distinguish design, simulation and measurement. To check a point, interpolate between neighboring grid lines on a rendered journal page. Use logarithmic horizontal interpolation for Figs. 2, 14, the Fig. 16 inset and Fig. 18. The main FFT panels and Fig. 17 use linear horizontal coordinates. All vertical axes are linear in dB. Read the middle of the stroke or marker, the visible top for resolved FFT lines, and the background away from narrow spikes in the inset.

The tabulated half-widths account for stroke width, grid registration, endpoint overlap and visual spread. A typical Fig. 17 marker spans about 1 dB horizontally and 2 dB vertically. For Fig. 2 use roughly 2% frequency tolerance, for the offset panels 5%, and for Fig. 18 about 2.5%. Compare predictions over the entire horizontal interval before applying vertical tolerances on steep slopes. The Fig. 2 notch near 15.5 MHz is censored at −80 dB. Only the notch location and an upper bound on its magnitude are recoverable there.

**The display can bias a floor reading.** For a single unaveraged Gaussian-noise periodogram, an interior bin with unit mean power is approximately exponential. Its mean on a log scale is $-10\gamma/\ln(10)$, about −2.51 dB, and its median is $10\log_{10}(\ln 2)$, about −1.59 dB. The tallest visible bin depends on how many bins are displayed together. [Kaiser-window tests](../results/ensemble_metrology.json) show typical maxima near +10 and +11 dB at the two record lengths. Rendering, detector choice, averaging, correlated bins, spurs and additive background change these numbers. We apply no universal correction. The ±2 dB on an inset background reading measures visual resolution alone, so the approximately 7 dB residual cannot distinguish a 5 dB claim reliably.

For Fig. 17, a candidate nonnegative slope $m$ must permit a shared intercept in all intervals $[y_i-\Delta y_i-m(x_i+\Delta x_i),\ y_i+\Delta y_i-m(x_i-\Delta x_i)]$. Comparing each lower limit to every upper limit gives the [joint slope range](../extensions/observations.py) under those reading boxes. It tests sensitivity to local reading errors only.

In Fig. 18 the dashed trace spans approximately 3–20 MHz. With 40 MS/s output, a 20–37 MHz test input maps to $40-f_\mathrm{in}$ MHz, which explains this range. The CSV retains the drawn abscissa. For example, a dashed reading around −79 dB at 3 MHz plausibly corresponds to a 37 MHz input. The solid curve is near unity through 18 MHz, near −3.5 dB around 20 MHz, and enters strong rejection around 22 MHz. The measured response combines analog transfer, digital filtering and rate reduction. An ideal decimator or a chosen FIR can test sensitivity to the transition and stop band. Neither recovers the undisclosed filter coefficients.

**Strongest falsifier.** A calibrated output record with known tone frequency, input reference, acquisition length and documented masks could reject these conventions directly. In particular, disjoint harmonic assignments must preserve total SNDR, and consistent power and coherent-gain normalizations must give the same carrier-relative sideband result. The tests enforce both identities.
