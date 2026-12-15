# Keep earlier recipes byte-identical to their published manifest.
include Makefile
export OMP_THREAD_LIMIT := 1
export MKL_NUM_THREADS := 1
JOBS4 ?= 1

.PHONY: phase4-check phase4-reproduce phase4-device phase4-review phase4-figures

phase4-review:
	$(PYTHON) -m phase4.records

.PHONY: phase4-certify phase4-extended
phase4-certify:
	$(PYTHON) -m phase4.thresholds --check
	$(PYTHON) -m phase4.restore --check
	$(PYTHON) -m phase4.induction --check
	$(PYTHON) -m phase4.transfer --jobs 2 --check

phase4-extended:
	$(PYTHON) -m phase4.guard sweep --jobs $(JOBS4) --check
	$(PYTHON) -m phase4.guard long --jobs $(JOBS4) --check
	$(PYTHON) -m phase4.continuation --jobs $(JOBS4) --check

phase4-check: .build/kernel.so
	$(PYTHON) -m phase4.archive
	$(PYTHON) -m phase4.device_history --check
	$(PYTHON) -m phase4.power --check
	$(PYTHON) -m phase4.corrections_test
	$(PYTHON) spice/check_archive.py
	$(PYTHON) -m phase4.proof --theorem --check
	$(PYTHON) -m phase4.review_proof
	$(PYTHON) -m phase4.reentry --check
	$(PYTHON) -c "from phase4.review_shield import entry; from fractions import Fraction as Q; assert all(max(entry(p,10)[:3])<32 and entry(p,10)[2]<Q('4.179') and entry(p,10)[-1]<Q(16,15) for p in [False,True])"
	$(PYTHON) -m phase4.shield --smoke
	$(PYTHON) -m phase4.timing --quick
	$(PYTHON) -c "from phase4.review_edges import check_edges, check_folding; check_edges(); check_folding()"
	$(PYTHON) -m phase4.transfer --phase 2 --check
	$(PYTHON) -m phase4.spectra check

.PHONY: phase4-verify
phase4-verify: .build/kernel.so
	$(PYTHON) -m phase4.archive --full
	$(PYTHON) -m phase4.gm_check
	$(PYTHON) -m phase4.proof --check
	$(PYTHON) -m phase4.link --check
	$(PYTHON) -m phase4.device --check
	$(PYTHON) -m phase4.spectra verify
	$(PYTHON) -m phase4.scale_tones verify
	$(MAKE) phase4-review

phase4-figures:
	$(PYTHON) -m phase4.figures
	$(PYTHON) -m phase4.threshold_figure

phase4-device:
	@test -n "$(PDK_ROOT)" || { echo "Set PDK_ROOT to the external kit directory. See docs/phase-iv-device.md."; exit 1; }
	$(PYTHON) -m phase4.device
	$(PYTHON) -m phase4.device --pdk "$(PDK_ROOT)"
	$(PYTHON) -m phase4.summarize --mos
	$(PYTHON) -m phase4.archive --mos
	$(PYTHON) -m phase4.review_device

# Rebuild portable experiments and ngspice transients. Keep protocol,
# compact reference summaries, claims and manifest as inputs.
phase4-reproduce: .build/kernel.so
	$(PYTHON) -m phase4.archive --inputs
	$(PYTHON) spice/verify_probe.py
	$(PYTHON) -m phase4.thresholds
	$(PYTHON) -m phase4.switched
	$(PYTHON) -m phase4.switched --flash
	$(PYTHON) -m phase4.switched --early
	$(PYTHON) -m phase4.restore
	$(PYTHON) -m phase4.reentry
	$(PYTHON) -m phase4.transfer
	$(PYTHON) -m phase4.induction
	$(PYTHON) -m phase4.shield
	$(PYTHON) -m phase4.proof
	$(PYTHON) -m phase4.gm
	$(PYTHON) -m phase4.gm_check --reader
	$(PYTHON) -m phase4.rc all
	$(PYTHON) -m phase4.link
	$(PYTHON) -m phase4.timing
	$(PYTHON) -m phase4.folding
	$(PYTHON) -m phase4.device
	$(PYTHON) -m phase4.spectra reproduce
	$(PYTHON) -m phase4.scale_tones --jobs $(JOBS4)
	$(PYTHON) -m phase4.scale_levels --jobs $(JOBS4)
	$(PYTHON) -m phase4.scale_score
	$(PYTHON) -m phase4.summarize
	$(PYTHON) -m phase4.summarize --diagnostics
	$(PYTHON) -m phase4.cold --check
	$(MAKE) phase4-figures
	$(MAKE) phase4-check
	$(MAKE) phase4-verify

# The legacy clean-build job moves both parent directories away. Its link
# checker reads current documentation, including links into the new archive.
# Restore ONLY the two unrelated subtrees, never a legacy result.
.PHONY: phase4-link-targets
check: phase4-link-targets
phase4-link-targets:
	@if test ! -e results/phase4 && test ! -e figures/phase4; then \
	  echo "Restoring the separate Phase IV archive for the legacy link check"; \
	  git archive HEAD -- results/phase4 figures/phase4 | tar -xf -; \
	fi
