"""Integrated experiments. Run via make so BLAS and compiler settings are fixed."""
import argparse
import csv
import json
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
from scipy.signal import firwin, freqz, upfirdn

import meter
from engine import BW, FS, RATE, Plant, candidate, maps, response, run

OUT = Path('results')
START = 4096
DRIVE = 10.**(-4/20.)
LEVELS = [-30, -18, -12, -9, -6, -4, -3, -2, -1, 0, 1]
FILTERS = {'wide': (2049, 20e6, 9.), 'early': (1025, 19e6, 8.)}
KEYS = ['snr_db', 'sndr_db', 'thd_db', 'sfdr_db', 'enob', 'enob_corrected', 'dbfs']
SEEDS = [2006, 2643, 640, 2026]


def db(x):
    return 20*np.log10(np.maximum(1e-20, np.abs(x)))


def dump(name, rows):
    rows = list(rows)
    with (OUT/(name+'.csv')).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r)),
                                lineterminator='\n')
        writer.writeheader()
        for row in rows:
            if row.get('thd_db') == -np.inf:
                row = dict(row, thd_db=None)
            writer.writerow({k: format(v, '.12g') if isinstance(v, (float, np.floating))
                             else v for k, v in row.items()})


def save(name, obj):
    (OUT/(name+'.json')).write_text(json.dumps(obj, indent=2, allow_nan=False)+'\n')


def fir(name):
    n, f, beta = FILTERS[name]
    return firwin(n, f, window=('kaiser', beta), fs=FS)


def decimate(y, n, name='wide'):
    b = fir(name)
    center = (len(b)-1)//2
    assert len(y) >= START+n*16+center and center <= START
    z = upfirdn(b, y, down=16)
    offset = (START+center)//16
    return z[offset:offset+n]


def metrics(x, f=4e6, fs=FS):
    m = meter.analyze(x, fs, f, BW)
    return {k:m[k] for k in KEYS}


def radius(g, delay, gain=1.):
    m = maps(g, delay, 0.)
    base = np.zeros((4, 4))
    base[:3, :] = m[:, :4]
    return max(abs(np.linalg.eigvals(base+np.outer(np.r_[m[:, 4], 1.],
                                                  gain*np.array([0., 0., 1., -g.d])))))


def summary(t):
    return dict(status='escape' if t.escaped else 'observed', clocks=len(t.codes),
                x1=t.peak[0], x2=t.peak[1], x3=t.peak[2], over=t.over,
                resets=t.resets)


def delay_sweep():
    g = candidate()
    designs = {'direct':g, 'removed':replace(g, d=0.), 'coupled':g.physical(),
               'area':g.physical(False), 'half':g.physical(False, .5),
               'zero':candidate(delay=0.), 'naive':candidate(delay=0.)}
    rows = []
    for name, h in designs.items():
        edges = {'zero':[0.], 'naive':[.5], 'half':[.5]}.get(name, np.arange(10, 31)/40)
        for edge in edges:
            rho = radius(h, edge)
            for level in LEVELS:
                for length in ([32768, 262144] if edge in (0., .25, .5, .75)
                               and level in (-4, -1) else [32768]):
                    t = run(h, length+START, 10.**(level/20), delay=edge)
                    row = dict(design=name, edge=edge, level=level, n=length,
                               rho=rho, **summary(t))
                    if not t.escaped:
                        row.update(metrics(t.codes[START:]))
                    rows.append(row)
    dump('delay', rows)
    rows = []
    for name, h in designs.items():
        for gain in (.6, .8, 1., 1.2, 1.4):
            rows.append(dict(design=name, k=gain, rho=radius(h, 0. if name=='zero' else .5, gain)))
    dump('linear_gain', rows)


def recovery():
    # Start with a settled tone. Insert a burst near its positive crest.
    rows = []
    n = 40960
    for length in [4, 16, 64, 160]:
        for level in [1., 1.2]:
            amp = np.full(n, .5)
            amp[4832:4832+length] = level
            for rescue, hold in [(0., False), (.95, False), (16/15, False), (1.2, False),
                                 (.95, True), (16/15, True), (1.2, True)]:
                t = run(candidate(), n, amp, rescue=rescue, hold=hold)
                row = dict(burst_T=length, burst_peak=level, clamp=rescue, hold=int(hold), **summary(t))
                if not t.escaped:
                    row.update(metrics(t.codes[-32768:]))
                rows.append(row)
    dump('recovery', rows)


