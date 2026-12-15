"""Interval replay of finite-shunt policies for the matched direct-summer controls.

All times here are decisions except switch closure, recorded in half clocks.
The first-state key remains exact even while C2 discharges. See the detector note.
"""
import argparse
from dataclasses import dataclass
from fractions import Fraction as Q
from functools import lru_cache
import json

from formal import saturation as sat
from formal import ctsdm_bound as ct
from phase4.thresholds import ROOT, SENSORS, require

I = ct.I
D = 30 * 10**18
END = 2**21
LIMIT = 16*D//15
OMEGA = 46*sat._pi()/4000
R = 134


def fixed(v):
    k = ((v.lo+v.hi)*D+ct.S)//(2*ct.S)
    require((k-1)*ct.S <= v.lo*D <= v.hi*D <= (k+1)*ct.S, 'coefficient width')
    return k


def half(decay, second):
    """Exact input is the sin state. Last two coordinates hold the two words."""
    M, h, k, _, _ = ct.model(False)
    require(M[1][2].hi*49 <= -ct.S and M[1][2].lo >= -ct.S and
            M[2][1].lo == M[2][1].hi == ct.S, 'energy norm')
    require(h == k or all((i-j).lo == (i-j).hi == 0 for i, j in zip(h,k)), 'direct path')
    M[1][1] = I(-decay)
    a = [[I(0) for _ in range(7)] for _ in range(7)]
    for i in range(3):
        a[i][:3] = M[i]
        a[i][5+int(second)] = h[i]
    a[0][3] = I(1)
    a[3][4], a[4][3] = OMEGA, -OMEGA
    # exp(A/8)^4 = exp(A/2). The series checks its own hypothesis.
    F = sat._flow([[x/8 for x in row] for row in a])
    for _ in range(2):
        F = ct.mm(F, F)
    return F


@lru_cache(None)
def flow(first, second):
    F = ct.mm(half(second, True), half(first, False))
    rows = []
    for i in (1, 2):
        rows.append(tuple(map(fixed, [F[i][1], F[i][2], F[i][0],
                                      F[i][5]+F[i][0]/2, F[i][6]])))
    return F, rows


@lru_cache(None)
def inputs(index):
    F, _ = flow(0, 0)
    phases = sat._phases((F[3][4], F[3][3]), index)
    peak, integral = sat._peak(-4), I(0)
    out = []
    for n in range(8096):
        sin, cos = phases[n % 4000]
        a = peak*Q(min(n,4096),4096)
        out.append((integral, a*sin, a*cos))
        integral += (F[0][3]*sin + F[0][4]*cos)*a
    return out


@lru_cache(None)
def coefficients(index, first, second):
    F, rows = flow(first, second)
    table = [(fixed(t), *(fixed(row[0]*t+row[3]*a+row[4]*b) for row in F[1:3]))
             for t,a,b in inputs(index)]
    return rows, table


def integer(x):
    y = Q(str(x))*D
    require(y.denominator == 1, 'threshold must lie on the arithmetic grid')
    return int(y)


