"""Adversarial review using locally generated CSVs, circuit KCL and numerical quadrature.

Run python -m phase4.review_circuit from the repository root.
No production model imports, SPICE binaries, compilation or file writes.
"""
import csv
import json
from functools import lru_cache
from math import cos, floor, log10, pi, sin, sqrt
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

RESULTS = Path("results/phase4")
P, Q, R = .6131436144012371, 1.6875583496182172, 2.3212912842376277
W2, D = .023131885315053186, .9614542784091373
T = 1562.5  # ps
W = sqrt(W2)
G2 = D*W*cos(W/2)/sin(W/2)
G3 = D*W*sin(W/2) + G2*cos(W/2)
DIRECT = (Q, R, 0.)
PAIR = (Q+D*W2, R+G2, G3)
WRONG = (*PAIR[:2], -G3)
EDGE = .001/T  # 1 fs in clocks
GATE = 1e-5


def read(name):
    with (RESULTS/name).open(newline="") as f:
        return list(csv.DictReader(f))


def require(ok, problem):
    if not ok:
        raise ArithmeticError(problem)


def compare(actual, expected, context, gate=GATE):
    error = np.max(np.abs(np.asarray(actual, float)-expected))
    require(error < gate, (context, error))
    return float(error)


def level(j):
    require(0 <= j < 16, "illegal word")
    return (2*j-15)/15


def encode(v):
    return level(min(15, max(0, floor(7.5*v)+8)))


@lru_cache(None)
def network(weights, amplifier=None, shunt=0):
    """Linear differential KCL. Outputs are voltages, states are capacitor charges."""
    q, early, copy = weights
    h = np.array([[0., 0., 0.], [P, 0., -W2], [q, 1., 0.]])
    # Rows are receiving stages. Each crossed resistor contributes a positive entry.
    load = np.diag(np.sum(abs(h), axis=0))
    incoming = np.diag(np.sum(abs(h), axis=1) + [1., 0., 0.])
    i = np.eye(3)
    if amplifier:
        db, ghz = amplifier
        gain = 10**(db/20)
        pole = 2*pi*ghz*T*1e-3/sqrt(gain**2-1)
        ratio = 20./T  # 20 ohms / (T / 1 pF)
        inverse = np.linalg.inv(i + ratio*(h+incoming+load+h.T))

    def evaluate(state, u, a, b):
        cap = state[:3]
        drive = np.array([u-a, 0., copy*b-early*a])
        if not amplifier:
            return cap, h@cap + drive - [0., shunt*cap[1], 0.]
        dom = state[3:]
        z = inverse @ (dom-cap-ratio*((h+load)@cap+drive))
        pins = cap+z
        slope = h@pins + incoming@z + drive
        return pins, np.concatenate((slope, -pole*(dom+gain*z)))
    return evaluate


@lru_cache(None)
def transfer(weights, amplifier, shunt, duration, omega):
    """Map an affine DAC segment with a continuous analog sinusoid.

    Integrate basis responses together using adaptive explicit Runge-Kutta.
    Segment time is rescaled to [0,1] even across a sub-fs half-ramp.
    """
    model = network(weights, amplifier, shunt)
    size = 6 if amplifier else 3
    basis = np.eye(size+6)
    x, (u, v, a, b, end_a, end_b) = basis[:size], basis[size:]
    jac = np.column_stack([model(y[:size], y[size], y[size+2], y[size+3])[1]
                           for y in basis])
    core = jac[:, :size]
    first, da, db = jac[:, [size, size+2, size+3]].T[:, :, None]

    def rhs(t, y):
        phase = omega*duration*t
        derivative = (core @ y.reshape(x.shape) + first*(u*cos(phase)+v*sin(phase))
                      + da*(a+t*(end_a-a)) + db*(b+t*(end_b-b)))
        return duration*derivative.ravel()

    result = solve_ivp(rhs, (0., 1.), x.ravel(), method="DOP853", atol=2e-15, rtol=2e-13)
    require(result.success, "segment integration")
    return result.y[:, -1].reshape(x.shape)


