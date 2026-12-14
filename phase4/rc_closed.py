"""Autonomous differential active-RC loop. Only the clock and input are prescribed."""
import numpy as np

from .rc_core import (T, Drive, Solver, analog_pins, background, circuit, gains,
                      ideal, plant, preload, probes, ramps, sample, simulate)
from .rc_forced import DEST, rows_to_csv, to_json


def level(j):
    return (2*j-15)/15


def classify(x):
    return np.clip(np.floor(7.5*x + 8.), 0., 15.).astype(int)


def hold_clock(name, rise, fall, count):
    # Absolute PWL knots, with distinct release and midpoint events.
    # Coincident clock edges caused duplicate timestamps in long trials.
    lines = [f"V{name} {name} 0 PWL(0 0"]
    for n in range(count+1):
        a, b = (n+rise)*T, (n+fall)*T
        lines.append(f"+ {a:.17g} 0 {a+1e-15:.17g} 1 {b-1e-15:.17g} 1 {b:.17g} 0")
    return [*lines, "+ )"]


def weight(name, lag, width, count):
    # Interpolate between successive holds only during the selected DAC edge.
    # Drop back to the other hold when both carry the same label.
    lines = [f"V{name} {name} 0 PWL(0 0"]
    for n in range(count):
        for f in (0., .005, .495, .5, .505, .995, 1.):
            lines.append(f"+ {(n + lag + width*(f-.5))*T:.17g} {f:.17g}")
        lines.append(f"+ {(n+lag+.30)*T:.17g} 1 {(n+lag+.32)*T:.17g} 0")
    lines.append("+ )")
    return lines


def sampler(width, count, x3, previous, prefix, ron):
    lines = [
        *hold_clock("track", .96, 1.-2e-15/T, count),
        *hold_clock("catch", .62, .7, count),
        *hold_clock("lag", .1, .2, count),
        f"Bh pv held I=V(track)*V(pv,held)/{ron}", f"Ch held 0 100f IC={x3:.17g}",
        "Br q r I=V(catch)*V(q,r)/25", f"Cr r 0 100f IC={previous:.17g}",
        "Et t 0 r 0 1", "Bs t s I=V(lag)*V(t,s)/25", f"Cs s 0 100f IC={previous:.17g}",
        *weight("ma", .5, width, count), *weight("mb", 1., width, count),
        "Ba a 0 V=V(ma)*V(q)+(1-V(ma))*V(r)",
        "Bb b 0 V=V(mb)*V(r)+(1-V(mb))*V(s)",
        "Bflash raw 0 V=(2*max(0,min(15,floor(7.5*V(held)+8)))-15)/15",
    ]
    if len(prefix):
        lines.append(f"Vinit init 0 PWL(0 {prefix[0]:.17g}")
        for n, v in enumerate(prefix[1:], 1):
            lines.append(f"+ {(n-.01)*T:.17g} {prefix[n-1]:.17g} {n*T:.17g} {v:.17g}")
        lines += ["+ )", f"Ven en 0 PWL(0 0 {(len(prefix)-.1)*T:.17g} 0 "
                  f"{(len(prefix)-.05)*T:.17g} 1)",
                  "Bq q 0 V=V(en)*V(raw)+(1-V(en))*V(init)"]
    else:
        lines.append("Eq q 0 raw 0 1")
    return lines


def auto_deck(count, drive, solver, amp=ideal, start=(0., 0., 0.),
              previous=0., prefix=(), ron=.1, extra=()):
    nodes = [*probes("p"), "a", "b", "q", "held", *extra]
    end = count + .3
    lines = [drive.source(), *analog_pins(), *plant("p", "pair", start, amp),
             *sampler(solver.width, count, start[2], previous, prefix, ron)]
    return circuit(lines, nodes, end, solver), nodes, end


def observe(wave, count, start, previous):
    n = np.arange(count+1)
    states = np.vstack([start, sample(wave, probes("p")[:3], n[1:])])
    held, word = sample(wave, ["held", "q"], n+.25).T
    j = np.rint(7.5*(word+1)).astype(int)
    if not np.isin(j, np.arange(16)).all() or np.max(np.abs(word-level(j))) > 1e-8:
        raise ArithmeticError("word not on code grid")
    # Test the actual analog DAC plateaus, including the idle start.
    a, b = sample(wave, ["a", "b"], n[:-1]+.75).T
    old = np.r_[previous, level(j[:-1])]
    err = max(np.max(abs(a-level(j[:-1]))), np.max(abs(b-old[:-1])))
    if err > 1e-6:
        raise ArithmeticError(f"hold history incorrect ({err})")
    return states, held, j, old


