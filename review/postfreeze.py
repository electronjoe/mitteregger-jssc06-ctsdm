"""Post-freeze checks. Run PYTHONPATH=. OPENBLAS_NUM_THREADS=1 python review/postfreeze.py."""
from math import pi, sin

import numpy as np
from scipy.integrate import solve_ivp

from engine import FS, candidate, run
from study import START, decimate


def joint_jitter(g, ratio, bound):
    """Compare an independent continuous ODE against the compiled event map."""
    n = 128
    rng = np.random.default_rng(66)
    codes = (2*rng.integers(0, 16, n)-15)/15
    edges = rng.uniform(-bound, bound, n)
    apertures = rng.uniform(-bound, bound, n)
    phase, amp, dc = .723, .615, .017
    initial, previous = [.235, .321, .331], -.2
    trial = run(g, n, amp, FS*ratio, phase=phase, dc=dc, forced=codes,
                initial=initial, previous=previous, edge=edges,
                sample=apertures, record=True)

    def propagate(lo, hi, y, q):
        def rhs(t, xyz):
            x1, x2, x3 = xyz
            return [dc+amp*sin(2*pi*ratio*t+phase)-q,
                    g.p*x1-g.w**2*x3, x2+g.q*x1-g.r*q]

        sol = solve_ivp(rhs, (lo, hi), y, rtol=5e-13, atol=1e-14, method='DOP853')
        assert sol.success
        return sol.y[:, -1]

    x = initial
    errors = []
    for k, current in enumerate(codes):
        # Read the aperture from an independent local propagation. Its sign
        # can be negative, in which case the integrator is run backwards.
        v = propagate(k, k+apertures[k], x, previous)[2]-g.d*previous
        errors.append(np.r_[x, v]-trial.trace[k])
        t = k+.5+edges[k]
        x = propagate(k, t, x, previous)
        x = propagate(t, k+1, x, current)
        previous = current
    worst = np.max(np.abs(errors), axis=0)
    print('DOP853: f/fs, jitter bound (T), peak error x1 x2 x3 v', ratio, bound, worst)
    assert max(worst) < (1e-9 if ratio > .1 else 1e-10)


def thresholds(g):
    """Check both adjacent representable numbers at all 15 transitions."""
    zs = np.arange(-14, 15, 2)/15
    for z in np.r_[np.nextafter(zs, -np.inf), np.nextafter(zs, np.inf), zs]:
        current = run(g, 1, initial=(0, 0, z)).codes[0]
        expected = (2*np.count_nonzero(zs <= z)-15)/15
        assert current == expected


def blocker(g):
    """Full unit-peak 620 MHz sensitivity, sampled before and after the FIR."""
    n = 64000
    line = np.exp(-2j*pi*(620e6/FS)*np.arange(n))
    nyquist = (-1.)**np.arange(n//16)
    gains = []
    for phase in 2*pi*np.arange(16)/16:
        t = run(g, START+n+1024, 1., 620e6, phase=phase)
        assert not t.escaped
        raw = 2*abs(np.mean(t.codes[START:START+n]*line))
        folded = np.sqrt(2)*abs(np.mean(decimate(t.codes, n//16)*nyquist))
        gains.append([raw, folded])
    # The half-rate cosine has RMS equal to its sampled peak. A general
    # off-edge sinusoid has RMS equal to peak divided by sqrt(2).
    labels = ('raw', 'wide, folded at Nyquist')
    for label, values in zip(labels, np.percentile(20*np.log10(gains), [0, 50, 100], axis=0).T):
        print('620 MHz, unit peak, dB minimum/median/maximum', label, values)


if __name__ == '__main__':
    plant = candidate()
    for ratio in (.00625, .31):
        for bound in (.000256, .0049):
            joint_jitter(plant, ratio, bound)
    thresholds(plant)
    blocker(plant)
