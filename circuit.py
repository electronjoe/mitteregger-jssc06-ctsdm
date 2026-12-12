"""Forced-code checks of two NRZ feedback currents and a final integrator.

The charge experiment is in SI units, the optional resonator in clock units.
Neither experiment reads a loop fit or runs a closed-loop quantizer.
"""

from dataclasses import dataclass
from fractions import Fraction
import json
from math import cos, sin, tan
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
T = 1 / 640e6
V_UNIT = 0.1
C_REF = 1e-12
I_UNIT = C_REF * V_UNIT / T
D, ORD = 1.0, 0.75
A, B = 0.125, 0.25
W = 0.14
SEEDS = (2006, 2643, 640)
LENGTHS = (64, 1024)
TICKS = 1000  # Exact event indices for the chosen skews, no time stepping here.


def levels(codes):
    """Thermometer populations 0 to 15, including one previous decision."""
    codes = np.asarray(codes)
    if codes.ndim != 1 or codes.size < 2 or not np.issubdtype(codes.dtype, np.integer):
        raise ValueError("Supply a previous code and at least one integer decision")
    if np.any((codes < 0) | (codes > 15)):
        raise ValueError("Expected 4-bit code populations")
    return (2.0 * codes - 15) / 15


def history(seed, n):
    rng = np.random.Generator(np.random.PCG64(seed))
    return levels(rng.integers(0, 16, n + 1, dtype=np.int64))


def exact_pairs():
    """Enumerate one-clock KCL on all directed pairs using rational arithmetic."""
    o = Fraction(3, 4)
    d = Fraction(1)
    g = 2 * d
    errors = []
    for i in range(16):
        p = Fraction(2 * i - 15, 15)
        for j in range(16):
            q = Fraction(2 * j - 15, 15)
            v0 = -d * p
            vhalf = v0 + (g * p - (o + g) * p) / 2
            vend = vhalf + (g * p - (o + g) * q) / 2
            external = -o * (p + q) / 2 - d * q
            errors.append(abs(vend - external))
    return len(errors), max(errors)


@dataclass(frozen=True)
class Cell:
    dac2: float = 1.0         # Scale the entire physical current, ordinary included
    dac3: float = 1.0
    pair: float = 1.0         # Change both extra currents, preserve ordinary slope
    c: float = 1.0            # C / C_REF
    skew2: int = 0            # TICKS per clock
    skew3: int = 0
    preload_error: float = 0.0


@dataclass
class Charge:
    t: np.ndarray
    i2: np.ndarray
    i3: np.ndarray
    i_ordinary_ref: np.ndarray
    v: np.ndarray
    v_extra: np.ndarray
    direct: np.ndarray
    residual: np.ndarray


def charge(q, cell=Cell(), *, subtract_ordinary=True):
    """Integrate switched physical currents between events, sample on integers.

    q[0] represents q[-1] in the note and extends backwards indefinitely.
    Return currents in units of I_UNIT and voltages in units of V_UNIT.
    """
    n = len(q) - 1
    events = np.arange(n) * TICKS
    nominal = events + TICKS // 2
    a = nominal + cell.skew2
    b = events + TICKS + cell.skew3
    decisions = np.arange(n + 1) * TICKS
    edges = np.unique(np.concatenate([a, b, nominal, decisions]))
    edges = edges[(edges >= 0) & (edges <= n * TICKS)]
    qa = q[np.searchsorted(a, edges, side="right")]
    qb = q[np.searchsorted(b, edges, side="right")]
    ref = q[np.searchsorted(nominal, edges, side="right")]

    i2 = I_UNIT * cell.dac2 * (ORD + 2 * D * cell.pair) * qa
    i3 = I_UNIT * cell.dac3 * 2 * D * cell.pair * qb
    dt = np.diff(edges) * (T / TICKS)
    dv = dt * (i3[:-1] - i2[:-1]) / (C_REF * cell.c)
    v0 = V_UNIT * (-D * q[0] + cell.preload_error)
    v = (v0 + np.r_[0.0, np.cumsum(dv)]) / V_UNIT

    # Independent ordinary reference by duration on the nominal half-clock grid.
    t = edges / TICKS
    half_levels = np.repeat(q, 2)[1:-1]
    area = np.interp(t, np.arange(2 * n + 1) / 2, np.r_[0., np.cumsum(half_levels) / 2])
    v_extra = v + ORD * area if subtract_ordinary else v
    sample_idx = np.searchsorted(edges, decisions)
    residual = v_extra[sample_idx] + D * q
    return Charge(t, i2 / I_UNIT, i3 / I_UNIT, ORD * ref, v, v_extra, -D * ref, residual)


