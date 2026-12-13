"""Post-review checks of the design recipe and sparse Fig. 17 readings."""
from itertools import combinations
from fractions import Fraction
import csv

import mpmath as mp
import numpy as np

import exact
from study import (BW, RATE, START, candidate, decimate, dump, meter, run, save)


def toolbox_check():
    """Third-order lowpass design with optimized zeros and peak 4.

    Independent high-precision root solve of the toolbox equations. See
    docs/derivation.md for upstream links and the change of variables.
    """
    with mp.workdps(60):
        theta = mp.pi/16 * mp.sqrt(mp.mpf(3)/5)
        zeros = [mp.expj(j*theta) for j in (-1, 0, 1)]

        def poles(x):
            # Roots of z + z^-1 = 2 - x^(2/3) exp(i*pi*j/3).
            ps = []
            for j in (1, 3, 5):
                y = 2 - mp.root(x*x, 3)*mp.expjpi(mp.mpf(j)/3)
                ps.append(min(mp.polyroots([1, -y, 1]), key=abs))
            return ps

        def residual(x):
            return mp.re(mp.fprod((1+z)/(1+p) for z, p in zip(zeros, poles(x)))) - 4

        x = mp.findroot(residual, (1, 9), solver='bisect', maxsteps=220)
        assert abs(residual(x)) < mp.mpf('1e-54')
        def polynomial(roots):
            a, b, c = roots
            return [float(mp.re(v)) for v in (1, -a-b-c, a*b+b*c+c*a, -a*b*c)]

        n, d = polynomial(zeros), polynomial(poles(x))
        err = float(np.max(np.abs(np.asarray([n, d])-np.asarray(exact.target()))))
        assert err < 1e-12
        return dict(toolbox_parameters=[3, 16, 1, 4], x=float(x), N=n, D=d,
                    max_coefficient_difference=err)


def anchors():
    with open('data/anchors.csv') as f:
        return [r for r in csv.DictReader(f) if r['series'] == 'snr']


def slope_limits(rows):
    """Range of slopes of a nondecreasing straight line intersecting every box."""
    bounds = []
    for a, b in combinations(rows, 2):
        dx, dy = [Fraction(b[k])-Fraction(a[k]) for k in ('x', 'y')]
        ex, ey = [Fraction(b[k])+Fraction(a[k]) for k in ('x_uncertainty', 'y_uncertainty')]
        if not dx > ex:
            raise ValueError('need disjoint x intervals in ascending order')
        bounds.append(((dy-ey)/(dx+ex), (dy+ey)/(dx-ex)))
    lo, hi = max(0, max(a for a, _ in bounds)), min(b for _, b in bounds)
    if hi < lo:
        raise ValueError('no straight line is compatible with all boxes')
    return float(lo), float(hi)


def reading_checks():
    pts = anchors()[:7]
    x, y = [np.array([float(r[k]) for r in pts]) for k in ('x', 'y')]
    rise = np.diff((x-y)[[0, -1]])[0]
    width = sum(float(r[k]) for r in (pts[0], pts[-1])
                for k in ('x_uncertainty', 'y_uncertainty'))
    return dict(slope_range=slope_limits(pts), endpoint_change_db=rise,
                reading_only_db=[rise-width, rise+width],
                exponential_bin_mean_log_db=-10*np.euler_gamma/np.log(10),
                exponential_bin_median_log_db=10*np.log10(np.log(2)))


def amplitude_probes(phases=16, n=16384):
    """Same wide FIR as amplitude.csv. Run exactly at the nine marker levels."""
    for r in anchors():
        level = float(r['x'])
        for offset in (0, -13000, 13000):
            f = 3680000 + offset
            stops, over, unresolved, snr = 0, 0, 0, []
            for phase in np.arange(phases)*2*np.pi/phases:
                t = run(candidate(), START+16*n+1024, 10**(level/20), f, phase=phase)
                over += int(t.over > 0)
                if t.escaped:
                    stops += 1
                    continue
                m = meter.analyze(decimate(t.codes, n), RATE, f, BW)
                if abs(m['dbfs']-level) >= 3:
                    unresolved += 1
                else:
                    snr.append(m['snr_db'])
            row = dict(anchor=r['id'], input_db=level, offset_hz=offset, n=n,
                       phases=phases, stops=stops, overloaded=over,
                       unresolved=unresolved, resolved=len(snr))
            if snr:
                row.update(median_db=np.median(snr), mean_db=np.mean(snr),
                           sd_db=np.std(snr, ddof=1) if len(snr)>1 else None,
                           min_db=min(snr), max_db=max(snr))
            yield row


if __name__ == '__main__':
    save('reading_checks', dict(design=toolbox_check(), figure17=reading_checks()))
    dump('amplitude_probes', amplitude_probes())
