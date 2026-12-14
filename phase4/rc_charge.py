"""Signed DAC charge at the active-RC summing nodes for ideal transconductors."""
import numpy as np

from .rc_core import G2, G3, I0, R, Solver, T, pair_deck, simulate
from .rc_forced import DEST, rows_to_csv


def integrate(t, signal, midpoint, old):
    # Each segment has an affine current. Integrate the product t*i exactly
    # for that interpolant, including interpolated window endpoints.
    x = np.r_[-.25, t[(t > midpoint-.25) & (t < midpoint+.25)]-midpoint, .25]
    y = np.interp(x+midpoint, t, signal)
    dx = np.diff(x)
    a, b = y[:-1], y[1:]
    total = ((a+b)*dx/2).sum()
    delta = total - old/2
    moment = (dx/6*(x[:-1]*(2*a+b-3*old)+x[1:]*(a+2*b-3*old))).sum()
    return total, delta, moment


def charges():
    history = [0., 1., -1., 1., 1.]
    rows = []
    for fs in (1., 20000.):
        for dt in (.5, .25):
            solver = Solver(edge_fs=fs, step_ps=dt)
            t, sig = simulate(*pair_deck(history[1:]+history[-1:], solver))
            for label, key, gain, phase in (("DAC1", "a", -1., .5),
                                             ("DAC2", "a", -R-G2, .5),
                                             ("DAC3", "b", G3, 1.)):
                for n, (old, new) in enumerate(zip(history, history[1:])):
                    total, delta, moment = integrate(t, sig[key], n+phase, old)
                    scale = gain*I0*T*1e15
                    target = (old+new)/4
                    centroid = "" if new == old else moment/delta*T*1e12
                    if abs(total-target) > 1e-9 or abs(delta-(new-old)/4) > 1e-9:
                        raise ArithmeticError("DAC charge")
                    if new != old and abs(centroid-T*1e12*(1/8-solver.width**2/6)) > 1e-6:
                        raise ArithmeticError("DAC first moment")
                    rows.append(dict(dac=label, edge_fs=fs, max_ps=dt, midpoint_T=n+phase,
                                     previous=old, new=new, total_fC=total*scale,
                                     incremental_fC=delta*scale, centroid_ps=centroid))
    rows_to_csv(DEST/"rc_charge.csv", rows)
    print(f"{len(rows)} charge windows")
