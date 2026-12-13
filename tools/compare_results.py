"""Check rebuilt numerical results, or replay short nonlinear cases in memory."""
import argparse
import csv
from dataclasses import replace
from io import StringIO
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / 'results'

# Freeze the original experiment grid. Use --extensions for post-review data.
TABLES = {
    'delay.csv': 987, 'amplitude.csv': 216, 'records.csv': 6, 'bins.csv': 4800,
    'periodicity.csv': 7, 'headroom.csv': 12, 'masks.csv': 54, 'alias.csv': 294,
    'family.csv': 10, 'linear_gain.csv': 35, 'registration.csv': 29,
    'jitter.csv': 48, 'jitter_summary.csv': 12, 'recovery.csv': 56,
    'alignment.csv': 35, 'distributions.csv': 4, 'pulse.csv': 64, 'returns.csv': 16,
}
JSON_FILES = ('exact_baseline.json', 'ode_baseline.json', 'anchors.json',
              'circuit.json', 'splits.json', 'support.json')
EXTRA_TABLES = {
    'amplitude_probes.csv': 27, 'clock_runs.csv': 784, 'clock_summary.csv': 52,
    'ensemble_delay.csv': 126, 'ensemble_low.csv': 40, 'ensemble_low_trials.csv': 640,
    'ensemble_overload.csv': 42, 'ensemble_stops.csv': 896, 'ensemble_summary.csv': 72,
    'ensemble_trials.csv': 2304, 'rc.csv': 105, 'retune_linear.csv': 5,
    'retune_phases.csv': 640, 'retune_summary.csv': 10,
}
EXTRA_JSON = ('gain.json', 'clock.json', 'ensemble_dc.json', 'ensemble_metrology.json',
              'rc_bound.json', 'reading_checks.json', 'summary.json')
TEXT = set('anchor shape escaped_phases start case design id mode model parameters path probe relation solver status'.split())
EXACT = set("""
    edge level n k guard through hold clamp burst_T burst_peak seed steps phase_rad
    offset_hz mhz tone_mhz input_mhz center_mhz fs input_db assumed_full_scale_db
    dx_mhz dy_db as_drawn_db
    clocks over resets common_decisions noise_bins grid_hits coarse_hits lag output_lag
    escapes escapes_by_4096 stop_clock first_over_clock trials phases any_over total_over
    completed_with_over total_decisions completed phase_index paired resolved unresolved
    complete_repeats mismatch_count prefix_before_repeating_suffix
""".split())


def table(text, name):
    """Decode the numeric columns, preserving blank fields as missing values."""
    reader = csv.DictReader(StringIO(text), strict=True)
    keys = reader.fieldnames
    if not keys or '' in keys or len(keys) != len(set(keys)):
        raise ValueError(f'{name} has missing or duplicate column names')
    rows = []
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f'{name} line {reader.line_num} has the wrong number of fields')
        for key, value in row.items():
            if not value:
                row[key] = None
            elif key not in TEXT:
                try:
                    row[key] = float(value)
                except ValueError:
                    raise ValueError(f'{name} line {reader.line_num} {key} is not numeric') from None
                if not math.isfinite(row[key]):
                    raise ValueError(f'{name} line {reader.line_num} {key} is not finite')
        rows.append(row)
    required = (TABLES if name in TABLES else EXTRA_TABLES)[name]
    if len(rows) != required:
        raise ValueError(f'{name} expected {required} rows, found {len(rows)}')
    return rows


def tolerances(key):
    """Absolute and relative limits respectively. See docs/regression.md."""
    if key in EXACT or key.endswith('_clocks'):
        return 0, 0
    if key.endswith('_dbc'):
        return 1e-3, 0
    # family.csv has ntf_20 etc. JSON polynomial coefficients such as ntf_num
    # are dimensionless and use the tighter default below.
    gain_db = key.startswith(('ntf_', 'stf_')) and key[4:].isdigit()
    if (key.endswith(('_db', '_sndr')) or gain_db or key == 'dbfs'
            or key.startswith(('snr_', 'sndr_', 'thd_', 'delta_', 'vs_no_direct_db_'))):
        return 1e-5, 0
    if key.startswith('enob'):
        return 1e-6, 0
    if key in ('signal', 'noise', 'distortion'):
        return 0, 1e-5
    if key in ('clock_s', 'unit_F', 'unit_A'):
        return 0, 1e-9
    return 1e-9, 1e-9


