"""Independent checks of the E1 timing and signed-charge fixtures."""
import csv
import json
from itertools import product

import numpy as np
from numpy.polynomial.legendre import leggauss

from formal.ctsdm_bound import E1
from phase4 import folding, timing

P, Q, R, W2, D = map(float, E1)
W = np.sqrt(W2)
Q_PAIR = Q + D*W2
MAIN = R + D*W/np.tan(W/2)
COPY = D*W/np.sin(W/2)


def require(condition, detail):
    if not condition:
        raise ArithmeticError(detail)


def superpose(shifts, omega, phi, forced, order):
    """Whole-history step responses, no interval recurrence or matrix exponential."""
    n = np.arange(len(shifts))
    main, copy, aperture = shifts.T
    # First N+1 rows test the virtual state including the last peak check.
    # Remaining rows are physical observations at the displaced apertures.
    t = np.r_[n, len(n), n+aperture]
    a = np.maximum(0., t[:, None] - (n+.5+main))
    b = np.maximum(0., t[:, None] - (n+1+np.r_[copy[1:], 0.]))
    b[:len(n)+1] = np.tril(b[:len(n)+1], -2)  # copy due now is excluded
    sa, sb = np.sin(W*a)/W, np.sin(W*b)/W
    ca, cb = 1-np.cos(W*a), 1-np.cos(W*b)
    step = np.stack((-a, (MAIN-P/W2)*ca + Q_PAIR*(a-sa) - COPY*cb,
                     -P/W2*(a-sa) - Q_PAIR/W2*ca - MAIN*sa + COPY*sb), axis=2)

    # Integrate the input against the scalar oscillator kernels from reset.
    nodes, weights = leggauss(order)
    s = t[:, None]*(1+nodes)/2
    ds = t[:, None]*weights/2
    drive = 10.**(-.2)
    x = drive*(np.cos(phi)-np.cos(omega*t+phi))/omega
    g = (P*drive*(np.cos(phi)-np.cos(omega*s+phi))/omega
         + Q_PAIR*drive*np.sin(omega*s+phi))
    angle = W*(t[:, None]-s)
    state = np.column_stack((x, (ds*g*np.cos(angle)).sum(1)-Q_PAIR*x,
                             (ds*g*np.sin(angle)).sum(1)/W))
    words = np.empty(len(n))
    levels = 2*np.arange(-7, 8)/15
    for k in n:
        j = np.searchsorted(levels, state[len(n)+1+k, 2], side='right')
        words[k] = (2*j-15)/15 if forced is None else forced[k]
        state += step[:, k]*(words[k]-(words[k-1] if k else 0.))
    virtual = state[:len(n)+1]
    trace = np.column_stack((virtual[:-1], state[len(n)+1:, 2]))
    return words, trace, np.max(abs(virtual), axis=0)


def check_edges():
    rng = np.random.default_rng(641409)
    error = refine = control = 0.
    for i, freq in enumerate((4., 4.013, 16., 16.013)):
        omega, phi = 2*np.pi*freq/640, .17+i*.51
        shifts = rng.uniform(-.01, .01, (96, 3))
        shifts[1:28] = list(product((-.01, 0., .01), repeat=3))
        shifts[0, 1:] = 0.
        for forced in (None, (-1.)**np.arange(96)):
            words, trace, peak = superpose(shifts, omega, phi, forced, 48)
            lo, coarse, _ = superpose(shifts, omega, phi, forced, 32)
            np.testing.assert_array_equal(lo, words)
            refine = max(refine, np.max(abs(coarse-trace)))
            codes, actual, high = timing.evaluate(shifts, omega, phi, forced, True)
            np.testing.assert_array_equal(codes, words)
            require(np.isfinite(actual).all() and np.isfinite(high).all(), 'invalid trace')
            error = max(error, np.max(abs(actual-trace)), np.max(abs(high-peak)))
            if forced is not None:
                # Wrong observation treats the virtual x3 as the physical
                # sample even with an early copy and an on-time aperture.
                pick = (shifts[:, 1] == -.01) & (shifts[:, 2] == 0.)
                control = max(control, np.max(abs(actual[pick, 2]-trace[pick, 3])))
    target = 2*COPY*np.sin(.01*W)/W
    require(error < 1e-8 and refine < 1e-8, 'edge or quadrature disagreement')
    require(target > .03 and abs(control-target) < 1e-8, 'early copy undetected')
    print('768 decisions, state/sample/peak max error, refinement, wrong sample:',
          error, refine, control)


