"""Certified sampled detection windows. See docs/phase-iv-detectors.md."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

from formal import phase_controls as prior
from formal import saturation as s

ROOT = Path(__file__).resolve().parents[1] / 'results' / 'phase4'
SENSORS = ('x2', 'x3', 'flash')
D = s.D
require = s.require


def peaks(index, quiet=False):
    """Use the same enclosures as prior.late_stop, retaining both deadlines."""
    m = s.model(False, -6 if quiet else -4, index)
    control = prior.EXPECTED[index]['direct_minus_0_4']
    N = 4096 if quiet else control['stop_clock']
    a, b = m.rows
    x = y = p = total = radius = excursions = 0
    first = None
    best = [(0, 0)] * 3
    upper = [0] * 3
    snapshots = {}
    for n in range(N+1):
        integral, u, v = m.at(n)
        x1 = s._state(integral, total, p)
        if n == N:
            if quiet:
                return {k:dict(lower=s._lower(lo), witness=when)
                        for k,(lo,when) in zip(SENSORS,best,strict=True)}
            lower = max(abs(x1)-1, abs(x)-radius, abs(y)-7*radius)
            require(lower > s.GUARD, 'missing first stop')
            break
        require(max(abs(x1)+1, abs(x)+radius, abs(y)+7*radius) < s.GUARD, 'early guard')
        z, err = y-m.delay*p//15, 7*radius+2
        if abs(z)-err > s.LIMIT:
            excursions += 1
            if first is None:
                first = n
        else:
            require(abs(z)+err <= s.LIMIT, 'uncertain flash excursion')
        for i, (val, e) in enumerate(((x, radius), (y, 7*radius), (z, err))):
            if abs(val)-e > best[i][0]:
                best[i] = abs(val)-e, n
            upper[i] = max(upper[i], abs(val)+e)
        if n in (N-2, N-1):
            snapshots[n] = [dict(lower=s._lower(lo), witness=when, upper=s.ct.upper(Q(hi, D)))
                            for (lo, when), hi in zip(best, upper)]
        if n == 0:
            j = 1
        else:
            j = s._word(z-err-1)
            require(j == s._word(z+err), 'ambiguous decision')
        x, y = (s._advance(a, x, y, s._offset(a, total, p, j, u)),
                s._advance(b, x, y, s._offset(b, total, p, j, v)))
        radius += 2*s.ROUND
        total, p = total-j, j
    require(dict(stop_clock=N, excursions=excursions, first_over_index=first) == control,
            'unprotected replay changed')
    return dict(**control, stop_lower=s._lower(lower), deadlines=snapshots)


def window(L, U):
    """Round inwards at both ends, keeping strict separation."""
    lo, hi = -(-1000*L//1), 1000*U//1
    return (lo/1000, hi/1000, (lo+hi)/2000 if lo < hi else None)


def compute(fast=False):
    checks = {i: peaks(i) for i in (2, 7)}
    bounds = []
    for i in checks:
        expected = prior.EXPECTED[i]['direct_minus_0_6']
        if not fast:
            require(prior.ramp(i, False) == expected, 'base polygon replay')
        bounds.append(expected['sampled_abs_upper'][1:])
    quiet = [dict(phase=i, **peaks(i,True)) for i in checks]
    grid = []
    for k, sensor in enumerate(SENSORS):
        L = max(Q(row[k]) for row in bounds)
        for delay in (0, .5, 1):
            witnesses = []
            for i, data in checks.items():
                last = data['stop_clock'] - (2 if delay == 1 else 1)
                sample = data['deadlines'][last][k]
                require(sample['witness']+delay < data['stop_clock'], 'closure too late')
                witnesses.append(dict(phase=i, last=last, **sample))
            U = min(Q(r['lower']) for r in witnesses)
            lo, hi, h = window(L, U)
            require(h is not None and L <= Q(str(h)) < U, 'gap unresolved')
            grid.append(dict(sensor=sensor, delay=delay, lower_inclusive=lo,
                             upper_exclusive=hi, width=round(hi-lo,3), H=h, witnesses=witnesses))
    require(window(Q(1), Q(1))[2] is None, 'accepted equality')
    require(window(Q('1.002'), Q(1))[2] is None, 'accepted reversed window')
    return dict(grid=grid, quiet_phase_upper=bounds, quiet_witnesses=quiet,
                controls=[dict(phase=i, **{k:v for k,v in data.items() if k!='deadlines'})
                          for i,data in checks.items()])


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reuse-polygons', action='store_true', help='use prior certified upper bounds')
    p.add_argument('--check', action='store_true')
    args = p.parse_args()
    value = compute(args.reuse_polygons)
    path = ROOT / 'thresholds.json'
    if args.check:
        require(json.loads(path.read_text()) == value, 'threshold record mismatch')
    else:
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(json.dumps(value, indent=2)+'\n')
    for record in value['grid']:
        print(*(record[k] for k in ('sensor','delay','lower_inclusive','upper_exclusive','H')))
