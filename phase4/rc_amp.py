"""Finite amplifier sensitivity study. These macromodel parameters are assumed."""
from dataclasses import dataclass
from math import sqrt, pi

import numpy as np

from .rc_core import (C, CM, D, P, Q, R0, S, T, W2, Drive, Solver, analog_pins,
                      circuit, forced, plant, probes, response, sample, simulate)
from .rc_forced import DEST, rows_to_csv


@dataclass(frozen=True)
class Amplifier:
    db: float = 60.
    ghz: float = 2.
    ro: float = 20.
    slew: float = 0.             # 0 means no limit, else differential V/ns
    clip: float = 0.             # 0 means no limit, else differential V
    servo: float = 9.           # common-mode DC loop gain
    pole_cm: float = 200e6

    @property
    def gain(self):
        return 10**(self.db/20)

    @property
    def fc(self):
        return self.ghz * 1e9 / sqrt((self.gain-1)*(self.gain+1))

    def __call__(self, name, initial):
        # Differential state at a dominant pole. Static and finite pole
        # options use the same closed common-mode servo and output buffers.
        a = name
        lines = []
        if self.ghz:
            g = 2*pi*self.fc*C
            current = f"({self.gain*g:.17g}*V({a}zn,{a}zp))"
            if self.slew:
                lim = self.slew * 1e9 * C
                current = f"max({-lim},min({lim},{current}))"
            lines += [f"B{a}d 0 {a}dom I={current}",
                      f"C{a}d {a}dom 0 {C} IC={initial*S:.17g}",
                      f"R{a}d {a}dom 0 {1/g:.17g}"]
        else:
            lines.append(f"E{a}d {a}dom 0 {a}zn {a}zp {self.gain:.17g}")
        state = f"V({a}dom)"
        if self.clip:
            state = f"max({-self.clip},min({self.clip},{state}))"
        # The CM servo senses both loaded pins.
        gcm = 2*pi*self.pole_cm*C
        lines += [f"B{a}cm 0 {a}cm I={self.servo*gcm:.17g}*"
                  f"(V(cm)-(V({a}p)+V({a}n))/2)",
                  f"R{a}cm {a}cm 0 {1/gcm:.17g}",
                  f"C{a}cm {a}cm 0 {C} IC=0"]
        for side, sign in (("p", "+"), ("n", "-")):
            node = a+side
            pin = node + ("buf" if self.ro else "")
            lines.append(f"B{node} {pin} cm V=V({a}cm){sign}0.5*{state}")
            if self.ro:
                lines.append(f"R{node} {pin} {node} {self.ro:.17g}")
        return lines


def replay(words, drive, solver, amp, start=(0., 0., 0.), previous=0., extra=()):
    end = len(words)+.01
    lines = [drive.source(), *analog_pins(), *forced(words, previous, solver.width),
             *plant("p", "pair", start, amp)]
    nodes = [*probes("p"), *extra]
    return simulate(circuit(lines, nodes, end, solver), nodes, end)


# Open loop fixtures clamp the following virtual grounds. Closed-loop
# experiments use the actual capacitor feedback and interstage loads.
LOADS = (R0/(P+Q+D*W2), R0, R0/W2)


def fixture(a, amp, load):
    out = amp(a, 0.)
    for side in ("p", "n"):
        out.extend([f"R{a}l{side} {a}{side} cm {load:.17g}",
                    f"C{a}l{side} {a}{side} cm {C:.17g}"])
    return out


def ac(amp, load):
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from subprocess import run

    deck = "\n".join([
        "Loaded differential small-signal fixture", f"Vcm cm 0 {CM}",
        *fixture("m", amp, load), *fixture("t", amp, load),
        "Vmz mzn cm DC 0 AC 1", "Vmp mzp cm 0",
        "Vtz tzn cm 0", "Vtp tzp cm 0", "Itest tn tp DC 0 AC .5",
        ".control", "set wr_singlescale", "set numdgt=16",
        "ac dec 120 10 1e11", "wrdata out v(mp,mn) v(tp,tn)", "quit",
        ".endc", ".end", ""])
    with TemporaryDirectory() as tmp:
        Path(tmp, "amp.cir").write_text(deck)
        run(["ngspice", "-n", "-b", "amp.cir"], cwd=tmp, check=True,
            capture_output=True, timeout=30)
        f, re, im, rz, iz = np.loadtxt(Path(tmp, "out")).T

    h = re+1j*im
    # The loaded transfer has two real poles. Extract their frequencies
    # from its complex inverse and check against the full sweep.
    z = 1/h
    dc = 1/z[0].real
    i = np.argmin(abs(f-1e8))
    a = z[i].imag*dc/f[i]
    b = (1-z[i].real*dc)/f[i]**2
    poles = np.sort(1/np.roots([1., -a, b]))
    zload = 1./(1/load+1/amp.ro)
    model = amp.gain*zload/amp.ro / ((1+1j*f/amp.fc)*(1+2j*pi*f*zload*C))
    err = max(abs((h-model)/model))
    mag = np.log(abs(h))
    fc = np.exp(np.interp(0., mag[::-1], np.log(f[::-1])))
    pm = 180 + np.interp(0., mag[::-1], np.angle(h, deg=True)[::-1])
    if (err > 1e-6 or abs(rz[0]-zload) > 1e-4 or
            np.max(np.abs(poles/[amp.fc, 1/(2*pi*zload*C)]-1)) > 1e-5):
        raise ArithmeticError("loaded amplifier does not fit assumed poles")
    return dict(gain_db=20*np.log10(dc), pole1_hz=poles[0], pole2_hz=poles[1],
                unity_hz=fc, pm_deg=pm, loaded_rout_ohm=rz[0],
                rout_ohm=1/(1/rz[0]-1/load), max_rel_error=err)


