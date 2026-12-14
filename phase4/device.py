"""Synthetic startup calibration and optional transistor tests for the E1 study."""
import argparse
from fractions import Fraction as Q
import json
import math
from pathlib import Path
from time import perf_counter

import numpy as np

from engine import Plant, maps
from formal import offsets
from formal.ctsdm_bound import E1, require
from .device_spice import CORNERS, T, audit, stamp
from .device_history import history

BASE = Path("results/phase4")
SEED = 1302006
DRAWS = 32
INITIAL = np.arange(60, 141)/100
WEIGHTS = 2**np.arange(7)
BITS = ((np.arange(128)[:, None] & WEIGHTS) != 0)
CUTS = np.arange(-7, 8)
P, B, R, W2, D = map(float, E1)
E1_PLANT = Plant(P, B, R, D, math.sqrt(W2))


def slow(corner):
    """Assumed multiplicative stress. No device-model quantities enter here."""
    return dict(ss=1.16, tt=1., ff=.86)[corner.process]*(1.2/corner.supply)*(
        1+.0015*(corner.temp-27))


def successive(residual):
    """Find the last non-negative replica comparison, then compare two magnitudes."""
    row = np.arange(len(residual))
    lo = np.zeros(len(row), dtype=int)
    for bit in reversed(WEIGHTS):
        trial = lo+bit
        lo += bit*(residual[row, trial] >= 0)
    hi = np.minimum(lo+1, 127)
    chosen = np.where(abs(residual[row, hi]) < abs(residual[row, lo]), hi, lo)
    require(np.array_equal(chosen, np.argmin(abs(residual), axis=1)), "replica search")
    return chosen


def replica(z, factor, switches=True, gradient=.005):
    """Replica and three individual target stages at 81 common R multipliers."""
    nominal = np.array([25000, T, 2*T, 4*T])  # ohms, 1 pF each
    position = np.array([0, -1, 0, 1])
    m = 1+.0035*z[:, 0]+gradient*position
    ron = 12*factor*(1+.05*z[:, 1])*switches
    resistors = INITIAL[:, None]*m[None, :]+ron/nominal
    weights = WEIGHTS*(1+.01*z[:, 3:]/np.sqrt(WEIGHTS))
    caps = (.68+.008*weights@BITS.T)*(1+.0035*z[:, 2:3])
    require(np.all(np.diff(caps, axis=1) > 0), "nonmonotone bank")
    # I = 4 µA, dt = 25 ns, nominal C = 1 pF. Both arguments are in volts.
    residual = .1/caps[0] - .1*resistors[:, :1]
    code = successive(residual)
    calibrated = resistors*caps[:, code].T-1
    clipped = (residual[:, 0] < 0) | (residual[:, -1] > 0)
    return code, calibrated, clipped


def trim(raw, step):
    """Four simultaneous sign trials at zero. Half a trim step biases each trial."""
    code = np.full(raw.shape, -8)
    for bit in (8, 4, 2, 1):
        code += bit*(raw >= (code+bit-.5)*step)
    residual = raw-step*code
    exhaustive = abs(raw[..., None]-step*np.arange(-8, 8)).min(axis=-1)
    require(np.array_equal(abs(residual), exhaustive), "flash search")
    return code, residual


def synthetic(corner):
    values = []
    for i in range(DRAWS):
        rng = np.random.default_rng(SEED+i)
        factor = slow(corner)
        code, errors, clipped = replica(rng.standard_normal((4, 10)), factor)
        raw = .60*factor*rng.standard_normal(15)
        segments = 1+.025*rng.standard_normal(16)+.01*np.linspace(-1, 1, 16)
        require(min(segments) > 0, "invalid ladder")
        ladder = 16*segments.cumsum()[:-1]/segments.sum()-np.arange(1, 16)
        values.append((code, errors, clipped, raw, ladder))
    codes, err, clip, raw, ladder = map(np.asarray, zip(*values))
    require(np.std(err[:, 40, 1]) > 0 and np.std(raw[:, 0]) > 0, "synthetic variation")
    maxima = abs(err[:, :, 1:]).max(axis=2)
    i, j = np.unravel_index(maxima.argmax(), maxima.shape)
    rc = dict(attempts=int(maxima.size), success=int((maxima < .02).sum()),
              success_all_81=int((maxima.max(axis=1) < .02).sum()),
              replica_success=int((abs(err[:, :, 0]) < .02).sum()),
              unbracketed=int(clip.sum()), worst_seed=SEED+int(i),
              worst_initial_percent=int(j)-40, worst_code=int(codes[i, j]),
              worst_errors=err[i, j].tolist(),
              failed_per_draw=(maxima >= .02).sum(axis=1).tolist())
    out, shifted = {}, {}
    for step in (.25, .5):
        settings, null = trim(raw, step)
        after = null+ladder
        clipped = (raw < -8.5*step) | (raw >= 7.5*step)
        k = abs(after).max(axis=1).argmax()
        out[str(step)] = dict(
            attempts=DRAWS, clipped=int(clipped.any(axis=1).sum()),
            null_success=int((abs(null).max(axis=1) < .25).sum()),
            restored_success=int((abs(after).max(axis=1) < .25).sum()),
            ladder_max_abs=float(abs(ladder).max()), null_max_abs=float(abs(null).max()),
            restored_max_abs=float(abs(after).max()), worst_seed=SEED+int(k),
            raw_lsb=raw[k].tolist(), settings=settings[k].tolist(),
            ladder_lsb=ladder[k].tolist(), restored_lsb=after[k].tolist())
        shifted[str(step)] = after
    return dict(rc=rc, flash=out), shifted


