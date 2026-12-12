"""Event-aware RK4 reconstruction. All time arguments are in modulator periods.

Run 'python ode.py' for the independent fit, pulse and convergence checks.
The solver requires no transfer-matrix construction or resampling routine.
"""
from dataclasses import asdict, dataclass
from math import isfinite, pi, sin
from pathlib import Path
import json

import numpy as np
from scipy.optimize import least_squares


@dataclass(frozen=True)
class Gains:
    p: float
    q: float
    r: float
    d: float
    omega: float   # notch frequency in radians per period


@dataclass(frozen=True)
class Trace:
    state: np.ndarray   # x[n] before quantization plus the final boundary
    v: np.ndarray       # input to the quantizer
    codes: np.ndarray   # normalized DAC levels sent to the delay pipeline


# Midpoints between normalized DAC levels. Avoid affine rounding at thresholds.
THRESHOLDS = np.arange(-14, 15, 2) / 15.0


def quantize(v):
    """Return a saturated 4-bit level with ties resolved toward +infinity."""
    if not isfinite(v):
        raise ValueError("nonfinite quantizer input")
    k = THRESHOLDS.searchsorted(v, side="right")
    return (2 * int(k) - 15) / 15.0


def simulate(g, n, *, amplitude=0., cycles=1/160, dc=0., phase=0.,
             forced=None, initial=(0., 0., 0.), previous=0., delay=0.5,
             kind="ideal", steps=16):
    """Integrate the loop with a continuous sine plus DC or forced feedback.

    'ideal' subtracts a delayed code at each decision. 'rz' injects the
    normalized DAC difference into the final integrator. 'half_area' uses
    half this pulse height. 'none' keeps ordinary feedback only.

    With nonnominal delay, the second DAC still changes at the integer
    boundary and the pulse height stays fixed. A direct undelayed algebraic
    loop is outside this model. Forced feedback can include arbitrary real
    probes (e.g., an impulse followed by zero). The analog input stays active.
    """
    if kind not in ("ideal", "rz", "half_area", "none"):
        raise ValueError("unknown feedback path")
    if not 0. <= delay <= 1. or (kind == "ideal" and delay == 0.):
        raise ValueError("delay must be in [0,1] and positive for ideal")
    if not isinstance(steps, (int, np.integer)) or steps < 1:
        raise ValueError("steps must be a positive integer")
    if forced is not None:
        forced = np.asarray(forced, dtype=float)
        if forced.shape != (n,) or not np.all(np.isfinite(forced)):
            raise ValueError("forced must give one finite level per decision")
    if np.shape(initial) != (3,) or not np.all(np.isfinite(initial)):
        raise ValueError("initial must contain three finite stage states")

    states = np.empty((n+1, 3))
    inputs = np.empty(n)
    levels = np.empty(n)
    x, y, z = map(float, initial)
    states[0] = x, y, z
    p, q, r, d = map(float, (g.p, g.q, g.r, g.d))
    local = float(g.omega)**2
    direct = d if kind == "ideal" else 0.
    difference = {"rz": 2*d, "half_area": d}.get(kind, 0.)
    angular = 2*pi*cycles
    old = float(previous)

    def derivative(t, x1, x2, x3, main, drive):
        # drive includes the ordinary third-stage DAC and any RZ branch.
        return (dc + amplitude*sin(angular*t + phase) - main,
                p*x1 - local*x3,
                x2 + q*x1 - drive)

    for i in range(n):
        v = z - direct*old
        new = quantize(v) if forced is None else float(forced[i])
        inputs[i], levels[i] = v, new
        for start, length, main in ((i, delay, old), (i+delay, 1.-delay, new)):
            if length == 0.:
                continue
            h = length / steps
            b = h/2
            drive = r*main + difference*(main-old)
            # All four evaluations, including the endpoint, use this
            # segment's DAC levels. The sine is evaluated at every stage.
            for j in range(steps):
                t = start + j*h
                a1, a2, a3 = derivative(t, x, y, z, main, drive)
                b1, b2, b3 = derivative(t+b, x+b*a1, y+b*a2, z+b*a3, main, drive)
                c1, c2, c3 = derivative(t+b, x+b*b1, y+b*b2, z+b*b3, main, drive)
                e1, e2, e3 = derivative(t+h, x+h*c1, y+h*c2, z+h*c3, main, drive)
                x += h/6 * (a1+2*(b1+c1)+e1)
                y += h/6 * (a2+2*(b2+c2)+e2)
                z += h/6 * (a3+2*(b3+c3)+e3)
        old = new
        states[i+1] = x, y, z
    return Trace(states, inputs, levels)


FS_MHZ = 640.
NOTCH_MHZ = 15.5
FIT_MHZ = np.array([8.9, 50., 100., 305.])
FIT_DB = np.array([-52.7, -15.1, 2.3, 11.6])
CHECK_MHZ = np.array([1.03, 20.])
CHECK_DB = np.array([-67.9, -46.])


def magnitude_db(num, den, mhz):
    z = np.exp(2j*pi*mhz/FS_MHZ)
    return 20*np.log10(np.abs(np.polyval(num, z)/np.polyval(den, z)))