def clock(x, before, old, word, weights, u=0., v=0., omega=0., amplifier=None,
          shunt=0, width=EDGE):
    """Return both midpoint and endpoint pin voltages and final charge state."""
    def source(t):
        return u*cos(omega*t)+v*sin(omega*t)

    # Continuation of the old copy, main edge, start of the next copy.
    half = width/2
    edges = ((0., old, (before+old)/2), (half, old, old), (.5-half, old, old),
             (.5, (old+word)/2, old), (.5+half, word, old), (1.-half, word, old),
             (1., word, (old+word)/2)) if width else (
                 (0., old, old), (.5, old, old), (.5, word, old), (1., word, old))
    samples = []
    for (start, a, b), (end, c, d) in zip(edges, edges[1:]):
        if end == start:
            continue
        m = transfer(weights, amplifier, shunt, end-start, omega)
        x = m @ np.r_[x, source(start), v*cos(omega*start)-u*sin(omega*start), a, b, c, d]
        if end in (.5, 1.):
            samples.append(network(weights, amplifier, shunt)(x, source(end), c, d)[0])
    return x, np.array(samples)


def forced():
    gm = {r["case"]: r for r in read("gm_samples.csv") if float(r["sample"]) == 1}
    rc = {r["case"]: r for r in read("rc_forced.csv") if r["n"] == "1"}
    controls = [([gm[f"t{a:02}_{b:02}"]], [rc[f"j{a:02}_j{b:02}"]], level(a), [b])
                for a in range(16) for b in range(16)]
    with Path("phase4/words.csv").open(newline="") as f:
        words = [int(row["j"]) for row in csv.DictReader(f)]
    require(len(words) == 64, "holdout length")
    errors, cross = [], []
    controls.append((read("gm_holdout.csv"), read("rc_unseen.csv"), 0., words))
    for g_rows, r_rows, old, labels in controls:
        before = old
        direct = np.zeros(3)
        pair = np.array([0., (G2-G3)*old, -D*old])
        for n, (g, r, label) in enumerate(zip(g_rows, r_rows, labels, strict=True), 1):
            word = level(label)
            require(int(r["n"]) == float(g["sample"]) == n and int(g["j"]) == label
                    and float(r["previous"]) == old and float(r["word"]) == word
                    and (0. if g["previous_j"] == "idle" else level(int(g["previous_j"]))) == old,
                    ("misaligned history", n))
            pair, _ = clock(pair, before, old, word, PAIR)
            direct, _ = clock(direct, before, old, word, DIRECT)
            summer = direct[2]-D*word
            target = np.r_[pair, direct, pair[2], summer, pair[2]-summer]
            gv = [g[k] for k in ("x1", "x2_pair", "x3_pair", "x1", "x2_direct", "x3_direct",
                                 "x3_pair", "summer", "pair_minus_direct")]
            rv = [r[k] for k in ("pair_x1", "pair_x2", "pair_x3", "direct_x1", "direct_x2",
                                 "direct_x3", "pair_flash", "direct_flash", "pair_minus_direct")]
            errors.append([compare(z, target, (n, label)) for z in (gv, rv)])
            cross.append(compare(gv, np.array(rv, float), n))
            before, old = old, word
    print("256 transitions + 64 held-out clocks, worst gm, RC and cross",
          *np.max(errors, axis=0), max(cross[-64:]))

    # A unit analog step survives cancellation. Hold the code pattern fixed.
    signal = D*(1.-cos(W))
    for row in (gm["analog"], rc["analog"]):
        compare(float(row["pair_minus_direct"]), signal, "analog step limit")
    x, _ = clock(np.zeros(3), 0., 0., 1., PAIR, width=20/T)
    observed, _ = clock(x, 0., 1., -1., PAIR, width=20/T)
    nominal, _ = clock(x, 0., 1., -1., PAIR, width=0.)
    defect = observed[2]-nominal[2]
    wide = next(r for r in read("gm_samples.csv") if r["case"] == "wide" and float(r["sample"]) == 2)
    compare(float(wide["d3"]), defect, "20 ps reversal")
    require(defect < -.004, "missing wide-ramp failure")
    print("analog limit and 20 ps clock-2 defect", signal, defect)

    for file, key, pattern in [("gm_samples.csv", "x3_pair", [1., 1., 1.]),
                               ("rc_forced.csv", "pair_flash", [1., -1., 1.])]:
        rows = [r for r in read(file) if r["case"] == "reverse"]
        tuned = broken = np.zeros(3)
        before = old = 0.
        delta = []
        for row, y in zip(rows, pattern, strict=True):
            tuned, _ = clock(tuned, before, old, y, PAIR)
            broken, _ = clock(broken, before, old, y, WRONG)
            compare(float(row[key]), broken[2], "sign reversal")
            delta.append(float(row[key])-float(tuned[2]))
            before, old = old, y
        require(abs(delta[0]) < GATE and delta[1] < -3.8, "misplaced sign fault")
        print(file, "reverse minus tuned at clocks 1,2", delta[:2])