def flash_dynamics(offsets_lsb, factors, mhz, pair, pre, *, inject=False):
    """Finite closed-loop challenge. Count every bubble before population coding."""
    plant = E1_PLANT.physical() if pair else E1_PLANT
    angular = 2*np.pi*mhz/640
    flow = maps(plant, .5, angular)
    rows = len(factors)
    states = np.zeros((rows, 3))
    prev = np.full(rows, pre, float)
    # At idle the analog previous word is zero. Initialize the digital latch at j=8.
    bits = np.tile(np.arange(15) < 8, (rows, 1))
    kick = np.zeros(rows)
    stop = np.full(rows, 256, int)
    excursions = np.zeros(rows, int)
    bubbles = late = clocks = 0
    first = {}
    for n in range(256):
        live = n < stop
        clocks += int(live.sum())
        v = states[:, 2]-plant.d*prev
        excursions += live & (abs(v) > 16/15)
        overdrive = (7.5*v+kick)[:, None] - (CUTS+offsets_lsb)
        with np.errstate(divide="ignore"):
            latency = factors[:, None]*(250+80*np.log1p(1/abs(overdrive)))
        missed = latency > T/2-120
        new = np.where(missed, bits, overdrive >= 0)
        if inject and n == 13:
            new[:, 6:8] = [False, True]  # guaranteed nonthermometer
        bubble = (~new[:, :-1] & new[:, 1:]).any(axis=1)
        for name, condition in (("miss", missed.any(axis=1)), ("bubble", bubble),
                                ("excursion", abs(v) > 16/15)):
            hit = np.flatnonzero(live & condition)
            if len(hit) and name not in first:
                i = int(hit[0])
                first[name] = dict(n=n, row=i, v=float(v[i]), x=states[i].tolist(),
                                   previous=float(prev[i]), kick_lsb=float(kick[i]),
                                   missed=np.flatnonzero(missed[i]).tolist(),
                                   bits="".join(str(int(b)) for b in new[i]))
        bubbles += int((live & bubble).sum())
        late += int((missed & live[:, None]).sum())
        y = (2*new.sum(axis=1)-15)/15
        wave = 10**(-.2)*(np.sin(n*angular)*flow[:, 5]+np.cos(n*angular)*flow[:, 6])
        states[live] = (states@flow[:, :3].T+prev[:, None]*flow[:, 3]
                        + y[:, None]*flow[:, 4]+wave)[live]
        require(np.isfinite(states).all(), "dynamic replay")
        stop[live & (abs(states).max(axis=1) > 32)] = n+1
        kick = .05*(new.sum(axis=1)-bits.sum(axis=1))/15
        bits, prev = new, y
    return dict(attempts=rows, clocks=clocks, late_bits=late, bubble_words=bubbles,
                with_excursion=int((excursions > 0).sum()), excursions=int(excursions.sum()),
                stops=int((abs(states).max(axis=1) > 32).sum()), first=first)


def feasible(mask, step):
    """Exact necessary bound and explicit constructions for ±0.249975 LSB."""
    target = [Q(9999, 40000)*(1 if mask >> i & 1 else -1) for i in range(15)]
    # A nonclipped null result has magnitude <= step/2. Neighboring ladder
    # shifts differ by one normalized resistor error, here bounded by 0.04 LSB.
    required = max(abs(a-b)-step for a, b in zip(target, target[1:]))
    unconstrained = [0 if abs(t) < step/2 else 7 if t > 0 else -8 for t in target]
    raw = [t+step*k for t, k in zip(target, unconstrained)]
    codes = [max(-8, min(7, math.floor(x/step+Q(1, 2)))) for x in raw]
    require([x-step*k for x, k in zip(raw, codes)] == target, "trim construction")
    if required <= Q(1, 25):
        require(all(abs(x) < step/2 for x in target), "bound not decisive")
    return dict(min_segment_bound_lsb=str(max(0, required)),
                feasible_without_clipping=required <= Q(1, 25),
                feasible_including_clipping=True, codes=codes,
                raw_lsb=[str(x) for x in raw])