def large_signal(amp, load, dt):
    from dataclasses import replace
    limited = replace(amp, slew=.35, clip=.8)
    lines = [f"Vcm cm 0 {CM}", *fixture("m", limited, load), *fixture("t", amp, load),
             "Vtest mzn cm PWL(0 0 .5n 0 .501n .1)", "Vmp mzp cm 0",
             "Vtz tzn cm 0", "Vtp tzp cm 0",
             "Iloadp cm tp PWL(0 0 .5n 0 .501n 100u 2.5n 100u 2.501n 0)",
             "Iloadn cm tn PWL(0 0 .5n 0 .501n 100u 2.5n 100u 2.501n 0)"]
    nodes = ["mp", "mn", "tp", "tn"]
    end = 5e-9/T
    times, v = simulate(circuit(lines, nodes, end, Solver(step_ps=dt)), nodes, end)
    ns = times*T*1e9
    differential = v["mp"]-v["mn"]
    d1, d2 = np.interp([1., 2.], ns, differential)
    common = (v["tp"]+v["tn"])/2-CM
    peak = max(abs(common))
    above = np.flatnonzero((ns>=2.501) & (np.abs(common) > .01*peak))
    if len(above) == 0 or above[-1]+1 == len(ns):
        raise ArithmeticError("unresolved CM recovery")
    return dict(slew_v_ns=d2-d1, peak_differential_v=max(abs(differential)),
                peak_cm_v=peak, cm_recovered_ps=(ns[above[-1]+1]-2.501)*1e3)


def stage_errors(label, amp, step_ps):
    fixtures = [("small", Drive(dc=.02), 0.), ("large", Drive(dc=1.), 0.),
                ("tone4", Drive(amplitude=10**(-4/20)), 0.),
                ("tone16", Drive(amplitude=10**(-4/20), hz=16e6), 0.),
                ("blocker620", Drive(amplitude=1., hz=620e6), 0.),
                ("dac", Drive(), 1.)]
    solver = Solver(step_ps=step_ps)
    times = np.array([.5, 1.])
    for case, drive, y in fixtures:
        wave = replay([y], drive, solver, amp, extra=["p1dom", "p2dom", "p3dom"])
        actual = sample(wave, probes("p")[:3], times)
        target = response(times, [y], solver.width, 0., drive, "pair", (0.,0.,0.))
        for n, t in enumerate(times):
            err = actual[n] - target[n, :3]
            yield dict(model=label, db=amp.db, ghz=amp.ghz, ro=amp.ro, case=case,
                       max_ps=step_ps, t_ps=t*T*1e12, x1=actual[n, 0],
                       x2=actual[n, 1], x3=actual[n, 2],
                       err1=err[0], err2=err[1], err3=err[2])


def amplifiers():
    ac_rows, errors = [], []
    for db in (40., 60., 80.):
        for ghz in (1., 2., 4.):
            amp = Amplifier(db=db, ghz=ghz)
            for i, load in enumerate(LOADS, 1):
                row = dict(db=db, ghz=ghz, stage=i, load_ohm=load, **ac(amp, load))
                tr = large_signal(amp, load, .5)
                fine = large_signal(amp, load, .25)
                ac_rows.append(dict(**row, **tr, **{"fine_"+k:v for k,v in fine.items()}))
            for dt in (1., .5):
                errors.extend(stage_errors("finite", amp, dt))
    for label, amp in (("gain", Amplifier(ghz=0., ro=0.)), ("pole", Amplifier(ro=0.)),
                       ("slew", Amplifier(slew=.35)), ("clip", Amplifier(slew=.35, clip=.8))):
        for dt in (1., .5):
            errors.extend(stage_errors(label, amp, dt))
    rows_to_csv(DEST/"rc_amplifier.csv", ac_rows)
    rows_to_csv(DEST/"rc_settling.csv", errors)
    print(f"Loaded sweeps {len(ac_rows)}, endpoint observations {len(errors)}")
