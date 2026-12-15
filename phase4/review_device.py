"""Independent review of signed branch moments, synthetic trim and 16 MHz histories.

The default path reads only the two locally generated JSON files. The optional --traces
path uses the external NPZ files emitted by the manual transistor run.
"""
import argparse
from collections import Counter
from fractions import Fraction
import json
import math
from pathlib import Path

import mpmath as mp
import numpy as np

# Decimal E1 generator in the public experiment specification.
E1 = ("0.6131436144012371", "1.6875583496182172", "2.3212912842376277",
      "0.023131885315053186", "0.9614542784091373")
T = 1e6 / 640  # ps
H = T / 4
_, _, R, W2, D = map(float, E1)
W = math.sqrt(W2)
# Match a half-clock rotation. The extra DAC2 gain cancels the cosine
# projection of DAC3, the sine projection supplies D.
G3 = D * W / math.sin(W / 2)
I = {2: (R + G3 * math.cos(W / 2)) * 1e5 / (15 * T), 3: G3 * 1e5 / (15 * T)}


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def close(x, y, tol=1e-9):
    check(np.allclose(x, y, rtol=0, atol=tol), f"{x} versus {y}")


def judge(error, motion, limit):
    distance = abs(error) - limit
    if abs(distance) <= motion or abs(error) <= 10 * motion:
        return "open"
    return "inside" if distance < 0 else "excess"


def branch(row, q0):
    data = row["observed"]
    close(q0, row["q0_fC"])
    check(abs(data["delta_fC"]) <= data["absolute_fC"] + 1e-10, "signed integral")
    if not q0:
        check(data["centroid_ps"] is None and row["predicted_centroid_ps"] is None,
              "centroid on a cancelled transition")
        return row["kind"]
    check(min(abs(data["delta_fC"]), abs(row["predicted_delta_fC"])) > q0*1e-4,
          "unresolved charge")
    q = (row["predicted_delta_fC"] - data["delta_fC"]) / q0
    c = row["predicted_centroid_ps"] - data["centroid_ps"]
    close([q, c], [row["qerr"], row["cerr_ps"]])
    grades = [judge(q, row["movement_q"], .01), judge(c, row["movement_ps"], 2)]
    check(grades == [row["charge"], row["centroid"]], "metric verdict")
    return max(grades, key=["inside", "open", "excess"].index)


def review_spice(report):
    close(list(I.values()), report["unit_uA"])
    check(len(report["dc"]["corners"]) == 9 and len(report["cases"]) == 15, "device scope")
    for corner in report["dc"]["corners"].values():
        draws = np.array(corner["draws_uA"])
        check(draws.shape == (32, 2) and len(np.unique(draws, axis=0)) == 32, "DC draws")
        close(draws.std(axis=0, ddof=1), corner["sd"][:2])
        close(draws.mean(axis=0), corner["mean"][:2])
    refined = {(c["name"], r["branch"], r["t_ps"]): r
               for c in report["refined"]["cases"] for r in c["events"]}
    totals = Counter()
    first = None
    for case in report["cases"]:
        scale = 2 if "-2x-" in case["name"] else 1
        last = case["initial_mask"]
        for n, mask in enumerate(case["thermometer_masks"]):
            cells = mask.bit_count() - last.bit_count()
            for k, ch in enumerate(("2p", "2m", "3p", "3m")):
                row = case["events"][4*n+k]
                time = (n + (1 if k >= 2 else .5)) * T
                check((row["branch"], row["t_ps"], row["switched"]) == (ch, time, cells),
                      "branch or edge")
                q0 = abs(cells)*scale*I[int(ch[0])]*2*H/1000
                verdict = branch(row, q0)
                if row.get("charge") == "open" or row.get("centroid") == "open":
                    row = refined.pop((case["name"], ch, time))
                    verdict = branch(row, q0)
                check(verdict == row["status"], "combined verdict")
                totals[verdict] += 1
                if first is None and verdict == "excess":
                    first = row
            last = mask
    check(not refined and totals == dict(hold=4, swap=4, inside=35, open=2, excess=95),
          str(totals))
    check(first["branch"] == "3m" and first["t_ps"] == T, "first excess")
    close([first["qerr"], first["cerr_ps"]], [-.042444906, 9.069892104])
    cross = report["interaction"]
    q0 = I[3]*7*2*H/1000
    samples = []
    for run in cross["settings"]:
        values = [run["traces"][s]["delta_fC"] for s in ("23", "2", "3", "hold")]
        interaction = np.dot(values, [1, -1, -1, 1])
        close(interaction, run["interaction_fC"])
        close(interaction/q0, run["fraction"])
        samples.append(values)
    movement = np.abs(np.diff(samples, axis=0)[-1]).sum()/q0
    close(movement, cross["movement"], 1e-12)
    check(judge(interaction/q0, movement, .01) == "excess", "interaction unresolved")
    print("Branch counts", dict(totals), "interaction fC", interaction)
    # Replacing the prediction with a sign-reversed charge must fail the arithmetic.
    try:
        branch(dict(first, predicted_delta_fC=-first["predicted_delta_fC"]), q0)
    except AssertionError:
        pass
    else:
        raise AssertionError("sign reversal escaped review")


