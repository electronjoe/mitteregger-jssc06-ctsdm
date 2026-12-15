"""Recreated spectra of direct E1. Run as python -m phase4.spectra from the root."""
import argparse
import csv
import ctypes as ct
from functools import lru_cache
from itertools import product
import math
import os
from pathlib import Path
import resource
import sys
import subprocess
import time

import numpy as np
from scipy import fft, fftpack, linalg, special

import meter
from engine import FS, BW, RATE, Plant, maps, response
from formal.ctsdm_bound import E1
from study import START, fir

P, Q, R, W2, D = map(float, E1)
E = Plant(P, Q, R, D, math.sqrt(W2))
PATHS = ('raw', 'wide', 'early')
TONES = (4_000_000, 16_000_000)
SWEEP = 3_680_000
SMALL, LONG = 32768, 2097152  # output points
SCALES = range(-6, 1)
QUADS = (0, 8, 16, 24)  # i times 2 pi / 32
ROOT_SEED = 6402006
OUT = Path('results/phase4')
CHUNK = 1 << 17
# 300 K, 1 kohm differential input resistor, nominal 1.2 V reference.
# Assume that 0.8 V differential peak maps to -4 dB of DAC1 current.
VOLTS = .8/10**(-4/20)
KB4T = 4*1.380649e-23*300
SOURCES = ('resistor', 'amplifier', 'dac', 'reference', 'source')
# Per-root-Hz referred to normalized x1' except for fractional reference gain.
DENSITY = np.array([math.sqrt(KB4T*1000)/VOLTS, 5e-9/VOLTS, 5e-12*1000/VOLTS,
                    10e-9/1.2, math.sqrt(KB4T*50)/VOLTS])
SIGMA = DENSITY * math.sqrt(FS/2)
AUX = np.zeros((4, 4))
AUX[:3, :3], AUX[0, 3] = E.A, 1
HALF = linalg.expm(.5*AUX)[:3, 3]  # b = (1,0,0) integrated for T/2


@lru_cache(None)
def kernel():
    so = Path('.build/spectra.so')
    so.parent.mkdir(exist_ok=True)
    tmp = so.with_suffix(f'.{os.getpid()}.so')
    subprocess.run([os.getenv('CC', 'cc'), '-O3', '-std=c11', '-shared', '-fPIC',
                    '-ffp-contract=off', 'phase4/spectra.c', '-o', tmp, '-lm'], check=True)
    tmp.replace(so)
    fn = ct.CDLL(str(so)).advance
    fn.argtypes = [ct.c_long]*2+[ct.c_void_p]*5
    fn.restype = ct.c_long
    return fn


@lru_cache(None)
def flow(f):
    return np.ascontiguousarray(maps(E, .5, 2*np.pi*f/FS))


def simulate(f, db, i, n, previous=0., mode='quiet', seed=0, family=1, chunk=CHUNK, draws=None,
             trace=None, capture=(0, 0)):
    """Return signed odd numerators. No array of raw-clock forcing is required."""
    amp = 0. if db is None else 10.**(db/20.)
    sigma = SIGMA if mode == 'joint' else SIGMA*np.array([mode == k for k in SOURCES])
    if mode not in ('quiet', 'joint', *SOURCES):
        raise ValueError(mode)
    rng = None if mode == 'quiet' else np.random.default_rng([ROOT_SEED, family, seed, i])
    spec = np.array([D, 2*np.pi*f/FS, 2*np.pi*i/32, amp, *HALF, *sigma])
    state = np.array([0., 0., 0., previous, 0., -1., 1., -1., 0., 0., 0., 0.])
    count = START+16*n+1024
    if chunk <= 0 or n <= 0:
        raise ValueError('invalid chunk or output length')
    if draws is not None and (draws.shape != (count, 5) or draws.dtype != float or
                              not draws.flags.c_contiguous or mode == 'quiet'):
        raise ValueError('expected a contiguous normalized noise table')
    words = np.empty(count, dtype=np.int8)
    fn, m = kernel(), flow(f)
    start = 0
    while start < count:
        size = min(count-start, chunk)
        capturing = trace is not None and capture[0] <= start < capture[1]
        if capturing:
            size, pre = 1, state.copy()
        elif trace is not None and start < capture[0]:
            size = min(size, capture[0]-start)
        if draws is not None:
            noise = draws[start:start+size]
        else:
            noise = None if rng is None else rng.standard_normal((size, 5))
        end = start+fn(start, size, m.ctypes.data, spec.ctypes.data,
                       None if noise is None else noise.ctypes.data,
                       words.ctypes.data+start, state.ctypes.data)
        if capturing:
            injection = np.zeros(5) if noise is None else noise[0]*sigma
            trace.append((start, pre, state.copy(), injection, spec))
        if state[11]:
            break
        start = end
    return words[:end], state


