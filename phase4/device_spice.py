"""Optional SG13G2 schematic experiment. External kit files stay outside the project."""
from dataclasses import dataclass
import hashlib
import math
import os
from pathlib import Path
import re
import resource
import sys
import subprocess
import tempfile
from time import perf_counter

import numpy as np

from formal.ctsdm_bound import E1, require
from .device_kit import REVISION, verify
LIBS = ("cornerMOSlv", "sg13g2_moslv_mod", "sg13g2_moslv_parm",
        "sg13g2_moslv_mismatch", "sg13g2_moslv_mod_mismatch",
        "cornerHBT", "sg13g2_hbt_mod", "sg13g2_moslv_stat", "sg13g2_hbt_stat")
OSDI = ("psp103.osdi", "psp103_nqs.osdi")
LOAD = "\n".join(f"pre_osdi ./{name}" for name in OSDI)
T = 1562.5  # ps
_, _, R, W2, D = map(float, E1)
W = math.sqrt(W2)
UNIT = (64 * (R + D*W/math.tan(W/2))/15, 64 * D*W/math.sin(W/2)/15)  # µA
CHANNELS = ("2p", "2m", "3p", "3m")
SEED = 1312006


@dataclass(frozen=True)
class Corner:
    process: str = "tt"
    supply: float = 1.2
    temp: int = 27

    @property
    def tag(self):
        return f"{self.process}-{self.supply:g}V-{self.temp}C"


CORNERS = (Corner(), Corner(supply=1.08), Corner(supply=1.32),
           Corner(temp=-40), Corner(temp=100), Corner("ss"), Corner("ff"),
           Corner("ss", 1.08, 100), Corner("ff", 1.32, -40))


@dataclass(frozen=True)
class Case:
    corner: Corner = CORNERS[0]
    load: int = 100
    common: float = .6
    scale: int = 1
    seed: int | None = None

    @property
    def tag(self):
        return (f"{self.corner.tag}-{self.load}ohm-{self.common:g}Vcm-{self.scale}x-"
                + (f"s{self.seed}" if self.seed is not None else "fixed"))


