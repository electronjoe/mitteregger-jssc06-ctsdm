"""Score the extended grid from locally generated aggregate tables."""
import csv
from collections import Counter
from itertools import product
from math import isclose, isfinite, log10
from pathlib import Path
from statistics import median

import numpy as np


FILES = Path('results/phase4')
F4, F16, SWEEP = 4_000_000, 16_000_000, 3_680_000
DRIVES = range(-60, 1, 10)  # All drive keys are integer tenths of a dB.
ORIGINS = (0, -32)
PORTS = ('raw', 'wide', 'early')
PHASES = (0, 8, 16, 24)
ZERO = range(-930, -809, 5)
PEAK = range(-100, 1)
METRICS = ('snr', 'sndr', 'thd', 'carrier', 'noise')
DRAWS = np.random.Generator(np.random.PCG64([6402006, 3])).integers(16, size=(4096, 16))


def require(condition, why):
    if not condition:
        raise ValueError(why)


def check(row, **expected):
    """Check explicit blanks as well as numerical values and categorical results."""
    for field, value in expected.items():
        actual = row[field]
        if value is None or isinstance(value, (str, bool)):
            ok = actual == ('' if value is None else str(value))
        else:
            ok = isclose(float(actual), value, rel_tol=0, abs_tol=2e-7)
        require(ok, (field, actual, value, row.get('case')))


def read(stem):
    with (FILES / (stem+'.csv')).open(newline='') as stream:
        yield from csv.DictReader(stream)


def tenths(x):
    k = round(10*float(x))
    require(k/10 == float(x), 'off-grid drive')
    return k


def readings():
    with Path('data/anchors.csv').open() as stream:
        boxes = [(r['id'], tenths(r['x']), float(r['y']), float(r['y_uncertainty']))
                 for r in csv.DictReader(stream) if r['series'] == 'snr'
                 and r['figure'] == '17' and float(r['x_uncertainty']) == .5]
    require([b[0] for b in boxes] == [f'snr{i}' for i in range(1, 10)], 'Fig. 17 inventory')
    return boxes


def sites(boxes, drives, search):
    centers = {d-o+b[1] for d, o, b in product(drives, ORIGINS, boxes)}
    return set(search) | set(PEAK) | {c+j for c in centers for j in range(-5, 6)}


def null_distribution():
    maxima = []
    for seed, r in zip(range(999), read('spectra_null'), strict=True):
        require(int(r['seed']) == seed, 'null order')
        for phase in PHASES:
            require(int(r[f'clocks_{phase}']) == 529408 and r[f'status_{phase}'] == 'complete',
                    'incomplete null')
        projections = np.array([[float(r[f'{p}_{q}']) for q in PHASES] for p in PORTS])
        m = projections.min(axis=1).max()
        require(np.isfinite(projections).all() and float(r['maximum']) == m, 'null maximum')
        maxima.append(m)
    return np.sort(maxima)


def rank(null, values):
    # Worst p over confirmation seeds. Ties belong to the upper tail.
    minima = np.reshape(values, (16, 4)).min(axis=1)
    return (1000-int(np.searchsorted(null, minima, side='left').min()))/1000


