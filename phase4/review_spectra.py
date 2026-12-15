"""Scoring audit from locally generated CSVs. Run python -m phase4.review_spectra."""
import csv
from collections import defaultdict
from hashlib import sha256
from itertools import product
from math import isclose, log10
from pathlib import Path
from statistics import median

import numpy as np


FIRS = ('wide', 'early')
PORTS = ('raw', *FIRS)
PHASES = (0, 8, 16, 24)
TONES = (4_000_000, 16_000_000)
DRAWS = np.random.Generator(np.random.PCG64([6402006, 3])).integers(16, size=(4096, 16))


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def close(actual, expected, tol=2e-7):
    check(isclose(float(actual), expected, rel_tol=0., abs_tol=tol), (actual, expected))


def rows(name):
    with Path('results', 'phase4', f'spectra_{name}.csv').open() as f:
        yield from csv.DictReader(f)


def index(name, *columns):
    table = {}
    for r in rows(name):
        key = tuple(r[c] for c in columns)
        check(key not in table, ('duplicate', key))
        table[key] = r
    return table


def tenths(x):
    n = round(float(x)*10)
    close(x, n/10, 1e-12)
    return n


def null_control():
    maxima = []
    for j, r in enumerate(rows('null')):
        check(int(r['seed']) == j, 'null coverage')
        for i in PHASES:
            check(r[f'status_{i}'] == 'complete' and int(r[f'clocks_{i}']) == 529408, 'null stop')
        m = max(min(float(r[f'{p}_{i}']) for i in PHASES) for p in PORTS)
        close(r['maximum'], m, 1e-16)
        maxima.append(m)
    check(len(maxima) == 999, 'null size')
    return sorted(maxima, reverse=True)


def records(job, seeds):
    """Map by frequency and physical drive. Retain failures in each phase block."""
    groups = defaultdict(dict)
    seen = set()
    for r in rows(job):
        check(r['case'] not in seen, 'duplicate case')
        seen.add(r['case'])
        f = int(r['hz'])
        n = 2097152 if f == TONES[1] else 32768
        key = int(r['seed'] or 0), int(r['phase'])
        block = groups[f, tenths(r['dac_db'])]
        check(key not in block and int(r['n']) == n and r['prior15'] == '0', r['case'])
        check(r['mode'] == ('joint' if seeds == 16 else 'quiet'), r['case'])
        if r['status'] == 'complete':
            check(int(r['clocks']) == 16*n+5120 and float(r['parseval']) < 2e-11, r['case'])
        else:
            check(r['status'] == 'guard' and all(not r[p+'_snr'] for p in PORTS), r['case'])
        block[key] = r
    keys = list(product(range(seeds), PHASES))
    for block in groups.values():
        check(set(block) == set(keys), 'missing seed or phase')
    check(len(seen) == {'levels':2712, 'noisy_levels':15296,
                        'confirm':56, 'noisy':128}[job], 'wrong case count')
    return {k: [v[j] for j in keys] for k, v in groups.items()}


def complete(block, port):
    return len(block) in (4, 64) and all(
        r['status'] == 'complete' and r[port+'_gain_ok'] == '1' for r in block)


def estimates(values):
    """Return central estimate and paired whole-seed replicates, center first."""
    v = [median(values[j:j+4]) for j in range(0, len(values), 4)]
    if len(v) == 1:
        return np.array(v)
    return np.r_[median(v), np.median(np.take(v, DRAWS), axis=1)]


def compare(row, name, vector):
    close(row[name], vector[0])
    if len(vector) > 1:
        lo, hi = np.quantile(vector[1:], [.025, .975])
        close(row[name+'_lo95'], lo)
        close(row[name+'_hi95'], hi)


def lines(job, by_case):
    """Sum distinct integrated bands in linear power, using integer folding."""
    table = index(job+'_lines', 'case', 'path', 'label')
    for case, r in by_case.items():
        if r['status'] != 'complete' or int(r['seed'] or 0):
            continue
        for p in PORTS:
            fs = 640_000_000 if p == 'raw' else 40_000_000
            taken, total = {0}, 0.
            for h in range(1, 6):
                line = table[case, p, f'H{h}']
                f = (h*int(r['hz'])) % fs
                f = min(f, fs-f)
                check(int(line['hz']) == f, line)
                if f in taken or f > 20_000_000:
                    check(not line['band_dbc'], line)
                elif h > 1:
                    total += 10**(float(line['band_dbc'])/10)
                else:
                    close(line['band_dbc'], 0.)
                taken.add(f)
            if total:
                close(r[p+'_thd'], 10*log10(total))
            else:
                check(not r[p+'_thd'], case)