def stamp(start):
    print(f"{perf_counter()-start:.2f} s, "
          f"{resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//(1024 if sys.platform=='darwin' else 1)} KiB Python and "
          f"{resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss//(1024 if sys.platform=='darwin' else 1)} KiB child peak", flush=True)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Spice:
    """A temporary run directory. Do not use any user init file or implicit PDK."""
    def __init__(self, base, tmp, traces=None):
        verify(Path(base).resolve())
        self.cwd = Path(tmp)
        self.traces = traces
        if traces:
            if traces.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
                raise ValueError("keep detailed traces outside the checkout")
            traces.mkdir(parents=True, exist_ok=True)
        kit = Path(base).resolve()/"ihp-sg13g2"/"libs.tech"/"ngspice"
        files = [kit/"models"/f"{lib}.lib" for lib in LIBS] + [kit/"osdi"/f for f in OSDI]
        self.files = {f.name: digest(f) for f in files}
        for file in files:
            (self.cwd/file.name).symlink_to(file)

    def run(self, net, *, data=False):
        path = self.cwd/"trace.txt"
        path.unlink(missing_ok=True)
        (self.cwd/"test.cir").write_text(net)
        p = subprocess.run(["ngspice", "-n", "-b", "test.cir"], cwd=self.cwd,
                           capture_output=True, text=True, timeout=300,
                           env={**os.environ, "OMP_THREAD_LIMIT": "1"})
        log = p.stdout + p.stderr
        if (p.returncode or re.search(r"error|warning|aborted|timestep too small|singular matrix",
                                     log, re.I)):
            raise RuntimeError(log[-1400:])
        if not data:
            return log
        values = np.loadtxt(path, ndmin=2)
        require(np.isfinite(values).all(), "bad simulator result")
        return values

    def smoke(self):
        # Test biases and geometry from IHP Open PDK documentation, NGSPICE basic testcases.
        def mos(seed=None):
            section = "mos_tt" if seed is None else "mos_tt_mismatch"
            setseed = "" if seed is None else f"pre_setseed {seed}"
            log = self.run(f"""SG13G2 LV MOS operating point
.lib cornerMOSlv.lib {section}
Vgs g 0 .4
Vds v 0 1
Vsense v d 0
.temp 27
Xtest d g 0 0 sg13_lv_nmos w=1u l=.13u ng=1 m=1 mm_ok=1
.control
{LOAD}
{setseed}
op
set numdgt = 15
let checkid = @n.xtest.nsg13_lv_nmos[ids]
print checkid
quit
.endc
.end
""")
            return float(re.search(r"checkid\s*=\s*([\d.e+-]+)", log).group(1))

        nominal = mos()
        require(f"{nominal:.6e}" == "1.145621e-06", "IHP MOS operating point")
        a, b, c = mos(SEED), mos(SEED), mos(SEED+1)
        require(a == b and abs(a-c) > 1e-9, "mismatch did not change reproducibly")
        log = self.run("""SG13G2 HBT operating point, separate reference
.lib cornerHBT.lib hbt_typ
Vce v 0 1.2
Ibase 0 b 1u
Vsense v c 0
Xtest c b 0 0 npn13G2l Nx=1 le=1u
.temp 27
.control
op
set numdgt = 15
print i(vsense)
quit
.endc
.end
""")
        hbt = float(re.search(r"i\(vsense\)\s*=\s*([\d.e+-]+)", log).group(1))
        return dict(kit=REVISION, sha256=self.files, ids_A=nominal, documented_ids_A=1.145621e-6,
                    mismatch_ids_A=[a, b, c], seeds=[SEED, SEED, SEED+1], hbt_A=hbt,
                    documented_hbt_A=6.492800e-4)


def mask(j):
    return (1 << j)-1


def gates(dac, index, positive, code):
    # Idle (-1) is a surrogate with *both* steering gates high. Cross DAC3.
    return int(code == -1 or (bool(code & (1 << index)) == (positive ^ (dac == 3))))


def drive(node, level, events, skew, supply, n):
    last = level
    points = [f"0 {last*supply}"]
    for t, level in events:
        if level == last:
            continue
        points += [f"{t-8+skew:g}p {last*supply}", f"{t+8+skew:g}p {level*supply}"]
        last = level
    source = f"PWL({' '.join(points)})" if len(points) > 1 else str(last*supply)
    return [f"V{node} d{node} 0 {source}", f"R{node} d{node} {node} {1500/n}",
            f"C{node} {node} 0 {12*n}f"]


