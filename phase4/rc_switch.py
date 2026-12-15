"""Direct E015 switch cross-check from a recorded pre-trip boundary."""
from math import atan2
from pathlib import Path
import csv

import numpy as np

from .rc_core import (D, R0, S, T, Drive, Solver, analog_pins, circuit, forced,
                      plant, probes, sample, simulate)
from .rc_closed import classify, first, level, observe, sampler
from .rc_forced import DEST, rows_to_csv, to_json


def inputs(path):
    with Path(path).open() as f:
        rows = [r for r in csv.DictReader(f)
                if r["segment"] == "e015_trip" and r["policy"] == "E015"]
    if len(rows) != 64 or [int(r["n"]) for r in rows] != list(range(29594, 29658)):
        raise ValueError("expected the 64 consecutive E015 clocks")
    return rows


def gate_source(modes, width):
    old = modes[0]
    lines = [f"Vgate enable 0 PWL(0 {old}"]
    for h, new in enumerate(modes):
        if new != old:
            for f in (0., .005, .495, .5, .505, .995, 1.):
                t = (h/2 + (f-.5)*width)*T
                lines.append(f"+ {t:.17g} {(old+f*(new-old)):.17g}")
        old = new
    return [*lines, "+ )"]


def detector(start, threshold, ron):
    # New count 4 starts a closure. Count 1 may persist until hysteresis
    # releases it. Two disjoint sampling phases prevent a combinational loop.
    return [
        f"Bsen p3x sense I=V(track)*V(p3x,sense)/{ron}",
        f"Csen sense 0 100f IC={start[2]:.17g}",
        "Bnext next 0 V=(V(prior)<.5 ? "
        f"(abs(V(sense))>{threshold} ? 4 : 0) : "
        f"(V(prior)>1.5 ? V(prior)-1 : (abs(V(sense))>{.8*threshold} ? 1 : 0)))",
        "Bset next saved I=V(lag)*V(next,saved)/25", "Cset saved 0 100f IC=0",
        "Ebuf copy 0 saved 0 1",
        "Bprev copy prior I=V(catch)*V(copy,prior)/25", "Cprev prior 0 100f IC=0",
        "Bgate enable 0 V=V(mb)*(V(next)>.5 ? 1 : 0)+(1-V(mb))*(V(saved)>.5 ? 1 : 0)"
    ]


def exercise(trace, auto, solver, ron=.1):
    def column(key):
        return np.array([float(r[key]) for r in trace])

    start = tuple(column(f"x{i}")[0] for i in (1,2,3))
    previous = column("previous")[0]/15
    words = column("word")/15
    count = len(words)
    modes = np.column_stack((column("first_closed"), column("second_closed"))).reshape(-1)
    theta = atan2(column("sine")[0], column("cosine")[0])
    drive = Drive(amplitude=10**(-.4/20), hz=3.68e6, phase=theta)
    if np.max(abs(drive.value(np.arange(count))-column("sine"))) > 1e-9:
        raise ArithmeticError("wrong quadrature or stimulus")
    nodes = [*probes("p"), "a", "b", "enable", "p2zp", "p2zn", "p2p", "p2n"]
    lines = [drive.source(), *analog_pins(), *plant("p", "direct", start)]
    v0 = start[2]-D*previous
    if auto:
        nodes.extend(["q", "held", "sense"])
        lines.extend(sampler(solver.width, count, v0, previous, (), ron))
        lines.extend(detector(start, column("H")[0], ron))
    else:
        lines.extend(forced(words, previous, solver.width))
        lines.extend(gate_source(modes, solver.width))
    for side in ("p", "n"):
        lines.append(f"Bsw{side} p2{side} p2z{side} I=V(enable)*V(p2{side},p2z{side})/{R0/16}")
    end = count+.3
    wave = simulate(circuit(lines, nodes, end, solver), nodes, end)
    n = np.arange(count)
    if auto:
        _, held, j, _ = observe(wave, count, start, previous)
        sensor = sample(wave, ["sense"], n+.25)[:, 0]
        if np.any(j[:-1] != classify(held[:-1])):
            raise ArithmeticError("observed code differs from held flash")
        y = level(j[:-1])
        flash = held[:-1]
    else:
        sensor = np.r_[start[2], sample(wave, ["p3x"], n[1:])[:,0]]
        y = sample(wave, ["a"], n+.75)[:, 0]
        flash = np.r_[v0, sample(wave, ["pv"], n[1:])[:, 0]]
    on = sample(wave, ["enable"], np.arange(.25, count, .5))[:,0]
    if np.max(abs(on-np.round(on))) > 1e-6:
        raise ArithmeticError("unresolved switch")
    edges = np.arange(.5, count+.01, .5)
    states = sample(wave, probes("p")[:3], edges)
    raw = sample(wave, ["p2p","p2n","p2zp","p2zn"], edges)
    charge = (raw[:,0]-raw[:,1]-raw[:,2]+raw[:,3])/S
    expected = np.vstack([np.column_stack([column(f"x{i}_{t}") for t in ("mid","end")])
                          .reshape(-1) for i in (1,2,3)]).T
    err = states-expected
    events = np.flatnonzero(np.diff(np.r_[0., np.round(on)]))
    flags = np.rint(on).astype(int)
    name = "autonomous" if auto else "forced"
    if auto and ron == .01:
        name = "fast_hold"
    case = f"{name}_{solver.step_ps:g}"
    out = []
    for k in range(count):
        row = dict(case=case, n=int(trace[k]["n"]), sensor=sensor[k], flash=flash[k],
                   y=y[k], first_closed=int(flags[2*k]), second_closed=int(flags[2*k+1]))
        for h, tag in ((2*k, "mid"), (2*k+1, "end")):
            row.update(zip((f"x{i}_{tag}" for i in (1,2,3)), states[h]))
            row.update(zip((f"err{i}_{tag}" for i in (1,2,3)), err[h]))
            row["vc2_"+tag]=S*charge[h]
        out.append(row)
    bad_word = first(abs(y-words)>1e-6)
    bad_mode = first(abs(on-modes)>1e-6)
    origin=int(trace[0]['n'])
    over=first(abs(flash)>16/15)
    return out, dict(case=case, first_word_split=None if bad_word is None else bad_word+origin,
                     first_switch_split=None if bad_mode is None else bad_mode/2+origin,
                     switches=(origin+events/2).tolist(), closed_clocks=sum(flags).item()/2,
                     first_excursion=None if over is None else origin+over,
                     max_state_error=float(abs(err).max()),
                     max_sensor_error=float(abs(sensor-column("sensor")).max()),
                     max_flash_error=float(abs(flash-column("flash")).max()),
                     max_capacitor_projection_error=float(abs(charge-states[:,1]).max()))


def switched(path=DEST/"shield_trace.csv"):
    trace = inputs(path)
    rows, summary = [], []
    for auto, ron in ((False,.1), (True,.1), (True,.01)):
        for dt in (.5, .25):
            run, result = exercise(trace, auto, Solver(step_ps=dt), ron)
            print(result, flush=True)
            rows.extend(run)
            summary.append(result)
    rows_to_csv(DEST/"rc_switch.csv", rows)
    to_json(DEST/"rc_switch.json", summary)
    if any(r["first_word_split"] is not None or r["first_switch_split"] is not None
           or r["max_state_error"] >= 1e-5 for r in summary):
        raise SystemExit("switch comparison outside numerical gate")
