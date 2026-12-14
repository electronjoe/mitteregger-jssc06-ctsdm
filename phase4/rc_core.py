"""Differential active-RC experiment. Units of the simulator are seconds and volts.

Equations and component choices are documented in docs/phase-iv-rc.md. All
inputs are public E1 decimals or modeling choices. No other SPICE decks or
loop simulators are imported.
"""
from dataclasses import dataclass
from math import cos, pi, sin, sqrt
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

import numpy as np
from scipy.linalg import expm

P, Q, R, W2, D = (0.6131436144012371, 1.6875583496182172, 2.3212912842376277,
                  0.023131885315053186, 0.9614542784091373)
W = sqrt(W2)
G3 = D * W / sin(W / 2)
G2 = G3 * cos(W / 2)
T = 1 / 640e6
S = 0.1                         # volts, differential
CM = 0.6
C = 1e-12                       # farads per side
R0 = T / C
I0 = C * S / T


def gains(path):
    """Feedforward, early and late weights in the third stage."""
    if path == "direct":
        return Q, R, 0.0
    if path == "area":
        return Q, R + 2 * D, 2 * D
    if path == "reverse":
        return Q + D * W2, R + G2, -G3
    if path == "omit":
        return Q + D * W2, G2, G3
    if path != "pair":
        raise ValueError(path)
    return Q + D * W2, R + G2, G3


def preload(path, previous, baseline=(0., 0., 0.)):
    """Matched against the given direct start, for the tuned pair."""
    a, b, c = baseline
    if path == "direct":
        return a, b, c
    return a, b + (G2-G3)*previous - D*W2*a, c - D*previous


@dataclass(frozen=True)
class Drive:
    dc: float = 0.0
    amplitude: float = 0.0
    hz: float = 4e6
    phase: float = 0.0             # radians

    def value(self, n):
        return self.dc + self.amplitude*np.sin(2*pi*self.hz*T*n + self.phase)

    def source(self):
        return (f"Vin in 0 SIN({self.dc:.17g} {self.amplitude:.17g} "
                f"{self.hz:.17g} 0 0 {self.phase*180/pi:.17g})")


@dataclass(frozen=True)
class Solver:
    edge_fs: float = 1.0          # ramp duration, not delay
    step_ps: float = 0.5
    method: str = "gear"
    reltol: float = 1e-7

    @property
    def width(self):
        return self.edge_fs * 1e-15 / T


def analog_pins():
    return [f"Vcm cm 0 {CM}", f"Einp inp cm in 0 {S/2}", f"Einn inn cm in 0 {-S/2}"]


def forced(words, previous, width):
    """Independent PWL encoders. Emit both endpoints even on a no-op edge."""
    if not 0 < width < .25:
        raise ValueError("ramp width outside experiment")
    lines = []
    for dac, phase in (("a", .5), ("b", 1.)):
        lines.append(f"V{dac} {dac} 0 PWL(0 {previous:.17g}")
        old = previous
        for n, word in enumerate(words):
            # Collinear knots bound integration error when Gear restarts at a corner.
            for f in (0., .005, .495, .5, .505, .995, 1.):
                knot = (n + phase + width*(f-.5))*T
                v = (1.-f)*old + f*word
                lines.append(f"+ {knot:.17g} {v:.17g}")
            old = word
        lines.append("+ )")
    return lines


def ideal(name, _initial):
    # The two series VCVSs impose z+ - z- = 0 without drawing input current.
    # The third enforces Vout+ + Vout- = 2 Vcm.
    return [f"E{name}v {name}p {name}k {name}p cm 1",
            f"E{name}s {name}k cm {name}zn {name}zp 1",
            f"E{name}c {name}n cm {name}p cm -1"]


def plant(tag, path, start, amp=ideal):
    q, early, late = gains(path)
    lines = [f"* {path}, stage voltages relative to cm"]
    for i, state in enumerate(start, 1):
        v = f"{tag}{i}"
        lines.extend(amp(v, state))
        for s, other, sign in (("p", "n", 1), ("n", "p", -1)):
            z = v + "z" + s
            lines.append(f"C{v}{s} {v}{s} {z} {C} IC={sign*S*state/2:.17g}")
            if i == 1:
                lines.append(f"R{v}i{s} in{other} {z} {R0:.17g}")
                lines.append(f"G{v}a{s} 0 {z} a 0 {sign*I0/2:.17g}")
            elif i == 2:
                lines.append(f"R{v}p{s} {tag}1{other} {z} {R0/P:.17g}")
                lines.append(f"R{v}w{s} {tag}3{s} {z} {R0/W2:.17g}")
            else:
                lines.append(f"R{v}f{s} {tag}1{other} {z} {R0/q:.17g}")
                lines.append(f"R{v}i{s} {tag}2{other} {z} {R0:.17g}")
                lines.append(f"G{v}a{s} 0 {z} a 0 {sign*early*I0/2:.17g}")
                if late:
                    lines.append(f"G{v}b{s} {z} 0 b 0 {sign*late*I0/2:.17g}")
        lines.append(f"E{v}x {v}x 0 {v}p {v}n {1/S}")
    # A buffered voltage summer after stage 3 on the reference path only.
    if path == "direct":
        lines.append(f"E{tag}m {tag}v {tag}3x a 0 {-D:.17g}")
    else:
        lines.append(f"E{tag}m {tag}v 0 {tag}3x 0 1")
    return lines


def probes(tag):
    return [tag + k for k in ("1x", "2x", "3x", "v")]