def plan(boxes):
    primary = sites(boxes, [-40], ZERO)
    full = sites(boxes, DRIVES, range(-1020, -699, 5))
    extra = sorted(full-primary)
    require((len(primary), len(extra)) == (239, 439), 'drive inventory')
    for tag, name, levels, start in [
            ('spectra_noisy_levels', 'noisy_levels', sorted(primary), 0),
            *((f'spectra_ext_levels_{j}', 'scale_levels', extra, j*16) for j in range(4))]:
        count = 64 if name == 'noisy_levels' else 16
        keys = ((SWEEP, level, t//4, PHASES[t % 4], 32768)
                for t, level in product(range(start, start+count), levels))
        yield tag, name, 'noisy_levels', start*len(levels), keys
    for pre, name, drives in [('spectra_', 'noisy', [-40]),
                              ('', 'scale_tones', [k for k in DRIVES if k != -40])]:
        tones = ((f, d, s, i, 32768 if f == F4 else 2097152)
                 for d, f, s, i in product(drives, (F4, F16), range(16), PHASES))
        yield pre+name, name, 'noisy', 0, tones
        screen = ((f+j, d, 0, i, 32768)
                  for d, f, j, i in product(drives, (F4, F16), (0, -13000, 13000), range(32)))
        yield pre+name+'_screen', name+'_screen', 'noisy_screen', 0, screen


def power(snr, thd):
    return -10*log10(10**(-float(snr)/10)+(10**(float(thd)/10) if thd else 0))


def ingest(boxes):
    """Keep numeric blocks only, except for completed confirmations used by line checks."""
    groups, tones = {}, {}
    census = Counter()
    for stem, label, job, start, sequence in plan(boxes):
        screen = job == 'noisy_screen'
        for ix, (r, key) in enumerate(zip(read(stem), sequence, strict=True), start):
            case = f'{label}-{ix:05d}'
            f, level, seed, phase, n = key
            actual = int(r['hz']), tenths(r['dac_db']), int(r['seed']), int(r['phase']), int(r['n'])
            require(actual == key and r['case'] == case and r['prior15'] == '0'
                    and r['mode'] == 'joint', case)
            group = job, f, level
            if group not in groups:
                count = 32 if screen else 64
                groups[group] = Counter(), np.full((3, 6, count), np.nan)
            stats, values = groups[group]
            col = phase if screen else 4*seed+phase//8
            stats['records'] += 1
            stats['excursions'] += int(r['excursions']) > 0
            stats[r['status']] += 1
            census[job, r['status']] += 1
            limit = n*16+5120
            if r['status'] != 'complete':
                require(r['status'] == 'guard' and float(r['peak']) > 32 and
                        0 < int(r['clocks']) <= limit, case)
                require(all(not v for k, v in r.items() if k.startswith(PORTS)), case)
                continue
            require(float(r['peak']) <= 32 and int(r['clocks']) == limit and
                    0 <= float(r['parseval']) < 2e-11, case)
            stats['repeats'] += bool(r['period'])
            if job == 'noisy':
                tones[case] = r
            for a, p in zip(values, PORTS):
                snr, sndr, thd, carrier, projection = [r[p+'_'+k] for k in
                                                      (*METRICS[:4], 'projection')]
                require(bool(thd) == (p != 'raw' or f*2 <= 20_000_000), case)
                require(abs(power(snr, thd)-float(sndr)) < 2e-7, case)
                if r[p+'_gain_ok'] == '0':
                    stats[p] += 1
                    continue
                require(r[p+'_gain_ok'] == '1' and abs(float(carrier)-level/10) <= 3
                        and isfinite(float(projection)), case)
                a[:, col] = (snr, sndr, thd or np.nan, carrier, float(carrier)-float(snr), projection)
    require(len(groups) == 678+14+42, 'group coverage')
    for level, expected in [(-26, 1), (-25, 2)]:
        stats, block = groups['noisy_levels', SWEEP, level]
        require(stats['guard'] == 16*expected and
                (np.isnan(block[:, 0].reshape(3, 16, 4)).sum(axis=2) == expected).all(),
                'peak censoring pattern changed')
    print('Record counts', sorted(census.items()))
    return groups, tones


def centers(v):
    """Median of four phases or 32 screen phases, one value per seed."""
    size = 32 if v.size == 32 else 4
    ordered = np.sort(v.reshape(-1, size))
    return (ordered[:, size//2-1]+ordered[:, size//2])/2


def resample(v):
    samples = np.sort(v[DRAWS], axis=1)
    return (samples[:, 7]+samples[:, 8])/2


def ci(row, key, samples):
    # Linear interpolation at (4096 - 1) * {0.025, 0.975}.
    ordered = np.sort(samples)
    check(row, **{key+'_lo95': .625*ordered[102]+.375*ordered[103],
                  key+'_hi95': .625*ordered[-103]+.375*ordered[-104]})


def envelope(v):
    """Outer bounds under every finite completion of censored observations."""
    return tuple(median(centers(np.where(np.isnan(v), x, v))) for x in (-np.inf, np.inf))


def audit_groups(groups, null, boxes, table):
    derived, draws = {}, {}
    fit = {d-o+b[1] for d, o, b in product(DRIVES, ORIGINS, boxes[:7])}
    retain = set(ZERO) | set(PEAK) | {d-o+b[1] for d, o, b in product(DRIVES, ORIGINS, boxes)}
    ranks, minima = [], []
    for (job, f, level), (counts, values) in groups.items():
        for p, block in zip(PORTS, values):
            row = table.pop((job, f, level, p))
            size = block.shape[-1]
            check(row, mode='joint', n=2097152 if job == 'noisy' and f == F16 else 32768,
                  records=size, complete=counts['complete'], guard=counts['guard'], nonfinite=0,
                  repeats=counts['repeats'], excursions=counts['excursions'], gain_fail=counts[p])
            require(counts['records'] == size, 'incomplete block')
            valid = np.isfinite(block[0]).all()
            score = dict(stops=counts['guard'], bad=counts[p], passed=False,
                         bounds=envelope(block[0]))
            derived[job, f, level, p] = score
            if not valid:
                check(row, detection='incomplete', p_worst=None)
                require(not any(v for k, v in row.items() if k.startswith(METRICS)), 'partial median')
                continue
            if f == SWEEP:
                r = rank(null, block[-1])
                ranks.append(r)
                minima.append(block[-1].min())
                score['passed'] = r <= .01
                check(row, p_worst=r, detection='pass' if r <= .01 else 'unresolved')
            else:
                check(row, p_worst=None, detection='no null')
            for name, v in zip(METRICS, block[:5]):
                if np.isnan(v).all():
                    require(not any(x for k, x in row.items() if k.startswith(name)), 'empty mask')
                    continue
                seed = centers(v)
                score[name] = median(seed)
                check(row, **{name: score[name]})
                if name in METRICS[:3]:
                    lo, hi = np.quantile(v.reshape(len(seed), -1), [.1, .9], axis=1)
                    check(row, **{name+'_p10': median(lo), name+'_p90': median(hi)})
                if size == 32:
                    check(row, **{name+'_lo95': None, name+'_hi95': None})
                    continue
                samples = resample(seed)
                ci(row, name, samples)
                if f == SWEEP and p != 'raw' and (
                        (name == 'snr' and level in retain) or
                        (level in fit and name in ('snr', 'carrier', 'noise'))):
                    draws[p, level, name] = samples
    require(not table, 'extra groups')
    print(f'{len(ranks)} tested site/port pairs, worst rank {max(ranks):.3f}, '
          f'minimum projection {min(minima):.9g}, null maximum {null[-1]:.9g}, tenth highest {null[-10]:.9g}')
    return derived, draws


def probes(tones):
    """Verify diagnostic rows for all and only the eligible confirmation records."""
    expected = set(product(tones, PORTS, (6, 8, 12), (3, 5, 9)))
    masks = {}
    for stem in ('spectra_noisy', 'scale_tones'):
        for r in read(stem+'_masks'):
            k = r['case'], r['path'], int(r['guard']), int(r['order'])
            expected.remove(k)
            check(r, sndr=power(r['snr'], r['thd']))
            masks[k] = r
    require(not expected, 'missing mask')
    offsets = (-12000000, -1000000, -200000, -100000, -10000, -1000,
               1000, 10000, 100000, 200000, 1000000)
    lines = {}
    for stem in ('spectra_noisy', 'scale_tones'):
        for r in read(stem+'_lines'):
            k = r['case'], r['path'], r['label']
            require(k not in lines, 'repeated line')
            if r['bin_hz']:
                df = 40_000_000/int(tones[k[0]]['n'])
                frequency = int(int(r['hz'])/df+.5)*df
                require(abs(float(r['bin_hz'])-frequency) <= .00051 and
                        float(r['bin_dbc']) <= float(r['band_dbc'])+2e-7, 'invalid line bin')
            lines[k] = r
    print(f'{len(masks)} masks and {len(lines)} spectral probes')
    for case, p in product(tones, PORTS):
        base = tones[case]
        for g, order in product((6, 8, 12), (3, 5, 9)):
            m = masks[case, p, g, order]
            check(m, sndr=float(masks[case, p, g, 5]['sndr']))
            if (g, order) == (6, 5):
                require(all(m[k] == base[p+'_'+k] for k in METRICS[:3]), 'mask mismatch')
        if int(base['seed']):
            continue
        f = int(base['hz'])
        rate = 640_000_000 if p == 'raw' else 40_000_000
        seen, distortion = {0}, 0.
        for h in range(1, 6):
            line = lines.pop((case, p, f'H{h}'))
            x = min(h*f % rate, -h*f % rate)
            check(line, hz=x)
            if x in seen or x > 20_000_000:
                check(line, band_dbc=None, bin_dbc=None)
            elif h > 1:
                distortion += 10**(float(line['band_dbc'])/10)
            else:
                check(line, band_dbc=0)
            seen.add(x)
        check(base, **{p+'_thd': 10*log10(distortion) if distortion else None})
        if f == F16:
            for df in offsets:
                line = lines.pop((case, p, f'{df:+d} Hz'))
                check(line, hz=f+df, note='probe' if df == -12000000 else 'sideband')
    require(not lines, 'extra line')
    # Search over all nine labelings even if the chosen masks vary by metric.
    favorable = {'snr4': [], 'snr16': [], 'thd4': []}
    for d, p in product(DRIVES, PORTS[1:]):
        pair = [r for r in tones.values() if tenths(r['dac_db']) == d and r[p+'_gain_ok'] == '1']
        if len(pair) != 128:
            continue
        for name, g, h in product(favorable, (6, 8, 12), (3, 5, 9)):
            f = F16 if name == 'snr16' else F4
            v = sorted((int(r['seed']), int(r['phase']), float(masks[r['case'], p, g, h][name[:3]]))
                       for r in pair if int(r['hz']) == f)
            favorable[name].append(median(centers(np.array([x[2] for x in v]))))
    extrema = {k: float((max if k == 'thd4' else min)(v)) for k, v in favorable.items()}
    print('Most favorable eligible masks', extrema)
    require(min(extrema['snr4'], extrema['snr16']) > 76.5 and extrema['thd4'] < -78.5,
            'a mask choice reached a tone interval')


def table(name):
    rows = {}
    for r in read('spectra_ext_'+name):
        if name == 'groups':
            key = (r['job'], int(r['hz']), tenths(r['dac_db']), r['path'])
        else:
            key = (tenths(r['fs_dac']), tenths(r['plot_fs']), r['path'])
            if name == 'boxes':
                key += (r['anchor'],)
        require(key not in rows and r['mode'] == 'joint', key)
        rows[key] = r
    return rows


def endpoints(row, data, draws, port, marker):
    # One sign transition throughout the wider diagnostic sweep is a stronger
    # check than just taking the first rising pair in the frozen search.
    extended = range(-1020, -699, 5)
    transitions = [k for k in extended[1:] if (data[k-5]['snr'] > 0) != (data[k]['snr'] > 0)]
    require(len(transitions) == 1 and transitions[0] in ZERO[1:], 'ambiguous transition')
    high = transitions[0]
    low = high-5
    valid = [k for k in PEAK if 'snr' in data[k]]
    gap = next(k for k in PEAK if k not in valid)
    prefix = max((k for k in valid if k < gap), key=lambda k: data[k]['snr'])
    eligible = np.array(valid)

    def samples(k):
        return np.r_[data[k]['snr'], draws[port, k, 'snr']]

    grid = np.array([samples(k) for k in ZERO])
    require((grid[0] < 0).all() and (grid[-1] > 0).all(), 'missing resampled crossing')
    idx = (grid > 0).argmax(axis=0)
    col = np.arange(len(idx))
    a, b = grid[idx-1, col], grid[idx, col]
    zero = (np.array(ZERO)[idx]-5*b/(b-a))/10
    best = eligible[np.argmax([samples(k) for k in valid], axis=0)]
    peak = int(best[0])
    detected = data[low]['passed'] and data[high]['passed']
    check(row, brackets=1, lower_bracket=low/10, zero=zero[0], zero_detected=detected,
          peak_dac=peak/10, peak_snr=data[peak]['snr'], peak_sites=len(valid),
          first_peak_gap=gap/10, prefix_peak=prefix/10, bootstrap_zeros=4096,
          span=peak/10-zero[0], prefix_span=prefix/10-zero[0], marker_span=marker/10-zero[0])
    for name, vector in [('zero', zero), ('peak_dac', best/10), ('span', best/10-zero)]:
        ci(row, name, vector[1:])
    # Even completing the stopped trials arbitrarily leaves fixed information.
    floor = max(data[k]['bounds'][0] for k in PEAK)
    earliest = min(k for k in PEAK if data[k]['bounds'][1] >= floor)
    return (detected and data[peak]['passed'], peak/10-zero[0], len(valid),
            earliest, (earliest-high)/10)


def boxes_for(key, row, data, readings, archive, draws):
    d, o, port = key
    hits, coarse, possible, rising, x = [], [], [], [], []
    for j, (label, plot, y, dy) in enumerate(readings):
        b = archive.pop(key+(label,))
        center = d-o+plot
        window = range(center-5, center+6)
        v = {k: data[k]['snr'] for k in window if 'snr' in data[k]}
        inside = {k for k in v if y-dy <= v[k] <= y+dy}
        endpoints = {center, center-5, center+5}
        coarse.append(len(inside & endpoints))
        hits.append(len(inside))
        possible.append(any(lo <= y+dy and hi >= y-dy
                            for lo, hi in (data[k]['bounds'] for k in window)))
        if j < 7:
            x.append(center)
            rising.extend(data[k] for k in window)
        near = min(v, key=lambda k: abs(v[k]-y)) if v else None
        check(b, x_dac=center/10, target=y, tolerance=dy, sites=11, medians=len(v),
              inside=hits[-1], coarse=coarse[-1], stops=sum(data[k]['stops'] for k in window),
              unresolved=sum(data[k]['bad'] for k in window),
              untested_or_failed_null=sum(not data[k]['passed'] for k in window),
              left=v.get(center-5), center=v.get(center), right=v.get(center+5),
              carrier=data[center].get('carrier'), noise=data[center].get('noise'),
              nearest_plot_db=(near+o-d)/10 if v else None, nearest_error=v[near]-y if v else None,
              min_snr=min(v.values(), default=None), max_snr=max(v.values(), default=None))
        if center in v:
            lo, hi = np.quantile(draws[port, center, 'snr'], [.025, .975])
            check(b, lo95=lo, hi95=hi)
        else:
            check(b, lo95=None, hi95=None)
    good = sum(bool(h) for h in hits[:7])
    failed = sum(not a['passed'] for a in rising)
    check(row, rising_inside=good, coarse_inside=sum(bool(h) for h in coarse[:7]),
          rising_stops=sum(a['stops'] for a in rising), gain_fail=sum(a['bad'] for a in rising),
          missing_null=failed, marker8_inside=hits[7], marker9_inside=hits[8])
    for tag, metric in [('center_slope', 'snr'), ('carrier_slope', 'carrier'), ('noise_slope', 'noise')]:
        if any(metric not in data[k] for k in x):
            check(row, **{tag: None, tag+'_lo95': None, tag+'_hi95': None})
            continue
        z = np.array([np.r_[data[k][metric], draws[port, k, metric]] for k in x])
        design = np.column_stack([np.array(x)/10, np.ones(7)])
        slope = np.linalg.pinv(design)[0] @ z
        check(row, **{tag:slope[0]})
        ci(row, tag, slope[1:])
    return good, failed, sum(possible[:7]), x[-1]


def audit_joint(derived, draws, readings, boxes, joint):
    totals = Counter()
    for d, o, p in product(DRIVES, ORIGINS, PORTS[1:]):
        key = d, o, p
        row = joint.pop(key)
        t4, t16 = [derived['noisy', f, d, p] for f in (F4, F16)]
        check(row, records=128, tone_stops=t4['stops']+t16['stops'])
        if d in (-30, -20) and o == 0:
            lo, hi = t16['bounds']
            print(f'{d/10:g} dB {p}, 16 MHz SNR completion limits [{lo:.5f}, {hi:.5f}] dB')
            require(lo > 76.5, 'stopped tone allows SNR match')
        errors = []
        for name, t, metric, target in [('snr4', t4, 'snr', 76), ('snr16', t16, 'snr', 76),
                                        ('thd4', t4, 'thd', -78), ('sndr4', t4, 'sndr', 74)]:
            value = t.get(metric)
            error = None if value is None else value-target
            check(row, **{name:value, name+'_error':error})
            if metric != 'sndr' and error is not None:
                errors.append(abs(error))
        check(row, enob4=log10(10**(t4['sndr']/10)/1.5)/log10(4) if 'sndr' in t4 else None)
        data = {k:r for (job, f, k, path), r in derived.items() if f == SWEEP and path == p}
        hit, missing, upper, marker = boxes_for(key, row, data, readings, boxes, draws)
        detected, span, count, first, bound = endpoints(row, data, draws, p, marker)
        tones = 'incomplete' if len(errors) != 3 else 'miss' if max(errors) > .5 else 'inside'
        sampled = 'incomplete'
        if not missing and detected and tones != 'incomplete':
            sampled = 'pass' if tones == 'inside' and hit == 7 and 77.70 <= span <= 81.67 else 'miss'
        full = sampled if count == 101 else 'incomplete'
        check(row, tone_metrics=tones, sampled_joint=sampled, joint=full)
        totals[sampled, full] += 1
        print(f'{d/10:g} dB, origin {o/10:g}, {p}: {hit} boxes hit, at most {upper} after '
              f'arbitrary completion, {missing} unresolved rising sites')
        if (d, o) == (-40, 0):
            lo, hi = data[first]['bounds']
            previous = max(data[k]['bounds'][1] for k in PEAK if k < first)
            print(f'{p} earliest peak {first/10:g} dB, SNR [{lo:.6f}, {hi:.6f}] dB, '
                  f'upper limit at all lower drives {previous:.6f} dB, span >= {bound:g} dB')
        require(upper <= 5 and bound > 81.67, 'revisit arbitrary completion test')
    require(not boxes and not joint, 'extra rows')
    print('Sampled and full decisions', sorted(totals.items()))


def controls(groups, null):
    # Deliberately reverse one of 64 projections without changing the spectrum.
    x = groups['noisy_levels', SWEEP, -860][1][1, -1].copy()
    require(rank(null, x) == .001, 'reference detection')
    x[0] *= -1
    rejected = rank(null, x)
    require(rejected > .01, 'reversed projection accepted')
    x[0] = null[-9]
    require(rank(null, x) == .010, '1% threshold')
    x[0] = null[-10]
    require(rank(null, x) == .011, 'tied null counted incorrectly')
    # Censor one phase per seed. Each median stays between the means
    # of the lowest two and highest two surviving values.
    y = np.tile([np.nan, 20., 30., 60.], 16)
    require(envelope(y) == (25., 45.), 'completion envelope')
    print(f'One reversed projection changes rank from 0.001 to {rejected:.3f}. '
          'The tenth-highest null tie fails at 0.011.')


def main():
    boxes = readings()
    null = null_distribution()
    groups, tones = ingest(boxes)
    controls(groups, null)
    probes(tones)
    derived, draws = audit_groups(groups, null, boxes, table('groups'))
    audit_joint(derived, draws, boxes, table('boxes'), table('joint'))


if __name__ == '__main__':
    from .records import need
    need('grid')
    main()
