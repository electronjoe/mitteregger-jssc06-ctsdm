# Clock jitter from the spectrum and in the loop

**The 400 fs figure is plausible at the precision of the plot.** Integrating a coarse reading of the simulated clock spectrum gives **337 fs RMS**. A common ±1.5 dB shift gives **284–401 fs**. The abstract's value lies near the upper end. The authors' integration limits and a calibrated clock measurement remain unavailable.

**The spectrum matters even at fixed RMS.** In the reconstructed loop, white errors on the main feedback edge cost about **1.1 dB more SNDR** than errors shaped like Fig. 14 at both test frequencies on the longer record. The white case is a severe control among those tried. It sets no universal upper bound on jitter sensitivity.

![Cumulative RMS timing error versus integration limit, and SNDR losses for three timing spectra at equal RMS](../figures/clock.png)

## Check of the clock simulation

[Mitteregger et al.](https://doi.org/10.1109/JSSC.2006.884332) report 400 fs in the abstract on p. 2641. Figure 14 on p. 2647 shows simulated phase noise for the 640 MHz clock. The [17 offsets and levels](../data/clock.csv) come from [the review of a04a3a0, finding 7 and appendix item 8](../reviews/2026-12-13-a04a3a0.md). We reused those coarse readings without redigitizing the figure. Their interpolation differs by at most 1 dB at the five nominal offsets in the [original PLL anchors](../data/anchors.csv). The checks share a graphical source.

Let $L(f)$ denote the single-sideband level in dBc/Hz and $P(f)=10^{L(f)/10}$. Linear interpolation in dB against log offset gives $P(f)=P(a)(f/a)^s$ on each interval starting at $a$. In the small-phase, symmetric-sideband approximation,

$$
\sigma_t = \frac{\sqrt{2\int P(f)\,df}}{2\pi f_\mathrm{clk}}, \qquad
\int_a^b P(f)\,df =
aP(a)\frac{(b/a)^{1+s}-1}{1+s}.
$$

At $s=-1$ the last factor becomes $\ln(b/a)$. The [implementation](../extensions/clock.py) integrates each segment analytically. The [tests](../tests/test_clock.py) also integrate on a dense grid. The factor two counts both sidebands. The [Fig. 16 inset calculation](metrology.md) uses a single upper sideband instead.

| Assumed offset range | RMS contribution |
|---|---:|
| 100 Hz to 10 MHz | 307 fs |
| 10 MHz to 320 MHz | 139 fs |
| 100 Hz to 320 MHz | 337 fs |
| 100 Hz to 100 MHz, alternate cutoff | 317 fs |

Add disjoint contributions in quadrature. The review's 320 MHz cutoff equals half the clock rate. We assume no power outside the selected band. The ±1.5 dB exercise moves every reading together by the original anchors' vertical allowance. This multiplies RMS by $10^{\pm1.5/20}$. It gives a sensitivity range only. Offset error, unresolved spurs, interpolation between points, the assumed far-offset floor and the external reference can change the answer. [Integral and band diagnostics](../results/clock.json)

## Why successive edge times matter

A feedback word's hold duration changes by $e_{n+1}-e_n$ when its nominal clock edges have time errors $e_n$. Differencing weights the power spectrum by $4\sin^2(\pi f/f_\mathrm{clk})$. Applying this weight in a separate quadrature gives an adjacent difference of **199 fs RMS** and lag-one correlation **0.826** for the unscaled spectrum. For stationary errors the difference variance is $2\sigma_t^2(1-\rho_1)$.

At **400 fs RMS** the Fig. 14 shape gives **236 fs** between successive errors, versus **566 fs** for white timing. The white case has **7.6 dB** more difference power at equal RMS, or **9.1 dB** relative to the original 337 fs estimate. Neither ratio directly predicts SNDR. The feedback error also depends on code transitions and the closed-loop response.

## Equal-RMS experiment after review

This extends the [original experiment](performance.md) after the baseline. We used Fig. 14 to shape an imposed timing disturbance. The loop coefficients and analyzer stayed fixed. Every active history has zero mean and 400 fs RMS **after** discarding 4,096 startup clocks. The original study normalized including startup. The imposed scale here is separate from the 337 fs integral.

- **White** uses independent Gaussian draws before normalization. **One pole** filters those draws with a discrete pole at 0.995. Its half-power corner is 511 kHz, near the published 450 kHz bandwidth scale on p. 2646. A single pole cannot reproduce the fourth-order PLL's peak and floor.
- **Fig. 14 shape** filters the same draws in the Fourier domain. Each positive-frequency bin gets expected power proportional to its integrated spectral mass between adjacent midpoints. We account for the single real Nyquist coefficient and discard the DC bin. Including startup, the synthesis spacing is 17.36 or 4.73 kHz. The discarded half-bin below the first boundary contains about 0.10% or 0.06% of the modeled power. These finite periodic histories cannot probe slow drift. The output analysis uses different spacings of 19.53 or 4.88 kHz and the [Kaiser carrier mask](metrology.md), which can hide close-in sidebands.
- **Edge** moves both ordinary feedback branches together at nominal $n+1/2$. **Aperture** moves the flash decision at $n$. **Shared** applies the same indexed error to both events. **Independent** draws a second history of the same shape for the aperture. The shared case holds the decision-to-edge interval fixed. It does not model a continuous oscillator evaluated half a period apart.

Each row below compares the main edge alone with a quiet run at the same phase, frequency and length. We report mean SNDR loss ± sample standard deviation in dB for the ideal direct E1 loop, −4 dB relative to outer code, 640 MS/s raw output and 20 MHz band. The last column pairs the two perturbed runs at the same seed. A positive value means higher SNDR with the Fig. 14 shape.

| Tone | Retained clocks | One pole | Fig. 14 shape | White | White loss minus shaped loss |
|---|---:|---:|---:|---:|---:|
| 4 MHz | 32,768 | 0.4 ± 0.4 | 0.8 ± 0.5 | 1.8 ± 0.5 | 1.0 ± 0.3 |
| 4 MHz | 131,072 | 0.0 ± 0.4 | 0.4 ± 0.4 | 1.5 ± 0.5 | 1.1 ± 0.3 |
| 4.013 MHz | 32,768 | 0.7 ± 0.3 | 1.1 ± 0.3 | 2.1 ± 0.3 | 1.0 ± 0.4 |
| 4.013 MHz | 131,072 | 0.3 ± 0.1 | 0.6 ± 0.2 | 1.7 ± 0.2 | 1.1 ± 0.2 |

Each cell crosses seeds 2006, 2643, 640 and 2026 with four start phases $k\pi(3-\sqrt5)$ modulo $2\pi$ for $k=0,\ldots,3$. The second stream uses the seed pair `[seed, 1]`. Phases reuse timing histories and lengths reuse innovation prefixes. The spreads describe this grid and carry no confidence level. All 784 runs completed under the [state guard](methods.md). White timing cost more in all 64 matched main-edge comparisons. Absolute losses moved with record length. Occasionally jitter improved a single record by changing the quantizer trajectory. Small differences between shared and independent timing remain unresolved.

In the individual runs, `rms_fs`, `lag1` and `difference_fs` describe the main edge, or the aperture in aperture-only trials. For two moving events, `edge_aperture_corr` is their observed correlation at matching indices. The summaries give the paired advantage in `mean_over_white_db` and its spread in `sd_over_white_db`.

The ideal direct subtraction omits clock errors on a physical DAC2/DAC3 correction pair, duty-cycle distortion and individual cell skew. We also lack the timing transfer functions to each latch, their cross-spectra, device noise and the external clock spectrum. The [local Fig. 16 residual](metrology.md) cannot identify a uniform increase in PLL noise. Synchronized aperture and feedback timing measurements with a known reference and bandwidth would test the assumed correlations directly.

## Reproduce

Run from the project root with the pinned dependencies installed.

```sh
make .build/kernel.so
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLBACKEND=Agg python -m extensions.clock
python -m unittest discover -s tests -p 'test_clock.py'
```

[Individual runs](../results/clock_runs.csv) · [Summaries](../results/clock_summary.csv) · [Spectrum integral](../results/clock.json)
