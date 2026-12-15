# Independent check of the steering and calibration study

The [updated split and residual study](phase-iv-device.md) distinguishes 15 nominal misses and 80 off-condition misses. The strict quarter-LSB residual bound allows both selected word histories with a perfect ladder.

**Prerequisites.** Run `make phase4-device PDK_ROOT=<kit>` with the external kit before this review. [Record guide](phase-iv-data.md)

[Local data and rerun commands](phase-iv-data.md) · [Phase IV results](phase-iv-results.md)

[Experiment](phase-iv-device.md) · [Review code](../phase4/review_device.py) · [Device records](phase-iv-data.md#device_spicejson) · [Calibration records](phase-iv-data.md#devicejson)

**The isolated-transition model fails on a nominal paired update.** I checked the numerical comparison independently using the same simulated currents. This is a review of the reconstruction, with shared E1 decimals, synthetic distributions, inputs and transistor simulation. I did not build another transistor simulator or extract behavior from silicon.

## Charge and timing

I integrated each piecewise-linear current by two-point Gaussian quadrature per segment, including interpolated aperture boundaries. Both the current and its product with time are within the rule’s degree of exactness. For the predictor I integrated each isolated response at its own time origin, translated to the test aperture, then summed **charges and first moments** before division. Averaging component centroids could give a different answer, especially with opposite polarities. The half-clock charge reference uses the nominal cell current and net population change. The incremental aperture straddles the edge. Even a perfect step has a positive centroid of 195.3125 ps here.

* All 140 initial branch windows and 13 regenerated repeat rows agreed within $3\times10^{-13}$ in fC for charge and ps for centroid. This is agreement on interpolated traces. Simulator discretization uncertainty is larger. Of 132 switched windows, 95 exceed at least one gate, 35 are inside and 2 are unresolved. The four swaps and four holds have no defined transition centroid.
* I also regraded **all 92 switched windows** with available finer traces, including rows omitted from the compact repeat table. All 61 resolved failures and 22 resolved passes retained their grades. Seven open rows moved inside and two stayed open. The other 40 switched windows lack this finer check.
* At the first failure, an index 8→15 update on DAC3 M, the frozen model misses by −4.24449% of 44.91114 fC and +9.06989 ps. At 2 ps maximum step the explicit and grouped arrays give 20.116190 and 20.116153 fC, respectively. Their centroids differ by 0.00051 ps. Grouping cannot explain that discrepancy at this edge.
* As a separate polarity test I integrated $i_{2M}+i_{3M}$ and compared it with bias charge plus the 100 Ω return contribution minus $C\Delta V_M$. Absolute closure error was under 0.00021 fC in the two 2 ps runs and the 0.625 ps paired control. Reversing just the DAC3 current gives over 100 fC of error. An independent sign mutation also breaks the offline report check. Delaying all model contributions by 20 ps fails all 20 switched branch tests in the nominal burst.

The four nominal controls give $Q_{23}-Q_2-Q_3+Q_{\rm hold}=1.346456$ fC. This rejects exact additivity at fixed preload and load. It cannot exclude every approximate linear predictor at the stated tolerance. Two controls have no DAC3 transition and hence no independent switched-charge gate on that branch. The frozen predictor already fails on the actual paired measurement.

## Static and dynamic decisions

I enumerated all 128 physical trial voltages and rounded the comparator settings directly. The nine corners use common random draws. Independent recomputation found 482 three-stage RC failures in 23,328 tests and 274/288 versus 95/288 restored arrays inside the flash limit at 0.25 and 0.5 LSB trim. Inverting the assumed latency law gives a hold for $|u|<1/\operatorname{expm1}(((T/2-120)/F-250)/80)$, with time in ps. A separate waveform convolution reproduces 35,371 late bits, zero bubbles and zero flash excursions across 4,608 synthetic 256-clock records. A late bit can retain the correct value. These counts do not test yield.

For a unit DAC step at age $t$ after its half-clock edge, the common sampled feedback response is

$$
S(t)=-P(t-\sin(wt)/w)/w^2-B(1-\cos(wt))/w^2-R\sin(wt)/w-D.
$$

I convolved word **changes** with this response and added the analytic sine solution of the driven resonator, using $B+D w^2$ for the paired analog path. For the two idle-reset 16 MHz masks I used 55 decimal digits. To test a candidate segment limit I propagated a reachable interval from the grounded tap, widening by the limit at each step and intersecting with the observed cut interval expanded by 0.125 LSB. The final tap must reach zero. Bisection on this test gives 0.22251808065884 LSB for mask 2404 and 0.17801978519486 for mask 5586. Both supplied ladders reproduce all comparisons through decisions 88 and 30 respectively, then cross the flash limit at 89 and 31. These are numerical cross-checks of the experiment’s outward bounds. Other histories remain open.

## Reproduction and falsification

The first command uses Python, NumPy and mpmath only. The second additionally reads external waveforms from the [documented manual run](phase-iv-device.md#reproduction), including the explicit-array controls. Both were exercised. Neither invokes ngspice.

~~~sh
python -m phase4.review_device
python -m phase4.review_device --traces "$work/traces"
~~~

A refinement bringing the first nominal signed error inside both gates would overturn that example and require rechecking all other failures. A valid static ladder below either reported lower bound reproducing that same complete word history would disprove the corresponding history exclusion. A different overload history would leave it intact.
