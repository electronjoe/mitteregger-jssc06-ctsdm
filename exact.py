"""E1. Normalized third-order CT loop with exact inter-event flows.

Time is in clocks. Frequencies on the design interface are MHz.
See docs/derivation.md for units, conventions and conditions of equivalence.
"""
from dataclasses import asdict, dataclass
import json
from pathlib import Path

import numpy as np
from scipy.linalg import expm, logm
from scipy.optimize import brentq
from scipy.signal import lfilter, ss2tf
import sympy as sp

FS = 640.0
F0 = 20.0 * np.sqrt(3 / 5)
LEVELS = np.arange(-15, 16, 2) / 15.0
THRESHOLDS = np.arange(-14, 15, 2) / 15.0


@dataclass(frozen=True)
class Loop:
    """Positive feedback-path magnitudes, applied with a minus sign."""

    a: float
    b: float
    c: float
    w2: float
    r: float


def target(f0=F0, gain=4.0):
    """Monic NTF numerator N and denominator D, descending powers of z."""
    if not (0.0 < f0 < FS / 2 and 1.0 < gain < 8.0):
        raise ValueError("Require a baseband notch and feasible Nyquist gain")
    theta = 2 * np.pi * f0 / FS
    num = np.convolve([1, -1], [1, -2 * np.cos(theta), 1])

    def poles(q):
        h = 1 + 0.5 * q * np.exp((2j * np.pi / 3) * np.array([0, 1, -1]))
        p = h - np.sqrt(h**2 - 1)
        return np.where(abs(p) < 1, p, 1 / p)

    def mismatch(q):
        return np.polyval(num, -1) / np.polyval(np.poly(poles(q)), -1) - gain

    q = brentq(mismatch, 1e-6, 1e3, xtol=1e-14)
    return num, np.poly(poles(q))


def modes(f0=F0, gain=4.0):
    """Principal continuous poles, unit-rate residues, half-rate residues."""
    n, d = target(f0, gain)
    lam = (2j * np.pi * f0 / FS) * np.array([0, 1, -1])
    p = np.exp(lam)
    res = np.polyval(d, p) / np.polyval(np.polyder(n), p)
    return lam, res, res / (1 + np.exp(lam / 2))


def _hold(lam, length):
    """Integral of exp(lam*t) from 0 to length, including the DC mode."""
    return np.divide(np.expm1(lam * length), lam,
                     out=np.full_like(lam, length), where=lam != 0)


def design(f0=F0, gain=4.0, delay=0.5):
    """Invert a delayed unit-width hold. Retunes the CT loop for this delay."""
    if not 0 <= delay <= 1:
        raise ValueError("One-word history requires 0 <= delay <= 1")
    lam, res, _ = modes(f0, gain)
    g = res * np.exp(lam * delay) / _hold(lam, 1.0)
    w2 = abs(lam[1]) ** 2
    direct = np.sum(res * _hold(lam, delay) / _hold(lam, 1.0))
    coeff = [np.sum(g), np.dot(g, lam), g[0] * w2, w2, direct]
    return Loop(*map(float, np.real_if_close(coeff)))


def multirate(f0=F0, gain=4.0):
    """ZOH d2d, one half-clock advance and d2c via augmented matrix logs.

    Use diagonal complex coordinates and retain the held-input coordinate.
    Return the open-loop denominator and numerators at the three stages.
    """
    lam, res, _ = modes(f0, gain)
    aug = np.diag(np.r_[np.exp(lam), 1.0])
    aug[:3, 3] = res
    half = expm(logm(aug) / 2)
    direct = np.sum(half[:3, 3])
    shifted = half.copy()
    shifted[:3, 3] = half[:3, :3] @ half[:3, 3]
    continuous = 2 * logm(shifted)

    def polynomials(m):
        poles = np.diag(m)[:3]
        num = sum(m[i, 3] * np.poly(np.delete(poles, i)) for i in range(3))
        return np.real_if_close(num), np.real_if_close(np.poly(poles))

    return {
        "half": polynomials(half),
        "half_strict_after_advance": polynomials(shifted),
        "direct": float(np.real_if_close(direct)),
        "ct_strict": polynomials(continuous),
        "augmentation_error": float(np.max(abs(half @ half - aug))),
    }