def compare(expected, actual, path, key=''):
    """Report the first disagreement with its CSV row or nested JSON path."""
    if isinstance(expected, dict) and isinstance(actual, dict):
        if expected.keys() != actual.keys():
            raise ValueError(f'{path} differing fields {sorted(expected.keys() ^ actual.keys())}')
        for field, value in expected.items():
            other = actual[field]
            # An absent carrier can leave arbitrary traces of roundoff in its mask.
            if field == 'dbfs' and expected.get('status') == 'unresolved carrier':
                if value is not None and other is not None and value < -160 and other < -160:
                    continue
            compare(value, other, f'{path}.{field}', field)
        return
    if isinstance(expected, list) and isinstance(actual, list):
        if len(expected) != len(actual):
            raise ValueError(f'{path} expected {len(expected)} entries, found {len(actual)}')
        for i, (a, b) in enumerate(zip(expected, actual)):
            compare(a, b, f'{path}[{i}]', key)
        return
    if isinstance(expected, float) and isinstance(actual, (float, int)) and type(actual) is not bool:
        atol, rtol = tolerances(key)
        if math.isfinite(expected) and math.isfinite(actual) and math.isclose(
                expected, actual, abs_tol=atol, rel_tol=rtol):
            return
        raise ValueError(f'{path} expected {expected}, got {actual} (abs {atol:g}, rel {rtol:g})')
    if type(expected) is not type(actual) or expected != actual:
        raise ValueError(f'{path} expected {expected!r}, got {actual!r}')


def read_json(text, name):
    def unique_fields(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError(f'{name} has duplicate JSON keys')
        return obj

    try:
        return json.loads(text, object_pairs_hook=unique_fields)
    except json.JSONDecodeError as exc:
        raise ValueError(f'{name} {exc}') from None


def check_files(reference, results, extensions=False):
    tables = {**TABLES, **EXTRA_TABLES} if extensions else TABLES
    records = JSON_FILES + EXTRA_JSON if extensions else JSON_FILES
    for name in (*tables, *records):
        before = reference(name)
        after = (results / name).read_text(encoding='utf-8')
        if name in tables:
            for i, (a, b) in enumerate(zip(table(before, name), table(after, name)), 1):
                compare(a, b, f'{name} row {i}')
        else:
            compare(read_json(before, name), read_json(after, name), name)
    if extensions:
        fixed = ('proofs.json', 'independent.json', 'region.json', 'region_coverage.csv',
                 'offsets.json', 'held.json', 'saturation.json', 'joint.json',
                 'dc_ranges.json', 'certificates.json')
        for name in fixed:
            if reference(name) != (results / name).read_text(encoding='utf-8'):
                raise ValueError(f'{name} differs from the exact reference')
        print('Passed exact comparison of 10 proof and coverage files including DC grid labels.')
    print(f'Passed {sum(tables.values())} rows across {len(tables)} CSV files '
          f'and {len(records)} JSON files.')


def smoke(reference):
    # Only the replay needs the compiled kernel and scientific Python packages.
    from engine import candidate, run, RATE
    from study import START, DRIVE, KEYS, decimate, metrics, radius, summary

    delay = table(reference('delay.csv'), 'delay.csv')
    headroom = table(reference('headroom.csv'), 'headroom.csv')

    def check(rows, settings, trace, values):
        matches = [r for r in rows if all(r.get(k) == v for k, v in settings.items())]
        if len(matches) != 1:
            raise ValueError(f'{settings} expected one reference row, found {len(matches)}')
        actual = {**settings, **summary(trace), **dict.fromkeys(KEYS), **values}
        compare(matches[0], actual, str(settings))
        print(f"Passed {settings} ({actual['status']}, {actual['clocks']} clocks)")

    n = 32768
    g = candidate()
    for name, plant in [('direct', g), ('coupled', g.physical()), ('removed', replace(g, d=0.))]:
        t = run(plant, START+n, DRIVE)
        values = {'rho': radius(plant, .5)}
        if not t.escaped:
            values.update(metrics(t.codes[START:]))
        check(delay, dict(design=name, edge=.5, level=-4, n=n), t, values)
    for mhz in (4, 16):
        t = run(g, START+16*n+1024, DRIVE, mhz*1e6)
        values = {} if t.escaped else metrics(decimate(t.codes, n), mhz*1e6, RATE)
        check(headroom, dict(tone_mhz=mhz, assumed_full_scale_db=-4), t, values)


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, encoding='utf-8')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--extensions', action='store_true', help='also check post-review experiments')
    modes.add_argument('--smoke', action='store_true', help='run five short cases from source')
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--ref', help='reference Git revision (default HEAD for full comparison)')
    source.add_argument('--directory', type=Path, help='reference results directory (no Git required)')
    parser.add_argument('--results', type=Path, help='rebuilt results directory (default results/)')
    args = parser.parse_args(argv)
    if args.smoke and args.results:
        parser.error('--smoke runs in memory and has no --results directory')
    try:
        folder = args.directory
        if args.smoke and not args.ref and folder is None:
            folder = RESULTS
        if folder is not None:
            if not args.smoke and folder.resolve() == (args.results or RESULTS).resolve():
                raise ValueError('reference and rebuilt results directories must be distinct')
            print(f'Reference directory {folder if args.directory else "results/"}')

            def reference(name):
                return (folder / name).read_text(encoding='utf-8')
        else:
            commit = git('rev-parse', '--verify', '--end-of-options',
                         (args.ref or 'HEAD') + '^{commit}').strip()
            print(f'Reference commit {commit}')

            def reference(name):
                return git('show', f'{commit}:results/{name}')
        if args.smoke:
            smoke(reference)
        else:
            check_files(reference, args.results or RESULTS, args.extensions)
    except (OSError, ValueError, csv.Error, subprocess.CalledProcessError) as exc:
        print(f'Regression check failed: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))
    sys.exit(main())
