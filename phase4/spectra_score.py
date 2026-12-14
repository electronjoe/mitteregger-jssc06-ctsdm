"""Scoring of public compact records. No retuning or simulation in this module."""
import csv
from collections import defaultdict
from itertools import product

import numpy as np

from .spectra import (PATHS, TONES, SWEEP, OUT, ROOT_SEED, SCALES,
                      anchors, levels, store, trials)


def load(job):
    with (OUT/f'spectra_{job}.csv').open() as source:
        return list(csv.DictReader(source))


def checked(job):
    """Do not pool missing, duplicated or shifted phases into the reported medians."""
    rows = load(job)
    for ix, (r, case) in enumerate(zip(rows, trials(job), strict=True)):
        observed = (int(r['hz']), float(r['dac_db']) if r['dac_db'] else None,
                    int(r['phase']), int(r['n']), int(r['prior15']), r['mode'],
                    int(r['seed'] or 0))
        if r['case'] != f'{job}-{ix:05d}' or observed != case:
            raise ValueError('wrong order or corrupted case key')
        if r['status'] not in ('guard', 'complete', 'nonfinite'):
            raise ValueError(r['status'])
    return rows


def rank_p(statistic, null):
    """Count the observed statistic and include ties in the tail."""
    return (1+np.count_nonzero(null >= statistic))/(1+len(null))


def null_maxima():
    rows = load('null')
    if [int(r['seed']) for r in rows] != list(range(999)):
        raise ValueError('unavailable null experiment')
    return np.array([float(r['maximum']) if r['maximum'] else np.inf for r in rows])


# Resampling a single list of whole seeds preserves all cross-condition pairings.
BOOT = np.random.default_rng([ROOT_SEED, 3]).integers(16, size=(4096, 16))


def sample_stats(values, bootstrap=None, key=None):
    """Columns are phase positions. Each row holds one whole independent seed."""
    v = np.asarray(values)
    q10, center, q90 = np.percentile(v, [10, 50, 90], axis=1)
    stats = dict(zip(('', '_p10', '_p90'), map(np.median, (center, q10, q90))))
    if len(center) == 16:
        resampled = np.median(center[BOOT], axis=1)
        if bootstrap is not None:
            bootstrap[key] = resampled
        lo, hi = np.percentile(resampled, [2.5, 97.5])
        stats.update(lo95=lo, hi95=hi)
    return stats


def grouped(job, null=None, bootstrap=None, rows_override=None):
    by_key = defaultdict(list)
    for r in (checked(job) if rows_override is None else rows_override):
        if r['dac_db']:
            by_key[int(r['hz']), float(r['dac_db']), r['mode']].append(r)
    for (f, level, mode), rows in by_key.items():
        seeds = 1 if mode == 'quiet' or job == 'noisy_screen' else 16
        for path in PATHS:
            complete = [r for r in rows if r['status'] == 'complete']
            passed = [r for r in complete if r[path+'_gain_ok'] == '1']
            data = dict(job=job, mode=mode, hz=f, dac_db=level, path=path,
                        n=int(rows[0]['n']), records=len(rows), complete=len(complete),
                        guard=sum(r['status'] == 'guard' for r in rows),
                        nonfinite=sum(r['status'] == 'nonfinite' for r in rows),
                        gain_fail=len(complete)-len(passed),
                        repeats=sum(bool(r['period']) for r in complete),
                        excursions=sum(int(r['excursions']) > 0 for r in rows))
            if len(passed) < len(rows):
                data.update(detection='incomplete')
                yield data
                continue
            if job == 'noisy_levels':
                # Per seed use the least in-phase of four rotations. Every seed
                # has to clear the same maximum-over-search null threshold.
                stat = min(float(r[path+'_projection']) for r in rows)
                p = rank_p(stat, null)
                data.update(p_worst=p, detection='pass' if p <= .01 else 'unresolved')
            else:
                data.update(detection='no null')
            for name in ('snr', 'sndr', 'thd', 'carrier', 'noise'):
                if name == 'noise':
                    values = [float(r[path+'_carrier'])-float(r[path+'_snr']) for r in rows]
                elif not all(r[path+'_'+name] for r in rows):
                    continue
                else:
                    values = [float(r[path+'_'+name]) for r in rows]
                retain = job == 'noisy_levels' and path != 'raw' and name in ('snr', 'carrier', 'noise')
                stats = sample_stats(np.array(values).reshape((seeds, -1)),
                                     bootstrap if retain else None, (path, level, name))
                for suffix, value in stats.items():
                    if suffix in ('_p10', '_p90') and name in ('carrier', 'noise'):
                        continue
                    data[name+('_' if suffix and not suffix.startswith('_') else '')+suffix] = value
            yield data


