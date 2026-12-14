"""Lightweight controls, replayable event windows and publication checks."""
import csv
import math
from itertools import islice
import sys
from statistics import median

import numpy as np
from scipy import linalg

from .spectra import (D, E, FS, RATE, BW, PATHS, QUADS, SMALL, START, TONES,
                      SWEEP, ROOT_SEED, classify, decimate, fit, period,
                      simulate, spectrum, store, trials)
from .spectra_score import checked, load, rank_p


def require(value, message):
    if not value:
        raise ArithmeticError(message)


def events(code, lo, hi, broken=False):
    """Reconstruct the edge state independently by splitting the oscillator at T/2."""
    name, ix = code.rsplit('-', 1)
    rows = []
    f, level, i, n, prev, mode, seed = next(islice(trials(name), int(ix), None))
    trace = []
    family = 4 if name == 'noisy_screen' else 1
    simulate(f, level, i, n, prev/15., mode, seed, family=family, trace=trace, capture=(lo, hi))
    a = np.zeros((7, 7))
    a[:3, :3] = E.A
    a[:3, 3] = [-1., 0., -E.r]
    a[0, 4] = a[0, 6] = 1.
    a[4, 5] = 2*np.pi*f/FS
    a[5, 4] = -a[4, 5]
    half = linalg.expm(.5*a)
    for j, pre, post, z, spec in trace:
        v = pre[2]-D*pre[3]
        expected = max(-7, min(8, math.floor(7.5*v)+1))
        require(post[3] == (2*expected-1)/15, 'quantizer disagreement')
        theta = spec[1]*j+spec[2]
        amp = spec[3]
        dc = z[0]+z[1]-z[2]+z[4]
        gain = -z[3] if broken else z[3]
        initial = np.r_[pre[:4], amp*math.sin(theta), amp*math.cos(theta), dc-gain*pre[3]]
        edge = half@initial
        edge[3] = post[3]
        edge[6] = dc-gain*post[3]
        error = max(abs((half@edge)[:3]-post[:3]))
        rows.append(dict(case=code, clock=j, v=v, prior15=round(pre[3]*15),
                         word15=round(post[3]*15), dc=dc, reference=z[3],
                         x1=pre[0], x2=pre[1], x3=pre[2],
                         half_x1=edge[0], half_x2=edge[1], half_x3=edge[2],
                         next_x1=post[0], next_x2=post[1], next_x3=post[2],
                         difference=error, guard=int(post[11])))
    return rows


def examples():
    rows = (events('confirm-00008', 0, 16)+events('confirm-00052', 0, 35)+
            events('noisy-00000', 0, 32)+events('levels-00000', START, START+16))
    require(max(row['difference'] for row in rows) < 1e-12, 'split flow discrepancy')
    store('events', rows)


def trace_to_stdout(code, lo, hi):
    if hi <= lo or lo < 0:
        raise ValueError('specify a positive half-open interval')
    rows = events(code, lo, hi)
    if not rows:
        raise ValueError('interval outside completed run')
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)


def check():
    import engine
    import meter
    import study

    # Match nominal words, independent FIR evaluation and the archived meter.
    for f, i in [(TONES[0], 0), (TONES[1], 0), (SWEEP, 8), (TONES[0]+13000, 16)]:
        y, state = simulate(f, -4, i, SMALL)
        ref = engine.run(E, len(y), 10.**(-4/20.), f, phase=2*np.pi*i/32)
        require(not state[11] and np.array_equal(y/15, ref.codes), 'word mismatch')
        raw = y[START:START+16*SMALL]
        if f in TONES:
            require(period(raw) == ((320, 496004) if f == TONES[0] else (520, 11597)),
                    'suffix changed')
        for path, x in zip(PATHS, [raw, *decimate(y, SMALL)]):
            fs = FS if path == 'raw' else RATE
            a = raw/15. if path == 'raw' else study.decimate(ref.codes, SMALL, path)
            if fs == RATE:
                require(max(abs(a-x)) < 1e-12, 'FIR disagreement')
            m = meter.analyze(a, fs, f, BW)
            p, _ = spectrum(x, path == 'raw')
            measured = classify(p, f, raw=path == 'raw')[0]
            for k in ('snr', 'sndr', 'thd'):
                target = m[k+'_db']
                if not np.isfinite(target):
                    require(measured[k] is None, 'empty harmonic mask')
                else:
                    tol = .001 if target < -140 else 1e-6
                    require(abs(measured[k]-target) < tol, 'meter discrepancy')
            require(abs(10*np.log10(abs(fit(x, f, fs))**2)-m['dbfs']) < .001, 'sine fit')
    for f, stop in zip(TONES, (236, 34)):
        y, state = simulate(f, 0., 0, SMALL)
        require(len(y) == stop and state[11] == 1, 'guard control')
    rng = np.random.default_rng([ROOT_SEED, 0, 5, 16])
    draws = rng.standard_normal((START+16*SMALL+1024, 5))
    args = (SWEEP, -85, 16, SMALL)
    one, _ = simulate(*args, mode='joint', family=0, seed=5, chunk=997)
    two, _ = simulate(*args, mode='joint', draws=draws)
    require(np.array_equal(one, two), 'noise depends on chunk size')
    good = max(r['difference'] for r in events('noisy-00000', 0, 64))
    bad = max(r['difference'] for r in events('noisy-00000', 0, 64, broken=True))
    require(good < 1e-12 and bad > 1e-6, 'missed reference sign fault')
    require(rank_p(990, np.arange(999)) == .01 and
            rank_p(989, np.arange(999)) > .01, 'null rank or tie handling')
    print(f'split flow {good:.3g}, reversed reference {bad:.3g}')
    from .spectra_noise import fixture
    fixture()


