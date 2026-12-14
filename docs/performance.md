# From normalized codes to the measurement plots

[Comparison table with evidence categories](../results/comparison.csv) · [45 sparse readings and uncertainty estimates](../data/anchors.csv) · [Analyzer definitions and reading methods](metrology.md)

**Phase IV update.** We reran both tone lengths at seven nominal drive settings with two filters and checked level dependence at 3.68 MHz. The [primary spectral study](phase-iv-spectra.md) records all misses and stops. Even allowing an arbitrary vertical shift, the seven rising markers are [incompatible with the four initial synthetic curves](phase-iv-review-spectra.md) on the specified horizontal grid. The [timing experiment](phase-iv-timing.md) also reveals how a periodic word sequence can distort a jitter comparison. See the [results guide](phase-iv-results.md#where-the-spectral-comparison-ends) for the limits of the comparison.

The spectra below use a **conditional full-scale mapping**. We assign the reported maximum differential 1.6 V peak-to-peak to a sine peak of $10^{-4/20}=0.6310$ in outer-code units. The paper gives no reference-to-DAC ratio. The nearby knee in Fig. 17 motivated a representative operating point. This is a scenario choice informed by the paper, never independent validation of the knee. An FFT line below 0 dB does not by itself establish backoff. [Headroom sensitivity](../results/headroom.csv) varies the mapping from −6 to 0 dB at both tones with 32,768 output points. Unit peak crosses the state guard in 236 and 34 clocks respectively in the unprotected model.

## Frequency records

We now use [32 starting phases](ensemble.md) per tone at −4 dB. The model columns below are medians, with the 10th–90th percentiles across that grid. All records use **32,768 outputs**, so the 16 MHz ensemble is shorter than the paper-length example. The ledger uses these ensembles for model SNR, THD, SNDR and ENOB. The distributions describe a deterministic sweep. They are not uncertainty bounds on the measurement.

| Tone | Published SNR | Wide FIR SNR, dB | Wide FIR SNDR, dB | Early FIR SNDR, dB |
|---|---:|---:|---:|---:|
| 4 MHz | 76 dB | 88.5 [88.3, 89.6] | 88.2 [87.9, 88.6] | 89.7 [88.8, 90.1] |
| 16 MHz | 76 dB | 89.6 [88.4, 91.4] | 89.5 [87.8, 91.2] | 90.6 [89.2, 91.7] |

SNR excludes harmonic bins, so a periodic output dominated by harmonics can give an exceptionally high SNR even when SNDR remains ordinary. That is why we show both and prefer medians. The [detuned controls](../results/ensemble_summary.csv) use ±13 kHz. Moving the FIR cutoff earlier removes much of the shaped noise near 20 MHz. The roughly 1.4 dB difference in the 4 MHz zero-phase SNR is a **filter effect**. It cannot quantify uncertainty in the loop coefficients.

### Original record lengths, one zero-phase trajectory each

| Tone | Output samples | Spacing | Kaiser noise width | Observed pattern in the ideal model |
|---|---:|---:|---:|---|
| 4 MHz | 32,768 | 1,220.70 Hz | 2,894.59 Hz | Short 320-clock suffix |
| 16 MHz | 2,097,152 | 19.0735 Hz | 45.2266 Hz | Long 520-clock repetition |

Both nominal frequencies are 0.2 bins below the nearest center. Table I gives 40 MS/s at the high-rate operating point. The plot limits and long-record spacing support this capture-rate inference. Section IV gives Kaiser β = 17. Generate the continuous tones at the CT input, integrate between events and take one code per modulator clock. Discard 4,096 raw clocks, apply the FIR with full history and lookahead, compensate group delay and take every sixteenth sample. The wide filter uses 2,049 taps, 20 MHz cutoff and β = 9. The early filter uses 1,025 taps, 19 MHz and β = 8. These symmetric unity-DC Kaiser designs illustrate sensitivity. They place no bounds on the actual decimator.

The [record table](../results/records.csv) distinguishes the output from the 640 MHz raw records. Raw FFTs use the first 524,288 or 1,048,576 post-settling codes, respectively. The much longer 16 MHz output record uses 33,554,432 raw clocks plus startup and FIR margin. [Plot data](../results/bins.csv) store the maximum bin, arithmetic mean power and mean non-line in-band power for each bucket. No paper spectrum was ingested. Mean residual excludes DC, fundamental and selected harmonics. A bucket without residual bins has an empty value.

![Two output spectra, modulator spectra and the density conversion for the upper sideband](../figures/spectra.png)

**Why the floor differs.** If the same 76 dB integrated noise were spread evenly across the band, mean power per bin would be −118.14 and −136.21 dBc, an 18.06 dB shift. A longer transform changes resolution. It cannot reduce the integrated noise by that arithmetic alone. The simulated 16 MHz record instead contains regularly spaced lines. After 11,597 post-settling raw samples, every remaining code equals the one 520 clocks later wherever both samples exist. This covers 64,505 complete repeats. The decimated sequence then repeats every 65 outputs. The plotted troughs can be dominated by window leakage.

The [period check](../results/periodicity.csv) tested those lags on finite records after inspecting the nominal run. At 32,768 outputs the 16 MHz baseline gives 91.4 dB SNDR. Changing initial phase by 0.13 rad gives 88.2 dB and shifting the tone by 200 Hz gives 88.9 dB. Neither control retains that terminal repetition. This is a property of the deterministic quantized model and specific floating-point run. It does not establish periodic internal analog states or forecast a silicon spur. The 4 MHz tone shows only a short 320-clock repeating suffix. The ideal loop omits broadband device noise, nonlinearity, mismatch, actual clock noise and output rounding.

**What counts as distortion.** In the 4 MHz measurement the visible H2–H4 tops imply approximately −78.30 dB relative to the fundamental. Including the uncertain 20 MHz endpoint yields −77.27 dB. Both estimates allow −78 dB once reading uncertainty is included. The endpoint depends on phase, and nominally higher harmonics can fold onto existing lines. Our wide-filter output gives −104.7 dB from the ±6-bin masks through H5. This number includes noise under the masks. It is not a device-linearity estimate. Reclassifying the H4 and H5 bins from distortion to noise changes SNR by about 0.02 dB with unchanged SNDR. [Guard and order sensitivity](../results/masks.csv)

At 16 MHz the 640 MHz record has no in-band H2–H5 bins, so its THD field is blank. At 40 MS/s, H2 and H3 coincide at 8 MHz, H4 aliases into the carrier and H5 into DC. The exceptionally small power in the remaining mask describes this ideal periodic sequence only. The 4 MHz plotted line tops are shifted relative to the carrier top by a further −3.845 dB for comparison to the integrated carrier in power-per-bin scaling. The same procedure uses the 16 MHz carrier for its panel. Error bars mark reading uncertainty on each line. A common carrier-reference uncertainty also applies.

## Dynamic range and aliases

![Level sweeps, overload knee, conversion gain and aliases](../figures/measurements.png)

Fig. 17 defines dynamic range with SNR above zero. The first two sparse points interpolate to −82.88 dB. The marked upper end is near peak SNR at −3.2 dB, giving **79.68 dB** and a conservative graphical range of **77.70–81.67 dB** to that peak. The last sampled marker still has positive SNR. A literal upper zero crossing cannot be read. The ascending slope is 0.956 dB/dB from seven readings.

**What could the slope mean?** The seven rising markers give 0.956 dB/dB versus 1.003 on the model’s zero-phase grid from −85 to −3.2 dB. Under a constant signal gain, input level minus SNR estimates the input-referred noise level. That proxy rises 3.9 dB from the first to the peak marker. Allowing the stated graphical errors independently gives 0.9–6.9 dB. Straight lines intersecting all seven reading boxes have slopes 0.927–0.987. [Exact reading-box calculation](../results/reading_checks.json) · [Display experiments](ensemble.md#how-a-graph-can-shift-the-comparison). These limits exclude axis stretch, gain compression, detector behavior and uncertainty about which marks to count. We cannot attribute this rise uniquely to device noise.

The [3.68 MHz trace](../results/amplitude.csv) uses 16,384 output samples per point, with no broadband device noise. Below −91 dB the original zero-phase trace loses its carrier. At −92 dB, all 16 starts in the follow-up end in a four-code pattern. This is a dead zone of our undithered model. We removed its crossing, span and single-start peak comparisons from the ledger. The fitted curve in panel A adds an uncorrelated equivalent input noise power at −83 dB in quadrature. The [separate dither experiment](ensemble.md#does-a-tiny-tone-measure-a-noise-floor) adds noise before quantization and changes the codes themselves. Neither sets a measured DR.

We also reran the [nine Fig. 17 levels](../results/amplitude_probes.csv) at their exact marker centers, each with 16 phases and three frequencies (3.68 MHz and ±13 kHz). These runs include 4,096 startup and 1,024 FIR lookahead clocks. We report the median SNR of resolved carriers and count every stop and unresolved carrier. At −1.3 dB and nominal frequency, six starts stopped and ten finished. Every start crossed the quantizer limit. The high SNR of survivors cannot represent all starts. See [equal-horizon experiments](ensemble.md#when-does-a-run-stop) and the [illustrative protection switch](methods.md) in panel B.

The [frequency sweep](../results/alias.csv) covers 1–37 MHz with finer sampling around 20 MHz. For Fig. 18 the dashed abscissa is interpreted as $40-f_{in}$ in MHz. Each linear prediction propagates the original CT frequency through the loop and evaluates the selected FIR at the sampled line. The lines connect evaluated points, so individual stopband minima may be missed. We also project 64,000 raw codes and 4,000 outputs at the exact tone frequencies with peak 0.25 and phase 0.31 rad. Some grid points span half-integer cycles. In those cases the double-frequency image is still orthogonal, except at Nyquist. The Nyquist output projection is omitted for ordinary complex-amplitude estimates. A plotted linear FIR gain there refers to the pre-fold line. The filter dominates rejection around the transition and in the stopband. Neither chosen filter reproduces the measured response uniquely.

**How much does the horizontal reading matter?** We evaluated [513 frequencies per uncertainty interval](../results/registration.csv) and repeated the comparison on alternate grid points. Near 20 ± 0.5 MHz the wide-filter prediction ranges from −26.36 to +0.65 dB. The early filter never reaches the graphical −3.5 ± 3 dB band there. Near 22.2 ± 0.55 MHz the wide filter misses the indicated −82.5 ± 3 dB band, while the early filter can graze it. Neither filter reaches the dashed −40 ± 4 dB reading near 18.4 MHz folded output. This separates registration sensitivity from lack of a matching filter. Hit counts describe sampled overlap, not probabilities or certified extrema. Narrow nulls can fall between grid points.

For this check we independently form the complex signal path directly from the NTF and CT numerator. With normalized $s=j2\pi f/f_s$, divide each factor $e^s-e^\lambda$ by $s-\lambda$ for $\lambda=0,\pm j\omega$, using the analytic limit at equality. This avoids singularities where the loop filter poles meet the NTF zeros. The [independent frequency evaluation](../registration.py) is checked against the simultaneous closed-state solution at every anchor center.

**Separate 620 MHz test.** Section III.A.1 describes a simulation at the modulator input. Evaluate the CT path at 620 MHz and the sampled noise transfer at its 20 MHz image. E1 gives about −26.81 − 46.17 = **−72.98 dB** raw, versus the reported −78 dBFS for a full-scale interferer. The ten designs give −73.55 to −72.43 dB. At exactly 20 MHz after rate reduction, phase decides how much of the sinusoid survives. The [reviewer's 16-phase experiment](../review/postfreeze.py) at unit input peak gives −74.69 to −69.89 dB on the raw line and −95.05 to −76.22 dB at the wide-filter Nyquist output, normalized to full-scale sine RMS. These are different observation ports. The signal path and original analog model are insufficiently specified for an error claim.

## Phase noise

Small timing fluctuations give a tone phase error $2\pi f\Delta t$. Relative to the clock phase, the tone's sideband power is scaled by $(16/640)^2$. For a **single** sideband of locally constant density the correction is

$$20\log_{10}(16/640)+10\log_{10}(B/1\,\mathrm{Hz}).$$

This is **−19.031 dB** from the simulated clock density to the nominal 20 Hz output bin, or −19.237 dB for the actual spacing. A coherent-gain plot instead uses ENBW and gives −15.487 dB. Changing normalization also changes the inferred carrier. At 200 kHz offset a common main/inset ordinate gives an apparent residual of +7.09 dB with either consistent convention. Reading limits alone are about ±5 dB on that comparison. The paper's 5 dB residual is plausible locally. Its exact offset, external reference contribution and underlying converter floor remain unresolved. The low-offset readings do not support treating 5 dB as a broad constant. [Detailed arithmetic](metrology.md) · [numerical record](../results/anchors.json)

## Timing sensitivity at equal RMS

**Follow-up using Fig. 14.** The [new clock experiment](clock.md) integrates coarse simulation readings and compares shaped and white timing at equal RMS. Its 337 fs result uses an assumed 100 Hz–320 MHz band. The 284–401 fs sensitivity to a ±1.5 dB level shift includes 400 fs near its upper end. At 4 MHz, 131,072 clocks and 400 fs RMS, the shaped main-edge perturbation costs 0.4 ± 0.4 dB and the white case 1.5 ± 0.5 dB across four phases and four seeds. These are paired losses in SNDR. They reflect an ideal direct path with no timing model for the two-DAC implementation.

### Original single-phase timing controls

![Jitter results by perturbation and record length](../figures/jitter.png)

This extension uses the ideal direct E1 implementation at 4 MHz and −4 dB. Move both ordinary feedback branches together, or move the flash aperture alone while the DAC edge stays put. Shared cases move the decision aperture and its associated edge by the same perturbation. No reference spectrum, individual current-cell skew or jittered decimator is implied. The slow case filters Gaussian offsets with a single pole at 0.995. The fast case uses independent Gaussian draws before centering and normalization. Each history including startup has 400 fs RMS, or 0.000256 T. The [actual retained values](../results/jitter.csv) differ slightly. Shorter records reuse the same random prefixes with separate normalization.

For a shifted edge at $\delta+e$, add $(y_n-y_{n-1})\int_{1-\delta-e}^{1-\delta} \exp(A t)(1,0,r)^T\,dt$ to the nominal map. The implementation uses a midpoint sine and cosine with sinc factor for exact integration. At the aperture evaluate the local CT trajectory through cubic order. Forcing the same word history in DOP853 gave peak discrepancies below $10^{-10}$ over the tested jitter offsets and frequencies. The production sweep is at the lower stress frequency.

At 131,072 clocks the quiet baseline gives 88.0 dB SNDR. Across four seeds the aperture-only mean is 88.0 dB, fast DAC-edge mean 86.1 dB and slow DAC-edge mean 87.6 dB. At 32,768 clocks the latter two are 86.4 and 87.5 dB. The direction of the edge-correlation effect persists. Small differences between shared and unshared timing are less persuasive given seed spread. The white case is a stress scenario. There is no proof that it bounds every timing spectrum. These are [descriptive ranges](../results/jitter_summary.csv), with no claim to a measured PLL spectrum. A measured cross-spectrum of aperture and DAC timing would constrain this experiment more than another integrated jitter number.

## Power and effective resolution

At common operating conditions with disjoint noise and distortion, $-10\log_{10}(10^{-7.6}+10^{-7.8})=73.876$ dB. Half-dB rounding of both inputs gives 73.376–74.376 dB. An ideal full-scale sine gives $(74-10\log_{10}1.5)/(20\log_{10}2)=11.999$ bits. From the unrounded combined ratio the result is 11.978 bits. [Arithmetic record](../results/summary.json)

| Boundary | Power | At 12 ENOB and 2 BW = 40 MS/s |
|---|---:|---:|
| Modulator | 20 mW | 122.07 fJ/step |
| ADC total | 58 mW | 354.00 fJ/step |

The modulator figure from the combined unrounded ratio is 123.95 fJ/step. If 20 mW and 74 dB are rounded to nearest integer with the bandwidth fixed, the corresponding range is 112.47–132.66 fJ/step. The conversion rate in this definition is twice the bandwidth, distinct from the internal 640 MHz. Table I also lists the decimator at 18 mW, PLL at 12 mW and 1.8 V I/O at 4 mW. With the 20 mW modulator these total 54 mW. Rounding alone leaves 1.5–6.5 mW unassigned if the scopes coincide. If 58 mW refers only to the 1.2 V rail, exclude the 1.8 V I/O row. The remaining rows sum to 50 mW and the residual is **8 mW**, or 6–10 mW including rounding of all four numbers. Both alternatives are computed from the [claim inventory](../data/claims.csv). Reference generation and supply boundaries are plausible considerations. The available information cannot assign the difference.