def box(data, key, anchor):
    """One score per reading box. Every horizontal site is scored separately."""
    name, x, dx, y, dy = anchor
    k = int(10*key['fs_dac'])+x-int(10*key['plot_fs'])
    records = [(j, data[(k+j)/10]) for j in range(-dx, dx+1)]
    good = [(j, r['snr']) for j, r in records if 'snr' in r]
    center = data[k/10]
    hits = [j for j, s in good if abs(s-y) <= dy]
    result = dict(**key, anchor=name, x_dac=k/10, target=y, tolerance=dy,
                  sites=len(records), medians=len(good), inside=len(hits),
                  coarse=sum(abs(j) in (0, dx) for j in hits),
                  stops=sum(r['guard'] for _, r in records),
                  unresolved=sum(r['gain_fail'] for _, r in records),
                  untested_or_failed_null=sum(r['detection'] != 'pass' for _, r in records),
                  left=records[0][1].get('snr'), center=center.get('snr'),
                  right=records[-1][1].get('snr'), carrier=center.get('carrier'),
                  noise=center.get('noise'), lo95=center.get('snr_lo95'),
                  hi95=center.get('snr_hi95'))
    if good:
        j, best = min(good, key=lambda x: abs(x[1]-y))
        result.update(nearest_plot_db=(x+j)/10, nearest_error=best-y,
                      min_snr=min(v for _, v in good), max_snr=max(v for _, v in good))
    return result


def crossing(data, synthetic):
    """Report every adjacent *complete* 0.5 dB bracket, earliest first."""
    grid = range(-930, -810, 5) if synthetic else range(-1020, -700, 5)
    for k in grid:
        a, b = data[k/10], data[(k+5)/10]
        if 'snr' in a and 'snr' in b and a['snr'] <= 0 < b['snr']:
            zero = k/10-.5*a['snr']/(b['snr']-a['snr'])
            yield k/10, zero, a['detection'] == b['detection'] == 'pass'


def add_intervals(row, boot, rising, candidates):
    """Recompute the peak, crossing and fitted slopes for each whole-seed draw."""
    path = row['path']

    def limits(name, estimates):
        row[name+'_lo95'], row[name+'_hi95'] = np.percentile(estimates, [2.5, 97.5])

    x = np.array([r['x_dac'] for r in rising])
    if all((path, level, 'snr') in boot for level in x):
        w = (x-x.mean())/np.sum((x-x.mean())**2)
        for metric, name in [('snr', 'center'), ('carrier', 'carrier'), ('noise', 'noise')]:
            slopes = w@np.array([boot[path, k, metric] for k in x])
            limits(name+'_slope', slopes)
    grid = np.array([r['dac_db'] for r in candidates])
    snr = np.array([boot[path, k, 'snr'] for k in grid])
    peaks = grid[np.argmax(snr, axis=0)]
    limits('peak_dac', peaks)
    zeros = np.full(len(BOOT), np.nan)
    for k in range(-930, -810, 5):
        a, b = boot.get((path, k/10, 'snr')), boot.get((path, (k+5)/10, 'snr'))
        if a is None or b is None:
            continue
        hit = np.isnan(zeros) & (a <= 0) & (b > 0)
        zeros[hit] = k/10-.5*a[hit]/(b[hit]-a[hit])
    row['bootstrap_zeros'] = np.count_nonzero(np.isfinite(zeros))
    if np.isfinite(zeros).all():
        limits('zero', zeros)
        limits('span', peaks-zeros)


