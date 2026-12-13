# A quarter of a comparator step

[Checker and search](offsets.py) · [Phase bounds, words and margins](../results/offsets.json) · [Geometry](saturation.md) · [Negative controls](test_offsets.py)

The [paper inventory](../data/claims.csv) points to p. 2645, §III.A.3 and Fig. 11. The post-trim design bound is below 0.25 LSB. A modeled step spans 2/15 of DAC peak, so we test up to 1/30. This conversion assumes the same reference scale. We have no measured distribution of offsets. Each experiment starts at rest with an idle DAC, nominal RC, exact sampling and feedback edges, and a zero-phase sine of peak $10^{-1/5}$ (−4 dB). Our criterion is the original nominal window $\lvert v_n\rvert\le16/15$.

![Upper bounds covering all comparator histories at 4 MHz and two fixed counterexamples at 16 MHz](../figures/offsets.png)

## 4 MHz, all time

The direct summer and tracking pair stay in the nominal flash window. The upper bounds are **1.049280 and 1.048425**. The proof allows each of the 15 thresholds to move independently at every decision by up to 1/30. That includes every fixed vector. A proof of the stronger $\lvert v_n\rvert+1/30<16/15$ remains open. Neither this result nor the earlier [smooth bound](region.md) combines the quarter-step case at −4 dB with moving edges.

The [saturation checker](saturation.py) integrates the sine over each clock and tracks the exact integer sum of previous codes. The first integrator is fixed by that sum, the last code and the integrated input. Its input contribution repeats after 160 clocks because the integral over one full period is zero. This leaves two coordinates. Propagate a convex polygon for each integer key. Enlarge the two faces of each quantizer cell by 1/30 in addition to the numerical error allowance. Adjacent cuts remain ordered. Each legal successor is included, with both choices at a tie and unbounded exterior cells. The bound on the flash is measured **before** clipping. Code errors never enter as independent disturbances.

1. Start with the point at the origin, sum and prior word both zero. Propagate 160 decisions.
2. For each of the 16 surviving keys, enclose the polygon in its coordinate rectangle expanded by 0.001 on each side. Check strict containment.
3. Propagate these rectangles through a second period. Each resulting polygon lies inside the corresponding starting rectangle with at least 0.001 clearance. The periodic drive permits induction. The figure shows the larger of startup and recurrent bounds at each phase. The polygons need not describe a single repeating trajectory.

## 16 MHz, a fixed vector suffices to cross

Use one independent sign per threshold and hold each offset at exactly ±0.03333 (0.249975 LSB) forever. For cut $i$ at $(2i-14)/15$, take a positive sign if bit $i$ of the mask is set. Index 0 is the lowest threshold. The patterns are adversarial examples. They supply no estimate of probability or physical yield.

| Model | Mask | First excursion, reset = 0 | Lower bound on magnitude | Smallest prior distance from a cut, lower bound |
|---|---:|---:|---:|---:|
| Direct | 2404 | 89 | 1.081870 | 0.000061 |
| Tracking pair | 5586 | 31 | 1.069869 | 0.001535 |

A vectorized floating-point search tests 32,768 sign combinations in parallel until the first hit. The separate fixed-point replay encloses every state, checks every prior comparison against the **same** thresholds, requires a strict excursion, and checks the guard. Errors accumulate with the weighted rotation bound in [the derivation](saturation.md). A single excursion implies neither divergence nor a failure of the published converter.

~~~sh
python -m formal.offsets --search
python -m formal.offsets --check
python -m review.saturation_geometry --case shifted
python -m review.saturation_replay
~~~

The geometry audit reuses the flow enclosures and checks all 28,263 shifted-cell branches by rational half-plane tests. The separate 80-digit numerical replay constructs the half-clock dynamics afresh and checks both witness histories. Only the enclosure proof supplies the all-time guarantee.