def search_smaller(pair):
    """Find at most one earlier-sign witness, certify it using the integer checker."""
    step = Q(4999, 40000)*Q(2, 15)
    shift = int(step*offsets.D)
    require(Q(shift, offsets.D) == step, "shift conversion")
    plant = E1_PLANT.physical() if pair else E1_PLANT
    w = np.pi/20
    flow = maps(plant, .5, w)
    signs = 2*((np.arange(32768)[:, None] >> np.arange(15)) & 1)-1
    cuts = CUTS/7.5+signs*float(step)
    x = np.zeros((len(cuts), 3))
    prev = np.zeros(len(cuts))
    for n in range(128):
        v = x[:, 2]-plant.d*prev
        hits = np.flatnonzero(abs(v) > 16/15)
        if hits.size:
            return offsets.witness(pair, int(hits[0]), n, shift)
        y = (2*(v[:, None] >= cuts).sum(axis=1)-15)/15
        x = (x@flow[:, :3].T+prev[:, None]*flow[:, 3]+y[:, None]*flow[:, 4]
             +10**(-.2)*(np.sin(n*w)*flow[:, 5]+np.cos(n*w)*flow[:, 6]))
        prev = y
    return None


def calibrate():
    start = perf_counter()
    controls = {}
    for name, sw in (("ideal", False), ("switches_only", True)):
        code, errors, clip = replica(np.zeros((4, 10)), 1., sw, gradient=0)
        controls[name] = dict(code=code.tolist(), max_target_error=float(abs(errors[:, 1:]).max()),
                              max_replica_error=float(abs(errors[:, 0]).max()),
                              unbracketed=int(clip.sum()))
    injected = flash_dynamics(np.zeros((1, 15)), np.ones(1), 4, False, 0, inject=True)
    require(injected["bubble_words"] >= 1, "bubble control")
    controls["bubble_injected"] = injected
    stamp(start)
    print("9 corners × 32 draws × 81 RC points, two trim steps, 16 flash histories per draw")
    controls["offsets"] = {}
    for pair, mask, n in offsets.CASES:
        controls["offsets"][str(mask)] = dict(
            topology="pair" if pair else "direct",
            exact_16MHz_lower=offsets.witness(pair, mask, n)["excursion_lower"],
            all_4MHz_upper=offsets.certify(pair)["peak_flash_upper"],
            quarter_step=feasible(mask, Q(1, 4)), half_step=feasible(mask, Q(1, 2)),
            smaller_16MHz=search_smaller(pair), history=history(pair, mask, n))
    corners, dynamic, shifts, factors = {}, {}, {".25": [], ".5": []}, []
    for c in CORNERS:
        corners[c.tag], vals = synthetic(c)
        for s in shifts:
            shifts[s].append(vals["0"+s])
        factors += DRAWS*[slow(c)]
    for step, sampled in shifts.items():
        for mhz in (4, 16):
            for pair in (False, True):
                for pre in (0., 1/15):
                    key = f"{step}lsb-{mhz}MHz-{'pair' if pair else 'direct'}-{'idle' if not pre else 'plus'}"
                    dynamic[key] = flash_dynamics(np.vstack(sampled), np.array(factors), mhz, pair, pre)
    stamp(start)
    return dict(seed=SEED, draws=DRAWS, controls=controls, corners=corners, dynamic=dynamic)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdk", type=Path, help="PDK_ROOT containing ihp-sg13g2")
    parser.add_argument("--smoke", action="store_true", help="PDK operating points only")
    parser.add_argument("--traces", type=Path, help="keep PDK transients in an external directory")
    parser.add_argument("--check", action="store_true", help="compare with checked-in results")
    args = parser.parse_args()
    if args.pdk:
        from .device_spice import run
        result = run(args.pdk, args.smoke, args.traces)
        if args.smoke:
            print(json.dumps(result, indent=2))
            return
        path = BASE/"device_spice.json"
    else:
        if args.smoke or args.traces:
            parser.error("--smoke and --traces require --pdk")
        result = calibrate()
        path = BASE/"device.json"
    data = json.dumps(result, indent=2, allow_nan=False)+"\n"
    if args.check:
        require(path.read_text() == data, f"{path} differs")
        if args.pdk or (BASE/"device_spice.json").is_file():
            audit(json.loads((BASE/"device_spice.json").read_text()))
    else:
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(data)
    print(path)


if __name__ == "__main__":
    main()
