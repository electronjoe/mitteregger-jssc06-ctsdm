# Building Half a clock later

[Read the 18-page report](../docs/half-a-clock.pdf) · [Results and boundaries](../docs/phase-iv-results.md) · [Evidence ledger](../results/phase4/claims.csv)

The [generator](build.py) contains the narrative, layout and original vector drawings. It loads only project data and locally installed fonts. It uses the public, synthetic circuit samples, with no need for the journal article or any other PDF. The script checks the numerical ledger, key counts, text widths, page boundaries, bookmarks, destinations and the absence of embedded images. The graphics on the cover and page 11 are drawn from [our short switch simulation](../results/phase4/switch_samples.csv).

From the project root with Python 3.12 in a virtual environment, run

```sh
python -m pip install -r requirements.txt -r report/requirements.txt
python report/build.py --check
```

The check rebuilds in memory and compares bytes. Omit `--check` to replace the generated report. The linked tables and programs use a fixed Git revision. The explanations and build instructions follow the maintained branch. After a new numerical release, update the revision in the generator and review the explanations against the new data.

The public PDF is an original account of the reconstruction. Its calculations and captions concern our models except where measurements are attributed to the paper. For a scientific check, follow the [reproduction guide](../docs/reproduction.md#phase-iv). Rebuilding the document alone does not rerun the experiments.