def deck(case, initial, schedule, numerics=None, grouped=False):
    """Shared differential load. All four array currents include displacement."""
    count = 15
    c, k = case.corner, case.scale
    require(not grouped or case.seed is None, "cannot group mismatch")
    mm = case.seed is not None
    lib = f"mos_{c.process}" + ("_mismatch" if mm else "")
    lines = ["Two thermometer arrays", f".lib cornerMOSlv.lib {lib}",
             f".temp {c.temp}", f"Vdd dd 0 {c.supply}", f"Vcm cm 0 {case.common}"]
    for side in "pm":
        lines.extend([f"R{side} cm {side} {case.load}", f"C{side} {side} 0 {k}p",
                      f"I{side} dd {side} {sum(UNIT)*count*k/2:.15g}u"])

    def mos(name, d, g, s, w, l, n=1):
        lines.append(f"X{name} {d} {g} {s} 0 sg13_lv_nmos w={w}u l={l}u ng=1 m={k*n} mm_ok=1")

    for dac, unit in enumerate(UNIT, 2):
        ref = f"b{dac}"
        lines.append(f"Iref{dac} dd {ref} {unit*k:.15g}u")
        mos(ref, ref, ref, "0", 4, .6)
        for side in "pm":
            lines.append(f"V{dac}{side} {side} a{dac}{side} 0")
        groups = {}
        for i in range(count):
            history = tuple(gates(dac, i, True, code)
                            for code in [initial]+[x for _, d, x in schedule if d == dac])
            groups.setdefault(history if grouped else i, []).append(i)
        for group in groups.values():
            i, n = group[0], len(group)
            tail = f"s{dac}_{i}"
            mos(tail, tail, ref, "0", 4, .6, n)
            for side in "pm":
                def gate(code):
                    return gates(dac, i, side == "p", code)
                node = f"g{dac}{side}_{i}"
                mos(node, f"a{dac}{side}", node, tail, 1, .18, n)
                events = [(t, gate(code)) for t, d, code in schedule if d == dac]
                lines.extend(drive(node, gate(initial), events, 0 if side == "p" else 2, c.supply, n))
    step, tol, method = numerics or (0, 1e-7, "trap")
    lines += [f".options method={method} reltol={tol} abstol=1e-13 vntol=1e-9",
              ".control", LOAD]
    if mm:
        lines.append(f"pre_setseed {case.seed}")
    sensors = " ".join(f"i(v{ch})" for ch in CHANNELS) + " v(p) v(m) v(s2_0) v(s3_0)"
    lines += ["set numdgt = 15", "set wr_singlescale", f"save {sensors}"]
    if schedule:
        stop = schedule[-1][0]+T
        lines.append(f"tran {step}p {stop:g}p 0 {step}p")
    else:
        lines.append("op")
    lines += [f"wrdata trace.txt {sensors}", "quit", ".endc", ".end"]
    return "\n".join(lines)+"\n"


def simulate(spice, case, initial, schedule=(), numerics=None, grouped=False):
    net = deck(case, initial, schedule, numerics, grouped)
    a = spice.run(net, data=True)
    require(a.shape[1] == 9, "missing observation channel")
    a[:, 0] *= 1e12
    a[:, 1:5] *= 1e6
    if schedule:
        if spice.traces:
            tag = case.tag+"-"+hashlib.sha256(net.encode()).hexdigest()[:16]
            np.savez_compressed(spice.traces/(tag+".npz"), netlist=net, data=a)
        require(a[0, 0] == 0 and a[-1, 0] >= schedule[-1][0]+.9*T
                and np.all(np.diff(a[:, 0]) > 0), "invalid transient domain")
    return a


def static_grid(spice):
    def reading(case):
        a = simulate(spice, case, mask(8))[0]
        return np.r_[a[1]-a[2], a[4]-a[3], a[5:]]
    start = perf_counter()
    result = {}
    draw = reading(Case(seed=SEED))
    require(np.allclose(draw, reading(Case(seed=SEED)), atol=1e-9, rtol=0)
            and not np.allclose(draw, reading(Case(seed=SEED+1))),
            "array mismatch control")
    stamp(start)
    print("9 corners x (nominal + 32 mismatch), at j=8", flush=True)
    for corner in CORNERS:
        baseline = reading(Case(corner))
        values = np.array([reading(Case(corner, seed=SEED+i)) for i in range(32)])
        require(np.all(values.std(axis=0) > 0), "mismatch disabled")
        result[corner.tag] = dict(fixed=baseline.tolist(), mean=values.mean(axis=0).tolist(),
                                  sd=values.std(axis=0, ddof=1).tolist(),
                                  draws_uA=values[:, :2].tolist())
        stamp(start)
    return dict(columns=["I2p-I2m_uA", "I3m-I3p_uA", "Vp_V", "Vm_V", "Vtail2_V", "Vtail3_V"],
                count=32, first_seed=SEED, corners=result)