def rms(x):
    return float(np.sqrt(np.mean(np.square(x))))


def peak(x):
    return float(np.max(np.abs(x)))


def sensitivity():
    """Rank RMS voltage error with fixed decisions and a fixed ordinary reference."""
    knobs = {
        "DAC2_gain": lambda s: Cell(dac2=1 + s / 100),
        "DAC3_gain": lambda s: Cell(dac3=1 + s / 100),
        "both_gains": lambda s: Cell(dac2=1 + s / 100, dac3=1 + s / 100),
        "capacitance": lambda s: Cell(c=1 + s / 100),
        "DAC2_delay": lambda s: Cell(skew2=s * (TICKS // 100)),
        "DAC3_delay": lambda s: Cell(skew3=s * (TICKS // 100)),
        "both_delays": lambda s: Cell(skew2=s * (TICKS // 100), skew3=s * (TICKS // 100)),
    }
    runs = {}
    for n in LENGTHS:
        rows = []
        for label, setting in knobs.items():
            # Exclude the preload sample from perturbation statistics.
            errors = np.array([[charge(history(seed, n), setting(sign)).residual[1:]
                                for seed in SEEDS] for sign in (-1, 1)])
            rows.append(dict(parameter=label, rms=rms(errors), peak=peak(errors),
                             rms_by_sign_seed=np.sqrt(np.mean(errors**2, axis=2)).tolist()))
        runs[str(n)] = sorted(rows, key=lambda row: -row["rms"])
    return runs


def gains(mode, w=W):
    """Increments to ordinary slope, delayed slope, and feedforward numerator."""
    if mode == "external":
        return 0., 0., 0.
    if mode == "local" or (mode == "retuned" and w == 0):
        return 2 * D, 2 * D, 0.
    if mode == "retuned":
        return D * w / tan(w / 2), D * w / sin(w / 2), D * w**2
    raise ValueError(mode)


def resonator(q, mode, steps, w=W, u=None):
    """Implicit midpoint integration of an independent three-state realization.

    q includes the previous decision. u, if present, is constant in each clock.
    The forcing switches exactly on integration boundaries. Time is in T.
    """
    if steps < 2 or steps % 2:
        raise ValueError("Use a positive even number of steps per clock")
    g2, g3, db = gains(mode, w)
    a, b = A, B + db
    # x' = u - qa, v' = a*x + b*(u - qa) - w^2*y, y' = v - (O+g2)*qa + g3*qb
    mat = np.array([[0., 0., 0.], [a, 0., -w**2], [0., 1., 0.]])
    lhs = np.eye(3) - mat / (2 * steps)
    advance = np.linalg.solve(lhs, np.eye(3) + mat / (2 * steps))
    force = np.linalg.solve(lhs, np.eye(3) / steps)
    external = mode == "external"
    state = np.array([0., (g2 - g3) * q[0], 0. if external else -D * q[0]])
    outputs = [-D * q[0]]
    for k, (old, new) in enumerate(zip(q, q[1:])):
        for qa in (old, new):
            drive = (0. if u is None else u[k]) - qa
            delta = force @ [drive, b * drive, -(ORD + g2) * qa + g3 * old]
            for _ in range(steps // 2):
                state = advance @ state + delta
        outputs.append(state[2] - (D * new if external else 0.))
    return np.array(outputs)


def local_impulse_residual(n, w=W):
    """Closed-form signed output difference, zero prehistory, impulse at k=0."""
    if w == 0:
        return np.zeros(n + 1)
    k = np.arange(2, n + 1)
    s = np.sinc(w / (2 * np.pi))
    return np.r_[0., D * (1 - s), -2 * D * s * (np.cos(w * (k - 1))
                                                  - np.cos(w * (k - 1.5)))]


def check_resonator():
    q = history(2006, 64)
    impulse = np.r_[0., 1., np.zeros(63)]
    rows = []
    for m in (8, 32, 128):
        reference = resonator(q, "external", m)
        unmodified = resonator(q, "local", m) - reference
        tuned = resonator(q, "retuned", m) - reference
        pulse = resonator(impulse, "local", m) - resonator(impulse, "external", m)
        rows.append(dict(steps_per_T=m, local_peak=peak(unmodified), retuned_peak=peak(tuned),
                         local_impulse_formula_error=peak(pulse - local_impulse_residual(64))))
    return rows


def experiment():
    pairs, worst = exact_pairs()
    two_code = max(peak(charge(levels([i, j])).residual)
                   for i in range(16) for j in range(16))
    histories = {"step": levels([0] + [15] * 64),
                 "alternating": levels([0, 15] * 32 + [0])}
    histories.update({f"codes_{n}_seed_{seed}": history(seed, n)
                      for n in LENGTHS for seed in SEEDS})
    errors = {name: peak(charge(q).residual) for name, q in histories.items()}
    controls = {
        "half_extra_gain": Cell(pair=0.5), "reverse_extra": Cell(pair=-1),
        "preload_offset": Cell(preload_error=0.125),
        "DAC2_late_0.01T": Cell(skew2=TICKS // 100),
    }
    step = histories["step"]
    first_error = {key: float(charge(step, c).residual[1]) for key, c in controls.items()}
    first_error["ordinary_left_in_at_n2"] = float(charge(step, subtract_ordinary=False).residual[2])
    return dict(clock_s=T, unit_F=C_REF, unit_V=V_UNIT, unit_A=I_UNIT, direct=D,
                ordinary_per_T=ORD, seeds=SEEDS, signs=[-1, 1], exact_pairs=pairs,
                exact_worst=str(worst), pairs_peak=two_code, ideal_peak=errors,
                step_controls_signed_error_at_n1_unless_marked=first_error,
                ranked_sensitivity=sensitivity(), resonator_rad_per_T=W,
                resonator_A=A, resonator_B=B, resonator_codes=64, resonator_seed=2006,
                gain_perturbation=0.01, capacitance_perturbation=0.01, edge_perturbation_T=0.01,
                retuned_g2_g3_deltaB=gains("retuned"), resonator=check_resonator())


def plot(path, codes, cell, late, i_unit, v_unit):
    """One forced history with a repeated code, both transition signs and a rail step."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, blue, brick, teal = "#172E45", "#1757A1", "#B7441A", "#007870"
    pale = "#D6E0EA"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5,
                         "text.color": ink, "axes.labelcolor": ink,
                         "xtick.color": ink, "ytick.color": ink})
    fig, axes = plt.subplots(4, 1, figsize=(10.9, 8.9), sharex=True,
                             gridspec_kw={"height_ratios": [1, 1, 1, .85]})
    fig.subplots_adjust(left=.095, right=.97, top=.80, bottom=.105, hspace=.53)
    fig.text(.05, .947, "How two NRZ currents recover the direct feedback term",
             size=19, weight="bold")
    fig.text(.05, .907, f"Isolated final stage   /   640 MHz   /   D = {D:g},  O = {ORD:g}"
             f"   /   I₀ = {i_unit * 1e6:.0f} µA   /   V₀ = {v_unit * 1e3:.0f} mV"
             "   /   illustrative levels", size=11)
    ts = np.arange(len(codes))
    t = cell.t

    def panel(ax, title, ylabel, yrange, ticks):
        ax.set_title(title, loc="left", pad=10, fontsize=11, weight="bold")
        ax.set_ylabel(ylabel)
        ax.set_yticks(ticks)
        ax.set_ylim(yrange)
        ax.set_xlim(-.055, ts[-1] + .055)
        ax.set_xticks(ts)
        for spine in ax.spines.values():
            spine.set_visible(False)
        for x in ts[:-1] + .5:
            ax.axvline(x, color=pale, ls=(0, (2, 3)), lw=.9, zorder=-2)
        for x in ts:
            ax.axvline(x, color=pale, lw=1., zorder=-2)
        ax.axhline(0, color="#94ABBF", lw=.9, zorder=-1)
        ax.tick_params(length=0, pad=6)

    def key(ax):
        ax.legend(loc="lower right", bbox_to_anchor=(1., 1.034), borderaxespad=0,
                  ncols=2, frameon=False, fontsize=9.5, handlelength=2., columnspacing=1.4)

    a, b, c, d = axes
    panel(a, "1    Physical currents", "I / I₀", (-3.1, 3.1), [-2, 0, 2])
    a.step(t, cell.i2, where="post", color=blue, lw=2.3, label="DAC2 total, ½ clock late")
    a.step(t, cell.i3, where="post", color=brick, lw=2.0, label="DAC3, 1 clock late")
    key(a)
    for x, code in zip(ts[:-1], codes[1:]):
        a.text(x + .5, 1.44, f"Code {code}", transform=a.get_xaxis_transform(),
               ha="center", fontsize=9.3, color="#3A536B")
    panel(b, "2    Compensation current", "I / I₀", (-4.4, 3.5), [-4, -2, 0, 2])
    diff = cell.i2 - cell.i_ordinary_ref - cell.i3
    b.fill_between(t, 0, diff, step="post", color=teal, alpha=.2)
    b.step(t, diff, where="post", color=teal, lw=2.1,
           label="DAC2 less ordinary current and DAC3")
    key(b)
    panel(c, "3    Compensation voltage", "V / V₀", (-1.22, 1.22), [-1, 0, 1])
    c.step(t, cell.direct, where="post", color=brick, lw=1.9, ls=(0, (4, 3)),
           label="Ideal direct path")
    c.plot(t, cell.v_extra, color=blue, lw=2.3, label="Integrated difference")
    c.scatter(ts, -D * levels(codes), s=44, color=blue, edgecolors="white", zorder=3)
    key(c)
    panel(d, "4    Error at decisions", "% of V₀", (-2.8, 5.3), [-2, 0, 2, 4])
    d.vlines(ts, 0., 100 * late.residual, color=brick, lw=1.8)
    d.scatter(ts, 100 * late.residual, marker="D", s=35, color=brick,
              label="DAC2 edge +0.01 clock", zorder=2)
    d.scatter(ts, 100 * cell.residual, color=blue, edgecolor="white", s=50,
              label="Nominal", zorder=3)
    key(d)
    d.set_xlabel("Time in modulator clocks   /   one clock = 1.5625 ns", labelpad=8)
    fig.text(.095, .022, "Code populations 0–15, previous code 3.  Solid grid lines mark decisions."
             "  The ordinary DAC2 reference stays fixed.", fontsize=9.5, color="#3A536B")
    fig.savefig(path, dpi=190, metadata={"Software": "Matplotlib"})
    plt.close(fig)


if __name__ == "__main__":
    result = experiment()
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "figures").mkdir(exist_ok=True)
    (ROOT / "results/circuit.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    codes = [3, 11, 11, 15, 0, 6, 3]
    q = levels(codes)
    plot(ROOT / "figures/circuit.png", codes, charge(q),
         charge(q, Cell(skew2=TICKS // 100)), I_UNIT, V_UNIT)