def verify():
    """Checks on committed records without regenerating long trajectories."""
    for job in ('screen', 'confirm', 'preload', 'levels', 'noisy_screen', 'noisy', 'noisy_levels', 'sensitivity'):
        rows = checked(job)
        for r in rows:
            if r['status'] != 'complete':
                require(not any(r[p+'_snr'] for p in PATHS), 'scored a stopped case')
                continue
            require(float(r['parseval']) < 2e-11, 'Parseval')
            require(int(r['clocks']) == START+16*int(r['n'])+1024, 'trim failure')
            for p in PATHS:
                if r[p+'_gain_ok'] != '1':
                    continue
                snr, sndr = float(r[p+'_snr']), float(r[p+'_sndr'])
                distortion = float(r[p+'_thd'] or '-inf')
                pred = -10*np.log10(10**(-snr/10)+10**(distortion/10))
                require(abs(pred-sndr) <= 1e-6, 'disjoint mask power mismatch')
    for r in load('null'):
        maximum = max(min(float(r[f'{p}_{i}']) for i in QUADS) for p in PATHS)
        require(maximum == float(r['maximum']), 'incorrect null maximum')
    require(len(load('null')) == 999, 'null coverage')
    summary = load('joint')
    require(len(summary) == 32 and not any(r['joint'] == 'pass' for r in summary),
            'reconsider joint result')
    originals = {'quiet':load('confirm'), 'joint':load('noisy')}
    for r in summary:
        for f, metric, tag in [(TONES[0], 'snr', 'snr4'), (TONES[1], 'snr', 'snr16'),
                               (TONES[0], 'thd', 'thd4')]:
            selected = [x for x in originals[r['mode']] if int(x['hz']) == f and
                        float(x['dac_db']) == float(r['fs_dac'])]
            data = r['path']+'_'+metric
            if any(x[r['path']+'_gain_ok'] != '1' for x in selected):
                require(not r[tag], 'incomplete median reported')
                continue
            medians = [median(float(x[data]) for x in selected if x['seed'] == seed)
                       for seed in {x['seed'] for x in selected}]
            require(abs(median(medians)-float(r[tag])) < 1e-7, 'incorrect tone median')
        if r['mode'] == 'quiet':
            require(r['joint'] == 'incomplete', 'deterministic detection claim')
        if r['tone_metrics'] == 'miss':
            require(any(abs(float(r[k+'_error'])) > .5 for k in ('snr4', 'snr16', 'thd4')),
                    'spurious rounding miss')
    require(len(load('boxes')) == 32*9, 'box coverage')
    print('Verified case identities, powers, null maxima, coverage and joint decision')


def spot():
    """Regenerate two nominal quadrature records plus failure and stochastic controls."""
    from .spectra import record_case
    for job, indices in [('confirm', [8, 36, 52]), ('noisy', [0]), ('levels', [0]),
                         ('noisy_levels', [0, 977])]:
        archive = load(job)
        for ix in indices:
            case = next(islice(trials(job), ix, None))
            fresh = record_case(job, ix, case, [], [])
            r = archive[ix]
            for field in ('case', 'status', 'clocks', 'period', 'prefix', 'excursions'):
                value = fresh.get(field)
                require(('' if value is None else str(value)) == r[field], f'{field} changed')
            for path in PATHS:
                if not fresh.get(path+'_gain_ok'):
                    continue
                for metric in ('snr', 'sndr', 'thd'):
                    value = fresh.get(path+'_'+metric)
                    if value is None:
                        continue
                    target = float(r[path+'_'+metric])
                    tol = .001 if target < -140 else 1e-5
                    require(abs(target-value) < tol, f'{path} {metric} changed')
            print(r['case'], r['status'], r['clocks'])