def audit_masks(job, tones):
    by_case = {r['case']:r for block in tones.values() for r in block}
    lines(job, by_case)
    masks = index(job+'_masks', 'case', 'path', 'guard', 'order')
    for case, r in by_case.items():
        if r['status'] != 'complete':
            continue
        for p, g in product(PORTS, ('6', '8', '12')):
            ref = masks[case, p, g, '5']
            for h in ('3', '5', '9'):
                m = masks[case, p, g, h]
                d = 10**(float(m['thd'])/10) if m['thd'] else 0.
                close(m['sndr'], -10*log10(d+10**(-float(m['snr'])/10)))
                close(m['sndr'], float(ref['sndr']))
            if g == '6':
                for name in ('snr', 'sndr', 'thd'):
                    check(ref[name] == r[p+'_'+name], (case, p, name))
    snr, thd = [], []
    for (_, level), block in tones.items():
        for p in FIRS:
            if not all(complete(tones[f, level], p) for f in TONES):
                continue
            for g, h in product(('6', '8', '12'), ('3', '5', '9')):
                subset = [masks[r['case'], p, g, h] for r in block]
                snr.append(estimates([float(r['snr']) for r in subset])[0])
                if block[0]['hz'] == '4000000':
                    thd.append(estimates([float(r['thd']) for r in subset])[0])
    check(min(snr) > 76.5 and max(thd) < -78.5, 'mask sensitivity needs review')
    print(f'{job} across masks, lowest SNR {min(snr):.5f}, highest 4 MHz THD {max(thd):.5f} dB')


