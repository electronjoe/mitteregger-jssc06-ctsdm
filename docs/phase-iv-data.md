# Local experiment records

**Fresh checkout.** The [claim table](../results/phase4/claims.csv) lists each full command and its prerequisites. Run `make phase4-check phase4-certify` to check the compact evidence and regenerate all original integer enclosures without ngspice. `make phase4-extended JOBS4=4` reruns the longer 128 cases, the threshold sweep and floating-point continuations. `make phase4-figures` draws all four charts into `.build/phase4/` using only tracked measurements. See the [new table definitions](phase-iv-review-response.md#reading-the-new-records). `make phase4-review` prints skipped reviews and runs those with available inputs.

[Reproduction guide](reproduction.md#phase-iv) · [Published outcomes](../results/phase4) · [Reference hashes](../results/phase4/manifest.json) · [Claim ledger](../results/phase4/claims.csv)

The repository contains the source, compact numerical results and original plots. The **60 detailed tables and records below** are generated locally. No journal file, proprietary simulator or online account enters these computations. All names refer to files under `results/phase4/`. Git ignores the detailed records. Each name links back here from the corresponding method note.

Run **`make phase4-reproduce`** for the 59 standard records and **`make phase4-device`** with the external kit for the MOS record. The [Make recipes](../GNUmakefile) give the dependency order. The per-file commands below describe the producing step after its dependencies have run. For example, the protection grid supplies the active-RC switch window and the first spectral pass supplies the null distribution for the extended comparison. Use `make phase4-verify` to check detailed results and rerun their independent reviews.

SHA-256 values in the manifest under `local_regeneration` identify the reference records byte for byte. A hash checks identity and does not replace reading or recomputing a result. The columns below summarize the contents. Selected earlier locations may use “archive” for the generated record set.

### cross.json

Keys include `comparison`, `forced`, `mutant`, `autonomous`. Run `python -m phase4.link`.

### device.json

Keys include `seed`, `draws`, `controls`, `corners`, `dynamic`. Run `python -m phase4.device`.

### device_spice.json

Keys include `kit`, `sha256`, `ids_A`, `documented_ids_A`, `mismatch_ids_A`. Run `make phase4-device PDK_ROOT="$PDK_ROOT"`.

### gm.json

Keys include `gate`, `runs`, `samples`, `transitions`, `cases`. Run `python -m phase4.gm`.

### gm_holdout.csv

64 data rows and 21 columns. First fields include `case`, `sample`, `aperture_ps`, `previous_j`, `j`. Run `python -m phase4.gm`.

### gm_pulses.csv

90 data rows and 13 columns. First fields include `case`, `n`, `dac`, `j`, `pre_mA`. Run `python -m phase4.gm`.

### gm_rejected.csv

5 data rows and 8 columns. First fields include `row_0_based`, `seconds`, `x1`, `x2_direct`, `x3_direct`. Run `python -m phase4.gm_check --reader`.

### gm_samples.csv

868 data rows and 21 columns. First fields include `case`, `sample`, `aperture_ps`, `previous_j`, `j`. Run `python -m phase4.gm`.

### proof-gains.json

Keys include `centroid_gap`, `coefficient_gate`, `conditioning`, `cot2`, `gain_order`. Run `python -m phase4.proof`.

### proof-traces.json

Keys include `cases`, `model`, `outer_rays_checked`, `phase`, `seed`. Run `python -m phase4.proof`.

### rc_amplifier.csv

27 data rows and 20 columns. First fields include `db`, `ghz`, `stage`, `load_ohm`, `gain_db`. Run `python -m phase4.rc all`.

### rc_charge.csv

48 data rows and 9 columns. First fields include `dac`, `edge_fs`, `max_ps`, `midpoint_T`, `previous`. Run `python -m phase4.rc all`.

### rc_closed.csv

2,412 data rows and 17 columns. First fields include `case`, `n`, `x1`, `x2`, `x3`. Run `python -m phase4.rc all`.

### rc_closed.json

12 top-level records. Run `python -m phase4.rc all`.

### rc_closed_refine.csv

2,412 data rows and 17 columns. First fields include `case`, `n`, `x1`, `x2`, `x3`. Run `python -m phase4.rc all`.

### rc_forced.csv

377 data rows and 22 columns. First fields include `case`, `n`, `previous`, `word`, `edge_fs`. Run `python -m phase4.rc all`.

### rc_settling.csv

312 data rows and 13 columns. First fields include `model`, `db`, `ghz`, `ro`, `case`. Run `python -m phase4.rc all`.

### rc_switch.csv

384 data rows and 21 columns. First fields include `case`, `n`, `sensor`, `flash`, `y`. Run `python -m phase4.rc all`.

### rc_unseen.csv

64 data rows and 22 columns. First fields include `case`, `n`, `previous`, `word`, `edge_fs`. Run `python -m phase4.rc all`.

### rc_unseen_refine.csv

64 data rows and 22 columns. First fields include `case`, `n`, `previous`, `word`, `edge_fs`. Run `python -m phase4.rc all`.

### scale_tones.csv

768 data rows and 37 columns. First fields include `case`, `hz`, `dac_db`, `phase`, `n`. Run `python -m phase4.scale_tones`.

### scale_tones_lines.csv

993 data rows and 8 columns. First fields include `case`, `path`, `label`, `hz`, `bin_hz`. Run `python -m phase4.scale_tones`.

### scale_tones_masks.csv

13,392 data rows and 7 columns. First fields include `case`, `path`, `guard`, `order`, `snr`. Run `python -m phase4.scale_tones`.

### scale_tones_screen.csv

1,152 data rows and 37 columns. First fields include `case`, `hz`, `dac_db`, `phase`, `n`. Run `python -m phase4.scale_tones`.

### shield_archive.csv

128 data rows and 5 columns. First fields include `case_id`, `archived_stop`, `fixed_stop`, `archived_over`, `fixed_over`. Run `python -m phase4.shield`.

### shield_blocks.csv

11,648 data rows and 15 columns. First fields include `case_id`, `block`, `start`, `signal`, `sndr_db`. Run `python -m phase4.shield`.

### shield_cases.csv

1,976 data rows and 51 columns. First fields include `case_id`, `policy`, `topology`, `phase`, `pre`. Run `python -m phase4.shield`.

### shield_contacts.csv

80 data rows and 8 columns. First fields include `case_id`, `sensor`, `H`, `sampled_trip`, `contact`. Run `python -m phase4.shield`.

### shield_legacy.csv

64 data rows and 10 columns. First fields include `case_id`, `length`, `archived_clocks`, `archived_over`, `float_clocks`. Run `python -m phase4.shield`.

### shield_peaks.csv

24 data rows and 7 columns. First fields include `case_id`, `clocks`, `x1`, `x2`, `x3`. Run `python -m phase4.shield`.

### shield_policies.csv

230 data rows and 14 columns. First fields include `policy`, `topology`, `group`, `sensor`, `delay`. Run `python -m phase4.shield`.

### shield_splits.csv

25 data rows and 14 columns. First fields include `case_id`, `event`, `n`, `first`, `float_word`. Run `python -m phase4.shield`.

### shield_trace.csv

706 data rows and 40 columns. First fields include `segment`, `case_id`, `policy`, `topology`, `phase`. Run `python -m phase4.shield`.

### spectra_boxes.csv

288 data rows and 26 columns. First fields include `mode`, `fs_dac`, `plot_fs`, `path`, `anchor`. Run `python -m phase4.spectra reproduce`.

### spectra_confirm.csv

56 data rows and 37 columns. First fields include `case`, `hz`, `dac_db`, `phase`, `n`. Run `python -m phase4.spectra reproduce`.

### spectra_confirm_lines.csv

1,245 data rows and 8 columns. First fields include `case`, `path`, `label`, `hz`, `bin_hz`. Run `python -m phase4.spectra reproduce`.

### spectra_confirm_masks.csv

1,053 data rows and 7 columns. First fields include `case`, `path`, `guard`, `order`, `snr`. Run `python -m phase4.spectra reproduce`.

### spectra_events.csv

98 data rows and 18 columns. First fields include `case`, `clock`, `v`, `prior15`, `word15`. Run `python -m phase4.spectra reproduce`.

### spectra_ext_boxes.csv

252 data rows and 26 columns. First fields include `mode`, `fs_dac`, `plot_fs`, `path`, `anchor`. Run `python -m phase4.scale_score`.

### spectra_ext_groups.csv

2,202 data rows and 36 columns. First fields include `job`, `mode`, `hz`, `dac_db`, `path`. Run `python -m phase4.scale_score`.

### spectra_ext_levels_0.csv

7,024 data rows and 37 columns. First fields include `case`, `hz`, `dac_db`, `phase`, `n`. Run `python -m phase4.scale_levels`.

### spectra_ext_levels_1.csv

7,024 data rows and 37 columns. First fields include `case`, `hz`, `dac_db`, `phase`, `n`. Run `python -m phase4.scale_levels`.

### spectra_ext_levels_2.csv

7,024 data rows and 37 columns. First fields include `case`, `hz`, `dac_db`, `phase`, `n`. Run `python -m phase4.scale_levels`.

### spectra_ext_levels_3.csv

7,024 data rows and 37 columns. First fields include `case`, `hz`, `dac_db`, `phase`, `n`. Run `python -m phase4.scale_levels`.

### spectra_groups.csv

2,979 data rows and 36 columns. First fields include `job`, `mode`, `hz`, `dac_db`, `path`. Run `python -m phase4.spectra reproduce`.

### spectra_levels.csv

2,712 data rows and 37 columns. First fields include `case`, `hz`, `dac_db`, `phase`, `n`. Run `python -m phase4.spectra reproduce`.

### spectra_noisy.csv

128 data rows and 37 columns. First fields include `case`, `hz`, `dac_db`, `phase`, `n`. Run `python -m phase4.spectra reproduce`.

### spectra_noisy_levels.csv

15,296 data rows and 37 columns. First fields include `case`, `hz`, `dac_db`, `phase`, `n`. Run `python -m phase4.spectra reproduce`.

### spectra_noisy_lines.csv

252 data rows and 8 columns. First fields include `case`, `path`, `label`, `hz`, `bin_hz`. Run `python -m phase4.spectra reproduce`.

### spectra_noisy_masks.csv

3,456 data rows and 7 columns. First fields include `case`, `path`, `guard`, `order`, `snr`. Run `python -m phase4.spectra reproduce`.

### spectra_noisy_screen.csv

192 data rows and 37 columns. First fields include `case`, `hz`, `dac_db`, `phase`, `n`. Run `python -m phase4.spectra reproduce`.

### spectra_null.csv

999 data rows and 22 columns. First fields include `seed`, `clocks_0`, `status_0`, `raw_0`, `wide_0`. Run `python -m phase4.spectra reproduce`.

### spectra_preload.csv

14 data rows and 37 columns. First fields include `case`, `hz`, `dac_db`, `phase`, `n`. Run `python -m phase4.spectra reproduce`.

### spectra_screen.csv

1,344 data rows and 37 columns. First fields include `case`, `hz`, `dac_db`, `phase`, `n`. Run `python -m phase4.spectra reproduce`.

### spectra_sensitivity.csv

768 data rows and 37 columns. First fields include `case`, `hz`, `dac_db`, `phase`, `n`. Run `python -m phase4.spectra reproduce`.

### switched.json

72 top-level records. Run `python -m phase4.switched`.

### switched_early.json

72 top-level records. Run `python -m phase4.switched --early`.

### switched_flash.json

6 top-level records. Run `python -m phase4.switched --flash`.

### timing.csv

576 data rows and 9 columns. First fields include `seed`, `frequency_hz`, `phase_quarters`, `path`, `stop`. Run `python -m phase4.timing`.

### transfer.csv

514 data rows and 21 columns. First fields include `phase`, `level`, `topology`, `policy`, `horizon`. Run `python -m phase4.transfer`.