def maps(loop, delay=0.5, omega=0.0, physical=False):
    """F, G_old, G_new, G_sin, G_cos at angular frequency omega per clock.

    A positive physical setting routes the direct term through an NRZ
    difference, with the second DAC updated at n+1. True matches the
    isolated integrator area. A numerical value multiplies that area.
    """
    if not 0 <= delay <= 1 or (physical and delay == 1):
        raise ValueError("Invalid delay or zero-width compensation pulse")
    a, b, c, w2, r = loop.a, loop.b, loop.c, loop.w2, loop.r
    # State order: x1, x2, x3, d_old, d_new, sin, cos.
    m = np.zeros((7, 7))
    m[:3, :3] = [[0, 0, 0], [c, 0, -w2], [b, 1, 0]]
    m[0, 5], m[5, 6], m[6, 5] = 1, omega, -omega
    m[:3, 3] = [-1, 0, -a]
    before = expm(m * delay)
    m[:3, 4] = m[:3, 3]
    m[:3, 3] = 0
    if physical:
        m[2, 3] = r * float(physical) / (1 - delay)
        m[2, 4] -= m[2, 3]
    transition = expm(m * (1 - delay)) @ before
    return transition[:3, :3], *transition[:3, 3:].T


def simulate(loop, length=256, *, dc=0.0, amp=0.0, omega=0.0, phase=0.0,
             delay=0.5, physical=False, forced=None, initial=(0., 0., 0.),
             previous=0.0):
    """Rows: pre-decision x1,x2,x3, quantizer input, applied word.

    Forced words bypass quantization and may include the idle DAC level.
    """
    if forced is not None and len(forced) != length:
        raise ValueError("Require exactly one forced word per clock")
    f, old, new, gs, gc = maps(loop, delay, omega, physical)
    gd = maps(loop, delay, 0, physical)[3] if dc else np.zeros(3)
    trace = np.empty((length, 5))
    x = np.array(initial, dtype=float)
    direct = 0.0 if physical else loop.r
    for n in range(length):
        v = x[2] - direct * previous
        y = (LEVELS[np.searchsorted(THRESHOLDS, v, side="right")]
             if forced is None else forced[n])
        trace[n] = (*x, v, y)
        angle = phase + omega * n
        x = (f @ x + old * previous + new * y + gd * dc
             + amp * (gs * np.sin(angle) + gc * np.cos(angle)))
        previous = y
    return trace


def linear(loop, delay=0.5, k=1.0, physical=False):
    """Closed map with independent ZOH signal and additive output error.

    Returns A, B, C, D for state [x1, x2, x3, previous], output y.
    The gain k multiplies the flash input only.
    """
    f, old, new, gd, _ = maps(loop, delay, 0, physical)
    sense = np.array([0., 0., 1., 0. if physical else -loop.r])
    a = np.zeros((4, 4))
    a[:3] = np.column_stack([f, old])
    b = np.column_stack([np.r_[gd, 0.], np.r_[new, 1.]])
    c = k * sense[None, :]
    return a + b[:, 1:] @ c, b, c, np.array([[0., 1.]])


def transfer(loop, delay=0.5, k=1.0, physical=False):
    """Return unreduced STF, NTF numerators and common denominator."""
    ss = linear(loop, delay, k, physical)
    stf, den = ss2tf(*ss, input=0)
    ntf, _ = ss2tf(*ss, input=1)
    return stf[0], ntf[0], den


def tone_response(loop, omega, delay=0.5, k=1.0, physical=False):
    """Complex CT sinusoid to sampled code response at the original omega."""
    a, _, c, _ = linear(loop, delay, k, physical)
    *_, gs, gc = maps(loop, delay, omega, physical)
    z = np.exp(1j * omega)
    x = np.linalg.solve(z * np.eye(4) - a, np.r_[gs + 1j * gc, 0.])
    return (c @ x).item()


def symbolic_checks():
    """Small exact identities behind the two conversions."""
    z, h, p, q, r, t = sp.symbols("z h p q r t")
    a, b, c, w2, s = sp.symbols("a b c w2 s")
    x = sp.Matrix([[0, 0, 0], [c, 0, -w2], [b, 1, 0]])
    positive = ((s * sp.eye(3) - x).inv() * sp.Matrix([1, 0, a]))[2]
    # One mode has coarse pole p=q² and residue r.
    first = r / (1 + q)
    half = first / (h - q)
    checks = [
        positive - (a * s**2 + b * s + c) / (s * (s**2 + w2)),
        (q + 1) * first - r,
        h * half - first - q * half,
        # Two half ticks: previous word drives tick one, current tick two.
        first / z + q * first * (1 + q / z) / (z - q**2) - r / (z - q**2),
        # Generic delayed ZOH. t=exp(lambda*delay), p=exp(lambda).
        r * (t - 1) / ((p - 1) * z)
        + r * ((p - t) + p * (t - 1) / z) / ((p - 1) * (z - p)) - r / (z - p),
    ]
    return [sp.cancel(check) == 0 for check in checks]