def nominal(count, drive, width=0., start=(0.,0.,0.), previous=0.):
    """Autonomous convolution. Compute each next code from its own previous codes."""
    q, early, late = gains("pair")
    n = np.arange(count+1)
    base = background(n, start, previous, drive, "pair")
    gain = ramps(n-.5, width, -1., -early, q) + ramps(n-1., width, 0., late, q)
    words = np.zeros(count+1, dtype=int)
    old = previous
    for i in n:
        words[i] = classify(base[i, 2])
        y = level(words[i])
        base[i+1:] += (y-old)*gain[1:count-i+1]
        old = y
    return base, words


def increments(states, drive, j, previous):
    """Reset the nominal step-edge E1 flow at every measured boundary."""
    from .rc_core import step
    q, e, l = gains("pair")
    M = np.vstack([background(np.array([1.]), row, 0., Drive(), "pair")
                   for row in np.eye(3)])
    u = background(np.arange(len(states)), (0., 0., 0.), 0., drive, "pair")
    y = level(j[:-1])
    a = previous[:-1]
    pred = ((states[:-1]-u[:-1]) @ M + u[1:]
            + a[:, None]*step(1., -1., l-e, q)
            + (y-a)[:, None]*step(.5, -1., -e, q))
    return states[1:] - pred


def first(where):
    found = np.flatnonzero(where)
    return int(found[0]) if len(found) else None


def record(case, count, drive, amp, solver, start=(0.,0.,0.), previous=0.,
           prefix=(), offset=0):
    from .rc_amp import replay
    wave = simulate(*auto_deck(count, drive, solver, amp, start, previous, prefix))
    states, held, j, prior = observe(wave, count, start, previous)
    x_ref, j_ref = nominal(count, drive, start=start, previous=previous)
    if len(prefix) and not np.array_equal(level(j[:len(prefix)]), prefix):
        raise ArithmeticError("bad forced prefix")
    if len(prefix) and not np.array_equal(j[:len(prefix)], j_ref[:len(prefix)]):
        raise ArithmeticError("unexpected nominal warm-up path")
    guard = first(np.max(np.abs(states), axis=1) > 32.)
    nmax = count if guard is None else guard
    active = slice(len(prefix), nmax)
    d = increments(states, drive, j, prior)
    mismatch = first(j[active] != j_ref[active])
    params = dict(case=case, count=count, offset=offset, forced_prefix=len(prefix),
                  max_step_ps=solver.step_ps, edge_fs=solver.edge_fs,
                  guard=None if guard is None else guard+offset,
                  first_split=None, first_excursion=None, termination="guard" if guard else "end")
    excursion = first(np.abs(held[active]) > 16/15)
    if excursion is not None:
        params["first_excursion"] = len(prefix)+excursion+offset
    if mismatch is not None:
        m = len(prefix)+mismatch
        if m == 0:
            raise ArithmeticError("reset mismatch")
        forced_wave = replay(level(j[:m]), drive, solver, amp, start, previous)
        forced_x3 = sample(forced_wave, ["p3x"], [m])[0, 0]
        nearest = np.clip(np.rint(7.5*held[m]), -7, 7)/7.5
        params.update(first_split=m+offset, nominal_j=int(j_ref[m]), observed_j=int(j[m]),
                      cut_nearest_observed=float(nearest), nominal_x3=x_ref[m, 2],
                      measured_x3=states[m, 2], held=held[m], forced_x3=forced_x3,
                      repeat_error=forced_x3-states[m, 2])
    eq = classify(held)
    if np.any(eq[active] != j[active]):
        raise ArithmeticError("autonomous word inconsistent with held sample")
    cuts = np.arange(-7, 8)/7.5
    clearance = np.min(np.abs(held[:, None]-cuts), axis=1)
    params.update(max_abs_b=np.max(np.abs((held-states[:, 2])[active])),
                  max_abs_d=np.max(np.abs(d[active])),
                  min_gap_after_reset=np.min(clearance[max(len(prefix), 1):nmax]))
    rows = []
    for i in range(nmax+1):
        kind = "warm" if i < len(prefix) else "auto" if i < nmax else "terminal"
        row = dict(case=case, n=i+offset, x1=states[i,0], x2=states[i,1], x3=states[i,2],
                   flash=held[i], j=int(j[i]), u=drive.value(i), previous=prior[i],
                   kind=kind, ideal_j=int(j_ref[i]), ideal_x3=x_ref[i,2],
                   b=held[i]-states[i,2], gap=clearance[i],
                   d1="", d2="", d3="")
        if i < nmax:
            row.update(zip(("d1","d2","d3"), d[i]))
        rows.append(row)
    return rows, params