def finite():
    db = 60.
    ghz = 2.
    um = 10**(-.2)
    err = []
    for r in read("rc_settling.csv"):
        if r["model"] != "finite":
            continue
        dc, amp, mhz, code = {"small": (.02, 0., 0., 0.), "large": (1., 0., 0., 0.),
                              "tone4": (0., um, 4., 0.), "tone16": (0., um, 16., 0.),
                              "blocker620": (0., 1., 620., 0.), "dac": (0., 0., 0., 1.)}[r["case"]]
        _, pred = clock(np.zeros(6), 0., 0., code, PAIR, dc, amp, 2*pi*mhz/640,
                        (float(r["db"]), float(r["ghz"])))
        index = int(2*float(r["t_ps"])/T)-1
        err.append(compare([r[k] for k in ("x1", "x2", "x3")], pred[index], r["case"]))
    require(len(err) == 216, "linear finite grid")
    print("finite grid", len(err), "peak", max(err))
    # The startup rows describe imposed capacitor states. Recover pin voltages.
    for history in (16, 32):
        case = f"window_finite_{history}"
        start = next(row for row in read("rc_closed.csv") if row["case"] == case)
        require(start["kind"] == "warm", "forced initialization scored")
        cap = np.array([float(start[k]) for k in ("x1", "x2", "x3")])
        h = float(start["previous"])
        pins, _ = network(PAIR, (db, ghz))(np.r_[cap, cap], float(start["u"]), h, h)
        print(case, "initial pin minus capacitor x2", pins[1]-cap[1])
    r = next(row for row in read("rc_closed.csv") if row["case"] == "finite_4" and row["n"] == "1")
    omega = 2*pi*4/640
    x, y = clock(np.zeros(6), 0., 0., 1/15, PAIR, 0., um, omega, (db, ghz))
    _, ideal = clock(np.zeros(3), 0., 0., 1/15, PAIR, 0., um, omega)
    # Keep internal capacitor charges fixed and remove the half-copy at the output.
    pre = network(PAIR, (db, ghz))(x, um*sin(omega), 1/15, 0.)[0][2]
    compare([r[k] for k in ("x1", "x2", "x3")], y[1], "first finite boundary")
    require(ideal[1, 2] < -2/15 < min(pre, y[1, 2], float(r["flash"]))
            and int(r["j"]) == 7 and int(r["ideal_j"]) == 6, "first decision split")
    print("clock 1 ideal, finite midpoint, finite pre-copy, held", ideal[1, 2], y[1, 2],
          pre, r["flash"])


def charges():
    """Integrate each switched waveform numerically, splitting all corners."""
    nodes, weights = np.polynomial.legendre.leggauss(32)
    history = [0., 1., -1., 1., 1.]
    a = T/4
    for file, scale, count in (("gm_pulses.csv", 1., 90), ("rc_charge.csv", .064, 48)):
        errors, times = [], []
        rows = read(file)
        require(len(rows) == count, file)
        for r in rows:
            k = int(r["dac"][-1])
            command = scale*(-1., -R-G2, G3)[k-1]  # mA toward positive slope
            if "case" in r:
                base = r["case"].removesuffix("_fine")
                width = .001 if base == "pulse" else 20.
                n = int(r["n"])
            else:
                base = "rc"
                width = float(r["edge_fs"])/1000
                n = int(float(r["midpoint_T"])-(.5 if k < 3 else 1.))
                require([float(r["previous"]), float(r["new"])] == history[n:n+2], file)
            shift = {"advance": -2., "delay": 2.}.get(base, 0.) if k == 3 else 0.
            pole = base == "pole" and k == 3

            def response(t):
                t = np.maximum(t, 0.)
                if not pole:
                    return np.minimum(t/width, 1.)
                # Convolution of the linear command with a 40 ps pole.
                def primitive(z):
                    return z + 40*np.expm1(-z/40)
                return (primitive(t)-primitive(np.maximum(t-width, 0.)))/width

            def current(t):
                return command*sum((history[i+1]-history[i])*response(
                    t+(n-i)*T-shift+width/2) for i in range(n+1))

            start = current(-a)
            breaks = [-a, shift-width/2, shift+width/2, a]
            q = moment = 0.
            for lo, hi in zip(breaks, breaks[1:]):
                t = (hi+lo)/2 + nodes*(hi-lo)/2
                z = weights*(hi-lo)/2*(current(t)-start)
                q += z.sum()
                moment += z@t
            target = [q+2*a*start, q]
            actual = [r["total_fC"], r["incremental_fC"]]
            if "tail_fC" in r:
                target.append(a*(weights@(current(a*(2+nodes))-command*history[n+1])))
                actual.append(r["tail_fC"])
            errors.append(compare(actual, np.array(target), (file, n, k)))
            if n == 3:
                require(r["centroid_ps"] == "" and abs(q) < 1e-9, "hold centroid")
            else:
                times.append(compare(float(r["centroid_ps"]), moment/q, "centroid", 1e-4))
        print(file, "windows, centroids, peak fC and ps", count, len(times), max(errors), max(times))


