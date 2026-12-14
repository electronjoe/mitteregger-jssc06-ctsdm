"""Conditional linear noise calculations for the synthetic direct-E1 controls."""
from functools import lru_cache

import numpy as np
from scipy import fft, linalg, signal

from .spectra import (D, E, HALF, PATHS, QUADS, ROOT_SEED, SIGMA, SMALL,
                      SOURCES, START, TONES, classify, db, fir, flow, simulate,
                      spectrum, store)
from .spectra_score import BOOT, checked


def impulse(steps=None):
    """From held disturbances to output at unit quantizer gain. Columns split DAC1."""
    m = flow(0)
    c = np.array([0, 0, 1., -D])
    a = np.zeros((4, 4))
    a[:3] = m[:, :4]
    a += np.outer(np.r_[m[:, 4], 1.], c)
    b = np.zeros((4, 2))
    if steps is None:
        b[:3, 0], b[:3, 1] = m[:, 7]-HALF, HALF
    else:
        # Midpoint quadrature of the two separate half-clock current integrals.
        for j in range(2*steps):
            b[:3, j//steps] += linalg.expm(E.A*(1-(j+.5)/(2*steps)))[:, 0]/(2*steps)
    h = []
    for _ in range(256):
        h.append(c@b)
        b = a@b
    if abs(b).max() > 1e-20:
        raise ArithmeticError('impulse tail did not decay')
    return np.array(h)


N = SMALL*16


@lru_cache(None)
def fold_grid():
    k = np.arange(N//2+1) % SMALL
    return np.minimum(k, SMALL-k)


@lru_cache(None)
def response2(path):
    return abs(fft.rfft(fir(path), N))**2


def allocation(p, path, f):
    """One-sided power sum. DC and Nyquist receive no extra folded partners."""
    if path == 'raw':
        y = p[:SMALL//2+1]
    else:
        y = np.bincount(fold_grid(), weights=p*response2(path))
    m = classify(y, f, raw=path == 'raw')[0]
    return 10**(m['noise']/10)/2


def power_grid(h, corr=None):
    first, second = fft.rfft(h.T, N)
    if corr is None:
        p = abs(first+second)**2
    else:
        r11, r22, r12 = corr
        p = r11*abs(first)**2+r22*abs(second)**2+2*r12*(first*second.conj()).real
    p *= 2/N
    p[[0, -1]] /= 2
    return p


def correlations(f):
    # Quiet trajectory as an exogenous multiplier of the reference error only.
    result = []
    for i in QUADS:
        words, state = simulate(f, -4., i, SMALL)
        if state[11]:
            raise ValueError('missing quiet trajectory')
        u = words[START-1:START+N]/15.
        a, b = u[:-1], u[1:]
        result.append([a@a/N, b@b/N, a@b/N])
    return np.mean(result, axis=0)


def output_noise(r, path):
    return 10**((float(r[path+'_carrier'])-float(r[path+'_snr']))/10)/2


def budget():
    """Phase means of linear powers for additivity tests, separate from median scores."""
    quiet = checked('screen')
    singles = checked('sensitivity')
    grid = power_grid(impulse())
    records = []
    for f in TONES:
        base = [r for r in quiet if int(r['hz']) == f and float(r['dac_db']) == -4
                and int(r['phase']) in QUADS]
        ref = power_grid(impulse(), correlations(f))
        for path in PATHS:
            floor = np.mean([output_noise(r, path) for r in base])
            rows = [r for r in singles if int(r['hz']) == f]
            if any(r['status'] != 'complete' or r[path+'_gain_ok'] != '1' for r in base+rows):
                raise ValueError('incomplete noise fixture')
            estimates = {}
            for source in (*SOURCES, 'joint'):
                p = [output_noise(r, path) for r in rows if r['mode'] == source]
                estimates[source] = np.reshape(p, (16, 4)).mean(axis=1)-floor
            estimates['interaction'] = estimates['joint']-sum(estimates[k] for k in SOURCES)
            gains = {'reference':allocation(ref, path, f), 'additive':allocation(grid, path, f)}
            theory = {name:sigma**2*gains['reference' if name == 'reference' else 'additive']
                      for name, sigma in zip(SOURCES, SIGMA)}
            theory['joint'], theory['interaction'] = sum(theory.values()), 0.
            for name, x in estimates.items():
                low, high = np.percentile(np.mean(x[BOOT], axis=1), [2.5, 97.5])
                records.append(dict(hz=f, path=path, source=name, baseline=floor,
                                    predicted_delta=theory[name], measured_delta=x.mean(),
                                    lo95=low, hi95=high,
                                    total_db=db(2*(floor+x.mean())) if name != 'interaction' else None))
    store('budget', records)
    return records


def fixture():
    """Independent time-filtered unit white-noise and midpoint-power comparisons."""
    h = impulse()
    g = power_grid(h)
    f = TONES[0]
    refs = np.array([allocation(g, path, f) for path in PATHS])
    refine = []
    for steps in (4, 8, 16):
        grid = power_grid(impulse(steps))
        refine.append(max(abs(db(allocation(grid, path, f)/target))
                          for path, target in zip(PATHS, refs)))
    if not (refine[2] < refine[1] < refine[0] < .2):
        raise ArithmeticError('independent current quadrature did not converge')
    rng = np.random.default_rng([ROOT_SEED, 0, 7])
    estimates = []
    for _ in range(8):
        u = rng.standard_normal(N+START+1024)
        y = signal.lfilter(h.sum(axis=1), [1.], u)
        samples = [y[START:START+N]]
        for path in PATHS[1:]:
            b = fir(path)
            start = START+(len(b)-1)//2
            samples.append(signal.upfirdn(b, y, down=16)[start//16:start//16+SMALL])
        powers = []
        for path, samples1 in zip(PATHS, samples):
            raw = path == 'raw'
            p, _ = spectrum(15*samples1 if raw else samples1, raw)
            powers.append(10**(classify(p, f, raw=raw)[0]['noise']/10)/2)
        estimates.append(powers)
    delta = 10*np.log10(np.mean(estimates, axis=0)/refs)
    if np.max(abs(delta)) > .2:
        raise ArithmeticError('known power missed by over 0.2 dB')
    print('linear powers, errors dB by path', delta, 'midpoint maxima dB', refine)