def circuit(lines, nodes, end, solver):
    if solver.method not in ("trap", "gear") or solver.step_ps <= 0:
        raise ValueError("invalid solver")
    step = solver.step_ps * 1e-12
    return "\n".join([
        "Differential active-RC, functional experiment", *lines,
        f".options method={solver.method} maxord=2 reltol={solver.reltol:.17g} "
        "vntol=1e-12 abstol=1e-15 chgtol=1e-19 trtol=3",
        ".save " + " ".join("v("+n+")" for n in nodes),
        f".tran {step:.17g} {end*T:.17g} 0 {step:.17g} uic",
        ".end", ""
    ])


def simulate(deck, nodes, end):
    """Read only requested probes from binary raw data, preserving actual knots."""
    with TemporaryDirectory() as tmp:
        Path(tmp, "rc.cir").write_text(deck)
        proc = run(["ngspice", "-n", "-b", "-r", "rc.raw", "rc.cir"],
                   cwd=tmp, capture_output=True, text=True, timeout=240)
        diagnostic = proc.stdout + proc.stderr
        if proc.returncode or "aborted" in diagnostic.lower():
            raise RuntimeError(diagnostic[-1500:])
        with Path(tmp, "rc.raw").open("rb") as f:
            header = []
            for line in iter(f.readline, b""):
                if line.startswith(b"Binary:"):
                    break
                header.append(line.decode().strip())
            pos = header.index("Variables:") + 1
            keys = [row.split()[1] for row in header[pos:]]
            data = np.fromfile(f, dtype=np.float64).reshape(-1, len(keys))
    if (keys[0] != "time" or data[-1, 0] < end*T*(1-1e-9) or
            not np.isfinite(data).all() or (np.diff(data[:, 0]) <= 0).any()):
        raise ArithmeticError("invalid or incomplete transient")
    return data[:, 0]/T, {x: data[:, keys.index("v("+x+")")] for x in nodes}


def sample(wave, nodes, times):
    t, signals = wave
    times = np.atleast_1d(times)
    if times.min() < t[0] or times.max() > t[-1] + 1e-12:
        raise ValueError("outside saved time range")
    return np.column_stack([np.interp(times, t, signals[node]) for node in nodes])


def pair_deck(words, solver, previous=0., drive=Drive(), path="pair", baseline=(0., 0., 0.)):
    end = len(words) + .01
    lines = [drive.source(), *analog_pins(), *forced(words, previous, solver.width)]
    nodes = ["a", "b"]
    for tag, kind in (("p", path), ("d", "direct")):
        lines.extend(plant(tag, kind, preload(kind, previous, baseline)))
        nodes.extend(probes(tag))
    return circuit(lines, nodes, end, solver), nodes, end


# Independent finite-ramp calculation from the homogeneous resonator rotation.
# A box average of a causal unit step gives a centered ramp. Integrate only
# its positive-time support so a sample at an edge sees the correct fraction.
GAUSS_X, GAUSS_W = np.polynomial.legendre.leggauss(6)


def step(t, s, c, q):
    """Zero initial state. Add s to x1' and c to x3' at zero."""
    h = np.sin(W*t)/W
    k = 2*np.sin(W*t/2)**2/W2
    return np.stack((s*t, s*(P*k + q*(h-t)) - c*W2*k,
                     s*(P*(t-h)/W2 + q*k) + c*h), axis=-1)


def ramps(dt, width, s, c, q):
    if width == 0:
        return step(np.maximum(dt, 0.), s, c, q)
    participation = np.clip(.5 + dt/width, 0., 1.)
    lo = np.maximum(0., dt-width/2)
    integral = 0.
    for x, weight in zip(GAUSS_X, GAUSS_W):
        t = lo + (.5*x + .5)*width*participation
        integral += weight*step(t, s, c, q)
    return integral*(.5*participation)[..., None]


def background(times, start, previous, drive, path):
    q, early, late = gains(path)
    x, y, z = start
    h = np.sin(W*times)/W
    k = 2*np.sin(W*times/2)**2/W2
    out = np.column_stack((x + np.zeros_like(h),
                           y - W2*k*(y+q*x) + (P*x-W2*z)*h,
                           z - W2*k*z + (y+q*x)*h + P*x*k))
    out += step(times, drive.dc-previous, (late-early)*previous, q)
    if drive.amplitude:
        rate = 2*pi*drive.hz*T
        m = np.array([[0., 0., 0., 1., 0.], [P, 0., -W2, 0., 0.],
                      [q, 1., 0., 0., 0.], [0., 0., 0., 0., rate],
                      [0., 0., 0., -rate, 0.]])
        init = drive.amplitude*np.array([0., 0., 0., sin(drive.phase), cos(drive.phase)])
        out += np.array([(expm(m*t) @ init)[:3] for t in times])
    return out


def response(times, words, width, previous, drive, path, start):
    """Reference output at times away from main edges. Last word held."""
    q, early, late = gains(path)
    times = np.asarray(times)
    delta = np.diff(np.r_[previous, words])
    dt = times[:, None] - np.arange(len(words))
    out = background(times, start, previous, drive, path)
    for lag, s, c in ((.5, -1., -early), (1., 0., late)):
        if s or c:
            out += np.einsum("ijk,j->ik", ramps(dt-lag, width, s, c, q), delta)
    flash = out[:, 2].copy()
    if path == "direct":
        held = previous + np.clip(.5 + (dt-.5)/max(width, 1e-30), 0., 1.) @ delta
        flash -= D*held
    return np.column_stack((out, flash))