def calibrations(data):
    # Enumerate physical trial voltages at every bank setting. Never use SAR.
    bits = np.unpackbits(np.arange(128, dtype=np.uint8)[:, None], axis=1)[:, :0:-1]
    weights = 2.**np.arange(7)
    failures = 0
    restored = Counter()
    offsets = {.25: [], .5: []}
    factors = []
    check(len(data["dynamic"]) == 16, "dynamic scope")
    check(data["seed"] == 1302006 and data["draws"] == 32 and len(data["corners"]) == 9,
          "calibration scope")
    for name, record in data["corners"].items():
        process, supply, temp = name.replace("V-", " ").replace("-", " ", 1).split()
        speed = {"ss": 1.16, "tt": 1., "ff": .86}[process]*1.2/float(supply)
        speed *= 1+.0015*(int(temp[:-1])-27)
        rc = record["rc"]
        nbad, replica, null, final = [], 0, Counter(), Counter()
        for seed in range(1302006, 1302038):
            rng = np.random.default_rng(seed)
            z = rng.standard_normal(40).reshape(4, 10)
            bank = .68 + .008*(bits @ (weights+.01*z[:, 3:]*np.sqrt(weights)).T)
            bank *= 1+.0035*z[:, 2]
            nominal = np.array([25000, T, 2*T, 4*T])
            resistors = np.arange(60, 141)[:, None]*.01*nominal*(
                1+.0035*z[:, 0]+[0, -.005, 0, .005]) + 12*speed*(1+.05*z[:, 1])
            volts = 1e-6*4*resistors[:, :1]
            indices = abs(volts - .1/bank[:, 0]).argmin(axis=1)
            bad = abs(resistors*bank[indices]/nominal-1) >= .02
            nbad.append(int(bad[:, 1:].any(axis=1).sum()))
            replica += int((~bad[:, 0]).sum())
            factors.append(speed)
            raw = rng.normal(size=15)*.6*speed
            strip = rng.normal(size=16)*.025+np.linspace(.99, 1.01, 16)
            ladder = np.cumsum(strip/strip.mean()-1)[:-1]
            for step in (.25, .5):
                residual = raw-step*np.clip(np.floor(raw/step+.5), -8, 7)
                offsets[step].append(residual+ladder)
                null[step] += int(max(abs(residual)) < .25)
                final[step] += int(max(abs(residual+ladder)) < .25)
        check(nbad == rc["failed_per_draw"] and sum(nbad)+rc["success"] == 2592
              and replica == rc["replica_success"], name)
        failures += sum(nbad)
        for step in (.25, .5):
            ref = record["flash"][str(step)]
            check((null[step], final[step]) == (ref["null_success"], ref["restored_success"]),
                  "restored ladder")
        restored.update(final)
    late = sum(deadlines(key, result, offsets, np.array(factors))
               for key, result in data["dynamic"].items())
    check(late == 35371, "latency count")
    print("Late bits", late)
    print("RC failures / 23328", failures, "all 15 restored / 288", dict(restored))


