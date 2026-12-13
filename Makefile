PYTHON ?= python
export OPENBLAS_NUM_THREADS := 1
export OMP_NUM_THREADS := 1
export MPLBACKEND := Agg
export PYTHONHASHSEED := 0
.PHONY: test reproduce core sweeps records plots check review clean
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
	$(MAKE) plots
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