def word(z, e):
    lo = max(-15,min(15,2*((15*(z-e-1))//(2*D))+1))
    hi = max(-15,min(15,2*((15*(z+e))//(2*D))+1))
    require(lo == hi, 'quantizer ambiguous')
    return lo


def above(z, e, level):
    if abs(z)-e > level:
        return True
    require(abs(z)+e <= level, 'trigger or release ambiguous')
    return False


@dataclass(frozen=True)
class Point:
    n: int = 0
    total: int = 0
    p: int = 0
    x: int = 0
    y: int = 0
    excursions: int = 0


def inspect(point, index, sensor, H, delay, dwell, decay, *, prefix=False, end=END, terminal=None):
    """Certify until first trip (prefix) or through stop or horizon."""
    idle = coefficients(index, 0, 0)
    closed = coefficients(index, decay, decay)
    split = coefficients(index, 0, decay)
    target = SENSORS.index(sensor)
    shift = integer(ct.E1[4])
    high = integer(Q(16,15) if H == '16/15' else H)
    low = high*4//5
    require(low*5 == high*4 and delay in (0, .5, 1) and dwell in (1,4) and
            decay in (2,16), 'policy domain')
    total, p, x, y, excursions = point.total, point.p, point.x, point.y, point.excursions
    trips = releases = halves = 0
    due = first_trip = first_release = None
    for n in range(point.n, end+1):
        k = n if n < 4096 else 4096 + (n-4096)%4000
        integral = idle[1][k][0]
        require(abs(total) <= 65*15, 'x1 word sum')
        x1 = integral+(2*total+p)*(D//30)
        r = 2*R*n
        mag = max(abs(x1)-1, abs(x)-r, abs(y)-7*r)
        if mag > 32*D or n == end:
            require(mag > 32*D or max(abs(x1)+1, abs(x)+r, abs(y)+7*r) < 32*D,
                    'final guard ambiguous')
            if prefix:
                raise ArithmeticError('missed deadline')
            if terminal is not None:
                terminal.update(point=Point(n,total,p,x,y,excursions), due=due)
            return dict(stop=n if mag > 32*D else None, completed=n, trips=trips,
                        trip=first_trip, closure_half=None if not trips else 2*first_trip+int(2*delay),
                        release=first_release, releases=releases, closed_halves=halves,
                        excursions=excursions, final_peak_lower_milli=mag*1000//D)
        require(max(abs(x1)+1, abs(x)+r, abs(y)+7*r) < 32*D, 'ambiguous guard')
        z, e = y-shift*p//15, 7*r+2
        j = 1 if n == 0 else word(z,e)
        value, error = ((x,r), (y,7*r), (z,e))[target]
        if due is None:
            if above(value, error, high):
                if prefix:
                    return Point(n, total, p, x, y, excursions)
                if not trips:
                    first_trip = n
                trips += 1
                due = 2*n+int(2*delay)
        elif 2*n >= due+2*dwell and not above(value, error, low):
            if not releases:
                first_release = n
            releases += 1
            due = None
        if due is None or due > 2*n+1:
            data = idle
        elif due == 2*n+1:
            data = split
            halves += 1
        else:
            data = closed
            halves += 2
        excursions += above(z,e,LIMIT)
        (a,b), table = data
        _, u, v = table[k]
        x, y = ((a[0]*x+a[1]*y)//D + (a[2]*total+a[3]*p+a[4]*j)//15 + u,
                (b[0]*x+b[1]*y)//D + (b[2]*total+b[3]*p+b[4]*j)//15 + v)
        total, p = total-j, j


def batch(grid, indices, *, sample=False):
    records = []
    for index in indices:
        prefixes = {}
        for row in grid:
            sensor, delay, H = (row[k] for k in ('sensor','delay','H'))
            key = sensor, H
            if key not in prefixes:
                prefixes[key] = inspect(Point(), index, sensor, H, delay, 1, 16, prefix=True)
            point = prefixes[key]
            require(point.n+delay < sat_control(index), 'late closure')
            for dwell in (1,4):
                for decay in (16,2):
                    if sample and (dwell,decay) != (1,16):
                        continue
                    record = dict(phase=index, sensor=sensor, H=H, delay=delay, dwell=dwell,
                                  tau=1/decay)
                    try:
                        record.update(inspect(point, index, sensor, H, delay, dwell, decay))
                        record['status'] = 'stop' if record['stop'] else 'finite rescue'
                    except ArithmeticError as exc:
                        record.update(status='inconclusive', reason=str(exc))
                    print(index, sensor, delay, dwell, 1/decay, record['status'],
                          record.get('trip'), record.get('stop'), record.get('trips'), flush=True)
                    records.append(record)
    return records


def sat_control(index):
    from formal.phase_controls import EXPECTED
    return EXPECTED[index]['direct_minus_0_4']['stop_clock']


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    cli.add_argument('--sample', action='store_true', help='one dwell and conductance, no archive')
    cli.add_argument('--early', action='store_true', help='exploratory lower endpoints')
    cli.add_argument('--flash', action='store_true', help='first three flash controls, stiff shunt')
    args = cli.parse_args()
    grid = json.loads((ROOT/'thresholds.json').read_text())['grid']
    if args.early:
        for row in grid:
            row['H'] = row['lower_inclusive']
    if args.flash:
        require(not args.early, 'select one grid')
        grid = [dict(sensor='flash', delay=0, H=h) for h in (0.95, '16/15', 1.2)]
    rows = batch(grid, (2,7), sample=args.sample or args.flash)
    if not args.sample:
        path = ROOT/('switched_early.json' if args.early else 'switched.json')
        if args.flash:
            path = ROOT/'switched_flash.json'
        if args.check:
            if not path.exists():
                raise SystemExit(f'Missing local {path.name}. Run the same command without --check first.')
            require(rows == json.loads(path.read_text()), 'switched replay mismatch')
        else:
            path.write_text(json.dumps(rows, indent=2)+'\n')