def deadlines(key, result, offsets, speed):
    """Invert the latency law and synthesize v by convolution, without state maps."""
    trim, freq, topology, reset = key.split("-")
    pair = topology == "pair"
    initial = (reset == "plus")/15
    p, b = map(float, E1[:2])
    n = np.arange(256)
    f = 2*np.pi*float(freq[:-3])/640
    a = (1-np.cos(W*n))/W2 - (np.cos(f*n)-np.cos(W*n))/(W2-f*f)
    c = (np.sin(f*n)-f*np.sin(W*n)/W)/(W2-f*f)
    analog = 10**(-.2)*(p*a/f+(b+pair*D*W2)*c)

    def dac(t):
        s = np.sin(W*t)/W
        return -p*(t-s)/W2-b*(1-np.cos(W*t))/W2-R*s-D

    base = analog + initial*dac(n)
    if pair:
        base += initial*D*(np.cos(W*n)+math.tan(W/4)*np.sin(W*n))
    kernel = dac(n+.5)
    cuts = np.asarray(offsets[float(trim[:-3])])+np.arange(-7, 8)
    radius = 1/np.expm1(((T/2-120)/speed-250)/80)
    bits = np.broadcast_to(np.arange(15) < 8, cuts.shape)
    previous, kick = initial, 0
    late, bubbles, peak = 0, 0, 0
    delta = np.zeros((256, len(speed)))
    for i in n:
        v = base[i]+np.einsum("i,ij->j", kernel[:i][::-1], delta[:i])
        peak = max(peak, max(abs(v)))
        over = (7.5*v+kick)[:, None]-cuts
        held = abs(over) < radius[:, None]
        late += int(held.sum())
        fresh = np.where(held, bits, over >= 0)
        bubbles += int(np.any(fresh[:, 1:] > fresh[:, :-1], axis=1).sum())
        population = fresh.sum(axis=1)
        kick = (population-bits.sum(axis=1))/300
        level = (2*population-15)/15
        delta[i] = level-previous
        previous, bits = level, fresh
    check(late == result["late_bits"] and bubbles == result["bubble_words"] == 0
          and peak < 16/15 and result["clocks"] == 256*len(speed), key)
    return late


def flash(pair, words):
    """Decision voltages in LSB from the analog sine and unit DAC steps."""
    p, b, r, w2, d = map(mp.mpf, E1)
    w, f, scale = mp.sqrt(w2), mp.pi/20, mp.mpf("7.5")*mp.power(10, mp.mpf("-.2"))
    steps, delta = [], []
    for n in range(len(words)+1):
        a = (1-mp.cos(w*n))/w2 - (mp.cos(f*n)-mp.cos(w*n))/(w2-f*f)
        b1 = (mp.sin(f*n)-f*mp.sin(w*n)/w)/(w2-f*f)
        sine = scale*(p*a/f+(b+pair*d*w2)*b1)
        if n:
            t = mp.mpf(n)-mp.mpf(".5")
            s = mp.sin(w*t)/w
            steps.append(-p*(t-s)/w2-b*(1-mp.cos(w*t))/w2-r*s-d)
            delta.append(words[n-1]-(words[n-2] if n > 1 else 0))
        yield sine+mp.fdot(delta, steps[::-1])/2


def reachable(lo, hi, budget):
    """Propagate a reachable tap interval along the resistor string."""
    left = right = 0
    for a, b in zip(lo, hi, strict=True):
        left = max(a-.125, left-budget)
        right = min(b+.125, right+budget)
        if left > right:
            return False
    return left <= budget and right >= -budget


@mp.workdps(55)
def histories(data):
    for mask, pair in ((2404, False), (5586, True)):
        h = data["controls"]["offsets"][str(mask)]["history"]
        words = h["words"]
        decision = list(flash(pair, words))
        check(len(words) == h["first_excursion"] == (31 if pair else 89), "history length")
        check(max(map(abs, decision[:-1])) < 8 < abs(decision[-1]), "excursion time")
        cap = mp.mpf(".249975")
        old = [(cap if mask >> i & 1 else -cap) for i in range(15)]
        built = h["construction"]
        pieces = list(map(Fraction, built["segment_errors_lsb"]))
        null = list(map(Fraction, built["null_lsb"]))
        check(len(pieces) == 16 and sum(pieces) == 0 and max(map(abs, null)) < .125
              and max(map(abs, pieces)) <= Fraction(built["max_segment_lsb"]), "ladder")
        proposal = [null[i]+sum(pieces[:i+1]) for i in range(15)]
        check(proposal == list(map(Fraction, built["shifts_lsb"]))
              and max(map(abs, proposal)) <= Fraction(9999, 40000), "total shift")
        new = [mp.mpf(x.numerator)/x.denominator for x in proposal]
        lo, hi = [-cap]*15, [cap]*15
        margin = mp.inf
        for word, v in zip(words, decision[:-1], strict=True):
            for i in range(15):
                high = word > 2*i-15
                offset = v+7-i
                check((old[i] <= offset) == high, "archived decision")
                margin = min(margin, (offset-new[i])*(1 if high else -1))
                if high:
                    hi[i] = min(hi[i], offset)
                else:
                    lo[i] = max(lo[i], offset)
        check(margin >= mp.mpf("0.0000099999"), "constructed decision")
        check(not reachable(lo, hi, .04) and not reachable(lo, hi, mp.mpf(h["lower_lsb"]))
              and reachable(lo, hi, mp.mpf(h["upper_lsb"])), "history bracket")
        left, right = mp.mpf(0), mp.mpf(1)
        for _ in range(60):
            mid = (left+right)/2
            if reachable(lo, hi, mid):
                right = mid
            else:
                left = mid
        print("Mask", mask, "segment infimum", mp.nstr(right, 14),
              "first excursion", len(words), "clearance LSB", mp.nstr(margin, 7))


