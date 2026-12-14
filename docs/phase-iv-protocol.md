# Phase IV execution protocol · 14 December 2026

The comparison starts from public commit `983f421a18b3c4f3c448a1240fffd95ee35c3599`. Its Git tree fixes all input bytes. The [experiment specifications](phase-iv-experiments.md) supply hypotheses, tolerances, gates and stopping rules. This supplement records execution choices. Prior experiments and plotted results are visible. Hashes can identify inputs, not prove chronology.

* Use the printed E1 decimals, clock units, zero history unless specified and upper ties for deterministic controls. For both independent SPICE authors require a common zero-prehistory 64-clock forced record at zero analog input with centered 1 fs edges, evaluated at decisions 1–64. The coordinator supplies integer words after the first code freeze. Append the last word for any endpoint extension. Also test all 256 transitions, alternating rails, analog step, and broken cases. Freeze each implementation separately. Compare signed outputs, state scaling, first mismatch and finite-edge references. Keep the original baseline if an error is corrected.
* Detector thresholds use rigorous outward bounds rounded conservatively to a 0.001 grid before taking midpoints. For phase transfer keep a failed first policy in the record. If none qualifies, include a descriptive transfer control using the first two-phase finite rescue, or the first available grid policy in its absence. No upgrade of this fallback to success.
* Before stochastic runs fix seed families starting at 6402006 for metrology and 1302006 for synthetic calibration, with disjoint streams for estimation, checks and confirmation. Use independent fixed public fixtures for failures. Record any additional seeds in the corresponding methods. No parameter fit to published performance. Keep device-free scenarios distinct from predictions using a promoted physical model.
* Target one CPU and about 1 GiB working memory per worker. Run a small sample before scaling. Stream large arrays where feasible. Give priority to the matched controls and falsifiers, then expand the grid. A run that exceeds its local budget can be batched. Explicitly count missing conditions. No propagation of a failed model to predictions. The manual device flow requires compatible models and reproducible tools.
* Separate roles and publication follow the [plan](phase-iv.md). Keep the old results and their source manifest intact. New checks should consume public files only. Record deviations, scope, reviews, commands and actual costs in the release.

## Pinned inputs

~~~
4ae16f7c5bb5d56c268ca0cd69756fcec41b3e7f8b93622ee4ae2450e7ace1b5  docs/phase-iv.md
9a219f382c763afd07f6e344c8b5ed1284d5a89bc90c0f6d7d1537b1af186812  docs/phase-iv-experiments.md
522030a3a60ba9dbe78463b0258bb3bda5988b2c3a8f9b3fda9d20baa93f9e53  prompts/phase-iv.md
d93960dbb4be4c4028a3a4b3c7f97bfbddec104e4b061391be264b1892271b49  spice/Feedback-Probe.cir
13ea758fcff1e16d051bb1559281abeeb6c38cff67fb07281edd35c8b6bcda37  spice/results.csv
214fc0816fa2572b87b22c7ef2d19077a71f1637318a3d2043b50a07db6b4da8  formal/ctsdm_bound.py
2759c477946c65c86108d3dc51b7c3d6987c034af4d72ed3a45f08bc21f953e8  formal/saturation.py
fa15828a218d20fa1a3f04e52b6b44eaafd0955fdd2b201a2afa0cd930a6e1d4  engine.py
1ed4bd0d68550129fec048993c79a89e2c8690564e289b578614cad89eb93eb0  meter.py
10533b43cb62163b58d7a23bd631b034edca1b8c0b207c4aeb976188f4578544  data/anchors.csv
~~~