def trials():
    """Common inputs, sampled at the start of clock n."""
    indices = np.random.default_rng(2006).integers(0, 16, 256)
    return {
        "pulse": {"forced": np.r_[1., np.zeros(255)]},
        "forced": {"forced": (2 * indices - 15) / 15.},
        "zero": {},
        "dc": {"dc": 0.1},
        "sine": {"amp": 0.5, "omega": 2 * np.pi / 160},
    }


def baseline():
    loop = design()
    n, d = target()
    stf, ntf, den = transfer(loop)
    a, b, c, e = linear(loop)
    coarse = trials()
    traces = {name: simulate(loop, **settings) for name, settings in coarse.items()}
    pulse = lfilter(d - n, n, coarse["pulse"]["forced"])
    # The positive open-loop path is the negative of the flash input.
    pulse_errors = {}
    for name, physical in (("direct", False), ("pair", True),
                           ("half_area", 0.5), ("reversed", -1.0)):
        x = simulate(loop, **coarse["pulse"], physical=physical)
        residual = pulse + x[:, 3]
        pulse_errors[name] = dict(first=residual[1], max_abs=max(abs(residual)))
    ensemble = []
    for f0 in (15.1, F0, 15.9):
        for peak_db in (11.5, 20 * np.log10(4.), 12.5):
            candidate = design(f0, 10 ** (peak_db / 20))
            g = tone_response(candidate, 2 * np.pi * 620 / FS)
            ensemble.append(dict(f0_MHz=f0, nyquist_dB=peak_db,
                                 ct=asdict(candidate), gain_620_dB=20 * np.log10(abs(g))))
    extension = {}
    for name, kwargs in (
        ("near", dict(amp=.8, omega=2 * np.pi / 160)),
        ("full", dict(amp=1., omega=2 * np.pi / 160)),
        ("initial", dict(initial=(.05, -.01, .1), previous=-.2)),
    ):
        tr = simulate(loop, 1024, **kwargs)
        extension[name] = {"input": kwargs, "absmax": abs(tr).max(axis=0),
                           "first_8": tr[:8]}
    return {
        "id": "E1",
        "settings": {"clock_MHz": FS, "notch_MHz": F0,
                     "nyquist_gain": 4., "delay_T": .5, "gain": 1.,
                     "seed": 2006, "timing": "lower-inclusive hold after decision"},
        "target": {"N": n, "D": d},
        "multirate": multirate(),
        "loop": asdict(loop),
        "zero_delay_loop": asdict(design(delay=0.)),
        "linear": {
            "hold_stf_num": stf, "ntf_num": ntf, "den": den,
            "A": a, "B": b, "C": c, "D": e,
            "poles": [[z.real, z.imag] for z in np.roots(d)],
            "zeros_ntf": [[z.real, z.imag] for z in np.roots(n)],
            "zeros_hold_stf": [[z.real, z.imag] for z in np.roots(stf[1:4])],
            "tone_gain_dB": {
                str(f): float(20 * np.log10(abs(tone_response(loop, 2 * np.pi * f / FS))))
                for f in (0, 1, 4, 16, 20, 620)
            },
        },
        "pulse_errors": pulse_errors,
        "symbolic": symbolic_checks(),
        "family": ensemble,
        "columns": ["x1", "x2", "x3", "v", "y"],
        "traces": traces,
        "additional_1024": extension,
    }


if __name__ == "__main__":
    output = Path("results/exact_baseline.json")
    output.parent.mkdir(exist_ok=True)

    def encode(value):
        if isinstance(value, (np.ndarray, np.generic)):
            return value.tolist()
        raise TypeError(type(value))

    data = baseline()
    output.write_text(json.dumps(data, default=encode, allow_nan=False,
                                 separators=(",", ":")) + "\n", encoding="utf-8")
    print("E1 pulse residuals over 256 clocks", data["pulse_errors"])