def moments(t, values, left=-H, right=H):
    """Integrate piecewise linear current by two-point Gaussian quadrature."""
    grid = np.r_[left, t[(left < t) & (t < right)], right]
    y = np.interp(grid, t, values)
    x0, x1 = grid[:-1], grid[1:]
    center = (x0+x1)/2
    dx = (x1-x0)/2
    half = dx/math.sqrt(3)
    ym = (y[1:]+y[:-1])/2
    dy = (y[1:]-y[:-1])/(2*math.sqrt(3))
    base = y[0] if left < 0 else y[-1]
    q = np.sum(dx*(2*ym-2*base))*.001
    m = np.sum(dx*((center-half)*(ym-dy-base)+(center+half)*(ym+dy-base)))*.001
    return np.array([q, m, q+base*(right-left)*.001])


def captures(directory):
    records = {}
    for path in directory.glob("*.npz"):
        with np.load(path, allow_pickle=False) as f:
            net = str(f["netlist"])
            step, stop = [float(x[:-1]) for x in net.split("\ntran ")[1].split()[:2]]
            a = f["data"]
        if stop == 8*T:
            # DAC3 can have another edge at 5T. Identify the training stimulus
            # by the second DAC2 edge at 2.5T and absence of an edge at 1.5T.
            key = "train" if "2335.75p " not in net else "burst"
        elif stop == 3*T:
            key = "rails-"+path.stem.rsplit("-", 1)[0]
        elif step == 2:
            if "-2x-" in path.name:
                continue
            key = "explicit" if net.count("\nXs") == 30 else "group"
        elif stop == 2*T:
            if a[0, 1] < 150:  # idle surrogate
                continue
            key = "".join(str(d) for d in (2, 3) if f"Vg{d}p_8 " in net and
                          any(s.startswith(f"Vg{d}p_8 ") and "PWL" in s
                              for s in net.splitlines())) or "hold"
        else:
            continue
        check((key, step) not in records, "duplicate waveform")
        records[key, step] = a
    return records


def response(case, row, traces, step, delay=0):
    """Integrate each isolated contribution on its own grid and sum the moments."""
    name = case["name"]
    data = traces["burst" if name.startswith("burst-") else name, step]
    train = traces["train", step]
    edge = row["t_ps"]
    column = ("time", "2p", "2m", "3p", "3m").index(row["branch"])
    time = data[:, 0]-edge
    y = data[:, column]
    q, m, total = moments(time, y)
    tail = moments(time, y, H, 3*H)[0]
    estimate = np.zeros(3)
    last = case["initial_mask"]
    for n, new in enumerate(case["thermometer_masks"]):
        for at, up, down in ((.5, .5, 2.5), (1., 5., 7.)):
            shift = (n+at)*T-edge+delay
            if shift >= T or shift < -1.5*T:
                continue
            for cells, start in (((new & ~last).bit_count(), up), ((last & ~new).bit_count(), down)):
                if not cells:
                    continue
                axis = train[:, 0]-start*T
                # Hold the waveform outside the acquisition interval.
                knots = np.r_[-H, axis[(axis > -H) & (axis < .95*T)], .95*T]
                trace = np.interp(knots, axis, train[:, column])
                t = knots+shift
                dq, dm, _ = moments(t, trace)
                late = moments(t, trace, H, 3*H)[0]
                estimate += np.array([dq, dm, late])*cells/15
        last = new
    estimate *= 2 if "-2x-" in name else 1
    return np.array([q, m/q if row["switched"] else 0, total, tail,
                     estimate[0], estimate[1]/estimate[0] if row["switched"] else 0, estimate[2]])


