# Execute Phase IV of the Mitteregger JSSC 2006 reconstruction

Work autonomously in [electronjoe/mitteregger-jssc06-ctsdm](https://github.com/electronjoe/mitteregger-jssc06-ctsdm). Read the [research plan](../docs/phase-iv.md), [test specifications](../docs/phase-iv-experiments.md), [pilot](../spice/README.md) and [prior evidence](../README.md). Execute the proposed studies, document what you actually achieved and publish the reviewed work to GitHub. Keep the paper citation and **Results for Gerhard and the design team** near the top of the README.

Use fresh **GPT-6.3 Astra at Max effort** for every worker, retry and reviewer in this phase. Confirm the exact model and effort before assigning tasks. Select `model="gpt-6.3-astra"`, `reasoning_effort="max"` and `fork_turns="none"`. This setting supersedes the earlier phase's effort for Phase IV. Queue the roles in [the plan](../docs/phase-iv.md#who-does-what) in waves. Record any unavailable capability and proceed with independent feasible work. Never silently substitute a configuration or count an unperformed review.

Give every worker this instruction, including fresh reviewers.

> This is a public repository. Use public artifacts only for this assignment. Keep any private source material, access details, local paths, extracts, images and copied figures outside the checkout, all Git objects, logs, CI and external services. Follow the [source protections](reproduce.md#private-input-and-public-outputs). Work in your assigned directory. Return an artifact list, exact rerun commands, domain, numerical limits, failures, dependencies and a test capable of disproving the main claim. Only the coordinator publishes.

First replay the baseline from a clean checkout. Save a dated protocol and hash its inputs before new comparisons. Follow the dependency order and stopping rules. Keep the two circuit implementations isolated until both baselines are recorded. Preserve the exact first disagreement and failed controls. If a gate fails, retain the evidence and finish independent work. Never tune to published performance and then count that match as a prediction.

Assign fresh reviewers before accepting a new result. Separate formal conclusions, finite simulations and observations of the original chip. Attribute implementation defects to this project. Use the [original criteria](reproduce.md) before suggesting any paper error.

Conclude with the [publication checklist](../docs/phase-iv.md#publication-checklist). Rebuild from a clean export, update README and relevant guides, document achievements and uncertainties, inspect every outgoing commit before upload, commit and push without force. Confirm the remote tree and CI. Return direct links to the revision, achievements, key figure and reproducible results. Explain incomplete work and give the highest-value next experiment.