def check_archive():
    with (folding.OUT/'timing.csv').open(newline='') as inp:
        rows = list(csv.DictReader(inp))
    scores = {(int(r['seed']), int(r['frequency_hz']), int(r['phase_quarters']),
               r['path']): float(r['sndr_db']) for r in rows}
    keys = set(product(range(6402200, 6402204), (4000000, 4013000, 16000000, 16013000),
                       range(4), timing.KEYS))
    require(len(rows) == len(keys) == 576 and scores.keys() == keys, 'timing grid')
    for r in rows:
        k = int(r['seed']), int(r['frequency_hz']), int(r['phase_quarters'])
        loss = scores[k+('quiet',)]-scores[k+(r['path'],)]
        require(r['stop'] == '0' and int(r['clocks']) == 36864
                and float(r['virtual_peak']) <= 32
                and abs(loss-float(r['loss_db'])) < 1.51e-8, 'matched loss')

    # The lagged copy sees a one-clock shift of the normalization window.
    lagged = []
    for seed in range(6402200, 6402204):
        source = np.random.default_rng(seed).standard_normal(36864)
        source -= source[4096:].mean()
        source *= 400/source[4096:].std()
        lagged.append(np.sqrt(np.mean(source[4095:-1]**2)))
    print('Lagged copy RMS range, fs:', min(lagged), max(lagged))

    # Re-score the two sign extremes with a two-sided FFT, bitwise code
    # comparisons and independently reconstructed stimulus streams.
    for seed, quarter, path, suffix in ((6402203, 0, 'independent', (0, 32728)),
                                       (6402202, 2, 'aperture', (32414, 4027))):
        draws = np.random.default_rng(seed).standard_normal((3, 36864))
        draws -= draws[:, 4096:].mean(1)[:, None]
        draws *= (400e-15*640e6)/draws[:, 4096:].std(1)[:, None]
        if path == 'aperture':
            draws[2] = draws[0]
            draws[:2] = 0.
        draws[1:, 0] = 0.
        for mode, start in zip(('quiet', path), suffix, strict=True):
            offsets = np.zeros_like(draws) if mode == 'quiet' else draws
            y = timing.evaluate(offsets.T, 2*np.pi*16e6/640e6, quarter*np.pi/2)[0][4096:]
            require(len(y) == 32768, 'stopped witness')
            mismatch = np.flatnonzero(y[40:] != y[:-40])
            require((mismatch[-1]+1 if mismatch.size else 0) == start, 'period suffix')
            power = abs(np.fft.fft((y-y.mean())*np.kaiser(len(y), 17)))**2
            bins = np.abs(np.fft.fftfreq(len(y))*len(y))
            carrier = abs(bins-round(len(y)/40)) <= 6
            rest = (bins > 6) & (bins <= 1024) & ~carrier
            db = 10*np.log10(power[carrier].sum()/power[rest].sum())
            require(abs(db-scores[seed, 16000000, quarter, mode]) < 1e-6, 'SNDR')
            print('16 MHz, seed, phase quarter, mode, suffix start, dB:',
                  seed, quarter, mode, start, db)


def quadrature(tones, order, switched=True):
    nodes, weights = leggauss(order)
    n = np.arange(160)[:, None]
    charge = np.zeros(160)
    for half, sign in ((0, 1), (1, -1 if switched else 1)):
        t = n + half/2 + (nodes+1)/4
        for f, amplitude, phase in tones:
            charge += sign*amplitude*np.sin((np.pi*f/320)*t+phase) @ (weights/4)
    return charge


def check_folding():
    data = json.loads((folding.OUT/'folding.json').read_text())
    tones = folding.fixture()
    signals = []
    error = worst = 0.
    for label, group in [('base', tones[:5]), ('image', tones[5:]), ('joint', tones)]:
        ref = quadrature(group, 16)
        signals.append(ref)
        error = max(error, max(abs(ref-folding.predicted(group))),
                    max(abs(ref-quadrature(group, 8))))
        p = np.mean(ref**2)
        require(abs(p-data[label]['predicted']) < 1e-13, 'fixture power')
        for steps, run in zip((64, 128, 256), data[label]['runs'], strict=True):
            delta = 10*np.log10(run['observed']/p)
            require(run['max_step_T'] == 1/steps and abs(delta) < .2 and
                    abs(delta-run['difference_dB']) < 1e-9, 'archived power ratio')
            worst = max(worst, abs(delta))
    require(worst<.000538, 'published folding accuracy')
    cross = 2*np.mean(signals[0]*signals[1])
    wrong = 10*np.log10(np.mean(quadrature(tones[5:], 16, False)**2)
                        /np.mean(signals[1]**2))
    require(error < 1e-12 and abs(cross-data['cross_power']) < 1e-13, 'folded phase')
    require(wrong < -20 and abs(wrong-data['image_omitted_switch_db']) < 1e-9,
            'unswitched control')
    # Force equal folded amplitudes and test the sign of the coherent image.
    k = 2*np.pi*16/640
    ratio = (2*np.pi-k)/k*np.tan(k/4)**2
    base = [(16., 1., .37)]
    ref = quadrature(base, 16)
    for extra, factor in ((0., 0), (np.pi, 2)):
        joint = base+[(624., ratio, -.37+extra)]
        for wave in (quadrature(joint, 16), folding.predicted(joint)):
            require(max(abs(wave-factor*ref)) < 1e-12, 'image cancellation')
    print('Folding sample/refinement error, archived worst dB, unswitched dB, cross:',
          error, worst, wrong, cross)


if __name__ == '__main__':
    from .records import need
    need('edges')
    check_edges()
    check_archive()
    check_folding()