# Coarse and fine runs repeat both extraction and validation.
SETTINGS = ((10, 1e-5, "gear"), (5, 1e-6, "gear"), (2.5, 1e-7, "trap"))
TRAIN = [(T/2, 2, mask(15)), (2.5*T, 2, 0), (5*T, 3, mask(15)), (7*T, 3, 0)]


def window(table, edge, start, end):
    """Include exact endpoints as well as every interior knot."""
    dt = table[:, 0]-edge
    t = np.r_[start, dt[(dt > start) & (dt < end)], end]
    return np.column_stack([t]+[np.interp(t, dt, y) for y in table[:, 1:5].T])


def fit(spice, settings):
    a = simulate(spice, Case(), 0, TRAIN, settings, grouped=True)
    kernels = {}
    h = hashlib.sha256()
    for edge, dac, final in TRAIN:
        arr = window(a, edge, -T/4, .95*T)
        # Remove each branch's baseline before scaling to a single switched cell.
        arr[:, 1:] = (arr[:, 1:]-arr[0, 1:])/15
        kernels[dac, bool(final)] = arr
        h.update(arr.astype("<f8").tobytes())
    return kernels, h.hexdigest()


def predict(kernels, initial, schedule, scale, late=0):
    """Time-invariant step superposition. Zero origin cancels in all increments."""
    contributions = []
    last = {2: initial, 3: initial}
    for edge, dac, code in schedule:
        old = last[dac]
        require(min(old, code) >= 0, "idle is outside the fit domain")
        for upward, active in ((True, code & ~old), (False, old & ~code)):
            if active:
                basis = kernels[dac, upward]
                contributions.append((edge+late+basis[:, 0],
                                      active.bit_count()*scale*basis[:, 1:]))
        last[dac] = code
    t = np.unique(np.concatenate([x[0] for x in contributions]+[[0, schedule[-1][0]+T]]))
    return np.column_stack([t]+[sum(np.interp(t, tx, a[:, i]) for tx, a in contributions)
                                for i in range(4)])


def moments(t, current):
    """Exact integral and first moment of each line segment. µA·ps to fC."""
    dt = np.diff(t)*.001
    start, end = current[:-1], current[1:]
    charge = dt@(start+end)/2
    first = dt@((2*t[:-1]+t[1:])*start+(t[:-1]+2*t[1:])*end)/6
    return float(charge), float(first)


def absolute_charge(t, current):
    """Integrate |i|, splitting line segments where they cross zero."""
    lo, hi = current[:-1], current[1:]
    twice = abs(lo)+abs(hi)
    flip = lo*hi < 0
    twice[flip] = (lo[flip]**2+hi[flip]**2)/twice[flip]
    return float(.0005*(np.diff(t)@twice))


def measure(table, edge, channel, ref):
    front = window(table, edge, -T/4, T/4)
    tail = window(table, edge, T/4, 3*T/4)
    t, current = front[:, 0], front[:, channel+1]
    a = current-current[0]
    q, m = moments(t, a)
    late = tail[:, channel+1]
    # The other DAC can switch inside this window. Use the far endpoint as reference.
    extra = moments(tail[:, 0], late-late[-1])[0]
    return dict(total_fC=moments(t, current)[0], delta_fC=q,
                centroid_ps=m/q if ref and abs(q) > 1e-4*ref else None,
                next_fC=extra, absolute_fC=absolute_charge(t, a),
                peak_delta_uA=float(max(abs(a))))


def moment_control():
    h = T/4
    # A constant incremental plateau starting at 0 would have centroid h/2.
    # Test an exact linear edge 0→A on [0,h], plus a flat baseline.
    a = np.array([[-h, 4.], [0, 4.], [.6*h, 10.], [h, 14.]])
    q, m = moments(a[:, 0], a[:, 1]-4)
    require(absolute_charge(np.array([0., 1000.]), np.array([-1., 1.])) == .5, "zero crossing")
    require(abs(q-.005*h) < 1e-12 and abs(m/q-2*h/3) < 1e-10, "moment control")


