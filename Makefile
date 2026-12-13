PYTHON ?= python
export OPENBLAS_NUM_THREADS := 1
export OMP_NUM_THREADS := 1
export MPLBACKEND := Agg
export PYTHONHASHSEED := 0
.PHONY: test reproduce core sweeps records plots check review clean extensions compare smoke octave
.build/kernel.so: kernel.c
	mkdir -p .build
	$(CC) -O3 -std=c11 -shared -fPIC -ffp-contract=off $< -o $@ -lm

test: .build/kernel.so
	$(PYTHON) -m unittest discover -s tests -v
	$(PYTHON) review/coupled_review.py
	$(PYTHON) -m unittest discover -s formal -p 'test_*.py' -v

core: .build/kernel.so
	mkdir -p figures results
	$(PYTHON) exact.py
	$(PYTHON) ode.py
	$(PYTHON) circuit.py
	$(PYTHON) anchor_checks.py > results/anchors.json
	$(PYTHON) compare.py
	PYTHONPATH=. $(PYTHON) review/postfreeze.py

sweeps: .build/kernel.so
	$(PYTHON) study.py delay family recovery amplitude alias jitter

records: .build/kernel.so
	$(PYTHON) study.py spectra
	$(PYTHON) detuning.py

extensions: .build/kernel.so
	mkdir -p figures results
	$(PYTHON) -m extensions.retune
	$(PYTHON) -m extensions.clock
	$(PYTHON) -m extensions.rc
	$(PYTHON) -m extensions.observations
	$(PYTHON) -m extensions.ensemble

smoke: .build/kernel.so
	$(PYTHON) tools/compare_results.py --smoke

REF ?= HEAD
compare:
	$(PYTHON) tools/compare_results.py --extensions --ref "$(REF)"

octave:
	$(PYTHON) tools/check_octave.py

plots:
	$(PYTHON) -m formal.summary
	$(PYTHON) report.py
	$(PYTHON) registration.py
	$(PYTHON) figures.py

check:
	$(PYTHON) verify.py

reproduce:
	$(MAKE) test
	$(MAKE) core
	$(MAKE) sweeps
	$(MAKE) records
	$(MAKE) extensions
	$(MAKE) plots
	$(MAKE) phase3
	$(MAKE) check
clean:
	rm -f .build/kernel.so

.PHONY: formal formal-results lean-setup lean
formal:
	$(PYTHON) -m unittest discover -s formal -p 'test_*.py' -v
	$(PYTHON) -m formal.summary --check

formal-results:
	$(PYTHON) -m formal.summary

# Optional Lean environment, isolated from the Python rebuild.
MATHLIB ?= .build/mathlib
MATHLIB_REV := c44e0c8ee63ca166450922a373c7409c5d26b00b
lean-setup:
	test -d "$(MATHLIB)/.git" || git clone --branch v4.19.0 --depth 1 https://github.com/leanprover-community/mathlib4.git "$(MATHLIB)"
	test "$$(git -C "$(MATHLIB)" rev-parse HEAD)" = "$(MATHLIB_REV)"
	cd "$(MATHLIB)" && lake exe cache get $(shell awk '/^import Mathlib/{gsub(/\./,"/",$$2); print $$2".lean"}' formal/lean/Feedback.lean)

lean:
	test "$$(git -C "$(MATHLIB)" rev-parse HEAD)" = "$(MATHLIB_REV)"
	cd "$(MATHLIB)" && lake env lean -DwarningAsError=true "$(CURDIR)/formal/lean/Feedback.lean"

.PHONY: phase3 phase3-check audit
phase3: .build/kernel.so
	mkdir -p results figures
	$(PYTHON) -m formal.independent
	$(PYTHON) -m formal.region
	$(PYTHON) -m formal.held
	$(PYTHON) -m formal.dc_ranges
	$(PYTHON) -m formal.offsets
	$(PYTHON) -m formal.saturation
	$(PYTHON) -m formal.joint
	$(PYTHON) -m formal.records

phase3-check:
	$(PYTHON) -m formal.records --check
	$(PYTHON) -m formal.region --check
	$(PYTHON) -m formal.held --check
	$(PYTHON) -m formal.dc_ranges --check
	$(PYTHON) -m formal.offsets --check
	$(PYTHON) -m formal.saturation --check
	$(PYTHON) -m formal.joint --check

# Requires the generated records. Keep proposal generation and audits separate.
audit:
	$(PYTHON) -m formal.held --search
	$(PYTHON) -m formal.offsets --search
	$(PYTHON) -m formal.phase_controls
	$(PYTHON) -m review.saturation_geometry
	$(PYTHON) -m review.saturation_replay
	$(PYTHON) -m review.joint_sweep