def extension():
    rows = []
    sigma = 400e-15*FS
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        e = rng.normal(size=START+131072)
        # One-pole smoothing with a specified lag-one correlation.
        from scipy.signal import lfilter
        smooth = lfilter([1.], [1., -.995], e)
        for n in (32768, 131072):
            def rms(x):
                x = x[:n+START]
                return sigma*(x-x.mean())/x.std()
            raw, slow = rms(e), rms(smooth)
            for name, edge, sample in [('quiet', None, None), ('aperture', None, raw),
                                       ('edge', raw, None), ('shared', raw, raw),
                                       ('slow_edge', slow, None), ('slow_shared', slow, slow)]:
                t = run(candidate(), n+START, DRIVE, edge=edge, sample=sample)
                held = edge if edge is not None else sample
                rms_fs = 0. if held is None else 1e15*np.sqrt(np.mean(held[START:]**2))/FS
                row = dict(model=name, seed=seed, n=n, retained_rms_fs=rms_fs, **summary(t))
                if not t.escaped:
                    row.update(metrics(t.codes[START:]))
                rows.append(row)
    dump('jitter', rows)


def second():
    r = json.loads((OUT/'ode_baseline.json').read_text())['fit']['ideal']
    return Plant(r['p'], r['q'], r['r'], r['d'], r['omega'])


def family():
    designs = {'ode_fit':second()}
    for offset in (-.25, 0., .25):
        for gain in (-.5, 0., .5):
            designs[f'E1_{gain:+.1f}dB_{offset:+.2f}MHz'] = candidate(
                4*10**(gain/20.), 20*np.sqrt(.6)+offset)
    rows = []
    for name, h in designs.items():
        row = dict(design=name, **asdict(h), notch_mhz=h.w*640/(2*np.pi),
                   J=h.physical().j, rho=radius(h, .5))
        for f in (1, 10, 20, 100, 320, 620):
            a, b = response(h, .5, f*1e6)
            row.update({f'ntf_{f}':db(a), f'stf_{f}':db(b)})
        for level in [-4, -1]:
            for variant, model in [('on', h), ('off', replace(h, d=0.))]:
                t = run(model, 32768+START, 10**(level/20.))
                key = f'{variant}_{abs(level)}'
                row[key+'_clocks'] = len(t.codes)
                row[key+'_sndr'] = None if t.escaped else metrics(t.codes[START:])['sndr_db']
        rows.append(row)
    dump('family', rows)


def amplitude():
    rows = []
    # Extend past -90 to bracket the model's own low-level zero.
    n = 16384
    grid = np.unique(np.r_[np.arange(-100, -85, 1), np.arange(-85, -9, 2),
                           np.arange(-10, -5, .5), np.arange(-5, .05, .1).round(2)])
    for level in grid:
        for rescue, hold in ([(0., False), (16/15, False), (16/15, True)]
                             if level >= -5 else [(0., False)]):
            t = run(candidate(), START+16*n+1024, 10.**(level/20.), 3.68e6, rescue=rescue, hold=hold)
            row = dict(input_db=level, clamp=rescue, hold=int(hold), n=n, **summary(t))
            if not t.escaped:
                z = decimate(t.codes, n)
                m = meter.analyze(z, RATE, 3.68e6, BW)
                row.update({k:m[k] for k in KEYS})
                # Counterfactual flat input noise. Set 0 dB at -83 by construction.
                if abs(m['dbfs']-level)<3:
                    row['floor_snr_db'] = -10*np.log10(10**(-m['snr_db']/10)+10**((-83-level)/10))
                else:
                    row.update(enob_corrected=None, snr_db=None, sndr_db=None, sfdr_db=None,
                               thd_db=None, enob=None, status='unresolved carrier')
            rows.append(row)
    dump('amplitude', rows)