def period(raw):
    """Shortest lag 1..4096 giving at least 4096 equal terminal pairs."""
    tail = raw[-8192:].tobytes()
    j = tail.rfind(tail[4096:], 0, len(tail)-1)
    if j == -1:
        return None, None
    lag = 4096-j
    for end in range(len(raw)-lag, 0, -CHUNK):
        start = max(end-CHUNK, 0)
        different = np.flatnonzero(raw[start:end] != raw[start+lag:end+lag])
        if len(different):
            return lag, start+different[-1]+1
    return lag, 0


# Overlap-save convolution. A 2048-sample overlap supplies the full FIR.
BLOCK = 16384
KEEP = BLOCK-2048


@lru_cache(None)
def filters():
    return [fft.rfft(fir(k), BLOCK) for k in PATHS[1:]]


def decimate(words, n):
    """Same centers as study.decimate, two filters sharing an input FFT."""
    outputs = [np.empty(n), np.empty(n)]
    for j in range(0, n*16, KEEP):
        start = START+j-1024
        keep = min(KEEP, 16*n-j)
        x = fft.rfft(words[start:start+BLOCK]/15., BLOCK)
        for h, offset, out in zip(filters(), (2048, 1536), outputs):
            z = fft.irfft(x*h)
            out[j//16:(j+keep)//16] = z[offset:offset+keep:16]
    return outputs


@lru_cache(3)
def window(n):
    w = np.empty(n//2)
    for start in range(0, n//2, CHUNK):
        t = 2*np.arange(start, min(start+CHUNK, n//2), dtype=float)/(n-1)-1
        w[start:start+CHUNK] = special.i0(17*np.sqrt(1-t*t))/special.i0(17.)
    return w, 2*(w@w)


def spectrum(y, raw=False):
    """Unscaled integer words may be passed for raw records. Return in-band bins."""
    n = len(y)
    w, ww = window(n)
    x = np.subtract(y, y.mean(), dtype=float)
    x[:n//2] *= w
    x[n//2:] *= w[::-1]
    if raw:
        x /= 15.
    tpower = (x@x)/ww
    z = fftpack.rfft(x, overwrite_x=True)
    del x
    # Parseval over the complete raw FFT, including out-of-band bins.
    fpower = (2*(z@z)-z[0]**2-z[-1]**2)/(n*ww)
    limit = n//32 if raw else n//2
    p = np.empty(limit+1)
    p[0] = z[0]**2/(n*ww)
    last = limit+1 if raw else limit
    p[1:last] = np.abs(z[1:2*last-1].view(complex))**2*(2/(n*ww))
    if not raw:
        p[-1] = z[-1]**2/(n*ww)
    error = abs(fpower-tpower)/tpower if tpower else abs(fpower)
    if error > 2e-11 or not np.all(np.isfinite(p)):
        raise ArithmeticError('Parseval check or finite spectrum failed')
    return p, error


@lru_cache(12)
def basis(n, f, fs):
    # Exact integer-Hz periods allow compression of the LS normal equations.
    count = min(n, int(fs)//math.gcd(int(fs), int(f)))
    t = (2*np.pi*f/fs)*np.arange(count)
    v = np.array([np.sin(t), np.cos(t)])
    q, r = divmod(n, count)
    mean = (q*v.sum(axis=1)+v[:, :r].sum(axis=1))/n
    v -= mean[:, None]
    normal = q*(v@v.T)+v[:, :r]@v[:, :r].T
    return np.linalg.solve(normal, v)


def fit(y, f, fs):
    """Unweighted DC, sine and cosine fit independent of the windowed FFT."""
    mat = basis(len(y), f, fs)
    k = mat.shape[1]
    q, r = divmod(len(y), k)
    if q == 1 and r == 0:
        sums = y
    else:
        sums = y[:q*k].reshape((q, k)).sum(axis=0, dtype=float)
        sums[:r] += y[q*k:]
    a, b = mat@sums
    return complex(a, b)/(15 if fs == FS else 1)


def db(x):
    return 10*math.log10(x) if x > 0 else None


def classify(p, f, guard=6, order=5, raw=False):
    """Allocation identical to meter.py. Use separate noise slices even at deep nulls."""
    df = BW/(len(p)-1)
    fs = FS if raw else RATE
    lines = {}
    bands = []
    for h in range(1, order+1):
        a = meter.alias_hz(h*f, fs)
        if a > BW or a == 0 or a in lines:
            continue
        k = int(a/df+.5)
        left, right = k-guard, min(k+guard+1, len(p))
        lines[a] = p[left:right].sum()
        bands.append((left, right))
    s = lines[f]
    d = sum(list(lines.values())[1:])
    noise = 0.
    start = guard+1
    for left, right in sorted(bands):
        if left < start:
            raise ValueError('Overlapping distinct line masks')
        noise += p[start:left].sum()
        start = right
    noise += p[start:].sum()
    return dict(carrier=db(2*s), snr=db(s/noise) if noise else None,
                thd=db(d/s) if s else None, sndr=db(s/(noise+d)) if noise+d else None,
                noise=db(2*noise)), lines


def benchmark():
    kernel()
    for f, n, mode in [(4_000_000, SMALL, 'quiet'), (SWEEP, SMALL, 'joint'),
                       (16_000_000, LONG, 'quiet')]:
        t0 = time.perf_counter()
        y, state = simulate(f, -4., 0, n, mode=mode, family=0)
        t1 = time.perf_counter()
        assert state[11] == 0
        y0 = y[START:START+16*n]
        cyc = period(y0)
        zs = decimate(y, n)
        t2 = time.perf_counter()
        print('Counts', len(y), 'model', mode, 'lag', cyc, flush=True)
        for a, fs in zip([y0, *zs], [FS, RATE, RATE]):
            c = fit(a, f, fs)
            p, error = spectrum(a, fs == FS)
            print(fs, len(a), c, classify(p, f, raw=fs == FS)[0], error, flush=True)
        t3 = time.perf_counter()
        print('wall seconds (simulate, FIR, analyze)', t1-t0, t2-t1, t3-t2,
              'peak KiB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//(1024 if sys.platform=="darwin" else 1), flush=True)


@lru_cache(None)
def direction(f, i):
    # Matched phase at the first retained sample. Both FIRs are centered.
    return np.exp(-1j*(np.angle(response(E, .5, f)[1])+2*np.pi*(i/32+f*START/FS)))


def store(name, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row))
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT/f'spectra_{name}.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k: format(v, '.11g') if isinstance(v, (float, np.floating))
                             else v for k, v in row.items()})


def elapsed(start, done, total):
    print(f'{done}/{total} in {time.perf_counter()-start:.2f} s, '
          f'peak RSS {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//(1024 if sys.platform=="darwin" else 1)} KiB',
          flush=True)


def null_trial(seed):
    """Common random numbers make all zero-input levels identical within each phase."""
    row = dict(seed=seed)
    for i in QUADS:
        words, state = simulate(SWEEP, None, i, SMALL, mode='joint', seed=seed, family=2)
        row[f'clocks_{i}'] = len(words)
        row[f'status_{i}'] = ('complete', 'guard', 'nonfinite')[int(state[11])]
        if state[11]:
            continue
        for path, a in zip(PATHS, [words[START:START+16*SMALL], *decimate(words, SMALL)]):
            c = fit(a, SWEEP, FS if path == 'raw' else RATE)
            row[f'{path}_{i}'] = (c*direction(SWEEP, i)).real
    if all(row[f'status_{i}'] == 'complete' for i in QUADS):
        row['maximum'] = max(min(row[f'{path}_{i}'] for i in QUADS) for path in PATHS)
    return row


def null():
    start = time.perf_counter()
    rows = []
    for seed in range(999):
        rows.append(null_trial(seed))
        if seed%100 == 0:
            elapsed(start, seed+1, 999)
    elapsed(start, 999, 999)
    store('null', rows)


@lru_cache(None)
def anchors():
    with Path('data/anchors.csv').open() as stream:
        return [(r['id'], round(10*float(r['x'])), round(10*float(r['x_uncertainty'])),
                 float(r['y']), float(r['y_uncertainty'])) for r in csv.DictReader(stream)
                if r['series'] == 'snr']


def levels(synthetic=False):
    """All grid arithmetic in integer 0.1 dB steps. Shared cases are run once."""
    levels = set(range(-930, -809, 5) if synthetic else range(-1020, -699, 5))
    levels.update(range(-100, 1))
    for scale, origin, (_, x, dx, _, _) in product((-4,) if synthetic else SCALES,
                                                   (0, -32), anchors()):
        for k in range(-dx, dx+1):
            levels.add(10*scale+x-origin+k)
    return sorted(levels)


def trials(job):
    if job == 'screen':
        for f, scale, offset, i in product(TONES, SCALES, (0, -13000, 13000), range(32)):
            yield f+offset, scale, i, SMALL, 0, 'quiet', 0
    elif job == 'confirm':
        for f, scale, i in product(TONES, SCALES, QUADS):
            yield f, scale, i, SMALL if f == TONES[0] else LONG, 0, 'quiet', 0
    elif job == 'levels':
        for k, i in product(levels(), QUADS):
            yield SWEEP, k/10, i, SMALL, 0, 'quiet', 0
    elif job == 'preload':
        for f, i in product([SWEEP, *TONES], QUADS):
            yield f, -4, i, SMALL, 1, 'quiet', 0
        for prev in (0, 1):
            yield SWEEP, None, 0, SMALL, prev, 'quiet', 0
    elif job == 'noisy_screen':
        for f, offset, i in product(TONES, (0, -13000, 13000), range(32)):
            yield f+offset, -4, i, SMALL, 0, 'joint', 0
    elif job == 'noisy':
        for f, seed, i in product(TONES, range(16), QUADS):
            yield f, -4, i, SMALL if f == TONES[0] else LONG, 0, 'joint', seed
    elif job == 'sensitivity':
        # Short, paired single-source controls, including the short joint 16 MHz.
        for f, mode, seed, i in product(TONES, (*SOURCES, 'joint'), range(16), QUADS):
            yield f, -4, i, SMALL, 0, mode, seed
    elif job == 'noisy_levels':
        for seed, i, k in product(range(16), QUADS, levels(True)):
            yield SWEEP, k/10, i, SMALL, 0, 'joint', seed
    else:
        raise ValueError(job)


def diagnostics(record, path, p, m, lines, masks, details):
    """Keep all individual line masks and relative bins at selected offsets."""
    f = record['hz']
    df = BW/(len(p)-1)
    raw = path == 'raw'
    fs = FS if raw else RATE
    key = dict(case=record['case'], path=path)
    for guard, order in product((6, 8, 12), (3, 5, 9)):
        measure = classify(p, f, guard, order, raw)[0]
        if guard == 6 and abs(measure['sndr']-m['sndr']) > 1e-8:
            raise ArithmeticError('relabeling harmonics changed SNDR')
        masks.append(dict(**key, guard=guard, order=order, snr=measure['snr'],
                          sndr=measure['sndr'], thd=measure['thd']))
    if record['mode'] != 'quiet' and record['seed'] != 0:
        return
    # Selected unmodified FFT bins relative to the integrated carrier.
    s = lines[f]
    seen = {0: 0}
    for h in range(1, 6):
        a = meter.alias_hz(h*f, fs)
        row = dict(**key, label=f'H{h}', hz=a)
        if a > BW:
            row.update(note='outside')
        elif a in seen:
            row.update(note=f'folds onto H{seen[a]}')
        else:
            seen[a] = h
            k = int(a/df+.5)
            row.update(bin_hz=k*df, bin_dbc=db(p[k]/s), band_dbc=db(lines[a]/s),
                       note='Nyquist' if a == fs/2 else 'distinct')
        details.append(row)
    if f == TONES[1]:
        for offset in (-1000000, -200000, -100000, -10000, -1000,
                       1000, 10000, 100000, 200000, 1000000, -12000000):
            k = int((f+offset)/df+.5)
            band = p[k-6:k+7]
            details.append(dict(**key, label=f'{offset:+d} Hz', hz=f+offset, bin_hz=k*df,
                                bin_dbc=db(p[k]/s), band_dbc=db(band.sum()/s),
                                note='probe' if offset == -12000000 else 'sideband'))


def record_case(job, ix, case, masks, details, draws=None):
    f, level, i, n, prev, mode, seed = case
    family = 4 if job == 'noisy_screen' else 1
    words, s = simulate(f, level, i, n, prev/15, mode, seed, family=family, draws=draws)
    row = dict(case=f'{job}-{ix:05d}', hz=f, dac_db=level, phase=i, n=n, prior15=prev,
               mode=mode, seed=None if mode == 'quiet' else seed, clocks=len(words),
               status=('complete', 'guard', 'nonfinite')[int(s[11])],
               excursions=int(s[4]), first=int(s[5]) if s[4] else None, peak=max(s[8:11]),
               nearest_cut=s[6], nearest_at=int(s[7]) if s[7] >= 0 else None)
    if s[11]:
        return row
    raw = words[START:START+16*n]
    row['period'], row['prefix'] = period(raw)
    parseval, fit_delta = 0., 0.
    for path, y in zip(PATHS, [raw, *decimate(words, n)]):
        fs = FS if path == 'raw' else RATE
        c = fit(y, f, fs)*direction(f, i)
        p, error = spectrum(y, path == 'raw')
        parseval = max(parseval, error)
        m, lines = classify(p, f, raw=path == 'raw')
        fitted = db(abs(c)**2)
        valid = (level is not None and fitted is not None and m['carrier'] is not None and
                 m['snr'] is not None and abs(m['carrier']-level) <= 3 and abs(fitted-level) <= 3)
        if valid:
            fit_delta = max(fit_delta, abs(fitted-m['carrier']))
        row.update({f'{path}_{k}': m[k] for k in ('carrier', 'snr', 'sndr', 'thd')})
        row[path+'_projection'] = c.real
        row[path+'_gain_ok'] = int(valid)
        if job in ('confirm', 'noisy'):
            diagnostics(row, path, p, m, lines, masks, details)
    row['parseval'] = parseval
    row['fit_max_db'] = fit_delta if any(row[k+'_gain_ok'] for k in PATHS) else None
    return row


def run(job):
    cases, rows, masks, details = list(trials(job)), [], [], []
    start = time.perf_counter()
    print(job, len(cases), 'records', flush=True)
    draws, key = None, None
    for ix, case in enumerate(cases):
        if job == 'noisy_levels' and key != (case[6], case[2]):
            key = case[6], case[2]
            rng = np.random.default_rng([ROOT_SEED, 1, *key])
            draws = rng.standard_normal((START+16*SMALL+1024, 5))
        rows.append(record_case(job, ix, case, masks, details, draws))
        if ix%250 == 0 or (job in ('confirm', 'noisy') and ix%8 == 0):
            elapsed(start, ix+1, len(cases))
    store(job, rows)
    if masks:
        store(job+'_masks', masks)
        store(job+'_lines', details)
    elapsed(start, len(cases), len(cases))


def main():
    tasks = ('confirm', 'preload', 'screen', 'levels', 'sensitivity', 'noisy_screen', 'noisy', 'null',
             'noisy_levels', 'score')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job', choices=(*tasks, 'benchmark', 'check', 'verify', 'spot', 'trace', 'reproduce'))
    parser.add_argument('--case', default='confirm-00052')
    parser.add_argument('--start', type=int, default=0)
    parser.add_argument('--end', type=int, default=64)
    args = parser.parse_args()
    from . import spectra_checks as tests
    for job in (('check', *tasks, 'verify') if args.job == 'reproduce' else (args.job,)):
        if job == 'benchmark':
            benchmark()
        elif job == 'trace':
            tests.trace_to_stdout(args.case, args.start, args.end)
        elif job == 'null':
            null()
        elif job == 'score':
            from .spectra_score import score
            from .spectra_noise import budget
            score()
            budget()
            tests.examples()
        elif job == 'spot':
            tests.spot()
        elif job == 'verify':
            tests.verify()
        elif job == 'check':
            tests.check()
        else:
            run(job)


if __name__ == '__main__':
    main()
