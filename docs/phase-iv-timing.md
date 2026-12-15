# Which clock moved?

**Four paired draws.** The 576 records reuse four noise seeds across 16 frequency and phase choices and nine scenarios. The [per-seed medians](../results/phase4/diagnostics.json) for a shared clock are 1.63, 1.07, 1.14 and 1.16 dB. Aperture motion alone improved 45 of 64 comparisons as deterministic patterns changed. The pooled median describes this fixture only.

[Local data and rerun commands](phase-iv-data.md) · [Phase IV results](phase-iv-results.md)

The paired feedback current can start before or after the flash samples. That ordering matters even if both events carry the same nominal timestamp. Moving the sampling time alone occasionally *improved* measured SNDR. The largest changes coincide with the appearance or loss of repeating codes.

[Timing records](phase-iv-data.md#timingcsv) · [Chronological check](../results/phase4/timing_checks.json) · [Switched powers](../results/phase4/folding.json) · [Independent review](phase-iv-review-edges.md)

## Moving edges on the retuned pair

Use the [E1 retune](../formal/physical.md), idle reset, upper ties and no protection. The three offsets are in clock periods. $a_n$ shifts the main edge due at $n+1/2$, $b_n$ shifts the copy due at $n$ and $e_n$ shifts the decision at $n$. Hence $b_n$ acts on the **previous** word. [The C integrator](../phase4/edges.c) keeps the nominal boundary state extrapolated under the old copy. For the flash, advance this state by $e_n$ using the old branch and the continuous sine, with eight Taylor terms. When $e_n>b_n$, add

$$
J(y_{n-1}-y_{n-2})\sin(w(e_n-b_n))/w .
$$

The next boundary uses the standard matrix map plus signed rectangular pulse integrals for both edge shifts. The sine and cosine factors are evaluated at each displaced pulse midpoint with the sinc factor for its width. No edge is counted twice. The virtual peak is a diagnostic at these extrapolated boundaries. A continuous-time peak could be different.

[An independent time-ordered calculation](../phase4/timing.py) split 2,048 forced clocks into 825 before, 416 coincident and 807 after the copy. Its largest discrepancy was $3.41\times10^{-11}$. Omitting copy motion raised this to 0.179. A [separate convolution](../phase4/review_edges.py) checked another 768 decisions. Both are numerical checks over offsets below 0.01 clock.

For the autonomous test, take 4, 4.013, 16 and 16.013 MHz, each at four quarter-turn phases and −4 dB relative to DAC peak. Discard 4,096 clocks and score the next 32,768 **raw** decisions in the [20 MHz meter](../meter.py). Each of four seeds 6402200–6402203 supplies three independent Gaussian vectors $a,b,e$, centered and scaled to 400 fs RMS over the retained section. Set the first copy and aperture shift to zero. In the same-word test use the preceding main shift, so the retained copy has 399.976–400.003 fs RMS.

| Offsets $(a_n,b_n,e_n)$ | Scenario | Median SNDR loss vs matched quiet run (dB) |
|---|---|---:|
| $(0,0,0)$ | Repeated deterministic control | 0.000 |
| $(a,0,0)$ | Main only | 1.289 |
| $(0,a,0)$ | Copy only | −0.236 |
| $(0,0,a)$ | Aperture only | −0.334 |
| $(a,a,0)$ | Equal DAC shifts at the same index | 1.349 |
| $(a,a,a)$ | Shared clock | 1.259 |
| $(a_n,a_{n-1},a_n)$ | Same word on both DACs | 1.454 |
| $(a,b,e)$ | Independent | 1.378 |
| $(a,-a,0)$ | Opposite DAC shifts | 1.464 |

All 576 records completed. The 64 entries per row share controls, frequencies and draws. The spread matters more than small differences between medians. At 16 MHz and zero phase the quiet words repeat every 40 clocks. Independent motion at seed 6402203 broke that pattern, reducing measured SNDR from 137.71 to 86.28 dB. At phase π, aperture motion at seed 6402202 introduced a period-40 suffix and raised SNDR from 89.27 to 137.46 dB. A periodic residual outside the passband can have very high measured in-band SNDR. These changes depend on the finite record, numerical trajectory and meter. No universal jitter ranking follows. We did not combine moving edges with the C₂ shunt.

## Signed charge and folding

The [ngspice fixture](../phase4/folding.py) reverses transconductance every half clock. A 1 mS source charges 1.5625 pF. Voltage differences over one clock integrate the signed input in normalized time. For $k=2\pi i f/f_s$ the response of one clock is $-(\exp(k/2)-1)^2/k$. Evaluate each complex tone before taking the real sinusoidal sum. A 160-clock period carries equal peak amplitudes at 4, 8, 12, 16 and 20 MHz and/or their images at 640 MHz minus those frequencies. The two phase families use seed 6402121. Joint power retains twice the mean product of base and image signals.

Maximum timesteps $T/64,T/128,T/256$ and three signal sets gave nine errors below 0.000538 dB, against the proposed 0.2 dB limit. Dropping the switch lost 29.69 dB on the image test. Equal reflected phases can cancel coherently. Reversing one phase can instead double amplitude. This tests a known folding mechanism. It supplies no transistor noise spectrum for the converter.

~~~sh
python -m phase4.timing
python -m phase4.folding
python -m phase4.review_edges
python -m phase4.review_circuit
~~~