def alias():
    grid = np.unique(np.r_[np.arange(1, 38), np.arange(16., 24., .125), 3.68, 22.2, 21.6, 20.8, 620.])
    rows = []
    for name, h in [('E1',candidate()), ('ODE',second()), ('coupled',candidate().physical())]:
        for mhz in grid:
            f = mhz*1e6
            ntf, stf = response(h, .5, f)
            row = dict(design=name, input_mhz=mhz,
                       folded_mhz=meter.alias_hz(f, RATE)/1e6, ntf_db=db(ntf),
                       raw_db=db(stf))
            for label in FILTERS:
                a = freqz(fir(label), worN=[f], fs=FS)[1][0]
                row[label+'_db'] = db(stf*a)
            # Additional nonlinear tone extraction. Estimate sine magnitude
            # before filtering, then propagate the line through each FIR.
            if name=='E1':
                n = 64000
                t = run(h, START+n+1024, .25, f, phase=.31)
                if not t.escaped:
                    u = t.codes[START:START+n]
                    row['tone_db'] = db(2*np.mean(u*np.exp(-2j*np.pi*f/FS*np.arange(n)))/.25)
                    if row['folded_mhz'] < 20:
                        y = decimate(t.codes, n//16)
                        row['out_wide_db'] = db(2*np.mean(y*np.exp(-2j*np.pi*f/RATE*np.arange(n//16)))/.25)
            rows.append(row)
    dump('alias', rows)


def spectra():
    rows, bands, masks = [], [], []
    for f, n in [(4e6, 32768), (16e6, 2097152)]:
        t = run(candidate(), START+16*n+1024, DRIVE, f)
        if t.escaped:
            raise ArithmeticError('primary trace escaped')
        # Keep the raw comparison bounded in memory. Separate length and rate.
        for kind in ['raw', *FILTERS]:
            if kind=='raw':
                y, fs = t.codes[START:START+min(16*n, 2**20)], FS
            else:
                y, fs = decimate(t.codes, n, kind), RATE
            m = meter.analyze(y, fs, f, BW, spectrum=True)
            rows.append(dict(tone_mhz=f/1e6, path=kind, fs=fs, input_db=-4.,
                             **{k:m[k] for k in KEYS+['n','bin_hz','enbw_bins','enbw_hz',
                                                       'signal','noise','distortion','noise_bins']}))
            for guard in (6, 8, 12):
                for harmonics in (3, 5, 9):
                    test = meter.analyze(y, fs, f, BW, guard=guard, harmonics=harmonics)
                    masks.append(dict(tone_mhz=f/1e6, path=kind, guard=guard, through=harmonics,
                                      **{k:test[k] for k in KEYS[:3]}))
            # Compact, original spectral summaries. Arithmetic mean power per
            # non-line bin in each bucket plus peak including lines.
            freq = m['freq_hz']
            stop = BW if kind!='raw' else FS/2
            for left, right in zip(*[np.linspace(0, stop, 801)[i:i+800] for i in [0, 1]]):
                a = freq.searchsorted(left)
                b = freq.searchsorted(right, side='right' if right==stop else 'left')
                p = m['power'][a:b]
                r = p[m['mask'][a:b]==3]
                bands.append(dict(tone_mhz=f/1e6, path=kind, center_mhz=(left+right)/2e6,
                                  peak_dbc=10*np.log10(max(max(p)/m['signal'],1e-30)),
                                  noise_dbc=None if not len(r) else 10*np.log10(r.mean()/m['signal']),
                                  mean_dbc=10*np.log10(max(p.mean()/m['signal'],1e-30))))
            del m, y
        del t
    # A separate headroom sensitivity. Peak 1 need not be achievable.
    levels = []
    for mhz in (4, 16):
        for level in (-6, -4, -3, -2, -1, 0):
            n = 32768
            t = run(candidate(), START+16*n+1024, 10.**(level/20.), mhz*1e6)
            line = dict(tone_mhz=mhz, assumed_full_scale_db=level, **summary(t))
            if not t.escaped:
                line.update(metrics(decimate(t.codes,n), mhz*1e6, RATE))
            levels.append(line)
    dump('headroom', levels)
    dump('records', rows)
    dump('bins', bands)
    dump('masks', masks)


if __name__ == '__main__':
    jobs = dict(delay=delay_sweep, family=family, amplitude=amplitude, alias=alias,
                recovery=recovery, spectra=spectra, jitter=extension)
    parser = argparse.ArgumentParser()
    parser.add_argument('tasks', nargs='+', choices=jobs)
    for task in parser.parse_args().tasks:
        print('Running', task, flush=True)
        jobs[task]()