def cases():
    from .rc_amp import Amplifier
    four = Drive(amplitude=10**(-4/20))
    sixteen = Drive(amplitude=10**(-4/20), hz=16e6)
    finite = Amplifier()
    for title, amp, drive in [("ideal_4", ideal, four), ("finite_4", finite, four),
                              ("ideal_zero", ideal, Drive()), ("ideal_16", ideal, sixteen),
                              ("gain_4", Amplifier(ghz=0., ro=0.), four),
                              ("pole_4", Amplifier(ro=0.), four),
                              ("finite_16", finite, sixteen)]:
        yield title, 256, drive, amp, {}
    yield "positive_4", 256, four, ideal, dict(previous=1/15, start=preload("pair", 1/15))
    # Second crest at n=120. Compare identical scored clocks 88..151, after
    # either 16 or 32 previous words from the same idle-start ideal trajectory.
    overload = Drive(amplitude=.97)
    x, j = nominal(152, overload)
    for mode, model in (("ideal", ideal), ("finite", finite)):
        for history in (16, 32):
            k = 88-history
            drive = Drive(amplitude=.97, phase=k*2*np.pi/160)
            yield f"window_{mode}_{history}", history+64, drive, model, dict(
                offset=k, previous=level(j[k-1]), start=x[k], prefix=level(j[k:88]))


def validate(info):
    """Regression witnesses, including a case where model transfer must fail."""
    name = info["case"]
    if info["termination"] != "end":
        raise ArithmeticError(f"{name}: guard crossed")
    if (name.startswith("ideal") or name in ("positive_4", "window_ideal_16",
                                            "window_ideal_32")) and info["first_split"] is not None:
        raise ArithmeticError(f"{name}: ideal controls split")
    if name == "ideal_4" and (info["max_abs_b"] > .001 or info["max_abs_d"] > .004):
        raise ArithmeticError("cold ideal 4 MHz exceeded the proposed budgets")
    if name == "finite_4":
        if (info["first_split"] != 1 or info["nominal_j"] != 6 or info["observed_j"] != 7
                or info["max_abs_d"] <= .004 or abs(info["repeat_error"]) > 1e-5):
            raise ArithmeticError("finite 4 MHz witness changed")


def closed():
    rows, fine, stats = [], [], []
    for name, count, drive, amp, kwargs in cases():
        pair = []
        for step, traces in ((2., rows), (1., fine)):
            data, info = record(name, count, drive, amp, Solver(step_ps=step), **kwargs)
            traces.extend(data)
            pair.append((data, info))
        a, b = pair[0][0], pair[1][0]
        n = min(len(a), len(b))-1
        idx = first(np.array([a[k]["j"] != b[k]["j"] for k in range(n)]))
        stop = idx+1 if idx is not None else n+1
        variation = max(abs(a[k]["flash"]-b[k]["flash"]) for k in range(stop))
        stats.append(dict(case=name, normal=pair[0][1], refined=pair[1][1],
                          max_flash_change_through_common_prefix=variation,
                          first_resolution_split=None if idx is None else a[idx]["n"]))
        print(name, "first split", pair[0][1]["first_split"], "resolution split", idx,
              "peak d", pair[0][1]["max_abs_d"], flush=True)
    rows_to_csv(DEST/"rc_closed.csv", rows)
    rows_to_csv(DEST/"rc_closed_refine.csv", fine)
    to_json(DEST/"rc_closed.json", stats)
    for item in stats:
        validate(item["normal"])
        validate(item["refined"])
        if item["first_resolution_split"] is not None:
            raise ArithmeticError(f"{item['case']}: solver-resolution split")