def switch():
    """Synthesize decisions and dwell from just one initial boundary."""
    trace = [r for r in read("shield_trace.csv")
             if r["segment"] == "e015_trip" and r["policy"] == "E015"]
    initial = trace[0]
    require(len(trace) == 64 and int(initial["n"]) == 29594 and float(initial["H"]) == 4.179,
            "wrong E015 boundary")
    x = np.array([float(initial[k]) for k in ("x1", "x2", "x3")])
    old = int(initial["previous"])/15
    u, v = float(initial["sine"]), float(initial["cosine"])
    omega = 2*pi*3.68/640
    archive = read("rc_switch.csv")
    cases = {f"{name}_{step}" for name in ("forced", "autonomous", "fast_hold")
             for step in ("0.5", "0.25")}
    by_key = {(r["case"], int(r["n"])): r for r in archive}
    require(len(archive) == len(by_key) == len(cases)*len(trace), "duplicate switch rows")
    opened = True
    trips, mismatch, errors, cap = [], [], [], []
    wrong_sensor = []
    total = 0
    for i, reference in enumerate(trace):
        n = 29594+i
        flash = x[2]-D*old
        word = encode(flash)
        if opened:
            if abs(flash) > 4.179:
                wrong_sensor.append(n)
            if abs(x[2]) > 4.179:
                opened = False
                trips.append(n)
        elif n >= trips[-1]+4 and abs(x[2]) <= .8*4.179:
            opened = True
        on = int(not opened)
        total += on
        x, halves = clock(x, old, old, word, DIRECT, u, v, omega,
                          shunt=16*on, width=0.)
        u, v = u*cos(omega)+v*sin(omega), v*cos(omega)-u*sin(omega)
        old = word
        require(int(reference["n"]) == n and int(reference["word"])/15 == word and
                int(reference["first_closed"]) == int(reference["second_closed"]) == on, n)
        keys = [f"x{j}_{side}" for side in ("mid", "end") for j in (1, 2, 3)]
        mismatch.append(compare([reference[k] for k in keys], halves.ravel(), n))
        for name in sorted(cases):
            row = by_key[name, n]
            require(abs(float(row["y"])-word) < 1e-12 and int(row["first_closed"]) ==
                    int(row["second_closed"]) == on, (name, n))
            if not name.startswith("forced"):
                signal = abs(float(row["sensor"]))
                if n in trips:
                    require(signal > 4.179, (name, n, "false trip"))
                if not on:
                    require(signal <= 4.179, (name, n, "missed trip"))
                if trips and n >= trips[-1]+4 and on:
                    require(signal > .8*4.179, (name, n, "missed release"))
                require(encode(float(row["flash"])) == word, (name, n, "illegal word"))
            errors.append(compare([row[k] for k in keys], halves.ravel(), (name, n)))
            cap.append(compare([row["vc2_mid"], row["vc2_end"]],
                               .1*np.array([row["x2_mid"], row["x2_end"]], float),
                               (name, n, "capacitor"), 1e-12))
    require(trips == [29610, 29616, 29627, 29633] and total == 17, "dwell")
    require(not wrong_sensor or wrong_sensor[0] > trips[0], "wrong sensor indistinguishable")
    print("E015 trips", trips, "peak trace, deck, capacitor (V)", max(mismatch), max(errors), max(cap))