def fit_ntf():
    """Magnitude-only sparse illustration on the stable cubic branch."""
    omega = 2*pi*NOTCH_MHZ/FS_MHZ
    num = np.polymul([1., -1.], [1., -2*np.cos(omega), 1.])

    def residual(tail):
        return magnitude_db(num, np.r_[1., tail], FIT_MHZ) - FIT_DB

    fit = least_squares(residual, [-1., .4, -.1], gtol=1e-12,
                        xtol=1e-12, ftol=1e-12)
    den = np.r_[1., fit.x]
    if not fit.success or np.max(np.abs(np.roots(den))) >= 1.:
        raise RuntimeError("no stable NTF fit on this branch")
    return num, den, omega


def return_impulse(num, den, n):
    """Power series of (den-num)/num in reciprocal z, for monic num."""
    impulse = np.zeros(n)
    for i in range(n):
        rhs = den[i]-num[i] if i < len(num) else 0.
        impulse[i] = rhs - sum(num[k]*impulse[i-k]
                               for k in range(1, min(i+1, len(num))))
    return impulse


def pulse(g, n, kind, steps=16):
    """Positive return measured by forcing one code with the input grounded."""
    probe = np.zeros(n)
    probe[0] = 1.
    return -simulate(g, n, forced=probe, kind=kind, steps=steps).v


def identify(omega, target, kind, steps=32):
    """Solve four forced ODE basis responses for four effective gains."""
    design = np.column_stack([
        pulse(Gains(*basis, omega), 5, kind, steps)[1:] for basis in np.eye(4)
    ])
    coeff = np.linalg.solve(design, target[1:5])
    return Gains(*map(float, coeff), omega)


def max_abs(values):
    return float(np.max(np.abs(values), initial=0.))


def compare(trace, reference):
    differing = np.flatnonzero(trace.codes != reference.codes)
    first = int(differing[0]) if len(differing) else None
    # Include the decision causing the first differing code, never the
    # state propagated by that code. Include the final state if no split.
    end = None if first is None else first+1
    out = {
        "first_code_difference_index": first,
        "max_abs_state": max_abs(trace.state[:end]-reference.state[:end]),
        "max_abs_v": max_abs(trace.v[:end]-reference.v[:end]),
    }
    if first is not None:
        out["at_first_difference_v_code"] = [
            [float(t.v[first]), float(t.codes[first])] for t in (trace, reference)
        ]
    return out


def early(trace, count=16):
    return {
        "rows_n_x1_x2_x3_v_code": [
            [i, *trace.state[i].tolist(), float(trace.v[i]), float(trace.codes[i])]
            for i in range(min(count, len(trace.v)))
        ],
        "final_state": trace.state[-1].tolist(),
    }


def baseline():
    num, den, omega = fit_ntf()
    target = return_impulse(num, den, 64)
    ideal = identify(omega, target, "ideal")
    rz = identify(omega, target, "rz")
    result = {
        "protocol": "Independent ODE v1",
        "fit": {
            "source": "JSSC 2006 p.2642 Fig.2, approximate design curve",
            "provenance": "fitted normalized illustration",
            "fs_MHz": FS_MHZ, "notch_MHz": NOTCH_MHZ,
            "fit_MHz": FIT_MHZ.tolist(), "fit_dB": FIT_DB.tolist(),
            "fit_residual_dB": (magnitude_db(num, den, FIT_MHZ)-FIT_DB).tolist(),
            "check_MHz": CHECK_MHZ.tolist(), "check_dB": CHECK_DB.tolist(),
            "check_residual_dB": (magnitude_db(num, den, CHECK_MHZ)-CHECK_DB).tolist(),
            "ntf_num": num.tolist(), "ntf_den": den.tolist(),
            "ideal": asdict(ideal), "rz_refit": asdict(rz),
            "steps_per_segment": 32,
        },
        "pulse": {"target_lags_0_7": target[:8].tolist()},
        "steps_per_segment": 16,
        "reference_steps_per_segment": 32,
        "seed": 2006,
        "cases": {},
    }
    for name, g, kind in (("ideal", ideal, "ideal"),
                          ("rz_unchanged", ideal, "rz"),
                          ("half_area_unchanged", ideal, "half_area"),
                          ("rz_refit", rz, "rz")):
        actual = pulse(g, len(target), kind)
        result["pulse"][name] = {
            "return_lags_0_7": actual[:8].tolist(),
            "max_abs_holdout_5_63": max_abs(actual[5:] - target[5:]),
        }

    levels = (2*np.random.default_rng(2006).integers(0, 16, 256)-15)/15
    cases = {
        "zero": (256, {}),
        "dc": (256, dict(dc=.1)),
        "sine": (256, dict(amplitude=.5, cycles=1/160)),
        "forced": (256, dict(forced=levels)),
        "stress": (64, dict(forced=levels[:64], amplitude=.5, cycles=.31)),
    }
    for name, (n, options) in cases.items():
        reference = simulate(ideal, n, steps=32, **options)
        errors = {}
        for steps in (1, 2, 4, 8, 16):
            trial = simulate(ideal, n, steps=steps, **options)
            errors[str(steps)] = compare(trial, reference)
        result["cases"][name] = {
            "decisions": n, "errors_by_steps": errors, **early(trial),
        }
    return result


if __name__ == "__main__":
    outfile = Path("results/ode_baseline.json")
    outfile.parent.mkdir(exist_ok=True)
    outfile.write_text(json.dumps(baseline(), indent=2, allow_nan=False)+"\n",
                       encoding="utf-8")