def audit_tones(joint, groups, job, tones, scale, p):
    hits, stops = [], 0
    for f in TONES:
        block = tones[f, 10*scale]
        stops += sum(r['status'] == 'guard' for r in block)
        group = groups[job, block[0]['mode'], str(f), str(scale), p]
        for metric, target in [('snr', 76), ('thd', -78), ('sndr', 74)]:
            if f == TONES[1] and metric != 'snr':
                continue
            field = metric+str(f//1_000_000)
            if not complete(block, p):
                check(not joint[field], field)
                continue
            v = estimates([float(r[p+'_'+metric]) for r in block])
            compare(group, metric, v)
            close(joint[field], v[0])
            if metric != 'sndr':
                hits.append(abs(v[0]-target) <= .5)
    check(stops == int(joint['tone_stops']), 'tone stops')
    check(not any(hits), 'tone hit needs review')
    check(joint['tone_metrics'] == ('miss' if len(hits) == 3 else 'incomplete'), 'tone score')


def level_curves(data, p, null):
    curves = {}
    for (f, x), block in data.items():
        check(f == 3_680_000, 'unexpected frequency')
        if not complete(block, p):
            continue
        if len(block) == 64:
            worst = min(float(r[p+'_projection']) for r in block)
            # The tenth largest null is excluded at 1% because ties count.
            check(worst > null[9], ('unresolved detection', p, x))
        curves[x] = estimates([float(r[p+'_snr']) for r in block])
    return curves


def fault_controls(tones, data, null):
    """Mutate isolated copies. All archived outputs remain untouched."""
    original = tones[TONES[1], -40]
    # Folding 16 MHz at 40 MS/s leaves one distinct harmonic at 8 MHz.
    # Counting H3 as a second H2 doubles the reported distortion power.
    r = original[0]
    bad = dict(r, wide_thd=str(float(r['wide_thd'])+10*log10(2)))
    try:
        lines('noisy', {r['case']:bad})
    except ValueError:
        pass
    else:
        raise ValueError('double count accepted')
    changed = [dict(r, wide_gain_ok='0'), *original[1:]]
    check(complete(original, 'wide') and not complete(changed, 'wide'), 'gain failure ignored')
    check(not complete(original[:-1], 'wide'), 'missing phase accepted')
    # A tie with the tenth largest of 999 null maxima has p >= 11/1000.
    k = (3_680_000, -860)
    tied = list(data[k])
    tied[0] = dict(tied[0], wide_projection=str(null[9]))
    try:
        level_curves({k:tied}, 'wide', null)
    except ValueError:
        pass
    else:
        raise ValueError('null tie accepted')
    print('Rejected double-counted H3, failed gain, missing phase and null tie.')


def audit_peak(joint, curves, noisy):
    candidates = [x for x in range(-100, 1) if x in curves]
    gap = next(x for x in range(-100, 1) if x not in curves)
    peak = np.take(candidates, np.argmax([curves[k] for k in candidates], axis=0))/10
    close(joint['peak_sites'], len(candidates))
    close(joint['first_peak_gap'], gap/10)
    compare(joint, 'peak_dac', peak)
    prefix = max(range(-100, gap), key=lambda x: curves[x][0])/10
    close(joint['prefix_peak'], prefix)
    grid = range(-930, -810, 5) if noisy else range(-1020, -700, 5)
    eligible = [x for x in grid if x in curves and x+5 in curves]
    cross = [x for x in eligible if curves[x][0] <= 0 < curves[x+5][0]]
    check(len(cross) == int(joint['brackets']) == int(noisy), 'zero bracket')
    if noisy:
        check(len(eligible) == len(grid), 'incomplete rising grid')
        # Even if any missing point wins, no earlier location can win.
        lower = min(gap/10, peak[0]) - (cross[0]+5)/10
        check(lower > 81.67, 'endpoint sensitivity')
        if joint['plot_fs'] == '0':
            print(f"{joint['path']} lower bound on sampled span {lower:.2f} dB")
        zero = np.full(peak.shape, np.nan)
        for x in eligible:
            a, b = curves[x], curves[x+5]
            i = np.isnan(zero) & (a <= 0) & (b > 0)
            zero[i] = (x+5*(-a[i])/(b[i]-a[i]))/10
        check(np.isfinite(zero).all(), 'missing resampled zero')
        compare(joint, 'zero', zero)
        compare(joint, 'span', peak-zero)
        close(joint['marker_span'], -3.2+float(joint['fs_dac'])-float(joint['plot_fs'])-zero[0])
        close(joint['prefix_span'], prefix-zero[0])
        check(prefix-zero[0] > 81.67, 'prefix sensitivity')
    check(len(candidates) < 101 and joint['joint'] == 'incomplete', 'peak search coverage')


def audit_boxes(key, joint, boxes, anchors, data, curves, p, null):
    noisy = key[0] == 'joint'
    lower, upper, hits, coarse = [], [], [], []
    shift = tenths(key[1])-tenths(key[2])
    for j, a in enumerate(anchors):
        b = boxes[key+(a['id'],)]
        x, dx = shift+tenths(a['x']), tenths(a['x_uncertainty'])
        y, dy = float(a['y']), float(a['y_uncertainty'])
        sites = range(x-dx, x+dx+1)
        blocks = [data[3_680_000, k] for k in sites]
        stops = sum(r['status'] == 'guard' for block in blocks for r in block)
        bad = sum(r[p+'_gain_ok'] == '0' for block in blocks for r in block)
        valid = [k for k in sites if k in curves]
        inside = [k for k in valid if y-dy <= curves[k][0] <= y+dy]
        hits.append(len(inside))
        coarse.append(len(set(inside) & {x-dx, x, x+dx}))
        for name, value in dict(x_dac=x/10, target=y, tolerance=dy, sites=len(sites),
                                medians=len(valid), inside=hits[-1], coarse=coarse[-1],
                                stops=stops, unresolved=bad).items():
            close(b[name], value)
        if noisy and j < 7:
            check(len(valid) == len(sites), 'missing rising median')
            check(min(float(r[p+'_projection']) for block in blocks for r in block) > null[0],
                  'rank exceeds 0.001')
            values = np.array([curves[k] for k in valid])
            lower.append(y-dy-values.max(axis=0))
            upper.append(y+dy-values.min(axis=0))
    for field, counts in [('rising_inside', hits), ('coarse_inside', coarse)]:
        close(joint[field], sum(n > 0 for n in counts[:7]))
    if noisy:
        gap = np.max(lower, axis=0)-np.min(upper, axis=0)
        check(gap[0] > 0 and np.argmax(lower, axis=0)[0] == 1 and
              np.argmin(upper, axis=0)[0] == 6, 'revisit common offset')
        lo, hi = np.quantile(gap[1:], [.025, .975])
        print(f'{p} origin {key[2]}, hits {hits[:7]}, offset gap {gap[0]:.5f} '
              f'[{lo:.5f}, {hi:.5f}] dB, nonpositive draws {sum(gap[1:] <= 0)}')
    else:
        check(sum(hits[:7]) == 0, 'quiet hit')


def audit_budget():
    """Construct the nonlinear contrast directly from paired powers."""
    base = {(r['hz'], r['phase']):r for r in rows('screen')
            if r['dac_db'] == '-4' and int(r['phase']) in PHASES}
    table = index('sensitivity', 'hz', 'phase', 'seed', 'mode')
    budget = index('budget', 'hz', 'path', 'source')
    sources = ('resistor', 'amplifier', 'source', 'dac', 'reference')
    for hz, p in product(map(str, TONES), PORTS):
        def power(r):
            return .5*10**((float(r[p+'_carrier'])-float(r[p+'_snr']))/10)
        contrast = np.zeros(16)
        for seed, i in product(range(16), map(str, PHASES)):
            key = hz, i, str(seed)
            individual = sum(power(table[key+(s,)]) for s in sources)
            contrast[seed] += (power(table[key+('joint',)])-individual+4*power(base[hz,i]))/4
        b = budget[hz,p,'interaction']
        close(b['measured_delta'], contrast.mean(), 1e-18)
        for field, val in zip(('lo95', 'hi95'), np.quantile(contrast[DRAWS].mean(axis=1), [.025, .975])):
            close(b[field], val, 1e-18)


def main():
    source = Path('data/anchors.csv')
    digest = sha256(source.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
    check(digest == '10533b43cb62163b58d7a23bd631b034edca1b8c0b207c4aeb976188f4578544',
          'sparse readings changed from protocol')
    with Path('data/claims.csv').open() as f:
        claims = {r['id']:r for r in csv.DictReader(f)}
    for name, expected in [('SNR4', 76), ('SNR16', 76), ('THD4', -78)]:
        check(claims[name]['kind'] == 'measured' and claims[name]['units'] == 'dB', name)
        close(claims[name]['value'], expected)
    with source.open() as f:
        anchors = [r for r in csv.DictReader(f) if r['series'] == 'snr']
    check([a['id'] for a in anchors] == [f'snr{i}' for i in range(1, 10)], 'anchor inventory')
    null = null_control()
    cols = ('mode', 'fs_dac', 'plot_fs', 'path')
    boxes, scores = index('boxes', *cols, 'anchor'), index('joint', *cols)
    groups = index('groups', 'job', 'mode', 'hz', 'dac_db', 'path')
    check(len(boxes) == 288 and len(scores) == 32, 'case inventory')
    for job, level_job, seeds, scales in [('confirm', 'levels', 1, range(-6, 1)),
                                         ('noisy', 'noisy_levels', 16, [-4])]:
        tones, data = records(job, seeds), records(level_job, seeds)
        audit_masks(job, tones)
        noisy = seeds == 16
        if noisy:
            fault_controls(tones, data, null)
        for p in FIRS:
            curves = level_curves(data, p, null)
            for scale, origin in product(scales, ('0', '-3.2')):
                key = ('joint' if noisy else 'quiet', str(scale), origin, p)
                j = scores[key]
                audit_tones(j, groups, job, tones, scale, p)
                audit_peak(j, curves, noisy)
                audit_boxes(key, j, boxes, anchors, data, curves, p, null)
                check(j['sampled_joint'] == ('miss' if noisy else 'incomplete'), 'sampled verdict')
    audit_budget()
    print('Verified masks, paired contrasts, 288 boxes and 32 incomplete joint searches.')


if __name__ == '__main__':
    from .records import need
    need('spectra')
    main()