def paired(words):
    return [(T*(n+offset), dac, bits) for n, bits in enumerate(words)
            for dac, offset in ((2, .5), (3, 1.))]


def bursts():
    # Distinct paired words after extracting the four isolated kernels.
    yield "burst", Case(), mask(8), paired([mask(15), 0, mask(15), mask(7),
                                             mask(7) ^ (3 << 6), mask(8), mask(8)])
    rails = paired([mask(15), 0])
    for c in CORNERS:
        yield "rails", Case(c), 0, rails
    for case in (Case(load=330), Case(common=.45), Case(common=.75), Case(scale=2),
                 Case(seed=SEED)):
        yield "rails", case, 0, rails


def score(raw, model, initial, schedule, case):
    last = {2: initial, 3: initial}
    for edge, dac, code in schedule:
        old = last[dac]
        last[dac] = code
        switched = code.bit_count()-old.bit_count()
        q0 = abs(switched)*case.scale*UNIT[dac-2]*T*.0005
        for ch in (2*(dac-2), 2*(dac-2)+1):
            obs = measure(raw, edge, ch, q0)
            fit = measure(model, edge, ch, q0)
            valid = (obs["centroid_ps"] is not None and fit["centroid_ps"] is not None)
            qerr = (fit["delta_fC"]-obs["delta_fC"])/q0 if q0 else None
            cerr = fit["centroid_ps"]-obs["centroid_ps"] if valid else None
            yield dict(t_ps=edge, branch=CHANNELS[ch], switched=switched, q0_fC=q0,
                       kind="step" if switched else ("swap" if code != old else "hold"),
                       observed=obs, predicted_delta_fC=fit["delta_fC"],
                       predicted_next_fC=fit["next_fC"], predicted_centroid_ps=fit["centroid_ps"],
                       qerr=qerr, cerr_ps=cerr)


def verdict(x, movement, gate):
    if x is None or movement >= min(.1*abs(x), abs(gate-abs(x))):
        return "open"
    return "excess" if abs(x) >= gate else "inside"


def compare(rows):
    """Conservative sum of absolute changes in measurement and model, last two settings."""
    result = []
    for coarse, medium, tight in zip(*rows, strict=True):
        if tight["switched"] == 0:
            tight["status"] = tight["kind"]
            tight["absolute_change_fC"] = abs(tight["observed"]["absolute_fC"]
                                               - medium["observed"]["absolute_fC"])
            result.append(tight)
            continue
        def movement(key, scale):
            if any(d["observed"][key] is None or d["predicted_"+key] is None
                   for d in (tight, medium)):
                return None
            return (abs(tight["observed"][key]-medium["observed"][key])
                    + abs(tight["predicted_"+key]-medium["predicted_"+key]))/scale
        dq = movement("delta_fC", tight["q0_fC"])
        dt = movement("centroid_ps", 1)
        qc = verdict(tight["qerr"], dq, .01) if dt is not None else "open"
        tc = verdict(tight["cerr_ps"], dt, 2.) if dt is not None else "open"
        status = "excess" if "excess" in (qc, tc) else "open" if "open" in (qc, tc) else "inside"
        tight.update(status=status, charge=qc, centroid=tc, movement_q=dq, movement_ps=dt,
                     coarse_qerr=coarse["qerr"], coarse_cerr_ps=coarse["cerr_ps"])
        result.append(tight)
    return result