def folding():
    """Integrate sine waves over individual half clocks before adding powers."""
    phases = np.random.default_rng(6402121).uniform(0., 2*pi, (2, 5))
    result = json.loads((RESULTS/"folding.json").read_text())
    x, w = np.polynomial.legendre.leggauss(16)
    traces = []
    for group in range(2):
        z = np.zeros(160)
        for half in range(2):
            t = np.arange(160)[:, None] + .5*half + .25*(1+x)
            for k, phase in enumerate(phases[group], 1):
                f = (640-4*k) if group else 4*k
                z += (-1)**half * .05*(np.sin(2*pi*f*t/640+phase) @ w)
        traces.append(z)
    coupling = 2*np.mean(traces[0]*traces[1])
    compare(result["cross_power"], coupling, "coherent image cross term", 1e-12)
    errors = []
    for name, y in zip(("base", "image", "joint"), [*traces, sum(traces)], strict=True):
        calculated = np.mean(y*y)
        compare(result[name]["predicted"], calculated, name, 1e-12)
        require(len(result[name]["runs"]) == 3, name)
        for entry in result[name]["runs"]:
            db = 10*log10(entry["observed"]/calculated)
            compare(entry["difference_dB"], db, name, 1e-9)
            errors.append(abs(db))
    require(max(errors) < .2, "folded power")
    print("folding peak dB error and coherent cross term", max(errors), coupling)


def timing():
    """One raw record, explicit chronological events with three jitter processes."""
    n, warm = 32768, 4096
    length = n+warm
    seed = 6402200
    a = np.random.default_rng(seed).standard_normal((3, length))
    a -= a[:, warm:].mean(axis=1)[:, None]
    a *= (.4/T)/a[:, warm:].std(axis=1)[:, None]
    main, copy, sample = a
    copy[0] = sample[0] = 0.
    events = np.column_stack((np.minimum(copy, sample), np.maximum(copy, sample), .5+main))
    # Use local durations to avoid subtracting two large absolute times.
    duration = np.diff(np.r_[0., events.ravel()])
    duration[3::3] += 1.
    require(np.min(duration) >= 0 and np.max(duration) < .51, "timing envelope")
    omega = 2*pi/160
    # States x1,x2,x3, main, copy, sine, cosine. Both holds change in place.
    generator = np.zeros((7, 7))
    generator[0, [3, 5]] = [-1., 1.]
    generator[1, [0, 2]] = [P, -W2]
    generator[2, :5] = [PAIR[0], 1., 0., -PAIR[1], G3]
    generator[5, 6], generator[6, 5] = omega, -omega
    powers = [np.eye(7)]
    for k in range(1, 15):
        powers.append(powers[-1]@generator/k)
    maps = (np.vander(duration, len(powers), increasing=True)
            @ np.array(powers).reshape(len(powers), -1)).reshape(length, 3, 7, 7)
    x = np.array([0.]*6+[10**(-.2)])
    words = []
    for i, (first, second, last) in enumerate(maps):
        x = first@x
        if copy[i] <= sample[i]:
            x[4] = x[3]
            x = second@x
            word = encode(x[2])
        else:
            word = encode(x[2])
            x = second@x
            x[4] = x[3]
        x = last@x
        x[3] = word
        words.append(word)
    codes = np.array(words[warm:])
    power = abs(np.fft.rfft(np.kaiser(n, 17)*(codes-codes.mean())))**2
    bins = np.arange(7, n//32+1)
    carrier = abs(bins-round(n/160)) <= 6
    sndr = 10*log10(sum(power[bins[carrier]])/sum(power[bins[~carrier]]))
    row, = [r for r in read("timing.csv") if int(r["seed"]) == seed and
            r["phase_quarters"] == "0" and r["path"] == "independent" and
            r["frequency_hz"] == "4000000"]
    require(row["stop"] == "0" and int(row["clocks"]) == length, "timing guard")
    print("timing 4 MHz independent edges calculated vs archive, dB", sndr, row["sndr_db"])
    compare(float(row["sndr_db"]), sndr, "raw timing SNDR", 1e-6)


if __name__ == '__main__':
    from .records import need
    need('circuit')
    forced()
    charges()
    finite()
    switch()
    folding()
    timing()