def replay(report, directory):
    records = captures(directory)
    original = {x["name"]: x for x in report["cases"]}
    largest = np.zeros(7)
    count = 0
    for section, step in ((report, 2.5), (report["refined"], .625)):
        for case in section["cases"]:
            for row in case["events"]:
                full = original[case["name"]]
                tight = response(full, row, records, step)
                medium = response(full, row, records, 2*step)
                obs = row["observed"]
                expected = [obs["delta_fC"], obs["centroid_ps"] or 0, obs["total_fC"],
                            obs["next_fC"], row["predicted_delta_fC"],
                            row["predicted_centroid_ps"] or 0, row["predicted_next_fC"]]
                largest = np.maximum(largest, abs(tight-expected))
                if row["switched"]:
                    change = abs(tight-medium)
                    close((change[0]+change[4])/row["q0_fC"], row["movement_q"])
                    close(change[1]+change[5], row["movement_ps"])
                count += 1
    # Challenge selective refinement by checking all available repeated cases.
    changes = Counter()
    for case in report["refined"]["cases"]:
        full = original[case["name"]]
        for row in full["events"]:
            if not row["switched"]:
                continue
            tight = response(full, row, records, .625)
            change = abs(tight-response(full, row, records, 1.25))
            q = judge(tight[4]-tight[0], change[4]+change[0], .01*row["q0_fC"])
            c = judge(tight[5]-tight[1], change[5]+change[1], 2)
            new = max([q, c], key=["inside", "open", "excess"].index)
            changes[row["status"], new] += 1
    check(changes == {("inside", "inside"): 22, ("excess", "excess"): 61,
                      ("open", "inside"): 7, ("open", "open"): 2}, str(changes))
    burst = report["cases"][0]
    delayed = 0
    for row in burst["events"]:
        if row["switched"]:
            x = response(burst, row, records, 2.5, delay=20)
            change = abs(x-response(burst, row, records, 5, delay=20))
            q = judge(x[4]-x[0], change[4]+change[0], .01*row["q0_fC"])
            c = judge(x[5]-x[1], change[5]+change[1], 2)
            delayed += int("excess" in (q, c))
    check(delayed == burst["delayed_20ps"]["failures"] == 20, "delayed fit")
    check(count == 153 and max(largest) < 1e-8, "integrated moment discrepancy")
    print("Reintegrated rows", count, "maximum absolute discrepancies", largest)
    for run in report["interaction"]["settings"]:
        for name, row in run["traces"].items():
            a = records[name, run["setting"][0]]
            close(moments(a[:, 0]-T, a[:, 4])[0], row["delta_fC"])
    # Independent node balance at the disputed edge. The capacitor stores
    # C*delta(V), so the integral of sink current equals injected bias plus
    # resistive return minus the capacitor term.
    for key, step in (("explicit", 2), ("group", 2), ("23", .625)):
        a = records[key, step]
        t = a[:, 0]-T
        v = a[:, 6]
        return_uA = 7.5*sum(I.values())+1e4*(.6-v)
        cap = 1000*np.diff(np.interp([-H, H], t, v))[0]
        actual = moments(t, a[:, 2]+a[:, 4])[2]
        residual = actual+cap-moments(t, return_uA)[2]
        q, m, _ = moments(t, a[:, 4])
        print(key, "KCL residual fC", residual, "DAC3 M fC and ps", q, m/q)
        check(abs(residual) < .01, "load charge balance")
        wrong = moments(t, a[:, 2]-a[:, 4])[2]-actual+residual
        check(abs(wrong) > 100, "reversed current failed to break balance")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--traces", type=Path, help="external directory from the device rerun")
    parser.add_argument("--results", type=Path, default=Path("results/phase4"))
    args = parser.parse_args()
    from .records import missing
    msg=missing("device",args.results)
    if msg:
        raise SystemExit(msg)
    report = json.loads((args.results/"device_spice.json").read_text())
    data = json.loads((args.results/"device.json").read_text())
    review_spice(report)
    calibrations(data)
    histories(data)
    if args.traces:
        replay(report, args.traces)


if __name__ == '__main__':
    main()
