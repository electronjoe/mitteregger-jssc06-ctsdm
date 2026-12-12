# Independent review and disposition

**No high-confidence errors found in the claims we could check.** The [inventory](../data/claims.csv) has 62 journal entries and two companion records, covering the 19 figures, the three main displays, numerical headline claims and Table I. Its dispositions distinguish design, measurement, implementation and reporting. The [49 comparisons](../results/comparison.csv) include repeated checks of the same claim, such as ENOB arithmetic and model prediction. They are not 49 independent validations.

## Review trail

All six workers used fresh contexts, GPT-6.3 Astra with xHigh effort. The reviewer returned for subsequent passes in the same independent context. All workers received read-only access to the source and the privacy rules. Modeling teams worked in separate directories. They shared port conventions, stimuli and timing, with no exchange of implementations or numbers before recording their baselines. The principal investigator integrated the models, developed the compiled long-record solver and experiments, inspected the original, checked cross-model agreement and prepared the reports, plots and release.

| Role | Work performed and independent evidence | Most useful falsifier |
|---|---|---|
| Source | Nine rendered pages, byline, metadata, signs, claims, companion sources, corrections search and [opt-in check](../tools/verify_source.py) | Original current ratios or normalization contradicting the assumed port mapping |
| Analytical | [E1](derivation.md), residue synthesis, augmented matrix logarithm, exact flows, symbolic tests | Matched pulse residual above 10⁻¹⁰ at 256 clocks |
| ODE | Separate [fit and RK4 basis responses](independent.md), step refinement and alternate circuit realization | Persistent residual on held-out lags 5–63 |
| Measurement | [FFT fixtures](metrology.md) frozen before model results, independent tone projection and sparse readings | Changing harmonic classification changes total SNDR |
| Circuit | [KCL calculations](circuit.md), exact rational transitions, midpoint solver, sensitivity ranks | Inconsistent sampled charge under matched history |
| Skeptical review | Independent [pre-comparison proof](../review/independent.md), [convolution and exact arithmetic](../review/coupled_review.py), [DOP853 and blocker checks](../review/postfreeze.py), isolated reruns | Nonzero second response or tail after matching all three coefficients |

The first frozen E1 result has SHA-256 prefix `ae2f9138a4cb1c58`, the independent ODE record `3c56a7cff44046b3`, the analyzer `1ed4bd0d68550129` and the pre-review `bca795b2d9afe785`. Full hashes of the numerical build are in the [manifest](../results/manifest.json). Results outside this environment can differ numerically, especially after near-threshold decisions.

## What was challenged

* **Which coefficient?** Multiple direct page reads agree on the grid distinction. The inline assignment on p. 2642 drops the prime used in the preceding text, polynomial division and top of Fig. 4. Taking the full-period coefficient there would count two half intervals. The [exact counterexample and positive-gain argument](../review/independent.md) distinguish the symbols. We resolve the notation from the surrounding equations. We found no evidence of a wrong coefficient in the design.
* **Charge and signs.** With a unit-height half-clock difference and a full-clock denominator the isolated area is halved. DAC-current normalization and integrator scaling are unknown. Changing sign, omitting the ordinary contribution, shifting the late edge and changing the initial charge were all tested. Terminal area alone fails the resonant test. An explicit alternative restores the sampled response.
* **Power and resolution.** A difference of 4 mW remains between the listed sum and total. Rounding under identical boundaries is insufficient. Unlisted functions and the I/O supply prevent assigning that difference. The chip-area summary is compatible with integer rounding. The 122 fJ figure uses the modulator. The whole-chip calculation answers a different question.
* **Measured numbers.** Detector thresholds, input reference, measurement bandwidth, output-line masking, alias phase, analog imperfections and clock correlations were varied or left unresolved as appropriate. The 620 MHz simulation cannot be rejected from the raw ideal gain. Graphical resolution cannot recover a missing full transfer function.
* **Our own implementation.** The event-error integration test caught a missing second-state term before release. The reviewer independently checked the corrected map, including shifted apertures. The initial reviewer rebuild passed 55 unit tests and matched 21 numerical outputs exactly. The reviewer also found that evaluating the open-loop inverse at DC was singular. We now solve the closed equations directly and test DC and the resonant zero. The revised tables distinguish absent harmonic masks and unresolved carriers. Nominal results are preserved.

Searches for an erratum were non-exhaustive. [Source scope](sources.md) records unavailable publisher update feeds and the limits of the ISSCC comparison. The public build makes no transistor-level, global nonlinear stability or hardware-reproduction claim.

## Clean run and release checks

The independent reviewer removed generated directories in a second clean export, ran the full build and checked the offline control logic. All 35 artifacts at that checkpoint matched byte for byte, including seven PNGs, the explorer and manifest. All 56 tests at that point passed. The reviewer inspected each static figure. We then clarified the retuning description and the projection of half-integer tone records, and added an independent [frequency-registration sweep](../results/registration.csv) and a 57th test for the zero and resonant limits. The final release uses this expanded suite.

The publication check restricts staging to an explicit list of public files. It examines content, binary types, PNG chunks and metadata, local paths, private links, identifiers, embedded data and long text matches. The repeated article title in the source citation and the pre-existing brief is bibliographic. No article pages, copied figures or traces are inputs to the public build.

The reviewer also recomputed all 29 registration rows with trigonometric zeros, sinc factors and symmetric FIR cosine sums. The 513-point and 257-point counts agree exactly. Increasing the grid to 8,193 points preserves the conclusions about 20, 22.2 and folded 18.4 MHz. Rerun the [independent check](../review/registration_check.py) with `OPENBLAS_NUM_THREADS=1 python review/registration_check.py`.

The release build from a clean index export with the generated directories removed passed all 57 unit tests. All 36 generated outputs matched byte for byte, including the added registration table. We also checked the documentation links, reviewed the static plots and ran the offline control checks. The optional independent registration script was packaged after this comparison. Its inclusion changes the source fingerprint only.