def evaluate(spice, fits, stimulus, case, initial, schedule, settings=SETTINGS):
    rows, fault = [], []
    for setting, (kernels, _) in zip(settings, fits, strict=True):
        raw = simulate(spice, case, initial, schedule, setting, grouped=case.seed is None)
        model = predict(kernels, initial, schedule, case.scale)
        rows.append(list(score(raw, model, initial, schedule, case)))
        if stimulus == "burst":
            late = predict(kernels, initial, schedule, case.scale, late=20)
            fault.append(list(score(raw, late, initial, schedule, case)))
    # The branch currents and load swing are different observations.
    extrema = np.vstack((raw[:, 5:].min(axis=0), raw[:, 5:].max(axis=0)))
    results = compare(rows)
    summary = dict(name=stimulus+"-"+case.tag, initial_mask=initial,
                   thermometer_masks=[code for _, d, code in schedule if d == 2],
                   min_max_V=extrema.tolist(), events=results)
    if fault:
        negative = compare(fault)
        failures = [d for d in negative if d["status"] == "excess"]
        require(failures, "deliberate delayed model escaped")
        summary["delayed_20ps"] = dict(failures=len(failures), first=failures[0])
    return summary


def group_control(spice):
    schedule = paired([mask(15)])
    out = []
    for scale in [1, 2]:
        case = Case(scale=scale)
        separate, grouped = [simulate(spice, case, mask(8), schedule, (2, 1e-5, "trap"), flag)
                             for flag in (False, True)]
        rows = list(score(separate, grouped, mask(8), schedule, case))
        charge = max(abs(d["qerr"]) for d in rows)
        centroid = max(abs(d["cerr_ps"]) for d in rows)
        require(charge < .001 and centroid < .2, "grouped elements changed pulse")
        out.append(dict(scale=scale, max_abs_qerr=charge, max_abs_cerr_ps=centroid))
    return out


def refine(spice, fits, cases):
    """Repeat unresolved comparisons only. Keep the first sweep and its verdicts."""
    settings = (SETTINGS[-1], (1.25, 1e-8, "trap"), (.625, 1e-8, "trap"))
    refined_fits = [fits[-1]]+[fit(spice, s) for s in settings[1:]]
    refined, updates = [], []
    for trial, first in zip(bursts(), cases, strict=True):
        if any(r.get("charge") == "open" or r.get("centroid") == "open"
               for r in first["events"]):
            repeat = evaluate(spice, refined_fits, *trial, settings=settings)
            extra = []
            for r, s in zip(first["events"], repeat["events"], strict=True):
                if r.get("charge") == "open" or r.get("centroid") == "open":
                    extra.append(s)
                    updates.append((r["status"], s["status"]))
                elif r.get("status") == "excess":
                    require(s["status"] == "excess", "resolved failure changed on refinement")
            refined.append(dict(name=first["name"], events=extra))
    return dict(settings=settings, fit_sha256=[h for _, h in refined_fits], cases=refined,
                changes={f"{a}_to_{b}": updates.count((a, b)) for a, b in sorted(set(updates))})


def run(base, smoke=False, traces=None):
    start = perf_counter()
    moment_control()
    with tempfile.TemporaryDirectory() as tmp:
        spice = Spice(base, tmp, traces)
        report = spice.smoke()
        if smoke:
            return report
        report.update(unit_uA=UNIT, settings=SETTINGS, group_check=group_control(spice))
        stamp(start)
        fits = [fit(spice, setting) for setting in SETTINGS]
        report["fit_sha256"] = [h for _, h in fits]
        print("Frozen isolated step responses", report["fit_sha256"], flush=True)
        cases = []
        for trial in bursts():
            case = evaluate(spice, fits, *trial)
            cases.append(case)
            print(case["name"], flush=True)
            stamp(start)
        # Both gates on gives nearly zero differential current. No normal word encodes this state.
        idle = simulate(spice, Case(), -1, paired([mask(15)]), SETTINGS[-1], True)
        report["idle"] = dict(initial_uA=idle[0, 1:5].tolist(), final_uA=idle[-1, 1:5].tolist())
        report["cases"] = cases
        events = [d for c in cases for d in c["events"] if d["switched"]]
        report["counts"] = {k: sum(d["status"] == k for d in events)
                            for k in ("inside", "open", "excess")}
        report["refined"] = refine(spice, fits, cases)
        report["interaction"] = interaction(spice)
        report["dc"] = static_grid(spice)
        stamp(start)
        return report


