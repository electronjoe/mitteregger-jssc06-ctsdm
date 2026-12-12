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