def joint(groups, bootstrap=None, *, extend=False):
    index = {(r['job'], r['hz'], r['dac_db'], r['path']): r for r in groups}
    boxes, joint_rows = [], []
    for synthetic in (False, True):
        tone_job = 'noisy' if synthetic else 'confirm'
        level_job = 'noisy_levels' if synthetic else 'levels'
        if not any(k[0] == tone_job for k in index):
            continue
        for scale, origin, path in product((-4,) if synthetic and not extend else SCALES, (0., -3.2), PATHS[1:]):
            key = dict(mode='joint' if synthetic else 'quiet', fs_dac=scale,
                       plot_fs=origin, path=path)
            t4, t16 = [index[tone_job, f, scale, path] for f in TONES]
            data = {k/10:index[level_job, SWEEP, k/10, path] for k in levels(synthetic and not extend)}
            marks = [box(data, key, anchor) for anchor in anchors()]
            boxes.extend(marks)
            rising = marks[:7]
            tone_stops = t4['guard']+t16['guard']
            row = dict(**key, tone_stops=tone_stops, records=t4['records']+t16['records'],
                       rising_inside=sum(m['inside'] > 0 for m in rising),
                       coarse_inside=sum(m['coarse'] > 0 for m in rising),
                       rising_stops=sum(m['stops'] for m in rising),
                       gain_fail=sum(m['unresolved'] for m in rising),
                       missing_null=sum(m['untested_or_failed_null'] for m in rising),
                       marker8_inside=marks[7]['inside'], marker9_inside=marks[8]['inside'])
            for name, r, metric, target in [('snr4', t4, 'snr', 76), ('snr16', t16, 'snr', 76),
                                           ('thd4', t4, 'thd', -78), ('sndr4', t4, 'sndr', 74)]:
                if metric in r:
                    row[name] = r[metric]
                    row[name+'_error'] = r[metric]-target
            if 'sndr4' in row:
                row['enob4'] = (row['sndr4']-10*np.log10(1.5))/(20*np.log10(2))
            if all(r['center'] is not None for r in rising):
                x = [r['x_dac'] for r in rising]
                for field in ('center', 'carrier', 'noise'):
                    row[field+'_slope'] = np.polyfit(x, [r[field] for r in rising], 1)[0]
            zeros = list(crossing(data, synthetic))
            row['brackets'] = len(zeros)
            if zeros:
                row['lower_bracket'], row['zero'], row['zero_detected'] = zeros[0]
            candidates = [data[k/10] for k in range(-100, 1) if 'snr' in data[k/10]]
            peak = max(candidates, key=lambda r: r['snr'])
            row.update(peak_dac=peak['dac_db'], peak_snr=peak['snr'], peak_sites=len(candidates))
            # Sensitivity to isolated high-level completions after an earlier stop.
            prefix = []
            for k in range(-100, 1):
                r = data[k/10]
                if 'snr' not in r:
                    row['first_peak_gap'] = k/10
                    break
                prefix.append(r)
            if prefix:
                row['prefix_peak'] = max(prefix, key=lambda r: r['snr'])['dac_db']
            if zeros:
                row['span'] = peak['dac_db']-row['zero']
                row['marker_span'] = rising[-1]['x_dac']-row['zero']
                if prefix:
                    row['prefix_span'] = row['prefix_peak']-row['zero']
            if synthetic and bootstrap is not None:
                add_intervals(row, bootstrap, rising, candidates)
            required = ('snr4', 'snr16', 'thd4')
            independent = all(k in row and abs(row[k+'_error']) <= .5 for k in required)
            row.update(tone_metrics='inside' if independent else
                       'miss' if all(k in row for k in required) else 'incomplete')
            complete = (all(k in row for k in required) and row['missing_null'] == 0 and
                        row.get('zero_detected') and peak['detection'] == 'pass')
            success = (complete and independent and row['rising_inside'] == 7 and
                       77.70 <= row['span'] <= 81.67)
            row['sampled_joint'] = 'pass' if success else 'miss' if complete else 'incomplete'
            row['joint'] = row['sampled_joint'] if len(candidates) == 101 else 'incomplete'
            joint_rows.append(row)
    return boxes, joint_rows


def score(deterministic=False):
    jobs = ['screen', 'confirm', 'levels']
    if not deterministic:
        jobs.extend(['noisy_screen', 'noisy', 'noisy_levels', 'sensitivity'])
    null = None if deterministic else null_maxima()
    bootstrap = {}
    records = [r for job in jobs for r in grouped(job, null, bootstrap)]
    boxes, joint_rows = joint(records, bootstrap)
    if not deterministic:
        store('groups', records)
        store('boxes', boxes)
        store('joint', joint_rows)
    return records, boxes, joint_rows