def interaction(spice):
    """A matched two-input test at the first resolved discrepancy, same branch and window."""
    q0 = UNIT[1]*7*T*.0005
    rows = []
    for setting in (SETTINGS[-1], (1.25, 1e-8, "trap"), (.625, 1e-8, "trap")):
        four = {}
        for active in ((), (2,), (3,), (2, 3)):
            schedule = [(T*(d-1)/2, d, mask(15 if d in active else 8)) for d in (2, 3)]
            a = simulate(spice, Case(), mask(8), schedule, setting, grouped=True)
            four["".join(map(str, active)) or "hold"] = measure(a, T, 3, q0 if 3 in active else 0)
        q = {k: v["delta_fC"] for k, v in four.items()}
        delta = q["23"]-q["2"]-q["3"]+q["hold"]
        rows.append(dict(setting=setting, traces=four, interaction_fC=delta, fraction=delta/q0))
    movement = sum(abs(v["delta_fC"]-rows[-2]["traces"][k]["delta_fC"])
                   for k, v in rows[-1]["traces"].items())/q0
    return dict(branch="3m", q0_fC=q0, settings=rows, movement=movement,
                status=verdict(rows[-1]["fraction"], movement, .01))


def audit(report):
    """Offline consistency of the published device accounting, without invoking SPICE."""
    moment_control()
    require(report["kit"] == REVISION and len(report["dc"]["corners"]) == len(CORNERS),
            "device scope")
    for c in CORNERS:
        a = np.asarray(report["dc"]["corners"][c.tag]["draws_uA"])
        require(a.shape == (32, 2) and min(a.std(axis=0)) > 0, "missing DC mismatch")
    refined = {(case["name"], row["t_ps"], row["branch"]): row
               for case in report["refined"]["cases"] for row in case["events"]}
    counts = dict(inside=0, open=0, excess=0)
    for spec, case in zip(bursts(), report["cases"], strict=True):
        name, c, initial, schedule = spec
        require(case["name"] == name+"-"+c.tag and case["initial_mask"] == initial,
                "stimulus label")
        last = {2: initial, 3: initial}
        events = iter(case["events"])
        for t, dac, code in schedule:
            active = code.bit_count()-last[dac].bit_count()
            last[dac] = code
            for side in "pm":
                row = next(events)
                channel = f"{dac}{side}"
                require((row["t_ps"], row["branch"], row["switched"]) == (t, channel, active),
                        "branch order")
                if not active:
                    require(row["observed"]["centroid_ps"] is None, "zero-code centroid")
                    continue
                key = (case["name"], t, channel)
                test = [row]+([refined.pop(key)] if key in refined else [])
                for r in test:
                    ref = abs(active)*c.scale*UNIT[dac-2]*T*.0005
                    q = (r["predicted_delta_fC"]-r["observed"]["delta_fC"])/ref
                    delay = r["predicted_centroid_ps"]-r["observed"]["centroid_ps"]
                    require(q == r["qerr"] and delay == r["cerr_ps"] and r["q0_fC"] == ref,
                            "signed pulse arithmetic")
                    grades = (verdict(q, r["movement_q"], .01), verdict(delay, r["movement_ps"], 2))
                    status = "excess" if "excess" in grades else "open" if "open" in grades else "inside"
                    require(status == r["status"], "device verdict")
                counts[status] += 1
        require(next(events, None) is None, "extra event")
    require(not refined and counts == dict(inside=35, open=2, excess=95), "device count")
    for test in report["interaction"]["settings"]:
        q = {k: row["delta_fC"] for k, row in test["traces"].items()}
        require(q["23"]-q["2"]-q["3"]+q["hold"] == test["interaction_fC"], "interaction")
    print("Refined branch counts", counts)
